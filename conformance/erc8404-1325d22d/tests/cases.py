"""Concrete requests and independent expectations. Never import an adapter here."""
from __future__ import annotations

import base64
import hashlib
import json
from copy import deepcopy
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
PKG = HERE / "package"
PROFILE = "verification-profile.json"
SCHEMA = "contracts.schema.json"
SPEC = "specification.json"
CONSTRAINTS = "constraints.schema.json"
VECTORS = json.loads((PKG / "vectors.json").read_bytes())
ALPHA = json.loads((HERE / "examples" / "alpha.json").read_bytes())
HEADER = ALPHA["receipt"]
ZERO = "0" * 64
G, H, R, D, F = "GATE_REJECTED", "CANNOT_RECOMPUTE", "REPRODUCED", "DIVERGED", "EVALUATION_FAILED"
SCOPES = {
    "skip": ("NOT_PERFORMED", "NOT_REACHED"), "ok": ("INGRESS_PASSED", "SUPPLIED_VALIDATED"),
    "bad": ("INGRESS_PASSED", "FAILED"), "raw": ("INGRESS_REJECTED", "FAILED"),
    "late": ("NOT_PERFORMED", "FAILED"), "absent": ("NOT_PERFORMED", "NO_MATCHING_WITNESS"),
    "witness": ("NOT_PERFORMED", "MATCHING_WITNESS_VALIDATED"),
}


def encode(v):
    return json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def sha(value):
    return hashlib.sha256(value).hexdigest()


def b64(raw):
    return base64.b64encode(raw).decode("ascii")


def present(name, raw):
    return {"id": name, "status": "PRESENT", "mediaType": "application/octet-stream",
            "byteLength": str(len(raw)), "digest": sha(raw)}


def missing(name):
    return {"id": name, "status": "UNAVAILABLE", "reasonCode": "rvr.v0.evidence_unavailable"}


def expected(step, arm, reason, scope, result=None, acceptance=None):
    raw, status = SCOPES[scope]
    called = step in ("7", "8", "9", "10")
    obs = {"evaluationPerformed": called,
           "originalValidationScope": {"rawOriginal": raw, "originalChecks": status}}
    out = {"diagnostic": {"step": step, "reason": reason}, "observation": obs}
    key = {G: "admissionDisposition", F: "localEvaluatorFailure"}.get(arm, "recomputationStatus")
    obs[key] = arm
    if arm in (D, R):
        raw_result = encode(result if result is not None else VECTORS["canonicalResult"])
        obs.update(verificationOutcome=json.loads(raw_result)["outcome"],
                   verificationOutcomeScope="CANDIDATE", canonicalResultDigest=sha(raw_result))
        out["canonicalResultBase64"] = b64(raw_result)
    if acceptance is not None:
        out["deliveryAcceptance"] = acceptance
    return out


class Case:
    def __init__(self, name):
        self.name = name
        self.r = deepcopy(ALPHA)
        self.h = self.r["receipt"]
        self.c = self.r["candidate"]
        self.members = self.c["evidenceSet"]["members"]
        self.files = {}
        self.meta = {}
        self.manifest = json.loads((PKG / PROFILE).read_bytes())
        self.spec = json.loads((PKG / SPEC).read_bytes())

    def no_original(self):
        self.r.pop("originalBase64", None)
        return self

    def no_payload(self):
        self.c["payloadsBase64"] = {}
        return self

    def conflict(self):
        self.h["outcome"] = "REFUTED"
        return self

    def missing(self, path):
        self.files[path] = None
        return self

    def supply(self, path, raw):
        self.files[path] = b64(raw)
        return self

    def dep(self, name, path, raw):
        self.supply(path, raw)
        self.manifest["schemaContracts"].append({
            "id": name, "sha256": sha(raw), "path": path, "requiredForRecomputation": True,
        })
        return self

    def variant(self, replacements=None, authorize=True):
        # Local, synthetic trust fixture. Never derive the CLI trust anchor from the request.
        m = self.manifest
        updates = dict(replacements or {})
        updates.setdefault(SPEC, encode(self.spec))
        group = [m["verificationSpecification"], m["profileSchemaContract"]["constraints"], *m["schemaContracts"]]
        for path, data in updates.items():
            self.supply(path, data)
            d = next(dep for dep in group if dep["path"] == path)
            d["sha256"] = sha(data)
            if path == SCHEMA:
                for key in ("canonicalResultContract", "evidenceSetContract"):
                    m[key]["schemaSha256"] = sha(data)
        self.supply(PROFILE, encode(m))
        profile = sha(encode(m))
        self.h["verificationProfileDigest"] = profile
        if authorize:
            self.meta["localProfile"] = profile
        return self

    def snapshot(self, kind):
        value = b"snapshot v1"
        self.spec["snapshot"] = {"id": "snapshot", "sha256": sha(value)}
        self.manifest["externalContextPolicy"]["immutableCommitments"] = [sha(value)]
        if kind:
            self.spec["snapshot"]["source"] = kind
        if kind != "member":
            self.dep("snapshot", "snapshot.bin", value)
        return self

    def rule(self, consumes=False, *, wrong=False):
        record = {"statement": "received", "authority": "fixture-issuer", "resultDigest": self.h["resultDigest"]}
        if consumes:
            record["rawSha256"] = sha(base64.b64decode(ALPHA["originalBase64"]))
        if wrong:
            record["resultDigest"] = ZERO
        self.proof = encode(record)
        rule = encode({"statement": "received", "authority": "fixture-issuer",
                       "evidenceSha256": sha(self.proof), "consumesOriginal": consumes})
        self.dep("delivery-rule", "rule.json", rule)
        self.spec["deliveryValidationRule"] = sha(rule)
        return self

    def provide(self, valid=True):
        self.r["deliveryBase64"] = b64(self.proof if valid else b"bad evidence")
        return self

    def accepted(self):
        return {"ruleDigest": self.spec["deliveryValidationRule"], "evidenceDigest": sha(self.proof)}

    def done(self, *args, **kwargs):
        return (self.name, {"request": b64(encode(self.r)), "files": self.files, **self.meta},
                encode(expected(*args, **kwargs)))


