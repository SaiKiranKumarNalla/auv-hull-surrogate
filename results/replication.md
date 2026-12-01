# Replication of Vardhan et al. 2023

## 1a. Drag surrogate on their data (621 test hulls, 5 seeds)
| Model | Paper MAPE % | Ours, MAPE % (5 seeds) | Notes |
|---|---|---|---|
| Paper DNN | 1.85 | best 1.84, typical 2.0–2.2, one seed diverged (40.1) | our implementation of their code |
| Paper code as run (M1a) | 1.85 | 1.86–3.22 | large seed spread |
| Paper text as written (M1b, lr 3e-4) | 1.85 | 7.1–8.9 | the text does not reproduce the reported number |
| Gaussian process (M3) | – | 2.06 | |
| Hybrid + physics penalty (M4) | – | 1.41–2.11 | best model |
| Deep ensemble (M6) | – | 1.59 | gives uncertainty |

Failure mode: "fat" hulls stay at 11–20 % MAPE for every model.
Source: `results/benchmark.csv`

## 1b. Our OpenFOAM recipe vs their CFD (5 test hulls)
| Hull | Paper drag N | Ours N | Diff % |
|---|---|---|---|
| test 12 (extreme) | 2.691 | 2.701 | +0.4 |
| test 299 (fat) | 6.224 | 6.049 | −2.8 |
| test 466 (slender) | 3.397 | 3.401 | +0.1 |
| test 357 (typical) | 6.486 | 6.624 | +2.1 |
| test 594 (very slender) | 2.346 | 2.353 | +0.3 |

Mean absolute difference ≈ 1.1 %. Two runs (test 12, test 594) reached the 500-iteration cap; drag std over the
last 50 iterations was ≤ 0.04 %.
Source: [`validation_results.csv`](cfd_validation/validation_results.csv) · parity plot: [`validation_parity.png`](cfd_validation/validation_parity.png) · paper drag from
`reference/.../trained_NN_surrogate_and_optim_in_loop/data/dataware/test_data.txt` (0-based row = test index, matching `cfd/paper_hulls.py`). Full write-up: [`docs/REPLICATION.md`](../docs/REPLICATION.md).
