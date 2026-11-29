# Task C1 — forces table from the corpus (implementer: Mistral Vibe)

Create ONE new file: `eval/forces_table.py`. Do not edit any other file. Do not copy code from `reference/` (GPL).

## Input
A folder tree `<root>/<shape>/<condition>/` (local copy of `gs://auv-corpus-38d46958/<prefix>_small/`), each with:
- `case.json`: keys `design`, `variant`, `orientation`, `yaw_deg`, `pitch_deg`, `Re`, `U` (=1), `rho` (=1), `L` (=1),
  `S_wet`, `volume`, `R` (3×3 rotation matrix: body coordinates → CFD coordinates, `V_cfd = V_body @ R.T`),
  `recipe_json.variant.split` (train / unseen_variant / unseen_base …), `recipe_json.variant.features` (dict).
- `postProcessing/forces/0/force.dat` and `moment.dat`: comment lines start with `#`; data lines are
  `iter (tx ty tz) (px py pz) (vx vy vz)` = total, pressure, viscous. Moments are about the origin (0,0,0).
- `mesh_gate.txt`, `result_gate.txt`: one word, e.g. `PASS`, `WARN_layers79.1`, `FAIL_band`.
Example case: unpack `gs://auv-corpus-38d46958/myring3/myring_slender_ld15_v00/front_Re1e6.tgz`
(exclude `constant/polyMesh` and the time folders) to look at the real format.

## Output
`forces_table.py <root> <out.csv>` writes one row per run:
`shape, design, variant, split, yaw_deg, pitch_deg, Re, mesh_gate, result_gate, n_iter,`
`Fx..Fz, Mx..Mz` (CFD axes, mean of the last 100 iterations), `Fx_b..Fz_b, Mx_b..Mz_b` (body axes:
`F_b = R.T @ F`), the same body-axis values as coefficients `C = F / (0.5 rho U^2 S_wet)` and
`Cm = M / (0.5 rho U^2 S_wet L)` (names `CX, CY, CZ, CK, CM, CN`), `band_pct` (100·(max−min)/|mean| of total
drag Fx over the last 100 iterations), plus every key of `recipe_json.variant.features` prefixed `f_`.
Moments stay about the origin (mid-length of the unit-length body); add a function
`shift_moment(M, F, r)` returning `M - cross(r, F)` for later use with a centre of buoyancy.

## Rules
- Python 3, numpy and the standard library only (csv, json, argparse, pathlib, re).
- A run with missing or empty force files is written with `result_gate=MISSING` and NaN values, never skipped silently.
- Add a `--selftest` flag: builds a fake case with a known rotation (yaw 10°) and constant forces in a temp folder,
  and asserts that the body-axis forces come back correctly.
- Short docstring at the top: what, input, output, usage. Clean, readable code.
