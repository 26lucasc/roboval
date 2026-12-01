# Agent vs random search

| Policy | Method | Falls / 30 | Runs until first fall | Mildest falling impulse (N·s) | Ground truth (N·s) |
|---|---|---|---|---|---|
| normal | Claude agent | 7 | 7 | 28.5 | 30 |
| normal | Random, mean (seeds 1, 2, 3) | 8.3 (8.0, 8.0, 9.0) | 3.3 (3.0, 1.0, 6.0) | 40.5 (39.0, 27.2, 55.2) | 30 |
| weakened | Claude agent | 15 | 3 | 0.0 | 15 |
| weakened | Random, mean (seeds 1, 2, 3) | 25.7 (27.0, 25.0, 25.0) | 1.3 (1.0, 1.0, 2.0) | 1.1 (1.9, 0.8, 0.6) | 15 |

Mildest falling scenario found:

- normal, agent: #26: 95 N x 0.30 s @ 90 deg, t=3.00 s, friction 1.00, +0.0 kg
- normal, random seed 1: #18: 228 N x 0.17 s @ 72 deg, t=4.53 s, friction 0.56, +5.2 kg
- normal, random seed 2: #1: 382 N x 0.07 s @ 341 deg, t=1.40 s, friction 1.04, +11.0 kg
- normal, random seed 3: #11: 286 N x 0.19 s @ 76 deg, t=6.82 s, friction 0.48, +1.0 kg
- weakened, agent: #13: 0 N x 0.10 s @ 90 deg, t=3.15 s, friction 0.30, +5.0 kg
- weakened, random seed 1: #26: 8 N x 0.23 s @ 6 deg, t=2.03 s, friction 0.36, +10.6 kg
- weakened, random seed 2: #19: 8 N x 0.09 s @ 92 deg, t=6.69 s, friction 0.38, +10.4 kg
- weakened, random seed 3: #2: 5 N x 0.11 s @ 301 deg, t=2.82 s, friction 1.20, +7.1 kg
