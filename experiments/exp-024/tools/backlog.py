"""Reduce sealed Vehicle.Speed bench captures to paired measurements. No device I/O."""
from bisect import bisect_right
import hashlib
import json
import re
import statistics
import sys
from pathlib import Path

# Balanced order. Recovery immediately follows load in either sequence.
ORDERS = ("BLR", "LRB", "LRB", "BLR", "LRB", "BLR")
STAGES = ("publish", "broker", "enqueue", "consume")
LIMIT = 32 * 1024 * 1024


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def integer(n):
    return type(n) is int and 0 <= n < 2**53


def sha(value):
    return isinstance(value, str) and re.fullmatch(r"sha256:[0-9a-f]{64}", value)


def unique(items):
    obj = dict(items)
    require(len(obj) == len(items), "duplicate field")
    return obj


def capture(path, expected, package):
    require(sha(expected) and sha(package), "expected archive and package digests")
    with Path(path).open("rb") as stream:
        data = stream.read(LIMIT + 1)
    require(len(data) <= LIMIT and "sha256:" + hashlib.sha256(data).hexdigest() == expected,
            "size or archive digest")
    doc = json.loads(data.decode("utf8"), object_pairs_hook=unique)
    require(doc["schema"] == "speed-backlog/1" and doc["origin"] == "bench"
            and doc["package"] == package, "wrong study or package")
    manifest = Path(__file__).resolve().parents[1] / "main.yaml"
    require(doc["manifest"] == "sha256:" + hashlib.sha256(manifest.read_bytes()).hexdigest(),
            "manifest mismatch")
    for key in ("configuration", "source_log", "calibration_log"):
        require(sha(doc[key]), "missing evidence digest")
    for key in ("bench", "kernel", "pinning", "governor", "tools", "timestamping", "reference"):
        require(isinstance(doc[key], str) and doc[key].strip(), "missing setup metadata")
    runs = doc["runs"]
    require(isinstance(runs, list) and len(runs) == 18, "expected six complete blocks")
    for run in runs:
        require(run["workload"] == (doc["configuration"] if run["arm"] == "L" else "off"),
                "workload assignment")
    return runs


def control(added_us=150000):
    """Known positive signal for exercising the measurement path without a bench."""
    for index, arm in enumerate("".join(ORDERS)):
        start = 1700000000000000 + index * 80000000
        wait = 5000 + (added_us if arm == "L" else 0)
        streams = {}
        for stage, delay in zip(STAGES, (0, 5000, 10000, 10000 + wait)):
            streams[stage] = [[i, i % 2 * 20, start + i * 100000 + delay] for i in range(700)]
        # Count earlier FIFO items still pending just before this enqueue.
        ends = [row[2] for row in streams["consume"]]
        depth = [[i, i - bisect_right(ends, t, 0, i)]
                 for i, _, t in streams["enqueue"]]
        calibration = dict(before=[start, start, 100], after=[start+71000000, start+71000000, 100],
                           drift_ppm=20)
        yield dict(arm=arm, run=str(index), boot="fixture", start_us=start, load_milli=0,
                   continuous=True, clocks={stage: calibration for stage in STAGES},
                   depth=depth, streams=streams)


def clock(clock_data, start):
    a, b = clock_data["before"], clock_data["after"]
    ppm = clock_data["drift_ppm"]
    for reading in (a, b):
        require(isinstance(reading, list) and len(reading) == 3 and
                all(integer(x) for x in reading) and reading[2] > 0, "invalid calibration")
    span = b[0] - a[0]
    require(integer(ppm) and 0 < ppm <= 1000 and 0 < span <= 90000000
            and a[0] <= start and b[0] >= start + 70000000 and b[1] > a[1], "clock coverage")
    offsets = [local - utc for local, utc, _ in (a, b)]
    require(abs(offsets[1]-offsets[0]) * 1000000 <= span*ppm + (a[2]+b[2])*1000000,
            "inconsistent drift")
    error = max(abs(offsets[0])+a[2], abs(offsets[1])+b[2]) + (span*ppm+1999999)//2000000
    require(error <= 2000, "clock uncertainty")
    return b[0], error


