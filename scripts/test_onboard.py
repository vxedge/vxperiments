"""Offline contract checks for the speed producer, without a broker."""
import io
import json
from pathlib import Path
import runpy
import unittest

records = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                             "experiments/exp-021/tools/speed.py"))["records"]
OPEN = dict(op="subscribe", result="open", paths=["Vehicle.Speed"])
ROW = dict(op="update", result="ok", path="Vehicle.Speed", value=37.5, t=100)
DONE = dict(op="subscribe", result="done", responses=2)
STEPS = [OPEN, ROW, dict(ROW, value=0, t=101), DONE]


def stream(items):
    return b"".join((json.dumps(x) + "\n").encode() for x in items)


class Speed(unittest.TestCase):
    def test_source_and_archive(self):
        data = stream(STEPS)
        observed = list(records(io.BytesIO(data), 2, False))
        self.assertEqual([r["value"] for r in observed[:-1]], [37.5, 0])
        self.assertEqual([r["snapshot"] for r in observed[:-1]], [True, False])
        self.assertEqual(observed[-1], {"op": "complete", "count": 2})
        trailer = stream([{"op": "vx.step", "exit": 0, "timed_out": False}])
        self.assertEqual(list(records(io.BytesIO(data + trailer), 2, True)), observed)
        with self.assertRaises(ValueError):
            list(records(io.BytesIO(data + trailer), 2, False))

    def test_refuse_partial_or_foreign(self):
        for items in [STEPS[:-1], STEPS[1:], [OPEN, ROW, DONE], STEPS + [ROW],
                      [OPEN, ROW, ROW, ROW, DONE], STEPS[:-1] + [dict(DONE, responses=1)]]:
            with self.assertRaises(ValueError):
                list(records(io.BytesIO(stream(items)), 2, False))
        for patch in [dict(value=x) for x in (None, True, -1, float("nan"), float("inf"))] + [
                dict(t=99), dict(path="Vehicle.Other"), dict(result="error")]:
            with self.assertRaises(ValueError):
                list(records(io.BytesIO(stream([OPEN, ROW, dict(ROW, **patch), DONE])), 2, False))

    def test_bounded_and_unambiguous(self):
        for data in [stream(STEPS)[:-1], b"x" * 4097, stream(STEPS).replace(
                b'"value": 37.5', b'"value": 2, "value": 37.5')]:
            with self.assertRaises(ValueError):
                list(records(io.BytesIO(data), 2, False))


if __name__ == "__main__":
    unittest.main()
