# exp-020 exploration, 2026-12-12

A first look at Eclipse S-CORE v1.0.0-pre as a part, with OpenSOVD and KUKSA. Exploratory: no
hypothesis was declared before it, it ran in rootless containers and not in a vehicle, and its
numbers are not in `FACTS.md`. One shared host with six virtual machines of other work
on it, stock kernel, userspace timestamps, pinned CPUs.
`experiments/exp-020/tools/summarize.py` gives every figure below from the files here.

## OpenSOVD: request time through the S-CORE diagnostics stack (`sovd.jsonl`)

One client, one request at a time. 5 repetitions of 1000 requests per path and condition, 45000 in
all, none failed. Median of the repetitions' p50 / p99, in µs:

| Request answered by | Idle | Memory load, other cores | Memory load, same cores |
|---|---|---|---|
| the gateway | 458 / 532 | 539 / 1035 | 2682 / 4426 |
| the gateway and the adapter | 1190 / 1373 | 1402 / 2809 | 6765 / 12117 |
| the simulated ECU (VIN), through both | 1786 / 2124 | 2186 / 4241 | 11615 / 19370 |

"Same cores" loads the gateway's and the adapter's cores, not the simulator's. The ECU row includes
the Java simulator's own time.

## S-CORE launch manager: reaction to a fault (`lifecycle.csv`)

Faults injected from outside into the supervised warning app of upstream's drive replay. From the
signal to the launch manager's log line, median (min-max) in ms:

| Fault | Cores | n | Detected | Fallback active |
|---|---|---|---|---|
| crash (SIGKILL) | idle | 20 | 0.7 (0.6-4.1) | 1.0 (0.9-4.5) |
| crash (SIGKILL) | loaded | 20 | 4.3 (3.2-8.9) | 5.7 (3.9-9.7) |
| hang (heartbeat stops) | idle | 10 | 2606 (2354-2834) | 2606 (2354-2835) |
| hang (heartbeat stops) | loaded | 10 | 2567 (2316-2739) | 2568 (2317-2739) |

A hang is found by the app's configured supervision window and tolerance, which is what the hang
rows measure.

## KUKSA: the S-CORE `mw::com` bridge against a gRPC provider (`bridge.jsonl`)

The same 100 Hz signal to the same subscriber; 5 repetitions of 2000 samples, order alternating:

| Sender | p50, µs | p99, µs | Broker CPU, % of one core |
|---|---|---|---|
| S-CORE app over `mw::com`, bridge inside the broker | 135 (134-138) | 192 (183-923) | 100.7 |
| client over `kuksa.val.v2`, stock broker 0.7.2 | 263 (260-269) | 323 (316-757) | 1.5 |

The senders differ too: the S-CORE app is Rust, the gRPC client Python. So the table compares two
ways to get a signal in, not the two transports alone. Actuation from KUKSA reached the S-CORE app.

The CPU use is a busy loop: with no sample waiting, the provider yields and polls again.
`bridge-sleep-patch-noisy.jsonl` has the bridge with that yield replaced by a 1 ms sleep
(`experiments/exp-020/bridge/0001-sleep-when-no-data.patch`): 3.5 % CPU. **Do not quote its
latencies.** Other work ran on the host, and the unchanged gRPC sender's p50 moved between 263 and
1034 µs in the same run.

## What was built for this

- The parts `hpc/ad/middleware/score-platform` and `zone/linux/app/cda-ecu-sim` (vxparts, unpublished).
- The bridge, from kuksa-incubation `94a9952`, databroker 0.7.2, S-CORE communication v0.7.0 and
  baselibs v0.2.21. Its build needs an S-CORE example that no communication release contains;
  `experiments/exp-020/bridge/vehicle-dynamics-example` is one written for this.
