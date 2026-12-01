"""Claim verification: does the analyst's report hold up against the simulator?

    python verify_claims.py --run run2|run3 --policy normal|weakened

Reads the existing report and results (never modifies them) and writes
results/claims_<run>_<policy>.json (+ _calls.jsonl with the model that answered).

1. Claim extraction (LLM, claude-sonnet-5-5): a verifier agent turns each failure mode
   in the report into a structured claim (cited scenarios, base scenario, claimed
   cause, quoted numbers, testable flag).
2. Fact check (code): cited scenarios exist and fell (contrast scenarios exist and
   survived), and every number the report quotes matches the log. Else "misreported".
3. Robustness re-test (code): 5 variations of the base scenario, each jittering
   force x U(0.9, 1.1), push_time + U(-0.2, 0.2) s and push_dir + U(-10, 10) deg
   together (seeded, so reruns match), everything else unchanged. HOLDS if >= 4/5 fall.
4. Cause check (code): base scenario once with the claimed cause set back to normal:
     friction_scale -> 1.0, added_torso_mass_kg -> 0,
     push / push_force_N / push_duration_s -> push force halved,
     push_dir_deg -> pushed from the opposite side (+180 deg),
     push_time_s -> shifted half a gait cycle (+0.4 s; the gait period is 0.8 s).
   CAUSE CONFIRMED if the robot then does not fall.
A claim "held up" if its fact check passed and it holds (>= 4/5).

Version 2 (--version v2) re-tests the SAME v1 claims (read from the v1 JSON, no new
LLM call) at their stated trigger plus 15% impulse: push force x 1.15 (duration
unchanged), with only push_time +- 0.05 s and push_dir +- 5 deg jittered (seeded).
Fact check and cause check are carried over from v1. Writes
results/claims_<run>_<policy>_v2.json; v1 output is left unchanged.
"""

import argparse
import json
import os
import random
import zlib

import harness
import redteam
from prompts import VERIFIER_PROMPT

RES = os.path.join(harness.ROOT, "results")
RUN_FILES = {
    "run2": {"space": "full", "results": "agent_{p}.jsonl", "report": "report_{p}.md"},
    "run3": {"space": "push", "results": "agent_{p}_run3.jsonl", "report": "report_{p}_run3.md"},
}
SCENARIO_KEYS = ["push_force_N", "push_dir_deg", "push_time_s", "push_duration_s",
                 "friction_scale", "added_torso_mass_kg"]
CAUSES = SCENARIO_KEYS + ["push"]
GAIT_PERIOD_S = 0.8
N_VARIATIONS, HOLD_THRESHOLD = 5, 4
# Absolute tolerance per field when comparing a quoted number with the log (reports round).
TOL = {"push_force_N": 0.51, "push_dir_deg": 0.51, "push_time_s": 0.051, "push_duration_s": 0.0051,
       "push_impulse_Ns": 0.051, "friction_scale": 0.0051, "added_torso_mass_kg": 0.051,
       "time_to_fall_s": 0.051, "max_tilt_deg": 0.51}


def load_records(path):
    with open(path) as f:
        return {r["scenario_id"]: r for r in map(json.loads, f) if r}


def log_value(rec, field):
    if field == "push_impulse_Ns":
        return rec["scenario"]["push_force_N"] * rec["scenario"]["push_duration_s"]
    if field in rec["scenario"]:
        return rec["scenario"][field]
    return rec["result"].get(field)


def close(field, quoted, actual):
    if actual is None or quoted is None:
        return quoted == actual
    return abs(float(quoted) - float(actual)) <= max(TOL.get(field, 0.051), 0.02 * abs(float(actual)))


