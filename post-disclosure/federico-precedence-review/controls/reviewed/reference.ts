// Independently structured reduced candidate. Bun runs this file directly.
import { createHash } from "node:crypto";

type Table = Record<string, any>;
const vocabulary = ["VERIFIED", "REFUTED", "UNVERIFIABLE"];
const dialect = "https://json-schema.org/draft/2020-12/schema";
const digest = (data: Uint8Array) => createHash("sha256").update(data).digest("hex");
const bytes = (hex: string) => Buffer.from(hex, "hex");
const object = (value: unknown): value is Table => typeof value === "object" && value !== null && !Array.isArray(value);
const hashString = (value: unknown) => typeof value === "string" && value.length === 64 && !/[^0-9a-f]/.test(value);
const owns = (value: Table, key: string) => Object.hasOwn(value, key);

function decode(hex: string, identity = true): any {
  const data = bytes(hex);
  if (identity && data.subarray(0, 3).equals(bytes("efbbbf"))) throw new SyntaxError("BOM");
  const text = new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(data);
  let offset = 0;
  const skip = () => {
    while (offset < text.length && " \r\n\t".includes(text[offset])) offset++;
  };
  const take = (token: string) => {
    skip();
    if (text[offset] !== token) return false;
    offset++;
    return true;
  };
  const need = (token: string) => {
    if (!take(token)) throw new SyntaxError("missing delimiter");
  };
  const string = () => {
    skip();
    const match = /^"(?:[^"\\\u0000-\u001f]|\\(?:["\\/bfnrt]|u[0-9A-Fa-f]{4}))*"/.exec(text.slice(offset));
    if (!match) throw new SyntaxError("string");
    offset += match[0].length;
    const value: string = JSON.parse(match[0]);
    for (const character of value) {
      const point = character.codePointAt(0)!;
      if (point >= 0xd800 && point <= 0xdfff) throw new SyntaxError("surrogate");
    }
    return value;
  };
  const value = (): any => {
    skip();
    if (text[offset] === '"') return string();
    if (take("{")) {
      const result: Table = Object.create(null);
      if (take("}")) return result;
      do {
        const key = string();
        if (owns(result, key)) throw new SyntaxError("duplicate");
        need(":");
        result[key] = value();
      } while (take(","));
      need("}");
      return result;
    }
    if (take("[")) {
      const result = [];
      if (take("]")) return result;
      do { result.push(value()); } while (take(","));
      need("]");
      return result;
    }
    const scalar = /^(?:true|false|null|-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?)/.exec(text.slice(offset));
    if (!scalar) throw new SyntaxError("value");
    offset += scalar[0].length;
    const result = JSON.parse(scalar[0]);
    if (identity && typeof result === "number") throw new SyntaxError("number");
    return result;
  };
  const result = value();
  skip();
  if (offset !== text.length) throw new SyntaxError("trailing bytes");
  return result;
}

function scalarCompare(a: string, b: string): number {
  const left = Array.from(a, c => c.codePointAt(0)!);
  const right = Array.from(b, c => c.codePointAt(0)!);
  for (let i = 0; i < Math.min(left.length, right.length); i++) {
    if (left[i] !== right[i]) return left[i] - right[i];
  }
  return left.length - right.length;
}

function canonical(value: any): string {
  if (Array.isArray(value)) return "[" + value.map(canonical).join(",") + "]";
  if (object(value)) {
    const keys = Object.keys(value).sort(scalarCompare);
    return "{" + keys.map(k => JSON.stringify(k) + ":" + canonical(value[k])).join(",") + "}";
  }
  return JSON.stringify(value);
}

const identity = (value: any) => digest(Buffer.from(canonical(value)));
const hex = (value: any) => Buffer.from(canonical(value)).toString("hex");
const closed = (value: any, keys: string[]) =>
  object(value) && Object.keys(value).length === keys.length && keys.every(key => owns(value, key));

function decision(input: Table) {
  const trace: string[] = [];
  const output = (status: string, reason: string, result?: Table) => {
    const report: Table = { status, reason, evaluationPerformed: result !== undefined };
    if (result !== undefined) {
      report.verificationOutcome = result.outcome;
      report.verificationReason = result.reasonCode;
    }
    return { trace, report_hex: hex(report), result_hex: result === undefined ? null : hex(result) };
  };
  const reject = (reason: string) => output("GATE_REJECTED", reason);
  const unavailable = (reason: string) => output("CANNOT_RECOMPUTE", reason);

  trace.push("receipt");
  let receipt: Table;
  try { receipt = decode(input.receipt_hex); } catch { return reject("RECEIPT_INVALID"); }
  const commitments = ["claimDigest", "evidenceSetDigest", "resultDigest", "verificationProfileDigest"];
  if (!closed(receipt, [...commitments, "outcome", "reasonCode"]) ||
      !commitments.every(k => hashString(receipt[k])) || !vocabulary.includes(receipt.outcome) ||
      typeof receipt.reasonCode !== "string") return reject("RECEIPT_INVALID");
  if (input.profile_hex === null) return unavailable("PROFILE_UNAVAILABLE");

  trace.push("bootstrap");
  if (input.bootstrap_hex === null || digest(bytes(input.bootstrap_hex)) !== input.trusted_bootstrap)
    return unavailable("BOOTSTRAP_UNAVAILABLE");
  let bootstrap: any;
  try { bootstrap = decode(input.bootstrap_hex, false); } catch { return unavailable("BOOTSTRAP_UNAVAILABLE"); }
  if (bootstrap?.$schema !== dialect || !Array.isArray(bootstrap.required)) return unavailable("BOOTSTRAP_UNAVAILABLE");
  trace.push("profile-shape");
  let profile: Table;
  try { profile = decode(input.profile_hex); } catch { return reject("PROFILE_SCHEMA_INVALID"); }
  if (!closed(profile, bootstrap.required) || !["bootstrap", "constraints", "rule"].every(k => hashString(profile[k])) ||
      typeof profile.evaluator !== "string") return reject("PROFILE_SCHEMA_INVALID");

  trace.push("profile-identity");
  if (identity(profile) !== receipt.verificationProfileDigest) return reject("SELECTED_PROFILE_DIGEST_MISMATCH");
  if (profile.bootstrap !== input.trusted_bootstrap) return reject("BOOTSTRAP_PIN_MISMATCH");
  trace.push("dependency-pins");
  for (const dependency of ["bootstrap", "constraints", "rule"]) {
    const entry = input.dependencies[dependency];
    if (entry == null) return unavailable("DEPENDENCY_UNAVAILABLE");
    if (digest(bytes(entry)) !== profile[dependency]) return unavailable("DEPENDENCY_DIGEST_MISMATCH");
  }
  trace.push("payload-availability");
  const members = input.evidence?.members;
  const enumerated = Array.isArray(members) &&
    members.every(m => object(m) && typeof m.id === "string" && ["PRESENT", "UNAVAILABLE"].includes(m.status));
  if (enumerated && members.some(m => m.status === "PRESENT" && !owns(input.payloads, m.id)))
    return unavailable("PRESENT_PAYLOAD_UNAVAILABLE");

  trace.push("required-capability");
  if (profile.evaluator !== "sha256-equals") return unavailable("UNSUPPORTED_PROFILE");
  let schema: Table;
  try { schema = decode(input.dependencies.constraints, false); } catch { return reject("AUTHENTICATED_SCHEMA_INVALID"); }
  if (object(schema) && typeof schema.$schema === "string" && schema.$schema !== dialect)
    return unavailable("UNSUPPORTED_DIALECT");
  trace.push("profile-constraints");
  if (!closed(schema, ["$schema", "type", "minLength"]) || schema.type !== "string" ||
      !Number.isInteger(schema.minLength) || schema.minLength < 0) return reject("AUTHENTICATED_SCHEMA_INVALID");
  if (Array.from(profile.evaluator).length < schema.minLength) return reject("PROFILE_CONSTRAINTS_INVALID");

  trace.push("original-shape");
  let original: Table;
  try { original = decode(input.original_hex); } catch { return reject("ORIGINAL_SCHEMA_INVALID"); }
  if (!closed(original, ["schema", "evaluation", "outcome", "reasonCode"]) ||
      !closed(original.evaluation, ["evidenceMember", "expectedDigest", "observedDigest", "operation"]) ||
      original.schema !== "rvr.canonical-result.v0" || !vocabulary.includes(original.outcome) ||
      typeof original.reasonCode !== "string") return reject("ORIGINAL_SCHEMA_INVALID");
  trace.push("original-digest");
  if (identity(original) !== receipt.resultDigest) return reject("ORIGINAL_RESULT_DIGEST_MISMATCH");
  trace.push("original-projection");
  if (original.outcome !== receipt.outcome || original.reasonCode !== receipt.reasonCode)
    return reject("ORIGINAL_PROJECTION_MISMATCH");

  trace.push("candidate-closure");
  const claim = input.claim;
  if (!enumerated || !closed(input.evidence, ["members", "schema"]) || input.evidence.schema !== "rvr.evidence-set.v0" ||
      !closed(claim, ["schema", "evidenceMember", "expectedDigest", "operation"]) ||
      claim.operation !== "SHA256_EQUALS" || !hashString(claim.expectedDigest)) return reject("CLOSURE_INVALID");
  const ids = new Set(members.map(m => m.id));
  if (ids.size !== members.length || !ids.has(claim.evidenceMember) || Object.keys(input.payloads).some(id => !ids.has(id)))
    return reject("CLOSURE_INVALID");
  for (const m of members) {
    const payloadHex = input.payloads[m.id];
    if (m.status === "UNAVAILABLE") {
      if (!closed(m, ["id", "status", "mediaType"]) || payloadHex != null) return reject("CLOSURE_INVALID");
      continue;
    }
    if (!closed(m, ["id", "status", "mediaType", "byteLength", "digest"]) ||
        typeof m.byteLength !== "string" || !/^(?:0|[1-9][0-9]*)$/.test(m.byteLength) ||
        /[^0-9]/.test(m.byteLength) || !hashString(m.digest)) return reject("CLOSURE_INVALID");
    if (payloadHex == null) return reject("PAYLOAD_IDENTITY_MISMATCH");
    const data = bytes(payloadHex);
    if (String(data.length) !== m.byteLength || digest(data) !== m.digest) return reject("PAYLOAD_IDENTITY_MISMATCH");
  }
  trace.push("evaluate");
  const selected = input.payloads[claim.evidenceMember];
  const observedDigest = selected == null ? null : digest(bytes(selected));
  const index = observedDigest === null ? 2 : observedDigest === claim.expectedDigest ? 0 : 1;
  const result = {
    evaluation: { evidenceMember: claim.evidenceMember, expectedDigest: claim.expectedDigest, observedDigest, operation: "SHA256_EQUALS" },
    outcome: vocabulary[index], reasonCode: ["rvr.v0.digest_match", "rvr.v0.digest_mismatch", "rvr.v0.required_evidence_unavailable"][index],
    schema: "rvr.canonical-result.v0",
  };
  const sorted = [...members].sort((a, b) => scalarCompare(a.id, b.id));
  const same = identity(claim) === receipt.claimDigest &&
    identity({ members: sorted, schema: input.evidence.schema }) === receipt.evidenceSetDigest &&
    identity(result) === receipt.resultDigest;
  return same ? output("REPRODUCED", "IDENTICAL", result) : output("DIVERGED", "IDENTITY_DIVERGED", result);
}

const inputs: Table[] = JSON.parse(await new Response(Bun.stdin.stream()).text());
console.log(JSON.stringify(Object.fromEntries(inputs.map(input => [input.id, decision(input)]))));
