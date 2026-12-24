# exp-022: H1 with a same-slice control

This folder is the `vxp/1` package `vxedge/exp-022`. **It has no published result yet.**

exp-001 (H1) shows that infotainment load beyond the uplink rate leaves the ADAS slice's p99 near
idle. It has no arm in which the load is not kept apart, so on its own it does not show that the
slice classes are the cause. This package adds that arm. The slices, uplink, probe, repetitions and
windows are exp-001's; the vehicle has one more load device, on the ADAS slice.

| Arm | Load | Slice of the load |
|---|---:|---|
| `idle` | 0 | none |
| `other600` | 600 Mbit/s, 1.2x the uplink | infotainment |
| `same100` | 100 Mbit/s, below the ADAS ceiling | ADAS, the probe's own |
| `same600` | 600 Mbit/s | ADAS, the probe's own |

Two criteria are judged. `separate` is H1's rule on `other600`. `control` passes when `same600`
raises p99 beyond the bound `separate` must stay within. If `control` fails, a pass of `separate`
says nothing about slicing.

The control overloads a class with a 200 Mbit/s ceiling. It is not a gateway with shaping removed.

```bash
vxedge campaign plan --profile repro          # the 20 trials, checked; touches nothing
vxedge campaign start --profile repro         # one archive per trial, then the verdict
```
