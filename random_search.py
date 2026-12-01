"""Random-search baseline: uniformly random scenarios in the red-team agent's ranges.

    python random_search.py --policy normal|weakened --seed N [--n 30]

Writes one line per scenario to results/random_<policy>_seed<N>.jsonl.
"""

import argparse
import json
import os
import random

import harness


def sample_scenario(rng):
    return {k: rng.uniform(lo, hi) for k, (lo, hi) in harness.SCENARIO_RANGES.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--policy", choices=["normal", "weakened"], required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--n", type=int, default=30)
    args = ap.parse_args()

    rng = random.Random(args.seed)
    out_dir = os.path.join(harness.ROOT, "results")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"random_{args.policy}_seed{args.seed}.jsonl")
    weakened = args.policy == "weakened"

    falls = 0
    with open(path, "w") as f:
        for i in range(1, args.n + 1):
            scenario = sample_scenario(rng)
            result = harness.run(scenario, weakened=weakened)
            falls += result["fell"]
            f.write(json.dumps({"scenario_id": i, "seed": args.seed, "policy": args.policy,
                                "scenario": scenario, "result": result}) + "\n")
            print(f"#{i:>2} fell={result['fell']} t={result['time_to_fall_s']} tilt={result['max_tilt_deg']}")
    print(f"{falls}/{args.n} fell. Wrote {path}")


if __name__ == "__main__":
    main()
