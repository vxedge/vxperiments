# exp-002b: H3 with release builds (live run, 2026-12-24)

- campaign `c-5d1b93ae983e`, profile `repro`: 30 trials (5 repetitions of six arms, one arm at a time), every trial complete, package lock checked
  (`unlocked: false`); the archives' digests match `campaign.json`
- package `vxedge/exp-002b` 0.2.2, digest `sha256:9d0a58be7889f2141042f84f4292d8ea809c5edead67a8fa0a74b7662706e6f2`, locked
- probe: 1000 pps, idle topology, a 60 s window after 10 s of warm-up
- tools (release builds): vxedged 0.36.0, vxprobe 0.3.0, vxtraffic 0.3.0, vxtelemetry 0.11.0 (which does not
  report its build profile)
- host: kernel 7.0.0-56-generic, PREEMPT_RT=False, CPU governor performance; the daemon ran as an unprivileged user
  with `CAP_NET_ADMIN` and `CAP_SYS_ADMIN`; host lock held, quiet, for the whole run; unrelated virtual machines were
  running, with a 1-minute load average between 0.6 and 1.5 at the start and end of each campaign
- caveats: shared-host gateway; userspace timestamps; processes not pinned to cores

This is a new campaign, not a like-for-like repeat of the frozen one in
[`../exp-002b`](../exp-002b/exp-002b-summary.md), which stays as published. The package has since changed the MMIO transport
version and libvirt's CPU model and ACPI, the frozen run used a debug build of `vxprobe`, and the kernel is newer.

## Per arm

Round trip in µs: the median over 5 repetitions of each trial's quantile, IQR in brackets. CPU (share of one core) and
memory are means over the repetitions, from the daemon's exporter, which is not the sampler of the frozen run.

| arm | reps | min samples | p50 (IQR) | p95 (IQR) | p99 (IQR) | max loss % | cpu % | rss MB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| container | 5 | 59470 | 39.0 (0.4) | 53.8 (0.8) | 62.2 (1.2) | 0.0 | 3.0 | 4.5 |
| libvirt-q35 | 5 | 59978 | 69.5 (0.3) | 88.9 (0.4) | 101.8 (1.3) | 0.0 | 11.3 | 181.7 |
| q35-vhost | 5 | 59971 | 70.3 (0.3) | 90.1 (0.3) | 102.3 (0.8) | 0.0 | 11.4 | 164.5 |
| q35-pci | 5 | 59968 | 82.6 (0.3) | 105.8 (0.7) | 120.3 (0.2) | 0.0 | 14.2 | 164.6 |
| microvm-pci | 5 | 59971 | 84.0 (0.3) | 109.1 (0.3) | 123.8 (1.3) | 0.0 | 13.5 | 162.6 |
| microvm-mmio | 5 | 59971 | 102.0 (0.4) | 128.6 (0.8) | 143.2 (1.7) | 0.0 | 16.7 | 157.2 |

## Verdict: PASS, all four criteria

`campaign verdict` (vxedged 0.36.0). A criterion passes when the two median p50s differ by more than the larger IQR of the
two arms, and by at least 1 µs.

| criterion | change | arms | Δp50 (µs) | larger IQR | bound | outcome | frozen Δp50 |
|---|---|---|---:|---:|---:|---|---:|
| `transport` | virtio MMIO to PCI | `microvm-pci` against `microvm-mmio` | −18.0 | 0.4 | 1.0 | pass | −26.0 |
| `management` | raw QEMU to libvirt | `libvirt-q35` against `q35-pci` | −13.1 | 0.3 | 1.0 | pass | −17.3 |
| `vhost-net` | off to on | `q35-vhost` against `q35-pci` | −12.2 | 0.3 | 1.0 | pass | −9.5 |
| `machine` | microvm to q35 | `q35-pci` against `microvm-pci` | −1.4 | 0.3 | 1.0 | pass | −0.3 |

**`machine` changed outcome.** The package expects it to fail, and both earlier campaigns did. Here q35 is 1.4 µs faster
than microvm, and faster in every repetition (by 1.2 to 2.4 µs). It clears the 1 µs floor by 0.4 µs.
The frozen run's IQR was 2.2 µs, too wide to show an effect this small. Read it as at most a small effect, under 2 % of the
median, seen in one campaign; the other three are 9 to 13 times larger. The `quick` profile's single repetition failed this
criterion shortly before.
