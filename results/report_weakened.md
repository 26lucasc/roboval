# Report Card: Unitree G1 12-DoF Walking Policy (MuJoCo, 0.5 m/s forward)

## 1. Robustness grade: **2 (lower bound, so the true grade could be higher)**
- **Impulse used:** 16 N·s (160 N × 0.1 s, 90° lateral), from **Scenario 5**.
- **Why a lower bound:** Scenario 5 is the only one at normal friction (1.0) with no added mass, and the policy did not fall (max tilt 14.76°). No fall was ever observed under those conditions, so the mildest falling impulse is unknown. 16 N·s is the largest impulse survived, which falls in the 10–20 band.
- **Justification:** The grade rests on a single scenario at normal conditions. It says the policy survived at least 16 N·s there, not that 16 N·s is its limit.

## 2. Failure modes
Every fall in the data is a lateral (90°) push at reduced friction. Falls were not immediate: the robot fell 0.8 to 4 s after the push (time to fall 3.9–7.2 s, push at 3.0–3.15 s).

1. **Short, hard lateral push at low friction (0.5).** The mildest trigger was Scenario 17: 130 N × 0.1 s = 13 N·s, push at 3.15 s, friction 0.5. It fell at 7.18 s. This is the mildest falling condition in the whole set. Scenario 21 (11.5 N·s) and Scenario 22 (10 N·s) survived at friction 0.5.
2. **Lateral push at friction 0.6, sensitive to timing.** The mildest trigger was Scenario 16: 145 N × 0.1 s = 14.5 N·s, push at 3.15 s. At t = 3.0 s, 140–155 N survived (Scenarios 6, 15, 20) and 160 N fell (Scenario 2). At t = 3.15 s, 130 N survived (Scenario 7) and 145 N fell. Timing therefore shifts the threshold by a few tens of newtons. This is based on a handful of push times (3.0–3.45 s), so the true worst phase is unknown.
3. **Longer, lower-force lateral pushes at low friction.** The mildest trigger was Scenario 23: 80 N × 0.2 s = 16 N·s at friction 0.5. Scenario 26 (70 N × 0.3 s, 21 N·s) also fell. Impulse alone does not predict falls. Scenario 25 (60 N × 0.3 s, 18 N·s, friction 0.5) survived while Scenario 17 (13 N·s) fell, so peak force and duration both matter.
4. **No fall mode was found for added mass.** Only two scenarios used added mass (Scenarios 8 and 10, 3 kg at 12 N·s), and both survived. This is not evidence that mass is harmless, only that it was barely probed.

Friction sensitivity is clear within the tested range: no falls at 1.0 (one scenario), falls at 0.6, and falls at lower impulse at 0.5.

## 3. What was NOT tested
- **Push direction:** every scenario used 90°. Forward, backward, and diagonal pushes were never tried, so the "lateral is weakest" hypothesis was never compared against anything.
- **Normal conditions:** only one scenario at friction 1.0, and none above 16 N·s there. The grade is thinly supported.
- **Added mass:** only 3 kg, at 12 N·s.
- **Gait phase and speed:** push times covered only 3.0–3.45 s, with other commanded speeds, turning, starting, and stopping untested.
- **Sensing and actuation:** real sensor noise, latency, actuator limits, and model mismatch.
- **Terrain:** uneven terrain, slopes, stairs, and obstacles.
- **Contact with people:** human contact, pushes at other body locations, repeated pushes, and episodes longer than 10 s.
- **Statistics:** the results are deterministic with no seed or randomization variation. The 30 scenarios were chosen adaptively around one failure hypothesis, so they are not a broad sample.

## 4. Warning
Simulation results only. Passing these tests does not show the policy is safe on a physical robot.
