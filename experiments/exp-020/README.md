# exp-020: Eclipse S-CORE, with OpenSOVD and KUKSA (exploration)

Not a `vxp/1` package yet: it has no vehicle, criteria or verdict, and the parts it needs are not
published. It holds the tools of the first exploration, whose results are in
[`results/exp-020-explore-2026-12-12`](../../results/exp-020-explore-2026-12-12/README.md).

| File | What |
|---|---|
| `tools/sovdperf.py`, `tools/sovd-campaign.sh` | SOVD request time by path and load |
| `tools/lifecycle-faults.py` | crash and hang injection into an app S-CORE supervises |
| `tools/kuksalat.py`, `tools/bridge-campaign.sh` | a signal's time through the KUKSA databroker, by sender |
| `tools/summarize.py` | the tables, from a results folder |
| `bridge/` | the S-CORE example the KUKSA bridge links against, the configurations, and a trial patch |

## Candidate hypotheses

Each becomes a package of its own, declared before it runs:

1. **Diagnostics beside driving.** SOVD sessions on a slice of their own leave the ADAS slice's p99
   within exp-001's threshold, also during an OTA burst.
2. **Packaging.** The launch manager's reaction to a crash is the same in a container, a microVM and
   a full VM, within the spread between repetitions.
3. **The bridge across a slice.** exp-016's method, with the signal entering over `mw::com`.
4. **Diagnosing a fault S-CORE caught.** From a crash in a supervised app to its fault read over
   SOVD. S-CORE's fault library is specified and not implemented yet, so this waits for it.
