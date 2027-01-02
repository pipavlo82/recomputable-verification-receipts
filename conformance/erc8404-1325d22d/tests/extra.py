"""Regression controls. Each artificial authority is isolated from normal CLI admission."""
from cases import (
    ALPHA, CONSTRAINTS, D, F, G, H, HEADER, PKG, PROFILE, R, SCHEMA, VECTORS,
    ZERO, Case, b64, base64, deepcopy, encode, json, missing, present, sha,
)


def statement(raw, name="artifact"):
    claim = {"schema": "rvr.claim.sha256-equals.v0", "operation": "SHA256_EQUALS",
             "evidenceMember": name, "expectedDigest": sha(b"abc" if raw is None else raw)}
    content = {"schema": "rvr.evidence-set.v0", "members": [
        missing(name) if raw is None else present(name, raw)]}
    facts = {"operation": "SHA256_EQUALS", "evidenceMember": name,
             "expectedDigest": claim["expectedDigest"], "observedDigest": None if raw is None else sha(raw)}
    result = {"schema": "rvr.canonical-result.v0", "evaluation": facts,
              "outcome": "UNVERIFIABLE" if raw is None else "VERIFIED",
              "reasonCode": "rvr.v0.required_evidence_unavailable" if raw is None else "rvr.v0.digest_match"}
    header = dict(HEADER, resultDigest=sha(encode(result)), outcome=result["outcome"], reasonCode=result["reasonCode"],
                  claimDigest=sha(encode(claim)), evidenceSetDigest=sha(encode(content)))
    candidate = {"claim": claim, "evidenceSet": content, "payloads": [] if raw is None else
                 [{"id": name, "base64": b64(raw)}]}
    return {"receipt": header, "candidate": candidate, "originalBase64": b64(encode(result))}, result


