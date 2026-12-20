"""Compare reports only on a basis authenticated separately by the caller."""
from __future__ import annotations

from codec import Invalid, canon, check, digest, obj, parse, sha, text, unb64
from profilespec import HERE, REASONS, VALID

DEFINITION = "4ab71003386571e9cdc5b1cdf2e9010f7fc63b5f6df68c4e6478643e3a5be05d"
INELIGIBLE = "NOT_COMPARABLE_BY_BYTES"
COMMON = "evaluationPerformed originalValidationScope"


def basis(raw: bytes, contract: dict) -> tuple[str, str]:
    b = parse(raw)
    check(obj(b, "contextDigest contract version definitionSha256 options"))
    check(digest(b["contextDigest"]) and b["contract"] == contract["name"]
          and b["version"] == contract["version"] and b["definitionSha256"] == DEFINITION)
    options = b["options"]
    check(obj(options) and not options.keys() - {"wire"})
    rule = contract["options"]["wire"]
    wire = options.get("wire", rule["default"])
    check(wire in rule["values"])
    return b["contextDigest"], wire


def associated(b64: str, obs: dict) -> None:
    raw = unb64(b64)
    r = parse(raw)
    check(canon(r) == raw and sha(raw) == obs["canonicalResultDigest"])
    check(obj(r, "schema evaluation outcome reasonCode") and r["schema"] == "rvr.canonical-result.v0")
    f = r["evaluation"]
    check(obj(f, "operation evidenceMember expectedDigest observedDigest"))
    check(f["operation"] == "SHA256_EQUALS" and text(f["evidenceMember"]) and digest(f["expectedDigest"]))
    seen = f["observedDigest"]
    check(seen is None or digest(seen))
    i = 2 if seen is None else int(seen != f["expectedDigest"])
    check(r["outcome"] == obs["verificationOutcome"] == VALID[i] and r["reasonCode"] == REASONS[i])
    check(obs["verificationOutcomeScope"] == "CANDIDATE")


def validate(raw: bytes, wire: str, contract: dict) -> None:
    report = parse(raw)
    check(wire == "json" or raw == canon(report))
    check(obj(report) and obj(report.get("diagnostic"), "step reason") and obj(report.get("observation")))
    obs, diag = report["observation"], report["diagnostic"]
    step, reason = diag["step"], diag["reason"]
    check(text(step) and step in contract["diagnostics"] and text(reason))
    scope = obs.get("originalValidationScope")
    check(obj(scope, "rawOriginal originalChecks"))
    tag = ("admissionDisposition" if "admissionDisposition" in obs else
           "localEvaluatorFailure" if "localEvaluatorFailure" in obs else "recomputationStatus")
    arm = obs.get(tag)
    check(text(arm) and reason in contract["diagnostics"][step].get(arm, []))
    check(tag == {"GATE_REJECTED": "admissionDisposition", "EVALUATION_FAILED":
                  "localEvaluatorFailure"}.get(arm, "recomputationStatus"))
    check(obs.get("evaluationPerformed") is (step in ("7", "8", "9", "10")))
    keys = "diagnostic observation"
    fields = COMMON + " " + tag
    if arm in ("REPRODUCED", "DIVERGED"):
        keys += " canonicalResultBase64"
        fields += " canonicalResultDigest verificationOutcome verificationOutcomeScope"
    check(obj(obs, fields))
    if "deliveryAcceptance" in report:
        check(step in ("5", "7", "8", "9", "10"))
        keys += " deliveryAcceptance"
        a = report["deliveryAcceptance"]
        check(obj(a, "evidenceDigest") or obj(a, "evidenceDigest ruleDigest"))
        check(all(digest(x) for x in a.values()))
    check(obj(report, keys))
    if "canonicalResultBase64" in report:
        associated(report["canonicalResultBase64"], obs)
    allowed = [("NOT_PERFORMED", "NOT_REACHED")]
    ok = ("INGRESS_PASSED", "SUPPLIED_VALIDATED")
    if step == "4d":
        if reason == "ORIGINAL_INGRESS_INVALID":
            allowed = [("INGRESS_REJECTED", "FAILED")]
        elif reason in ("DELIVERY_INVALID", "DELIVERY_UNAVAILABLE"):
            allowed.append(ok)
        elif reason != "ORIGINAL_UNAVAILABLE":
            allowed = [("INGRESS_PASSED", "FAILED")]
    elif step in ("5", "7", "8"):
        allowed.append(ok)
    elif step == "9":
        allowed = [("NOT_PERFORMED", "FAILED" if arm == "GATE_REJECTED" else "NO_MATCHING_WITNESS")]
    elif step == "10":
        allowed = [ok, ("NOT_PERFORMED", "MATCHING_WITNESS_VALIDATED")]
    check((scope["rawOriginal"], scope["originalChecks"]) in allowed)


def compare(left: bytes, right: bytes, left_basis: bytes, right_basis: bytes) -> str:
    """Use original option and report bytes. Do not normalize either report in place."""
    try:
        definition = (HERE / "report-contract.json").read_bytes()
        check(sha(definition) == DEFINITION)
        contract = parse(definition)
        a, b = basis(left_basis, contract), basis(right_basis, contract)
        check(a == b)
    except (OSError, Invalid):
        return INELIGIBLE
    try:
        validate(left, a[1], contract)
        validate(right, a[1], contract)
    except Invalid:
        return "REPORT_CONTRACT_VIOLATION"
    return "MATCH" if left == right else "DIFFERENT_BYTES"
