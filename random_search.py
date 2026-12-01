"""Random-search baseline: uniformly random scenarios in the red-team agent's ranges.

    python random_search.py --policy normal|weakened --seed N [--space full|push] [--n 30] [--tag NAME]

Writes one line per scenario to results/random_<policy>_seed<N>[_<tag>].jsonl.
--space push samples only push parameters (friction 1.0, no added mass).
"""

import argparse
import json
import os
import random

import harness


def sample_scenario(rng, space="full"):
    rngs, fixed = harness.SEARCH_SPACES[space]
    return {**{k: rng.uniform(lo, hi) for k, (lo, hi) in rngs.items()}, **fixed}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--policy", choices=["normal", "weakened"], required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--space", choices=list(harness.SEARCH_SPACES), default="full")
    ap.add_argument("--tag", default="", help="suffix for the output filename")
    args = ap.parse_args()

    rng = random.Random(args.seed)
    out_dir = os.path.join(harness.ROOT, "results")
    os.makedirs(out_dir, exist_ok=True)
    suffix = f"_{args.tag}" if args.tag else ""
    path = os.path.join(out_dir, f"random_{args.policy}_seed{args.seed}{suffix}.jsonl")
    weakened = args.policy == "weakened"

    falls = 0
    with open(path, "w") as f:
        for i in range(1, args.n + 1):
            scenario = sample_scenario(rng, args.space)
            result = harness.run(scenario, weakened=weakened)
            falls += result["fell"]
            f.write(json.dumps({"scenario_id": i, "seed": args.seed, "policy": args.policy,
                                "scenario": scenario, "result": result}) + "\n")
            print(f"#{i:>2} fell={result['fell']} t={result['time_to_fall_s']} tilt={result['max_tilt_deg']}")
    print(f"{falls}/{args.n} fell. Wrote {path}")


if __name__ == "__main__":
    main()