def core():
    yield Case("base").done("10", R, "IDENTICAL", "ok")
    c = Case("C3-restored")
    c.h["resultDigest"] = ZERO
    yield c.done("4d", G, "ORIGINAL_RESULT_DIGEST_MISMATCH", "bad")
    yield Case("C4-restored").conflict().done("4d", G, "ORIGINAL_PROJECTION_MISMATCH", "bad")
    yield Case("issue14").no_payload().conflict().done("3", H, "PRESENT_PAYLOAD_UNAVAILABLE", "skip")
    yield Case("issue14-late").no_payload().conflict().no_original().done("3", H, "PRESENT_PAYLOAD_UNAVAILABLE", "skip")
    c = Case("reason-conflict")
    c.h["reasonCode"] = "rvr.v0.digest_mismatch"
    yield c.done("4d", G, "ORIGINAL_PROJECTION_MISMATCH", "bad")
    c = Case("late-identity-conflict").conflict().no_original()
    c.members[0]["mediaType"] = "text/plain"
    yield c.done("9", G, "ORIGINAL_PROJECTION_MISMATCH", "late")
    c = Case("media-only").no_original()
    c.members[0]["mediaType"] = "text/plain"
    yield c.done("10", D, "IDENTITY_DIVERGED", "witness")
    c = Case("evaluated-beta")
    c.members[0] = present("subject", b"beta")
    c.c["payloadsBase64"]["subject"] = b64(b"beta")
    beta = deepcopy(VECTORS["canonicalResult"])
    beta["evaluation"]["observedDigest"] = sha(b"beta")
    beta.update(outcome="REFUTED", reasonCode="rvr.v0.digest_mismatch")
    yield c.done("10", D, "IDENTITY_DIVERGED", "ok", beta)
    c = Case("reproduced-refutation")
    c.members[0] = present("subject", b"beta")
    c.c["payloadsBase64"]["subject"] = b64(b"beta")
    c.h.update(outcome=beta["outcome"], reasonCode=beta["reasonCode"], resultDigest=sha(encode(beta)),
               evidenceSetDigest=sha(encode(c.c["evidenceSet"])))
    c.r["originalBase64"] = b64(encode(beta))
    yield c.done("10", R, "IDENTICAL", "ok", beta)
    for key, raw, name in [("U1", None, "artifact"), ("zero-length", b"", "zero"),
                           ("abc", b"abc", "artifact"), ("ten", b"0123456789", "ten"),
                           ("literal-id", b"x", "__proto__"), ("non-bmp", b"y", "\U0001f600")]:
        c = Case(key)
        c.r, result = statement(raw, name)
        yield c.done("10", R, "IDENTICAL", "ok", result)
    c = Case("U2")
    c.r, _ = statement(b"abc")
    alternate, unavailable = statement(None)
    c.r["candidate"] = alternate["candidate"]
    yield c.done("10", D, "IDENTITY_DIVERGED", "ok", unavailable)
    c = Case("U3")
    c.r, _ = statement(b"abc")
    c.r["candidate"]["payloads"].clear()
    yield c.done("3", H, "PRESENT_PAYLOAD_UNAVAILABLE", "skip")
    for name, raw in [("multibyte", "тест".encode()), ("bytes", bytes(range(256)))]:
        c = Case(name)
        c.r, result = statement(raw)
        yield c.done("10", R, "IDENTICAL", "ok", result)
    c = Case("scalar-order").no_original()
    c.members.extend([missing("\U0001f600"), missing("\uff61"), missing("e\u0301"), missing("\u00e9")])
    sorted_members = [c.members[i] for i in (3, 0, 4, 2, 1)]
    c.h["evidenceSetDigest"] = sha(encode({**c.c["evidenceSet"], "members": sorted_members}))
    yield c.done("10", R, "IDENTICAL", "witness")
    for label, mode, phase, reason in [("throw", "exception", "7", "INVOCATION_FAILED"),
                                       ("empty", "invalid", "8", "INVALID_CANDIDATE_RESULT"),
                                       ("facts", "inconsistent", "8", "INVALID_CANDIDATE_RESULT")]:
        for supplied in (True, False):
            c = Case("evaluator-" + label + ("-raw" if supplied else "-absent"))
            if not supplied:
                c.no_original()
            c.meta["failure"] = mode
            yield c.done(phase, F, reason, "ok" if supplied else "skip")
    # Use the v0 value in two separate requests. Only the explicit claim is evaluated.
    override = {"name": "expectedDigestOverride", "value": sha(b"beta"), "commitment": None}
    c = Case("hidden")
    c.c["context"] = override
    yield c.done("5", G, "CLOSURE_INVALID", "ok")
    c = Case("hidden-declared")
    c.c["claim"]["expectedDigest"] = override["value"]
    changed = deepcopy(VECTORS["canonicalResult"])
    changed["evaluation"]["expectedDigest"] = override["value"]
    changed.update(outcome="REFUTED", reasonCode="rvr.v0.digest_mismatch")
    yield c.done("10", D, "IDENTITY_DIVERGED", "ok", changed)
    for name in ["hidden-unbound", "extra", "flag"]:
        c = Case(name)
        if name == "hidden-unbound":
            c.c["context"] = {"unbound": True}
        elif name == "extra":
            c.c["payloadsBase64"]["shadow"] = "AA=="
        else:
            c.r["failure"] = "invalid"
        yield c.done("5", G, "CLOSURE_INVALID", "ok")
    for key in ["digest", "byteLength"]:
        for is_missing in (True, False):
            c = Case("bad-" + key + ("-absent" if is_missing else "-present"))
            c.members[0][key] = "x"
            if is_missing:
                yield c.no_payload().done("3", H, "PRESENT_PAYLOAD_UNAVAILABLE", "skip")
            else:
                yield c.done("5", G, "CLOSURE_INVALID", "ok")
    for label, raw in [("same-length", b"wrong"), ("other-length", b"beta")]:
        c = Case("closure-" + label)
        c.c["payloadsBase64"]["subject"] = b64(raw)
        if len(raw) != 5:
            c.members[0]["digest"] = sha(raw)
        yield c.done("5", G, "CLOSURE_INVALID", "ok")
    for index, length in enumerate([5, "05", "+5", " 5", "5\n", "5\r", "5\r\n", "5\u2028", "5\u2029", "\u0665"]):
        c = Case("quantity-" + str(index))
        c.members[0]["byteLength"] = length
        yield c.done("5", G, "CLOSURE_INVALID", "ok")
    for index, change in enumerate([{"id": ""}, {"id": 0}, {"status": "missing"}, {"status": []}, {"id": None}]):
        c = Case("defer-" + str(index)).no_payload()
        c.members.append({**missing("two"), **change})
        yield c.done("5", G, "CLOSURE_INVALID", "ok")
    c = Case("digest-lf")
    c.members[0]["digest"] += "\n"
    yield c.done("5", G, "CLOSURE_INVALID", "ok")
    c = Case("status-deferred").no_payload().conflict()
    c.members[0].pop("status")
    yield c.done("4d", G, "ORIGINAL_PROJECTION_MISMATCH", "bad")
    c = Case("duplicate-member")
    c.members.append(c.members[0])
    yield c.done("5", G, "CLOSURE_INVALID", "ok")
    c = Case("unavailable-has-bytes")
    c.members[0] = missing("subject")
    yield c.done("5", G, "CLOSURE_INVALID", "ok")
    c = Case("unresolved-transport")
    c.c["payloadsBase64"]["subject"] = "AB=="
    yield c.done("3", H, "PRESENT_PAYLOAD_UNAVAILABLE", "skip")
    c = Case("malformed-sequence").no_payload()
    c.c["evidenceSet"]["members"] = {}
    yield c.done("5", G, "CLOSURE_INVALID", "ok")


