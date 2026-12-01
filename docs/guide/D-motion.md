# Track D — 6-DOF motion model (guided log)

## Run the checks (Mac Terminal, repo folder)
```
.venv/bin/python motion/test_motion.py      # 4 physics tests: coasting, damping, energy, sphere added mass
.venv/bin/python motion/validate_remus.py   # REMUS 100 vs Prestero 2001 (3 manoeuvres) -> results/motion/*.png
```
- `motion/sixdof.py`: Fossen equations M nu_dot + C nu + D nu + g = tau, RK4 integrator.
- `motion/remus.py`: Prestero's REMUS force model (his Eqs. 4.3, 4.49, 6.7-6.9), our own code.
- `motion/remus_prestero2001.json`: every coefficient with its thesis table (Appendix B).

## Validation notes
- 4/4 core physics tests pass (`motion/test_motion.py`).
- REMUS 100 implementation verified against Prestero Eq. 4.49 / App. E (`motion/remus.py`).
- Result with Appendix B as printed (`B = 308 N`, `W = 299 N`): 2/5 checks pass (rudder 4 deg gives -3.8 deg/s vs paper ~-10; pitch-up pitches DOWN 27 deg because 9 N net buoyancy makes the open-loop vehicle rise and Munk moment `Muw u w` pitches it nose-down before the fin step). With `B = W` (trimmed): yaw rate `-9.0 deg/s` (paper `-10`), pitch-up `+8.8 deg` (paper `+22`). `validate_remus.py` runs both configurations, with trimmed (`B = W`) as the reference.
- Trimmed result: yaw rate `-8.9 deg/s` (paper `-10`); vertical plane is about 2.5x weaker than paper (`+8.8 deg` vs `+22`, `-13 deg` vs `-33`, depth change `0.10–0.15 m` vs `0.5–0.6 m`). Documented sensitivity to `Mqq`: App. B `-188` → `+8.8/-13 deg`; Table 8.2 (×12.5) `-117.5` → `+10.5/-15.8`; unadjusted `-9.4` → `+18.1/-32.2 deg`. Kept App. B as reference to avoid tuning to published curves.
