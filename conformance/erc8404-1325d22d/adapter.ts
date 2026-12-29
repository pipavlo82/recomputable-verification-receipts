/** Offline SHA256_EQUALS, ERC-8404 revision 1325d22d. Bun runs this source directly. */
import { readFileSync } from "node:fs"
import { resolve } from "node:path"
import { fileURLToPath } from "node:url"
import {
  b64,
  canon,
  check,
  identity,
  Invalid,
  obj,
  parse,
  sha,
  text,
  unb64,
  scalars,
  type Dict,
} from "./codec"
import {
  activate,
  admit,
  gate,
  loadProfile,
  Package,
  REASONS,
  Stop,
  TRUSTED,
  VALID,
} from "./profilespec"
import type { Schema } from "./schema"

const transport = new Set(["receipt", "receiptBase64", "candidate", "originalBase64", "deliveryBase64"])
function receiptFrom(request: Dict): Dict {
  gate(obj(request) && "receipt" in request !== "receiptBase64" in request, "1", "RECEIPT_SHAPE")
  if ("receipt" in request) return request.receipt
  try {
    return parse(unb64(request.receiptBase64))
  } catch (e) {
    if (!(e instanceof Invalid)) throw e
    throw new Stop("1", "RECEIPT_SHAPE")
  }
}
function entries(c: Dict): Dict[] {
  if (!obj(c)) return []
  if (Array.isArray(c.payloads)) return c.payloads
  if (obj(c.payloadsBase64))
    return Object.entries(c.payloadsBase64).map(([id, base64]) => ({ id, base64 }))
  return []
}
function availability(c: Dict): void {
  const list = c?.evidenceSet?.members
  if (!Array.isArray(list)) return
  const needed = new Set<string>()
  for (const d of list) {
    if (!obj(d) || !text(d.id) || (d.status !== "PRESENT" && d.status !== "UNAVAILABLE")) return
    if (d.status === "PRESENT") needed.add(d.id)
  }
  for (const p of entries(c)) {
    if (!obj(p) || !needed.has(p.id)) continue
    try {
      unb64(p.base64)
      needed.delete(p.id)
    } catch (e) {
      if (!(e instanceof Invalid)) throw e
    }
  }
  if (needed.size) throw new Stop("3", "PRESENT_PAYLOAD_UNAVAILABLE", true)
}
type Bytes = Map<string, Buffer>
function close(c: Dict, contract: Schema, snapshot: Dict | null): [Dict, Dict, Bytes] {
  check(obj(c, "claim evidenceSet payloads") || obj(c, "claim evidenceSet payloadsBase64"))
  check(Array.isArray(c.payloads) || obj(c.payloadsBase64))
  check(
    contract.accepts(c.claim, "#/$defs/claim") && contract.accepts(c.evidenceSet, "#/$defs/evidenceSet"),
  )
  const list: Dict[] = [...c.evidenceSet.members].sort((a, b) => scalars(a.id, b.id))
  const ids = new Set(list.map((d) => d.id))
  check(ids.size === list.length && ids.has(c.claim.evidenceMember))
  const data: Bytes = new Map()
  for (const p of entries(c)) {
    check(obj(p, "id base64") && text(p.id) && ids.has(p.id) && !data.has(p.id))
    data.set(p.id, unb64(p.base64))
  }
  for (const d of list) {
    const b = data.get(d.id)
    if (d.status === "UNAVAILABLE") check(b === undefined)
    else check(b !== undefined && String(b.length) === d.byteLength && sha(b) === d.digest)
  }
  if (snapshot?.source === "member") {
    const value = data.get(snapshot.id)
    check(value && sha(value) === snapshot.sha256)
  }
  return [c.claim, { schema: c.evidenceSet.schema, members: list }, data]
}
function meaning(expected: string, observed: string | null): number {
  if (observed === null) return 2
  return expected === observed ? 0 : 1
}
function validResult(schema: Schema, result: Dict): boolean {
  if (!schema.accepts(result, "#/$defs/canonicalResult")) return false
  const { expectedDigest, observedDigest } = result.evaluation
  const idx = meaning(expectedDigest, observedDigest)
  return result.outcome === VALID[idx] && result.reasonCode === REASONS[idx]
}
const projections = (h: Dict, r: Dict) => h.outcome === r.outcome && h.reasonCode === r.reasonCode
function supplied(req: Dict, h: Dict, schema: Schema, cfg: Dict, scope: Dict): Dict | undefined {
  let raw: Buffer | undefined
  if ("originalBase64" in req) {
    scope.originalChecks = "FAILED"
    let original
    try {
      raw = unb64(req.originalBase64)
      original = parse(raw)
    } catch (err) {
      if (!(err instanceof Invalid)) throw err
      scope.rawOriginal = "INGRESS_REJECTED"
      throw new Stop("4d", "ORIGINAL_INGRESS_INVALID")
    }
    scope.rawOriginal = "INGRESS_PASSED"
    gate(cfg.raw === null || cfg.raw === sha(raw), "4d", "RAW_ORIGINAL_MISMATCH")
    gate(validResult(schema, original), "4d", "ORIGINAL_RESULT_INVALID")
    gate(identity(original) === h.resultDigest, "4d", "ORIGINAL_RESULT_DIGEST_MISMATCH")
    gate(projections(h, original), "4d", "ORIGINAL_PROJECTION_MISMATCH")
    scope.originalChecks = "SUPPLIED_VALIDATED"
  } else if (cfg.needRaw) throw new Stop("4d", "ORIGINAL_UNAVAILABLE", true)
  if (cfg.evidence === null) return
  if (!("deliveryBase64" in req)) throw new Stop("4d", "DELIVERY_UNAVAILABLE", true)
  try {
    const bytes = unb64(req.deliveryBase64)
    check(sha(bytes) === cfg.evidence)
    const evidence = parse(bytes)
    const keys = "authority statement resultDigest" + (cfg.consumes ? " rawSha256" : "")
    check(
      obj(evidence, keys) &&
        evidence.authority === "fixture-issuer" &&
        evidence.statement === "received" &&
        evidence.resultDigest === h.resultDigest,
    )
    if (cfg.consumes) check(raw && evidence.rawSha256 === sha(raw))
    const binding: Dict = { evidenceDigest: sha(bytes) }
    if (cfg.rule !== null) binding.ruleDigest = cfg.rule
    return binding
  } catch (err) {
    if (!(err instanceof Invalid)) throw err
    throw new Stop("4d", "DELIVERY_INVALID")
  }
}
export class InvocationFailure extends Error {}
export class Runner {
  evaluate(claim: Dict, data: Bytes): Dict {
    const { evidenceMember, expectedDigest, operation } = claim
    const bytes = data.get(evidenceMember)
    const observedDigest = bytes === undefined ? null : sha(bytes)
    const slot = meaning(expectedDigest, observedDigest)
    return {
      schema: "rvr.canonical-result.v0",
      outcome: VALID[slot],
      reasonCode: REASONS[slot],
      evaluation: { operation, evidenceMember, expectedDigest, observedDigest },
    }
  }
  verify(req: Dict, pkg: Package, trusted = TRUSTED): Dict {
    const scope = { rawOriginal: "NOT_PERFORMED", originalChecks: "NOT_REACHED" }
    const obs: Dict = { evaluationPerformed: false, originalValidationScope: scope }
    const report: Dict = { observation: obs }
    const finish = (step: string, reason: string) => ({ ...report, diagnostic: { step, reason } })
    try {
      const h = receiptFrom(req)
      const [profile, pins] = admit(h, pkg)
      availability(req.candidate)
      const [schema, cfg] = activate(h, profile, pins, trusted)
      const acceptance = supplied(req, h, schema, cfg, scope)
      if (acceptance) report.deliveryAcceptance = acceptance
      let claim: Dict, descriptor: Dict, data: Bytes
      try {
        check(Object.keys(req).every((key) => transport.has(key)))
        ;[claim, descriptor, data] = close(req.candidate, schema, cfg.snapshot)
      } catch (err) {
        if (!(err instanceof Invalid)) throw err
        throw new Stop("5", "CLOSURE_INVALID")
      }
      const claimID = identity(claim)
      const evidenceID = identity(descriptor)
      obs.evaluationPerformed = true
      let result: Dict
      try {
        result = this.evaluate(claim, data)
      } catch (err) {
        if (!(err instanceof InvocationFailure)) throw err
        obs.localEvaluatorFailure = "EVALUATION_FAILED"
        return finish("7", "INVOCATION_FAILED")
      }
      let bytes
      try {
        check(validResult(schema, result))
        bytes = canon(result)
      } catch (err) {
        if (!(err instanceof Invalid)) throw err
        obs.localEvaluatorFailure = "EVALUATION_FAILED"
        return finish("8", "INVALID_CANDIDATE_RESULT")
      }
      const current = sha(bytes)
      const match = current === h.resultDigest
      if (!("originalBase64" in req)) {
        if (!match) scope.originalChecks = "NO_MATCHING_WITNESS"
        else {
          scope.originalChecks = "FAILED"
          gate(projections(h, result), "9", "ORIGINAL_PROJECTION_MISMATCH")
          scope.originalChecks = "MATCHING_WITNESS_VALIDATED"
        }
      }
      const same =
        match &&
        claimID === h.claimDigest &&
        evidenceID === h.evidenceSetDigest &&
        identity(profile) === h.verificationProfileDigest
      obs.recomputationStatus = same ? "REPRODUCED" : "DIVERGED"
      obs.verificationOutcome = result.outcome
      obs.verificationOutcomeScope = "CANDIDATE"
      obs.canonicalResultDigest = current
      report.canonicalResultBase64 = b64(bytes)
      return scope.originalChecks === "NO_MATCHING_WITNESS"
        ? finish("9", "RESULT_DIGEST_DIVERGED_ORIGINAL_UNVALIDATED")
        : finish("10", same ? "IDENTICAL" : "IDENTITY_DIVERGED")
    } catch (err) {
      if (!(err instanceof Stop)) throw err
      if (err.hold) obs.recomputationStatus = "CANNOT_RECOMPUTE"
      else obs.admissionDisposition = "GATE_REJECTED"
      return finish(err.step, err.reason)
    }
  }
}
export function verify(raw: Uint8Array, root: string): Buffer {
  return canon(new Runner().verify(parse(raw, true), new Package(root)))
}
export function issue(raw: Uint8Array, root: string): Buffer {
  const candidate = parse(raw)
  const [m, pins] = loadProfile(TRUSTED, new Package(root))
  availability(candidate)
  const [schema, cfg] = activate(null, m, pins, TRUSTED)
  check(!cfg.needRaw && cfg.evidence === null)
  const [claim, evidence, payloads] = close(candidate, schema, cfg.snapshot)
  const result = new Runner().evaluate(claim, payloads)
  check(validResult(schema, result))
  const receipt = {
    claimDigest: identity(claim),
    evidenceSetDigest: identity(evidence),
    verificationProfileDigest: TRUSTED,
    outcome: result.outcome,
    reasonCode: result.reasonCode,
    resultDigest: identity(result),
  }
  check(schema.accepts(receipt))
  return canon({ candidate, receipt, originalBase64: b64(canon(result)) })
}
function main(args: string[]): void {
  if (args.length === 1 && args[0] === "--check") {
    const local = (s: string) => fileURLToPath(new URL(s, import.meta.url))
    for (const name of ["alpha", "missing", "late"]) {
      const base = "./examples/" + name
      const actual = verify(readFileSync(local(base + ".json")), local("./package"))
      const expected = readFileSync(local(base + ".expected.json"))
      check(expected.equals(Buffer.concat([actual, Buffer.from("\n")])))
    }
    console.log("OK 3/3  " + TRUSTED)
    return
  }
  const start = args[0] === "--package" ? 2 : 0
  const operation = args[start]
  if (
    args.length !== 4 ||
    args[2 - start] !== "--package" ||
    !["--verify", "--issue"].includes(operation)
  )
    throw new Invalid("usage: --check | (--verify | --issue) file-or-dash --package directory")
  const file = args[start + 1]
  const raw = readFileSync(file === "-" ? 0 : file)
  process.stdout.write((operation === "--issue" ? issue : verify)(raw, args[3 - start]))
}
if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try {
    main(process.argv.slice(2))
  } catch (err) {
    console.error(
      err instanceof Stop
        ? "Cannot issue at step " + err.step + " (" + err.reason + ")"
        : err instanceof Invalid && err.message.startsWith("usage:")
          ? err.message
          : "Incomplete run. Check framing, resources and local files.",
    )
    process.exitCode = 1
  }
}
