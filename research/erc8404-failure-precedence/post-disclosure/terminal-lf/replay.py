"""Exercise full case construction in each pinned Python and TypeScript snapshot."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
PINS = {
    "rc2": "ef91c239c43c30792fddf9dc7373295c1816b2047719587668d3dc370a95a74b",
    "published": "d009c5685efadf6c21c0fb5a1df81694f89b4b47d4188a8f3883c0b3243ca3ad",
    "pr11": "b6c6ce8f07ed64f8d3b9e3acbc9b9482238a593c616365c56a009a59f24990a5",
}

def main():
    args = argparse.ArgumentParser()
    args.add_argument("--archives", required=True, type=Path)
    args.add_argument("--out", required=True, type=Path)
    p = args.parse_args()
    fixtures = HERE / "vectors.json"
    expect = [(v["id"], v["expected"]) for v in json.loads(fixtures.read_bytes())]
    report = {}
    for version, pin in PINS.items():
        blob = p.archives / (version + ".zip")
        if hashlib.sha256(blob.read_bytes()).hexdigest() != pin:
            raise ValueError("snapshot mismatch: " + version)
        with tempfile.TemporaryDirectory() as temp:
            with zipfile.ZipFile(blob) as archive:
                archive.extractall(temp)
            package = Path(temp) / "conformance/rvr-v0"
            (package / "probe.ts").write_bytes((package / "adapter.ts").read_bytes() +
                b"\nexport { parseJsonBytes, loadJson, makeBundle, GateRejection, canonicalDigest }\n")
            shutil.copyfile(HERE / "worker.ts", package / "worker.ts")
            baseline = None
            report[version] = {"archive_sha256": pin, "runs": []}
            python = [sys.executable, "-I", "-B"]
            bun = shutil.which("bun")
            if not bun:
                raise RuntimeError("Bun unavailable")
            for mode, cmd in [
                ("python-normal", python+[HERE/"worker.py"]), ("python-repeat", python+[HERE/"worker.py"]),
                ("python-optimized", python+["-O", HERE/"worker.py"]), ("typescript-normal", [bun, package/"worker.ts"]),
                ("typescript-repeat", [bun, package/"worker.ts"]),
            ]:
                run = subprocess.run([*cmd, package, fixtures], capture_output=True, timeout=60)
                if run.returncode or run.stderr:
                    raise RuntimeError(f"{version}/{mode}: {run.returncode} {run.stderr.decode(errors='replace')}")
                rows = json.loads(run.stdout)
                if [(r["id"],r["status"]) for r in rows] != expect:
                    raise ValueError(f"unexpected verdict at {version}/{mode}: {rows}")
                if rows[0]["receipt"] != rows[1]["receipt"] or len(rows[0]["receipt"]) != 6:
                    raise ValueError("document LF changed receipt or envelope")
                if baseline is not None and rows != baseline:
                    raise ValueError(f"differential mismatch at {version}/{mode}")
                baseline = rows
                report[version]["runs"].append(dict(mode=mode, exit=run.returncode, cases=len(rows)))
            report[version]["rows"] = baseline
    p.out.write_text(json.dumps(report, indent=2, sort_keys=True)+"\n", encoding="utf-8", newline="\n")
    print("6 wire inputs x 3 snapshots x 5 runs = 90 matched executions")
if __name__ == "__main__":
    main()
