"""Build the static RoboVal results site in docs/ (GitHub Pages, no build step).

    python build_site.py [--videos] [--url https://<user>.github.io/<repo>/]

Reads results/ and writes:
  docs/data.js           window.ROBOVAL = {...}: hero numbers, report cards (run 3),
                         round-by-round agent timeline, scatter points, result tables,
                         claim verification v1/v2, video captions
  docs/videos/*.mp4/.jpg (with --videos) fall videos re-rendered from the simulator
                         at 480x360 H.264, plus a poster frame each
  docs/qr.png            (with --url) QR code for the live site, for the poster

docs/index.html, docs/style.css and docs/app.js are static and hand-written; they only
read window.ROBOVAL, so rerunning this script refreshes every number on the site.
"""

import argparse
import html
import json
import os
import re

import plot

ROOT = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(ROOT, "results")
DOCS = os.path.join(ROOT, "docs")
POLICIES = ["normal", "weakened"]
SEEDS = [1, 2, 3]

# Fall videos: (file stem, policy, source log, scenario id, caption). The exact scenario
# is loaded from the log (rounded values can flip a boundary case) and re-rendered.
VIDEOS = [
    ("normal_agent_mildest", "normal", "agent_normal_run3.jsonl", 26,
     "Normal policy, the mildest fall the agent found: 95 N for 0.3 s, shoving it to its left (28.5 N·s)."),
    ("weakened_agent_mildest", "weakened", "agent_weakened_run3.jsonl", 13,
     "Weakened policy, the mildest fall the agent found: 100 N for 0.15 s (15 N·s)."),
    ("normal_agent_short_hard", "normal", "agent_normal_run3.jsonl", 6,
     "Normal policy, a short hard shove: 300 N for 0.1 s (30 N·s)."),
    ("weakened_agent_phase", "weakened", "agent_weakened_run3.jsonl", 28,
     "Weakened policy, the same 15 N·s push landing 0.15 s later in the gait. It still falls."),
    ("weakened_low_friction", "weakened", "agent_weakened.jsonl", 17,
     "Weakened policy on slippery ground (run 2, friction 0.5): 130 N for 0.1 s (13 N·s)."),
    ("weakened_random_mildest", "weakened", "random_weakened_seed3_run3.jsonl", 28,
     "Random search's mildest weakened-policy fall: a diagonal push late in the episode (17 N·s)."),
]


# Editor's notes shown under a report card (the analyst's text itself is never edited).
# Each note is only shown while its trigger text is still in the report.
EDITOR_NOTES = {
    "weakened": ("The grade is a floor on this search",
                 "Note: the analyst wrote 'floor'; since the true minimum could be lower, this grade is "
                 "actually a ceiling. Our claim verifier doesn't check wording, so this AI error slipped through."),
}


def load_jsonl(path):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def load_json(path):
    with open(path) as f:
        return json.load(f)


# ---------------------------------------------------------------- markdown -> html
def inline(text):
    t = html.escape(text, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", t)
    return t


def md_to_html(md):
    """Small Markdown subset used by the analyst reports: headings, nested lists,
    tables, bold/italic/code, paragraphs."""
    out, para, list_stack, table = [], [], [], []

    def flush_para():
        if para:
            out.append(f"<p>{inline(' '.join(para))}</p>")
            para.clear()

    def close_lists(to_depth=0):
        while len(list_stack) > to_depth:
            out.append(f"</li></{list_stack.pop()[0]}>")

    def flush_table():
        if not table:
            return
        rows = [[c.strip() for c in r.strip().strip("|").split("|")] for r in table
                if not re.match(r"^\s*\|?\s*:?-{2,}", r)]
        head, body = rows[0], rows[1:]
        out.append('<div class="table-wrap"><table><thead><tr>' + "".join(f"<th>{inline(c)}</th>" for c in head)
                   + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>"
                                                       for r in body) + "</tbody></table></div>")
        table.clear()

    for raw in md.splitlines():
        line = raw.rstrip()
        if line.strip().startswith("|"):
            flush_para(); close_lists(); table.append(line); continue
        flush_table()
        m = re.match(r"^(\s*)([-*]|\d+[.)])\s+(.*)$", line)
        if m:
            flush_para()
            depth = len(m.group(1).replace("\t", "  ")) // 2 + 1
            kind = "ol" if m.group(2)[0].isdigit() else "ul"
            if depth > len(list_stack):
                while depth > len(list_stack):
                    out.append(f"<{kind}><li>")
                    list_stack.append((kind,))
            else:
                close_lists(depth)
                out.append("</li><li>")
            out.append(inline(m.group(3)))
            continue
        h = re.match(r"^(#{1,6})\s+(.*)$", line)
        if h:
            flush_para(); close_lists()
            lvl = min(len(h.group(1)) + 2, 6)
            out.append(f"<h{lvl}>{inline(h.group(2))}</h{lvl}>")
        elif not line.strip():
            flush_para(); close_lists()
        elif list_stack and raw.startswith(" "):
            out.append(" " + inline(line.strip()))
        else:
            close_lists(); para.append(line.strip())
    flush_para(); close_lists(); flush_table()
    return "\n".join(out)


