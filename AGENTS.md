# Torpedo AUV hull surrogate under practical flow conditions — instructions for AI agents

**Goal:** replicate Vardhan et al. 2023 (CFD-surrogate design of UUV hulls; drag of Myring hulls at one flow
condition), then extend it to **practical operating conditions** (speed / Reynolds number, water type, inflow
turbulence, surface roughness, angle of attack, near-surface and near-seabed running) with our own OpenFOAM runs
and more surrogate architectures, and use it for condition-aware hull design.
Owner: Sai Kiran Kumar Nalla. Current sprint: 2026-11-30 → 2026-12-06 (plan/WEEK_PLAN.md).

## Mode: AUTONOMOUS + TUTOR LOG (from 2026-11-29, owner's decision)
Agents do the work themselves; the owner learns from the log. Therefore:
1. **Claude = orchestrator**: plans, writes task specs, launches compute, reviews and tests every change, commits.
   **Mistral Vibe (`vibe -p`, headless, with `--max-price`) = implementer**: writes code from Claude's task specs
   in `plan/tasks/`. Claude never merges Vibe code without running it.
2. **Tutor log**: every step is written in `docs/guide/` so the owner can replicate it alone: which app, the exact
   command, what each part means, expected output, how to check. One file per track.
3. **All data lives in the bucket** `gs://auv-corpus-38d46958` only; local copies are temporary and deleted.
4. Budget: GCP free credit, hard cap **€140** total. Pushing to GitHub and anything public still needs the owner's OK.

## How to work in this repo
1. Read `knowledge/00-index.md` first.
2. Pick the task's skill in `skills/`; follow it. Log deviations in `plan/DECISIONS.md`.
3. Update `plan/STATUS.md` and the evening log in `plan/WEEK_PLAN.md`.

## Team
Claude orchestrates and reviews; Mistral Vibe implements; the owner decides and learns from `docs/guide/`.

## Hard rules
- Never invent results, constants or citations; mark unknowns `TODO: source`.
- The original code is **GPL-3.0**: if any of it is copied into this repo, this repo must be GPL-3.0 too and must
  credit it. Prefer reading it and writing our own code; data is used with citation.
- Compute: GCP on free credit (cap €140), Mac (light work, ~7 GB free disk), Kaggle, Colab (owner's ~175 units).
- CFD outputs stay out of git (`data/`, case folders); only scripts, configs, small CSV summaries are committed.

## Layout
| Path | What |
|---|---|
| `knowledge/` | Paper breakdown, their dataset, practical flow conditions, model hierarchy, compute |
| `skills/` | Procedures: setup OpenFOAM, replicate surrogate, axisymmetric case, sweeps, 3D cases, surrogates, git |
| `plan/` | `WEEK_PLAN.md`, `STATUS.md`, `DECISIONS.md`, `REVIEW_QUEUE.md` |
| `reference/` | Clone of the original repo (gitignored, read-only) |
| `cfd/` | Our OpenFOAM case templates and run scripts |
