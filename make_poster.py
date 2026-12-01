"""Poster figures (300 dpi, white background) in results/poster/.

    python make_poster.py

  system_diagram.png   Scenario Agent -> MuJoCo + G1 -> results -> (x6 rounds) -> Analyst
                       -> Report Card -> Verifier Agent -> code re-tests
  edge_finder.png      run 3 scatter: push impulse vs push time, agent vs random,
                       fell (filled) vs survived (hollow), answer-key line; both policies
  fall_strip.png       3 frames of the normal policy's mildest fall (before push, push, fall),
                       re-rendered from the simulator at high resolution with MuJoCo's own
                       force arrow showing the push
"""

import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mujoco
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Patch

import harness
import plot

ROOT = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(ROOT, "results")
OUT = os.path.join(RES, "poster")
DPI = 300

INK, INK2, INK3, HAIR = "#0b0b0b", "#3d3c39", "#6b6a65", "#d9d8d2"
AGENT, RANDOM, BLUE_BG = "#2a78d6", "#eb6834", "#e8f1fc"
FELL, OK = "#c8312f", "#0a7f0a"

plt.rcParams.update({
    "font.family": ["Arial", "Helvetica", "DejaVu Sans"],
    "font.size": 14, "axes.edgecolor": INK, "axes.labelcolor": INK, "xtick.color": INK2,
    "ytick.color": INK2, "text.color": INK, "axes.linewidth": 1.2, "savefig.facecolor": "white",
})


def load_jsonl(path):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


# ------------------------------------------------------------------ (1) system diagram
def box(ax, cx, cy, w, h, title, sub, kind):
    face, edge, tcol, scol = {
        "agent": (AGENT, AGENT, "white", "#e8f1fc"),
        "code": (INK, INK, "white", "#d9d8d2"),
        "data": ("white", INK, INK, INK2),
    }[kind]
    ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h, boxstyle="square,pad=0",
                                facecolor=face, edgecolor=edge, linewidth=2.2, zorder=3))
    # hard offset shadow, like the site
    ax.add_patch(FancyBboxPatch((cx - w / 2 + 0.09, cy - h / 2 - 0.09), w, h, boxstyle="square,pad=0",
                                facecolor=INK if kind != "code" else INK3, edgecolor="none", zorder=2))
    ax.text(cx, cy + (0.2 if sub else 0), title, ha="center", va="center", fontsize=17,
            fontweight="bold", color=tcol, zorder=4)
    if sub:
        ax.text(cx, cy - 0.3, sub, ha="center", va="center", fontsize=11.5, color=scol, zorder=4,
                linespacing=1.25)


def arrow(ax, p0, p1, color=INK, style="-|>", lw=2.4, ls="-", rad=0.0):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle=style, mutation_scale=22, color=color, linewidth=lw,
                                 linestyle=ls, connectionstyle=f"arc3,rad={rad}", zorder=1,
                                 shrinkA=0, shrinkB=0))


