# Task D1 — 6-DOF motion model core (implementer: Mistral Vibe)

Create a new package `motion/` with `__init__.py`, `sixdof.py`, `added_mass.py`, `manoeuvres.py`,
`test_motion.py`. Do not edit any other file. Write your own code; do not copy from `reference/` or other repos.

## Model (Fossen, *Handbook of Marine Craft Hydrodynamics and Motion Control*, 2nd ed., 2021, ch. 2–8)
State: η = (x, y, z, φ, θ, ψ) in NED, ν = (u, v, w, p, q, r) in body axes.
`M ν̇ + C(ν) ν + D(ν) ν + g(η) = τ`, `η̇ = J(η) ν` with Euler angles (zyx).
- `M = M_RB + M_A`; `C = C_RB + C_A` built from M with the standard skew-symmetric formulas of the Handbook.
- Hydrodynamic forces other than added mass come from a **pluggable function** `hydro(nu) -> 6-vector`
  (body axes, about the origin of the body frame). This is where the CFD surrogate will plug in later.
  Provide `hydro_from_coefficients(coeffs)` for a simple linear+quadratic model with named coefficients
  (Xuu, Yv, Yvv, Nv, Zw, Zww, Mw, Yr, Nr, Zq, Mq …) — all default to 0.0 and must be supplied by the user.
- `g(η)`: weight W and buoyancy B at r_G and r_B (Handbook restoring-force formula).
- `τ`: propeller thrust along x as an input function of time; fin forces optional (not needed now).
- Integrator: fixed-step RK4, step `dt` given by the user.

## added_mass.py
Added mass of a prolate spheroid of length L and diameter D from Lamb's k-factors, computed from the formulas
(eccentricity integrals), not from tabulated numbers. Return the 6×6 diagonal `M_A` for a fluid density rho.
Cite the formula source in a docstring; if unsure of any formula, write `TODO: source` instead of guessing.

## manoeuvres.py
`turning_circle(model, rudder_or_yaw_moment, t_end)`, `zigzag(...)`, `depth_step(...)` returning time series
(numpy arrays) and summary numbers (turning diameter, overshoot). Plot helper with matplotlib (optional `show`).

## test_motion.py (plain `python motion/test_motion.py`, no pytest needed)
1. No forces, neutrally buoyant, initial u = 1: body coasts in a straight line (x grows, y, z, angles stay 0).
2. Linear damping only (Xu < 0): u decays exponentially; compare with the analytic solution (< 1 % error).
3. Energy: with D = 0 and τ = 0, kinetic energy ½ νᵀ M ν is conserved within 1e-6 relative over 100 s.
4. Added mass of a sphere-like spheroid (L = D) gives k = 0.5 for all axes (within 1e-3).

## Rules
numpy, matplotlib, standard library. Clean, readable code, short docstrings. No invented coefficient values:
any example vehicle numbers must be marked `# placeholder, not a real vehicle`.
