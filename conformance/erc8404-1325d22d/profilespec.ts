/** Profile authorization is fixed locally. No request can select a new trust root. */
import { readFileSync, realpathSync, statSync } from "node:fs"
import { isAbsolute, join, relative, sep } from "node:path"
import { fileURLToPath } from "node:url"
import { check, digest, identity, Invalid, obj, parse, scalars, sha, text, type Dict } from "./codec"
import { BOOT, DIALECT, Schema, Unsupported } from "./schema"
export const REV = "1325d22d77de61030c2a4b7fe26a7b74c286486a"
export const PROFILE = "rvr-sha256-equals-erc8404-1325d22d-1"
export const TRUSTED = "5851d0dc41a18c5d6c570f79b5f95bdcfc7632883d65378a38fbac81a529fea1"
const PROCEDURE = "a6f18d2dbbb54d6f6e66d3c4d4d28e820c35459e6b47edf8d9c0eee70322ce1f"
const FIELDS = "claimDigest evidenceSetDigest verificationProfileDigest outcome reasonCode resultDigest"
export const VALID = ["VERIFIED", "REFUTED", "UNVERIFIABLE"]
export const REASONS = [
  "rvr.v0.digest_match",
  "rvr.v0.digest_mismatch",
  "rvr.v0.required_evidence_unavailable",
]
const ROOTS: Record<string, string[]> = {
  constraints: ["#"],
  contracts: ["#", "#/$defs/claim", "#/$defs/evidenceSet", "#/$defs/canonicalResult"],
}
export class Stop extends Error {
  constructor(
    readonly step: string,
    readonly reason: string,
    readonly hold = false,
  ) {
    super(reason)
  }
}
export function gate(ok: unknown, step: string, reason: string): asserts ok {
  if (!ok) throw new Stop(step, reason)
}
function locator(s: unknown): s is string {
  return text(s) && !/[\0\\:]/.test(s) && s.split("/").every((p) => p && p !== "." && p !== "..")
}
export class Package {
  private readonly cache = new Map<string, Buffer | undefined>()
  constructor(private readonly root: string) {}
  read(path: string): Buffer | undefined {
    if (this.cache.has(path)) return this.cache.get(path)
    let data
    if (locator(path)) {
      try {
        const base = realpathSync(this.root)
        const actual = realpathSync(join(base, path))
        const local = relative(base, actual)
        if (
          local &&
          !isAbsolute(local) &&
          local !== ".." &&
          !local.startsWith(".." + sep) &&
          statSync(actual).isFile()
        )
          data = readFileSync(actual)
      } catch {
        /* unresolved dependency */
      }
    }
    this.cache.set(path, data)
    return data
  }
  bootstrap(): Buffer | undefined {
    try {
      return readFileSync(fileURLToPath(new URL("./trust/manifest.schema.json", import.meta.url)))
    } catch {
      return undefined
    }
  }
}
function entries(m: Dict): Dict[] {
  return [
    m.profileSchemaContract.manifest,
    m.profileSchemaContract.constraints,
    m.verificationSpecification,
    ...m.conformanceVectorSet.members,
    ...m.schemaContracts,
  ]
}
function validEnvelope(m: Dict, generic: Schema): boolean {
  if (!generic.accepts(m)) return false
  const deps = entries(m)
  if (
    new Set(deps.map((d) => d.id)).size !== deps.length ||
    !deps.every((d) => locator(d.path)) ||
    !deps.slice(0, 3).every((d) => d.requiredForRecomputation)
  )
    return false
  for (const ns of Object.values(m.reasonCodeNamespace) as string[][])
    if (new Set(ns).size !== ns.length) return false
  const v = m.conformanceVectorSet
  const members: Dict[] = [...v.members].sort((a, b) => scalars(a.path, b.path))
  const rows = members.map((d) => d.path + "\t" + d.sha256 + "\n").join("")
  return (
    new Set(members.map((d) => d.path)).size === members.length &&
    sha(Buffer.from(rows)) === v.digest &&
    m.evidenceSetContract.digestRule === "sha256-utf8-rvr-canonical-json-v0-normalized-member-order"
  )
}
export type Pins = Map<string, Buffer>
export function admit(receipt: Dict, pkg: Package): [Dict, Pins] {
  gate(
    obj(receipt, FIELDS) &&
      Object.keys(receipt).every((k) => !k.endsWith("Digest") || digest(receipt[k])) &&
      VALID.includes(receipt.outcome) &&
      typeof receipt.reasonCode === "string",
    "1",
    "RECEIPT_SHAPE",
  )
  return loadProfile(receipt.verificationProfileDigest, pkg)
}
export function loadProfile(selected: string, pkg: Package): [Dict, Pins] {
  const raw = pkg.read("verification-profile.json")
  if (!raw) throw new Stop("1", "MANIFEST_UNAVAILABLE", true)
  const bootstrap = pkg.bootstrap()
  if (!bootstrap || sha(bootstrap) !== BOOT) throw new Stop("1", "BOOTSTRAP_UNAVAILABLE", true)
  let schema
  try {
    schema = new Schema(parse(bootstrap, true), ["#"])
  } catch (err) {
    if (!(err instanceof Invalid || err instanceof Unsupported)) throw err
    throw new Stop("1", "BOOTSTRAP_UNAVAILABLE", true)
  }
  let m
  try {
    m = parse(raw)
    check(validEnvelope(m, schema))
  } catch (err) {
    if (!(err instanceof Invalid)) throw err
    throw new Stop("1", "PROFILE_SCHEMA_INVALID")
  }
  gate(identity(m) === selected, "2", "SELECTED_PROFILE_DIGEST_MISMATCH")
  gate(m.profileSchemaContract.manifest.sha256 === BOOT, "2", "BOOTSTRAP_PIN_MISMATCH")
  const pins: Pins = new Map()
  for (const d of entries(m)) {
    if (!d.requiredForRecomputation) continue
    const b = pkg.read(d.path)
    if (!b) throw new Stop("3", "DEPENDENCY_UNAVAILABLE", true)
    if (sha(b) !== d.sha256) throw new Stop("3", "DEPENDENCY_DIGEST_MISMATCH", true)
    pins.set(d.id, b)
  }
  return [m, pins]
}

