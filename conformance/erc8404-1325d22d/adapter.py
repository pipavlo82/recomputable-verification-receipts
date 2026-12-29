"""Offline SHA256_EQUALS adapter for the ordered ERC-8404 procedure at 1325d22d."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from codec import Invalid, b64, canon, check, identity, obj, parse, sha, text, unb64
from profilespec import HERE, REASONS, TRUSTED, VALID, Package, Stop, activate, admit, gate, load_profile
from schema import Schema

TRANSPORT = {"receipt", "receiptBase64", "candidate", "originalBase64", "deliveryBase64"}


def receipt_from(request: dict) -> dict:
    gate(obj(request) and ("receipt" in request) != ("receiptBase64" in request), "1", "RECEIPT_SHAPE")
    if "receipt" in request:
        return request["receipt"]
    try:
        return parse(unb64(request["receiptBase64"]))
    except Invalid:
        raise Stop("1", "RECEIPT_SHAPE") from None


def entries(candidate: dict) -> list:
    if not obj(candidate):
        return []
    if type(candidate.get("payloads")) is list:
        return candidate["payloads"]
    if obj(candidate.get("payloadsBase64")):
        return [{"id": k, "base64": v} for k, v in candidate["payloadsBase64"].items()]
    return []


def availability(candidate: dict) -> None:
    """Step 3. Establish the usability of the whole sequence before any lookup."""
    evidence = candidate.get("evidenceSet") if obj(candidate) else None
    members = evidence.get("members") if obj(evidence) else None
    if type(members) is not list or any(
            not obj(d) or not text(d.get("id")) or d.get("status") not in ("PRESENT", "UNAVAILABLE")
            for d in members):
        return
    available = set()
    for p in entries(candidate):
        if obj(p) and text(p.get("id")):
            try:
                unb64(p.get("base64"))
            except Invalid:
                continue
            available.add(p["id"])
    if any(d["status"] == "PRESENT" and d["id"] not in available for d in members):
        raise Stop("3", "PRESENT_PAYLOAD_UNAVAILABLE", True)


def close(candidate: dict, contract: Schema, snapshot: dict | None) -> tuple[dict, dict, dict]:
    check(obj(candidate, "claim evidenceSet payloads") or obj(candidate, "claim evidenceSet payloadsBase64"))
    check(type(candidate.get("payloads")) is list or obj(candidate.get("payloadsBase64")))
    claim, evidence = candidate["claim"], candidate["evidenceSet"]
    check(contract.accepts(claim, "#/$defs/claim") and contract.accepts(evidence, "#/$defs/evidenceSet"))
    ordered = sorted(evidence["members"], key=lambda d: d["id"])
    ids = {d["id"] for d in ordered}
    check(len(ids) == len(ordered) and claim["evidenceMember"] in ids)
    payloads = {}
    for p in entries(candidate):
        check(obj(p, "id base64") and text(p["id"]) and p["id"] in ids and p["id"] not in payloads)
        payloads[p["id"]] = unb64(p["base64"])
    for d in ordered:
        data = payloads.get(d["id"])
        if d["status"] == "UNAVAILABLE":
            check(data is None)
        else:
            check(data is not None and str(len(data)) == d["byteLength"] and sha(data) == d["digest"])
    if snapshot and snapshot["source"] == "member":
        name = snapshot["id"]
        check(name in payloads and sha(payloads[name]) == snapshot["sha256"])
    return claim, {**evidence, "members": ordered}, payloads


def meaning(expected: str, observed: str | None) -> tuple[str, str]:
    slot = 2 if observed is None else int(observed != expected)
    return VALID[slot], REASONS[slot]


def valid_result(contract: Schema, result: object) -> bool:
    if not contract.accepts(result, "#/$defs/canonicalResult"):
        return False
    facts = result["evaluation"]
    return (result["outcome"], result["reasonCode"]) == meaning(facts["expectedDigest"], facts["observedDigest"])


def projections(receipt: dict, result: dict) -> bool:
    return (receipt["outcome"], receipt["reasonCode"]) == (result["outcome"], result["reasonCode"])


def supplied(request: dict, receipt: dict, schema: Schema, config: dict, scope: dict) -> dict | None:
    """4d is terminal on invalid supplied bytes. Missing mandatory inputs outrank evidence validation."""
    raw = None
    if "originalBase64" in request:
        scope["originalChecks"] = "FAILED"
        try:
            raw = unb64(request["originalBase64"])
            original = parse(raw)
        except Invalid:
            scope["rawOriginal"] = "INGRESS_REJECTED"
            raise Stop("4d", "ORIGINAL_INGRESS_INVALID") from None
        scope["rawOriginal"] = "INGRESS_PASSED"
        gate(config["raw"] is None or sha(raw) == config["raw"], "4d", "RAW_ORIGINAL_MISMATCH")
        gate(valid_result(schema, original), "4d", "ORIGINAL_RESULT_INVALID")
        gate(identity(original) == receipt["resultDigest"], "4d", "ORIGINAL_RESULT_DIGEST_MISMATCH")
        gate(projections(receipt, original), "4d", "ORIGINAL_PROJECTION_MISMATCH")
        scope["originalChecks"] = "SUPPLIED_VALIDATED"
    elif config["needRaw"]:
        raise Stop("4d", "ORIGINAL_UNAVAILABLE", True)
    if config["evidence"] is None:
        return None
    if "deliveryBase64" not in request:
        raise Stop("4d", "DELIVERY_UNAVAILABLE", True)
    try:
        data = unb64(request["deliveryBase64"])
        check(sha(data) == config["evidence"])
        record = parse(data)
        expected = {"authority": "fixture-issuer", "statement": "received", "resultDigest": receipt["resultDigest"]}
        if config["consumes"]:
            expected["rawSha256"] = sha(raw)
        check(record == expected)
    except Invalid:
        raise Stop("4d", "DELIVERY_INVALID") from None
    accepted = {"evidenceDigest": sha(data)}
    if config["rule"] is not None:
        accepted["ruleDigest"] = config["rule"]
    return accepted


class InvocationFailure(Exception):
    """A definite local evaluation failure after invocation."""


class Runner:
    """One invocation. Only the local test harness substitutes a failing evaluator."""

    def evaluate(self, claim: dict, payloads: dict) -> dict:
        key = claim["evidenceMember"]
        observed = sha(payloads[key]) if key in payloads else None
        outcome, reason = meaning(claim["expectedDigest"], observed)
        return {"schema": "rvr.canonical-result.v0", "outcome": outcome, "reasonCode": reason,
                "evaluation": {"operation": claim["operation"], "evidenceMember": key,
                               "expectedDigest": claim["expectedDigest"], "observedDigest": observed}}

    def verify(self, request: dict, package: Package, *, trusted: str = TRUSTED) -> dict:
        scope = {"rawOriginal": "NOT_PERFORMED", "originalChecks": "NOT_REACHED"}
        obs = {"evaluationPerformed": False, "originalValidationScope": scope}
        report = {"observation": obs}

        def finish(step: str, reason: str) -> dict:
            report["diagnostic"] = {"step": step, "reason": reason}
            return report

        try:
            receipt = receipt_from(request)
            manifest, pins = admit(receipt, package)
            candidate = request.get("candidate")
            availability(candidate)
            contract, config = activate(receipt, manifest, pins, trusted)
            accepted = supplied(request, receipt, contract, config, scope)
            if accepted is not None:
                report["deliveryAcceptance"] = accepted
            try:
                check(not request.keys() - TRANSPORT)
                claim, evidence, payloads = close(candidate, contract, config["snapshot"])
            except Invalid:
                raise Stop("5", "CLOSURE_INVALID") from None
            claim_id, evidence_id = identity(claim), identity(evidence)
            obs["evaluationPerformed"] = True
            try:
                result = self.evaluate(claim, payloads)
            except InvocationFailure:
                obs["localEvaluatorFailure"] = "EVALUATION_FAILED"
                return finish("7", "INVOCATION_FAILED")
            try:
                check(valid_result(contract, result))
                result_bytes = canon(result)
            except Invalid:
                obs["localEvaluatorFailure"] = "EVALUATION_FAILED"
                return finish("8", "INVALID_CANDIDATE_RESULT")
            current = sha(result_bytes)
            matches = current == receipt["resultDigest"]
            if "originalBase64" not in request:
                if not matches:
                    scope["originalChecks"] = "NO_MATCHING_WITNESS"
                elif not projections(receipt, result):
                    scope["originalChecks"] = "FAILED"
                    raise Stop("9", "ORIGINAL_PROJECTION_MISMATCH")
                else:
                    scope["originalChecks"] = "MATCHING_WITNESS_VALIDATED"
            identical = (matches and claim_id == receipt["claimDigest"]
                         and evidence_id == receipt["evidenceSetDigest"]
                         and identity(manifest) == receipt["verificationProfileDigest"])
            obs.update(recomputationStatus="REPRODUCED" if identical else "DIVERGED",
                       verificationOutcome=result["outcome"], verificationOutcomeScope="CANDIDATE",
                       canonicalResultDigest=current)
            report["canonicalResultBase64"] = b64(result_bytes)
            if scope["originalChecks"] == "NO_MATCHING_WITNESS":
                return finish("9", "RESULT_DIGEST_DIVERGED_ORIGINAL_UNVALIDATED")
            return finish("10", "IDENTICAL" if identical else "IDENTITY_DIVERGED")
        except Stop as stop:
            if stop.hold:
                obs["recomputationStatus"] = "CANNOT_RECOMPUTE"
            else:
                obs["admissionDisposition"] = "GATE_REJECTED"
            return finish(stop.step, stop.reason)


def verify(raw: bytes, package_root: Path) -> bytes:
    return canon(Runner().verify(parse(raw, numeric=True), Package(package_root)))


def issue(raw: bytes, package_root: Path) -> bytes:
    """Create a fresh local example from candidate data under the fixed new identity."""
    candidate = parse(raw)
    profile, pins = load_profile(TRUSTED, Package(package_root))
    availability(candidate)
    schema, cfg = activate(None, profile, pins, TRUSTED)
    check(not cfg["needRaw"] and cfg["evidence"] is None)
    claim, evidence, payloads = close(candidate, schema, cfg["snapshot"])
    result = Runner().evaluate(claim, payloads)
    check(valid_result(schema, result))
    receipt = {"claimDigest": identity(claim), "evidenceSetDigest": identity(evidence),
               "verificationProfileDigest": TRUSTED, "resultDigest": identity(result),
               "outcome": result["outcome"], "reasonCode": result["reasonCode"]}
    check(schema.accepts(receipt))
    return canon({"candidate": candidate, "receipt": receipt, "originalBase64": b64(canon(result))})


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true", help="smoke test the three packaged examples")
    group.add_argument("--verify", help="request JSON file, or - for stdin")
    group.add_argument("--issue", help="candidate JSON file, or - for stdin")
    parser.add_argument("--package", type=Path, help="explicit package root for --verify or --issue")
    args = parser.parse_args()
    source = args.verify or args.issue
    if bool(args.package) != bool(source):
        parser.error("supply --package with --verify or --issue")
    if args.check:
        for name in ("alpha", "missing", "late"):
            actual = verify((HERE / "examples" / (name + ".json")).read_bytes(), HERE / "package")
            check(actual == (HERE / "examples" / (name + ".expected.json")).read_bytes().removesuffix(b"\n"))
        print("OK 3/3  " + TRUSTED)
    else:
        raw = sys.stdin.buffer.read() if source == "-" else Path(source).read_bytes()
        sys.stdout.buffer.write((issue if args.issue else verify)(raw, args.package))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Stop as error:
        sys.exit("Cannot issue at step " + error.step + " (" + error.reason + ")")
    except (OSError, Invalid, RecursionError):
        sys.exit("Incomplete run. Check framing, resources and local files.")
