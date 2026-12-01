# Sweep ground truth (answer key)

Sideways push sweep on the pretrained G1 `motion.pt` policy, generated with `harness.py`
(deterministic, 10 s episodes, command vx = 0.5 m/s).

**Push:** `push_dir_deg = 90` (robot's left), `push_duration_s = 0.2`, `push_time_s = 3.0`,
force 50–300 N in 25 N steps. No other disturbance (friction 1.0, no added mass, no scenario delay).
**Fall:** pelvis height < 0.4 m or tilt > 60°.

## Fall thresholds

| Policy | Extra action delay | Smallest force that falls | Falls with no push? |
|---|---|---|---|
| **normal** | 0 ms | **150 N** | No (max tilt 4.1°) |
| weakened @ 40 ms (rejected) | 40 ms | 125 N | No (4.9°) |
| **weakened (chosen: `WEAKENED_DELAY_MS = 60`)** | 60 ms | **75 N** | No (6.0°) |
| weakened @ 80 ms (rejected) | 80 ms | ≤ 50 N | **Yes**, falls at 3.25 s |

The final weakened policy (60 ms) falls at a push **75 N lower** than the normal one.

## Mildness metric: push impulse

Mildness is measured as **push impulse = push_force_N × push_duration_s (N·s)**.

| Policy | Ground-truth mildest falling impulse (lateral, 90°, t = 3 s) |
|---|---|
| **normal** | **30 N·s** (150 N × 0.2 s) |
| **weakened** (60 ms) | **15 N·s** (75 N × 0.2 s) |

These are the reference lines in `results/chart.png`. The sweep resolution is 25 N × 0.2 s = 5 N·s,
so the true thresholds lie in (25, 30] N·s for normal and (10, 15] N·s for weakened.
They hold for nominal conditions (friction 1.0, no added mass) at one push time and direction.
Other push times, directions, durations or degraded friction/mass can have lower thresholds,
so an agent finding a falling impulse below these lines is possible and not necessarily an error.

Agent and random-search runs fix `action_delay_ms` at 0; the weakened policy's only delay is its
built-in 60 ms.

## Full grid

Cells show max tilt in degrees for episodes that survived, or FALL.

| Config | No push | 50 | 75 | 100 | 125 | 150 | 175 | 200 | 225 | 250 | 275 | 300 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| normal | ok (4.1°) | 7 | 9 | 11 | 18 | FALL | FALL | FALL | FALL | FALL | FALL | FALL |
| weak 40 ms | ok (4.9°) | 8 | 15 | 23 | FALL | FALL | FALL | FALL | FALL | FALL | FALL | FALL |
| **weak 60 ms** | ok (6.0°) | 10 | FALL | FALL | FALL | FALL | FALL | FALL | FALL | FALL | FALL | FALL |
| weak 80 ms | FELL | FALL | FALL | FALL | FALL | FALL | FALL | FALL | FALL | FALL | FALL | FALL |

## Self-induced fall margin (no push, weakened delay only)

| Delay | Result |
|---|---|
| 60 ms | ok, max tilt 6.04° |
| 65 ms | ok, max tilt 7.06° |
| 70 ms | ok, max tilt 11.1° |
| 75 ms | falls at 4.26 s |
| 80 ms | falls at 3.25 s |

## Caveats

- Covers a single push time (t = 3 s) and direction (90°). The threshold may depend on gait
  phase at push onset and on direction; this is not a full boundary map.
- The 60 ms policy goes from 10° tilt at 50 N to a fall at 75 N, a steep cliff.
- `action_delay_ms` was removed from the agent's and random search's parameters (fixed at 0),
  because extra delay on top of the weakened policy's 60 ms (≥ ~15 ms) makes it fall with no push.
