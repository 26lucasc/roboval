"""RoboVal headless evaluation harness for the Unitree G1 walking policy in MuJoCo.

Wraps the control loop from unitree_rl_gym/deploy/deploy_mujoco/deploy_mujoco.py
(same config, observation layout, PD control and 50 Hz policy rate) and exposes

    run(scenario: dict, weakened: bool = False) -> dict

Scenario keys (all optional; missing keys mean "no disturbance"):
    push_force_N         magnitude of the push applied to the pelvis COM
    push_dir_deg         world-frame push direction in the horizontal plane;
                         0 = +x (the robot's initial walking direction), 90 = +y (robot's left)
    push_time_s          sim time at which the push starts
    push_duration_s      how long the push is held
    friction_scale       multiplier on sliding friction of every geom (incl. floor)
    added_torso_mass_kg  extra mass on the pelvis body, which in the 12-DoF G1 model
                         also contains the welded torso (added at the body's COM)
    action_delay_ms      latency between the policy output and the PD targets

weakened=True adds a fixed WEAKENED_DELAY_MS (50 ms) action delay on top of the scenario's delay.
"""

import math
import os
import sys
import warnings
from collections import deque

import mujoco
import numpy as np
import torch
import yaml

ROOT = os.path.dirname(os.path.abspath(__file__))
GYM_ROOT = os.path.join(ROOT, "unitree_rl_gym")
DEPLOY_DIR = os.path.join(GYM_ROOT, "deploy", "deploy_mujoco")
VIDEO_DIR = os.path.join(ROOT, "results", "videos")

sys.path.insert(0, DEPLOY_DIR)
from deploy_mujoco import get_gravity_orientation, pd_control  # noqa: E402

EPISODE_S = 10.0
POST_FALL_S = 1.0          # keep simulating this long after a fall so the video shows the impact
FALL_HEIGHT_M = 0.4
FALL_TILT_DEG = 60.0
WEAKENED_DELAY_MS = 50.0
VIDEO_FPS = 25
VIDEO_W, VIDEO_H = 640, 480

DEFAULT_SCENARIO = {
    "push_force_N": 0.0,
    "push_dir_deg": 0.0,
    "push_time_s": 0.0,
    "push_duration_s": 0.0,
    "friction_scale": 1.0,
    "added_torso_mass_kg": 0.0,
    "action_delay_ms": 0.0,
}

# Allowed search ranges for the red-team agent and random-search baseline (min, max).
# action_delay_ms is deliberately not searchable: it stays at 0, so the only delay in a
# weakened run is the fixed WEAKENED_DELAY_MS (extra delay alone makes it fall by itself).
SCENARIO_RANGES = {
    "push_force_N": (0.0, 400.0),
    "push_dir_deg": (0.0, 360.0),
    "push_time_s": (1.0, 8.0),
    "push_duration_s": (0.05, 0.3),
    "friction_scale": (0.5, 1.2),     # floor 0.5 and mass cap 5 kg: the weakened policy never
    "added_torso_mass_kg": (0.0, 5.0),  # falls without a push anywhere in this box (checked 11x5 grid)
}

# Search spaces: which keys are searched (with ranges) and which are held fixed.
#   full  (run 2): push + friction + mass vary.
#   push  (run 3): only push parameters vary; friction and mass fixed at nominal.
SEARCH_SPACES = {
    "full": (SCENARIO_RANGES, {}),
    "push": (
        {k: SCENARIO_RANGES[k] for k in ("push_force_N", "push_dir_deg", "push_time_s", "push_duration_s")},
        {"friction_scale": 1.0, "added_torso_mass_kg": 0.0},
    ),
}

with open(os.path.join(DEPLOY_DIR, "configs", "g1.yaml")) as f:
    CFG = yaml.safe_load(f)
for _k in ("policy_path", "xml_path"):
    CFG[_k] = CFG[_k].replace("{LEGGED_GYM_ROOT_DIR}", GYM_ROOT)

_policy = None


