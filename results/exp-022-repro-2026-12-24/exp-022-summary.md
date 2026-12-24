# exp-022: H1 with a control (first live run, 2026-12-24)

- campaign `c-f1cb40838b4a`, profile `repro`: 20 trials (5 repetitions of four arms), every trial complete, package lock checked
  (`unlocked: false`); the archives' digests match `campaign.json`
- package `vxedge/exp-022` 0.1.0, digest `sha256:f67296f43791e440df43c44ae97db908567d8076d596bd0b10162f4245e705f7`, locked
- probe: 1000 pps on the ADAS slice, a 60 s window after 10 s of warm-up
- tools (release builds): vxedged 0.36.0, vxprobe 0.3.0, vxtraffic 0.3.0, vxtelemetry 0.11.0 (which does not
  report its build profile)
- host: kernel 7.0.0-56-generic, PREEMPT_RT=False, CPU governor performance; the daemon ran as an unprivileged user
  with `CAP_NET_ADMIN` and `CAP_SYS_ADMIN`; host lock held, quiet, for the whole run; unrelated virtual machines were
  running, with a 1-minute load average between 0.6 and 1.5 at the start and end of each campaign
- caveats: shared-host gateway; userspace timestamps; processes not pinned to cores

## Per arm

ADAS slice round trip in µs: the median over 5 repetitions of each trial's quantile, IQR in brackets. Delivered rate
and queue are the loaded slice's, from the gateway's counters: the median of 5 trials.

| arm | offered (Mbit/s) | slice of the load | delivered (Mbit/s) | queue (packets) | p50 (IQR) | p95 (IQR) | p99 (IQR) | max loss % |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| `idle` | 0 | none | 0 | 0 | 38.9 (0.5) | 53.2 (0.8) | 61.7 (1.0) | 0.0 |
| `other600` | 600 | infotainment | 387 | 71 | 38.3 (1.3) | 50.7 (1.6) | 58.7 (2.0) | 0.0 |
| `same100` | 100 | ADAS (the probe's own) | 101 | 0 | 332.8 (87.8) | 785.9 (55.8) | 886.3 (23.6) | 0.0 |
| `same600` | 600 | ADAS (the probe's own) | 194 | 67 | 3096.6 (4.1) | 4198.4 (20.5) | 4231.2 (0.0) | 0.0 |

ADAS is guaranteed 100 Mbit/s and capped at 200 Mbit/s at the highest priority; infotainment is capped at 400 Mbit/s;
the uplink is 500 Mbit/s. No slice dropped a packet in any arm.

## Verdict: PASS

`campaign verdict` (vxedged 0.36.0).

| criterion | measured | bound | outcome |
|---|---:|---:|---|
| `separate` / `separate-p99` | 58.7 µs | 123.5 µs | pass |
| `separate` / `separate-loss` | 0 % | 0.5 % | pass |
| `control` / `control-p99` | 4231.2 µs | > 123.5 µs | pass |

The same offered load leaves the probe's p99 at idle's on the other slice and raises it 69x on its own. `same100`
is below the ADAS slice's cap and already raises p99 to 886 µs, so sharing a slice costs latency before the slice is
full. Neither loaded slice filled the uplink. The control overloads a capped class; it is not a gateway without shaping.

## Against exp-019's control

[`exp-019`](../exp-019-repro-2026-12-16/exp-019-summary.md) puts the same 600 Mbit/s on the ADAS slice and reads a p99 of
49.6 ms with up to 39 % loss, where this run reads 4.2 ms and none. Both deliver about 194 Mbit/s. The queue differs:
in exp-019 it stands at about 990 packets and drops the rest, which at 200 Mbit/s is about 50 ms of waiting; here it stands at
67 packets, because the sender was held back rather than its packets dropped. The size of the control's delay is a
property of how deep the queue gets, so only its direction is a result. Why the sender was held back here and not there
was not tested; exp-019's daemon ran in its own user and network namespaces.