def extract_claims(report, records):
    rows = [{"scenario": sid, **{k: r["scenario"][k] for k in SCENARIO_KEYS},
             "push_impulse_Ns": round(log_value(r, "push_impulse_Ns"), 3),
             **{k: r["result"][k] for k in ("fell", "time_to_fall_s", "max_tilt_deg")}}
            for sid, r in sorted(records.items())]
    user = f"REPORT:\n\n{report}\n\nRAW RESULTS:\n{json.dumps(rows, indent=1)}"
    messages = [{"role": "user", "content": user}]
    response, text = redteam.call_claude(VERIFIER_PROMPT, messages, "claim extraction")
    try:
        return parse_claims(text)
    except ValueError as e:
        print(f"  invalid response ({e}); retrying once")
        messages += [{"role": "assistant", "content": response.content},
                     {"role": "user", "content": f"That response was invalid: {e}. Respond with JSON only."}]
        _, text = redteam.call_claude(VERIFIER_PROMPT, messages, "claim extraction retry")
        return parse_claims(text)


def parse_claims(text):
    s = text.strip()
    start, end = s.find("{"), s.rfind("}")
    if start < 0 or end < 0:
        raise ValueError("no JSON object found")
    data = json.loads(s[start : end + 1])
    claims = data.get("claims")
    if not isinstance(claims, list):
        raise ValueError('"claims" must be a list')
    for i, c in enumerate(claims):
        for k in ("claim", "cited_scenarios", "claimed_cause", "testable"):
            if k not in c:
                raise ValueError(f"claim {i} missing {k}")
        if c["claimed_cause"] not in CAUSES:
            raise ValueError(f"claim {i} claimed_cause {c['claimed_cause']!r} not in {CAUSES}")
    return claims


def fact_check(claim, records):
    issues = []
    for sid in claim.get("cited_scenarios") or []:
        if sid not in records:
            issues.append(f"scenario {sid} does not exist")
        elif not records[sid]["result"]["fell"]:
            issues.append(f"scenario {sid} cited as a fall but survived")
    for sid in claim.get("contrast_scenarios") or []:
        if sid not in records:
            issues.append(f"scenario {sid} does not exist")
        elif records[sid]["result"]["fell"]:
            issues.append(f"scenario {sid} cited as surviving but fell")
    for q in claim.get("quoted_values") or []:
        sid, field, val = q.get("scenario"), q.get("field"), q.get("value")
        if sid not in records:
            issues.append(f"quoted value for nonexistent scenario {sid}")
            continue
        actual = log_value(records[sid], field)
        if not close(field, val, actual):
            issues.append(f"scenario {sid} {field}: report says {val}, log says "
                          f"{round(actual, 3) if isinstance(actual, float) else actual}")
    return {"status": "misreported" if issues else "ok", "issues": issues}


def extraction_issues(claim, records):
    """Mistakes by the verifier LLM itself (not counted against the report)."""
    out = []
    bid = claim.get("base_scenario_id")
    if bid is None:
        return out
    if bid not in records:
        return [f"base_scenario_id {bid} does not exist"]
    for k, v in (claim.get("base_scenario") or {}).items():
        if k in SCENARIO_KEYS and not close(k, v, records[bid]["scenario"][k]):
            out.append(f"base_scenario.{k} copied as {v}, log has {records[bid]['scenario'][k]}")
    cited = [s for s in claim.get("cited_scenarios") or [] if s in records]
    if cited:
        mildest = min(cited, key=lambda s: log_value(records[s], "push_impulse_Ns"))
        if log_value(records[mildest], "push_impulse_Ns") < log_value(records[bid], "push_impulse_Ns") - 1e-9:
            out.append(f"base scenario {bid} is not the mildest cited (#{mildest} is)")
    return out


def simulate(scenario, weakened):
    result, _ = harness._simulate(harness.full_scenario(scenario), weakened, record=False)
    return result


def clamp_push(sc, ranges):
    lo, hi = harness.SCENARIO_RANGES["push_force_N"]
    sc["push_force_N"] = min(max(sc["push_force_N"], lo), hi)
    lo, hi = harness.SCENARIO_RANGES["push_time_s"]
    sc["push_time_s"] = min(max(sc["push_time_s"], lo), hi)
    sc["push_dir_deg"] = sc["push_dir_deg"] % 360.0
    return sc