def split_sections(md):
    """Split a report on '## ' headings -> [(heading, body)]."""
    parts = re.split(r"^##\s+", md, flags=re.M)
    return [(p.split("\n", 1)[0].strip(), p.split("\n", 1)[1] if "\n" in p else "") for p in parts[1:]]


def report_card(policy):
    md = open(os.path.join(RES, f"report_{policy}_run3.md")).read()
    sections = split_sections(md)
    find = lambda *keys: next(((h, b) for h, b in sections if any(k in h.lower() for k in keys)), (None, ""))
    gh, gb = find("grade")
    fh, fb = find("failure")
    wh, wb = find("warning")
    m = re.search(r"(\d)\s*/\s*5", gh or "") or re.search(r"(\d)\s*/\s*5", gb)
    wtext = re.sub(r"[\"“”*]", "", wb).strip()
    wm = re.search(r"Simulation results only\..*?physical robot\.", wtext, flags=re.S)
    warning = wm.group(0) if wm else wtext
    extra = (wtext[: wm.start()] + wtext[wm.end():]).strip() if wm else ""
    return {"policy": policy, "grade": int(m.group(1)) if m else None,
            "grade_heading": re.sub(r"[*#]", "", gh or "").strip(),
            "grade_html": md_to_html(gb.strip()), "failures_html": md_to_html(fb.strip()),
            "warning": warning, "warning_extra": extra,
            "editor_note": EDITOR_NOTES[policy][1] if policy in EDITOR_NOTES and EDITOR_NOTES[policy][0] in md else None}


# ---------------------------------------------------------------- data
def scen(r):
    s, res = r["scenario"], r["result"]
    return {"id": r["scenario_id"], "force": round(s["push_force_N"], 1), "dir": round(s["push_dir_deg"], 1),
            "time": round(s["push_time_s"], 2), "dur": round(s["push_duration_s"], 3),
            "impulse": round(s["push_force_N"] * s["push_duration_s"], 2),
            "friction": s["friction_scale"], "mass": s["added_torso_mass_kg"],
            "fell": res["fell"], "ttf": res["time_to_fall_s"], "tilt": res["max_tilt_deg"]}


def timeline(policy):
    rounds = {}
    for r in load_jsonl(os.path.join(RES, f"agent_{policy}_run3.jsonl")):
        rd = rounds.setdefault(r["round"], {"round": r["round"], "hypothesis": r["hypothesis"], "scenarios": []})
        rd["scenarios"].append(scen(r))
    return [rounds[k] for k in sorted(rounds)]


def scatter(policy):
    agent = [scen(r) for r in load_jsonl(os.path.join(RES, f"agent_{policy}_run3.jsonl"))]
    rand = []
    for s in SEEDS:
        for r in load_jsonl(os.path.join(RES, f"random_{policy}_seed{s}_run3.jsonl")):
            rand.append({**scen(r), "seed": s})
    return {"agent": agent, "random": rand}


def results_tables():
    out = {}
    for run in plot.RUNS:
        agent, rand = plot.load_run(run)
        rows = []
        for p in POLICIES:
            a = agent[p]
            rows.append({"policy": p, "method": "Claude agent", "falls": a["falls"], "first_fall": a["first_fall"],
                         "mildest": a["mildest_impulse"], "mildest_any": a["mildest_any"],
                         "truth": plot.GROUND_TRUTH_NS[p]})
            mean = lambda k: (lambda v: sum(v) / len(v) if v else None)([m[k] for m in rand[p] if m[k] is not None])
            rows.append({"policy": p, "method": "Random search", "falls": mean("falls"),
                         "first_fall": mean("first_fall"), "mildest": mean("mildest_impulse"),
                         "mildest_any": mean("mildest_any"), "truth": plot.GROUND_TRUTH_NS[p],
                         "seeds": {k: [m[k] for m in rand[p]] for k in ("falls", "first_fall", "mildest_impulse")}})
        out[run] = {"title": plot.RUNS[run]["title"], "rows": rows}
    return out


