"""Fixture assembly and hand-authored verdict/trace expectations for the follow-up."""
from hashlib import sha256
import json
from pathlib import Path

from reviewed.fixtures import ABSENT_RESULT, GOOD_RESULT, fixture


STAGES = (
    "receipt", "bootstrap", "profile-shape", "profile-identity",
    "dependency-pins", "payload-availability", "required-capability",
    "profile-constraints", "original-shape", "original-digest",
    "original-projection", "candidate-closure", "evaluate",
)
MODES = ("reviewed", "early-step-1", "early-step-2", "diagnostic-only")
EARLY_STAGE = "early-original-digest"
DIGEST = "ORIGINAL_RESULT_DIGEST_MISMATCH"

VERDICTS = {
    "receipt": ("GATE_REJECTED", "RECEIPT_INVALID", "receipt"),
    "profile-missing": ("CANNOT_RECOMPUTE", "PROFILE_UNAVAILABLE", "receipt"),
    "bootstrap": ("CANNOT_RECOMPUTE", "BOOTSTRAP_UNAVAILABLE", "bootstrap"),
    "manifest-shape": ("GATE_REJECTED", "PROFILE_SCHEMA_INVALID", "profile-shape"),
    "manifest-digest": ("GATE_REJECTED", "SELECTED_PROFILE_DIGEST_MISMATCH", "profile-identity"),
    "manifest-bootstrap": ("GATE_REJECTED", "BOOTSTRAP_PIN_MISMATCH", "profile-identity"),
    "dep-missing": ("CANNOT_RECOMPUTE", "DEPENDENCY_UNAVAILABLE", "dependency-pins"),
    "dep-digest": ("CANNOT_RECOMPUTE", "DEPENDENCY_DIGEST_MISMATCH", "dependency-pins"),
    "payload-missing": ("CANNOT_RECOMPUTE", "PRESENT_PAYLOAD_UNAVAILABLE", "payload-availability"),
    "capability": ("CANNOT_RECOMPUTE", "UNSUPPORTED_PROFILE", "required-capability"),
    "dialect": ("CANNOT_RECOMPUTE", "UNSUPPORTED_DIALECT", "required-capability"),
    "schema": ("GATE_REJECTED", "AUTHENTICATED_SCHEMA_INVALID", "profile-constraints"),
    "original-shape": ("GATE_REJECTED", "ORIGINAL_SCHEMA_INVALID", "original-shape"),
    "digest": ("GATE_REJECTED", DIGEST, "original-digest"),
    "projection": ("GATE_REJECTED", "ORIGINAL_PROJECTION_MISMATCH", "original-projection"),
    "payload-digest": ("GATE_REJECTED", "PAYLOAD_IDENTITY_MISMATCH", "candidate-closure"),
    "reproduced": ("REPRODUCED", "IDENTICAL", "evaluate"),
    "diverged": ("DIVERGED", "IDENTITY_DIVERGED", "evaluate"),
}

