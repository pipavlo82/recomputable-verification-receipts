import { decode, canonical, digest, bytes, object, hashString, owns, isNumberToken } from './schema_json.ts';
import { graphAnalysis } from './resource_graph.ts';

type Row = Record<string, any>;
const digestFields = ['claimDigest', 'evidenceSetDigest', 'verificationProfileDigest', 'resultDigest'];
const reasons: Record<string, string> = {
  VERIFIED: 'rvr.v0.digest_match', REFUTED: 'rvr.v0.digest_mismatch',
  UNVERIFIABLE: 'rvr.v0.required_evidence_unavailable',
};
const encoded = (value: any) => Buffer.from(canonical(value));
const identity = (value: any) => digest(encoded(value));
const keys = (value: Row, expected: string) => Object.keys(value).sort().join(' ') === expected;
const string = (item: unknown): item is string => typeof item === 'string';

function minLength(token: any, limit: number): 'invalid' | 'unsatisfied' | 'ok' {
  if (!isNumberToken(token)) return 'invalid';
  const match = /^(-?)([0-9]+)(?:\.([0-9]+))?(?:[eE]([+-]?[0-9]+))?$/.exec(token.lexeme);
  if (!match) return 'invalid';
  const fraction = match[3] ?? '';
  const digits = (match[2] + fraction).replace(/^0+/, '');
  if (digits.length === 0) return 'ok';
  if (match[1]) return 'invalid';
  const scale = BigInt(match[4] ?? 0) - BigInt(fraction.length);
  if (scale < 0n) {
    const trailingZeroes = digits.length - digits.replace(/0+$/, '').length;
    if (-scale > BigInt(trailingZeroes)) return 'invalid';
    return BigInt(digits.slice(0, digits.length + Number(scale))) > BigInt(limit) ? 'unsatisfied' : 'ok';
  }
  if (scale > BigInt(String(limit).length)) return 'unsatisfied';
  return BigInt(digits) * 10n ** scale > BigInt(limit) ? 'unsatisfied' : 'ok';
}

function locator(item: unknown): item is Row {
  return object(item) && string(item.id) && item.id.length > 0 && ['PRESENT', 'UNAVAILABLE'].includes(item.status);
}

function validResult(item: unknown): item is Row {
  if (!object(item) || !keys(item, 'evaluation outcome reasonCode schema') || item.schema !== 'rvr.canonical-result.v0')
    return false;
  const ev = item.evaluation;
  return string(item.outcome) && owns(reasons, item.outcome) && reasons[item.outcome] === item.reasonCode && object(ev) &&
    keys(ev, 'evidenceMember expectedDigest observedDigest operation') && string(ev.evidenceMember) &&
    ev.operation === 'SHA256_EQUALS' && hashString(ev.expectedDigest) && (ev.observedDigest === null || hashString(ev.observedDigest));
}

const projectionsAgree = (r: Row, value: Row) => r.outcome === value.outcome && r.reasonCode === value.reasonCode;

class EvaluatorFailure extends Error {}

function evaluateProfile(claim: Row, payload: string | undefined, fault: string | null): Row {
  if (fault === 'evaluator-error') throw new EvaluatorFailure('injected profile exception');
  if (fault === 'result-shape') return {};
  const observedDigest = payload == null ? null : digest(bytes(payload));
  const outcome = observedDigest === null ? 'UNVERIFIABLE' : observedDigest === claim.expectedDigest ? 'VERIFIED' : 'REFUTED';
  return {schema: 'rvr.canonical-result.v0', evaluation: {...claim, observedDigest}, outcome, reasonCode: reasons[outcome]};
}

