# Task D2 — REMUS 100 validation of the 6-DOF model (implementer: Mistral Vibe)

Create TWO new files: `motion/remus.py` and `motion/validate_remus.py`. You may ADD functions to
`motion/sixdof.py` only if needed, without changing existing function signatures (tests in
`motion/test_motion.py` must still pass). Do not edit any other file.

## Input data
`motion/remus_prestero2001.json` — vehicle parameters, hydrodynamic coefficients (Prestero 2001,
Appendix B), initial conditions and validation targets. Read its `_notes`. Do not invent any value; every
number used must come from that file (or be a test input written in this spec).

## motion/remus.py
Implement Prestero's REMUS force model from the coefficient names in the JSON (Prestero 2001, Eqs. 4.3,
4.49 and 6.7-6.9; equations in standard Fossen/SNAME notation). Body origin at the centre of buoyancy,
x forward, y starboard, z down; state x = [u v w p q r x y z phi theta psi]; inputs delta_s (stern planes),
delta_r (rudder), saturated at delta_max.
- Hydrostatics (Eq. 4.3) with W, B, rG, rB.
- Total external forces/moments (Eq. 4.49):
  X = X_HS + Xuu u|u| + (Xwq-m) w q + (Xqq+m xg) q^2 + (Xvr+m) v r + (Xrr+m xg) r^2 - m yg p q - m zg p r + Xprop
  Y = Y_HS + Yvv v|v| + Yrr r|r| + Yuv u v + (Ywp+m) w p + (Yur-m) u r - m zg q r + (Ypq-m xg) p q + Yuudr u^2 delta_r
  Z = Z_HS + Zww w|w| + Zqq q|q| + Zuw u w + (Zuq+m) u q + (Zvp-m) v p + m zg p^2 + m zg q^2 + (Zrp-m xg) r p + Zuuds u^2 delta_s
  K = K_HS + Kpp p|p| - (Izz-Iyy) q r - m zg w p + m zg u r + Kprop
  M = M_HS + Mww w|w| + Mqq q|q| + (Mrp-(Ixx-Izz)) r p + m zg v r - m zg w q + (Muq-m xg) u q + Muw u w + (Mvp+m xg) v p + Muuds u^2 delta_s
  N = N_HS + Nvv v|v| + Nrr r|r| + Nuv u v + (Npq-(Iyy-Ixx)) p q + (Nwp-m xg) w p + (Nur+m xg) u r + Nuudr u^2 delta_r
  (these right-hand sides already contain the rigid-body Coriolis terms moved to the right, as in Eq. 6.7).
- Mass matrix (Eq. 6.8), with yg = 0:
  [[m-Xudot,0,0,0,m zg,0],[0,m-Yvdot,0,-m zg,0,m xg-Yrdot],[0,0,m-Zwdot,0,-m xg-Zqdot,0],
   [0,-m zg,0,Ixx-Kpdot,0,0],[m zg,0,-m xg-Mwdot,0,Iyy-Mqdot,0],[0,m xg-Nvdot,0,0,0,Izz-Nrdot]]
- Kinematics: Eqs. 3.2 and 3.5 (J1, J2). m = W/g.
- `derivative(x, u_in) -> (xdot, forces)` and `simulate(x0, inputs_fn, t_end, dt)` with RK4 (Eq. 6.16-6.18),
  dt = 1/45 s default (Prestero's step).

## motion/validate_remus.py
Run the three `validation_targets` cases from the JSON (initial u = 1.54 m/s, phi = -5 deg, rest 0) and print a
table: case | quantity | our value | published | within tolerance? Save one PNG per case to
`results/motion/` (create the folder) with yaw rate, pitch, depth vs time. Exit code 0 even if a case fails —
the orchestrator decides. Also print the steady turning diameter for the +4 deg rudder case (no published
target; report only).

## Rules
numpy, matplotlib, standard library. Clean code with docstrings citing equation numbers. No new constants.
