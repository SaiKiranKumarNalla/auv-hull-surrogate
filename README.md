# AUV Hull Surrogate

**An automated OpenFOAM CFD pipeline, 6-DOF vehicle dynamics validation, and fair benchmark of physics-AI
architectures (NN, PINN, FNO, graph networks) on the data it produces.**

![Core designs](docs/img/hero.png)

<p align="center"><i>8 of the 20 core designs: real vehicles (blue), hull families (green), control-surface layouts
(purple) and bio-inspired shapes (orange). Each one is a JSON recipe turned into a watertight solid.</i></p>

| | |
|---|---|
| **The question** | How well can modern physics-AI models replace CFD for vehicle design, and which architecture wins where? |
| **Part 1: the pipeline** | Automated OpenFOAM pipeline: design recipe → geometry check → mesh → OpenFOAM → checked result |
| **Part 2: the benchmark** | One validated corpus, many architectures, the same test splits, honest failure analysis |
| **Part 3: 6-DOF dynamics** | Fossen 6-DOF simulator & REMUS 100 validation ([`motion/`](motion/), [details](docs/guide/D-motion.md)) |
| **Status** | Pipeline & 6-DOF core validated · paper replication done · multi-family CFD corpus running |

---

## 1 · The pipeline: from design recipe to verified CFD sample

![Pipeline](docs/img/pipeline.png)

Every sample goes through the same automated stages. Each stage has a **gate**: a sample that fails is logged and
rejected, never silently kept.

```mermaid
flowchart LR
    S["Sampler<br/>20 bases × 10 variants<br/>× 15 flow conditions"] --> G{"Geometry<br/>gate"}
    G -->|pass| M["Mesh<br/>snappyHexMesh"]
    M --> MG{"Mesh<br/>gate"}
    MG -->|pass| C["CFD<br/>OpenFOAM k-ω SST"]
    C --> RG{"Result<br/>gate"}
    RG -->|pass| DB[("Corpus<br/>forces + 3D fields")]
    G -->|fail| R["Rejected<br/>with reason"]
    MG -->|fail| R
    RG -->|fail| R
    style G fill:#EEEDFE,stroke:#534AB7
    style MG fill:#EEEDFE,stroke:#534AB7
    style RG fill:#EEEDFE,stroke:#534AB7
    style R fill:#FCEBEB,stroke:#A32D2D
```

| Stage | What it guarantees | Evidence |
|---|---|---|
| **Geometry gate** | One watertight solid; no needle fin tips, no collars where parts merge | 20/20 core designs and 200/200 variants pass. [Before/after](docs/PIPELINE.md) |
| **Mesh** | Same validated recipe for every run (~700K cells, prism layers at y⁺ ≈ 30) | Grid convergence: observed order 1.94, **GCI 0.86 %** |
| **Local accuracy** | Velocity near fins and in the wake, not only drag | All probe lines within **5 %** of the finest grid |
| **CFD** | Repeatable meshes, a convergence-based stop rule | Repeat run gives identical drag |

![Flow past the AUV hull](results/pilot/flow_front_Re3e6.gif)

<p align="center"><i>Pilot run: mid-plane flow past a REMUS-like hull at Re = 3×10⁶ (steady RANS). Setup, results and
lessons: <a href="docs/PILOT.md">docs/PILOT.md</a></i></p>

![Flow fields](docs/img/flow.png)

Details: [pilot run](docs/PILOT.md) · [pipeline design](docs/PIPELINE.md) · [variant ranges and gallery](docs/VARIANTS.md) ·
[grid study](results/cfd_gridstudy/) · [REMUS 100 6-DOF](docs/guide/D-motion.md)

---

## 2 · The benchmark: which architecture, for what?

```mermaid
flowchart LR
    P["Paper replication ✓<br/>Vardhan et al. 2023<br/>3,021 Myring hulls"] --> S1["Study 1<br/>Our corpus<br/>NN surrogate"]
    S1 --> S1b["Study 1b<br/>PINN ladder<br/>laminar → turbulent"]
    S1 --> S2["Study 2<br/>Field models<br/>GNN · FNO · Transolver"]
    S1b --> F["Best designs →<br/>6-DOF motion<br/>simulator"]
    S2 --> F
    style P fill:#E1F5EE,stroke:#0F6E56
    style F fill:#F1EFE8,stroke:#888780,stroke-dasharray: 4 3
```

| Study | Data | Architectures | Question | Status |
|---|---|---|---|---|
| **Paper replication ([Vardhan et al. 2023](docs/REPLICATION.md))** | 3,021 published Myring-hull CFD runs | Paper NN, MLP, GP, boosted trees, physics hybrid, ensemble | Can we match their OpenFOAM drag and DNN surrogate without test leakage, and does physics help? | **Done** |
| **Study 1: corpus surrogate** | 3,000 runs: 200 shapes × 15 flow conditions (pilot: 15 runs done) | MLP on forces and moments | Can a network replace CFD for forces on unseen shapes? | Pilot done |
| **Study 1b: PINN ladder** | Physics only, then physics + sparse CFD | PINN, parameterised PINN, hybrid PINN | Where do data-free PINNs stop working? | Planned |
| **Study 2: field models** | Same corpus, full 3D fields | MeshGraphNet, FNO, Transolver | Can a network predict the whole flow field? | Planned |

### Paper replication: Vardhan et al. (2023)

