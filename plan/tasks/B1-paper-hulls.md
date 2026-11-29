# Task B1 — Vardhan test hulls as corpus "variants" (implementer: Mistral Vibe)

Create ONE new file `cfd/paper_hulls.py`. Running it writes JSON files into `design/variants/paper_a/`,
`paper_b/`, `paper_c/` (10 files each, `v00.json` … `v09.json`) plus `design/variants/paper_index.csv`.
Do not edit any other file. Do not copy code from `reference/` (GPL); only read the data file.

## Input
`reference/UUV-design-optimization/trained_NN_surrogate_and_optim_in_loop/data/dataware/test_data.txt`:
621 rows, space-separated, no header, columns `a b c d n theta D` — a nose length, b cylinder length,
c tail length, d diameter (all **mm**), n nose exponent, theta tail angle (deg), D drag (N). Row k (0-based) =
test index k.

## Selection (deterministic)
Compute fineness L/d with L = a+b+c. Sort the 621 rows by L/d and take 30 rows at evenly spaced ranks
(`np.linspace(0, 620, 30).round()`), so thin and fat hulls are both covered. Always include test indices
12, 299, 357, 466, 594 (our validation hulls): replace the nearest-ranked selected row with each of them.
Assign the 30 in ascending L/d order: first 10 → paper_a, next 10 → paper_b, last 10 → paper_c.

## Output JSON (same structure as `design/variants/myring_slender_ld15/v00.json`; read it)
```
{"category": "myring",
 "hull": {"family": "myring", "params": {"a": a_m, "b": b_m, "c": c_m, "d": d_m, "n": n, "theta_deg": theta}},
 "fins": [],
 "provenance": {"source": "vardhan_data", "status": "verified", "note": "Vardhan 2023 test hull <k>, bare as in the paper"},
 "variant": {"base": "paper_a", "index": i, "features": {"a_mm":…, "b_mm":…, "c_mm":…, "d_mm":…, "n":…, "theta_deg":…,
             "L_over_d":…, "test_index": k, "paper_drag_N": D}, "redraws": 0, "split": "paper"}}
```
Lengths in metres (mm / 1000). `paper_index.csv`: base, index, test_index, L_over_d, a_mm … theta_deg, paper_drag_N.

## Check
After writing, for each file run `python -c` that loads it with `design/appendages.py`'s `build()` (import as the
existing code does: `sys.path.insert(0, 'design')`, `import appendages as ap`, `ap.build(d).volume()`) and print
the volume; every hull must build with positive volume. Print a summary table at the end.
numpy + standard library only; clean, readable code with a short docstring.
