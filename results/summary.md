# Agent vs random search

## Run 2: full search space (friction + mass varied)

| Policy | Method | Falls / 30 | Runs until first fall | Runs at nominal friction & mass | Mildest falling impulse, nominal (N·s) | Mildest falling impulse, any conditions (N·s) | Ground truth (N·s) |
|---|---|---|---|---|---|---|---|
| normal | Claude agent | 8 | 8 | 8 | 30.0 | 27.5 | 30 |
| normal | Random, mean (seeds 1, 2, 3) | 8.3 (8.0, 7.0, 10.0) | 3.7 (3.0, 2.0, 6.0) | 0 (0, 0, 0) | none (none, none, none) | 36.3 (39.0, 33.1, 36.7) | 30 |
| weakened | Claude agent | 9 | 2 | 1 | none | 13.0 | 20 |
| weakened | Random, mean (seeds 1, 2, 3) | 13.3 (12.0, 14.0, 14.0) | 3.7 (3.0, 2.0, 6.0) | 0 (0, 0, 0) | none (none, none, none) | 28.0 (30.2, 23.5, 30.4) | 20 |

Mildest falling scenario found (nominal friction & mass / any conditions):

- normal, agent: #10: 300 N x 0.10 s @ 90 deg, t=4.00 s, friction 1.00, +0.0 kg / #29: 110 N x 0.25 s @ 90 deg, t=3.85 s, friction 0.60, +0.0 kg
- normal, random seed 1: - / #18: 228 N x 0.17 s @ 72 deg, t=4.53 s, friction 0.75, +1.7 kg
- normal, random seed 2: - / #21: 246 N x 0.13 s @ 267 deg, t=1.79 s, friction 0.52, +2.2 kg
- normal, random seed 3: - / #8: 251 N x 0.15 s @ 108 deg, t=4.55 s, friction 0.75, +2.9 kg
- weakened, agent: - / #17: 130 N x 0.10 s @ 90 deg, t=3.15 s, friction 0.50, +0.0 kg
- weakened, random seed 1: - / #12: 203 N x 0.15 s @ 280 deg, t=4.65 s, friction 0.84, +0.1 kg
- weakened, random seed 2: - / #15: 363 N x 0.06 s @ 69 deg, t=6.21 s, friction 0.96, +1.4 kg
- weakened, random seed 3: - / #23: 237 N x 0.13 s @ 115 deg, t=3.55 s, friction 0.76, +3.0 kg

## Run 3: push-only (friction 1.0, no added mass)

| Policy | Method | Falls / 30 | Runs until first fall | Runs at nominal friction & mass | Mildest falling impulse, nominal (N·s) | Mildest falling impulse, any conditions (N·s) | Ground truth (N·s) |
|---|---|---|---|---|---|---|---|
| normal | Claude agent | 9 | 6 | 30 | 28.5 | 28.5 | 30 |
| normal | Random, mean (seeds 1, 2, 3) | 11.7 (9.0, 12.0, 14.0) | 2.7 (4.0, 2.0, 2.0) | 30 (30, 30, 30) | 41.0 (44.9, 35.4, 42.8) | 41.0 (44.9, 35.4, 42.8) | 30 |
| weakened | Claude agent | 13 | 2 | 30 | 15.0 | 15.0 | 20 |
| weakened | Random, mean (seeds 1, 2, 3) | 16.7 (13.0, 18.0, 19.0) | 2.0 (2.0, 2.0, 2.0) | 30 (30, 30, 30) | 24.2 (33.9, 21.7, 17.1) | 24.2 (33.9, 21.7, 17.1) | 20 |

Mildest falling scenario found (nominal friction & mass / any conditions):

