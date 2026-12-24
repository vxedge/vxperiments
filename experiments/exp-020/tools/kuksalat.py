#!/usr/bin/env python3
"""kuksalat: one-way time of a signal through a KUKSA databroker, over kuksa.val.v2.

  kuksalat.py sub SERVER PATH COUNT WARMUP     subscribe; one JSON line of percentiles
  kuksalat.py pub SERVER PATH RATE_HZ SECONDS  publish the clock with PublishValue, one at a time
  kuksalat.py act SERVER PATH VALUE            one Actuate

The signal's value is the sender's CLOCK_MONOTONIC in ms, so sender and subscriber must share a
host. The time includes this subscriber's own gRPC receive, alike for every sender compared.
"""
import json
import math
import sys
import time

import grpc
from kuksa.val.v2 import types_pb2 as t
from kuksa.val.v2 import val_pb2 as v
from kuksa.val.v2 import val_pb2_grpc as g


def now():
    return time.clock_gettime_ns(time.CLOCK_MONOTONIC) / 1e6


cmd, server, path = sys.argv[1:4]
channel = grpc.insecure_channel(server)
grpc.channel_ready_future(channel).result(timeout=10)
stub = g.VALStub(channel)

if cmd == "sub":
    count, warm, lat = int(sys.argv[4]), int(sys.argv[5]), []
    for r in stub.Subscribe(v.SubscribeRequest(signal_paths=[path])):
        n = now()
        if path not in r.entries or r.entries[path].value.WhichOneof("typed_value") != "double":
            continue
        lat.append((n - r.entries[path].value.double) * 1000)
        if len(lat) >= count + warm:
            break
    s = sorted(lat[warm:])

    def q(p):
        return round(s[max(0, math.ceil(p * len(s)) - 1)], 1)

    print(json.dumps({"count": len(s), "min_us": q(0), "p50_us": q(.5), "p90_us": q(.9), "p99_us": q(.99), "max_us": q(1)}))
elif cmd == "pub":
    rate, secs = float(sys.argv[4]), float(sys.argv[5])
    start, i = time.monotonic(), 0
    while time.monotonic() - start < secs:
        stub.PublishValue(v.PublishValueRequest(
            signal_id=t.SignalID(path=path), data_point=t.Datapoint(value=t.Value(double=now()))))
        i += 1
        time.sleep(max(0, start + i / rate - time.monotonic()))
elif cmd == "act":
    stub.Actuate(v.ActuateRequest(signal_id=t.SignalID(path=path), value=t.Value(double=float(sys.argv[4]))))
    print("ok")