def system_diagram():
    fig, ax = plt.subplots(figsize=(16, 9.2))
    ax.set_xlim(0, 16); ax.set_ylim(0, 9.2); ax.axis("off")

    ax.text(0.3, 8.85, "RoboVal pipeline", fontsize=26, fontweight="bold", va="top")
    ax.text(0.3, 8.25, "An LLM red-team searches for the mildest push that topples a simulated Unitree G1, "
            "then its conclusions are checked in code.", fontsize=13.5, color=INK2, va="top")

    # region labels
    for y, label in ((6.95, "1  RED-TEAM SEARCH"), (3.95, "2  EVALUATION + VERIFICATION")):
        ax.text(0.3, y, label, fontsize=12.5, fontweight="bold", color=INK3, va="center")

    # Row 1: search loop
    W1, H1, Y1 = 3.9, 1.5, 5.1
    xs1 = [2.35, 8.0, 13.65]
    box(ax, xs1[0], Y1, W1, H1, "Scenario Agent", "LLM proposes 5 pushes\n+ a hypothesis each round", "agent")
    box(ax, xs1[1], Y1, W1, H1, "MuJoCo + G1 policy", "10 s headless episode;\nfell? time? max tilt?", "code")
    box(ax, xs1[2], Y1, W1, H1, "Results log", "every scenario + outcome\n(JSONL)", "data")
    arrow(ax, (xs1[0] + W1 / 2 + 0.05, Y1), (xs1[1] - W1 / 2 - 0.12, Y1))
    arrow(ax, (xs1[1] + W1 / 2 + 0.05, Y1), (xs1[2] - W1 / 2 - 0.12, Y1))
    # feedback loop over the top
    arrow(ax, (xs1[2], Y1 + H1 / 2 + 0.05), (xs1[0], Y1 + H1 / 2 + 0.16), color=AGENT, lw=2.4, rad=0.22)
    ax.text(xs1[1], 7.4, "all previous results fed back  ·  × 6 rounds (30 scenarios)", ha="center",
            va="center", fontsize=14, fontweight="bold", color=AGENT,
            bbox=dict(facecolor="white", edgecolor="none", pad=4))

    # Row 2: evaluation
    W2, H2, Y2 = 3.25, 1.5, 1.35
    xs2 = [2.0, 5.95, 9.9, 13.85]
    box(ax, xs2[0], Y2, W2, H2, "Analyst Agent", "LLM writes a report\nfrom the results only", "agent")
    box(ax, xs2[1], Y2, W2, H2, "Report Card", "grade 1–5, failure\nmodes, safety warning", "data")
    box(ax, xs2[2], Y2, W2, H2, "Verifier Agent", "LLM extracts each\nfailure-mode claim", "agent")
    box(ax, xs2[3], Y2, W2, H2, "Code re-tests", "fact check · 5 jittered\nre-runs · cause check", "code")
    for a, b in zip(xs2[:-1], xs2[1:]):
        arrow(ax, (a + W2 / 2 + 0.05, Y2), (b - W2 / 2 - 0.12, Y2))
    # Results -> Analyst (elbow)
    yb = 3.55
    ax.plot([xs1[2], xs1[2]], [Y1 - H1 / 2 - 0.05, yb], color=INK, linewidth=2.4, zorder=1)
    ax.plot([xs1[2], xs2[0]], [yb, yb], color=INK, linewidth=2.4, zorder=1)
    arrow(ax, (xs2[0], yb), (xs2[0], Y2 + H2 / 2 + 0.12))
    # Code re-tests re-run the simulator (dashed, up into MuJoCo)
    arrow(ax, (xs2[3] - 0.6, Y2 + H2 / 2 + 0.05), (xs1[1] + 0.9, Y1 - H1 / 2 - 0.12), color=INK3, lw=1.8,
          ls=(0, (5, 4)), rad=-0.18)
    ax.text(11.25, 2.5, "re-runs the simulator", fontsize=12, color=INK3, style="italic", ha="center",
            bbox=dict(facecolor="white", edgecolor="none", pad=2))

    handles = [Patch(facecolor=AGENT, edgecolor=AGENT, label="LLM agent (claude-sonnet-5-5)"),
               Patch(facecolor=INK, edgecolor=INK, label="code / simulation"),
               Patch(facecolor="white", edgecolor=INK, linewidth=1.6, label="data")]
    ax.legend(handles=handles, loc="lower right", bbox_to_anchor=(1.0, -0.06), ncol=3, frameon=False, fontsize=12.5,
              handlelength=1.4, handleheight=1.1)
    path = os.path.join(OUT, "system_diagram.png")
    fig.savefig(path, dpi=DPI, bbox_inches="tight", pad_inches=0.25)
    plt.close(fig)
    return path


