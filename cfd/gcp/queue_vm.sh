#!/bin/bash
# Like spot_run.sh, but for launch_vm.sh: all bases in ONE VM session that generates its own cases on the VM.
# Up to 6 attempts of  SPOT=1 launch_vm.sh PREFIX 12h base1 base2 ... ; cases already uploaded to the bucket
# are skipped by corpus_run.sh, so a relaunch after preemption resumes where it stopped. Logs to stdout.
#   VM=auv-cfd-c bash cfd/gcp/queue_vm.sh PREFIX base1 base2 ...
HERE=$(cd "$(dirname "$0")" && pwd)
PREFIX=${1:?usage: queue_vm.sh PREFIX base1 base2 ...}; shift
for try in 1 2 3 4 5 6; do
  echo "=== attempt $try $(date +%H:%M)"
  SPOT=1 VM=${VM:-auv-cfd-c} bash $HERE/launch_vm.sh $PREFIX 12h "$@" && exit 0
  sleep 60
done
echo "GAVE UP after 6 attempts"; exit 1
