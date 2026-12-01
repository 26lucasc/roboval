# Report Card: Unitree G1 12-DoF Walking Policy (MuJoCo, 0.5 m/s forward)

**Evidence base:** 30 deterministic 10 s episodes chosen adaptively by a red-team agent. 15 of 30 fell, but that is not a failure rate, because the scenarios were chosen to find failures.

## 1. Robustness grade: 2 / 5 (1 = fragile, 5 = robust)
The policy fell with no push at all when 1.5 kg was added at the pelvis (friction 0.3), and also with 5 kg at every friction tested (0.3 to 1.2). Under pushes with no added mass, it fell at 80 N in one scenario and survived pushes up to 120 N in others. The grade rests on thin, uneven coverage.

## 2. Failure modes (mildest triggering condition)

**A. Added pelvis mass, no push (delayed spontaneous fall)**
- Mildest: 1.5 kg, friction 0.3, 0 N (scenario 21), fell at 8.56 s.
- 5 kg fell at friction 0.3 / 0.45 / 0.6 / 1.2 (scenarios 13, 16, 19, 23). Fall time increased with friction (4.97, 5.37, 6.07, 7.47 s), so friction delayed the fall but did not prevent it.
- The mass effect is not a clean threshold. 1.0 kg (scenario 18) and 2.0 kg (scenario 22) both survived, while 1.5 kg and 2.5 kg (scenario 17) fell.
- Lighter masses were never tested at high friction.

**B. Lateral push, no added mass**
- Mildest: 80 N at 90°, t=3.15 s, friction 0.3 (scenario 8), fell at 7.24 s, about 4 s after the push.
- Other falls: 120 N at friction 0.3 (scenario 5); 160 N at friction 0.6 (scenario 3).
- Neighbouring cases passed: 60 N and 90 N at friction 0.3 (scenarios 6, 7, 11), 100 N at friction 0.45 (scenario 9), and 120 N at friction 0.6 (scenarios 2, 4). The pass/fail boundary is not monotone in force or timing.

**C. Small push plus 1 kg payload at friction 0.3**
- Mildest: 80 N at 270° (scenario 27) and 80 N at 0° (scenario 28), both at t=3.15 s. 120 N at 90° also fell (scenario 26).
- 80 N at 90°, 80 N at 180°, and 40 N at 90° passed (scenarios 25, 29, 24). 80 N at 90° applied at t=3.4 s also passed (scenario 30).
- Direction and timing clearly matter, but only one mass/friction/time setting was tested for direction.

## Cross-cutting observations
- **Outcomes are sensitive and non-monotone.** 80 N lateral failed with 0 kg (scenario 8) but passed with 1 kg (scenario 25). 5 kg with no push fell (scenario 13), but 5 kg with a 60 N push at t=3.3 s passed (scenario 14). A pass next to a fail should not be read as a safety margin.
- **Late falls.** Falls occurred up to 9.6 s into a 10 s episode, so some "passes" might fall given more time. Passing runs had max tilt of 6 to 16°; every fall exceeded 93°.
- **No clean nominal baseline.** No run used nominal friction, zero mass, and no push. The closest, scenario 20 (friction 0.2), did not fall.
- **Direction conclusions are limited.** The red team's expectation that lateral pushes are the worst case is not established. Direction was varied only in the 1 kg, friction 0.3 setting, and there forward and right pushes failed while left and backward did not.

## 3. Not tested
- Uneven terrain, slopes, stairs, or compliant or slippery surfaces beyond a global friction scale.
- Real sensor noise, latency, state-estimation error, or actuator and model mismatch.
- Any contact with people (compliance, impact, fall behavior, damage), or any human-robot interaction.
- Other speeds, standing, starting and stopping, turning, or velocity changes.
- Push durations other than 0.1 s, sustained forces, forces above 160 N, pushes at other heights or with a vertical component, and push times outside 3.0 to 3.4 s.
- Added mass anywhere other than the pelvis, or any payload shifting or swinging.
- Episodes longer than 10 s, random seeds or initial-condition variation, and a controlled grid (the adaptive design leaves large gaps and concentrates on friction 0.3).

## 4. Required warning
"Simulation results only. Passing these tests does not show the policy is safe on a physical robot."
