# Sprint 2026-11-30 → 2026-12-06: corpus + physics-AI surrogate + 6-DOF motion model

**Research question.** Can a physics model pretrained on a multi-family CFD corpus transfer to a new vehicle
family (the Vardhan 2023 Myring hulls) with far fewer CFD runs than training from scratch, know when it is out
of distribution, and give manoeuvring coefficients good enough for a 6-DOF motion model?

Four tracks run in parallel. Claude orchestrates, Mistral Vibe implements, every step is logged in `docs/guide/`.

| Track | What | Compute | Done when |
|---|---|---|---|
| A. Corpus | 20 families × 10 variants × 15 conditions = 3,000 RANS runs (`gs://…/myring3`, `gs://…/corpus`) | GCP spot, 2–3 × c2d-32 | All families in the bucket, gates logged |
| B. Paper-hull extension | ~30 Vardhan test hulls × 15 conditions = 450 runs (`gs://…/paperx`) | GCP spot, n2-32 | Fine-tune and validation set |
| C. Physics-AI surrogate | (shape, Re, yaw, pitch) → 6 force/moment coefficients; physics baseline + learned correction; deep ensemble for UQ; pretrain on A → fine-tune on B vs scratch; scaling curve | Mac / Colab | Results table + scaling plot |
| D. 6-DOF motion | Fossen-type model in Python (own code). Static derivatives from the surrogate; added mass from slender-body formulas; **rotary derivatives skipped** (formula estimates, flagged) | Mac | Turning circle, zig-zag, depth change for 3 designs, with UQ bands; REMUS 100 check |

| Day | A | B | C | D |
|---|---|---|---|---|
| Mon 30 | myring done; queues on VMs a, b | Paper-hull case generator | Forces extractor → body axes, moments about CB → table in bucket | 6-DOF core + added mass |
| Tue 1 | running; on-VM case generation → 3rd VM | launch 450 runs | baselines on first ~500 runs | turning circle with literature REMUS coefficients |
| Wed 2 | running | running | pretraining; ensemble UQ | surrogate as coefficient source |
| Thu 3 | finishing | finishing | fine-tune vs scratch; unseen-base split | CFD derivatives vs REMUS literature |
| Fri 4 | ~50 runs at 1.2M cells (mesh uncertainty) | — | scaling curve 100/300/1,000/3,000 | manoeuvres for 3 designs |
| Sat 5–Sun 6 | write-up, figures, README | | | |

Out of scope this week: rotary-derivative CFD (rotating frame), deflected-fin CFD, PINN ladder, field models.
Budget: GCP free credit, cap €140.

## Evening log
- 2026-11-29: replication written up (results/replication.md). myring_slender_ld15 relaunched 21:20 (150 runs).
  Queues: VM b = 10 families, VM a = 9 families after myring. Mac disk only 7.5 GB free → at most 2 local queues;
  3rd VM waits for on-VM case generation.

---

# Plan from 2026-11-23 (tutor mode: the owner runs everything)

Rule until 2026-12-24: **no new projects**; new ideas go to `plan/IDEAS.md`. Ship something public every Sunday.

## Phase 1 — benchmark AI models on the existing 3,021 hulls (no new CFD) — Nov 23–29
| Day | Work | Done when |
|---|---|---|
| Mon 23 | IDE layout; first commit; `models/physics.py` (Myring geometry, wetted area, volume, ITTC-1957, form factor) → **M0** | M0 error on their test set; committed |
| Tue 24 | Data split done right (their test set untouched); **M2** gradient boosting, **M3** Matérn GP | 3-model results table |
| Wed 25 | **M1** clean MLP replication (their architecture, dropout fixed, no test leakage) | Replication vs their 1.85 % |
| Thu 26 | Dimensionless inputs (Π groups); **M4** physics-informed network predicting the form factor, with derivative constraints | M4 results |
| Fri 27 | Learning curves N = 50…2400; out-of-distribution split (blunt hulls, L/d < 7) | Curves + failure analysis |
| Sat 28 | `results/phase1.md`, figures, README | Repo public |
| Sun 29 | Rest / buffer | |

## Phase 2 — new CFD across practical conditions (Dec) — see knowledge/03
Axisymmetric OpenFOAM sweeps (speed, water, transition, roughness) + small 3D angle-of-attack set; learn Linux / SLURM here.

## Phase 3 — couple to Fossen's 6-DOF simulator (later)

## Evening log
| Day | Done | Blocked | Tomorrow |
|---|---|---|---|
