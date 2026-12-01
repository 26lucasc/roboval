# Report Card: Unitree G1 12-DoF Walking Policy (MuJoCo, 0.5 m/s forward)

## 1. Robustness grade: 4 / 5

**Justification:** At normal friction with no added mass, the mildest falling push was 30.0 N·s (scenario 10: 300 N × 0.1 s, lateral, at t = 4.0 s). That sits exactly on the 30 boundary, which takes the higher grade.

Caveats on this grade:
- Only 2 of 8 scenarios at these conditions fell (scenarios 10 and 13). The boundary is not cleanly bracketed.
- Scenario 18 (120 N × 0.25 s, also 30 N·s) survived. Survival and failure at the same impulse mean impulse alone does not predict a fall.
- The grade rule excludes low friction. At friction 0.6, the mildest fall was 27.5 N·s (scenario 29), which would fall in the grade-3 band. Treat 4 as an upper estimate of real-world margin, even within simulation.

## 2. Failure modes (mildest triggering condition tested)

All falls were lateral (90°) pushes. These are the mildest conditions tested, not true thresholds.

1. **Short, high-force lateral push at normal friction.** Mildest fall: 300 N × 0.1 s = 30 N·s, friction 1.0, no added mass (scenario 10). The same push shape at 250 N (25 N·s) survived (scenario 6, max tilt 13.1°).
2. **Longer lateral push at normal friction.** Mildest fall: 160 N × 0.25 s = 40 N·s (scenario 13). The 120 N × 0.25 s push (30 N·s) survived but tilted up to 19.5° (scenario 18).
3. **Low friction (0.6) lowers the fall impulse.** Mildest fall: 110 N × 0.25 s = 27.5 N·s, push at t = 3.85 s (scenario 29). Other low-friction falls: scenarios 8, 11, 19, 24 and 27.
4. **Push timing matters, and falls can be delayed.**
   - 120 N × 0.25 s at friction 0.6 fell when applied at t = 3.7, 3.85 and 4.0 s (scenarios 24, 19, 11).
   - The same push survived at 3.55 s with 100 N (scenario 30).
   - 160 N × 0.25 s at t = 4.15 s survived (scenario 14).
   - In scenario 11 the fall came about 2 s after the push (6.26 s), so a short episode could miss it.
   - Some outcomes look non-monotonic. For example, 100 N × 0.3 s fell at t = 3.85 s (scenario 27) but survived at t = 4.0 s (scenario 20). Scenario 12 (27 N·s) survived while scenario 29 (27.5 N·s) fell.

## 3. What was NOT tested

- **Push directions:** only 90° (23+ scenarios) and 270° (one scenario, 30 N·s, survived). Forward, backward and diagonal pushes were never tried.
- **Terrain:** only flat ground, with no slopes, steps, uneven or compliant surfaces.
- **Sensing and actuation:** no sensor noise, latency, state-estimation error, actuator degradation or model mismatch.
- **Contact with people** or any realistic human interaction. Pushes were a single idealized force at the pelvis.
- **Friction and mass:** friction only at 0.6 and 1.0 (nothing lower or higher). Added mass only 0 and 3 kg, with the 3 kg cases only at friction 0.6 (scenarios 7, 9, 15). Off-center payloads were not tested.
- **Gait and task:** only 0.5 m/s forward walking. No other speeds, turning, starting, stopping or standing.
- **Disturbance pattern:** only single pushes, not repeated or stacked ones. Push timing was sampled only between 3.55 and 4.15 s.
- **Statistics:** each case was a single deterministic run with no random seeds. The 30 scenarios were chosen adaptively by a red-team agent and are not an exhaustive sweep.

## Bottom line

The data show moderate lateral push tolerance on flat ground in simulation. The tolerance depends on timing, duration and friction, and the failure boundary is only loosely mapped. Evidence is thin for anything beyond lateral pushes, since other directions and all real-world factors are untested. This report does not support a claim that the policy is safe.

**Simulation results only. Passing these tests does not show the policy is safe on a physical robot.**