We replicate both parts of **Vardhan et al. (2023)**, *Sample-Efficient and Surrogate-Based Design Optimization of Underwater Vehicle Hulls* ([arXiv:2304.12420](https://arxiv.org/abs/2304.12420); 3,021 OpenFOAM Myring hulls, 2,400 train / 621 test): first matching their OpenFOAM CFD drag on unseen test hulls, then auditing and improving their drag surrogate without test-set selection.

#### A. OpenFOAM CFD pipeline vs. paper CFD (6 validation hulls)

Our OpenFOAM `simpleFoam` ($k$-$\omega$ SST) setup reproduces the paper's reference CFD drag across extreme, fat, typical, slender, and `swordfish1` hulls within **$\pm 2.8\,\%$** (**$1.1\,\%$** mean absolute error):

![OpenFOAM drag parity vs Vardhan et al. 2023](results/cfd_validation/validation_parity.png)

| Held-out hull | Regime | Paper CFD drag (N) | Our OpenFOAM (N) | Diff (%) |
|---|---|---:|---:|---:|
| `test 12` | extreme | 2.691 | 2.701 | +0.4 % |
| `test 299` | fat | 6.224 | 6.049 | −2.8 % |
| `test 466` | slender | 3.397 | 3.401 | +0.1 % |
| `test 357` | typical | 6.486 | 6.624 | +2.1 % |
| `test 594` | very slender | 2.346 | 2.353 | +0.3 % |

#### B. Drag surrogate benchmark & physics-hybrid improvement (621 test hulls, 5 seeds)

| Model | Overall MAPE (%) | Fat hulls ($L/d < 7$) | Notes |
|---|---:|---:|---|
| Paper reported (Vardhan et al. 2023) | 1.85 % | — | Uses warm-started restarts filtered on test-set error |
| `M1a` (paper code as run: `lr=1e-3`, no dropout) | **2.68 %** (1.86–3.22 %) | 15.8 % | Reproduces 1.86 % on best seed without test leakage |
| `M1b` (paper text as written: `lr=3e-4`, dropout `0.2`) | **8.38 %** (7.13–8.88 %) | 19.8 % | Paper's written hyperparameters do not match its code |
| `M3` (Gaussian process, Matérn 2.5) | **2.06 %** | 16.6 % | 16.5 % monotonicity violations on hull elongation |
| `M4` (physics-hybrid MLP + monotonicity penalty) | **1.69 %** (1.41–2.11 %) | 13.0 % | Predicts correction to ITTC-1957 × Hoerner (`4.1 %` violations) |
| `M6` (5-member `M4` deep ensemble) | **1.59 %** | **11.8 %** | Best overall accuracy + calibrated uncertainty |

![Surrogate replication and physics-hybrid comparison](results/phase1_summary.png)

*Note: In the top bar of the chart (`M1 paper network`), 4 of 5 seeds reach 1.84–2.20 % MAPE while 1 seed diverged to 40.14 %, raising the 5-seed mean to 9.68 %.*

- **Code vs. text discrepancy:** Running the authors' actual code settings (`M1a`) hits **1.86 %** on its best seed (**2.68 %** 5-seed mean), whereas following the paper text (`M1b`) gives **8.38 %**.
- **Physics beats architecture:** Predicting a residual correction to the analytic friction-line baseline (`M4`/`M6`) cuts error to **1.59–1.69 %** and reduces physical monotonicity violations from **9.4–16.5 %** down to **4.1 %**.
- **The open problem:** Fat hulls ($L/d < 7$) stay at **11–19 %** error for every model because flow separation dominates — motivating our multi-family, multi-condition OpenFOAM corpus.

Full methodology, model definitions, and CFD validation details: [docs/REPLICATION.md](docs/REPLICATION.md) · Raw tables: [results/benchmark.csv](results/benchmark.csv), [results/replication.md](results/replication.md).

### Fair-comparison rules, for every study

- Same splits: unseen variants of known designs, 3 unseen design families, and unseen flow conditions.
- Fixed before training; the test set is used once.
- Reported per model: accuracy, data needed (scaling curve), training cost, inference time, physical consistency.

Plan: [docs/BENCHMARK_PLAN.md](docs/BENCHMARK_PLAN.md) · Literature: [docs/REFERENCES.md](docs/REFERENCES.md)

---

## Repository map

| Folder | What |
|---|---|
| [`design/`](design/) | Parametric geometry, 20 core designs, variants, geometry gate |
| [`cfd/`](cfd/) | OpenFOAM case generator, post-processing, GCP run scripts |
| [`motion/`](motion/) | Fossen 6-DOF vehicle simulator & REMUS 100 validation |
| [`models/`](models/), [`notebooks/`](notebooks/) | Surrogate models and the Vardhan et al. (2023) benchmark |
| [`results/`](results/) | Grid study, custom CFD cases, benchmark tables |
| [`docs/`](docs/) | Pipeline design, variant ranges, benchmark plan, replication write-up, [key references](docs/REFERENCES.md) |

## Reproduce

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python design/quality.py          # geometry gate on the 20 core designs
.venv/bin/python design/variants.py         # 200 gated variants
```
CFD runs need OpenFOAM v2112 (we use a GCP VM, scripts in `cfd/gcp/`). Pilot A needs the paper's data:
see [docs/REPLICATION.md](docs/REPLICATION.md).

## Data and licence

The Pilot A dataset and reference code belong to Vardhan et al. (GPL-3.0); they are not included and are cloned into
the git-ignored `reference/`. All code in this repository was written independently and is released under the [MIT licence](LICENSE).

## Contact

**Sai Kiran Kumar Nalla, PhD** · medical imaging, physics-AI and simulation · Toulouse, France

[LinkedIn](https://www.linkedin.com/in/sai-kiran-kumar-nalla-3a325314a/) ·
[Portfolio](https://saikirankumarnalla.github.io) ·
[Google Scholar](https://scholar.google.com/citations?user=vwCkGDgAAAAJ) ·
saikirankumarnalla@gmail.com

Questions, issues and collaboration ideas are welcome: open a [GitHub issue](../../issues) or get in touch.
