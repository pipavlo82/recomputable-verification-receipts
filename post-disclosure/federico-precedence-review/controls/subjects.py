"""Produce local policy arms by applying anchored edits to the exact reviewed subjects."""
from hashlib import sha256
from pathlib import Path


PINS = {
    "reference.py": "955111681528e54c487663145872d9691adb29b1e69978f4bb2788ab57ebd05a",
    "reference.ts": "6a63abd070879d691230d6c39bf0db3d164f7498f7975dce18f424a4dba45b58",
    "fixtures.py": "18a942198150b11cb855aa05d69b9d473884d5252b9b110042b47f708f95e08a",
}

PY_PROBE = '''def digest_probe(case, receipt):
    try:
        original = parse(raw(case["original_hex"]))
        if not isinstance(original, dict):
            return None
        return sha(canonical(original))
    except (ValueError, UnicodeError, RecursionError):
        return None


'''
TS_PROBE = '''function digestProbe(input: Table): string | null {
  try {
    const original = decode(input.original_hex);
    return object(original) ? identity(original) : null;
  } catch {
    return null;
  }
}

'''

PY_EARLY = '''    trace.append("early-original-digest")
    observed = digest_probe(case, receipt)
    if observed is not None and observed != receipt["resultDigest"]:
        return gate("ORIGINAL_RESULT_DIGEST_MISMATCH")
'''
TS_EARLY = '''  trace.push("early-original-digest");
  const observed = digestProbe(input);
  if (observed !== null && observed !== receipt.resultDigest) return reject("ORIGINAL_RESULT_DIGEST_MISMATCH");
'''

PY_DIAGNOSTIC = '''def with_local_diagnostic(case):
    verdict = execute(case)
    local = {"state": "NOT_RUN", "trace": [], "observedDigest": None}
    if "dependency-pins" in verdict["trace"]:
        receipt = parse(raw(case["receipt_hex"]))
        observed = digest_probe(case, receipt)
        steps = ["local-original-canonicalize"]
        if observed is None:
            state = "NOT_COMPARABLE"
        else:
            steps.append("local-original-digest-compare")
            state = "MATCH" if observed == receipt["resultDigest"] else "MISMATCH"
        local = {"state": state, "trace": steps, "observedDigest": observed}
    return {**verdict, "diagnostic": local}


'''
TS_DIAGNOSTIC = '''function withLocalDiagnostic(input: Table) {
  const verdict = decision(input);
  let diagnostic: Table = { state: "NOT_RUN", trace: [], observedDigest: null };
  if (verdict.trace.includes("dependency-pins")) {
    const committed = decode(input.receipt_hex).resultDigest;
    const observedDigest = digestProbe(input);
    const trace = observedDigest === null ? ["local-original-canonicalize"]
      : ["local-original-canonicalize", "local-original-digest-compare"];
    const state = observedDigest === null ? "NOT_COMPARABLE" : observedDigest === committed ? "MATCH" : "MISMATCH";
    diagnostic = { state, trace, observedDigest };
  }
  return { ...verdict, diagnostic };
}

'''


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"nonunique source anchor: {old[:80]!r}")
    return source.replace(old, new, 1)


def load_reviewed(path):
    raw = (Path(path) / "reviewed" / "reference.py").read_bytes()
    ts = (Path(path) / "reviewed" / "reference.ts").read_bytes()
    data = (Path(path) / "reviewed" / "fixtures.py").read_bytes()
    for label, body in (("reference.py", raw), ("reference.ts", ts), ("fixtures.py", data)):
        if sha256(body).hexdigest() != PINS[label]:
            raise ValueError(f"reviewed source differs: {label}")
    return raw.decode(), ts.decode()


