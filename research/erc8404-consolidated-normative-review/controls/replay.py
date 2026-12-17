"""Check complete bytes against a fixed reason/phase oracle and run physical controls."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from fixtures import build, write


ROOT = Path(__file__).resolve().parent


def command(args, data):
    proc = subprocess.run(args, input=data, capture_output=True, timeout=30)
    if proc.returncode or proc.stderr:
        return None, {"exit_code": proc.returncode, "stderr": proc.stderr.decode("utf-8", "replace")}
    try:
        return json.loads(proc.stdout), None
    except (UnicodeError, ValueError) as error:
        return None, {"exit_code": proc.returncode, "invalid_output": str(error)}


def differences(got, expected, trace=True):
    if not isinstance(got, dict) or got.keys() != expected.keys():
        raise ValueError("result case inventory differs")
    limited = []
    for name, result in got.items():
        want = expected[name]
        report = bytes.fromhex(result["report_hex"])
        canonical = None if result["result_hex"] is None else bytes.fromhex(result["result_hex"])
        wanted_result = want["canonical_result_utf8"]
        if (report != want["report_utf8"].encode()
                or canonical != (None if wanted_result is None else wanted_result.encode())
                or (trace and result["trace"] != want["trace"])):
            limited.append({"case": name, "expected": want, "actual": result})
    return limited


def segment(source, first, last):
    start = source.index('    trace.append("' + first + '")')
    stop = source.index('    trace.append("' + last + '")', start + 1)
    return source[start:stop]


def replacements(source):
    # Each entry contains the exact removed and inserted source bytes.
    shape = '    if not profile_shape(profile, schema):\n        return gate("PROFILE_SCHEMA_INVALID")\n'
    comparison = '    if sha(canonical(profile)) != receipt["verificationProfileDigest"]:\n        return gate("SELECTED_PROFILE_DIGEST_MISMATCH")\n'
    dependencies = segment(source, "dependency-pins", "payload-availability")
    payloads = segment(source, "payload-availability", "required-capability")
    original_digest = segment(source, "original-digest", "original-projection")
    original_projection = segment(source, "original-projection", "candidate-closure")
    bootstrap_check = '    if bootstrap is None or sha(bootstrap) != case["trusted_bootstrap"]:\n'
    dialect_path = '            return hold("UNSUPPORTED_DIALECT")'
    return {
        "admit-utf8-bom": ('        fail("BOM")', '        data = data[3:]'),
        "repair-invalid-utf8": ('data.decode("utf-8", "strict")', 'data.decode("utf-8", "replace")'),
        "self-authenticate-bootstrap": (
            bootstrap_check + '        return hold("BOOTSTRAP_UNAVAILABLE")',
            '    if bootstrap is None:\n        return hold("BOOTSTRAP_UNAVAILABLE")\n'
            '    if sha(bootstrap) != case["trusted_bootstrap"]:\n'
            '        case["trusted_bootstrap"] = sha(bootstrap)'),
        "omit-manifest-bootstrap-agreement": ('    if profile["bootstrap"] != case["trusted_bootstrap"]:', '    if False:'),
        "profile-digest-before-generic-schema": (shape + '    trace.append("profile-identity")\n' + comparison,
                                                comparison + shape + '    trace.append("profile-identity")\n'),
        "availability-before-profile-binding": (
            comparison, '    if any(value is None for value in case["dependencies"].values()) or "rule" not in case["dependencies"]:\n'
                        '        return hold("DEPENDENCY_UNAVAILABLE")\n' + comparison),
        "payload-availability-before-dependencies": (dependencies + payloads, payloads + dependencies),
        "projection-before-availability": (
            '    trace.append("dependency-pins")',
            '    previous = parse(raw(case["original_hex"]))\n'
            '    if previous.get("outcome") is not None and previous["outcome"] != receipt["outcome"]:\n'
            '        return gate("ORIGINAL_PROJECTION_MISMATCH")\n'
            '    trace.append("dependency-pins")'),
        "interpret-unverified-dialect": (
            '        if sha(supplied) != profile[name]:',
            '        if name == "constraints" and b"urn:example:test-dialect" in supplied:\n'
            '            return hold("UNSUPPORTED_DIALECT")\n'
            '        if sha(supplied) != profile[name]:'),
        "projection-before-original-digest": (original_digest + original_projection, original_projection + original_digest),
        "omit-original-digest": ('    if sha(canonical(original)) != receipt["resultDigest"]:', '    if False:'),
        "unsupported-dialect-is-gate": (dialect_path, '            return gate("UNSUPPORTED_DIALECT")'),
        "unsupported-profile-is-gate": ('        return hold("UNSUPPORTED_PROFILE")', '        return gate("UNSUPPORTED_PROFILE")'),
        "numbers-forbidden-in-raw-schema": (
            'parse(raw(case["dependencies"]["constraints"]), identity=False)',
            'parse(raw(case["dependencies"]["constraints"]), identity=True)'),
        "trim-schema-lf-before-pin": (
            '        if sha(supplied) != profile[name]:',
            '        if sha(supplied.rstrip(b"\\n") if name == "constraints" else supplied) != profile[name]:'),
        "omit-valid-payload-identity": (
            '            if payload is None or (str(len(payload)), sha(payload)) != (member["byteLength"], member["digest"]):',
            '            if payload is None:'),
        "mark-cannot-as-evaluated": ('"evaluationPerformed": result is not None',
                                     '"evaluationPerformed": result is not None or status == "CANNOT_RECOMPUTE"'),
        "force-unavailable-refuted": (
            '"UNVERIFIABLE", "rvr.v0.required_evidence_unavailable"',
            '"REFUTED", "rvr.v0.digest_mismatch"'),
    }


def main():
    cases, expected = build()
    if cases != json.loads((ROOT / "VECTORS.json").read_bytes()):
        raise SystemExit("saved inputs differ from hand-authored controls")
    if expected != json.loads((ROOT.parent / "FAILURE_PRECEDENCE_MATRIX.json").read_bytes()):
        raise SystemExit("saved expectations differ from hand-authored oracle")
    wire = json.dumps(cases, ensure_ascii=False, separators=(",", ":")).encode()
    python = sys.executable
    modes = [
        ("python-normal", [python, "-B", str(ROOT / "reference.py")]),
        ("python-repeat", [python, "-B", str(ROOT / "reference.py")]),
        ("python-optimized", [python, "-B", "-O", str(ROOT / "reference.py")]),
        ("typescript-normal", ["bun", str(ROOT / "reference.ts")]),
        ("typescript-repeat", ["bun", str(ROOT / "reference.ts")]),
    ]
    output, campaign_flags = {}, []
    for mode, args in modes:
        actual, error = command(args, wire)
        errs = [] if error else differences(actual, expected)
        output[mode] = {"tested": len(cases), "failure": error, "differences": errs, "observations": actual}
        if error or errs:
            campaign_flags.append(mode)
        print(f"{mode}: {0 if error else len(cases) - len(errs)}/{len(cases)}")

    source = (ROOT / "reference.py").read_text(encoding="utf-8")
    mutants = {}
    with tempfile.TemporaryDirectory() as tmp:
        sandbox = Path(tmp)
        for name, (old, new) in replacements(source).items():
            if source.count(old) != 1:
                raise SystemExit(f"Mutation anchor not unique: {name}")
            variant = source.replace(old, new, 1)
            path = sandbox / f"{name}.py"
            path.write_text(variant, encoding="utf-8", newline="\n")
            attempts = {}
            for mode, flags in (("normal", []), ("repeat", []), ("optimized", ["-O"])):
                actual, error = command([python, "-B", *flags, str(path)], wire)
                try:
                    diffs = [] if error else differences(actual, expected, trace=False)
                except (KeyError, TypeError, ValueError) as invalid:
                    error, diffs = {"invalid_output": str(invalid)}, []
                status = "ERROR" if error else "KILLED" if diffs else "SURVIVED"
                attempts[mode] = {"status": status, "differences": diffs, "error": error}
            mutants[name] = {"variant_sha256": sha256(variant.encode()).hexdigest(),
                             "removed_source": old, "inserted_source": new, "attempts": attempts}
            print(name, *(attempt["status"] for attempt in attempts.values()))
    destination = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "RESULTS.json"
    write(destination, {"references": output, "physical_python_mutations": mutants,
                        "trace_differences_do_not_kill": True,
                        "typescript_mutation_testing": "NOT_RUN",
                        "reference_failures": campaign_flags})
    return bool(campaign_flags or any(item["status"] == "ERROR"
                                     for mutant in mutants.values() for item in mutant["attempts"].values()))


if __name__ == "__main__":
    raise SystemExit(main())
