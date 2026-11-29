# Track A — running the CFD corpus (guided log)

How to reproduce the corpus runs yourself. Every step: app, command, meaning, expected output, check.

## 0. Concepts
- **Corpus**: 20 families × 10 variants × 15 flow conditions = 3,000 OpenFOAM runs. Each run is one training sample.
- **Family queue** (`cfd/gcp/queue.sh`): for each family, generate its 150 case folders on the Mac, send them to a
  spot VM, run, upload every finished case to the bucket, delete the local copy, next family.
- **Spot VM**: ~65 % cheaper, but Google can stop it any time. `spot_run.sh` relaunches (up to 6 times); finished
  cases are already in the bucket and are skipped, so a stop loses only the cases in progress.
- **Gates**: mesh gate (checkMesh + share of boundary layers added: ≥85 % PASS, 75–85 % WARN, <75 % FAIL) and
  result gate (drag band over the last 100 iterations < 1 %). Gates label runs; they do not delete them.

## 1. Launch a family queue (Mac Terminal, repo folder)
```
VM=auv-cfd-b caffeinate -i bash cfd/gcp/queue.sh corpus remus100_finned suboff_bare > runs/queue_corpus_b.log 2>&1 &
```
- `VM=auv-cfd-b` — name of the VM this queue uses (one queue per VM; names must differ).
- `caffeinate -i` — keeps the Mac awake while the command runs (if the Mac sleeps, the queue stops).
- `corpus` — folder (prefix) in the bucket; the rest are family names from `design/registry.py`.
- `> … 2>&1 &` — write all output to a log file and run in the background.

Expected in `runs/queue_corpus_b.log`: `=== remus100_finned 21:40`, later `DONE remus100_finned …`.
Disk: each family needs ~3 GB on the Mac while it is uploaded (`df -h .` to check; keep ≥ 4 GB free).

## 2. Check progress
```
.venv/bin/python cfd/status.py corpus 3000
gcloud compute instances list
```
`status.py` counts `.tgz` files in the bucket and reads the VM's `out/summary.txt` (meshes, gates, solve time, ETA).

## 3. What is saved per run (`gs://auv-corpus-38d46958/<prefix>/<shape>/<condition>.tgz`, 70–130 MB)
Mesh (`constant/polyMesh`), final 3D fields (U, p, k, omega, nut, yPlus), force/moment/coefficient histories
(`postProcessing/forces`, `coeffs`), sampled planes, hull STL, `case.json` (shape parameters, condition), all
settings and logs, gate files. Moments are about the origin = mid-length of the unit-length body (`CofR (0 0 0)`).

## 4. Stop everything (if needed)
```
pkill -f cfd/gcp/queue.sh; pkill -f spot_run.sh; pkill -f launch.sh
gcloud compute instances delete auv-cfd-a auv-cfd-b --zone europe-west4-a
```
Deleting the VM matters: otherwise it runs (and bills) until its 10 h limit.

## Log
| When | What happened |
|---|---|
| 2026-11-24 | myring3 run stopped by hand after 2 runs (switch to the family queue) |
| 2026-11-29 21:20 | myring_slender_ld15 relaunched on auv-cfd-a (150 runs; 2 skipped). Mesh gates at 118/148: 101 PASS, 16 WARN, 1 FAIL (v00/yaw20_Re1e7, 73.6 % layers) |
| 2026-11-29 ~22:20 | Queue on auv-cfd-b: 10 families → `gs://…/corpus`. Queue for auv-cfd-a: 9 families, starts after myring |
| 2026-11-29 | Mac has 7.5 GB free → 3rd VM waits for on-VM case generation (task A1 in `plan/tasks/`) |
| 2026-11-29 23:05 | **Quota limit found:** `CPUS_ALL_REGIONS = 32` (free-trial global cap) → only ONE 32-CPU VM at a time; VMs b and c got "NO CAPACITY" (the launcher hides the real error). Check: `gcloud compute project-info describe` → quotas. Queues b, c stopped |
| 2026-11-29 23:10 | Measured: 6.7 min per solve, 2 at a time → ~3.4 min per run, ~430 runs/day; 8 of 13 solves hit the 1,500-iteration cap. Queued next on VM a: paper hulls (450 runs, on-VM case generation) |