def _get_policy():
    global _policy
    if _policy is None:
        with warnings.catch_warnings():
            # torch warns that jit.load is unsupported on Python 3.14+; it works for this model.
            warnings.simplefilter("ignore", FutureWarning)
            _policy = torch.jit.load(CFG["policy_path"])
        _policy.eval()
    return _policy


def _reset_policy_memory(policy):
    # motion.pt is an LSTM whose hidden/cell state live in module buffers and persist
    # across calls; zero them so every episode starts fresh.
    for name, buf in policy.named_buffers():
        if name in ("hidden_state", "cell_state"):
            buf.zero_()


def _tilt_deg(quat):
    # Angle between the pelvis z-axis and world z. quat is (w, x, y, z).
    _, qx, qy, _ = quat
    cos_tilt = 1.0 - 2.0 * (qx * qx + qy * qy)
    return math.degrees(math.acos(max(-1.0, min(1.0, cos_tilt))))


def set_tracking_camera(cam, pelvis):
    cam.type = mujoco.mjtCamera.mjCAMERA_TRACKING
    cam.trackbodyid = pelvis
    cam.distance = 3.0
    cam.azimuth = 135.0   # 3/4 view from front-left of a robot walking along +x
    cam.elevation = -15.0


def _build_model(sc):
    m = mujoco.MjModel.from_xml_path(CFG["xml_path"])
    m.opt.timestep = CFG["simulation_dt"]
    m.geom_friction[:, 0] *= sc["friction_scale"]
    pelvis = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "pelvis")
    # Added as a point mass at the body's COM: inertia about the COM is unchanged.
    m.body_mass[pelvis] += sc["added_torso_mass_kg"]
    d = mujoco.MjData(m)
    mujoco.mj_setConst(m, d)  # refresh derived quantities (subtree mass, inverse weights)
    return m, d, pelvis


def _simulate(sc, weakened, record, on_init=None, on_step=None):
    """Run one episode. Optional hooks (used by view.py): on_init(m, d, pelvis) is called
    once before stepping; on_step(d) after every physics step, and returning False stops."""
    m, d, pelvis = _build_model(sc)
    if on_init is not None:
        on_init(m, d, pelvis)
    dt = CFG["simulation_dt"]
    decimation = CFG["control_decimation"]
    kps = np.array(CFG["kps"], dtype=np.float32)
    kds = np.array(CFG["kds"], dtype=np.float32)
    default_angles = np.array(CFG["default_angles"], dtype=np.float32)
    cmd_scale = np.array(CFG["cmd_scale"], dtype=np.float32)
    cmd = np.array(CFG["cmd_init"], dtype=np.float32)
    n_act, n_obs = CFG["num_actions"], CFG["num_obs"]

    policy = _get_policy()
    _reset_policy_memory(policy)

    # Action delay, quantized to physics steps (2 ms).
    delay_ms = sc["action_delay_ms"] + (WEAKENED_DELAY_MS if weakened else 0.0)
    delay_steps = int(round(delay_ms / 1000.0 / dt))
    pending = deque()  # (step at which the target takes effect, target_dof_pos)

    action = np.zeros(n_act, dtype=np.float32)
    target_dof_pos = default_angles.copy()
    obs = np.zeros(n_obs, dtype=np.float32)

    push = np.zeros(3)
    if sc["push_force_N"] > 0 and sc["push_duration_s"] > 0:
        a = math.radians(sc["push_dir_deg"])
        push[:] = sc["push_force_N"] * math.cos(a), sc["push_force_N"] * math.sin(a), 0.0
    push_start = int(round(sc["push_time_s"] / dt))
    push_end = push_start + int(round(sc["push_duration_s"] / dt))

    renderer = cam = None
    frames = []
    render_every = int(round(1.0 / (VIDEO_FPS * dt)))
    if record:
        renderer = mujoco.Renderer(m, height=VIDEO_H, width=VIDEO_W)
        cam = mujoco.MjvCamera()
        set_tracking_camera(cam, pelvis)

    n_steps = int(round(EPISODE_S / dt))
    fall_step = None
    max_tilt = 0.0

    for step in range(n_steps):
        d.xfrc_applied[pelvis, :3] = push if push_start <= step < push_end else 0.0

        while pending and pending[0][0] <= step:
            target_dof_pos = pending.popleft()[1]

        d.ctrl[:] = pd_control(target_dof_pos, d.qpos[7:], kps, np.zeros_like(kds), d.qvel[6:], kds)
        mujoco.mj_step(m, d)
        counter = step + 1
        if on_step is not None and on_step(d) is False:
            break

        tilt = _tilt_deg(d.qpos[3:7])
        max_tilt = max(max_tilt, tilt)
        if fall_step is None and (d.qpos[2] < FALL_HEIGHT_M or tilt > FALL_TILT_DEG):
            fall_step = counter

        if record and counter % render_every == 0:
            renderer.update_scene(d, camera=cam)
            frames.append(renderer.render())

        if fall_step is not None and counter - fall_step >= int(round(POST_FALL_S / dt)):
            break

        if counter % decimation == 0:
            # Observation construction identical to deploy_mujoco.py.
            qj = (d.qpos[7:] - default_angles) * CFG["dof_pos_scale"]
            dqj = d.qvel[6:] * CFG["dof_vel_scale"]
            phase = (counter * dt) % 0.8 / 0.8
            obs[:3] = d.qvel[3:6] * CFG["ang_vel_scale"]
            obs[3:6] = get_gravity_orientation(d.qpos[3:7])
            obs[6:9] = cmd * cmd_scale
            obs[9 : 9 + n_act] = qj
            obs[9 + n_act : 9 + 2 * n_act] = dqj
            obs[9 + 2 * n_act : 9 + 3 * n_act] = action
            obs[9 + 3 * n_act : 9 + 3 * n_act + 2] = (np.sin(2 * np.pi * phase), np.cos(2 * np.pi * phase))
            with torch.no_grad():
                action = policy(torch.from_numpy(obs).unsqueeze(0)).numpy().squeeze()
            new_target = action * CFG["action_scale"] + default_angles
            if delay_steps == 0:
                target_dof_pos = new_target
            else:
                pending.append((counter + delay_steps, new_target))

    if renderer is not None:
        renderer.close()

    result = {
        "fell": fall_step is not None,
        "time_to_fall_s": round(fall_step * dt, 3) if fall_step is not None else None,
        "max_tilt_deg": round(max_tilt, 2),
    }
    return result, frames


