"""Replay one RoboVal scenario in the live MuJoCo viewer.

Uses the exact episode loop from harness.py (same disturbances, delay and fall
detection), paced to real time, with the camera tracking the pelvis. Push forces
are drawn as arrows while active. After the episode ends (10 s, or 1 s after a
fall) the result is printed and the viewer stays open until you close it.

On macOS the passive viewer must be run with mjpython, e.g.:
    mjpython view.py --push_force_N 300 --push_dir_deg 90 --push_time_s 3 --push_duration_s 0.2
"""

import argparse
import time

import mujoco
import mujoco.viewer

import harness


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for key, default in harness.DEFAULT_SCENARIO.items():
        parser.add_argument(f"--{key}", type=float, default=default, help=f"default: {default:g}")
    parser.add_argument("--weakened", action="store_true", help=f"add a fixed {harness.WEAKENED_DELAY_MS:g} ms action delay")
    args = parser.parse_args()

    scenario = harness.full_scenario({k: getattr(args, k) for k in harness.DEFAULT_SCENARIO})
    dt = harness.CFG["simulation_dt"]
    state = {}

    def on_init(m, d, pelvis):
        viewer = mujoco.viewer.launch_passive(m, d)
        with viewer.lock():
            harness.set_tracking_camera(viewer.cam, pelvis)
            viewer.opt.flags[mujoco.mjtVisFlag.mjVIS_PERTFORCE] = True  # draw the push arrow
        state["viewer"] = viewer
        state["wall_start"] = time.time()

    def on_step(d):
        viewer = state["viewer"]
        if not viewer.is_running():
            return False
        viewer.sync()
        # Real-time pacing: sleep until wall clock catches up with sim time.
        ahead = d.time - (time.time() - state["wall_start"])
        if ahead > 0:
            time.sleep(ahead)
        return True

    result, _ = harness._simulate(scenario, args.weakened, record=False, on_init=on_init, on_step=on_step)
    viewer = state["viewer"]
    if viewer.is_running():
        print(result)
        print("Episode finished; close the viewer window to exit.")
        while viewer.is_running():
            viewer.sync()
            time.sleep(1 / 30)
    viewer.close()


if __name__ == "__main__":
    main()