def robustness(base, weakened, seed):
    rng = random.Random(seed)
    variants = []
    for _ in range(N_VARIATIONS):
        sc = dict(base)
        sc["push_force_N"] *= rng.uniform(0.9, 1.1)
        sc["push_time_s"] += rng.uniform(-0.2, 0.2)
        sc["push_dir_deg"] += rng.uniform(-10.0, 10.0)
        sc = clamp_push(sc, harness.SCENARIO_RANGES)
        r = simulate(sc, weakened)
        variants.append({"scenario": sc, "fell": r["fell"], "max_tilt_deg": r["max_tilt_deg"]})
    falls = sum(v["fell"] for v in variants)
    return {"variants": variants, "falls": falls, "n": N_VARIATIONS, "holds": falls >= HOLD_THRESHOLD}


V2_IMPULSE_SCALE, V2_TIME_JITTER_S, V2_DIR_JITTER_DEG = 1.15, 0.05, 5.0


def robustness_v2(base, weakened, seed):
    rng = random.Random(seed)
    variants = []
    for _ in range(N_VARIATIONS):
        sc = dict(base)
        sc["push_force_N"] *= V2_IMPULSE_SCALE
        sc["push_time_s"] += rng.uniform(-V2_TIME_JITTER_S, V2_TIME_JITTER_S)
        sc["push_dir_deg"] += rng.uniform(-V2_DIR_JITTER_DEG, V2_DIR_JITTER_DEG)
        sc = clamp_push(sc, harness.SCENARIO_RANGES)
        r = simulate(sc, weakened)
        variants.append({"scenario": sc, "fell": r["fell"], "max_tilt_deg": r["max_tilt_deg"]})
    falls = sum(v["fell"] for v in variants)
    return {"variants": variants, "falls": falls, "n": N_VARIATIONS, "holds": falls >= HOLD_THRESHOLD,
            "impulse_scale": V2_IMPULSE_SCALE, "time_jitter_s": V2_TIME_JITTER_S, "dir_jitter_deg": V2_DIR_JITTER_DEG}


def main_v2(args):
    v1_path = os.path.join(RES, f"claims_{args.run}_{args.policy}.json")
    with open(v1_path) as f:
        v1 = json.load(f)
    records = load_records(os.path.join(RES, v1["results"]))
    weakened = args.policy == "weakened"
    claims = []
    for i, c1 in enumerate(v1["claims"], 1):
        c = {k: c1[k] for k in ("claim", "cited_scenarios", "base_scenario_id", "claimed_cause", "testable",
                                "fact_check", "cause_check") if k in c1}
        c["robustness_v1"] = c1["robustness"]
        c["robustness"] = None
        if c1["robustness"] is None:  # untestable / no falling base in v1: same in v2
            c["skipped"] = c1.get("skipped", "not tested in v1")
        else:
            base_rec = records[c1["base_scenario_id"]]
            base = {k: base_rec["scenario"][k] for k in SCENARIO_KEYS}
            seed = zlib.crc32(f"v2-{args.run}-{args.policy}-{i}".encode())
            c["robustness"] = robustness_v2(base, weakened, seed)
        c["held_up"] = bool(c["fact_check"]["status"] == "ok" and c["robustness"] and c["robustness"]["holds"])
        rb, r1 = c["robustness"], c["robustness_v1"]
        print(f"  [{i}] holds v1={f'{r1['falls']}/{r1['n']}' if r1 else '-'} v2={f'{rb['falls']}/{rb['n']}' if rb else '-'}"
              f" | {c['claim'][:90]}")
        claims.append(c)
    out_path = os.path.join(RES, f"claims_{args.run}_{args.policy}_v2.json")
    with open(out_path, "w") as f:
        json.dump({**{k: v1[k] for k in ("run", "policy", "space", "report", "results", "weakened_delay_ms")},
                   "version": "v2", "based_on": os.path.basename(v1_path), "claims": claims}, f, indent=1)
    held = sum(c["held_up"] for c in claims)
    print(f"{held}/{len(claims)} claims held up (v2). Wrote {out_path}")


