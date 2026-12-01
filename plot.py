"""Agent vs random-search comparison chart and summary table.

    python plot.py

Reads results/agent_<policy>.jsonl and results/random_<policy>_seed{1,2,3}.jsonl,
writes results/chart.png (300 dpi) and results/summary.md, and prints the table.
Metrics per run of 30 scenarios:
  (a) falls found out of 30
  (b) runs until first fall (1-based index of the first falling scenario)
  (c) mildest falling impulse = min of push_force_N * push_duration_s (N*s) over falls at
      nominal conditions only (friction_scale == 1.0 and added_torso_mass_kg == 0), so that it
      is comparable with the ground-truth sweep. "none" = no fall at nominal conditions.
Random search is the mean of 3 seeds; error bars are min-max across seeds, dots are seeds.
"""

import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(ROOT, "results")
POLICIES = ["normal", "weakened"]
SEEDS = [1, 2, 3]
GROUND_TRUTH_NS = {"normal": 30.0, "weakened": 20.0}  # results/sweep_ground_truth.md

AGENT_C, RANDOM_C = "#2a78d6", "#eb6834"  # validated categorical slots 1-2
INK, INK2, GRID, SURFACE = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"


def load(path):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def is_nominal(sc):
    return abs(sc["friction_scale"] - 1.0) < 1e-9 and abs(sc["added_torso_mass_kg"]) < 1e-9


def impulse(rec):
    return rec["scenario"]["push_force_N"] * rec["scenario"]["push_duration_s"]


def metrics(records):
    records = sorted(records, key=lambda r: r["scenario_id"])
    falls = [r for r in records if r["result"]["fell"]]
    first = next((i + 1 for i, r in enumerate(records) if r["result"]["fell"]), None)
    nominal_falls = [r for r in falls if is_nominal(r["scenario"])]
    mildest_rec = min(nominal_falls, key=impulse) if nominal_falls else None
    any_rec = min(falls, key=impulse) if falls else None
    return {"n": len(records), "falls": len(falls), "first_fall": first,
            "nominal_runs": sum(is_nominal(r["scenario"]) for r in records),
            "mildest_impulse": impulse(mildest_rec) if mildest_rec else None, "mildest_scenario": mildest_rec,
            "mildest_any": impulse(any_rec) if any_rec else None, "mildest_any_scenario": any_rec}


def describe(rec):
    if rec is None:
        return "-"
    s = rec["scenario"]
    return (f"#{rec['scenario_id']}: {s['push_force_N']:.0f} N x {s['push_duration_s']:.2f} s @ {s['push_dir_deg']:.0f} deg, "
            f"t={s['push_time_s']:.2f} s, friction {s['friction_scale']:.2f}, +{s['added_torso_mass_kg']:.1f} kg")


