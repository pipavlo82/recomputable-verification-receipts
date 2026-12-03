"""Compare the privately supplied executables without redistributing their contents."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

PINS = {
    "old": "8d1943950a436120e3a713bbe326db2450ab4fdcc884bcac6ef40bceee089971",
    "fixed": "62ab4ca8b9556eddb89fa56928431d1412904b7f422c131e405696d01737a08f",
    "old_runner": "7a5624b85c109b9021a181e53b8666f2f03eb79e7990eb84d28dc8d7356b5255",
    "new_runner": "542c5ef13f236ab0f51f3ad64d935c67b57a5b4dd1711849f8e5465d8d5e21dd",
    "spec": "2a3937f28fe36ec3962183608ae7af85e03fbaeb9e011d35603a4d67780b075d",
}
FAILURES = ["FAIL  M byteLength with embedded LF  accepted", "FAIL  M digest with embedded LF  accepted"]

def sha(data):
    return hashlib.sha256(data).hexdigest()

def require(ok, message):
    if not ok:
        raise ValueError(message)

def read_pinned(args):
    data = {key: getattr(args, key).read_bytes() for key in PINS}
    for key, raw in data.items():
        require(sha(raw) == PINS[key], "SHA-256 mismatch: " + key)
    return data

def main():
    parser = argparse.ArgumentParser(__doc__)
    for name in (*PINS, "out", "private_logs"):
        parser.add_argument("--" + name.replace("_", "-"), type=Path, required=True, dest=name)
    args = parser.parse_args()
    data = read_pinned(args)
    args.private_logs.mkdir(parents=True, exist_ok=True)
    results = []
    inherited = None
    for label, impl, runner, total, passed in [
        ("historical", "old", "old_runner", 45, 45),
        ("old-new", "old", "new_runner", 48, 46),
        ("fixed-new", "fixed", "new_runner", 48, 48),
    ]:
        stable = None
        for mode in ("normal", "repeat", "optimized"):
            with tempfile.TemporaryDirectory() as temp:
                work = Path(temp)
                for name, content in [("rvr_canon.py", data[impl]), ("run_cases.py", data[runner]), ("erc-8404.md", data["spec"])]:
                    (work / name).write_bytes(content)
                cmd = [sys.executable, "-I", "-B"] + (["-O"] if mode == "optimized" else []) + ["run_cases.py", "erc-8404.md"]
                run = subprocess.run(cmd, cwd=work, capture_output=True, timeout=90)
            for name, raw in [("stdout", run.stdout), ("stderr", run.stderr)]:
                (args.private_logs / f"{label}-{mode}.{name}").write_bytes(raw)
            normalized = run.stdout.replace(b"\r\n", b"\n")
            lines = normalized.decode().splitlines()
            rows = [s for s in lines if s.startswith(("PASS  ", "FAIL  "))]
            actual_fail = [s for s in rows if s.startswith("FAIL  ")]
            totals = [s for s in lines if s.startswith("TOTAL")]
            require(run.returncode == 0 and not run.stderr, f"{label}/{mode} process failure")
            require(totals == [f"TOTAL {total}  PASS {passed}  FAIL {total-passed}"], str(totals))
            require(len(rows) == total and len(actual_fail) == total-passed, "row count")
            require(actual_fail == (FAILURES if label == "old-new" else []), "unexpected failures")
            if inherited is None:
                inherited = rows[:45]
            require(inherited == rows[:45], "original rows changed")
            if label != "historical":
                require(rows[45] == "PASS  M control accepted", "positive control")
            if label == "fixed-new":
                require(rows[-2].endswith("rejected BYTE_LENGTH") and rows[-1].endswith("rejected MEMBER_DIGEST"), "reason mismatch")
            digest = sha(normalized)
            require(stable in (None, digest), "nonrepeatable stdout")
            stable = digest
            results.append(dict(pair=label, mode=mode, total=total, passed=passed, failed=len(actual_fail), exit=run.returncode, stdout_lf_sha256=digest, stderr_sha256=sha(run.stderr)))
    read_pinned(args)
    args.out.write_text(json.dumps(dict(classification="post-disclosure validation", pins=PINS, runs=results), indent=2)+"\n", encoding="utf-8", newline="\n")
    print("historical 45/45; old/new 46/48; fixed/new 48/48; 3 modes per pairing")

if __name__ == "__main__":
    main()
