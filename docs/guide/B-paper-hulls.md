# Track B — the paper's hulls at our 15 conditions (guided log)

Goal: run 30 of Vardhan et al.'s 621 test hulls at our 15 flow conditions. This is the fine-tuning and
validation set for the surrogate (pretrain on the corpus, fine-tune here).

## 1. Make the 30 hulls (Mac Terminal, repo folder)
```
.venv/bin/python cfd/paper_hulls.py
```
- Reads their `test_data.txt` (columns a b c d n θ D; lengths in mm), sorts by fineness L/d, takes 30 evenly
  spaced ranks and forces in our 5 validation hulls (test 12, 299, 357, 466, 594).
- Writes `design/variants/paper_a|b|c/v00–v09.json` (thin → fat) and `design/variants/paper_index.csv`.
- Expected: a table of 30 hulls, L/d 5.1–37.7, and `OK: 30/30 hulls built with positive volume`.
- Check: the volume of test 299 is 2.7197e-02 m³, the same as in `results/cfd_validation/validation_results.csv`.

## 2. Make one case to look at (optional)
```
.venv/bin/python cfd/corpus_case.py paper_a 2 --out /tmp/pc --only front_Re3e6
```
Creates one OpenFOAM case folder; `case.json` has `"split": "paper"`.

## 3. Run them (on-VM case generation)
`VM=auv-cfd-c bash cfd/gcp/queue_vm.sh paperx paper_a paper_b paper_c` — 450 runs into `gs://…/paperx`.

## Notes
- `cfd/paper_hulls.py`: 30/30 hulls build with positive volume matching the validation runs.
- `L_phys` of test 299 in the corpus geometry is 1.283 m vs 1.326 m (a+b+c). Volume is identical, due to the rounded tail tip in the geometry gate.
