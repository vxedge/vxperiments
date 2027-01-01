# exp-020: the KUKSA mw::com bridge, waiting instead of polling, 2026-12-24

The bridge of [`exp-020-bridge-2026-12-23`](../exp-020-bridge-2026-12-23/README.md) with
`experiments/exp-020/bridge/0002-wait-for-the-receive-handler.patch`. Upstream's adapter calls S-CORE's
`try_receive` and, with no sample waiting, yields and calls it again. The patch calls `receive` from the
same S-CORE API, which registers a receive handler and wakes the bridge when a sample arrives. S-CORE
is unchanged. Exploratory: rootless containers on one host, not a vehicle, not in `FACTS.md`.

Same sources and method as 2026-12-23. The rebuilt upstream `databroker-mw-com` has the same sha256 as
then (`30e277b6...`); the patched one is
`5f77ab45e4b1afa4076ba2fdc849ea28c3ae7243c41c29665533a6ecc618d0f9`. The provider's 38 tests pass in
both; they use a mock transport, so they do not cover the patched code.

## Results

No other timed work or CI job ran beside it, but the host was not quiet: nine virtual machines of other
work ran on it throughout. **Read the CPU figures as sound and the latencies as provisional**, p99 above
all; the run is to be repeated with the virtual machines off. 5 repetitions of 2000 samples per sender and build. Median over repetitions (min-max):

| Sender | p50, µs | p99, µs | Broker CPU, % of one core |
|---|---|---|---|
| S-CORE app, upstream bridge (`bridge.jsonl`) | 126 (123-127) | 191 (177-318) | 100.6 |
| client over gRPC, stock broker, same run | 245 (243-253) | 352 (301-2472) | 1.4 |
| S-CORE app, bridge with the patch (`bridge-receive.jsonl`) | 163 (161-165) | 223 (204-668) | 0.9 |
| client over gRPC, stock broker, same run | 250 (242-258) | 488 (306-2571) | 1.4 |

- The patch frees the core for about 37 µs more at the median. The 1 ms sleep of 2026-12-23 cost about
  a millisecond.
- p99 varied more than on 2026-12-23, for the unchanged gRPC sender too (up to 2.6 ms in one
  repetition), so the p99 values do not rank the builds.
- Actuation from KUKSA reached the S-CORE app in both builds.
- Both builds delivered again after the S-CORE app was started late, killed (SIGKILL) and restarted,
  and ended (SIGTERM) and restarted: one trial each, 300 samples per trial (`restart.jsonl`; the two builds ran at the same time).

## Limits

The patch suits the databroker's worker, which owns the transport. The provider crate's other loop,
`MwComProvider`, holds a lock while it receives, so there an actuation would wait for the next sample.
One signal at 100 Hz was measured; `cruise_control_enabled` was subscribed but not sent.
