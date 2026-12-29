"""Profile admission. The package supplies data. Authority comes from the caller."""
from __future__ import annotations

import re
from pathlib import Path

from codec import Invalid, check, digest, identity, obj, parse, sha, text
from schema import BOOT, DIALECT, Schema, Unsupported

HERE = Path(__file__).resolve().parent
REV = "1325d22d77de61030c2a4b7fe26a7b74c286486a"
PROFILE = "rvr-sha256-equals-erc8404-1325d22d-1"
TRUSTED = "5851d0dc41a18c5d6c570f79b5f95bdcfc7632883d65378a38fbac81a529fea1"
PROCEDURE = "a6f18d2dbbb54d6f6e66d3c4d4d28e820c35459e6b47edf8d9c0eee70322ce1f"
FIELDS = "claimDigest evidenceSetDigest verificationProfileDigest outcome reasonCode resultDigest"
VALID = ("VERIFIED", "REFUTED", "UNVERIFIABLE")
REASONS = ("rvr.v0.digest_match", "rvr.v0.digest_mismatch", "rvr.v0.required_evidence_unavailable")
ROOTS = {"constraints": ["#"], "contracts": ["#", "#/$defs/claim", "#/$defs/evidenceSet", "#/$defs/canonicalResult"]}


class Stop(Exception):
    def __init__(self, step: str, reason: str, hold: bool = False):
        super().__init__(reason)
        self.step, self.reason, self.hold = step, reason, hold


def gate(condition: object, step: str, reason: str) -> None:
    if not condition:
        raise Stop(step, reason)


def locator(path: str) -> bool:
    return (text(path) and not any(c in path for c in "\x00\\:")
            and all(part not in ("", ".", "..") for part in path.split("/")))


class Package:
    """Read each logical dependency once, from the caller's explicit root."""
    def __init__(self, root: Path):
        self.root = root
        self.cache: dict[str, bytes | None] = {}

    def read(self, path: str) -> bytes | None:
        if path not in self.cache:
            data = None
            if locator(path):
                try:
                    base = self.root.resolve(strict=True)
                    actual = (base / path).resolve(strict=True)
                    if base in actual.parents and actual.is_file():
                        data = actual.read_bytes()
                except (OSError, ValueError, RuntimeError):
                    pass
            self.cache[path] = data
        return self.cache[path]

    def bootstrap(self) -> bytes | None:
        try:
            return (HERE / "trust" / "manifest.schema.json").read_bytes()
        except OSError:
            return None


def entries(m: dict) -> list[dict]:
    return [m["profileSchemaContract"]["manifest"], m["profileSchemaContract"]["constraints"],
            m["verificationSpecification"], *m["conformanceVectorSet"]["members"], *m["schemaContracts"]]


def valid_envelope(m: dict, generic: Schema) -> bool:
    if not generic.accepts(m):
        return False
    deps = entries(m)
    if (len({d["id"] for d in deps}) != len(deps)
            or not all(locator(d["path"]) for d in deps)
            or not all(d["requiredForRecomputation"] for d in deps[:3])):
        return False
    if not all(len(set(a)) == len(a) for a in m["reasonCodeNamespace"].values()):
        return False
    v = m["conformanceVectorSet"]
    members = sorted(v["members"], key=lambda d: d["path"])
    rows = "".join(d["path"] + "\t" + d["sha256"] + "\n" for d in members)
    return (len({d["path"] for d in members}) == len(members)
            and sha(rows.encode()) == v["digest"]
            and m["evidenceSetContract"]["digestRule"] ==
            "sha256-utf8-rvr-canonical-json-v0-normalized-member-order")


def admit(receipt: dict, package: Package) -> tuple[dict, dict[str, bytes]]:
    gate(obj(receipt, FIELDS) and all(digest(receipt[k]) for k in FIELDS.split() if k.endswith("Digest"))
         and receipt["outcome"] in VALID and type(receipt["reasonCode"]) is str, "1", "RECEIPT_SHAPE")
    return load_profile(receipt["verificationProfileDigest"], package)