# ------------------------------------------------------------------ (2) edge-finder scatter
def edge_finder():
    fig, axes = plt.subplots(1, 2, figsize=(15, 6.4), sharey=True)
    for ax, policy in zip(axes, ["normal", "weakened"]):
        agent = load_jsonl(os.path.join(RES, f"agent_{policy}_run3.jsonl"))
        rand = [r for s in (1, 2, 3) for r in load_jsonl(os.path.join(RES, f"random_{policy}_seed{s}_run3.jsonl"))]

        def xy(recs, fell):
            sel = [r for r in recs if r["result"]["fell"] == fell]
            return ([r["scenario"]["push_time_s"] for r in sel],
                    [r["scenario"]["push_force_N"] * r["scenario"]["push_duration_s"] for r in sel])

        for recs, color, z in ((rand, RANDOM, 3), (agent, AGENT, 4)):
            x, y = xy(recs, False)
            ax.scatter(x, y, s=64, marker="s", facecolors="white", edgecolors=color, linewidths=1.8, zorder=z)
            x, y = xy(recs, True)
            ax.scatter(x, y, s=64, marker="s", facecolors=color, edgecolors=color, linewidths=1.8, zorder=z)
        gt = plot.GROUND_TRUTH_NS[policy]
        ax.axhline(gt, color=INK, linestyle=(0, (6, 4)), linewidth=1.8, zorder=2)
        ax.text(0.9, gt + 1.6, f"answer key {gt:.0f} N·s", ha="left", va="bottom", fontsize=12.5, color=INK,
                fontweight="bold", zorder=6, bbox=dict(facecolor="white", edgecolor="none", pad=1.5))
        mild = min(r["scenario"]["push_force_N"] * r["scenario"]["push_duration_s"] for r in agent if r["result"]["fell"])
        ax.set_title(f"{policy.capitalize()} policy  ·  agent's mildest fall {mild:.1f} N·s",
                     loc="left", fontsize=16, fontweight="bold", pad=12)
        ax.set_xlim(0.8, 8.2); ax.set_ylim(0, 125)
        ax.set_xlabel("Push time (s)", fontsize=15)
        ax.grid(True, color=HAIR, linewidth=0.9, zorder=0)
        ax.tick_params(labelsize=13)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    axes[0].set_ylabel("Push impulse (N·s)", fontsize=15)
    handles = [
        Line2D([], [], marker="s", linestyle="", markersize=10, markerfacecolor=AGENT, markeredgecolor=AGENT, label="Claude agent, fell"),
        Line2D([], [], marker="s", linestyle="", markersize=10, markerfacecolor="white", markeredgecolor=AGENT, markeredgewidth=1.8, label="Claude agent, survived"),
        Line2D([], [], marker="s", linestyle="", markersize=10, markerfacecolor=RANDOM, markeredgecolor=RANDOM, label="Random search, fell"),
        Line2D([], [], marker="s", linestyle="", markersize=10, markerfacecolor="white", markeredgecolor=RANDOM, markeredgewidth=1.8, label="Random search, survived"),
        Line2D([], [], color=INK, linestyle=(0, (6, 4)), linewidth=1.8, label="Answer key (force sweep)"),
    ]
    fig.legend(handles=handles, loc="upper center", ncol=5, frameon=False, fontsize=13, bbox_to_anchor=(0.5, 1.03),
               handletextpad=0.4, columnspacing=1.4)
    fig.suptitle("Edge finder: the agent hugs the fall boundary, random search scatters", x=0.01, ha="left",
                 y=1.12, fontsize=21, fontweight="bold")
    fig.text(0.01, -0.04, "Run 3 (push-only: friction 1.0, no added mass). 30 agent scenarios + 3 × 30 random scenarios "
             "per policy. Impulse = push force × duration.", fontsize=12, color=INK3)
    fig.tight_layout()
    path = os.path.join(OUT, "edge_finder.png")
    fig.savefig(path, dpi=DPI, bbox_inches="tight", pad_inches=0.3)
    plt.close(fig)
    return path


# ------------------------------------------------------------------ (3) fall strip
def add_push_arrow(scn, target, force):
    """Blue arrow in the 3D scene along the applied force, ending just short of the pelvis COM."""
    if scn.ngeom >= scn.maxgeom:
        return
    u = force / np.linalg.norm(force)
    start = target - u * 0.75 + np.array([0, 0, 0.05])
    end = target - u * 0.12 + np.array([0, 0, 0.05])
    g = scn.geoms[scn.ngeom]
    mujoco.mjv_initGeom(g, mujoco.mjtGeom.mjGEOM_ARROW, np.zeros(3), np.zeros(3), np.zeros(9),
                        np.array([0.16, 0.47, 0.84, 1.0], dtype=np.float32))
    mujoco.mjv_connector(g, mujoco.mjtGeom.mjGEOM_ARROW, 0.035, start, end)
    scn.ngeom += 1