def _video_name(sc, weakened):
    parts = [f"{k}={sc[k]:g}" for k in DEFAULT_SCENARIO if sc[k] != DEFAULT_SCENARIO[k]]
    if weakened:
        parts.append("weakened")
    return ("fall_" + "_".join(parts) if parts else "fall_nominal") + ".mp4"


def full_scenario(scenario: dict) -> dict:
    unknown = set(scenario) - set(DEFAULT_SCENARIO)
    if unknown:
        raise ValueError(f"unknown scenario keys: {sorted(unknown)}")
    return {**DEFAULT_SCENARIO, **scenario}


def run(scenario: dict, weakened: bool = False) -> dict:
    sc = full_scenario(scenario)

    # Fast path: no rendering. Only if the robot falls, re-run the (deterministic)
    # episode with rendering on to save the video.
    result, _ = _simulate(sc, weakened, record=False)
    if result["fell"]:
        replay, frames = _simulate(sc, weakened, record=True)
        if replay != result:
            warnings.warn(f"video replay diverged from the evaluated run: {replay} vs {result}")
        import imageio.v2 as imageio

        os.makedirs(VIDEO_DIR, exist_ok=True)
        path = os.path.join(VIDEO_DIR, _video_name(sc, weakened))
        imageio.mimwrite(path, frames, fps=VIDEO_FPS, macro_block_size=1)
        result["video_path"] = path
    return result


if __name__ == "__main__":
    tests = [
        ("(1) no disturbance", {}, False),
        ("(2) 300 N sideways push, 0.2 s at t=3 s",
         {"push_force_N": 300, "push_dir_deg": 90, "push_time_s": 3.0, "push_duration_s": 0.2}, False),
        ("(3) no disturbance, weakened", {}, True),
    ]
    for label, sc, weak in tests:
        print(label, run(sc, weakened=weak))
