# exp-019 — a CAN FD command through a zone gateway, under uplink load

Does an uplink saturated by infotainment traffic delay a command that reaches a door ECU over a
CAN FD bus? A probe on the uplink side sends `WindowCommand` to the zone controller's gateway,
which puts it on the front-left bus; the door ECU answers with `WindowStatus`, which the gateway
sends back over the ADAS slice and the shaped uplink. The probe times each round trip.

| Arm | Load | Slice of the load |
|---|---|---|
| `idle` | none | none |
| `l50`, `l80`, `l100`, `l120` | 250, 400, 500 and 600 Mbit/s: 0.5x to 1.2x the 500 Mbit/s uplink | infotainment |
| `ctl100`, `ctl120` | 500 and 600 Mbit/s | ADAS, the command's own slice |

The slices carry exp-001's queue classes: ADAS is guaranteed 100 Mbit/s at the highest priority,
infotainment is capped at 400 Mbit/s. The control arms are not part of the hypothesis. They put
the same load where the command travels, so that a pass in the loaded arms shows the slice
classes protecting the command, not a path that no load reaches.

This is a message-path test: the door ECU runs `vxcangw echo`, which copies each command's
payload into its answer at once. It times the path through the gateway, the bus and the network,
not door software (`ARCHITECTURE.md` §6.0.3).

## The package

This folder is the `vxp/1` package `vxedge/exp-019`, version 0.1.0 (`vxp.yaml`). It needs vxedge
0.36.0 or later, which brings CAN buses, the vehicle's `gateways` and the `can-rtt-probe`
measurement (`ARCHITECTURE.md` §6.0.1 and §6.0.3).

- `vehicle.yaml`: the zone controller `zonefl` and the door ECU `doorfl` on the CAN FD link
  `can-fl`, whose DBC is `assets/zone-fl.dbc`; the gateway `gw-fl` on `zonefl`, which routes the
  two messages; and one load device on each slice.
- `parts.yaml`: the door ECU's echo and the loads.
- `main.yaml`: the probe `door-path` at 200 requests a second, and the arms. Each loaded arm
  passes when its median p99 is within 2x of idle's and under 1 ms, and no trial lost a request.
  The `control` criterion holds when the command's own slice, loaded, is slower than `l120`.

Run it through vxAPI, from inside this folder:

```bash
vxedge campaign plan --profile repro          # the 35 trials, checked; touches nothing
vxedge campaign start --profile repro         # one archive per trial, then the verdict
```

`quick` checks the pipeline only and is never reported.
