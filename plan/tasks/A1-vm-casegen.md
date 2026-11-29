# Task A1 — generate cases on the VM, not the Mac (implementer: Mistral Vibe)

Why: the Mac has ~4 GB free disk; each family's cases are ~2 GB + a ~0.9 GB archive. Generating on the VM
removes the Mac disk limit, so a 3rd VM can run.

Create TWO new files: `cfd/gcp/launch_vm.sh` and `cfd/gcp/queue_vm.sh`. **Do not edit any existing file**
(`queue.sh`, `launch.sh`, `spot_run.sh`, `corpus_run.sh` are running right now; editing a running bash script breaks it).
Read `cfd/gcp/launch.sh`, `queue.sh`, `spot_run.sh`, `vm_setup.sh`, `corpus_run.sh` first and keep their style.

## launch_vm.sh  `VM=name [SPOT=1] bash cfd/gcp/launch_vm.sh PREFIX MAXRUN base1 base2 ...`
Same as `launch.sh` (VM creation loop over machine types and zones, wait for ssh, start runner, poll
`out/summary.txt`, detect VM gone, pull small.tgz into `runs/<PREFIX>_<VM>_results/`, delete VM), except:
1. Instead of uploading case folders, upload a small code bundle: `design/*.py`, `design/variants/` (JSON +
   csv only), `cfd/corpus_case.py`, `cfd/casegen.py`, and the runner scripts.
2. On the VM, after `vm_setup.sh`: `sudo apt-get install -y -qq python3-pip && pip3 install numpy manifold3d matplotlib`,
   then for every base and variant 0–9: `python3 cfd/corpus_case.py <base> <v> --out cases_gen/<base>` and move
   the shape folders into `~/cases/` (same layout `~/cases/<shape>/<case>/` that `corpus_run.sh` expects).
   Log `CASEGEN_FAIL <base> <v>` to `out/summary.txt` on failure and continue.
3. Then start `corpus_run.sh gs://$BUCKET/$PREFIX` exactly as `launch.sh` does.
Nothing is written to the Mac except the small results folder.

## queue_vm.sh  `VM=name bash cfd/gcp/queue_vm.sh PREFIX base1 base2 ...`
Like `spot_run.sh` + `queue.sh`: up to 6 attempts of `SPOT=1 launch_vm.sh PREFIX 12h <bases...>` (all bases in
one VM session; already-uploaded cases are skipped by `corpus_run.sh`, so a relaunch resumes). Log to stdout.

## Check (do this, it costs nothing)
`bash -n` both files. Do NOT launch a VM. Print the commands the orchestrator should run.
