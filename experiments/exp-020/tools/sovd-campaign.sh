#!/usr/bin/env bash
# The SOVD latency campaign: each repetition runs every condition once, in a rotated order.
#   idle    no added load
#   other   memory-bandwidth load on cores the stack does not use
#   same    memory-bandwidth load on the cores of the gateway and the adapter
# Usage: sovd-campaign.sh OUT_DIR REPS CLIENT_IMAGE MEMBW_IMAGE
# CPUs: STACK, LOAD and CLIENT name the pinned sets. The stack and the ECU simulator run already.
set -euo pipefail
out=$1 reps=$2 client=$3 membw=$4; here=$(cd "$(dirname "$0")" && pwd)
STACK=${STACK:-8-11} LOAD=${LOAD:-0-7} CLIENT=${CLIENT:-14-15}; conds=(idle other same)
mkdir -p "$out"
for r in $(seq 1 "$reps"); do for k in 0 1 2; do
  c=${conds[$(((k + r - 1) % 3))]}
  case $c in
    other) podman run -d --name exp020-load --network none --cpuset-cpus "$LOAD" "$membw" --workers 8 >/dev/null ;;
    same)  podman run -d --name exp020-load --network none --cpuset-cpus "$STACK" "$membw" --workers 4 >/dev/null ;;
  esac
  sleep 3
  podman run --rm --network score-sovd --cpuset-cpus "$CLIENT" -v "$here:/t:ro" --entrypoint python3 "$client" \
    -I /t/sovdperf.py http://10.89.0.20:7690/sovd/v1 --count 1000 --warmup 100 --gap-ms 3 \
    gateway=apps/score-diagnostics adapter=components/flxc1000/data ecu=components/flxc1000/data/VINDataIdentifier \
    | sed "s/^{/{\"condition\": \"$c\", \"rep\": $r, /" | tee -a "$out/sovd.jsonl"
  if [ "$c" != idle ]; then podman stop -t 15 exp020-load >/dev/null
    podman logs exp020-load 2>&1 | tail -1 | sed "s/^/$c $r /" >>"$out/load.txt"; podman rm -f exp020-load >/dev/null; fi
done; done
