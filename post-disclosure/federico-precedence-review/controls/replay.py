"""Compare four policy arms against independent expected report bytes and stage traces."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from oracle import MODES, wire_cases, write
from subjects import load_reviewed, mutations, replace_once, variants


def dump(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode()


def digest(value):
    return sha256(value).hexdigest()


def execute(command, data):
    child = subprocess.run(command, input=data, capture_output=True, timeout=30)
    if child.returncode or child.stderr:
        return None, {"exit": child.returncode, "stderr": child.stderr.decode("utf-8", "replace"),
                      "stdout": child.stdout.decode("utf-8", "replace")}
    try:
        payload = json.loads(child.stdout)
        if not isinstance(payload, dict):
            raise ValueError("expected case map")
    except (ValueError, UnicodeError) as exc:
        return None, {"exit": child.returncode, "invalid_output": str(exc)}
    return payload, None


def mismatches(actual, expected, variant):
    if actual.keys() != expected.keys():
        raise ValueError("subject case inventory differs")
    changed = []
    for name, got in actual.items():
        if not isinstance(got, dict) or set(got) != ({"report_hex", "trace", "result_hex", "diagnostic"}
                                                    if variant == "diagnostic-only"
                                                    else {"report_hex", "trace", "result_hex"}):
            raise ValueError(f"unexpected subject result shape: {name}")
        report = bytes.fromhex(got["report_hex"])
        decoded = json.loads(report)
        if (not isinstance(decoded, dict) or not isinstance(decoded.get("reason"), str)
                or not isinstance(decoded.get("status"), str) or type(decoded.get("evaluationPerformed")) is not bool):
            raise ValueError(f"unexpected report bytes: {name}")
        if got["result_hex"] is not None:
            json.loads(bytes.fromhex(got["result_hex"]))
        if not isinstance(got["trace"], list) or not all(isinstance(step, str) for step in got["trace"]):
            raise ValueError(f"unexpected trace: {name}")
        if "diagnostic" in got:
            diag = got["diagnostic"]
            if (not isinstance(diag, dict) or set(diag) != {"trace", "state", "observedDigest"}
                    or not isinstance(diag["state"], str) or not isinstance(diag["trace"], list)):
                raise ValueError(f"unexpected diagnostic object: {name}")
        want = expected[name]["expected"][variant]
        properties = ("report_hex", "result_hex", "trace", "diagnostic")
        fields = [field for field in properties if got.get(field) != want.get(field)]
        if fields:
            changed.append({"case": name, "changed_fields": fields, "actual": got,
                            "expected": {field: want[field] for field in properties if field in want}})
    return changed


def command_for(language, path, optimized=False):
    if language == "python":
        return [sys.executable, "-B", *(["-O"] if optimized else []), str(path)]
    return ["bun", str(path)]


def counts(matrix):
    outcome = {}
    for variant in MODES:
        changed = {}
        for prop in ("report_hex", "status", "reason", "evaluationPerformed", "result_hex", "trace"):
            changed[prop] = [
                key for key, row in matrix.items()
                if row["expected"][variant][prop] != row["expected"]["reviewed"][prop]
            ]
        outcome[variant] = {"changed_counts": {key: len(value) for key, value in changed.items()},
                            "changed_cases": changed}
    return outcome


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    cases, expected = wire_cases()
    wire = dump(cases)
    source = variants(*load_reviewed(root))
    runs, campaign, flags = {}, {}, []
    runtime_modes = (("python", "normal"), ("python", "repeat"), ("python", "optimized"),
                     ("typescript", "normal"), ("typescript", "repeat"))
    with tempfile.TemporaryDirectory() as sandbox:
        isolated = Path(sandbox)
        for policy in MODES:
            runs[policy] = {}
            for language, mode in runtime_modes:
                data = source[policy][0 if language == "python" else 1]
                suffix = "py" if language == "python" else "ts"
                target = isolated / f"{policy}.{suffix}"
                target.write_text(data, encoding="utf-8", newline="\n")
                actual, error = execute(command_for(language, target, mode == "optimized"), wire)
                diffs = []
                if not error:
                    try:
                        diffs = mismatches(actual, expected, policy)
                    except (KeyError, TypeError, ValueError, UnicodeError) as invalid:
                        error = {"invalid_output": str(invalid)}
                key = f"{language}-{mode}"
                runs[policy][key] = {"subject_sha256": digest(data.encode()), "error": error,
                                     "matched": 0 if error else len(cases) - len(diffs),
                                     "output_sha256": None if error else digest(dump(actual)),
                                     "differences": diffs}
                if error or diffs:
                    flags.append([policy, key])
            representative = runs[policy]["python-normal"]["output_sha256"]
            if any(item["output_sha256"] != representative for item in runs[policy].values()):
                flags.append([policy, "cross-runtime-output-mismatch"])
            print(policy, *(x["matched"] for x in runs[policy].values()))
        for name, (arm, edits) in mutations(source).items():
            mutated = source[arm][0]
            for removed, added in edits:
                mutated = replace_once(mutated, removed, added)
            target = isolated / (name + ".py")
            target.write_text(mutated, encoding="utf-8", newline="\n")
            trials = {}
            for mode in ("normal", "repeat", "optimized"):
                actual, error = execute(command_for("python", target, mode == "optimized"), wire)
                diffs = []
                if not error:
                    try:
                        diffs = mismatches(actual, expected, arm)
                    except (KeyError, TypeError, ValueError, UnicodeError) as invalid:
                        error = {"invalid_output": str(invalid)}
                report_changes = [
                    diff["case"] for diff in diffs
                    if {"report_hex", "result_hex"}.intersection(diff["changed_fields"])
                ]
                diagnostic_changes = [diff["case"] for diff in diffs if "diagnostic" in diff["changed_fields"]]
                if error:
                    outcome = "ERROR"
                    flags.append([name, mode])
                elif report_changes:
                    outcome = "KILLED_BY_CANONICAL_OUTPUT"
                elif diagnostic_changes:
                    outcome = "KILLED_BY_LOCAL_DIAGNOSTIC_CONTRACT"
                else:
                    outcome = "SURVIVED"
                trials[mode] = {"status": outcome, "report_or_result_changes": report_changes,
                                "diagnostic_changes": diagnostic_changes, "differences": diffs,
                                "error": error}
            campaign[name] = {"subject": arm, "mutant_sha256": digest(mutated.encode()),
                              "source_edits": [{"removed": old, "inserted": new} for old, new in edits],
                              "runs": trials}
            print(name, *(run["status"] for run in trials.values()))
    args.out.mkdir(parents=True, exist_ok=True)
    write(args.out / "VECTORS.json", cases)
    write(args.out / "COMBINED_FAILURE_MATRIX.json", {
        "model_scope": "Differential of exact reviewed models and anchored local experimental edits",
        "inputs": "VECTORS.json",
        "count": len(cases),
        "cases": expected,
        "comparison_to_reviewed": counts(expected),
        "runtime_results": runs,
    })
    write(args.out / "MUTATION_RESULTS.json", {
        "python_modes": ["normal", "repeat", "optimized"],
        "typescript_physical_mutations": "NOT_RUN",
        "rule": "Crashes, invalid output and trace-only changes do not kill. Local diagnostic changes are counted separately.",
        "unexpected_failures": flags,
        "variants": campaign,
    })
    return bool(flags)


if __name__ == "__main__":
    raise SystemExit(main())
