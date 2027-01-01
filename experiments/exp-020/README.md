# exp-020: Eclipse S-CORE, with OpenSOVD and KUKSA (exploration)

Not a `vxp/1` package: it has no vehicle, criteria or verdict. It holds the tools of an exploration,
whose results are in:

- [`results/exp-020-explore-2026-12-12`](../../results/exp-020-explore-2026-12-12/README.md): the first
  runs, on S-CORE v1.0.0-pre.
- [`results/exp-020-score-1.0.0-2026-12-23`](../../results/exp-020-score-1.0.0-2026-12-23/README.md): SOVD
  and the launch manager on S-CORE 1.0.0.
- [`results/exp-020-bridge-2026-12-23`](../../results/exp-020-bridge-2026-12-23/README.md): the KUKSA bridge,
  rebuilt and timed again.
- [`results/exp-020-bridge-receive-2026-12-24`](../../results/exp-020-bridge-receive-2026-12-24/README.md):
  the bridge waiting for S-CORE's receive notification.

| File | What |
|---|---|
| `tools/sovdperf.py`, `tools/sovd-campaign.sh` | SOVD request time by path and load |
| `tools/lifecycle-faults.py` | crash and hang injection into an app S-CORE supervises |
| `tools/kuksalat.py`, `tools/bridge-campaign.sh` | a signal's time through the KUKSA databroker, by sender |
| `tools/summarize.py` | the tables, from a results folder |
| `bridge/` | the S-CORE example the KUKSA bridge links against, the configurations, and two trial patches |