def inputs():
    yield Case("package-bootstrap-missing").missing("manifest.schema.json").done("3", H, "DEPENDENCY_UNAVAILABLE", "skip")
    c = Case("independent-pin-wrong")
    c.meta["bootstrap"] = "bad"
    yield c.done("1", H, "BOOTSTRAP_UNAVAILABLE", "skip")
    c = Case("manifest-pin-wrong")
    c.manifest["profileSchemaContract"]["manifest"]["sha256"] = ZERO
    yield c.variant().done("2", G, "BOOTSTRAP_PIN_MISMATCH", "skip")
    yield Case("manifest-missing").missing(PROFILE).done("1", H, "MANIFEST_UNAVAILABLE", "skip")
    for index, path in enumerate(["/absolute", "a/../b", "a//b", "a/./b", "C:/bad", "a\\b", "../bad"]):
        c = Case("locator-" + str(index))
        c.manifest["schemaContracts"][0]["path"] = path
        yield c.supply(PROFILE, encode(c.manifest)).done("1", G, "PROFILE_SCHEMA_INVALID", "skip")
    c = Case("no-autoupgrade-v0")
    c.r["receipt"] = VECTORS["publishedV0Receipt"]
    yield c.done("2", G, "SELECTED_PROFILE_DIGEST_MISMATCH", "skip")
    c = Case("unsigned-new-policy")
    c.spec["originalResultRequirement"] = "ORIGINAL_BYTES_REQUIRED"
    yield c.no_original().variant(authorize=False).done("4", H, "PROFILE_UNSUPPORTED", "skip")
    for k, raw in enumerate([b'{"x":true,"\\u0078":false}', b'{"x":"\\udfff"}',
                             b'\xef\xbb\xbf{}', b'\xff', b'', b'null', b'{"a":1}']):
        c = Case("raw-receipt-" + str(k))
        del c.r["receipt"]
        c.r["receiptBase64"] = b64(raw)
        yield c.done("1", G, "RECEIPT_SHAPE", "skip")
    c = Case("raw-receipt-good")
    c.r["receiptBase64"] = b64(encode(c.r.pop("receipt")) + b"\n")
    yield c.done("10", R, "IDENTICAL", "ok")
    for k, raw in enumerate([b'', b'not JSON', b'{"x":1}', b'{"a":true,"\\u0061":false}',
                             b'\xef\xbb\xbf{}', b'\xff', b'"\\ud800"']):
        c = Case("bad-original-" + str(k))
        c.r["originalBase64"] = b64(raw)
        yield c.done("4d", G, "ORIGINAL_INGRESS_INVALID", "raw")
    c = Case("original-null")
    c.r["originalBase64"] = b64(b"null")
    yield c.done("4d", G, "ORIGINAL_RESULT_INVALID", "bad")
    c = Case("original-whitespace")
    c.r["originalBase64"] = b64(b" " + base64.b64decode(ALPHA["originalBase64"]) + b"\n")
    yield c.done("10", R, "IDENTICAL", "ok")
    yield Case("no-optional").missing("vectors.json").done("10", R, "IDENTICAL", "ok")
    yield Case("wrong-optional").supply("vectors.json", b"\xff").done("10", R, "IDENTICAL", "ok")
    yield Case("hash-before-parse").supply(CONSTRAINTS, b"{").done("3", H, "DEPENDENCY_DIGEST_MISMATCH", "skip")
    yield Case("opaque-hash").variant({SCHEMA:b"{"}).supply("catalog.bin", b"bad").done(
        "3", H, "DEPENDENCY_DIGEST_MISMATCH", "skip")
    yield Case("availability-before-parse").variant({SCHEMA:b"{"}).no_payload().done(
        "3", H, "PRESENT_PAYLOAD_UNAVAILABLE", "skip")
    for index, data in enumerate([b"\xef\xbb\xbf{}", b"{}", b'{"a":false,"\\u0061":true}', b'"\xff"',
                                  b'"\\ud801"', b"[\n", b"{}\n".decode().encode("utf-16")]):
        c = Case("invalid-schema-bytes-" + str(index)).variant({SCHEMA:data})
        if data == b"{}":
            yield c.done("4b", G, "MISSING_AUTHORITY", "skip")
        else:
            yield c.done("4a", G, "DECLARATION_INVALID", "skip")
    for index, token in enumerate([b"1", b"1.0", b"1e0", b"10e-1", b"0.000", b"-0",
                                   b"1.0000000000000001", b"0.1", b"-1", b'"1"', b"true", b"null",
                                   b'{"lexeme":"0"}', b"[1]", b"1e-300"]):
        data = (PKG / SCHEMA).read_bytes()
        assert data.count(b'"minLength": 1') == 1
        data = data.replace(b'"minLength": 1', b'"minLength": ' + token)
        c = Case("numeric-" + str(index)).variant({SCHEMA:data})
        if index <= 5:
            yield c.done("10", R, "IDENTICAL", "ok")
        else:
            yield c.done("4c", G, "INVALID_SCHEMA", "skip")
    c = Case("unlisted-verification-reason")
    c.h["reasonCode"] = "rvr.unknown"
    yield c.done("4c", G, "UNKNOWN_REASON", "skip")
    c = Case("wrong-constraint")
    data = json.loads((PKG / CONSTRAINTS).read_bytes())
    data["properties"]["profileId"]["const"] = "other"
    yield c.variant({CONSTRAINTS:encode(data)}).done("4c", G, "PROFILE_CONSTRAINT", "skip")
    c = Case("unbound-local-ref")
    doc = json.loads((PKG / SCHEMA).read_bytes())
    doc["$defs"]["unavailableEvidenceMember"]["properties"]["id"] = {"$ref":"#/$defs/catalog"}
    yield c.variant({SCHEMA:encode(doc)}).done("4b", G, "INVALID_RESOURCE", "skip")
    c = Case("no-alias-policy")
    c.spec["registry"]["aliases"] = "uncommitted-aliases"
    yield c.variant().done("4a", G, "DECLARATION_INVALID", "skip")
    c = Case("missing-constraint-pin")
    c.manifest["schemaContracts"][0]["requiredForRecomputation"] = False
    yield c.variant().done("4a", G, "DECLARATION_INVALID", "skip")
    for index, mode in enumerate(["missing", "unknown", "conflict", "duplicate", "unknown-collision",
                                  "reversed", "bad-port", "empty-fragment", "unavailable-scheme", "unknown-keyword"]):
        c = Case("authority-" + mode)
        roles = c.spec["registry"]["roles"]
        doc = json.loads((PKG / SCHEMA).read_bytes())
        if mode == "missing":
            del doc["$id"]
        elif mode == "conflict":
            doc["$schema"] += "#"
        elif mode == "bad-port":
            roles[1]["uri"] = doc["$id"] = "https://example.invalid:abc/a"
        elif mode == "empty-fragment":
            doc["$id"] += "#"
        elif mode == "unavailable-scheme":
            roles[1]["uri"] = doc["$id"] = "urn:test:unknown"
        elif mode == "unknown-keyword":
            doc["$defs"]["claim"]["if"] = {"type": "object"}
        else:
            if mode != "duplicate":
                doc["$schema"] = roles[1]["dialect"] = "urn:test:unsupported-vocabulary"
            if mode != "unknown":
                doc["$id"] = roles[1]["uri"] = roles[0]["uri"]
            if mode == "reversed":
                roles.reverse()
        c.variant({SCHEMA:encode(doc)})
        if mode == "empty-fragment":
            yield c.done("10", R, "IDENTICAL", "ok")
        elif mode in ("unknown", "unavailable-scheme", "unknown-keyword"):
            yield c.done("4b", H, "UNSUPPORTED_CAPABILITY", "skip")
        else:
            yield c.done("4b", G, "MISSING_AUTHORITY" if mode == "missing" else "RESOURCE_BINDING", "skip")


