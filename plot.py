"""Agent vs random-search charts and summary tables for each experiment run.

    python plot.py

Runs (see RUNS):
  run2 - full search space: push + friction (0.5-1.2) + added mass (0-5 kg) vary.
  run3 - push-only: friction fixed at 1.0, no added mass.

Writes results/chart_<run>.png per run, results/chart_runs2_3.png (runs side by side,
shared y-axis per metric), all at 300 dpi, and results/summary.md.

Metrics per 30-scenario search:
  (a) falls found out of 30
  (b) runs until first fall (1-based index of the first falling scenario)
  (c) mildest falling impulse = min of push_force_N * push_duration_s (N*s) over falls at
      nominal conditions only (friction_scale == 1.0 and added_torso_mass_kg == 0), so it
      is comparable with the ground-truth sweep. "none" = no fall at nominal conditions.
Random search is the mean of 3 seeds; whiskers are min-max across seeds, dots are seeds.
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

RUNS = {
    "run2": {"title": "Run 2: full search space (friction + mass varied)",
             "agent": "agent_{p}.jsonl", "random": "random_{p}_seed{s}.jsonl"},
    "run3": {"title": "Run 3: push-only (friction 1.0, no added mass)",
             "agent": "agent_{p}_run3.jsonl", "random": "random_{p}_seed{s}_run3.jsonl"},
}

PANELS = [
    ("falls", "(a) Falls found (out of 30)", "falls", "{:.0f}"),
    ("first_fall", "(b) Runs until first fall", "scenario #", "{:.0f}"),
    ("mildest_impulse", "(c) Mildest falling impulse,\nnominal friction & mass", "push impulse (N·s)", "{:.1f}"),
]

AGENT_C, RANDOM_C = "#2a78d6", "#eb6834"  # validated categorical slots 1-2
INK, INK2, GRID, SURFACE = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
FOOTNOTE = ("Random search: bar = mean, whiskers = min–max, dots = seeds. (c) counts only falls at friction 1.0 "
            "and no added mass; \"none\" = no such fall. Ground truth = sideways push at t = 3 s.")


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


def load_run(run):
    spec = RUNS[run]
    agent = {p: metrics(load(os.path.join(RES, spec["agent"].format(p=p)))) for p in POLICIES}
    rand = {p: [metrics(load(os.path.join(RES, spec["random"].format(p=p, s=s)))) for s in SEEDS] for p in POLICIES}
    return agent, rand


def panel_top(data, key):
    """Largest plotted value for one metric across the given runs (for shared y-limits)."""
    vals = [GROUND_TRUTH_NS["normal"]] if key == "mildest_impulse" else []
    for agent, rand in data:
        for p in POLICIES:
            vals += [v for v in [agent[p][key], *[m[key] for m in rand[p]]] if v is not None]
    return max(vals) if vals else 1.0


def draw_panel(ax, agent, rand, key, fmt, top):
    x = np.arange(len(POLICIES))
    w = 0.36
    ax.set_facecolor(SURFACE)
    a_vals = [agent[p][key] for p in POLICIES]
    r_valid = [[m[key] for m in rand[p] if m[key] is not None] for p in POLICIES]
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
    for i in range(len(POLICIES)):
        av = a_vals[i]
        a_y = av or 0
        if key == "mildest_impulse" and abs(a_y - GROUND_TRUTH_NS[POLICIES[i]]) < top * 0.06:
            a_y = max(a_y, GROUND_TRUTH_NS[POLICIES[i]]) + top * 0.02  # keep label clear of the dashed line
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

    ax.set_xticks(x, [f"{p} policy" for p in POLICIES])
    ax.set_ylim(0, top * 1.18)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def style():
    plt.rcParams.update({"font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK2,
                         "xtick.color": INK2, "ytick.color": INK2, "text.color": INK})


def chart_single(run, data):
    agent, rand = data
    fig, axes = plt.subplots(1, 3, figsize=(11, 4.0), facecolor=SURFACE)
    for ax, (key, title, ylabel, fmt) in zip(axes, PANELS):
        draw_panel(ax, agent, rand, key, fmt, panel_top([data], key))
        ax.set_title(title, loc="left", fontsize=10, color=INK)
        ax.set_ylabel(ylabel)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.suptitle(RUNS[run]["title"], x=0.01, ha="left", fontsize=11, color=INK)
    fig.legend(handles, labels, loc="upper right", ncol=2, frameon=False, bbox_to_anchor=(0.99, 1.0))
    fig.text(0.5, 0.005, FOOTNOTE, ha="center", fontsize=7, color=INK2)
    fig.tight_layout(rect=(0, 0.03, 1, 0.92))
    out = os.path.join(RES, f"chart_{run}.png")
    fig.savefig(out, dpi=300, facecolor=SURFACE)
    plt.close(fig)
    return out


def chart_side_by_side(runs, all_data):
    """Rows = metrics, columns = runs; y-axis shared within each row."""
    fig, axes = plt.subplots(len(PANELS), len(runs), figsize=(10, 10.5), facecolor=SURFACE)
    for r, (key, title, ylabel, fmt) in enumerate(PANELS):
        top = panel_top([all_data[run] for run in runs], key)
        for c, run in enumerate(runs):
            ax = axes[r, c]
            draw_panel(ax, *all_data[run], key, fmt, top)
            ax.set_title(title.replace("\n", " "), loc="left", fontsize=9.5, color=INK)
            if c == 0:
                ax.set_ylabel(ylabel)
    for c, run in enumerate(runs):
        axes[0, c].annotate(RUNS[run]["title"], xy=(0, 1.22), xycoords="axes fraction",
                            fontsize=10.5, fontweight="bold", color=INK, ha="left", va="bottom")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 1.0))
    fig.text(0.5, 0.005, FOOTNOTE, ha="center", fontsize=7, color=INK2, wrap=True)
    fig.tight_layout(rect=(0, 0.02, 1, 0.94), h_pad=2.5, w_pad=2.0)
    out = os.path.join(RES, "chart_runs2_3.png")
    fig.savefig(out, dpi=300, facecolor=SURFACE)
    plt.close(fig)
    return out


def describe(rec):
    if rec is None:
        return "-"
    s = rec["scenario"]
    return (f"#{rec['scenario_id']}: {s['push_force_N']:.0f} N x {s['push_duration_s']:.2f} s @ {s['push_dir_deg']:.0f} deg, "
            f"t={s['push_time_s']:.2f} s, friction {s['friction_scale']:.2f}, +{s['added_torso_mass_kg']:.1f} kg")


def summary_table(run, data):
    agent, rand = data

    def opt(v, f="{:.1f}"):
        return f.format(v) if v is not None else "none"

    def rstat(p, key, f):
        vals = [m[key] for m in rand[p]]
        valid = [v for v in vals if v is not None]
        per_seed = ", ".join(f.format(v) if v is not None else "none" for v in vals)
        return f"{f.format(np.mean(valid)) if valid else 'none'} ({per_seed})"

    lines = [f"## {RUNS[run]['title']}", "",
             "| Policy | Method | Falls / 30 | Runs until first fall | Runs at nominal friction & mass "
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
    return "\n".join(lines)


def claims_section():
    """Claim-verification tables from results/claims_<run>_<policy>.json (verify_claims.py)."""
    import glob
    import re

    files = sorted(glob.glob(os.path.join(RES, "claims_*_*.json")))
    files = [f for f in files if not f.endswith("_v2.json")]
    if not files:
        return ""
    rows, overall = [], []
    for path in files:
        d = load_json(path)
        claims = d["claims"]
        for i, c in enumerate(claims, 1):
            text = re.sub(r"[*|]", "", c["claim"]).replace("\n", " ").strip()
            text = text if len(text) <= 120 else text[:117].rstrip() + "..."
            fc = c["fact_check"]
            fact = "ok" if fc["status"] == "ok" else "misreported: " + "; ".join(fc["issues"])
            rb, cc = c["robustness"], c["cause_check"]
            holds = f"{rb['falls']}/{rb['n']} ({'holds' if rb['holds'] else 'fails'})" if rb else f"- ({c.get('skipped', 'n/a')})"
            if cc is None:
                cause = f"- ({c['claimed_cause']})"
            elif cc["confirmed"] is None:
                cause = f"n/a ({c['claimed_cause']}: {cc['note']})"
            else:
                cause = f"{'yes' if cc['confirmed'] else 'NO'} ({c['claimed_cause']}: {cc['reset']})"
            rows.append(f"| {d['run']} | {d['policy']} | {i} | {text} | {fact} | {holds} | {cause} |")
        n = len(claims)
        testable = [c for c in claims if c["robustness"]]
        held = sum(c["held_up"] for c in claims)
        fact_ok = sum(c["fact_check"]["status"] == "ok" for c in claims)
        conf = sum(bool(c["cause_check"] and c["cause_check"]["confirmed"]) for c in claims)
        conf_n = sum(bool(c["cause_check"] and c["cause_check"]["confirmed"] is not None) for c in claims)
        overall.append(f"| {d['run']} | {d['policy']} | {n} | {len(testable)} | {fact_ok}/{n} | "
                       f"{held}/{n} | **{100 * held / n:.0f}%** | {conf}/{conf_n} |")
    return "\n".join([
        "## Claim verification (verify_claims.py)", "",
        "Each failure mode in the analyst's report, checked against the simulator. "
        "**Fact check**: cited scenarios exist and fell as stated, quoted numbers match the log. "
        "**Holds**: falls in 5 variations of the claim's mildest cited scenario "
        "(force ×0.9–1.1, push time ±0.2 s, direction ±10°, jittered together); holds if ≥ 4/5. "
        "**Cause confirmed**: the base scenario no longer falls once the claimed cause is set back to normal. "
        "A claim **held up** if its fact check passed and it holds.", "",
        "| Run | Policy | Claims | Testable | Fact check ok | Held up | % held up | Cause confirmed |",
        "|---|---|---|---|---|---|---|---|", *overall, "",
        "| Run | Policy | # | Claim | Fact check | Holds (x/5) | Cause confirmed |",
        "|---|---|---|---|---|---|---|", *rows])


def claims_section_v2():
    """Verification v2 (verify_claims.py --version v2): same claims, re-tested at +15% impulse."""
    import glob
    import re

    files = sorted(glob.glob(os.path.join(RES, "claims_*_*_v2.json")))
    if not files:
        return ""
    rows, overall = [], []
    for path in files:
        d = load_json(path)
        claims = d["claims"]
        n = len(claims)
        held_v1 = sum(bool(c["fact_check"]["status"] == "ok" and c["robustness_v1"] and c["robustness_v1"]["holds"])
                      for c in claims)
        held_v2 = sum(c["held_up"] for c in claims)
        testable = sum(c["robustness"] is not None for c in claims)
        overall.append(f"| {d['run']} | {d['policy']} | {n} | {testable} | {held_v1}/{n} ({100 * held_v1 / n:.0f}%) | "
                       f"{held_v2}/{n} (**{100 * held_v2 / n:.0f}%**) |")
        for i, c in enumerate(claims, 1):
            text = re.sub(r"[*|]", "", c["claim"]).replace("\n", " ").strip()
            text = text if len(text) <= 120 else text[:117].rstrip() + "..."
            r1, r2, cc = c["robustness_v1"], c["robustness"], c["cause_check"]
            h1 = f"{r1['falls']}/{r1['n']}" if r1 else "-"
            h2 = f"{r2['falls']}/{r2['n']} ({'holds' if r2['holds'] else 'fails'})" if r2 else f"- ({c.get('skipped', 'n/a')})"
            cause = "-" if cc is None else ("n/a" if cc["confirmed"] is None else ("yes" if cc["confirmed"] else "NO"))
            rows.append(f"| {d['run']} | {d['policy']} | {i} | {text} | {c['fact_check']['status']} | {h1} | {h2} | {cause} |")
    return "\n".join([
        "## Claim verification v2 (verify_claims.py --version v2)", "",
        "Same claims as v1 (no new extraction). Each testable claim is re-tested at its stated trigger "
        "**plus 15% impulse** (push force × 1.15, same duration), with only push time ±0.05 s and direction ±5° "
        "jittered across 5 seeded variations; holds if ≥ 4/5 fall. This tests whether the failure mode is real "
        "(a slightly stronger push of the same kind reliably topples the robot), not whether the exact boundary "
        "is robust. Fact check and cause check are carried over from v1. Held up = fact check ok and holds.", "",
        "| Run | Policy | Claims | Testable | Held up, v1 | Held up, v2 |",
        "|---|---|---|---|---|---|", *overall, "",
        "| Run | Policy | # | Claim | Fact check | Holds v1 | Holds v2 (+15% impulse) | Cause confirmed (v1) |",
        "|---|---|---|---|---|---|---|---|", *rows])


def load_json(path):
    with open(path) as f:
        return json.load(f)


def main():
    style()
    runs = list(RUNS)
    all_data = {run: load_run(run) for run in runs}
    outs = [chart_single(run, all_data[run]) for run in runs]
    outs.append(chart_side_by_side(runs, all_data))

    text = "# Agent vs random search\n\n" + "\n\n".join(summary_table(run, all_data[run]) for run in runs) + "\n"
    for section in (claims_section(), claims_section_v2()):
        if section:
            text += "\n" + section + "\n"
    with open(os.path.join(RES, "summary.md"), "w") as f:
        f.write(text)
    print(text)
    for o in outs:
        print(f"Wrote {o}")


if __name__ == "__main__":
    main()
