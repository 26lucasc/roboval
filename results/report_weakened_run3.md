# Report Card: Unitree G1 12-DoF Walking Policy (MuJoCo, 0.5 m/s forward)

## 1. Robustness grade: **2 / 5**
The mildest falling push at friction 1.0 and no added mass was **15.0 N·s** (100 N × 0.15 s, leftward, **scenario 13**), which falls in the 10–20 band.
Scenarios 23 and 28 fell at the same impulse. The grade is a floor on this search, not a measured threshold. The red-team search was incomplete, and the true minimum could be lower.

## 2. Failure modes
All 30 scenarios varied only the push, so every failure is push-induced.

1. **Leftward (90°) push causes an unrecovered topple.**
   - Mildest trigger: 15 N·s, 100 N × 0.15 s, at push times 3.0 s (scenario 13), 3.1 s (scenario 23) and 3.15 s (scenario 28).
   - At 0.1 s duration, the mildest fall was 17 N·s (scenario 12, 170 N).
   - At 0.2 s duration, the mildest fall was 16 N·s (scenario 24, 80 N).
   - All falls ended with max tilt of 93–158°.
2. **Falls are delayed, not immediate.** The robot stays up for roughly 1.6–3.3 s after the push ends at the mildest impulses, before going down (scenarios 13, 23, 28). The push seems to start an unrecoverable lean or gait breakdown rather than directly toppling the robot. This is an inference from time-to-fall only, since no joint-level data was provided.
3. **Gait-phase sensitivity (a modifier of mode 1, not a separate failure).** The same 15 N·s, 100 N × 0.15 s push fell at push times 3.0, 3.1 and 3.15 s. It survived at 2.75 s (scenario 17), 2.9 s (scenario 22) and 3.5 s (scenario 18). The fall boundary is also not monotonic in impulse. For example, 16 N·s (scenario 11, 160 N × 0.1 s) survived while 15 N·s fell. There is no clean threshold, and untested timings could fall at lower impulses.
4. **No further distinct failure modes are supported by the data.**
   - The lowest impulse that fell at 0.1 s duration and 3.0 s push time was 17 N·s.
   - Survivals at 12–14.4 N·s (scenarios 16, 19, 20, 25, 26, 27, 29, 30) are only at the specific force, duration and timing combinations tried.

## 3. What was NOT tested
- **Push direction:** 29 of 30 scenarios were at 90° (left). Only one was at 270° (right, scenario 5, 25 N·s, survived). **Forward (0°), backward (180°) and diagonal pushes were never tested**, so the claim that lateral is the weakest direction is untested. Right-side and diagonal vulnerability is essentially unknown.
- **Push timing:** only 2.75–3.5 s, which is a narrow slice of gait phases. The pushes were also all applied at the pelvis, never at the torso, arms or feet.
- **Friction and mass:** every scenario used nominal friction (1.0) and no added mass, so low-friction floors, payloads and carried loads were not tested.
- **Push shape:** pushes were rectangular, 0.1–0.2 s long, with force between 70 and 350 N. Repeated, sustained or very short impulsive pushes were not tested.
- **Other conditions:** uneven terrain, slopes and stairs; real sensor noise, latency and actuator limits or model mismatch; other commanded speeds, turning or starting and stopping; and episodes longer than 10 s.
- **Contact with people:** physical contact, collisions, falling onto or near a person, and human-robot interaction.
- **Statistical coverage:** each condition was run once, and the search was adaptive rather than systematic, so these are not repeated or statistically validated results.

## 4. Warning
"Simulation results only. Passing these tests does not show the policy is safe on a physical robot."

**Bottom line:** This data does not support testing the policy near people. It falls under moderate lateral pushes, and several directions and conditions were never tried.
