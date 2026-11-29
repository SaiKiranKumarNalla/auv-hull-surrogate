#!/bin/bash
# Runs on the Mac. Like launch.sh, but the VM GENERATES the cases itself (the Mac has too little free disk for
# ~2 GB of cases per family): creates the bucket (once), starts an on-demand c2d-highcpu-32 VM that deletes
# itself after MAXRUN, uploads a small code bundle (design/*.py, design/variants/ json+csv, cfd/corpus_case.py,
# cfd/casegen.py) plus the runner scripts, the VM installs the python deps and runs corpus_case.py for every
# base x variant 0-9 into ~/cases/<shape>/<case>/, then starts corpus_run.sh; the Mac polls out/summary.txt,
# pulls the small results back and deletes the VM.
#   VM=name [SPOT=1] bash cfd/gcp/launch_vm.sh PREFIX MAXRUN base1 base2 ...
# SPOT=1 uses spot VMs (about 65 % cheaper; run queue_vm.sh to relaunch after preemption). VM=name picks the VM.
# Results: runs/<prefix>_<VM>_results/summary.txt and small/; full cases in gs://$BUCKET/<prefix>/.
set -euo pipefail
PREFIX=${1:?prefix}; MAXRUN=${2:-3h}
[ $# -ge 3 ] || { echo "usage: VM=name [SPOT=1] bash cfd/gcp/launch_vm.sh PREFIX MAXRUN base1 base2 ..."; exit 1; }
shift 2
VM=${VM:-auv-cfd-1}; BUCKET=auv-corpus-38d46958; ZONE=
HERE=$(cd "$(dirname "$0")" && pwd); cd "$HERE/../.."
OUT=runs/${PREFIX}_${VM}_results; mkdir -p $OUT; TGZ=$(mktemp -t auv_code).tgz; LIST=$(mktemp -t auv_bundle)
{ find design -maxdepth 1 -name '*.py'; find design/variants -type f \( -name '*.json' -o -name '*.csv' \);
  echo cfd/corpus_case.py; echo cfd/casegen.py; } > $LIST
tar czf $TGZ -T $LIST

gcloud storage buckets describe gs://$BUCKET > /dev/null 2>&1 || \
  gcloud storage buckets create gs://$BUCKET --location=europe-west4 --default-storage-class=STANDARD --uniform-bucket-level-access
for MT in c2d-highcpu-32 n2d-highcpu-32 n2-highcpu-32; do              # same region as the bucket: free uploads
  for Z in europe-west4-a europe-west4-b europe-west4-c; do
    if gcloud compute instances create $VM --zone $Z --machine-type $MT \
        --image-family ubuntu-2204-lts --image-project ubuntu-os-cloud --boot-disk-size 100GB \
        --scopes storage-rw ${SPOT:+--provisioning-model=SPOT} --max-run-duration $MAXRUN --instance-termination-action DELETE > /dev/null 2>&1; then
      ZONE=$Z; break 2; fi
  done
done
[ -n "$ZONE" ] || { echo "NO CAPACITY in europe-west4 for any 32-core type"; exit 1; }
echo "machine $MT in $ZONE"
echo "VM started $(date +%H:%M)"
for i in $(seq 30); do gcloud compute ssh $VM --zone $ZONE --command true > /dev/null 2>&1 && break; sleep 10; done
gcloud compute scp --zone $ZONE $TGZ $VM:~/auv_code.tgz > /dev/null
gcloud compute scp --zone $ZONE $HERE/vm_setup.sh $HERE/corpus_run.sh $VM:~ > /dev/null
gcloud compute ssh $VM --zone $ZONE --command "mkdir -p cases cases_gen out && tar xzf auv_code.tgz && \
  bash vm_setup.sh > setup.log 2>&1 && \
  sudo apt-get install -y -qq python3-pip && pip3 install numpy manifold3d matplotlib && \
  for b in $*; do for v in 0 1 2 3 4 5 6 7 8 9; do \
    python3 cfd/corpus_case.py \$b \$v --out cases_gen/\$b >> out/casegen.log 2>&1 || echo \"CASEGEN_FAIL \$b \$v\" >> out/summary.txt; \
  done; done && \
  mv cases_gen/*/* cases/ && rm -rf cases_gen && \
  nohup bash corpus_run.sh gs://$BUCKET/$PREFIX > run.log 2>&1 &" > /dev/null
echo "casegen + runner started $(date +%H:%M)"
until gcloud compute ssh $VM --zone $ZONE --command "grep -q ALL_DONE out/summary.txt" > /dev/null 2>&1; do
  gcloud compute ssh $VM --zone $ZONE --command "tail -1 out/summary.txt" 2>/dev/null | sed "s/^/$(date +%H:%M) /" || true
  sleep 120
  gcloud compute instances describe $VM --zone $ZONE > /dev/null 2>&1 || { echo "VM GONE (max run time or preemption)"; exit 1; }
done
gcloud compute scp --zone $ZONE $VM:~/out/small.tgz $OUT/ > /dev/null && tar xzf $OUT/small.tgz -C $OUT
cat $OUT/summary.txt
gcloud compute instances delete $VM --zone $ZONE --quiet
gcloud compute instances list --format="value(name)"; gcloud compute disks list --format="value(name)"
echo DOWNLOADED_AND_DELETED
