"""Read exactly one bounded kv2 Vehicle.Speed subscription. Never contact a broker."""
import argparse
import json
import math
import sys

SIGNAL = "Vehicle.Speed"


def unique(items):
    if len(dict(items)) != len(items):
        raise ValueError("duplicate field")
    return dict(items)


def number(value):
    return type(value) in (float, int) and math.isfinite(value)


def records(source, count, archived):
    opened = done = trailer = False
    seen = 0
    previous = 0
    for raw in iter(lambda: source.readline(4097), b""):
        if len(raw) > 4096 or not raw.endswith(b"\n"):
            raise ValueError("oversize or partial line")
        item = json.loads(raw.decode("utf8"), object_pairs_hook=unique)
        if not isinstance(item, dict):
            raise ValueError("expected object")
        op = item.get("op")
        result = item.get("result")
        if done:
            if not archived or trailer or op != "vx.step" or item.get("exit") != 0:
                raise ValueError("unexpected trailer")
            trailer = True
        elif not opened:
            if (op, result, item.get("paths")) != ("subscribe", "open", [SIGNAL]):
                raise ValueError("expected speed subscription")
            opened = True
        elif op == "subscribe" and result == "done":
            if type(item.get("responses")) is not int or item["responses"] != count:
                raise ValueError("response count mismatch")
            done = True
        else:
            value, stamp = item.get("value"), item.get("t")
            if (op, result, item.get("path")) != ("update", "ok", SIGNAL):
                raise ValueError("unexpected event")
            if seen >= count or not number(value) or value < 0:
                raise ValueError("unexpected or invalid speed")
            if not number(stamp) or stamp <= 0 or stamp < previous:
                raise ValueError("invalid client clock")
            previous = stamp
            yield dict(op="sample", seq=seen, signal=SIGNAL, value=value,
                       received_s=stamp, snapshot=seen == 0)
            seen += 1
    if not done or seen != count:
        raise ValueError("incomplete subscription")
    yield dict(op="complete", count=seen)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("count", type=int)
    parser.add_argument("log", nargs="?")
    args = parser.parse_args()
    if not 1 <= args.count <= 10000:
        parser.error("count outside 1..10000")
    try:
        with open(args.log, "rb") if args.log else sys.stdin.buffer as source:
            for record in records(source, args.count, bool(args.log)):
                print(json.dumps(record, sort_keys=True, allow_nan=False), flush=True)
    except (ValueError, OSError, OverflowError, RecursionError):
        sys.exit("invalid or incomplete speed subscription")
