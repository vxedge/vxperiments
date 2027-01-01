"""Offline exp-024 contract and engine tests. All samples are artificial."""
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "experiments/exp-024"
TOOL = PACKAGE / "tools/backlog.py"
reader = runpy.run_path(str(TOOL))
VX = os.environ.get("VXEDGE", "vxedge")


def sha(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()


def runs():
    return list(reader["control"]())


def observations(source):
    return reader["reduce_runs"](source, {"origin": "synthetic"})


def shift(arm, stage, delta):
    for sample in arm["streams"][stage]:
        sample[2] += delta


class Backlog(unittest.TestCase):
    def test_control(self):
        rows = list(map(json.loads, subprocess.check_output(
            [sys.executable, "-I", TOOL, "control"], text=True).splitlines()))
        self.assertEqual(rows, observations(runs()))
        self.assertEqual(rows[-1]["delivery_floor_us"], 146760)
        self.assertEqual(rows[-1]["origin"], "synthetic")
        data = runs()
        for occurrence in data[0]["streams"]["consume"][:100]:
            occurrence[2] += 1000
        self.assertEqual(observations(data), rows)

    def test_incomplete(self):
        for edit in [
            lambda d: d.pop(),
            lambda d: d[1].update(arm="B"),
            lambda d: d[1].update(run=d[0]["run"]),
            lambda d: d[1].update(continuous=False),
            lambda d: d[2].update(boot="restarted"),
            lambda d: d[1]["depth"].pop(),
            lambda d: d[1]["depth"][100].__setitem__(0, 0),
            lambda d: d[1]["streams"]["enqueue"].pop(),
            lambda d: d[1]["streams"]["consume"][80].__setitem__(0, 79),
            lambda d: d[1]["streams"]["broker"][105].__setitem__(1, 0),
            lambda d: shift(d[0], "consume", -4000),
            lambda d: d[1]["clocks"]["broker"].update(drift_ppm=100),
            lambda d: d[1]["clocks"]["broker"]["before"].__setitem__(2, 0),
            lambda d: d[1]["clocks"]["broker"]["after"].__setitem__(1, 123),
        ]:
            data = runs()
            edit(data)
            with self.assertRaises(ValueError):
                observations(data)

    def test_import(self):
        digest = sha(b"test package")
        doc = dict(schema="speed-backlog/1", origin="bench", package=digest, runs=runs(),
                   manifest=sha((PACKAGE/"main.yaml").read_bytes()), configuration=sha(b"config"),
                   calibration_log=sha(b"time"), source_log=sha(b"signal"), bench="fixture",
                   kernel="test", pinning="test", governor="test", tools="test",
                   timestamping="test", reference="fixture")
        for run in doc["runs"]:
            run["workload"] = doc["configuration"] if run["arm"] == "L" else "off"
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"capture.json"
            def invoke(expected, package=digest):
                return subprocess.run([sys.executable, "-I", TOOL, "bench", path, expected, package],
                                      text=True, capture_output=True)
            path.write_text(json.dumps(doc))
            archive = sha(path.read_bytes())
            result = invoke(archive)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout.splitlines()[-1])["archive"], archive)
            bad = [invoke(digest), invoke(archive, archive)]
            for field in ("origin", "manifest", "calibration_log", "kernel"):
                path.write_text(json.dumps({**doc, field: ""}))
                bad.append(invoke(sha(path.read_bytes())))
            path.write_text('{"origin":"bench",' + json.dumps(doc)[1:])
            bad.append(invoke(sha(path.read_bytes())))
            doc["runs"][1]["workload"] = "off"
            path.write_text(json.dumps(doc))
            bad.append(invoke(sha(path.read_bytes())))
            for result in bad:
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")

    def test_engine(self):
        def evaluate(rows):
            with tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                (root/"out").mkdir()
                (root/"out/paired.txt").write_text("".join(json.dumps(r)+"\n" for r in rows))
                target = root/"trials"
                subprocess.run([sys.executable, ROOT/"scripts/frozen-checks.py", root, PACKAGE, target],
                               check=True, capture_output=True)
                result = subprocess.run([VX, "results", "verdict", "--json", "--experiment",
                                         PACKAGE, target], capture_output=True, text=True)
                self.assertIn(result.returncode, (0, 1), result.stderr)
                criterion, = json.loads(result.stdout)["criteria"]
                self.assertEqual(criterion["id"], "subscriber-backlog")
                return criterion["outcome"]

        rows = observations(runs())
        self.assertEqual(evaluate(rows), "pass")
        for added in (10000, 20000, 50000, 90000, 95000, 95001, 105000):
            with self.subTest(added_us=added):
                data = list(reader["control"](added))
                expected = int(added > 95000)
                self.assertEqual(data[1]["depth"][:2], [[0, 0], [1, expected]])
                measured = observations(data)
                self.assertEqual(measured[-1]["depth_floor"], expected)
                self.assertEqual(evaluate(measured), "pass" if expected else "fail")
        for incomplete in (rows[1:], rows[:-1], rows + rows[-1:]):
            self.assertNotEqual(evaluate(incomplete), "pass")
        for scenario in ("no delay", "upstream", "flat depth", "no recovery", "not drained"):
            with self.subTest(scenario=scenario):
                data = runs()
                if scenario == "no delay":
                    shift(data[1], "consume", -150000)
                elif scenario == "upstream":
                    shift(data[1], "enqueue", 20000)
                elif scenario == "flat depth":
                    data[1]["depth"] = data[0]["depth"]
                elif scenario == "no recovery":
                    shift(data[2], "consume", 150000)
                else:
                    data[2]["depth"] = data[1]["depth"]
                self.assertEqual(evaluate(observations(data)), "fail")


if __name__ == "__main__":
    unittest.main()