const policies = new Map([
  ["RECONSTRUCTION_PERMITTED", [false, false]],
  ["ORIGINAL_BYTES_REQUIRED", [true, false]],
  ["DELIVERY_EVIDENCE_REQUIRED", [false, true]],
  ["ORIGINAL_BYTES_AND_DELIVERY_EVIDENCE_REQUIRED", [true, true]],
])
function policy(spec: Dict, pins: Pins, context: Dict): Dict {
  const rule = spec.deliveryValidationRule ?? null
  const pin = spec.legacyDeliveryPin ?? null
  const raw = spec.rawOriginalSha256 ?? null
  for (const val of [rule, pin, raw]) check(val === null || digest(val))
  check(!rule || !pin)
  let needRaw = raw !== null
  let consumes = false
  let evidence = pin
  if (rule !== null) {
    const ruleBytes = pins.get("delivery-rule")
    check(ruleBytes && sha(ruleBytes) === rule)
    const r = parse(ruleBytes)
    check(obj(r, "authority statement evidenceSha256 consumesOriginal"))
    check(
      r.authority === "fixture-issuer" &&
        r.statement === "received" &&
        digest(r.evidenceSha256) &&
        typeof r.consumesOriginal === "boolean",
    )
    evidence = r.evidenceSha256
    consumes = r.consumesOriginal
    needRaw ||= consumes
  }
  if ("originalResultRequirement" in spec) {
    const pair = policies.get(spec.originalResultRequirement)
    check(pair && (!needRaw || pair[0]) && pair[1] === (evidence !== null))
    needRaw = pair[0]
  }
  const snapshot = spec.snapshot ?? null
  const list = context.immutableCommitments
  if (snapshot !== null || list.length) {
    check(obj(snapshot, "source id sha256") && text(snapshot.id) && digest(snapshot.sha256))
    check(list.length === 1 && list[0] === snapshot.sha256)
    if (snapshot.source === "package") {
      const b = pins.get(snapshot.id)
      check(b && sha(b) === snapshot.sha256)
    } else check(snapshot.source === "member")
  }
  return { raw, needRaw, rule, evidence, consumes, snapshot }
}
export function activate(receipt: Dict | null, m: Dict, pins: Pins, trusted: string): [Schema, Dict] {
  if (identity(m) !== trusted) throw new Stop("4", "PROFILE_UNSUPPORTED", true)
  let roles: Dict[], options: Dict
  const docs = new Map<string, Dict>()
  try {
    const meta = pins.get("specification")
    check(meta)
    const s = parse(meta)
    check(
      obj(s) &&
        s.procedureSha256 === PROCEDURE &&
        s.operation === "SHA256_EQUALS" &&
        s.profileId === PROFILE,
    )
    const reg = s.registry
    check(
      obj(reg, "namespace scope aliases discovery roles") &&
        reg.namespace === "local-sha256-1325d22d" &&
        reg.scope === "all-applicable" &&
        reg.aliases === "forbidden" &&
        reg.discovery === "static-local-defs",
    )
    roles = reg.roles
    check(Array.isArray(roles) && roles.length === 2)
    for (const r of roles) {
      check(obj(r, "dependency uri dialect roots"))
      const k = r.dependency
      check(text(k) && Object.hasOwn(ROOTS, k) && !docs.has(k))
      check(
        Array.isArray(r.roots) &&
          r.roots.length === ROOTS[k].length &&
          ROOTS[k].every((root, i) => root === r.roots[i]),
      )
      const bytes = pins.get(k)
      check(text(r.uri) && text(r.dialect) && bytes)
      docs.set(k, parse(bytes, true))
    }
    options = policy(s, pins, m.externalContextPolicy)
  } catch (err) {
    if (!(err instanceof Invalid)) throw err
    throw new Stop("4a", "DECLARATION_INVALID")
  }
  const schemas = new Map<string, Schema>()
  const seen = new Set<string>()
  let unknown = false
  for (const r of roles) {
    const doc = docs.get(r.dependency)
    gate(obj(doc) && text(doc.$id) && text(doc.$schema), "4b", "MISSING_AUTHORITY")
    const uri = r.uri.replace(/#$/, "")
    gate(
      /^[A-Za-z][A-Za-z0-9+.-]*:[^\s#]+$/.test(uri) &&
        doc.$id.replace(/#$/, "") === uri &&
        !seen.has(uri) &&
        doc.$schema === r.dialect,
      "4b",
      "RESOURCE_BINDING",
    )
    seen.add(uri)
    if (/^https?:/.test(uri)) {
      gate(
        /^https:\/\/example\.invalid(?:\/[A-Za-z0-9._-]+)+$/.test(uri) &&
          !uri.split("/").some((s: string) => s === "." || s === ".."),
        "4b",
        "RESOURCE_BINDING",
      )
    } else {
      unknown = true
      continue
    }
    if (r.dialect !== DIALECT) {
      unknown = true
      continue
    }
    try {
      schemas.set(r.dependency, new Schema(doc, r.roots))
    } catch (err) {
      if (err instanceof Unsupported) unknown = true
      else if (err instanceof Invalid) throw new Stop("4b", "INVALID_RESOURCE")
      else throw err
    }
  }
  const binding = m.schemaContracts.find((d: Dict) => d.id === "contracts")
  for (const key of ["evidenceSet", "canonicalResult"]) {
    const b = m[key + "Contract"]
    gate(
      binding &&
        b.schemaPath === binding.path &&
        b.schemaSha256 === binding.sha256 &&
        b.schemaPointer === "#/$defs/" + key,
      "4b",
      "RESOURCE_BINDING",
    )
  }
  if (unknown) throw new Stop("4b", "UNSUPPORTED_CAPABILITY", true)
  gate(![...schemas.values()].some((s) => s.badConstraint), "4c", "INVALID_SCHEMA")
  const contract = m.canonicalResultContract
  gate(
    schemas.get("constraints")!.accepts(m) &&
      m.profileId === PROFILE &&
      contract.outcomeProjection === "/outcome" &&
      contract.reasonCodeProjection === "/reasonCode",
    "4c",
    "PROFILE_CONSTRAINT",
  )
  if (receipt !== null) {
    gate(m.reasonCodeNamespace.verification.includes(receipt.reasonCode), "4c", "UNKNOWN_REASON")
    gate(schemas.get("contracts")!.accepts(receipt), "4c", "PROFILE_CONSTRAINT")
  }
  return [schemas.get("contracts")!, options]
}
