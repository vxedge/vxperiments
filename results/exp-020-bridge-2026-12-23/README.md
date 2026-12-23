# exp-020: the KUKSA mw::com bridge, 2026-12-23

The bridge runs of [`exp-020-explore-2026-12-12`](../exp-020-explore-2026-12-12/README.md) repeated
on a quiet host: `vxhost` held a quiet lock, and no CI job ran. Exploratory, as before: rootless
containers on one host, not a vehicle, not in `FACTS.md`.

Built with `experiments/exp-020/bridge/build-bridge.sh` from the same pinned sources as before:
kuksa-incubation `94a9952`, databroker 0.7.2, S-CORE communication v0.7.0 (the release S-CORE 1.0.0
pins) and baselibs v0.2.21. The provider's 38 tests pass in both builds. sha256 of the binaries:

| Binary | sha256 |
|---|---|
| `databroker-mw-com`, upstream | `30e277b650bc4d4c2c96c56be222141bef607bb27b67ca8798aaa3229ccc051d` |
| `databroker-mw-com`, with `0001-sleep-when-no-data.patch` | `104ec0807a19ea6dcafb04d244e89f3dd68e828b6395349f1a42204ebd8ce0a7` |
| `score-app` (the vehicle-dynamics example) | `1f8db348c6a0f6ea9205fd7c9d755be067907153d65a72224d7f04529afe2e1e` |

## Results

The same 100 Hz signal to the same subscriber; 5 repetitions of 2000 samples per sender and build,
order alternating. Median over repetitions (min-max):

| Sender | p50, µs | p99, µs | Broker CPU, % of one core |
|---|---|---|---|
| S-CORE app over `mw::com`, upstream bridge (`bridge.jsonl`) | 140 (134-148) | 181 (176-191) | 100.7 |
| S-CORE app over `mw::com`, bridge with a 1 ms sleep (`bridge-sleep-patch.jsonl`) | 1181 (1154-1203) | 2208 (2200-2212) | 2.0 |
| client over `kuksa.val.v2`, stock broker 0.7.2 (both files) | 286 (268-301) | 333 (325-337) | 1.5 |

- The upstream bridge agrees with 2026-12-12 (135 / 192 µs, 100.7 %).
- The sleep patch trades latency for CPU: it saves nearly a core, but adds about a millisecond at
  the median and two at p99, which is more than the 1 ms it sleeps. Neither build is a good answer;
  a bridge that waits for S-CORE's receive notification might avoid both costs. Not tried.
- Actuation from KUKSA reached the S-CORE app in both builds (`target_speed 88`).
- With no S-CORE app running, both builds' brokers were idle (0.0 %).

These supersede `bridge-sleep-patch-noisy.jsonl` of 2026-12-12, whose latencies were disturbed.

## On this host

`tools/bridge-campaign.sh` now tolerates an error from `podman stop`: the host's AppArmor profile
for `pasta` refuses podman's SIGTERM when it tears the network down, and podman reports `rootless
netns: kill network process: permission denied`, although it removes the container.
