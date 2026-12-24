# exp-020 on S-CORE 1.0.0, 2026-12-23

The SOVD and launch manager measurements of
[`exp-020-explore-2026-12-12`](../exp-020-explore-2026-12-12/README.md), repeated with the same tools
and settings on `hpc/ad/middleware/score-platform` rebuilt from the S-CORE 1.0.0 release archives.
Exploratory, as before: no hypothesis declared, rootless containers, not a vehicle, not in `FACTS.md`.

What changed in the setup:

- S-CORE 1.0.0 (`reference_integration` `5b94fd0`) instead of v1.0.0-pre of 2026-12-10. OpenSOVD is
  unchanged: S-CORE diagnostics 0.6.1 pins the same gateway (`d5627fd`) and adapter (`14d7859`), so
  `zone/linux/app/cda-ecu-sim` was not rebuilt.
- The host's kernel was updated between the two runs. Six virtual machines of other work ran on the
  host during both; their load was not recorded.
- `lifecycle-faults.py` times a hang to the fallback without requiring the launch manager's
  termination line first. In one attempt S-CORE 1.0.0 switched to the fallback without logging it;
  in the 20 hangs recorded here it always logged it.

`score-run check`: 29 of 29 showcases pass. 1.0.0 adds a crypto hashing showcase to the 28 of before.

## OpenSOVD: request time (`sovd.jsonl`)

5 repetitions of 1000 requests per path and condition, 45000 in all, none failed. Median of the
repetitions' p50 / p99 in µs, with the 2026-12-12 value in brackets:

| Request answered by | Idle | Memory load, other cores | Memory load, same cores |
|---|---|---|---|
| the gateway | 468 / 600 (458 / 532) | 713 / 1945 (539 / 1035) | 2726 / 4553 (2682 / 4426) |
| the gateway and the adapter | 1206 / 1621 (1190 / 1373) | 1886 / 5388 (1402 / 2809) | 6865 / 12547 (6765 / 12117) |
| the simulated ECU (VIN), through both | 1863 / 2647 (1786 / 2124) | 3439 / 8520 (2186 / 4241) | 11808 / 19164 (11615 / 19370) |

Idle and same-core values are within a few percent at p50. Load on other cores now costs about
twice as much at p99, although the load copied at a similar rate (11.3 against 12.0 GiB/s,
`load.txt`). The release and the kernel both changed, and the virtual
machines' load is unknown, so this run cannot say what caused it.

## Launch manager: reaction to a fault (`lifecycle.csv`)

From the signal to the fallback run target being active, median (min-max) in ms:

| Fault | Cores | n | 1.0.0 | 2026-12-12 |
|---|---|---|---|---|
| crash (SIGKILL) | idle | 20 | 1.1 (1.0-1.7) | 1.0 (0.9-4.5) |
| crash (SIGKILL) | loaded | 20 | 6.7 (5.0-12.2) | 5.7 (3.9-9.7) |
| hang (heartbeat stops) | idle | 10 | 2557 (2363-2751) | 2606 (2354-2835) |
| hang (heartbeat stops) | loaded | 10 | 2459 (2232-2720) | 2568 (2317-2739) |

## Not covered here

The KUKSA bridge, which does not use the S-CORE platform archives. Its rerun is in
[`exp-020-bridge-2026-12-23`](../exp-020-bridge-2026-12-23/README.md).
