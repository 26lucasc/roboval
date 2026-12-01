# Report Card: Unitree G1 12-DoF Walking Policy (MuJoCo, 0.5 m/s forward)

## 1. Robustness grade: 2 / 5
The policy survived most lateral pushes, but a sustained 95 N push for 0.3 s at the pelvis from the left toppled it. That is a modest load, and the evidence is concentrated on one push direction.

The grade covers only the conditions tested. Thin coverage elsewhere (see section 3) means it could be lower.

## 2. Failure modes

All 7 falls (scenarios 7, 9, 11, 13, 14, 15, 26) share one mechanism. The push is applied to the left (90°) at the pelvis, and the robot goes fully down (max tilt 98–138°) about 0.5–1.4 s after the push begins. No partial recoveries or near-falls appeared in the data. Max tilt jumped from ≤23.6° in the survivors to ≥97.8° in the falls. Because of that jump, tilt in survived runs is a poor early-warning signal.

By push regime:

| Regime | Mildest triggering condition | Survived just below |
|---|---|---|
| Sustained push | **Scenario 26:** 95 N, 0.3 s, t=3.0 s (fell at 4.42 s). Scenario 13: 100 N, 0.3 s. | Scenario 24: 90 N, 0.3 s (tilt 19.0°) |
| Medium push | **Scenario 11:** 150 N, 0.2 s, t=3.0 s. Scenario 14 fell at t=3.15 s. | Scenario 12: 120 N, 0.2 s (tilt 15.3°) |
| Short, hard push | **Scenario 7:** 300 N, 0.1 s, t=3.0 s | Scenario 6: 250 N, 0.1 s (tilt 18.6°) |

- **Narrow margin:** at 0.3 s and t=3.0 s, the fall boundary lies between 90 N and 95 N (scenarios 24 vs 26). It was bracketed with a single scenario on each side.
- **Not a clean impulse threshold:** scenario 26 fell at 28.5 N·s, but scenario 18 (100 N × 0.3 s = 30 N·s at t=3.15 s) survived with a 23.6° max tilt. Scenario 6 (25 N·s) survived while scenario 7 (30 N·s) fell. Push timing clearly matters, but with onset times sampled at only 2.85–3.3 s, I can't identify the worst phase.

## 3. What was NOT tested
- **Push directions:** 27 of 30 scenarios pushed at 90°. Right (270°) was tested twice (scenarios 10 and 20) and survived at the force levels tried (200 N for 0.1 s, 100 N for 0.3 s). One scenario used 120° (scenario 25). Forward, backward, and diagonal pushes were not tested, and neither was the right-side failure boundary.
- **Friction and mass near the boundary:**
  - Low friction (0.4) was tested only with 0.1 s pushes (scenarios 4 and 8), far from the fall boundary.
  - Added mass (4–8 kg) was tested only below the boundary (scenarios 8, 21, 30).
  - The effect of these factors on the fall threshold is therefore unknown.
  - High friction was not tested.
- **Baseline and gait conditions:**
  - There is no unperturbed baseline run.
  - Only one commanded speed was used (0.5 m/s forward).
  - Standing, starting, stopping, turning, and other speeds were not tested.
  - Push onset was sampled only in 2.85–3.3 s.
- **Environment and sensing:** uneven terrain, slopes, steps, real sensor noise, latency, actuator or model mismatch, and randomized seeds. Each scenario is a single deterministic run, so variability is unmeasured.
- **Disturbance types:** repeated or sequential pushes, pushes applied elsewhere than the pelvis (e.g. upper body or arms), and non-push disturbances such as carried loads or collisions.
- **People:** contact with people, human-applied force profiles, and fall behavior or injury risk. The "fell" metric only records that the robot went down, not what it does while falling.

## 4. Required warning
"Simulation results only. Passing these tests does not show the policy is safe on a physical robot."

## Evidence quality
The scenarios were chosen adaptively by a red-team agent, mostly probing one axis (left lateral push at t≈3 s). The boundary there is reasonably well localized. Other axes have 0–2 scenarios each, so absence of failures there is not evidence of robustness.