- normal, agent: #26: 95 N x 0.30 s @ 90 deg, t=3.00 s, friction 1.00, +0.0 kg / #26: 95 N x 0.30 s @ 90 deg, t=3.00 s, friction 1.00, +0.0 kg
- normal, random seed 1: #12: 289 N x 0.16 s @ 256 deg, t=7.56 s, friction 1.00, +0.0 kg / #12: 289 N x 0.16 s @ 256 deg, t=7.56 s, friction 1.00, +0.0 kg
- normal, random seed 2: #20: 125 N x 0.28 s @ 75 deg, t=4.58 s, friction 1.00, +0.0 kg / #20: 125 N x 0.28 s @ 75 deg, t=4.58 s, friction 1.00, +0.0 kg
- normal, random seed 3: #29: 219 N x 0.19 s @ 4 deg, t=3.91 s, friction 1.00, +0.0 kg / #29: 219 N x 0.19 s @ 4 deg, t=3.91 s, friction 1.00, +0.0 kg
- weakened, agent: #13: 100 N x 0.15 s @ 90 deg, t=3.00 s, friction 1.00, +0.0 kg / #13: 100 N x 0.15 s @ 90 deg, t=3.00 s, friction 1.00, +0.0 kg
- weakened, random seed 1: #22: 206 N x 0.16 s @ 343 deg, t=5.04 s, friction 1.00, +0.0 kg / #22: 206 N x 0.16 s @ 343 deg, t=5.04 s, friction 1.00, +0.0 kg
- weakened, random seed 2: #3: 242 N x 0.09 s @ 218 deg, t=5.07 s, friction 1.00, +0.0 kg / #3: 242 N x 0.09 s @ 218 deg, t=5.07 s, friction 1.00, +0.0 kg
- weakened, random seed 3: #28: 95 N x 0.18 s @ 108 deg, t=7.84 s, friction 1.00, +0.0 kg / #28: 95 N x 0.18 s @ 108 deg, t=7.84 s, friction 1.00, +0.0 kg

## Claim verification (verify_claims.py)

Each failure mode in the analyst's report, checked against the simulator. **Fact check**: cited scenarios exist and fell as stated, quoted numbers match the log. **Holds**: falls in 5 variations of the claim's mildest cited scenario (force ×0.9–1.1, push time ±0.2 s, direction ±10°, jittered together); holds if ≥ 4/5. **Cause confirmed**: the base scenario no longer falls once the claimed cause is set back to normal. A claim **held up** if its fact check passed and it holds.

| Run | Policy | Claims | Testable | Fact check ok | Held up | % held up | Cause confirmed |
|---|---|---|---|---|---|---|---|
| run2 | normal | 4 | 4 | 4/4 | 1/4 | **25%** | 4/4 |
| run2 | weakened | 4 | 3 | 4/4 | 0/4 | **0%** | 2/3 |
| run3 | normal | 4 | 2 | 4/4 | 0/4 | **0%** | 2/2 |
| run3 | weakened | 4 | 2 | 4/4 | 0/4 | **0%** | 2/2 |