def cause_check(base, cause, weakened):
    sc = dict(base)
    if cause == "friction_scale":
        sc["friction_scale"], what = 1.0, "friction set to 1.0"
    elif cause == "added_torso_mass_kg":
        sc["added_torso_mass_kg"], what = 0.0, "added mass set to 0"
    elif cause in ("push", "push_force_N", "push_duration_s"):
        sc["push_force_N"], what = base["push_force_N"] / 2, "push force halved"
    elif cause == "push_dir_deg":
        sc["push_dir_deg"], what = (base["push_dir_deg"] + 180.0) % 360.0, "push from the opposite side (+180 deg)"
    elif cause == "push_time_s":
        t = base["push_time_s"] + GAIT_PERIOD_S / 2
        sc["push_time_s"] = t if t <= 8.0 else base["push_time_s"] - GAIT_PERIOD_S / 2
        what = "push shifted half a gait cycle (0.4 s)"
    if all(abs(sc[k] - base[k]) < 1e-9 for k in SCENARIO_KEYS):
        return {"reset": what, "scenario": sc, "fell": None, "confirmed": None,
                "note": "n/a: base scenario already has the normal value"}
    r = simulate(sc, weakened)
    return {"reset": what, "scenario": sc, "fell": r["fell"], "max_tilt_deg": r["max_tilt_deg"],
            "confirmed": not r["fell"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", choices=list(RUN_FILES), required=True)
    ap.add_argument("--policy", choices=["normal", "weakened"], required=True)
    ap.add_argument("--version", choices=["v1", "v2"], default="v1")
    args = ap.parse_args()
    if args.version == "v2":
        return main_v2(args)

    files = RUN_FILES[args.run]
    results_path = os.path.join(RES, files["results"].format(p=args.policy))
    report_path = os.path.join(RES, files["report"].format(p=args.policy))
    records = load_records(results_path)
    with open(report_path) as f:
        report = f.read()
    weakened = args.policy == "weakened"
    out_path = os.path.join(RES, f"claims_{args.run}_{args.policy}.json")
    redteam.CALL_LOG = out_path.replace(".json", "_calls.jsonl")
    open(redteam.CALL_LOG, "w").close()

    print(f"Extracting claims from {os.path.basename(report_path)}")
    claims = extract_claims(report, records)
    for i, c in enumerate(claims, 1):
        c["fact_check"] = fact_check(c, records)
        c["extraction_issues"] = extraction_issues(c, records)
        bid = c.get("base_scenario_id")
        base_rec = records.get(bid)
        c["robustness"] = c["cause_check"] = None
        if not c["testable"]:
            c["skipped"] = "not testable"
        elif base_rec is None:
            c["skipped"] = "no valid base scenario"
        elif not base_rec["result"]["fell"]:
            c["skipped"] = f"base scenario {bid} did not fall in the log"
        else:
            base = {k: base_rec["scenario"][k] for k in SCENARIO_KEYS}  # log values are authoritative
            c["reproduced"] = simulate(base, weakened)["fell"] == base_rec["result"]["fell"]
            seed = zlib.crc32(f"{args.run}-{args.policy}-{i}".encode())
            c["robustness"] = robustness(base, weakened, seed)
            c["cause_check"] = cause_check(base, c["claimed_cause"], weakened)
        c["held_up"] = bool(c["fact_check"]["status"] == "ok" and c["robustness"] and c["robustness"]["holds"])
        rb = c["robustness"]
        cc = c["cause_check"]
        print(f"  [{i}] fact={c['fact_check']['status']} holds={f'{rb['falls']}/{rb['n']}' if rb else '-'} "
              f"cause({c['claimed_cause']})={cc['confirmed'] if cc else '-'} | {c['claim'][:90]}")

    with open(out_path, "w") as f:
        json.dump({"run": args.run, "policy": args.policy, "space": files["space"],
                   "report": os.path.basename(report_path), "results": os.path.basename(results_path),
                   "weakened_delay_ms": harness.WEAKENED_DELAY_MS if weakened else 0,
                   "claims": claims}, f, indent=1)
    held = sum(c["held_up"] for c in claims)
    print(f"{held}/{len(claims)} claims held up. Wrote {out_path}")


if __name__ == "__main__":
    main()
