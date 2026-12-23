#!/usr/bin/env bash
# The KUKSA bridge campaign. The same 100 Hz signal reaches the same subscriber in two ways:
#   bridge  an S-CORE app publishes over mw::com (LoLa); databroker-mw-com holds broker and provider
#   grpc    a client publishes with kuksa.val.v2 PublishValue to the stock databroker
# The order alternates between repetitions. It then reads each broker's CPU with no sender.
#
# Usage: bridge-campaign.sh RUN_DIR OUT_DIR REPS CLIENT_IMAGE BRIDGE_BASE_IMAGE BROKER_IMAGE
# RUN_DIR holds databroker-mw-com, score-app, app.json, bridge.json, provider.json, clock.json and
# start-bridge.sh. The podman network score-sovd exists. Containers remove themselves when stopped.
set -euo pipefail
run=$1 out=$2 reps=$3 client=$4 base=$5 broker=$6
here=$(cd "$(dirname "$0")" && pwd); addr=10.89.0.30; net=(--network score-sovd)
STACK=${STACK:-8-11} SENDER=${SENDER:-12-13} CLIENT=${CLIENT:-14-15}
res="$out/bridge-$(date +%H%M%S).jsonl"; echo "results: $res"

py() { podman run --rm "${net[@]}" --cpuset-cpus "$CLIENT" -v "$here:/t:ro" --entrypoint python3 "$client" -I /t/kuksalat.py "$@" 2>/dev/null || true; }
# The CPU time of every process in the container, in clock ticks (100 per second).
ticks() { podman exec exp020-broker sh -c 'cat /proc/[0-9]*/stat' 2>/dev/null | awk -v n="$1" '$2=="("n")" {s+=$14+$15} END {print s+0}'; }
host_ticks() { awk '{print $14+$15}' "/proc/$(podman inspect -f '{{.State.Pid}}' exp020-broker)/stat"; }

start() {
  if [ "$1" = bridge ]; then
    podman run -d --rm --name exp020-broker "${net[@]}" --ip $addr --cpuset-cpus "$STACK" -v "$run:/r:ro" \
      --entrypoint sh "$base" /r/start-bridge.sh "$2" >/dev/null
  else
    podman run -d --rm --name exp020-broker "${net[@]}" --ip $addr --cpuset-cpus "$STACK" -v "$run:/r:ro" \
      "$broker" --address 0.0.0.0 --port 55555 --insecure --vss /r/clock.json >/dev/null
  fi
  sleep 3
}
cpu() { if [ "$1" = bridge ]; then ticks databroker-mw-c; else host_ticks; fi; }
# Stop and wait until it is gone. On hosts whose AppArmor profile for pasta refuses podman's SIGTERM,
# podman stop reports an error while it tears the network down, though the container is removed.
halt() { podman stop -t 2 "$1" >/dev/null 2>&1 || true; while podman container exists "$1"; do sleep 0.2; done; }
pct() { awk -v a="$1" -v b="$2" -v s="$3" -v e="$4" 'BEGIN {printf "%.1f", (b-a)*1e9/(e-s)}'; }

for r in $(seq 1 "$reps"); do
  if [ $((r % 2)) = 1 ]; then order="bridge grpc"; else order="grpc bridge"; fi
  for k in $order; do
    start "$k" app
    path=Vehicle.Speed
    if [ "$k" = grpc ]; then
      path=Vehicle.Clock
      podman run -d --rm --name exp020-pub "${net[@]}" --cpuset-cpus "$SENDER" -v "$here:/t:ro" --entrypoint python3 \
        "$client" -I /t/kuksalat.py pub $addr:55555 $path 100 40 >/dev/null
      sleep 1
    fi
    c0=$(cpu "$k") t0=$(date +%s%N); lat=$(py sub $addr:55555 $path 2000 100); c1=$(cpu "$k") t1=$(date +%s%N)
    echo "{\"sender\": \"$k\", \"rep\": $r, \"broker_cpu_pct\": $(pct "$c0" "$c1" "$t0" "$t1"), \"latency\": $lat}" | tee -a "$res"
    if [ "$k" = bridge ] && [ "$r" = "$reps" ]; then
      py act $addr:55555 Vehicle.ADAS.CruiseControl.TargetSpeed 88; sleep 1
      podman exec exp020-broker grep target_speed /tmp/app.log || echo "actuation not received"
    fi
    halt exp020-pub; halt exp020-broker; sleep 1
  done
done
for k in bridge grpc; do
  start "$k" noapp; c0=$(cpu "$k") t0=$(date +%s%N); sleep 10; c1=$(cpu "$k") t1=$(date +%s%N)
  echo "{\"sender\": \"none\", \"broker\": \"$k\", \"broker_cpu_pct\": $(pct "$c0" "$c1" "$t0" "$t1")}" | tee -a "$res"
  halt exp020-broker; sleep 1
done
