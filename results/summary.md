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
