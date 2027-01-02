# exp-024 · Vehicle.Speed subscriber backlog

Does work competing with the subscriber on an isolated ECU increase delivery
delay through queueing? **No physical result has been recorded.** The packaged
campaign runs a synthetic positive control. Its repetitions check the reader
and verdict path only. Physical evaluation requires an independently admitted
bench capture. Nothing in this package connects to a vehicle or creates load.

## Physical study

Use a disconnected bench with simulated speed input, an instrumented publisher,
broker and FIFO subscriber. Disable actuation. Do not apply the load to an
operational vehicle. Obtain authorization for the bench and its workload.
Fix the software, signal route, CPU placement, instrumentation and service
configuration. Record the configuration and a repeatable workload definition
including intensity, affinity and start/stop protocol before collection.

1. Record six paired blocks in the fixed counterbalanced order BLR, LRB, LRB,
   BLR, LRB, BLR. B is idle, L enables the declared competing workload on
   the subscriber CPU only, R removes it. Use a fresh subscription for each
   arm. Keep the ECU running through recovery so reboot cannot clear the
   symptom. Reset the setup between blocks. Keep unrelated work off the bench.
2. Wait for the initial snapshot and exclude it. Publish 700 changes at
   10 Hz over 70 seconds, alternating 0 and 20 km/h from zero after a distinct
   seed. Propagate an occurrence ID outside the signal value. Record publication,
   broker dispatch, FIFO insertion and consumer dequeue independently. At
   insertion count pending earlier items, excluding the new item. Let the FIFO
   drain and retain all events. Discard the first 100 changes from statistics.
3. Collect independent UTC calibration, load state, CPU placement, loss counts
   and raw logs on every arm. Retain the original files with the signed bench
   record. Keep them outside this package. Refuse unmeasured paths, telemetry
   loss, clock steps, changes in setup or unverified workload assignment.
4. Archive one complete study and record its SHA-256 out of band. Verify the
   raw logs and trial identities against the archived normalization, including
   application of the workload and the source of each clock reading. A digest
   alone cannot authenticate a bench, signing identity or reference clock.

## Read-only evidence format

Supply a UTF-8 JSON archive of at most 32 MiB, schema `speed-backlog/1`.
Use lowercase `sha256:` digests with 64 hex digits. The following fields
are required. No host names, keys or identifying logs belong in Git.

| Field | Meaning |
|---|---|
| origin, package, manifest | `bench`, admitted package digest, digest of the exact main.yaml bytes |
| configuration, source_log, calibration_log | Digests of the frozen setup including workload, raw event log bundle and independent timing log |
| bench, kernel, pinning, governor, tools, timestamping, reference | Nonempty strings identifying the rig, kernel flavour, affinity, governor, tool versions, timestamp method and UTC instrument |
| runs | 18 records in the declared order |

Each record has a unique `run` string, `boot` ID, `arm`, `start_us` on the
UTC-aligned time axis, pre-arm load average in integer thousandths
(`load_milli`), `continuous: true`, and `workload` equal to the configuration
digest for L or `off` otherwise. Use integer microseconds throughout.

- `streams` maps each of `publish`, `broker`, `enqueue`, `consume` to 700
  ordered triples [occurrence, speed_kmh, timestamp_us]. IDs run from 0 to
  699 within a run. Never infer IDs by matching repeated values. Publisher
  timestamps start at or after start_us and must stay within 2 ms of schedule.
- `depth` contains 700 [occurrence, pending_items] pairs.
- `clocks` maps each stage to `before` and `after` triples
  [stage_us, reference_utc_us, uncertainty_us] and integer `drift_ppm`
  (1–1000). Include quantization and capture uncertainty. Bracket the full
  arm including drain within 90 s. The maximum endpoint error plus the
  drift allowance for half the span must be at most 2 ms. Require continuous
  clocks and a physically justified drift bound. Order must be unambiguous
  even after adding both neighboring timestamp errors.

## Reproduce the analysis

From the repository root use the pinned vxedge CLI, Python 3.10+, PyYAML,
jq and zstd. For offline control and negative tests run
`python3 -B scripts/test_backlog.py`. For bench data set CAPTURE to the
archive path, EXPECTED to its authenticated digest and ADMITTED to the
package digest from admission. Use a new private output directory per study.

```sh
set -eu
umask 077
p=experiments/exp-024
vxedge --chdir "$p" pkg validate
test "$(vxedge --json --chdir "$p" pkg inspect | jq -r .digest)" = "$ADMITTED"
study=$(mktemp -d)
mkdir "$study/out"
python3 -I "$p/tools/backlog.py" bench "$CAPTURE" "$EXPECTED" "$ADMITTED" > "$study/out/paired.txt"
python3 scripts/frozen-checks.py "$study" "$p" "$study/trials"
vxedge results verdict --json --experiment "$p" "$study/trials"
```

Keep the input, package, output, verdict and admission together. The wrapper
stores the six blocks as one study in a trial archive. Its log timestamps
are record positions. Use the original capture for timing. Each output row
identifies synthetic or bench origin. The reducer never issues verdicts.

## Interpretation

The target is sustained backlog at 10 Hz. A 10 ms delay alone is
insufficient. Count earlier items still pending at enqueue, excluding
dequeues at the same instant. With exact 100 ms spacing, no other traffic
and constant FIFO wait, the previous item remains only for waits over
100 ms. With the control’s 5 ms baseline this takes more than 95 ms of
added delay. The synthetic control derives depth from timestamps. Real
spacing and service vary, so use observed depth on the bench.

Compare each arm's median over 600 retained occurrences. Require the load
increase in publish-to-dequeue and enqueue-to-dequeue to reach 10 ms in
every block after subtracting the two arms' worst delay errors. Require a
median queue increase of at least one item. The absolute change in each
upstream segment and their sum must stay within 10 ms including uncertainty.
Recovery must restore median depth and bring all delay medians within 10 ms
of baseline including uncertainty. These are declared study thresholds.
The summary includes worst margins and inclusive quartiles across six blocks.
Report the full distribution and any failed blocks. There is no p99 claim.

A failure can indicate missing backlog, upstream interference or failed
recovery. Inspect the individual arms. A passing study supports the proposed
mechanism under that workload only. It cannot establish physical sensor age
or a fleet-wide effect. Before publishing, repeat the frozen protocol on
the same rig and compare medians with the original interquartile ranges.