def examples():
    c = Case("C1")
    del c.manifest["profileId"]
    yield c.supply(PROFILE, encode(c.manifest)).done("1", G, "PROFILE_SCHEMA_INVALID", "skip")
    c = Case("C2").missing(SCHEMA)
    c.h["verificationProfileDigest"] = ZERO
    yield c.done("2", G, "SELECTED_PROFILE_DIGEST_MISMATCH", "skip")
    c = Case("C3").no_payload()
    c.h["resultDigest"] = ZERO
    yield c.done("3", H, "PRESENT_PAYLOAD_UNAVAILABLE", "skip")
    yield Case("C4").conflict().missing(SCHEMA).done("3", H, "DEPENDENCY_UNAVAILABLE", "skip")
    yield Case("C5").supply(SCHEMA, b'{"$schema":"urn:unavailable"}').done(
        "3", H, "DEPENDENCY_DIGEST_MISMATCH", "skip")
    c = Case("C6").conflict()
    c.h["resultDigest"] = ZERO
    yield c.done("4d", G, "ORIGINAL_RESULT_DIGEST_MISMATCH", "bad")
    c = Case("C7").conflict()
    c.c["payloadsBase64"]["subject"] = b64(b"wrong")
    yield c.done("4d", G, "ORIGINAL_PROJECTION_MISMATCH", "bad")
    c = Case("C8").no_payload()
    del c.members[0]["digest"]
    yield c.done("3", H, "PRESENT_PAYLOAD_UNAVAILABLE", "skip")
    c = Case("C9")
    del c.members[0]["digest"]
    yield c.done("5", G, "CLOSURE_INVALID", "ok")
    yield Case("A1").no_original().done("10", R, "IDENTICAL", "witness")
    c = Case("A2").no_original()
    c.h["resultDigest"] = ZERO
    yield c.done("9", D, "RESULT_DIGEST_DIVERGED_ORIGINAL_UNVALIDATED", "absent")
    yield Case("A3").no_original().conflict().done("9", G, "ORIGINAL_PROJECTION_MISMATCH", "late")


def controls():
    for side in ("a", "b"):
        first = side == "a"
        c = Case("P1" + side)
        c.meta["bootstrap"] = "absent"
        c.h["reasonCode"] = False if first else "other"
        yield c.done("1", G if first else H, "RECEIPT_SHAPE" if first else "BOOTSTRAP_UNAVAILABLE", "skip")
        c = Case("P2" + side)
        c.h["reasonCode"] = "other"
        if first:
            yield c.missing(SCHEMA).done("3", H, "DEPENDENCY_UNAVAILABLE", "skip")
        else:
            yield c.done("4c", G, "UNKNOWN_REASON", "skip")
        c = Case("P3" + side).no_payload()
        c.members.append(missing("" if first else "other"))
        if first:
            yield c.done("5", G, "CLOSURE_INVALID", "ok")
        else:
            yield c.done("3", H, "PRESENT_PAYLOAD_UNAVAILABLE", "skip")
        c = Case("P4" + side)
        del c.c["payloadsBase64"]
        c.c["payloads"] = [{"id": "subject", "base64": "YWxwaGE="}] * (2 if first else 0)
        if first:
            yield c.done("5", G, "CLOSURE_INVALID", "ok")
        else:
            yield c.done("3", H, "PRESENT_PAYLOAD_UNAVAILABLE", "skip")
        c = Case("P5" + side).conflict().snapshot("package").variant()
        if first:
            yield c.missing("snapshot.bin").done("3", H, "DEPENDENCY_UNAVAILABLE", "skip")
        else:
            yield c.done("4d", G, "ORIGINAL_PROJECTION_MISMATCH", "bad")
        c = Case("P6" + side).conflict().snapshot(None if first else "package").variant()
        if first:
            yield c.done("4a", G, "DECLARATION_INVALID", "skip")
        else:
            yield c.done("4d", G, "ORIGINAL_PROJECTION_MISMATCH", "bad")
        c = Case("P7" + side).snapshot("member").variant()
        c.members.append(missing("snapshot") if first else present("snapshot", b"snapshot v1"))
        c.h["evidenceSetDigest"] = sha(encode({**c.c["evidenceSet"], "members": sorted(c.members, key=lambda m: m["id"])}))
        if first:
            yield c.done("5", G, "CLOSURE_INVALID", "ok")
        else:
            yield c.done("3", H, "PRESENT_PAYLOAD_UNAVAILABLE", "skip")
        c = Case("P8" + side).rule()
        if first:
            yield c.variant().done("4d", H, "DELIVERY_UNAVAILABLE", "ok")
        else:
            c.spec["originalResultRequirement"] = "RECONSTRUCTION_PERMITTED"
            yield c.variant().done("4a", G, "DECLARATION_INVALID", "skip")