function verify(input: Row) {
  const trace: string[] = [];
  let ingress = 'NOT_PERFORMED', original = 'NOT_REACHED', invoked = false;
  let resources: [string,string][] = [];
  function finish(kind: string, reason: string, value?: Row, facts: string[] = []) {
    const field = ['CANNOT_RECOMPUTE', 'DIVERGED', 'REPRODUCED'].includes(kind) ? 'status' : 'disposition';
    const report: Row = { [field]: kind, reason, evaluationPerformed: invoked, rawOriginal: ingress, originalChecks: original };
    if (kind === 'DIVERGED' && value) Object.assign(report, {candidateOutcome: value.outcome, candidateReason: value.reasonCode});
    const result = value ? encoded(value) : null;
    const semantic = {
      admissionDisposition: kind === 'GATE_REJECTED' ? kind : null,
      recomputationStatus: field === 'status' ? kind : null,
      verificationOutcome: value?.outcome ?? null, verificationOutcomeScope: value ? 'CANDIDATE' : null,
      evaluationPerformed: invoked, originalValidationScope: {rawOriginal: ingress, originalChecks: original},
      localEvaluatorFailure: kind === 'EVALUATION_FAILED' ?
        (reason === 'EVALUATOR_EXCEPTION' ? 'EVALUATOR_EXCEPTION' : 'INVALID_CANDIDATE_RESULT') : null,
      checkpoint: trace.at(-1), canonicalResultDigest: result === null ? null : digest(result),
    };
    let diagnosticReason = reason;
    if (input.reportOptIn) {
      const selectors: Record<string,string> = {
        'DEPENDENCY_UNAVAILABLE:DEPENDENCY_DIGEST_MISMATCH': 'REPORT_DEPENDENCY_PIN',
        'ORIGINAL_RAW_DIGEST_MISMATCH:EMPTY_ORIGINAL_OBJECT': 'REPORT_ORIGINAL_SHAPE',
        'CLOSURE_INVALID:PAYLOAD_IDENTITY_MISMATCH': 'REPORT_PAYLOAD_IDENTITY',
      };
      diagnosticReason = selectors[reason + ':' + facts[0]] ?? reason;
    }
    const diagnostics = {contract: input.reportOptIn ? 'lab-opt-in-v1' : 'lab-default-v1', reason: diagnosticReason, facts};
    const {checkpoint: _checkpoint, ...candidateFields} = semantic;
    const reportV5 = Object.fromEntries(Object.entries(candidateFields).filter(([,v]) => v !== null));
    if (kind === 'EVALUATION_FAILED') reportV5.localEvaluatorFailure = 'EVALUATION_FAILED';
    return { reportHex: encoded({semantic, diagnostics}).toString('hex'), resultHex: result?.toString('hex') ?? null, trace,
      semantic, diagnostics, graph: resources, legacyProjectionHex: encoded(report).toString('hex'),
      reportV5, reportV5Hex: encoded(reportV5).toString('hex') };
  }
  const gate = (reason: string, facts?: string[]) => finish('GATE_REJECTED', reason, undefined, facts);
  const hold = (reason: string, facts?: string[]) => finish('CANNOT_RECOMPUTE', reason, undefined, facts);

  trace.push('receipt');
  let receipt, manifest;
  try { receipt = decode(input.receipt); }
  catch { return gate('RECEIPT_INVALID'); }
  if (!object(receipt) || !keys(receipt, 'claimDigest evidenceSetDigest outcome reasonCode resultDigest verificationProfileDigest') ||
      !digestFields.every(key => hashString(receipt[key])) || !string(receipt.outcome) || !owns(reasons, receipt.outcome) ||
      !string(receipt.reasonCode)) return gate('RECEIPT_INVALID');

  trace.push('bootstrap');
  if (!['independent-cache', 'independent-resolver'].includes(input.bootstrapSource) || !hashString(input.trustedPin) ||
      input.bootstrapBytes == null || digest(bytes(input.bootstrapBytes)) !== input.trustedPin || input.bootstrapUsable === false ||
      input.manifest == null) return hold('BOOTSTRAP_UNAVAILABLE');

  trace.push('manifest');
  try { manifest = decode(input.manifest); }
  catch { return gate('PROFILE_SCHEMA_INVALID'); }
  if (!object(manifest) || !keys(manifest, 'bootstrap dependencies evaluator schemaRoles') || !object(manifest.dependencies) ||
      !Array.isArray(manifest.schemaRoles) || !string(manifest.evaluator) || !hashString(manifest.bootstrap) ||
      manifest.dependencies.bootstrap !== manifest.bootstrap || !owns(manifest.dependencies, 'spec') ||
      !manifest.schemaRoles.every((name: unknown) => string(name) && owns(manifest.dependencies, name)) ||
      !Object.values(manifest.dependencies).every(hashString)) return gate('PROFILE_SCHEMA_INVALID');
  trace.push('profile-identity');
  if (identity(manifest) !== receipt.verificationProfileDigest) return gate('SELECTED_PROFILE_DIGEST_MISMATCH');
  trace.push('bootstrap-agreement');
  if (manifest.bootstrap !== input.trustedPin) return gate('BOOTSTRAP_PIN_MISMATCH');
  trace.push('dependency-pins');
  const unresolved: Set<string> = new Set();
  for (const [name, expected] of Object.entries(manifest.dependencies)) {
    const hex = input.deps[name];
    if (hex == null) unresolved.add('DEPENDENCY_UNAVAILABLE');
    else if (digest(bytes(hex)) !== expected) unresolved.add('DEPENDENCY_DIGEST_MISMATCH');
  }
  if (unresolved.has('DEPENDENCY_UNAVAILABLE'))
    return hold('DEPENDENCY_UNAVAILABLE', unresolved.has('DEPENDENCY_DIGEST_MISMATCH') ? ['DEPENDENCY_DIGEST_MISMATCH'] : []);
  if (unresolved.has('DEPENDENCY_DIGEST_MISMATCH')) return hold('DEPENDENCY_DIGEST_MISMATCH');

  trace.push('descriptors');
  const members: Row[] = input.members;
  if (members.every(locator) && members.some(d => d.status === 'PRESENT' && input.payloads[d.id] == null))
    return hold('PRESENT_PAYLOAD_UNAVAILABLE');
  trace.push('profile-capability');
  if (manifest.evaluator !== 'sha256-equals' || !input.capability) return hold('UNSUPPORTED_PROFILE');

  trace.push('schema-ingress');
  let schemas: [string, any][], spec;
  try {
    spec = decode(input.deps.spec);
  } catch { return gate('AUTHENTICATED_SCHEMA_INVALID'); }
  if (!object(spec) || !object(spec.dialects) || ['rawOriginalDigest','deliveryEvidenceDigest'].some(k => spec[k] != null && !hashString(spec[k])))
    return gate('AUTHENTICATED_SCHEMA_INVALID');
  const catalogOnly = object(spec.graph) && owns(spec.graph, 'catalogOnly') ? spec.graph.catalogOnly : [];
  if (!Array.isArray(catalogOnly) || catalogOnly.some(role => !string(role) || !manifest.schemaRoles.includes(role)) ||
      new Set(catalogOnly).size !== catalogOnly.length) return gate('GRAPH_BINDING_INVALID');
  try {
    const excluded = new Set(catalogOnly);
    schemas = manifest.schemaRoles.filter((role: string) => !excluded.has(role))
      .map((role: string) => [role, decode(input.deps[role], false)]);
  } catch { return gate('AUTHENTICATED_SCHEMA_INVALID'); }

  trace.push('dialect-bindings');
  const resolved = graphAnalysis(schemas, spec, manifest.dependencies);
  resources = resolved.resources;
  if (resolved.invalid) return gate(resolved.invalid);
  trace.push('dialect-capabilities');
  if (resolved.unsupported) return hold(resolved.unsupported);
  if (!input.exactNumeric) return hold('NUMERIC_CAPABILITY_UNAVAILABLE');

  trace.push('constraints');
  const validity = resolved.assertions.map(doc => doc === true ? 'ok' : doc === false ? 'unsatisfied' :
    !object(doc) ? 'invalid' : owns(doc, 'minLength') ? minLength(doc.minLength, manifest.evaluator.length) : 'ok');
  if (validity.includes('invalid')) return gate('AUTHENTICATED_SCHEMA_INVALID');
  if (validity.includes('unsatisfied')) return gate('PROFILE_CONSTRAINTS_INVALID');
  trace.push('receipt-profile');
  if (!Object.values(reasons).includes(receipt.reasonCode)) return gate('RECEIPT_PROFILE_INVALID');

  trace.push('original');
  const provided = input.originalHex != null;
  if (!provided && spec.rawOriginalDigest != null) return hold('ORIGINAL_REPRESENTATION_REQUIRED');
  if (provided) {
    original = 'FAILED';
    let value;
    try { value = decode(input.originalHex); }
    catch { ingress = 'INGRESS_REJECTED'; return gate('ORIGINAL_SCHEMA_INVALID'); }
    ingress = 'INGRESS_PASSED';
    if (spec.rawOriginalDigest != null && digest(bytes(input.originalHex)) !== spec.rawOriginalDigest)
      return gate('ORIGINAL_RAW_DIGEST_MISMATCH', object(value) && Object.keys(value).length === 0 ? ['EMPTY_ORIGINAL_OBJECT'] : []);
    if (!validResult(value)) return gate('ORIGINAL_SCHEMA_INVALID');
    if (identity(value) !== receipt.resultDigest) return gate('ORIGINAL_RESULT_DIGEST_MISMATCH');
    if (!projectionsAgree(receipt, value)) return gate('ORIGINAL_PROJECTION_MISMATCH');
    original = 'SUPPLIED_VALIDATED';
  }
  if (spec.deliveryEvidenceDigest != null) {
    if (input.deliveryEvidenceHex == null) return hold('ORIGINAL_DELIVERY_EVIDENCE_REQUIRED');
    if (digest(bytes(input.deliveryEvidenceHex)) !== spec.deliveryEvidenceDigest) return gate('ORIGINAL_DELIVERY_EVIDENCE_INVALID');
  }

  trace.push('candidate-closure');
  const claim = input.claim;
  const wrongPayload = members.some(d => {
    if (!locator(d) || d.status !== 'PRESENT' || !owns(input.payloads, d.id) || input.payloads[d.id] == null ||
        !string(d.byteLength) || !hashString(d.digest)) return false;
    const data = bytes(input.payloads[d.id]);
    return String(data.length) !== d.byteLength || digest(data) !== d.digest;
  });
  const closureFacts = wrongPayload ? ['PAYLOAD_IDENTITY_MISMATCH'] : [];
  if (!members.every(locator) || new Set(members.map(d => d.id)).size !== members.length ||
      !members.some(d => d.id === claim.evidenceMember)) return gate('CLOSURE_INVALID', closureFacts);
  const committed = members.filter(d => d.status === 'PRESENT');
  if (committed.length !== Object.keys(input.payloads).length ||
      !members.every(d => keys(d, d.status === 'PRESENT' ? 'byteLength digest id status' : 'id status')))
    return gate('CLOSURE_INVALID', closureFacts);
  for (const d of committed) {
    if (!owns(input.payloads, d.id)) return gate('CLOSURE_INVALID', closureFacts);
    const data = bytes(input.payloads[d.id]);
    if (String(data.length) !== d.byteLength || digest(data) !== d.digest) return gate('PAYLOAD_IDENTITY_MISMATCH');
  }

  trace.push('evaluate');
  invoked = true;
  let computed: Row;
  try {
    computed = evaluateProfile(claim, input.payloads[claim.evidenceMember], input.fault);
  } catch (error) {
    if (error instanceof EvaluatorFailure) return finish('EVALUATION_FAILED', 'EVALUATOR_EXCEPTION');
    throw error;
  }
  trace.push('candidate-result');
  const canonicalResult = encoded(computed);
  const resultHex = canonicalResult.toString('hex');
  if (!validResult(decode(resultHex))) return finish('EVALUATION_FAILED', 'CANDIDATE_RESULT_INVALID');
  trace.push('result-comparison');
  const matches = digest(canonicalResult) === receipt.resultDigest;
  if (!provided) {
    if (!matches) {
      original = 'NO_MATCHING_WITNESS';
      return finish('DIVERGED', 'RESULT_DIGEST_DIVERGED_ORIGINAL_UNVALIDATED', computed);
    }
    trace.push('reconstructed-checks');
    const witness = decode(resultHex);
    if (!validResult(witness) || !projectionsAgree(receipt, witness)) {
      original = 'FAILED';
      return gate('ORIGINAL_PROJECTION_MISMATCH');
    }
    original = 'MATCHING_WITNESS_VALIDATED';
  }

  trace.push('final-identities');
  return matches && identity(claim) === receipt.claimDigest && identity(members) === receipt.evidenceSetDigest
    ? finish('REPRODUCED', 'IDENTICAL', computed) : finish('DIVERGED', 'IDENTITY_DIVERGED', computed);
}

const inputs = JSON.parse(await Bun.stdin.text());
console.log(JSON.stringify(inputs.map(verify)));