def variants(python, typescript):
    py = replace_once(python, "def execute(case):", PY_PROBE + "def execute(case):")
    ts = replace_once(typescript, "function decision(input: Table) {", TS_PROBE + "function decision(input: Table) {")
    py_diag = replace_once(py, "def main():", PY_DIAGNOSTIC + "def main():")
    py_diag = replace_once(py_diag, 'case["id"]: execute(case)', 'case["id"]: with_local_diagnostic(case)')
    ts_diag = replace_once(ts, "const inputs: Table[]", TS_DIAGNOSTIC + "const inputs: Table[]")
    ts_diag = replace_once(ts_diag, "[input.id, decision(input)]", "[input.id, withLocalDiagnostic(input)]")
    result = {"reviewed": (python, typescript), "diagnostic-only": (py_diag, ts_diag)}
    for key, py_anchor, ts_anchor in (
        ("early-step-1", '    if case["profile_hex"] is None:', '  if (input.profile_hex === null)'),
        ("early-step-2", '    trace.append("dependency-pins")', '  trace.push("dependency-pins");'),
    ):
        result[key] = (replace_once(py, py_anchor, PY_EARLY + py_anchor),
                       replace_once(ts, ts_anchor, TS_EARLY + ts_anchor))
    return result


def mutations(arms):
    reviewed = arms["reviewed"][0]
    start = reviewed.index('    trace.append("original-digest")')
    middle = reviewed.index('    trace.append("original-projection")', start)
    stop = reviewed.index('    trace.append("candidate-closure")', middle)
    order = reviewed[start:stop]
    late_check = '    if sha(canonical(original)) != receipt["resultDigest"]:\n        return gate("ORIGINAL_RESULT_DIGEST_MISMATCH")\n'
    return {
        "move-digest-ahead-of-availability": (
            "reviewed", [('def execute(case):', PY_PROBE + 'def execute(case):'),
                         ('    trace.append("dependency-pins")', PY_EARLY + '    trace.append("dependency-pins")')]),
        "projection-ahead-of-original-digest": ("reviewed", [(order, reviewed[middle:stop] + reviewed[start:middle])]),
        "step-1-instead-of-step-2": (
            "early-step-2", [(PY_EARLY, ''), ('    if case["profile_hex"] is None:', PY_EARLY + '    if case["profile_hex"] is None:')]),
        "hash-raw-transport": (
            "early-step-2", [('        return sha(canonical(original))', '        return sha(raw(case["original_hex"]))')]),
        "noncomparable-is-digest-mismatch": (
            "early-step-2", [('if observed is not None and observed != receipt["resultDigest"]:',
                              'if observed != receipt["resultDigest"]:')]),
        "require-profile-shape-for-digest-only-probe": (
            "early-step-2", [('        if not isinstance(original, dict):',
                              '        if not isinstance(original, dict) or "schema" not in original:')]),
        "skip-early-mismatch-gate": (
            "early-step-2", [('if observed is not None and observed != receipt["resultDigest"]:', 'if False:')]),
        "promote-projection-to-early-gate": (
            "early-step-2", [(PY_EARLY, PY_EARLY + '''    if observed is not None:
        supplied = parse(raw(case["original_hex"]))
        if "outcome" in supplied and any(supplied[k] != receipt[k] for k in ("outcome", "reasonCode")):
            return gate("ORIGINAL_PROJECTION_MISMATCH")
''')]),
        "omit-late-digest-after-early-comparison": ("early-step-2", [(late_check, '')]),
        "diagnostic-overrides-report": (
            "diagnostic-only", [('    return {**verdict, "diagnostic": local}', '''    if local["state"] == "MISMATCH":
        report = {"evaluationPerformed": False, "reason": "ORIGINAL_RESULT_DIGEST_MISMATCH", "status": "GATE_REJECTED"}
        verdict["report_hex"] = canonical(report).hex()
    return {**verdict, "diagnostic": local}''')]),
        "diagnostic-rewrites-canonical-envelope": (
            "diagnostic-only", [('    return {**verdict, "diagnostic": local}', '''    report = parse(raw(verdict["report_hex"]))
    report["localDiagnostic"] = local["state"]
    verdict["report_hex"] = canonical(report).hex()
    return {**verdict, "diagnostic": local}''')]),
        "promote-diagnostic-match-to-validation": (
            "diagnostic-only", [('state = "MATCH" if observed == receipt["resultDigest"] else "MISMATCH"',
                                 'state = "VALID" if observed == receipt["resultDigest"] else "MISMATCH"')]),
    }