def load_profile(selected: str, package: Package) -> tuple[dict, dict[str, bytes]]:
    raw = package.read("verification-profile.json")
    if raw is None:
        raise Stop("1", "MANIFEST_UNAVAILABLE", True)
    boot = package.bootstrap()
    if boot is None or sha(boot) != BOOT:
        raise Stop("1", "BOOTSTRAP_UNAVAILABLE", True)
    try:
        generic = Schema(parse(boot, numeric=True), ["#"])
    except (Invalid, Unsupported):
        raise Stop("1", "BOOTSTRAP_UNAVAILABLE", True) from None
    try:
        manifest = parse(raw)
        check(valid_envelope(manifest, generic))
    except Invalid:
        raise Stop("1", "PROFILE_SCHEMA_INVALID") from None
    gate(identity(manifest) == selected, "2", "SELECTED_PROFILE_DIGEST_MISMATCH")
    gate(manifest["profileSchemaContract"]["manifest"]["sha256"] == BOOT, "2", "BOOTSTRAP_PIN_MISMATCH")
    # No content interpretation until every required dependency and payload is available.
    pins = {}
    for dep in entries(manifest):
        if not dep["requiredForRecomputation"]:
            continue
        b = package.read(dep["path"])
        if b is None:
            raise Stop("3", "DEPENDENCY_UNAVAILABLE", True)
        if sha(b) != dep["sha256"]:
            raise Stop("3", "DEPENDENCY_DIGEST_MISMATCH", True)
        pins[dep["id"]] = b
    return manifest, pins


def policy(spec: dict, pins: dict, context: dict) -> dict:
    """Interpret only authenticated policies, without examining supplied evidence."""
    obligations = {
        "RECONSTRUCTION_PERMITTED": (False, False),
        "ORIGINAL_BYTES_REQUIRED": (True, False),
        "DELIVERY_EVIDENCE_REQUIRED": (False, True),
        "ORIGINAL_BYTES_AND_DELIVERY_EVIDENCE_REQUIRED": (True, True),
    }
    requirement = spec.get("originalResultRequirement")
    if "originalResultRequirement" in spec:
        check(type(requirement) is str and requirement in obligations)
    rule = spec.get("deliveryValidationRule")
    pin = spec.get("legacyDeliveryPin")
    raw = spec.get("rawOriginalSha256")
    for val in (rule, pin, raw):
        check(val is None or digest(val))
    check(rule is None or pin is None)
    require_raw, require_delivery = raw is not None, rule is not None or pin is not None
    consumes = False
    receipt_pin = pin
    if rule is not None:
        check("delivery-rule" in pins and sha(pins["delivery-rule"]) == rule)
        declaration = parse(pins["delivery-rule"])
        check(obj(declaration, "authority statement evidenceSha256 consumesOriginal"))
        check(declaration["authority"] == "fixture-issuer" and declaration["statement"] == "received")
        check(digest(declaration["evidenceSha256"]) and type(declaration["consumesOriginal"]) is bool)
        receipt_pin = declaration["evidenceSha256"]
        consumes = declaration["consumesOriginal"]
        require_raw |= consumes
    if requirement is not None:
        want_raw, want_delivery = obligations[requirement]
        check((not require_raw or want_raw) and want_delivery == require_delivery)
        require_raw = want_raw
    snap = spec.get("snapshot")
    commitments = context["immutableCommitments"]
    if snap is not None or commitments:
        check(obj(snap, "source id sha256") and text(snap["id"]) and digest(snap["sha256"]))
        check(commitments == [snap["sha256"]])
        if snap["source"] == "package":
            check(snap["id"] in pins and sha(pins[snap["id"]]) == snap["sha256"])
        else:
            check(snap["source"] == "member")
    return dict(raw=raw, needRaw=require_raw, evidence=receipt_pin, rule=rule, consumes=consumes, snapshot=snap)


