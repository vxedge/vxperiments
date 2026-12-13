#!/usr/bin/env python3
"""Summary tables from a results folder of exp-020: median of the repetitions' percentiles, and
their range. Usage: summarize.py RESULTS_DIR"""
import csv, json, pathlib, statistics as st, sys
d = pathlib.Path(sys.argv[1])
rows = [json.loads(l) for l in (d / "sovd.jsonl").read_text().splitlines()]
print("SOVD request time, us: median over repetitions (min-max)")
for c in ("idle", "other", "same"):
    for n in ("gateway", "adapter", "ecu"):
        r = [x for x in rows if x["condition"] == c and x["name"] == n]
        f = lambda k: f"{st.median(x[k] for x in r):8.0f} ({min(x[k] for x in r):.0f}-{max(x[k] for x in r):.0f})"
        print(f"  {c:6}{n:9} n={len(r)} failed={sum(x['failed'] for x in r)} p50 {f('p50_us')}  p99 {f('p99_us')}")
print("Launch manager reaction, ms: median (min-max) over faults")
rows = list(csv.DictReader((d / "lifecycle.csv").open()))
for c in ("idle", "same"):
    for k in ("crash", "hang"):
        r = [x for x in rows if x["condition"] == c and x["fault"] == k]
        f = lambda n: f"{st.median(float(x[n]) for x in r):.1f} ({min(float(x[n]) for x in r):.1f}-{max(float(x[n]) for x in r):.1f})"
        print(f"  {c:6}{k:6} n={len(r)} detected {f('detected_ms')}  fallback {f('fallback_ms')}")
for name in ("bridge.jsonl", "bridge-sleep-patch-noisy.jsonl"):
    rows = [json.loads(l) for l in (d / name).read_text().splitlines()]
    print(name)
    for s in ("bridge", "grpc"):
        r = [x for x in rows if x["sender"] == s]
        f = lambda g: f"{st.median(map(g, r)):.1f} ({min(map(g, r)):.1f}-{max(map(g, r)):.1f})"
        print(f"  {s:7} n={len(r)} p50 us {f(lambda x: x['latency']['p50_us'])}  p99 us {f(lambda x: x['latency']['p99_us'])}  cpu % {f(lambda x: x['broker_cpu_pct'])}")
