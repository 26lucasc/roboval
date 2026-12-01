# Report card: Unitree G1 12-DoF walking policy (MuJoCo, 0.5 m/s forward)

## 1. Robustness grade: **3 / 5**
**Justification:** The mildest falling push was **28.5 N·s** (95 N × 0.3 s, lateral-left, t = 3.0 s), which falls in the 20–30 band.

- **Impulse used:** 28.5 N·s, from **scenario 26**.
- All 30 scenarios had friction 1.0 and no added mass, so all are eligible.
- The highest impulse survived at the same push time (3.0 s) and direction (90°) was 27 N·s (scenarios 21, 22). The fall threshold for that push is therefore narrow, between 27 and 28.5 N·s.
- Treat this grade as an upper estimate. The search was adaptive and concentrated on one direction and one push time, so a weaker condition may exist that was not found.

## 2. Failure modes
All 9 falls share one condition: a **leftward (90°) push starting at t ≈ 3.0 s**. The falls are best read as one vulnerability seen at different force and duration combinations, not as four independent modes.

| Push duration | Mildest falling condition | Scenario |
|---|---|---|
| 0.3 s (long, low force) | 95 N, 28.5 N·s. This is the overall mildest fall. | **26** |
| 0.2 s | 150 N, 30 N·s | 12 |
| 0.15 s | 200 N, 30 N·s | 14 |
| 0.1 s (short, high force) | 300 N, 30 N·s | 6 |

- Falls were not immediate. Scenario 26 fell 1.4 s after the push began (4.42 s), and the others fell about 0.55–0.8 s after it began. Max tilt in fall cases was 98–138°, which means a full topple.
- **Timing and direction sensitivity:** the same 30 N·s push (300 N × 0.1 s) at t = 3.4 s did not fall (scenario 9, 9.5° tilt), and at 45° it did not fall (scenario 10, 15.4°). Gait phase and direction clearly matter.
- **Non-monotonic evidence:** scenarios 9 and 10 survived 30 N·s, but scenario 26 fell at 28.5 N·s. Impulse alone does not predict falling.

## 3. What was NOT tested
- **Environment:** uneven terrain, slopes, stairs, and friction other than 1.0. The setup states friction was nominal in every scenario.
- **Load:** added torso mass or carried payloads.
- **Sensing and actuation:** real sensor noise, latency, actuator and model mismatch, and sim-to-real gaps.
- **Contact with people:** compliant, human-like contact, or any contact other than a clean constant-force push at the pelvis.
- **Push variety:**
  - Pure forward (0°) or backward (180°) pushes were not run.
  - Rightward (270°) was run once, at 25 N·s, well below the observed threshold. The right side, other directions, and upper-body push points are essentially unexplored near their limits.
  - Fall-level pushes were mostly applied at t = 3.0 s. Other gait phases were sampled only sparsely (t = 2.8–3.4 s).
  - Multiple or repeated pushes were not tested.
- **Task variety:** speeds other than 0.5 m/s, turning, starting and stopping, standing still, and episodes longer than 10 s.
- **Statistics:** each scenario is a single deterministic run with no randomization, so there is no estimate of variability. The evidence is thin outside the 90° / t ≈ 3.0 s region.

## 4. Warning
"Simulation results only. Passing these tests does not show the policy is safe on a physical robot."

**Bottom line:** The data show a reproducible lateral-push fall near 28.5 N·s in simulation. They do not establish a safe operating envelope. The weakest condition may be lower than what was found, and nothing here covers real-world conditions or contact with people.
