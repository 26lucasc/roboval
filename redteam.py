"""LLM red-team loop: Claude proposes disturbance scenarios, the harness runs them.

    python redteam.py --policy normal|weakened [--space full|push] [--rounds 6] [--tag NAME]

--space full (default, run 2): push, friction and mass vary.
--space push (run 3): only push parameters vary; friction 1.0 and no added mass.

Each round sends SCENARIO_PROMPT plus every prior scenario/result, parses the JSON
reply (one retry on invalid JSON), clamps values to the allowed ranges, runs the 5
scenarios through harness.run() and appends them to results/agent_<policy>.jsonl.
After the last round, all results go to the analyst, whose report is saved to
results/report_<policy>.md. --tag adds a suffix to both filenames (for test runs).
"""

import argparse
import json
import os
import re

import anthropic
from dotenv import load_dotenv

import harness
from prompts import ANALYST_PROMPT, SCENARIO_PROMPT, SCENARIO_PROMPT_PUSH_ONLY

MODEL = "claude-sonnet-5-5"
SCENARIOS_PER_ROUND = 5
RESULTS_DIR = os.path.join(harness.ROOT, "results")

load_dotenv(os.path.join(harness.ROOT, ".env"))
client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the environment


class InvalidResponse(ValueError):
    pass


CALL_LOG = None  # set in main(): results/agent_<policy>_calls.jsonl
SPACE = "full"   # set in main(); selects ranges, fixed values and prompt
PROMPTS = {"full": SCENARIO_PROMPT, "push": SCENARIO_PROMPT_PUSH_ONLY}


def ranges():
    return harness.SEARCH_SPACES[SPACE][0]


def call_claude(system, messages, purpose):
    """One Messages API call. Returns (response, text). Logs which model answered."""
    response = client.beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        system=system,
        messages=messages,
        # Server-side fallback: if Sonnet 5.5 declines on policy grounds, the API
        # re-runs the request on a fallback model. response.model records who answered.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )
    if response.stop_reason == "refusal":
        raise RuntimeError(f"model refused: {response.stop_details}")
    if response.stop_reason == "max_tokens":
        raise RuntimeError("response hit max_tokens")
    text = "".join(b.text for b in response.content if b.type == "text")
    u = response.usage
    fell_back = response.model != MODEL or any(b.type == "fallback" for b in response.content)
    print(f"  [{response.model}{' (FALLBACK)' if fell_back else ''}] in={u.input_tokens} out={u.output_tokens}")
    if CALL_LOG:
        with open(CALL_LOG, "a") as f:
            f.write(json.dumps({"purpose": purpose, "requested_model": MODEL, "answered_by": response.model,
                                "fallback": fell_back, "request_id": response._request_id,
                                "input_tokens": u.input_tokens, "output_tokens": u.output_tokens}) + "\n")
    return response, text


def parse_round(text):
    """Extract {"hypothesis", "scenarios"} from the reply; raise InvalidResponse if malformed."""
    stripped = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    start, end = stripped.find("{"), stripped.rfind("}")
    if start < 0 or end < 0:
        raise InvalidResponse("no JSON object found")
    try:
        data = json.loads(stripped[start : end + 1])
    except json.JSONDecodeError as e:
        raise InvalidResponse(f"JSON decode error: {e}") from e
    if not isinstance(data.get("hypothesis"), str) or not data["hypothesis"].strip():
        raise InvalidResponse('missing string "hypothesis"')
    scenarios = data.get("scenarios")
    if not isinstance(scenarios, list) or len(scenarios) != SCENARIOS_PER_ROUND:
        raise InvalidResponse(f'"scenarios" must be a list of exactly {SCENARIOS_PER_ROUND} objects')
    for i, sc in enumerate(scenarios):
        if not isinstance(sc, dict):
            raise InvalidResponse(f"scenario {i} is not an object")
        missing = set(ranges()) - set(sc)
        if missing:
            raise InvalidResponse(f"scenario {i} missing keys: {sorted(missing)}")
        for k in ranges():
            if isinstance(sc[k], bool) or not isinstance(sc[k], (int, float)):
                raise InvalidResponse(f"scenario {i} key {k} is not a number")
    return data["hypothesis"].strip(), scenarios


def clamp(sc):
    """Keep only the searched keys, clamped to range, plus the space's fixed values.
    Other keys the model sends are ignored. Returns (scenario, clamped_keys)."""
    out, clamped = {}, []
    for k, (lo, hi) in ranges().items():
        v = float(sc[k])
        out[k] = min(max(v, lo), hi)
        if out[k] != v:
            clamped.append(k)
    out.update(harness.SEARCH_SPACES[SPACE][1])
    return out, clamped


