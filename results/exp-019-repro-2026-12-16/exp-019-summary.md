# exp-019: a CAN FD command through a zone gateway, under uplink load (live run, 2026-12-16)

- campaign `c-a902d88f40ee`, profile `repro`: 35 trials (5 repetitions of seven arms), every trial
  complete, package lock checked (`unlocked: false`); the archives' digests match `campaign.json`
- package `vxedge/exp-019` 0.1.0, digest `sha256:34fd2abda11dc52139f1970ff5ad0ac5955ee29e785a960ae609634a5a7d3de4`, locked
- probe `door-path` (`can-rtt-probe`): `WindowCommand` from the uplink side through the gateway `gw-fl`
  to the door ECU, `WindowStatus` back, 200 requests a second, a 60 s window after 10 s for the load to start
- tools (release builds): vxedged 0.36.0, vxprobe 0.3.0, vxcangw 0.3.0, vxtraffic 0.3.0, vxtelemetry 0.11.0
  (which does not report its build profile)
- images, from the archives' `image_digests`:
  - `ghcr.io/vxedge/parts/zone/linux/middleware/vxcangw@sha256:cf5290bfbf8343f919334b4170946cd9410366809248f2a852877b07e319c375`
  - `registry.k8s.io/pause@sha256:278fb9dbcca9518083ad1e11276933a2e96f23de604a3a08cc3c80002767d24c`
- host: kernel 7.0.0-48-generic, PREEMPT_RT=False, 32 CPUs, CPU governor powersave (exp-018 ran with
  performance); the daemon ran rootless, as an unprivileged user of a user namespace with its own network
  namespace, not as root on the host; host lock held, quiet, for the whole run; the host's load average
  every 30 s is `host-load.csv`
- caveats: a message-path test. The door ECU runs `vxcangw echo`, which answers at once, so the figures are the
  delay of the slice, the gateway and the emulated bus, not of ECU software. The bus is a Linux `vxcan` pair, with
  no bit timing, arbitration, bus load or electrical faults. Shared-host gateway.

## Repetition 1 ran on a loaded host

Something outside the vxedge sessions loaded the host during repetition 1, although the quiet lock was held: the
1-minute load average rose from 2 to 48 between 13:30 and 13:38 UTC (`host-load.csv`), and the four trials whose
windows fall in it have the run's four highest p99 outside the control arms (`trials.csv`): `r1-idle` 1860 µs,
`r1-l120` 992 µs, `r1-l100` 983 µs, `r1-l50` 599 µs. Every other trial's p99 is between 98 and 130 µs. No trial is
left out: they widen the IQRs below. The medians barely move without repetition 1 (`idle` 110.2, `l100` 106.8,
`l120` 103.9 µs), and the verdict is the same either way.

## Per arm

The probe's round trip, in µs: the median over 5 repetitions of each trial's quantile (the last sample of the
window), IQR in brackets by vxedge's method. Loss is the largest of the 5 trials.

| arm | load | slice of the load | p50 (IQR) | p95 (IQR) | p99 (IQR) | max loss % |
|---|---:|---|---:|---:|---:|---:|
| `idle` | 0 | | 74.9 (53.9) | 98.2 (71.2) | 111.9 (886.7) | 0.0000 |
| `l50` | 250 Mbit/s | infotainment | 73.0 (36.8) | 90.1 (75.6) | 116.1 (259.6) | 0.0000 |
| `l80` | 400 Mbit/s | infotainment | 73.6 (3.2) | 90.2 (8.0) | 106.4 (18.2) | 0.0000 |
| `l100` | 500 Mbit/s | infotainment | 72.8 (53.5) | 91.0 (101.2) | 108.8 (443.2) | 0.0000 |
| `l120` | 600 Mbit/s | infotainment | 69.3 (41.1) | 90.2 (92.2) | 105.7 (451.9) | 0.0000 |
| `ctl100` | 500 Mbit/s | ADAS (the command's own) | 48922.6 (32.8) | 49446.9 (49.2) | 49512.4 (81.9) | 21.9594 |
| `ctl120` | 600 Mbit/s | ADAS (the command's own) | 48988.2 (98.3) | 49479.7 (114.7) | 49610.8 (229.4) | 38.6512 |

The uplink is 500 Mbit/s; ADAS is guaranteed 100 Mbit/s at the highest priority, infotainment is capped at
400 Mbit/s.

## Verdict: PASS

`campaign verdict` (vxedged 0.36.0). Each loaded arm: median p99 within 2x of idle's and under 1 ms, and no
request lost in any trial. The control holds when the command's own slice, loaded, is slower than `l120`.

| criterion | measured | bound | outcome |
|---|---:|---:|---|
| `l120` / `l120-p99` | 105.7 µs | 223.8 µs | pass |
| `l120` / `l120-1ms` | 105.7 µs | 1000 µs | pass |
| `l120` / `l120-loss` | 0 % | 0 % | pass |
| `l100` / `l100-p99` | 108.8 µs | 223.8 µs | pass |
| `l100` / `l100-1ms` | 108.8 µs | 1000 µs | pass |
| `l100` / `l100-loss` | 0 % | 0 % | pass |
| `control` / `control-p99` | 49610.8 µs | > 105.7 µs | pass |

With the shaped uplink loaded to 1.2x its rate by infotainment traffic, the command's p99 stays at idle's, and no
request is lost. The same load on the command's own slice raises its p99 to about 50 ms and loses up to 39 % of
requests, so it is the slice's queue class that keeps the command fast.

An earlier run of the same package and binaries, `c-a13f933e5986`, gave the same verdict (p99 `l100` 104, `l120`
108, control 49578 µs). It is not the frozen run: it was started without the lock check, and its first trials record
no image digests.

The run archives are `exp-019-repro-2026-12-16.tgz` in the archives record.