# The reviewed disposition and digest-only observation are declared independently.
# The observation column describes the supplied original on an eligible digest probe.
ROWS = [
    ("healthy", "", "reproduced", "MATCH"),
    ("canonical-not-raw", "loose-original", "reproduced", "MATCH"),
    ("unavailable-descriptor-reproduced", "unavailable-same", "reproduced", "MATCH"),
    ("unavailable-descriptor-diverged", "unavailable", "diverged", "MATCH"),
    ("digest-only", "original-digest", "digest", "MISMATCH"),
    ("projection-only", "projection", "projection", "MATCH"),
    ("reason-projection-only", "reason-projection", "projection", "MATCH"),
    ("digest-and-outcome-projection", "original-digest projection", "digest", "MISMATCH"),
    ("digest-and-reason-projection", "original-digest reason-projection", "digest", "MISMATCH"),
    ("missing-present-only", "missing-payload", "payload-missing", "MATCH"),
    ("missing-dependency-only", "dependency-missing", "dep-missing", "MATCH"),
    ("missing-present-and-digest", "missing-payload original-digest", "payload-missing", "MISMATCH"),
    ("missing-dependency-and-digest", "dependency-missing original-digest", "dep-missing", "MISMATCH"),
    ("dependency-pin-and-digest", "dependency-pin original-digest", "dep-digest", "MISMATCH"),
    ("missing-present-and-projection", "missing-payload projection", "payload-missing", "MATCH"),
    ("missing-dependency-and-projection", "dependency-missing projection", "dep-missing", "MATCH"),
    ("missing-present-digest-and-projection", "missing-payload original-digest projection", "payload-missing", "MISMATCH"),
    ("missing-dependency-digest-and-projection", "dependency-missing original-digest projection", "dep-missing", "MISMATCH"),
    ("both-unavailable-and-digest", "dependency-missing missing-payload original-digest", "dep-missing", "MISMATCH"),
    ("unsupported-profile-only", "unknown-profile", "capability", "MATCH"),
    ("unsupported-profile-and-digest", "unknown-profile original-digest", "capability", "MISMATCH"),
    ("unsupported-profile-and-projection", "unknown-profile projection", "capability", "MATCH"),
    ("unsupported-profile-missing-present-and-digest", "unknown-profile missing-payload original-digest", "payload-missing", "MISMATCH"),
    ("unsupported-dialect-and-digest", "unknown-dialect original-digest", "dialect", "MISMATCH"),
    ("invalid-authenticated-schema-and-digest", "invalid-authenticated-schema original-digest", "schema", "MISMATCH"),
    ("wrong-original-shape-and-digest", "original-shape original-digest", "original-shape", "MISMATCH"),
    ("wrong-original-shape-matching-digest", "original-shape digest-of-empty-object", "original-shape", "MATCH"),
    ("missing-present-and-wrong-original-shape", "missing-payload original-shape digest-of-empty-object", "payload-missing", "MATCH"),
    ("missing-dependency-and-wrong-original-shape-and-digest", "dependency-missing original-shape original-digest", "dep-missing", "MISMATCH"),
    ("malformed-wire-only", "malformed-wire", "original-shape", "NOT_COMPARABLE"),
    ("malformed-wire-and-missing-present", "malformed-wire missing-payload", "payload-missing", "NOT_COMPARABLE"),
    ("malformed-wire-and-missing-dependency", "malformed-wire dependency-missing", "dep-missing", "NOT_COMPARABLE"),
    ("malformed-wire-and-unsupported-profile", "malformed-wire unknown-profile", "capability", "NOT_COMPARABLE"),
    ("nonobject-original-and-missing-present", "nonobject-wire missing-payload", "payload-missing", "NOT_COMPARABLE"),
    ("noncanonical-domain-and-missing-dependency", "forbidden-number dependency-missing", "dep-missing", "NOT_COMPARABLE"),
    ("profile-absent-and-digest", "profile-absent original-digest", "profile-missing", "MISMATCH"),
    ("bootstrap-unavailable-and-digest", "bootstrap-missing original-digest", "bootstrap", "MISMATCH"),
    ("manifest-schema-and-digest", "profile-shape original-digest", "manifest-shape", "MISMATCH"),
    ("selected-profile-digest-and-original-digest", "profile-digest original-digest", "manifest-digest", "MISMATCH"),
    ("manifest-bootstrap-pin-and-original-digest", "bootstrap-pin original-digest", "manifest-bootstrap", "MISMATCH"),
    ("bad-receipt-shape-and-original-digest", "receipt-shape original-digest", "receipt", "MISMATCH"),
    ("resolved-payload-digest-only", "wrong-payload", "payload-digest", "MATCH"),
    ("resolved-payload-and-original-digest", "wrong-payload original-digest", "digest", "MISMATCH"),
]


def checksum(raw):
    return sha256(raw).hexdigest()