def claims_tables():
    rows, overall = [], []
    for run in plot.RUNS:
        for p in POLICIES:
            v1p = os.path.join(RES, f"claims_{run}_{p}.json")
            v2p = os.path.join(RES, f"claims_{run}_{p}_v2.json")
            if not (os.path.exists(v1p) and os.path.exists(v2p)):
                continue
            v1, v2 = load_json(v1p)["claims"], load_json(v2p)["claims"]
            for i, (c1, c2) in enumerate(zip(v1, v2), 1):
                r1, r2, cc = c1["robustness"], c2["robustness"], c1["cause_check"]
                rows.append({"run": run, "policy": p, "n": i,
                             "claim": re.sub(r"[*]", "", c1["claim"]).strip(),
                             "fact": c1["fact_check"]["status"], "fact_issues": c1["fact_check"]["issues"],
                             "v1": f"{r1['falls']}/{r1['n']}" if r1 else None, "v1_holds": bool(r1 and r1["holds"]),
                             "v2": f"{r2['falls']}/{r2['n']}" if r2 else None, "v2_holds": bool(r2 and r2["holds"]),
                             "cause": c1["claimed_cause"],
                             "cause_confirmed": None if cc is None else cc["confirmed"],
                             "cause_reset": cc["reset"] if cc else None})
            n = len(v1)
            overall.append({"run": run, "policy": p, "claims": n,
                            "testable": sum(c["robustness"] is not None for c in v1),
                            "fact_ok": sum(c["fact_check"]["status"] == "ok" for c in v1),
                            "held_v1": sum(c["held_up"] for c in v1), "held_v2": sum(c["held_up"] for c in v2)})
    return {"rows": rows, "overall": overall}


def hero(tables):
    rows = {(r["policy"], r["method"].split()[0]): r for r in tables["run3"]["rows"]}
    return {p: {"agent": rows[(p, "Claude")]["mildest"], "random": rows[(p, "Random")]["mildest"],
                "truth": plot.GROUND_TRUTH_NS[p]} for p in POLICIES}


# ---------------------------------------------------------------- videos + qr
def render_videos():
    import imageio.v2 as imageio
    import harness

    vdir = os.path.join(DOCS, "videos")
    os.makedirs(vdir, exist_ok=True)
    harness.VIDEO_W, harness.VIDEO_H = 480, 360
    for stem, policy, log, sid, _ in VIDEOS:
        rec = next(r for r in load_jsonl(os.path.join(RES, log)) if r["scenario_id"] == sid)
        sc = rec["scenario"]
        full = harness.full_scenario(sc)
        result, frames = harness._simulate(full, policy == "weakened", record=True)
        if not result["fell"]:
            raise RuntimeError(f"{stem}: expected a fall, got {result}")
        path = os.path.join(vdir, f"{stem}.mp4")
        imageio.mimwrite(path, frames, fps=harness.VIDEO_FPS, codec="libx264", macro_block_size=8,
                         ffmpeg_params=["-crf", "28", "-preset", "slow",
                                        "-movflags", "+faststart"])
        push_frame = int(sc["push_time_s"] * harness.VIDEO_FPS)
        imageio.imwrite(os.path.join(vdir, f"{stem}.jpg"), frames[min(push_frame, len(frames) - 1)], quality=80)
        size = os.path.getsize(path) / 1e6
        print(f"  {stem}.mp4  {size:.2f} MB  fell at {result['time_to_fall_s']} s")
        if size >= 2.0:
            raise RuntimeError(f"{stem}.mp4 is {size:.2f} MB (limit 2 MB)")


def make_qr(url):
    import segno

    qr = segno.make(url, error="m")
    path = os.path.join(DOCS, "qr.png")
    qr.save(path, scale=20, border=4)  # ~ 700+ px, crisp for print
    print(f"  wrote {path} -> {url}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--videos", action="store_true", help="re-render the fall videos into docs/videos/")
    ap.add_argument("--url", help="live site URL; writes docs/qr.png")
    args = ap.parse_args()
    os.makedirs(DOCS, exist_ok=True)

    tables = results_tables()
    data = {
        "hero": hero(tables),
        "reports": [report_card(p) for p in POLICIES],
        "timeline": {p: timeline(p) for p in POLICIES},
        "scatter": {p: scatter(p) for p in POLICIES},
        "truth": plot.GROUND_TRUTH_NS,
        "results": tables,
        "claims": claims_tables(),
        "videos": [{"file": f"videos/{stem}.mp4", "poster": f"videos/{stem}.jpg", "policy": pol,
                    "source": f"{log.replace('.jsonl', '')}, scenario {sid}", "caption": cap}
                   for stem, pol, log, sid, cap in VIDEOS],
        "weakened_delay_ms": 50,
        "model": "claude-sonnet-5-5",
    }
    with open(os.path.join(DOCS, "data.js"), "w") as f:
        f.write("// Generated by build_site.py from results/. Do not edit by hand.\n")
        f.write("window.ROBOVAL = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n")
    open(os.path.join(DOCS, ".nojekyll"), "w").close()
    print(f"  wrote docs/data.js ({os.path.getsize(os.path.join(DOCS, 'data.js')) / 1e3:.0f} kB)")
    if args.videos:
        render_videos()
    if args.url:
        make_qr(args.url)


if __name__ == "__main__":
    main()
