# exp-001: H1 with release builds (live run, 2026-12-24)

- campaign `c-472f54fcc2fc`, profile `repro`: 25 trials (5 repetitions of five loads), every trial complete, package lock checked
  (`unlocked: false`); the archives' digests match `campaign.json`
- package `vxedge/exp-001` 0.2.1, digest `sha256:fab4ab23d059a63813043d062eaba4b93957a402b6f1342b095aa624be9f8b17`, locked
- probe: 1000 pps on the ADAS slice, a 60 s window after 10 s of warm-up
- tools (release builds): vxedged 0.36.0, vxprobe 0.3.0, vxtraffic 0.3.0, vxtelemetry 0.11.0 (which does not
  report its build profile)
- host: kernel 7.0.0-56-generic, PREEMPT_RT=False, CPU governor performance; the daemon ran as an unprivileged user
  with `CAP_NET_ADMIN` and `CAP_SYS_ADMIN`; host lock held, quiet, for the whole run; unrelated virtual machines were
  running, with a 1-minute load average between 0.6 and 1.5 at the start and end of each campaign
- caveats: shared-host gateway; userspace timestamps; processes not pinned to cores

The frozen campaign in [`../exp-001`](../exp-001/exp-001-summary.md) stays as published. It used a debug build of
`vxprobe`, so its absolute values read higher; this campaign differs in kernel and tool versions too, and the two
are not a before-and-after of anything in vxedge.

## Per load

ADAS slice round trip in µs: the median over 5 repetitions of each trial's quantile, IQR in brackets.

| offered (Mbit/s) | delivered (Mbit/s) | reps | min samples | p50 (IQR) | p95 (IQR) | p99 (IQR) | max loss % |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 5 | 59398 | 39.8 (0.4) | 53.9 (0.5) | 61.7 (0.4) | 0.0 |
| 100 | 101 | 5 | 59399 | 39.1 (0.2) | 52.5 (0.5) | 60.4 (0.9) | 0.0 |
| 250 | 251 | 5 | 59400 | 39.1 (0.4) | 51.6 (0.4) | 59.6 (0.5) | 0.0 |
| 400 | 389 | 5 | 59395 | 38.2 (0.3) | 51.7 (0.8) | 60.2 (1.5) | 0.0 |
| 600 | 387 | 5 | 59400 | 38.2 (0.2) | 51.8 (0.7) | 61.4 (1.4) | 0.0 |

**The uplink did not fill.** The infotainment slice is capped at 400 Mbit/s, so at 600 Mbit/s offered (1.2x the
500 Mbit/s uplink) the gateway delivered 387 Mbit/s of it. No packet was dropped at the slice: the sender waited
instead. H1 is therefore a result about a slice definition that caps the competing class and reserves ADAS bandwidth,
not about ADAS traffic on a full link.

## Verdict: PASS

`campaign verdict` (vxedged 0.36.0): median p99 at 600 Mbit/s offered is 61.4 µs against 61.7 µs idle, 0.99x with a
bound of 2.0x, and no probe was lost at any load.
