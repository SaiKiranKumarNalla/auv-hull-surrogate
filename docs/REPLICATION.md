# Replication of Vardhan et al. (2023)

Paper: *Sample-Efficient and Surrogate-Based Design Optimization of Underwater Vehicle Hulls*
([arXiv:2304.12420](https://arxiv.org/abs/2304.12420)). Same 3,021 OpenFOAM simulations of Myring hulls (2,400 train /
621 test), OpenFOAM CFD cross-check on held-out hulls, and neural/physics-hybrid surrogates rebuilt independently and
benchmarked fairly. [Back to the project page](../README.md)

## 1. OpenFOAM CFD pipeline vs. paper CFD (6 validation hulls)

Our OpenFOAM `simpleFoam` ($k$-$\omega$ SST) setup reproduces the paper's reference CFD drag across extreme, fat,
typical, slender, and `swordfish1` hulls within **$\pm 2.8\,\%$** (mean absolute error **$1.1\,\%$**):

![OpenFOAM drag parity vs Vardhan et al. 2023](../results/cfd_validation/validation_parity.png)

| Held-out hull (0-based `test_data.txt`) | Regime | Paper CFD drag (N) | Our OpenFOAM (N) | Diff (%) |
|---|---|---:|---:|---:|
| `test 12` | extreme | 2.691 | 2.701 | +0.4 % |
| `test 299` | fat | 6.224 | 6.049 | −2.8 % |
| `test 466` | slender | 3.397 | 3.401 | +0.1 % |
| `test 357` | typical | 6.486 | 6.624 | +2.1 % |
| `test 594` | very slender | 2.346 | 2.353 | +0.3 % |

Two runs (`test 12`, `test 594`) reached the 500-iteration cap with drag std $\le 0.04\,\%$ over the last 50 iterations.
Raw output: [results/cfd_validation/validation_results.csv](../results/cfd_validation/validation_results.csv).

## 2. Surrogate replication & physics-hybrid benchmark (621 test hulls, 5 seeds)

![Surrogate replication results](../results/phase1_summary.png)

| Model | Seeds | Mean MAPE (%) | Range (min–max) | Fat hulls ($L/d < 7$) |
|---|---:|---:|---:|---:|
| `M0` friction-line physics | 1 | 4.68 % | 4.68 % | 18.5 % |
| `M1` paper network (our copy) | 5 | 9.68 % | 1.84–40.14 % | 17.6 % |
| `M1a` paper code as run (`lr=1e-3`, no dropout) | 5 | 2.68 % | 1.86–3.22 % | 15.8 % |
| `M1b` paper text as written (`lr=3e-4`, dropout `0.2`) | 5 | 8.38 % | 7.13–8.88 % | 19.8 % |
| `M2` boosted trees | 5 | 3.37 % | 3.28–3.54 % | 15.1 % |
| `M3` Gaussian process (Matérn 2.5) | 1 | 2.06 % | 2.06 % | 16.6 % |
| `M5` small modern MLP (SiLU) | 5 | 3.16 % | 2.74–3.54 % | 17.5 % |
| `MLP` physics inputs → drag | 5 | 2.49 % | 1.75–3.29 % | 16.2 % |
| `MLP` raw inputs → correction | 5 | 1.81 % | 1.63–2.00 % | 13.4 % |
| `MLP` physics inputs → correction | 5 | 1.71 % | 1.56–2.15 % | 12.4 % |
| `M4` hybrid + monotonicity penalty | 5 | 1.69 % | 1.41–2.11 % | 13.0 % |
| **`M6` deep ensemble (5 × `M4`)** | 1 | **1.59 %** | **1.59 %** | **11.8 %** |

*Note: `M1` seed 0 diverged to `40.14 %` MAPE while seeds 1–4 scored `1.84–2.20 %`.*

### Key findings
1. **The paper's result is reproduced.** Their network, trained as their code runs it, reaches **1.86 %** MAPE
   on its best seed (paper: **1.85 %**). The typical result is **2.68 ± 0.49 %** over 5 seeds.
2. **The paper's number is optimistic.** Their script retrains and keeps runs based on **test-set** error.
   The paper's text and code also differ:
   - **Learning rate:** 3e-4 in the text, 1e-3 in the code.
   - **Dropout:** the text says 0.2; the code creates the layers but never applies them.
   - **Weights:** 22,249 in the text, 23,249 in the code.

   Built as the text describes, the network gets **8.4 %**. Details: [knowledge/01-paper.md](../knowledge/01-paper.md).
3. **Physics helps more than architecture.** With the same small MLP and the same tuning budget (3-fold CV random
   search), predicting a *correction to a friction-line formula* instead of raw drag cuts error from **3.2 % to
   1.7–1.8 %**. Dimensionless inputs add a little on top.
4. **Best models:**

   | Model | Overall error | Fat-hull error |
   |---|---|---|
   | M6, a 5-member ensemble of the hybrid | **1.59 %** | 11.8 % |
   | M4, the hybrid with a monotonicity penalty | **1.69 ± 0.23 %** | 13.0 % |

   Both beat the paper's network and a Gaussian process (2.06 %).
5. **Physical consistency.** On 1,000 random hulls we checked how often predicted drag *drops* when the body gets
   5 % longer, which should never happen:

   | Model | Violations |
   |---|---|
   | Gaussian process | 16.5 % |
   | Boosted trees | 11.1 % |
   | MLP | 9.4 % |
   | M4 with the penalty | 4.1 % |

   Accuracy alone hides this, and it matters for design optimisation.
6. **Data efficiency.** The hybrid reaches **2.1 % with 100 training hulls**; the raw MLP needs about 2,000 for 3.2 %.
   Learning curves are noisy at mid-range N (single seed).
7. **Unsolved: fat hulls (L/d < 7).** Every model makes 11–19 % error on them, because they are dominated by flow
   separation and pressure drag. With all fat hulls removed from training:

   | Model | Fat-hull error |
   |---|---|
   | Gaussian process | 47.7 % |
   | M4 hybrid | 15.1 % |
   | Physics formula alone | 18.5 % |

   This is the motivation for our new multi-condition CFD corpus.
8. **Uncertainty.** The ensemble's ±2σ band covers only 78 % of test hulls (ideal 95 %), so it is under-dispersed.

## Models
| ID | Model |
|---|---|
| M0 | Friction-line physics: ITTC-1957 × Hoerner form factor, on wetted area |
| M1 / M1a / M1b | Paper network: our first copy / code as run / text as written |
| M2 | Histogram gradient boosting |
| M3 | Gaussian process (Matérn 2.5, log drag) |
| M5 | Small modern MLP (SiLU), untuned |
| MLP ablation | 2 × 2: raw or dimensionless inputs × drag or correction target, all tuned with the same budget |
| M4 | Hybrid: dimensionless inputs, correction target, monotonicity penalty on unlabelled collocation hulls |
| M6 | Deep ensemble of 5 M4 models |

**Protocol for all models:**
- The paper's split: 2,400 training hulls and 621 test hulls.
- 10 % of the training set held out for validation.
- 5 seeds per model.
- The test set is used once and never for selection.
- Errors are reported overall and per fineness group.

Raw results: [results/benchmark.csv](../results/benchmark.csv).

## Repository
- `notebooks/01_data_exploration.ipynb`: design space, hull gallery, physics view, where models fail, a sample CFD
  case, data quality.
- `notebooks/02_model_benchmark.ipynb`: M0–M5 and the replication check against the paper.
- `notebooks/03_physics_ml.ipynb`: tuning, ablation, M4, M6, consistency audit, learning curves, out-of-distribution
  test.
- `models/`: `physics.py` (Myring geometry, M0), `harness.py` (split, metrics, results log), `nets.py` (the paper
  network and an MLP), `physics_ml.py` (features, hybrid, penalty, audit).
- `scripts/run_m1_variants.py`: the two faithful paper-network versions.
- `knowledge/`: reference notes on the paper, dataset, and flow conditions.

## Reproduce
```bash
git clone https://github.com/vardhah/UUV-design-optimization reference/UUV-design-optimization   # data (GPL-3.0)
python -m venv .venv && .venv/bin/pip install numpy scipy scikit-learn torch matplotlib jupyterlab nbformat
.venv/bin/jupyter lab notebooks/
```
CPU only. Notebook 03 takes about an hour on a laptop.

## Data and licence
The dataset and the reference code belong to Vardhan et al. (GPL-3.0). They are **not** included here; they are
cloned into `reference/`, which is git-ignored. The code in this repository was written independently.
