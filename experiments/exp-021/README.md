# exp-021 · Onboard speed producer

Does the producer preserve each Vehicle.Speed subscription value once
and in order, including the initial snapshot? This functional check
covers the client-to-producer boundary. It cannot count updates the
broker never sent or establish physical sensor age.

## Reproducible control

A container ECU publishes 0, 37.5 and 12.5 km/h to the isolated virtual
broker. The central compute subscriber must see the seeded snapshot
before the two changes. The producer reads the completed subscription
log and emits an ordered sequence. The engine checks all three writes,
the subscription, sequence numbers, values and completion marker. One
quick repetition checks plumbing. Repro requires five independent trials.
Every tested value counts, including the first. There is no latency,
warmup, throughput or percentile claim.

From this package on a dedicated test host with vxedge 0.36.0:

```sh
vxedge pkg validate
vxedge campaign start --profile quick
vxedge campaign start --profile repro
```

Use the campaign's archived checks and engine verdict. No physical bus,
VM or external broker belongs in this control. Never direct its publish
steps to a vehicle. The control carries no physical validation verdict.

## Read-only vehicle handoff

On an authorized onboard system supply a finite, single-path, read-only
Kuksa v2 subscription in the kv2 JSON line format used in main.yaml.
Use the site's authenticated client and broker configuration. Start the
subscription after admission. Keep the admitted package digest, run,
slot, producer, expected count and the independent source log together
in restricted storage. Do not put credentials or vehicle data in this package.

```sh
python3 -I tools/speed.py 3 < subscription.ndjson
```

For live collection pipe the subscription to the same command without
the file redirection. The file example exercises parsing only. The first
line must open Vehicle.Speed alone. Exactly three successful updates
and a matching subscribe/done record must follow, then EOF. Choose the
admitted count in place of 3. The producer forwards each sample as it
arrives. The first is a snapshot and may be stale. received_s is the
client's Unix timestamp in seconds. A missing value, extra update, wrong
path, time regression or truncated input invalidates the entire capture.
Require successful upstream exit and the complete marker before using
any samples. Compare the original log independently and record clock
uncertainty. A successful parser run alone cannot prove vehicle origin.
