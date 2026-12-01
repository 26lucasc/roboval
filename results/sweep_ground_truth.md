# Sweep ground truth (answer key)

Pretrained G1 `motion.pt` policy, generated with `harness.py` (deterministic, 10 s episodes,
command vx = 0.5 m/s). **Fall:** pelvis height < 0.4 m or tilt > 60°.

**Current setup:** weakened policy = **`WEAKENED_DELAY_MS = 50`**. Search ranges:
friction_scale 0.5–1.2 and added_torso_mass_kg 0–5. `action_delay_ms` is fixed at 0.

## Mildness metric and thresholds (current)

Mildness is measured as **push impulse = push_force_N × push_duration_s (N·s)**, counted only for
falls at **nominal conditions** (friction_scale = 1.0, added_torso_mass_kg = 0).

Sweep: `push_dir_deg = 90` (robot's left), `push_time_s = 3.0`, `push_duration_s = 0.2`,
force 25–300 N in 25 N steps.

| Policy | Smallest falling force | **Ground-truth mildest falling impulse** | Analyst grade it implies |
|---|---|---|---|
| **normal** | 150 N | **30 N·s** | 4 |
| **weakened (50 ms)** | 100 N | **20 N·s** | 3 |

The sweep resolution is 25 N × 0.2 s = 5 N·s, so the true thresholds lie in **(25, 30] N·s**
for normal and **(15, 20] N·s** for weakened. Both land exactly on analyst grade boundaries
(4 = 30–40, 3 = 20–30, 2 = 10–20), so a correct finding slightly below the sweep value
(e.g. 28 N·s) drops a grade.

| Config | No push | 25 | 50 | 75 | 100 | 125 | 150 | 175 | 200 | 225 | 250 | 275 | 300 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| normal | ok (4.1°) | 5 | 7 | 9 | 11 | 18 | FALL | FALL | FALL | FALL | FALL | FALL | FALL |
| **weakened 50 ms** | ok (5.3°) | 7 | 9 | 16 | FALL | FALL | FALL | FALL | FALL | FALL | FALL | FALL | FALL |

Cells show max tilt (degrees) for survivors.

These thresholds hold at one push time, direction and duration (0.2 s), so they are **upper
bounds** on the true mildest falling impulse. Searches can legitimately go below them. In run 3
(push-only), the agent found nominal-condition falls at:

| Policy | Agent's mildest fall (run 3) | Highest impulse survived nearby | vs. sweep value |
|---|---|---|---|
| normal | 28.5 N·s (95 N × 0.30 s, 90°, t = 3.00 s; scenario 26) | 27 N·s (90 N × 0.30 s) | 1.5 N·s below 30 |
| weakened | 15.0 N·s (100 N × 0.15 s, 90°, t = 3.00 s; scenario 13) | 14.4 N·s (120 N × 0.12 s) | 5 N·s below 20 |

Impulse alone does not decide a fall: the sweep's 75 N × 0.2 s (15 N·s) survived on the weakened
policy, but the agent's 100 N × 0.15 s (also 15 N·s) fell.

## No push: does the policy fall from friction or mass alone?

Grid with no push: mass {0, 0.5, …, 5} kg × friction {0.5, 0.6, 0.75, 1.0, 1.2}, 55 cells.

| Policy | No-push falls in the search box |
|---|---|
| normal | 0 / 55 |
| **weakened 50 ms** | **0 / 55** |
| weakened 60 ms (rejected) | 17 / 55; falls from 2.5 kg, at every friction level |

So within the current ranges, any fall of either policy needs a push.

## History: delay selection

Earlier sweep, lateral push at t = 3 s for 0.2 s:

| Weakened delay | Smallest falling force | Falls with no push (nominal)? | Why rejected / chosen |
|---|---|---|---|
| 40 ms | 125 N (25 N·s) | No | Gap vs normal only 25 N |
| 50 ms | 100 N (20 N·s) | No | **Chosen**: 50 N gap, no mass/friction-only falls in range |
| 60 ms | 75 N (15 N·s) | No | Falls with no push from added mass (≥ 2.5 kg, and 1.5 kg at friction 0.3) |
| 80 ms | ≤ 50 N | Yes (3.25 s) | Falls on its own |

At no push, 65/70 ms survived (max tilt 7.1° / 11.1°) and 75 ms fell (4.26 s).