def policy():
    for k, bad in enumerate([None, True, {}, "UNKNOWN", "DELIVERY_EVIDENCE_REQUIRED"]):
        c = Case("policy-" + str(k))
        c.spec["originalResultRequirement"] = bad
        yield c.variant().done("4a", G, "DECLARATION_INVALID", "skip")
    c = Case("original-mandatory").no_original()
    c.spec["originalResultRequirement"] = "ORIGINAL_BYTES_REQUIRED"
    yield c.variant().done("4d", H, "ORIGINAL_UNAVAILABLE", "skip")
    for mode in ("absent", "supplied", "whitespace"):
        c = Case("raw-pin-" + mode)
        raw = base64.b64decode(c.r["originalBase64"])
        c.spec["rawOriginalSha256"] = sha(raw)
        if mode == "absent":
            yield c.no_original().variant().done("4d", H, "ORIGINAL_UNAVAILABLE", "skip")
        elif mode == "supplied":
            yield c.variant().done("10", R, "IDENTICAL", "ok")
        else:
            c.r["originalBase64"] = b64(raw + b"\n")
            yield c.variant().done("4d", G, "RAW_ORIGINAL_MISMATCH", "bad")
    for removed in (True, False):
        c = Case("contradiction-" + str(removed))
        c.spec.update(originalResultRequirement="RECONSTRUCTION_PERMITTED", rawOriginalSha256=ZERO)
        if removed:
            yield c.variant().missing(SCHEMA).done("3", H, "DEPENDENCY_UNAVAILABLE", "skip")
        else:
            yield c.variant().done("4a", G, "DECLARATION_INVALID", "skip")
    c = Case("undefined-rule")
    c.spec["deliveryValidationRule"] = ZERO
    yield c.variant().done("4a", G, "DECLARATION_INVALID", "skip")
    c = Case("consuming-rule").rule(True)
    c.spec["originalResultRequirement"] = "DELIVERY_EVIDENCE_REQUIRED"
    yield c.variant().done("4a", G, "DECLARATION_INVALID", "skip")
    c = Case("legacy-plus-rule").rule().provide()
    c.spec["legacyDeliveryPin"] = sha(c.proof)
    yield c.variant().done("4a", G, "DECLARATION_INVALID", "skip")
    c = Case("legacy-alone")
    evidence = encode({"authority":"fixture-issuer","statement":"received","resultDigest":c.h["resultDigest"]})
    c.r["deliveryBase64"] = b64(evidence)
    c.spec["legacyDeliveryPin"] = sha(evidence)
    yield c.variant().done("10", R, "IDENTICAL", "ok", acceptance={"evidenceDigest":sha(evidence)})
    c = Case("extension-no-pin")
    c.spec["deliveryEvidenceDigest"] = sha(evidence)
    yield c.no_original().variant().done("10", R, "IDENTICAL", "witness")
    c = Case("rule-with-extension").rule().provide()
    c.spec["deliveryEvidenceDigest"] = sha(c.proof)
    yield c.variant().done("10", R, "IDENTICAL", "ok", acceptance=c.accepted())
    c = Case("delivery-no-original").rule().provide().no_original()
    c.spec["originalResultRequirement"] = "DELIVERY_EVIDENCE_REQUIRED"
    yield c.variant().done("10", R, "IDENTICAL", "witness", acceptance=c.accepted())
    c = Case("delivery-both").rule(True).provide()
    c.spec["originalResultRequirement"] = "ORIGINAL_BYTES_AND_DELIVERY_EVIDENCE_REQUIRED"
    yield c.variant().done("10", R, "IDENTICAL", "ok", acceptance=c.accepted())
    c = Case("missing-before-invalid").rule(True).provide(False).no_original()
    yield c.variant().done("4d", H, "ORIGINAL_UNAVAILABLE", "skip")
    yield Case("bad-delivery").rule(True).provide(False).variant().done("4d", G, "DELIVERY_INVALID", "ok")
    yield Case("wrong-statement").rule(wrong=True).provide().variant().done("4d", G, "DELIVERY_INVALID", "ok")
    c = Case("snapshot-good").snapshot("package")
    yield c.variant().done("10", R, "IDENTICAL", "ok")
    c = Case("snapshot-mismatch").snapshot("package")
    c.spec["snapshot"]["sha256"] = ZERO
    c.manifest["externalContextPolicy"]["immutableCommitments"] = [ZERO]
    yield c.variant().done("4a", G, "DECLARATION_INVALID", "skip")
    for ok in (True, False):
        c = Case("snapshot-member-" + str(ok)).snapshot("member")
        data = b"snapshot v1" if ok else b"different"
        c.members.insert(0, present("snapshot", data))
        c.c["payloadsBase64"]["snapshot"] = b64(data)
        c.h["evidenceSetDigest"] = sha(encode(c.c["evidenceSet"]))
        if ok:
            yield c.variant().done("10", R, "IDENTICAL", "ok")
        else:
            yield c.variant().done("5", G, "CLOSURE_INVALID", "ok")


def extra():
    yield from core()
    yield from inputs()
    yield from policy()