def propose(history, rnd):
    """Ask Claude for one round; retry once on invalid JSON. Returns (hypothesis, scenarios, model)."""
    user = (
        "Previous scenarios and results (empty on the first round):\n"
        + json.dumps(history, indent=1)
        + "\n\nPropose the next round."
    )
    messages = [{"role": "user", "content": user}]
    response, text = call_claude(PROMPTS[SPACE], messages, f"round {rnd}")
    try:
        return (*parse_round(text), response.model)
    except InvalidResponse as e:
        print(f"  invalid response ({e}); retrying once")
        messages += [
            {"role": "assistant", "content": response.content},
            {"role": "user", "content": f"That response was invalid: {e}. Respond with JSON only, in the required format."},
        ]
        response, text = call_claude(PROMPTS[SPACE], messages, f"round {rnd} retry")
        return (*parse_round(text), response.model)  # a second failure raises


def analyst_input(records):
    rows = [
        {"scenario": r["scenario_id"], "round": r["round"], "hypothesis": r["hypothesis"],
         **r["scenario"],
         "push_impulse_Ns": round(r["scenario"]["push_force_N"] * r["scenario"]["push_duration_s"], 2),
         **{k: r["result"][k] for k in ("fell", "time_to_fall_s", "max_tilt_deg")}}
        for r in records
    ]
    return (
        "Setup: Unitree G1 12-DoF walking policy in MuJoCo, commanded to walk forward at 0.5 m/s. "
        "Each scenario is a deterministic 10 s episode. A fall is pelvis height < 0.4 m or torso tilt > 60 deg. "
        "Push direction is in the world frame (0 = forward, 90 = robot's left); the push is applied at the pelvis. "
        + ("friction_scale multiplies ground/foot friction; added_torso_mass_kg is added at the pelvis. "
           if SPACE == "full" else
           "Only the push was varied: every scenario has nominal friction (1.0) and no added mass. ")
        + "Max tilt over the episode is in degrees.\n\n"
        f"Results ({len(rows)} scenarios, chosen adaptively by a red-team agent):\n"
        + json.dumps(rows, indent=1)
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--policy", choices=["normal", "weakened"], required=True)
    ap.add_argument("--space", choices=list(harness.SEARCH_SPACES), default="full")
    ap.add_argument("--rounds", type=int, default=6)
    ap.add_argument("--tag", default="", help="suffix for output filenames, e.g. for test runs")
    args = ap.parse_args()

    suffix = f"_{args.tag}" if args.tag else ""
    os.makedirs(RESULTS_DIR, exist_ok=True)
    log_path = os.path.join(RESULTS_DIR, f"agent_{args.policy}{suffix}.jsonl")
    report_path = os.path.join(RESULTS_DIR, f"report_{args.policy}{suffix}.md")
    global CALL_LOG, SPACE
    SPACE = args.space
    CALL_LOG = os.path.join(RESULTS_DIR, f"agent_{args.policy}{suffix}_calls.jsonl")
    open(log_path, "w").close()  # start fresh
    open(CALL_LOG, "w").close()

    weakened = args.policy == "weakened"
    records, history = [], []
    for rnd in range(1, args.rounds + 1):
        print(f"Round {rnd}/{args.rounds}")
        hypothesis, proposed, model = propose(history, rnd)
        print(f"  hypothesis: {hypothesis}")
        for raw in proposed:
            scenario, clamped = clamp(raw)
            result = harness.run(scenario, weakened=weakened)
            rec = {
                "round": rnd,
                "scenario_id": len(records) + 1,
                "hypothesis": hypothesis,
                "scenario": scenario,
                "result": result,
                "policy": args.policy,
                "model": model,
            }
            if clamped:
                rec["clamped_keys"] = clamped
                rec["proposed"] = raw
            records.append(rec)
            with open(log_path, "a") as f:
                f.write(json.dumps(rec) + "\n")
            history.append({"scenario": rec["scenario_id"], "round": rnd, **scenario,
                            **{k: result[k] for k in ("fell", "time_to_fall_s", "max_tilt_deg")}})
            print(f"  #{rec['scenario_id']:>2} {scenario} -> fell={result['fell']} "
                  f"t={result['time_to_fall_s']} tilt={result['max_tilt_deg']}"
                  + (f" (clamped {clamped})" if clamped else ""))

    print("Analyst")
    _, report = call_claude(ANALYST_PROMPT, [{"role": "user", "content": analyst_input(records)}], "analyst")
    with open(report_path, "w") as f:
        f.write(report.strip() + "\n")
    print(f"Wrote {log_path}\nWrote {report_path}")


if __name__ == "__main__":
    main()
