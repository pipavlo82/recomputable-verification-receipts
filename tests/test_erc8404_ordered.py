"""Run the new ERC-8404 profile alongside the existing repository gates."""
import json
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
GATE = ROOT / "conformance" / "erc8404-1325d22d" / "check.py"


class OrderedRecomputationTests(unittest.TestCase):
    def test_python_and_typescript(self):
        run = subprocess.run(
            [sys.executable, "-I", "-B", "-S", str(GATE)],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=300,
        )
        self.assertEqual(run.returncode, 0, run.stderr.decode("utf-8", "replace"))
        summary = json.loads(run.stdout)
        self.assertEqual(summary["status"], "PASS")
        self.assertEqual(summary["checks"]["rawIdenticalReports"], summary["checks"]["taggedRequests"])
        print(run.stdout.decode("utf-8").strip())


if __name__ == "__main__":
    unittest.main()