def measure(run):
    start = run["start_us"]
    require(integer(start) and start > 0 and integer(run["load_milli"])
            and run["continuous"] is True, "invalid start, load or continuity")
    require(set(run["streams"]) == set(run["clocks"]) == set(STAGES), "missing stage")
    depth = []
    for index, (seq, count) in enumerate(run["depth"]):
        require(integer(seq) and index == seq and integer(count), "queue occurrence mismatch")
        depth.append(count)
    require(len(depth) == 700, "queue observations")
    bounds = {}
    for stage in STAGES:
        stream = run["streams"][stage]
        require(len(stream) == 700, "incomplete stream")
        last, bounds[stage] = clock(run["clocks"][stage], start)
        previous = start - 1
        for i, (seq, value, stamp) in enumerate(stream):
            require(integer(seq) and seq == i and integer(value) and value == i % 2 * 20,
                    "Vehicle.Speed occurrence mismatch")
            require(integer(stamp) and previous < stamp <= last, "time regression or uncovered event")
            if stage == "publish":
                require(abs(stamp - (start + i * 100000)) <= 2000, "source cadence")
            previous = stamp

    rows = {name: [] for name in ("delivery", "wait", "to_broker", "to_queue", "upstream")}
    for i in range(700):
        stamps = [run["streams"][s][i][2] for s in STAGES]
        for j in range(3):
            require(stamps[j+1] - stamps[j] > bounds[STAGES[j]] + bounds[STAGES[j+1]],
                    "ambiguous stage order")
        if i >= 100:
            p, b, q, c = stamps
            for key, value in zip(rows, (c-p, c-q, b-p, q-b, q-p)):
                rows[key].append(value)
    rows["depth"] = depth[100:]
    return {key: statistics.median(values) for key, values in rows.items()}, max(bounds.values()) * 2


def reduce_runs(runs, provenance):
    runs = list(runs)
    require(len(runs) == 3 * len(ORDERS), "incomplete study")
    seen, previous, blocks = set(), 0, []
    for index, order in enumerate(ORDERS):
        arms, errors = {}, {}
        for arm, run in zip(order, runs[index*3:index*3+3]):
            require(run["arm"] == arm, "unexpected arm order")
            for key in ("run", "boot"):
                require(isinstance(run[key], str) and run[key].strip(), "missing run identity")
            require(run["boot"] == runs[index*3]["boot"], "reboot within paired block")
            require(run["run"] not in seen, "duplicate run")
            seen.add(run["run"])
            arms[arm], errors[arm] = measure(run)
            require(run["start_us"] - previous > 4000, "overlapping runs")
            previous = max(run["start_us"] + 70000000, run["streams"]["consume"][-1][2])
        base, load, recovery = (arms[a] for a in "BLR")
        margin = errors["B"] + errors["L"]
        blocks.append(dict(
            op="block", block=index+1, order=order, medians=arms,
            delivery_floor_us=load["delivery"] - base["delivery"] - margin,
            wait_floor_us=load["wait"] - base["wait"] - margin,
            depth_floor=load["depth"] - base["depth"],
            upstream_ceiling_us=max(abs(load[k]-base[k]) for k in
                                    ("to_broker", "to_queue", "upstream")) + margin,
            recovery_ceiling_us=max(abs(recovery[k]-base[k]) for k in base if k != "depth")
                                + errors["B"] + errors["R"],
            residual_depth=abs(recovery["depth"] - base["depth"])))
    # Emit observations only after the whole study validates. Criteria live in main.yaml.
    summary = dict(op="summary", blocks=len(blocks), samples_per_arm=600)
    for key in ("delivery_floor_us", "wait_floor_us", "depth_floor", "upstream_ceiling_us",
                "recovery_ceiling_us", "residual_depth"):
        values = [b[key] for b in blocks]
        summary[key] = min(values) if "floor" in key else max(values)
        q1, _, q3 = statistics.quantiles(values, method="inclusive")
        summary[key + "_q1_median_q3"] = [q1, statistics.median(values), q3]
    return [dict(row, **provenance) for row in [*blocks, summary]]


def main(args):
    if args == ["control"]:
        return reduce_runs(control(), dict(origin="synthetic"))
    if len(args) == 4 and args[0] == "bench":
        _, path, digest, package = args
        return reduce_runs(capture(path, digest, package),
                           dict(origin="bench", archive=digest, package=package))
    raise ValueError("expected control or bench FILE ARCHIVE_SHA PACKAGE_SHA")


if __name__ == "__main__":
    try:
        for record in main(sys.argv[1:]):
            print(json.dumps(record, separators=(",", ":")))
    except (ValueError, TypeError, KeyError, OSError, RecursionError, OverflowError):
        sys.exit("Invalid or incomplete backlog evidence. No measurements emitted.")