def wire_cases():
    cases, expectations = [], {}
    for name, attributes, verdict, observation in ROWS:
        flags = attributes.split()
        case = fixture(flags)
        receipt = json.loads(bytes.fromhex(case["receipt_hex"]))
        if "loose-original" in flags:
            loose = json.dumps(json.loads(GOOD_RESULT), indent=2).replace("rvr.v0", r"\u0072vr.v0")
            case["original_hex"] = (loose + "\n").encode().hex()
        if "reason-projection" in flags:
            receipt["reasonCode"] = "rvr.v0.digest_mismatch"
        if "digest-of-empty-object" in flags:
            receipt["resultDigest"] = checksum(b"{}")
        for flag, bad in (("malformed-wire", b'{"outcome":'), ("nonobject-wire", b"null"),
                          ("forbidden-number", b'{"value":1}')):
            if flag in flags:
                case["original_hex"] = bad.hex()
        case["receipt_hex"] = json.dumps(receipt, separators=(",", ":"), sort_keys=True).encode().hex()

        result = None
        if verdict == "reproduced":
            result = ABSENT_RESULT if "unavailable-same" in flags else GOOD_RESULT
        elif verdict == "diverged":
            result = ABSENT_RESULT
        computed = None
        if observation != "NOT_COMPARABLE":
            original = b"{}" if "original-shape" in flags else ABSENT_RESULT if "unavailable-same" in flags else GOOD_RESULT
            computed = checksum(original)
            if (computed == receipt["resultDigest"]) != (observation == "MATCH"):
                raise ValueError(f"Digest-only label disagrees with fixed object bytes: {name}")
        cases.append({"id": name, **case})
        expectations[name] = expected_modes(verdict, observation, computed, result, flags)
    return cases, expectations


def report(status, reason, result):
    # Literal key order and status/reason mapping, independent of either subject.
    fields = f'"evaluationPerformed":{"true" if result else "false"},"reason":"{reason}","status":"{status}"'
    if result is not None:
        outcome = json.loads(result)
        fields += f',"verificationOutcome":"{outcome["outcome"]}","verificationReason":"{outcome["reasonCode"]}"'
    raw = ("{" + fields + "}").encode()
    return raw


def expected_modes(verdict, observation, computed, result, flags):
    status, reason, last = VERDICTS[verdict]
    trace = list(STAGES[:STAGES.index(last) + 1])
    common = outcome(status, reason, result, trace)
    modes = {"reviewed": common, "diagnostic-only": dict(common)}
    local = {"state": "NOT_RUN", "trace": [], "observedDigest": None}
    if "dependency-pins" in trace:
        steps = ["local-original-canonicalize"]
        if computed is not None:
            steps.append("local-original-digest-compare")
        local = {"state": observation, "trace": steps, "observedDigest": computed}
    modes["diagnostic-only"]["diagnostic"] = local
    for mode, reached, splice in (
        ("early-step-1", verdict != "receipt", 1),
        ("early-step-2", "dependency-pins" in trace, 4),
    ):
        if not reached:
            modes[mode] = common
        elif observation == "MISMATCH":
            modes[mode] = outcome("GATE_REJECTED", DIGEST, None, trace[:splice] + [EARLY_STAGE])
        else:
            modes[mode] = outcome(status, reason, result, trace[:splice] + [EARLY_STAGE] + trace[splice:])
    return {"conditions": flags, "expected": {mode: modes[mode] for mode in MODES}}


def outcome(status, reason, result, trace):
    payload = report(status, reason, result)
    return {
        "status": status,
        "reason": reason,
        "evaluationPerformed": result is not None,
        "report_utf8": payload.decode(),
        "report_hex": payload.hex(),
        "report_sha256": checksum(payload),
        "result_utf8": None if result is None else result.decode(),
        "result_hex": None if result is None else result.hex(),
        "result_sha256": None if result is None else checksum(result),
        "trace": trace,
    }


def write(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
