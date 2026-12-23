"""Exercise exp-021 with temporary synthetic logs and the pinned verdict engine."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "experiments/exp-021"


def lines(rows):
    return "".join(json.dumps(row) + "\n" for row in rows)


class Verdict(unittest.TestCase):
    def test_engine(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            out = base / "out"
            out.mkdir()
            speed = [dict(op="subscribe", result="open", paths=["Vehicle.Speed"])]
            for n, (step, value) in enumerate(zip(("seed", "rise", "fall"), (0.0, 37.5, 12.5))):
                update = dict(op="update", result="ok", path="Vehicle.Speed", value=value, t=n+1)
                speed.append(update)
                (out / f"{step}.txt").write_text(lines([dict(update, op="publish")]))
            speed.append(dict(op="subscribe", result="done", responses=3))
            source = out / "speed.txt"
            source.write_text(lines(speed))
            log = subprocess.check_output([sys.executable, "-I", PACKAGE / "tools/speed.py",
                                           "3", source], text=True).splitlines(keepends=True)
            self.assertEqual(len(log), 4)
            for name, samples, expected in [
                ("complete", log, "pass"),
                ("missing", log[:1] + log[2:], "fail"),
                ("reordered", [log[1], log[0], *log[2:]], "fail"),
                ("duplicate", log[:1] + log, "fail"),
                ("incomplete", log[:-1], "fail"),
            ]:
                with self.subTest(name=name):
                    (out / "observations.txt").write_text("".join(samples))
                    archive = base / name
                    subprocess.run([sys.executable, ROOT / "scripts/frozen-checks.py",
                                    base, PACKAGE, archive], check=True, capture_output=True)
                    result = subprocess.run([os.environ.get("VXEDGE", "vxedge"), "results",
                                             "verdict", "--json", "--experiment", PACKAGE, archive],
                                            text=True, capture_output=True)
                    self.assertIn(result.returncode, (0, 1), result.stderr)
                    criterion, = json.loads(result.stdout)["criteria"]
                    self.assertEqual(criterion["id"], "speed-order")
                    self.assertEqual(criterion["outcome"], expected)


if __name__ == "__main__":
    unittest.main()