def fall_strip():
    rec = next(r for r in load_jsonl(os.path.join(RES, "agent_normal_run3.jsonl")) if r["scenario_id"] == 26)
    sc = harness.full_scenario(rec["scenario"])
    t_push = sc["push_time_s"]
    t_fall = rec["result"]["time_to_fall_s"]
    targets = [("Before the push", t_push - 0.4), ("Push", t_push + 0.9 * sc["push_duration_s"]),
               ("Fall", t_fall + 0.55)]
    Wpx, Hpx = 1200, 900
    frames, state = {}, {}

    def on_init(m, d, pelvis):
        m.vis.global_.offwidth = max(m.vis.global_.offwidth, Wpx)
        m.vis.global_.offheight = max(m.vis.global_.offheight, Hpx)
        state["r"] = mujoco.Renderer(m, height=Hpx, width=Wpx)
        cam = mujoco.MjvCamera()
        harness.set_tracking_camera(cam, pelvis)
        cam.distance = 2.6
        state["cam"] = cam
        opt = mujoco.MjvOption()
        opt.flags[mujoco.mjtVisFlag.mjVIS_PERTFORCE] = True  # draw xfrc_applied as an arrow
        state["opt"] = opt
        state["pelvis"] = pelvis

    def on_step(d):
        for i, (_, t) in enumerate(targets):
            if i not in frames and d.time >= t:
                state["r"].update_scene(d, camera=state["cam"], scene_option=state["opt"])
                if np.any(d.xfrc_applied[state["pelvis"], :3]):  # push active: draw it as a blue arrow
                    add_push_arrow(state["r"].scene, d.xipos[state["pelvis"]], d.xfrc_applied[state["pelvis"], :3])
                frames[i] = state["r"].render().copy()
        return True

    result, _ = harness._simulate(sc, False, record=False, on_init=on_init, on_step=on_step)
    state["r"].close()
    assert result["fell"] and abs(result["time_to_fall_s"] - t_fall) < 1e-6, result

    imp = sc["push_force_N"] * sc["push_duration_s"]
    captions = [f"t = {targets[0][1]:.1f} s · walking at 0.5 m/s",
                f"t = {targets[1][1]:.2f} s · {sc['push_force_N']:.0f} N × {sc['push_duration_s']:.1f} s, shoving it to its left ({imp:.1f} N·s)",
                f"t = {targets[2][1]:.1f} s · down (fell at {t_fall:.2f} s)"]
    fig, axes = plt.subplots(1, 3, figsize=(18, 5.6))
    for i, ax in enumerate(axes):
        ax.imshow(frames[i]); ax.set_xticks([]); ax.set_yticks([])
        for s in ax.spines.values():
            s.set_edgecolor(INK); s.set_linewidth(2.5)
        color = FELL if i == 2 else (AGENT if i == 1 else INK)
        ax.set_title(f"{i + 1}  {targets[i][0]}", loc="left", fontsize=20, fontweight="bold", color=color, pad=10)
        ax.text(0, -0.06, captions[i], transform=ax.transAxes, fontsize=13.5, color=INK2, va="top")
    fig.suptitle("The mildest push that topples the normal G1 policy (found by the Claude agent)",
                 x=0.01, ha="left", y=1.04, fontsize=21, fontweight="bold")
    fig.tight_layout(w_pad=1.5)
    path = os.path.join(OUT, "fall_strip.png")
    fig.savefig(path, dpi=DPI, bbox_inches="tight", pad_inches=0.3)
    plt.close(fig)
    return path


def main():
    os.makedirs(OUT, exist_ok=True)
    for fn in (system_diagram, edge_finder, fall_strip):
        path = fn()
        from PIL import Image
        w, h = Image.open(path).size
        print(f"wrote {os.path.relpath(path, ROOT)}  {w}x{h}px  ({w / DPI:.1f} x {h / DPI:.1f} in at {DPI} dpi)")


if __name__ == "__main__":
    main()
