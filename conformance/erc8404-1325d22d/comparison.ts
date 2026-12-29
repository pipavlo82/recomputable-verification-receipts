/** Both comparison bases must be independently authenticated by the caller. */
import { readFileSync } from "node:fs"
import { fileURLToPath } from "node:url"
import { canon, check, digest, Invalid, obj, parse, sha, text, unb64, type Dict } from "./codec"
import { REASONS, VALID } from "./profilespec"
export const DEFINITION = "4ab71003386571e9cdc5b1cdf2e9010f7fc63b5f6df68c4e6478643e3a5be05d"
const INELIGIBLE = "NOT_COMPARABLE_BY_BYTES"

function basis(raw: Uint8Array, contract: Dict): [string, string] {
  const b = parse(raw)
  check(obj(b, "contextDigest contract version definitionSha256 options"))
  check(
    digest(b.contextDigest) &&
      b.contract === contract.name &&
      b.version === contract.version &&
      b.definitionSha256 === DEFINITION,
  )
  check(obj(b.options) && Object.keys(b.options).every((k) => k === "wire"))
  const rule = contract.options.wire
  const wire = "wire" in b.options ? b.options.wire : rule.default
  check(rule.values.includes(wire))
  return [b.contextDigest, wire]
}
function associated(value: string, obs: Dict): void {
  const raw = unb64(value)
  const result = parse(raw)
  check(canon(result).equals(raw) && sha(raw) === obs.canonicalResultDigest)
  check(
    obj(result, "schema evaluation outcome reasonCode") && result.schema === "rvr.canonical-result.v0",
  )
  const f = result.evaluation
  check(
    obj(f, "operation evidenceMember expectedDigest observedDigest") &&
      f.operation === "SHA256_EQUALS" &&
      text(f.evidenceMember) &&
      digest(f.expectedDigest),
  )
  check(f.observedDigest === null || digest(f.observedDigest))
  const i = f.observedDigest === null ? 2 : Number(f.observedDigest !== f.expectedDigest)
  check(
    result.outcome === VALID[i] &&
      result.reasonCode === REASONS[i] &&
      obs.verificationOutcome === result.outcome &&
      obs.verificationOutcomeScope === "CANDIDATE",
  )
}
export function validate(raw: Uint8Array, wire: string, def: Dict): void {
  const r = parse(raw)
  check(wire === "json" || canon(r).equals(raw))
  check(obj(r) && obj(r.diagnostic, "step reason") && obj(r.observation))
  const { step, reason } = r.diagnostic
  const obs = r.observation
  check(text(step) && Object.hasOwn(def.diagnostics, step) && text(reason))
  const s = obs.originalValidationScope
  check(obj(s, "rawOriginal originalChecks"))
  const tag =
    "admissionDisposition" in obs
      ? "admissionDisposition"
      : "localEvaluatorFailure" in obs
        ? "localEvaluatorFailure"
        : "recomputationStatus"
  const a = obs[tag]
  check(text(a) && Object.hasOwn(def.diagnostics[step], a) && def.diagnostics[step][a].includes(reason))
  check(
    tag ===
      (a === "GATE_REJECTED"
        ? "admissionDisposition"
        : a === "EVALUATION_FAILED"
          ? "localEvaluatorFailure"
          : "recomputationStatus"),
  )
  check(obs.evaluationPerformed === ["7", "8", "9", "10"].includes(step))
  let fields = "evaluationPerformed originalValidationScope " + tag
  let keys = "diagnostic observation"
  if (a === "REPRODUCED" || a === "DIVERGED") {
    fields += " canonicalResultDigest verificationOutcome verificationOutcomeScope"
    keys += " canonicalResultBase64"
  }
  check(obj(obs, fields))
  if ("deliveryAcceptance" in r) {
    keys += " deliveryAcceptance"
    const d = r.deliveryAcceptance
    check(
      ["5", "7", "8", "9", "10"].includes(step) &&
        (obj(d, "evidenceDigest") || obj(d, "evidenceDigest ruleDigest")) &&
        Object.values(d).every(digest),
    )
  }
  check(obj(r, keys))
  if ("canonicalResultBase64" in r) associated(r.canonicalResultBase64, obs)
  const pair = (raw: string, checks: string) => s.rawOriginal === raw && s.originalChecks === checks
  const notReached = pair("NOT_PERFORMED", "NOT_REACHED")
  const supplied = pair("INGRESS_PASSED", "SUPPLIED_VALIDATED")
  if (step === "9") check(pair("NOT_PERFORMED", a === "DIVERGED" ? "NO_MATCHING_WITNESS" : "FAILED"))
  else if (step === "10") check(supplied || pair("NOT_PERFORMED", "MATCHING_WITNESS_VALIDATED"))
  else if (
    ["5", "7", "8"].includes(step) ||
    reason === "DELIVERY_UNAVAILABLE" ||
    reason === "DELIVERY_INVALID"
  )
    check(supplied || notReached)
  else if (step === "4d" && reason !== "ORIGINAL_UNAVAILABLE")
    check(pair(reason === "ORIGINAL_INGRESS_INVALID" ? "INGRESS_REJECTED" : "INGRESS_PASSED", "FAILED"))
  else check(notReached)
}
export function compare(
  left: Uint8Array,
  right: Uint8Array,
  leftBasis: Uint8Array,
  rightBasis: Uint8Array,
): string {
  let contract: Dict, wire: string
  try {
    const definition = readFileSync(fileURLToPath(new URL("./report-contract.json", import.meta.url)))
    check(sha(definition) === DEFINITION)
    contract = parse(definition)
    const a = basis(leftBasis, contract)
    const b = basis(rightBasis, contract)
    check(a[0] === b[0] && a[1] === b[1])
    wire = a[1]
  } catch {
    return INELIGIBLE
  }
  try {
    validate(left, wire, contract)
    validate(right, wire, contract)
  } catch (err) {
    if (!(err instanceof Invalid)) throw err
    return "REPORT_CONTRACT_VIOLATION"
  }
  return Buffer.from(left).equals(right) ? "MATCH" : "DIFFERENT_BYTES"
}
