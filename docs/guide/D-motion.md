# Track D — 6-DOF motion model (guided log)

## Run the checks (Mac Terminal, repo folder)
```
.venv/bin/python motion/test_motion.py      # 4 physics tests: coasting, damping, energy, sphere added mass
.venv/bin/python motion/validate_remus.py   # REMUS 100 vs Prestero 2001 (3 manoeuvres) -> results/motion/*.png
```
- `motion/sixdof.py`: Fossen equations M nu_dot + C nu + D nu + g = tau, RK4 integrator.
- `motion/remus.py`: Prestero's REMUS force model (his Eqs. 4.3, 4.49, 6.7-6.9), our own code.
- `motion/remus_prestero2001.json`: every coefficient with its thesis table (Appendix B).

## Log
| When | What |
|---|---|
| 2026-11-29 | D1 core (Vibe): 4/4 physics tests pass |
| 2026-11-30 | D2 REMUS (Vibe), code checked line by line against Prestero Eq. 4.49 / App. E by Claude |
| 2026-11-30 | Result with Appendix B as printed (B = 308 N, W = 299 N): 2/5 checks pass. Rudder 4 deg: -3.8 deg/s (paper about -10); pitch-up case pitches DOWN 27 deg |
| 2026-11-30 | Cause found: the 9 N net buoyancy makes the open-loop vehicle rise, and the Munk moment (Muw u w) then pitches it nose-down already before the fin step (-11 deg at t = 2 s). Prestero's published runs show no such drift. With B = W (trimmed): yaw rate -9.0 deg/s (within 20 % of -10), pitch-up +8.8 deg (right direction, paper about +22). TODO: which W/B his runs used is not stated; decide which configuration is the reference |
| 2026-11-30 | Owner chose option 1: reference = trimmed (B = W); 9 N case kept as sensitivity. `validate_remus.py` now runs both |
| 2026-11-30 | Trimmed result: yaw rate -8.9 deg/s ✓ (paper -10); vertical plane about 2.5x too weak: pitch-up +8.8 deg (paper about +22), pitch-down -13 deg (paper about -33), depth changes 0.10-0.15 m (paper 0.5-0.6). Sensitivity to the documented Mqq inconsistency: App. B -188 → +8.8/-13 deg; Table 8.2 (x12.5) -117.5 → +10.5/-15.8; unadjusted -9.4 → +18.1/-32.2 deg (close to the paper's pitch, depths still about 0.2-0.35 m). Not adopted: it would be tuning to his curves. Open question for the write-up |
