#!/usr/bin/env python3
"""sovdperf: request-to-response time of SOVD GET requests, one at a time on a kept-open connection.

Usage: sovdperf.py BASE_URL --count N --warmup N --gap-ms MS NAME=PATH...

Requests rotate over the named paths, so a change in the host reaches every path alike. Prints one
JSON line per name: the count, the responses that were not 200, and the latency's min, p50, p90,
p99, p99.9, max and mean in microseconds. Percentiles are nearest-rank. Time is the monotonic clock
of this process, from just before the request is sent until the body is read.
"""
import argparse, http.client, json, math, sys, time
from urllib.parse import urlsplit


def main():
    a = argparse.ArgumentParser()
    a.add_argument("base")
    a.add_argument("paths", nargs="+")
    a.add_argument("--count", type=int, default=1000)
    a.add_argument("--warmup", type=int, default=50)
    a.add_argument("--gap-ms", type=float, default=5)
    a.add_argument("--samples", help="also write every sample to this CSV file")
    o = a.parse_args()
    u = urlsplit(o.base)
    c = http.client.HTTPConnection(u.hostname, u.port, timeout=10)

    def call(method, path, body=None, headers=None):
        t = time.perf_counter_ns()
        c.request(method, u.path + "/" + path, body, headers or {})
        r = c.getresponse()
        data = r.read()
        return (time.perf_counter_ns() - t) / 1000, r.status, data

    _, status, data = call("POST", "authorize", json.dumps({"client_id": "perf", "client_secret": "perf"}),
                           {"Content-Type": "application/json"})
    if status != 200:
        sys.exit(f"authorize answered {status}")
    auth = {"Authorization": "Bearer " + json.loads(data)["access_token"]}
    names = [p.split("=", 1) for p in o.paths]
    lat, bad = {n: [] for n, _ in names}, {n: 0 for n, _ in names}
    for i in range(o.warmup + o.count):
        for n, p in names:
            us, status, _ = call("GET", p, headers=auth)
            if i >= o.warmup:
                if status == 200:
                    lat[n].append(us)
                else:
                    bad[n] += 1
            time.sleep(o.gap_ms / 1000)
    if o.samples:
        with open(o.samples, "w") as f:
            f.write("name,index,us\n")
            for n in lat:
                f.writelines(f"{n},{i},{v:.1f}\n" for i, v in enumerate(lat[n]))
    for n in lat:
        v = sorted(lat[n])
        q = lambda p: round(v[max(0, math.ceil(p * len(v)) - 1)], 1) if v else None
        print(json.dumps({"name": n, "count": len(v), "failed": bad[n], "min_us": q(0), "p50_us": q(.5),
                          "p90_us": q(.9), "p99_us": q(.99), "p999_us": q(.999), "max_us": q(1),
                          "mean_us": round(sum(v) / len(v), 1) if v else None}), flush=True)


main()