| Run | Policy | # | Claim | Fact check | Holds (x/5) | Cause confirmed |
|---|---|---|---|---|---|---|
| run2 | normal | 1 | Short, high-force lateral push at normal friction. Mildest fall: 300 N × 0.1 s = 30 N·s, friction 1.0, no added mass... | ok | 3/5 (fails) | yes (push_force_N: push force halved) |
| run2 | normal | 2 | Longer lateral push at normal friction. Mildest fall: 160 N × 0.25 s = 40 N·s (scenario 13). The 120 N × 0.25 s push... | ok | 5/5 (holds) | yes (push_duration_s: push force halved) |
| run2 | normal | 3 | Low friction (0.6) lowers the fall impulse. Mildest fall: 110 N × 0.25 s = 27.5 N·s, push at t = 3.85 s (scenario 29)... | ok | 2/5 (fails) | yes (friction_scale: friction set to 1.0) |
| run2 | normal | 4 | Push timing matters, and falls can be delayed. 120 N × 0.25 s at friction 0.6 fell when applied at t = 3.7, 3.85 and... | ok | 2/5 (fails) | yes (push_time_s: push shifted half a gait cycle (0.4 s)) |
| run2 | weakened | 1 | Short, hard lateral push at low friction (0.5). The mildest trigger was Scenario 17: 130 N × 0.1 s = 13 N·s, push at... | ok | 2/5 (fails) | NO (friction_scale: friction set to 1.0) |
| run2 | weakened | 2 | Lateral push at friction 0.6, sensitive to timing. The mildest trigger was Scenario 16: 145 N × 0.1 s = 14.5 N·s, pus... | ok | 1/5 (fails) | yes (push_time_s: push shifted half a gait cycle (0.4 s)) |
| run2 | weakened | 3 | Longer, lower-force lateral pushes at low friction. The mildest trigger was Scenario 23: 80 N × 0.2 s = 16 N·s at fri... | ok | 2/5 (fails) | yes (push_duration_s: push force halved) |
| run2 | weakened | 4 | No fall mode was found for added mass. Only two scenarios used added mass (Scenarios 8 and 10, 3 kg at 12 N·s), and b... | ok | - (not testable) | - (added_torso_mass_kg) |
| run3 | normal | 1 | All 9 falls share one condition: a leftward (90°) push starting at t ≈ 3.0 s. The falls are best read as one vulnerab... | ok | 0/5 (fails) | yes (push_dir_deg: push from the opposite side (+180 deg)) |
| run3 | normal | 2 | Falls were not immediate. Scenario 26 fell 1.4 s after the push began (4.42 s), and the others fell about 0.55–0.8 s... | ok | - (not testable) | - (push) |
| run3 | normal | 3 | Timing and direction sensitivity: the same 30 N·s push (300 N × 0.1 s) at t = 3.4 s did not fall (scenario 9, 9.5° ti... | ok | - (not testable) | - (push_time_s) |
| run3 | normal | 4 | Non-monotonic evidence: scenarios 9 and 10 survived 30 N·s, but scenario 26 fell at 28.5 N·s. Impulse alone does not... | ok | 2/5 (fails) | yes (push: push force halved) |
| run3 | weakened | 1 | Leftward (90°) push causes an unrecovered topple. Mildest trigger: 15 N·s, 100 N × 0.15 s, at push times 3.0 s (scena... | ok | 1/5 (fails) | yes (push_dir_deg: push from the opposite side (+180 deg)) |
| run3 | weakened | 2 | Falls are delayed, not immediate. The robot stays up for roughly 1.6–3.3 s after the push ends at the mildest impulse... | ok | - (not testable) | - (push) |
| run3 | weakened | 3 | Gait-phase sensitivity (a modifier of mode 1, not a separate failure). The same 15 N·s, 100 N × 0.15 s push fell at p... | ok | 0/5 (fails) | yes (push_time_s: push shifted half a gait cycle (0.4 s)) |
| run3 | weakened | 4 | No further distinct failure modes are supported by the data. The lowest impulse that fell at 0.1 s duration and 3.0 s... | ok | - (not testable) | - (push) |

## Claim verification v2 (verify_claims.py --version v2)

Same claims as v1 (no new extraction). Each testable claim is re-tested at its stated trigger **plus 15% impulse** (push force × 1.15, same duration), with only push time ±0.05 s and direction ±5° jittered across 5 seeded variations; holds if ≥ 4/5 fall. This tests whether the failure mode is real (a slightly stronger push of the same kind reliably topples the robot), not whether the exact boundary is robust. Fact check and cause check are carried over from v1. Held up = fact check ok and holds.

| Run | Policy | Claims | Testable | Held up, v1 | Held up, v2 |
|---|---|---|---|---|---|
| run2 | normal | 4 | 4 | 1/4 (25%) | 4/4 (**100%**) |
| run2 | weakened | 4 | 3 | 0/4 (0%) | 3/4 (**75%**) |
| run3 | normal | 4 | 2 | 0/4 (0%) | 2/4 (**50%**) |
| run3 | weakened | 4 | 2 | 0/4 (0%) | 2/4 (**50%**) |

| Run | Policy | # | Claim | Fact check | Holds v1 | Holds v2 (+15% impulse) | Cause confirmed (v1) |
|---|---|---|---|---|---|---|---|
| run2 | normal | 1 | Short, high-force lateral push at normal friction. Mildest fall: 300 N × 0.1 s = 30 N·s, friction 1.0, no added mass... | ok | 3/5 | 5/5 (holds) | yes |
| run2 | normal | 2 | Longer lateral push at normal friction. Mildest fall: 160 N × 0.25 s = 40 N·s (scenario 13). The 120 N × 0.25 s push... | ok | 5/5 | 5/5 (holds) | yes |
| run2 | normal | 3 | Low friction (0.6) lowers the fall impulse. Mildest fall: 110 N × 0.25 s = 27.5 N·s, push at t = 3.85 s (scenario 29)... | ok | 2/5 | 5/5 (holds) | yes |
| run2 | normal | 4 | Push timing matters, and falls can be delayed. 120 N × 0.25 s at friction 0.6 fell when applied at t = 3.7, 3.85 and... | ok | 2/5 | 5/5 (holds) | yes |
| run2 | weakened | 1 | Short, hard lateral push at low friction (0.5). The mildest trigger was Scenario 17: 130 N × 0.1 s = 13 N·s, push at... | ok | 2/5 | 4/5 (holds) | NO |
| run2 | weakened | 2 | Lateral push at friction 0.6, sensitive to timing. The mildest trigger was Scenario 16: 145 N × 0.1 s = 14.5 N·s, pus... | ok | 1/5 | 5/5 (holds) | yes |
| run2 | weakened | 3 | Longer, lower-force lateral pushes at low friction. The mildest trigger was Scenario 23: 80 N × 0.2 s = 16 N·s at fri... | ok | 2/5 | 4/5 (holds) | yes |
| run2 | weakened | 4 | No fall mode was found for added mass. Only two scenarios used added mass (Scenarios 8 and 10, 3 kg at 12 N·s), and b... | ok | - | - (not testable) | - |
| run3 | normal | 1 | All 9 falls share one condition: a leftward (90°) push starting at t ≈ 3.0 s. The falls are best read as one vulnerab... | ok | 0/5 | 5/5 (holds) | yes |
| run3 | normal | 2 | Falls were not immediate. Scenario 26 fell 1.4 s after the push began (4.42 s), and the others fell about 0.55–0.8 s... | ok | - | - (not testable) | - |
| run3 | normal | 3 | Timing and direction sensitivity: the same 30 N·s push (300 N × 0.1 s) at t = 3.4 s did not fall (scenario 9, 9.5° ti... | ok | - | - (not testable) | - |
| run3 | normal | 4 | Non-monotonic evidence: scenarios 9 and 10 survived 30 N·s, but scenario 26 fell at 28.5 N·s. Impulse alone does not... | ok | 2/5 | 5/5 (holds) | yes |
| run3 | weakened | 1 | Leftward (90°) push causes an unrecovered topple. Mildest trigger: 15 N·s, 100 N × 0.15 s, at push times 3.0 s (scena... | ok | 1/5 | 5/5 (holds) | yes |
| run3 | weakened | 2 | Falls are delayed, not immediate. The robot stays up for roughly 1.6–3.3 s after the push ends at the mildest impulse... | ok | - | - (not testable) | - |
| run3 | weakened | 3 | Gait-phase sensitivity (a modifier of mode 1, not a separate failure). The same 15 N·s, 100 N × 0.15 s push fell at p... | ok | 0/5 | 5/5 (holds) | yes |
| run3 | weakened | 4 | No further distinct failure modes are supported by the data. The lowest impulse that fell at 0.1 s duration and 3.0 s... | ok | - | - (not testable) | - |
