"""Construct new wire inputs and hand-set outcomes without importing either subject."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path


DIALECT = "https://json-schema.org/draft/2020-12/schema"
A = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
Z = "0" * 64
VERIFIED = "rvr.v0.digest_match"
UNAVAILABLE = "rvr.v0.required_evidence_unavailable"
STAGES = ("receipt", "bootstrap", "profile-shape", "profile-identity", "dependency-pins",
          "payload-availability", "required-capability", "profile-constraints", "original-shape",
          "original-digest", "original-projection", "candidate-closure", "evaluate")


def digest(value):
    return sha256(value).hexdigest()


def canon(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def document(role, minimum=1):
    return {"$schema": DIALECT, "type": role, "minLength": minimum}


BOOTSTRAP = canon({"$schema": DIALECT, "required": ["bootstrap", "constraints", "evaluator", "rule"], "type": "object"})
CONSTRAINTS = canon(document("string"))
RULE = b"Reduced SHA256_EQUALS evaluator fixture v1.\n"
PROFILE = {"bootstrap": digest(BOOTSTRAP), "constraints": digest(CONSTRAINTS),
           "rule": digest(RULE), "evaluator": "sha256-equals"}
CLAIM = {"evidenceMember": "artifact", "expectedDigest": A, "operation": "SHA256_EQUALS",
         "schema": "rvr.claim.sha256-equals.v0"}
AVAILABLE = {"id": "artifact", "mediaType": "application/octet-stream", "status": "PRESENT",
             "byteLength": "3", "digest": A}
UNAVAILABLE_MEMBER = {"id": "artifact", "mediaType": "application/octet-stream", "status": "UNAVAILABLE"}


def result_bytes(observed, outcome, reason):
    observed_json = "null" if observed is None else f'"{observed}"'
    return (
        '{"evaluation":{"evidenceMember":"artifact","expectedDigest":"' + A
        + '","observedDigest":' + observed_json
        + ',"operation":"SHA256_EQUALS"},"outcome":"' + outcome + '","reasonCode":"' + reason
        + '","schema":"rvr.canonical-result.v0"}'
    ).encode()


GOOD_RESULT = result_bytes(A, "VERIFIED", VERIFIED)
ABSENT_RESULT = result_bytes(None, "UNVERIFIABLE", UNAVAILABLE)
if len(ABSENT_RESULT) != 290 or digest(ABSENT_RESULT) != "7783903eeffeb867b67412894a54dddc8cec6979ef7ecf95d228f7abec2e3dd1":
    raise RuntimeError("Published unavailable example changed")


def fixture(flags):
    profile = deepcopy(PROFILE)
    receipt = {"claimDigest": digest(canon(CLAIM)), "evidenceSetDigest": None,
               "verificationProfileDigest": None, "outcome": "VERIFIED",
               "reasonCode": VERIFIED, "resultDigest": digest(GOOD_RESULT)}
    evidence = {"members": [deepcopy(AVAILABLE)], "schema": "rvr.evidence-set.v0"}
    dependencies = {"bootstrap": BOOTSTRAP.hex(), "constraints": CONSTRAINTS.hex(), "rule": RULE.hex()}
    payloads, original, bootstrap = {"artifact": "616263"}, GOOD_RESULT, BOOTSTRAP
    actual_constraint = CONSTRAINTS
    if "unknown-dialect" in flags:
        actual_constraint = canon({**document("string"), "$schema": "urn:example:test-dialect"})
    if "invalid-authenticated-schema" in flags:
        actual_constraint = canon(document("string", "negative"))
    if "malformed-schema-json" in flags:
        actual_constraint = b"{"
    if "constraint-violated" in flags:
        actual_constraint = canon(document("string", 100))
    if "schema-raw-lf" in flags:
        actual_constraint += b"\n"
    dependencies["constraints"] = actual_constraint.hex()
    profile["constraints"] = digest(actual_constraint)
    if "dependency-pin" in flags:
        profile["constraints"] = digest(CONSTRAINTS) if actual_constraint != CONSTRAINTS else Z
    if "dependency-missing" in flags:
        dependencies.pop("rule")
    if "package-bootstrap-wrong" in flags:
        dependencies["bootstrap"] = b"wrong package copy".hex()
    if "bootstrap-pin" in flags:
        profile["bootstrap"] = Z
    if "self-pinned" in flags:
        bootstrap = canon({"$schema": DIALECT, "required": ["bootstrap", "constraints", "evaluator", "rule"], "type": "object", "description": "substitution"})
        profile["bootstrap"] = digest(bootstrap)
        dependencies["bootstrap"] = bootstrap.hex()
    if "bootstrap-no-capability" in flags:
        bootstrap = b'{"$schema":"urn:example:unsupported-bootstrap","required":[]}'
    if "bootstrap-missing" in flags:
        bootstrap = None
    trusted = digest(bootstrap) if "bootstrap-no-capability" in flags else digest(BOOTSTRAP)
    if "unknown-profile" in flags:
        profile["evaluator"] = "different-evaluator"
    if "profile-shape" in flags:
        profile["extra"] = True

    if "unavailable" in flags or "unavailable-same" in flags:
        evidence["members"] = [deepcopy(UNAVAILABLE_MEMBER)]
        payloads = {}
    if "unavailable-same" in flags:
        receipt.update(outcome="UNVERIFIABLE", reasonCode=UNAVAILABLE, resultDigest=digest(ABSENT_RESULT))
        original = ABSENT_RESULT
    if "unavailable-with-payload" in flags:
        evidence["members"] = [deepcopy(UNAVAILABLE_MEMBER)]
    if "wrong-payload" in flags:
        payloads["artifact"] = "616264"
    if "payload-lf" in flags or "payload-lf-matched" in flags:
        payloads["artifact"] += "0a"
    if "payload-lf-matched" in flags:
        evidence["members"][0].update(byteLength="4", digest=digest(b"abc\n"))
    if "descriptor-lf-quantity" in flags:
        evidence["members"][0]["byteLength"] += "\n"
    if "descriptor-lf-digest" in flags:
        evidence["members"][0]["digest"] += "\n"
    if "two-member-reversed" in flags:
        evidence["members"].append({**UNAVAILABLE_MEMBER, "id": "aaa"})
    if "duplicate" in flags:
        evidence["members"].append(deepcopy(AVAILABLE))
    if "hidden" in flags:
        payloads["not-committed"] = "00"
    if "missing-payload" in flags:
        payloads.pop("artifact", None)
    if "original-shape" in flags:
        original = b"{}"
    if "original-digest" in flags:
        receipt["resultDigest"] = Z
    if "projection" in flags:
        receipt["outcome"] = "REFUTED"
    if "internal-feff" in flags:
        receipt["reasonCode"] = "\ufeff" + VERIFIED
    if "receipt-shape" in flags:
        receipt.pop("outcome")
    if "unavailable" in flags:
        original_evidence = {"members": [AVAILABLE], "schema": "rvr.evidence-set.v0"}
    else:
        original_evidence = {"members": sorted(evidence["members"], key=lambda m: m["id"]),
                             "schema": evidence["schema"]}
    receipt["evidenceSetDigest"] = digest(canon(original_evidence))
    receipt["verificationProfileDigest"] = Z if "profile-digest" in flags else digest(canon(profile))
    receipt_raw = canon(receipt)
    if "leading-bom" in flags:
        receipt_raw = bytes.fromhex("efbbbf") + receipt_raw
    if "non-utf8" in flags:
        receipt_raw = receipt_raw.replace(b"rvr.v0", b"\xffvr.v0")
    if "receipt-escape" in flags:
        receipt_raw = receipt_raw.replace(b"rvr.v0", b"\\u0072vr.v0")
    if "duplicate-wire-key" in flags:
        receipt_raw = receipt_raw.replace(b'"reasonCode"', b'"reasonCode":"bad","reasonCod\\u0065"')
    if "lone-surrogate" in flags:
        receipt_raw = receipt_raw.replace(b"rvr.v0", b"\\ud800")
    if "malformed-descriptors" in flags:
        evidence["members"] = None
    return {"receipt_hex": receipt_raw.hex(), "profile_hex": None if "profile-absent" in flags else canon(profile).hex(),
            "bootstrap_hex": None if bootstrap is None else bootstrap.hex(), "trusted_bootstrap": trusted,
            "dependencies": dependencies, "original_hex": original.hex(), "claim": CLAIM,
            "evidence": evidence, "payloads": payloads}


def rows():
    g, c, r, d = "GATE_REJECTED", "CANNOT_RECOMPUTE", "REPRODUCED", "DIVERGED"
    return [
        ("healthy", "", r, "IDENTICAL", "evaluate", GOOD_RESULT),
        ("numeric-schema-keyword-and-raw-lf", "schema-raw-lf", r, "IDENTICAL", "evaluate", GOOD_RESULT),
        ("two-member-order", "two-member-reversed", r, "IDENTICAL", "evaluate", GOOD_RESULT),
        ("equivalent-escaped-receipt", "receipt-escape", r, "IDENTICAL", "evaluate", GOOD_RESULT),
        ("receipt-shape-before-profile-absence", "receipt-shape profile-absent", g, "RECEIPT_INVALID", "receipt"),
        ("absent-profile", "profile-absent", c, "PROFILE_UNAVAILABLE", "receipt"),
        ("profile-absence-before-bootstrap", "profile-absent bootstrap-missing", c, "PROFILE_UNAVAILABLE", "receipt"),
        ("bootstrap-missing", "bootstrap-missing", c, "BOOTSTRAP_UNAVAILABLE", "bootstrap"),
        ("self-pinned-bootstrap", "self-pinned", c, "BOOTSTRAP_UNAVAILABLE", "bootstrap"),
        ("bootstrap-unsupported", "bootstrap-no-capability", c, "BOOTSTRAP_UNAVAILABLE", "bootstrap"),
        ("manifest-bootstrap-pin", "bootstrap-pin", g, "BOOTSTRAP_PIN_MISMATCH", "profile-identity"),
        ("package-copy-wrong", "package-bootstrap-wrong", c, "DEPENDENCY_DIGEST_MISMATCH", "dependency-pins"),
        ("generic-profile-schema", "profile-shape", g, "PROFILE_SCHEMA_INVALID", "profile-shape"),
        ("schema-before-profile-digest", "profile-shape profile-digest", g, "PROFILE_SCHEMA_INVALID", "profile-shape"),
        ("selected-profile-digest", "profile-digest", g, "SELECTED_PROFILE_DIGEST_MISMATCH", "profile-identity"),
        ("profile-digest-before-availability", "profile-digest dependency-missing", g, "SELECTED_PROFILE_DIGEST_MISMATCH", "profile-identity"),
        ("dependency-missing", "dependency-missing", c, "DEPENDENCY_UNAVAILABLE", "dependency-pins"),
        ("dependency-wrong", "dependency-pin", c, "DEPENDENCY_DIGEST_MISMATCH", "dependency-pins"),
        ("present-missing", "missing-payload", c, "PRESENT_PAYLOAD_UNAVAILABLE", "payload-availability"),
        ("dependency-before-missing-payload", "dependency-missing missing-payload", c, "DEPENDENCY_UNAVAILABLE", "dependency-pins"),
        ("missing-payload-before-original-digest", "missing-payload original-digest", c, "PRESENT_PAYLOAD_UNAVAILABLE", "payload-availability"),
        ("missing-dependency-before-projection", "dependency-missing projection", c, "DEPENDENCY_UNAVAILABLE", "dependency-pins"),
        ("missing-present-before-projection", "missing-payload projection", c, "PRESENT_PAYLOAD_UNAVAILABLE", "payload-availability"),
        ("wrong-dependency-before-dialect", "dependency-pin unknown-dialect", c, "DEPENDENCY_DIGEST_MISMATCH", "dependency-pins"),
        ("wrong-dependency-before-projection", "dependency-pin projection", c, "DEPENDENCY_DIGEST_MISMATCH", "dependency-pins"),
        ("missing-payload-before-dialect", "missing-payload unknown-dialect", c, "PRESENT_PAYLOAD_UNAVAILABLE", "payload-availability"),
        ("unsupported-profile", "unknown-profile", c, "UNSUPPORTED_PROFILE", "required-capability"),
        ("unsupported-dialect", "unknown-dialect", c, "UNSUPPORTED_DIALECT", "required-capability"),
        ("malformed-authenticated-schema", "invalid-authenticated-schema", g, "AUTHENTICATED_SCHEMA_INVALID", "profile-constraints"),
        ("malformed-authenticated-schema-json", "malformed-schema-json", g, "AUTHENTICATED_SCHEMA_INVALID", "required-capability"),
        ("constraint-violation", "constraint-violated", g, "PROFILE_CONSTRAINTS_INVALID", "profile-constraints"),
        ("original-shape-before-digest", "original-shape original-digest", g, "ORIGINAL_SCHEMA_INVALID", "original-shape"),
        ("original-result-digest", "original-digest", g, "ORIGINAL_RESULT_DIGEST_MISMATCH", "original-digest"),
        ("original-digest-before-projection", "original-digest projection", g, "ORIGINAL_RESULT_DIGEST_MISMATCH", "original-digest"),
        ("projection-after-restoration", "projection", g, "ORIGINAL_PROJECTION_MISMATCH", "original-projection"),
        ("projection-before-resolved-payload-mismatch", "projection wrong-payload", g, "ORIGINAL_PROJECTION_MISMATCH", "original-projection"),
        ("resolved-payload-mismatch", "wrong-payload", g, "PAYLOAD_IDENTITY_MISMATCH", "candidate-closure"),
        ("exact-raw-payload-lf-mismatch", "payload-lf", g, "PAYLOAD_IDENTITY_MISMATCH", "candidate-closure"),
        ("exact-raw-payload-lf-evaluates", "payload-lf-matched", d, "IDENTITY_DIVERGED", "evaluate",
         result_bytes(digest(b"abc\n"), "REFUTED", "rvr.v0.digest_mismatch")),
        ("descriptor-decimal-terminal-lf", "descriptor-lf-quantity", g, "CLOSURE_INVALID", "candidate-closure"),
        ("descriptor-digest-terminal-lf", "descriptor-lf-digest", g, "CLOSURE_INVALID", "candidate-closure"),
        ("declared-unavailable-reproduced", "unavailable-same", r, "IDENTICAL", "evaluate", ABSENT_RESULT),
        ("declared-unavailable-diverged", "unavailable", d, "IDENTITY_DIVERGED", "evaluate", ABSENT_RESULT),
        ("unavailable-with-payload", "unavailable-with-payload", g, "CLOSURE_INVALID", "candidate-closure"),
        ("duplicate-descriptor", "duplicate", g, "CLOSURE_INVALID", "candidate-closure"),
        ("hidden-payload", "hidden", g, "CLOSURE_INVALID", "candidate-closure"),
        ("bad-candidate-descriptors-deferred", "malformed-descriptors", g, "CLOSURE_INVALID", "candidate-closure"),
        ("bad-descriptors-do-not-mask-original", "malformed-descriptors original-digest", g, "ORIGINAL_RESULT_DIGEST_MISMATCH", "original-digest"),
        ("identity-bom", "leading-bom", g, "RECEIPT_INVALID", "receipt"),
        ("identity-invalid-utf8", "non-utf8", g, "RECEIPT_INVALID", "receipt"),
        ("internal-feff-not-bom", "internal-feff", g, "ORIGINAL_PROJECTION_MISMATCH", "original-projection"),
        ("decoded-duplicate-key", "duplicate-wire-key", g, "RECEIPT_INVALID", "receipt"),
        ("lone-surrogate", "lone-surrogate", g, "RECEIPT_INVALID", "receipt"),
    ]


def build():
    cases, expected = [], {}
    for name, flags, status, reason, stage, *optional in rows():
        case = fixture(flags.split())
        cases.append({"id": name, **case})
        result = optional[0] if optional else None
        fields = '"evaluationPerformed":' + ("true" if result else "false")
        fields += ',"reason":"' + reason + '","status":"' + status + '"'
        if result:
            decoded = json.loads(result)
            fields += ',"verificationOutcome":"' + decoded["outcome"] + '"'
            fields += ',"verificationReason":"' + decoded["reasonCode"] + '"'
        report = ("{" + fields + "}").encode()
        expected[name] = {"status": status, "reason": reason, "last_stage": stage,
                          "conditions": flags.split(), "report_utf8": report.decode(),
                          "report_sha256": digest(report), "canonical_result_utf8": None if result is None else result.decode(),
                          "canonical_result_sha256": None if result is None else digest(result),
                          "trace": list(STAGES[:STAGES.index(stage) + 1])}
    return cases, expected


def write(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    cases, expected = build()
    write(root / "VECTORS.json", cases)
    write(root.parent / "FAILURE_PRECEDENCE_MATRIX.json", expected)