def activate(receipt: dict | None, manifest: dict, pins: dict, trusted: str) -> tuple[Schema, dict]:
    if identity(manifest) != trusted:
        raise Stop("4", "PROFILE_UNSUPPORTED", True)
    try:
        # Explicit discovery roles. The opaque catalog member is integrity-only.
        spec = parse(pins["specification"])
        check(obj(spec) and spec.get("procedureSha256") == PROCEDURE)
        check(spec.get("operation") == "SHA256_EQUALS" and spec.get("profileId") == PROFILE)
        registry = spec.get("registry")
        check(obj(registry, "namespace scope aliases discovery roles"))
        check(registry["namespace"] == "local-sha256-1325d22d" and registry["scope"] == "all-applicable")
        check(registry["aliases"] == "forbidden" and registry["discovery"] == "static-local-defs")
        roles = registry["roles"]
        check(type(roles) is list and len(roles) == 2)
        documents = {}
        for role in roles:
            check(obj(role, "dependency uri dialect roots"))
            key = role["dependency"]
            check(text(key) and key in ROOTS and role["roots"] == ROOTS[key] and key not in documents)
            check(text(role["uri"]) and text(role["dialect"]) and key in pins)
            documents[key] = parse(pins[key], numeric=True)
        options = policy(spec, pins, manifest["externalContextPolicy"])
    except (Invalid, KeyError):
        raise Stop("4a", "DECLARATION_INVALID") from None

    unknown = False
    schemas: dict[str, Schema] = {}
    identities: set[str] = set()
    for role in roles:
        key = role["dependency"]
        doc = documents[key]
        gate(obj(doc) and text(doc.get("$id")) and text(doc.get("$schema")), "4b", "MISSING_AUTHORITY")
        uri = role["uri"].removesuffix("#")
        explicit = doc["$id"].removesuffix("#")
        gate(re.fullmatch(r"[A-Za-z][A-Za-z0-9+.-]*:[^\s#]+", uri) and explicit == uri
             and uri not in identities and doc["$schema"] == role["dialect"], "4b", "RESOURCE_BINDING")
        identities.add(uri)
        if uri.startswith(("http:", "https:")):
            gate(re.fullmatch(r"https://example\.invalid(?:/[A-Za-z0-9._-]+)+", uri)
                 and not set(uri.split("/")) & {".", ".."}, "4b", "RESOURCE_BINDING")
        else:
            unknown = True
            continue
        if role["dialect"] != DIALECT:
            unknown = True
            continue
        try:
            schemas[key] = Schema(doc, role["roots"])
        except Unsupported:
            unknown = True
        except Invalid:
            raise Stop("4b", "INVALID_RESOURCE") from None
    pin = next((d for d in manifest["schemaContracts"] if d["id"] == "contracts"), None)
    for field, pointer in [("evidenceSetContract", "#/$defs/evidenceSet"),
                           ("canonicalResultContract", "#/$defs/canonicalResult")]:
        binding = manifest[field]
        gate(pin and binding["schemaPath"] == pin["path"] and binding["schemaSha256"] == pin["sha256"]
             and binding["schemaPointer"] == pointer, "4b", "RESOURCE_BINDING")
    if unknown:
        raise Stop("4b", "UNSUPPORTED_CAPABILITY", True)
    gate(not any(s.bad_constraint for s in schemas.values()), "4c", "INVALID_SCHEMA")
    rc = manifest["canonicalResultContract"]
    gate(schemas["constraints"].accepts(manifest) and manifest["profileId"] == PROFILE
         and rc["outcomeProjection"] == "/outcome" and rc["reasonCodeProjection"] == "/reasonCode",
         "4c", "PROFILE_CONSTRAINT")
    if receipt is not None:
        gate(receipt["reasonCode"] in manifest["reasonCodeNamespace"]["verification"],
             "4c", "UNKNOWN_REASON")
        gate(schemas["contracts"].accepts(receipt), "4c", "PROFILE_CONSTRAINT")
    return schemas["contracts"], options
