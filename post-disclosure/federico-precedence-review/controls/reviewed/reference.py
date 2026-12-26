"""Executable reduced candidate, not an RVR production verifier."""
import hashlib
import json
import re
import sys


def fail(message):
    raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def raw(hex_text):
    return None if hex_text is None else bytes.fromhex(hex_text)


def ensure_scalar(value):
    if isinstance(value, str):
        value.encode("utf-8", "strict")
    elif isinstance(value, list):
        for item in value:
            ensure_scalar(item)
    elif isinstance(value, dict):
        for key, item in value.items():
            ensure_scalar(key)
            ensure_scalar(item)


def parse(data, *, identity=True):
    if identity and data.startswith(b"\xef\xbb\xbf"):
        fail("BOM")

    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                fail("duplicate")
            result[key] = value
        return result

    number = {"parse_int": fail, "parse_float": fail} if identity else {}
    value = json.loads(data.decode("utf-8", "strict"), object_pairs_hook=pairs,
                       parse_constant=fail, **number)
    ensure_scalar(value)
    return value


def canonical(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8")


def digest(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value) is not None


def closed(value, keys):
    return isinstance(value, dict) and value.keys() == set(keys.split())


def receipt_shape(receipt):
    names = "claimDigest evidenceSetDigest verificationProfileDigest outcome reasonCode resultDigest"
    return (closed(receipt, names)
            and all(digest(receipt[k]) for k in names.split() if k.endswith("Digest"))
            and receipt["outcome"] in ("VERIFIED", "REFUTED", "UNVERIFIABLE")
            and isinstance(receipt["reasonCode"], str))


def profile_shape(profile, schema):
    return (isinstance(profile, dict) and set(profile) == set(schema["required"])
            and all(digest(profile[k]) for k in ("bootstrap", "constraints", "rule"))
            and isinstance(profile["evaluator"], str))


def descriptors_ok(evidence):
    return (isinstance(evidence, dict) and isinstance(evidence.get("members"), list)
            and all(isinstance(m, dict) and isinstance(m.get("id"), str)
                    and m.get("status") in ("PRESENT", "UNAVAILABLE")
                    for m in evidence["members"]))


def execute(case):
    trace = []

    def reply(status, reason, result=None):
        report = {"status": status, "reason": reason, "evaluationPerformed": result is not None}
        if result is not None:
            report["verificationOutcome"] = result["outcome"]
            report["verificationReason"] = result["reasonCode"]
        return {"report_hex": canonical(report).hex(), "trace": trace,
                "result_hex": None if result is None else canonical(result).hex()}

    def gate(reason):
        return reply("GATE_REJECTED", reason)

    def hold(reason):
        return reply("CANNOT_RECOMPUTE", reason)

    trace.append("receipt")
    try:
        receipt = parse(raw(case["receipt_hex"]))
    except (ValueError, UnicodeError):
        return gate("RECEIPT_INVALID")
    if not receipt_shape(receipt):
        return gate("RECEIPT_INVALID")
    if case["profile_hex"] is None:
        return hold("PROFILE_UNAVAILABLE")
    trace.append("bootstrap")
    bootstrap = raw(case["bootstrap_hex"])
    if bootstrap is None or sha(bootstrap) != case["trusted_bootstrap"]:
        return hold("BOOTSTRAP_UNAVAILABLE")
    try:
        schema = parse(bootstrap, identity=False)
        if schema.get("$schema") != "https://json-schema.org/draft/2020-12/schema" or not isinstance(schema.get("required"), list):
            return hold("BOOTSTRAP_UNAVAILABLE")
    except (ValueError, AttributeError):
        return hold("BOOTSTRAP_UNAVAILABLE")
    trace.append("profile-shape")
    try:
        profile = parse(raw(case["profile_hex"]))
    except (ValueError, UnicodeError):
        return gate("PROFILE_SCHEMA_INVALID")
    if not profile_shape(profile, schema):
        return gate("PROFILE_SCHEMA_INVALID")
    trace.append("profile-identity")
    if sha(canonical(profile)) != receipt["verificationProfileDigest"]:
        return gate("SELECTED_PROFILE_DIGEST_MISMATCH")
    if profile["bootstrap"] != case["trusted_bootstrap"]:
        return gate("BOOTSTRAP_PIN_MISMATCH")

    trace.append("dependency-pins")
    for name in ("bootstrap", "constraints", "rule"):
        supplied = raw(case["dependencies"].get(name))
        if supplied is None:
            return hold("DEPENDENCY_UNAVAILABLE")
        if sha(supplied) != profile[name]:
            return hold("DEPENDENCY_DIGEST_MISMATCH")
    trace.append("payload-availability")
    evidence, payloads = case["evidence"], case["payloads"]
    if descriptors_ok(evidence):
        if any(m["status"] == "PRESENT" and m["id"] not in payloads for m in evidence["members"]):
            return hold("PRESENT_PAYLOAD_UNAVAILABLE")

    trace.append("required-capability")
    if profile["evaluator"] != "sha256-equals":
        return hold("UNSUPPORTED_PROFILE")
    try:
        constraints = parse(raw(case["dependencies"]["constraints"]), identity=False)
    except (ValueError, UnicodeError):
        return gate("AUTHENTICATED_SCHEMA_INVALID")
    if isinstance(constraints, dict) and isinstance(constraints.get("$schema"), str):
        if constraints["$schema"] != "https://json-schema.org/draft/2020-12/schema":
            return hold("UNSUPPORTED_DIALECT")
    trace.append("profile-constraints")
    if (not closed(constraints, "$schema type minLength") or constraints["type"] != "string"
            or type(constraints["minLength"]) is not int or constraints["minLength"] < 0):
        return gate("AUTHENTICATED_SCHEMA_INVALID")
    if len(profile["evaluator"]) < constraints["minLength"]:
        return gate("PROFILE_CONSTRAINTS_INVALID")

    trace.append("original-shape")
    try:
        original = parse(raw(case["original_hex"]))
    except (ValueError, UnicodeError):
        return gate("ORIGINAL_SCHEMA_INVALID")
    if (not closed(original, "schema evaluation outcome reasonCode")
            or not closed(original["evaluation"], "evidenceMember expectedDigest observedDigest operation")
            or original["schema"] != "rvr.canonical-result.v0"
            or original["outcome"] not in ("VERIFIED", "REFUTED", "UNVERIFIABLE")
            or not isinstance(original["reasonCode"], str)):
        return gate("ORIGINAL_SCHEMA_INVALID")
    trace.append("original-digest")
    if sha(canonical(original)) != receipt["resultDigest"]:
        return gate("ORIGINAL_RESULT_DIGEST_MISMATCH")
    trace.append("original-projection")
    if any(original[k] != receipt[k] for k in ("outcome", "reasonCode")):
        return gate("ORIGINAL_PROJECTION_MISMATCH")

    trace.append("candidate-closure")
    claim = case["claim"]
    if (not descriptors_ok(evidence) or not closed(evidence, "members schema")
            or evidence["schema"] != "rvr.evidence-set.v0"
            or not closed(claim, "evidenceMember expectedDigest operation schema")
            or claim["operation"] != "SHA256_EQUALS" or not digest(claim["expectedDigest"])):
        return gate("CLOSURE_INVALID")
    members = evidence["members"]
    ids = [m["id"] for m in members]
    if len(set(ids)) != len(ids) or claim["evidenceMember"] not in ids or set(payloads) - set(ids):
        return gate("CLOSURE_INVALID")
    for member in members:
        payload = raw(payloads.get(member["id"]))
        if member["status"] == "UNAVAILABLE":
            if not closed(member, "id status mediaType") or payload is not None:
                return gate("CLOSURE_INVALID")
        else:
            if (not closed(member, "id status mediaType byteLength digest")
                    or not isinstance(member["byteLength"], str)
                    or not re.fullmatch(r"(?:0|[1-9][0-9]*)", member["byteLength"])
                    or not digest(member["digest"])):
                return gate("CLOSURE_INVALID")
            if payload is None or (str(len(payload)), sha(payload)) != (member["byteLength"], member["digest"]):
                return gate("PAYLOAD_IDENTITY_MISMATCH")
    trace.append("evaluate")
    value = raw(payloads.get(claim["evidenceMember"]))
    observed = None if value is None else sha(value)
    if observed is None:
        outcome, reason = "UNVERIFIABLE", "rvr.v0.required_evidence_unavailable"
    elif observed == claim["expectedDigest"]:
        outcome, reason = "VERIFIED", "rvr.v0.digest_match"
    else:
        outcome, reason = "REFUTED", "rvr.v0.digest_mismatch"
    result = {
        "evaluation": {**{k: claim[k] for k in ("evidenceMember", "expectedDigest", "operation")},
                       "observedDigest": observed},
        "outcome": outcome, "reasonCode": reason, "schema": "rvr.canonical-result.v0",
    }
    normalized = {"members": sorted(members, key=lambda row: row["id"]), "schema": evidence["schema"]}
    if (sha(canonical(claim)), sha(canonical(normalized)), sha(canonical(result))) == (
            receipt["claimDigest"], receipt["evidenceSetDigest"], receipt["resultDigest"]):
        return reply("REPRODUCED", "IDENTICAL", result)
    return reply("DIVERGED", "IDENTITY_DIVERGED", result)


def main():
    cases = json.load(sys.stdin)
    print(json.dumps({case["id"]: execute(case) for case in cases}, separators=(",", ":")))


if __name__ == "__main__":
    main()