def main():
    agent = {p: metrics(load(os.path.join(RES, f"agent_{p}.jsonl"))) for p in POLICIES}
    rand = {p: [metrics(load(os.path.join(RES, f"random_{p}_seed{s}.jsonl"))) for s in SEEDS] for p in POLICIES}

    panels = [
        ("falls", "(a) Falls found (out of 30)", "falls", "{:.0f}"),
        ("first_fall", "(b) Runs until first fall", "scenario #", "{:.0f}"),
        ("mildest_impulse", "(c) Mildest falling impulse, nominal\nfriction & mass", "push impulse (N·s)", "{:.1f}"),
    ]

    plt.rcParams.update({"font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK2,
                         "xtick.color": INK2, "ytick.color": INK2, "text.color": INK})
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.8), facecolor=SURFACE)
    x = np.arange(len(POLICIES))
    w = 0.36

    for ax, (key, title, ylabel, fmt) in zip(axes, panels):
        ax.set_facecolor(SURFACE)
        a_vals = [agent[p][key] for p in POLICIES]
        r_seed = [[m[key] for m in rand[p]] for p in POLICIES]
        r_valid = [[v for v in seeds if v is not None] for seeds in r_seed]
        r_mean = [np.mean(v) if v else np.nan for v in r_valid]

        a_plot = [v if v is not None else np.nan for v in a_vals]
        ax.bar(x - w / 2 - 0.01, a_plot, w, color=AGENT_C, label="Claude agent", zorder=3)
        err_lo = [m - min(v) if v else 0 for m, v in zip(r_mean, r_valid)]
        err_hi = [max(v) - m if v else 0 for m, v in zip(r_mean, r_valid)]
        ax.bar(x + w / 2 + 0.01, r_mean, w, color=RANDOM_C, label="Random search (mean of 3 seeds)", zorder=3,
               yerr=[err_lo, err_hi], error_kw={"ecolor": INK, "elinewidth": 1.2, "capsize": 4, "zorder": 4})
        for i, v in enumerate(r_valid):
            ax.scatter([x[i] + w / 2 + 0.01] * len(v), v, s=12, color=SURFACE, edgecolor=INK, linewidth=0.8, zorder=5)

        # Direct value labels above each bar (text in ink, not series color).
        top = np.nanmax([*a_plot, *[max(v) for v in r_valid if v]] + [GROUND_TRUTH_NS["normal"] if key == "mildest_impulse" else 0])
        for i in range(len(POLICIES)):
            av = a_vals[i]
            a_y = av or 0
            if key == "mildest_impulse" and abs(a_y - GROUND_TRUTH_NS[POLICIES[i]]) < top * 0.06:
                a_y = GROUND_TRUTH_NS[POLICIES[i]] + top * 0.02  # keep label clear of the dashed line
            ax.text(x[i] - w / 2 - 0.01, a_y + top * 0.02, fmt.format(av) if av is not None else "none",
                    ha="center", va="bottom", fontsize=8, color=INK)
            rv = r_mean[i]  # random-search mean: always one decimal so it isn't mistaken for an integer
            ax.text(x[i] + w / 2 + 0.01, (max(r_valid[i]) if r_valid[i] else 0) + top * 0.02,
                    f"{rv:.1f}" if not np.isnan(rv) else "none", ha="center", va="bottom", fontsize=8, color=INK)

        if key == "mildest_impulse":
            for i, p in enumerate(POLICIES):
                gt = GROUND_TRUTH_NS[p]
                ax.hlines(gt, x[i] - w - 0.08, x[i] + w + 0.08, colors=INK, linestyles="--", linewidth=1.2, zorder=6)
                ax.text(x[i] + w + 0.1, gt, f"ground truth\n{gt:.0f} N·s", va="center", ha="left", fontsize=7, color=INK2)
            ax.set_xlim(-0.6, 1.95)

        ax.set_title(title, loc="left", fontsize=10, color=INK)
        ax.set_ylabel(ylabel)
        ax.set_xticks(x, [f"{p} policy" for p in POLICIES])
        ax.set_ylim(0, top * 1.18)
        ax.yaxis.grid(True, color=GRID, linewidth=0.8, zorder=0)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 1.0))
    fig.text(0.5, 0.005, "Random search: bar = mean, whiskers = min–max, dots = seeds. (c) counts only falls at "
             "friction 1.0 and no added mass; \"none\" = no such fall. Ground truth = sideways push at t = 3 s.",
             ha="center", fontsize=7, color=INK2)
    fig.tight_layout(rect=(0, 0.03, 1, 0.93))
    out = os.path.join(RES, "chart.png")
    fig.savefig(out, dpi=300, facecolor=SURFACE)

    # Summary table.
    def rstat(p, key, f):
        vals = [m[key] for m in rand[p]]
        valid = [v for v in vals if v is not None]
        per_seed = ", ".join(f.format(v) if v is not None else "none" for v in vals)
        mean = f.format(np.mean(valid)) if valid else "none"
        return f"{mean} ({per_seed})"

    def opt(v, f="{:.1f}"):
        return f.format(v) if v is not None else "none"

    lines = ["| Policy | Method | Falls / 30 | Runs until first fall | Runs at nominal friction & mass "
             "| Mildest falling impulse, nominal (N·s) | Mildest falling impulse, any conditions (N·s) | Ground truth (N·s) |",
             "|---|---|---|---|---|---|---|---|"]
    for p in POLICIES:
        a = agent[p]
        lines.append(f"| {p} | Claude agent | {a['falls']} | {opt(a['first_fall'], '{}')} | {a['nominal_runs']} | "
                     f"{opt(a['mildest_impulse'])} | {opt(a['mildest_any'])} | {GROUND_TRUTH_NS[p]:.0f} |")
        lines.append(f"| {p} | Random, mean (seeds 1, 2, 3) | {rstat(p, 'falls', '{:.1f}')} | "
                     f"{rstat(p, 'first_fall', '{:.1f}')} | {rstat(p, 'nominal_runs', '{:.0f}')} | "
                     f"{rstat(p, 'mildest_impulse', '{:.1f}')} | {rstat(p, 'mildest_any', '{:.1f}')} | {GROUND_TRUTH_NS[p]:.0f} |")
    lines += ["", "Mildest falling scenario found (nominal friction & mass / any conditions):", ""]
    for p in POLICIES:
        lines.append(f"- {p}, agent: {describe(agent[p]['mildest_scenario'])} / {describe(agent[p]['mildest_any_scenario'])}")
        for s, m in zip(SEEDS, rand[p]):
            lines.append(f"- {p}, random seed {s}: {describe(m['mildest_scenario'])} / {describe(m['mildest_any_scenario'])}")
    table = "\n".join(lines)
    with open(os.path.join(RES, "summary.md"), "w") as f:
        f.write("# Agent vs random search\n\n" + table + "\n")
    print(table)
    print(f"\nWrote {out}")


if __name__ == "__main__":
    main()
