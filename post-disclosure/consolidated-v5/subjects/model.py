"""Bounded V4 subject. The expected results live separately in vectors.py."""
import json
import sys

from resource_graph import analyze
from wire_py import emit, hexread, locator, minimum_length, parse, pin, sha

GATE, HOLD = 'GATE_REJECTED', 'CANNOT_RECOMPUTE'
SUCCESS = ('REPRODUCED', 'DIVERGED')
DIGESTS = ('claimDigest', 'evidenceSetDigest', 'verificationProfileDigest', 'resultDigest')
OUTCOMES = dict(VERIFIED='rvr.v0.digest_match', REFUTED='rvr.v0.digest_mismatch',
                UNVERIFIABLE='rvr.v0.required_evidence_unavailable')


def shaped(result):
    if not isinstance(result, dict) or set(result) != {'schema', 'evaluation', 'outcome', 'reasonCode'}:
        return False
    evaluation = result['evaluation']
    return (result['schema'] == 'rvr.canonical-result.v0' and isinstance(evaluation, dict)
            and set(evaluation) == {'evidenceMember', 'expectedDigest', 'operation', 'observedDigest'}
            and isinstance(evaluation['evidenceMember'], str) and evaluation['operation'] == 'SHA256_EQUALS'
            and pin(evaluation['expectedDigest']) and (evaluation['observedDigest'] is None or pin(evaluation['observedDigest']))
            and isinstance(result['outcome'], str) and result['outcome'] in OUTCOMES
            and result['reasonCode'] == OUTCOMES[result['outcome']])


def projected(receipt, result):
    return all(receipt[k] == result[k] for k in ('outcome', 'reasonCode'))


class EvaluatorFailure(Exception):
    """Typed fault injection at the profile boundary."""


def evaluate_profile(claim, data, fault):
    if fault == 'evaluator-error':
        raise EvaluatorFailure('injected profile exception')
    if fault == 'result-shape':
        return {}
    observed = None if data is None else sha(data)
    outcome = 'UNVERIFIABLE' if observed is None else ('VERIFIED' if observed == claim['expectedDigest'] else 'REFUTED')
    return dict(schema='rvr.canonical-result.v0', evaluation=dict(claim, observedDigest=observed),
                outcome=outcome, reasonCode=OUTCOMES[outcome])


def evaluate(case):
    trace = []
    raw = 'NOT_PERFORMED'
    checks = 'NOT_REACHED'
    evaluation_performed = False
    resources = []

    def end(disposition, reason, result=None, facts=()):
        diagnostic_reason = reason
        if case['reportOptIn']:
            diagnostic_reason = {
                ('DEPENDENCY_UNAVAILABLE', 'DEPENDENCY_DIGEST_MISMATCH'): 'REPORT_DEPENDENCY_PIN',
                ('ORIGINAL_RAW_DIGEST_MISMATCH', 'EMPTY_ORIGINAL_OBJECT'): 'REPORT_ORIGINAL_SHAPE',
                ('CLOSURE_INVALID', 'PAYLOAD_IDENTITY_MISMATCH'): 'REPORT_PAYLOAD_IDENTITY',
            }.get((reason, next(iter(facts), None)), reason)
        result_bytes = None if result is None else emit(result)
        gate = disposition == GATE
        evaluation_failure = disposition == 'EVALUATION_FAILED'
        semantic = dict(admissionDisposition=GATE if gate else None,
                        recomputationStatus=disposition if disposition in (*SUCCESS, HOLD) else None,
                        verificationOutcome=None if result is None else result['outcome'],
                        verificationOutcomeScope=None if result is None else 'CANDIDATE',
                        evaluationPerformed=evaluation_performed,
                        originalValidationScope=dict(rawOriginal=raw, originalChecks=checks),
                        localEvaluatorFailure=(('EVALUATOR_EXCEPTION' if reason == 'EVALUATOR_EXCEPTION' else
                                                'INVALID_CANDIDATE_RESULT') if evaluation_failure else None),
                        checkpoint=trace[-1],
                        canonicalResultDigest=None if result_bytes is None else sha(result_bytes))
        diagnostics = dict(contract='lab-opt-in-v1' if case['reportOptIn'] else 'lab-default-v1',
                           reason=diagnostic_reason, facts=list(facts))
        v5 = {key: value for key, value in semantic.items() if value is not None and key != 'checkpoint'}
        if evaluation_failure:
            v5['localEvaluatorFailure'] = 'EVALUATION_FAILED'
        report = dict(reason=reason, evaluationPerformed=evaluation_performed, rawOriginal=raw, originalChecks=checks)
        report['status' if disposition in (*SUCCESS, HOLD) else 'disposition'] = disposition
        if disposition == 'DIVERGED':
            report.update(candidateOutcome=result['outcome'], candidateReason=result['reasonCode'])
        return dict(reportHex=emit(dict(semantic=semantic, diagnostics=diagnostics)).hex(),
                    resultHex=None if result_bytes is None else result_bytes.hex(), trace=trace, semantic=semantic,
                    diagnostics=diagnostics, graph=resources, legacyProjectionHex=emit(report).hex(), reportV5=v5,
                    reportV5Hex=emit(v5).hex())

    trace.append('receipt')
    try:
        receipt = parse(hexread(case['receipt']))
    except ValueError:
        return end(GATE, 'RECEIPT_INVALID')
    if (not isinstance(receipt, dict) or set(receipt) != {*DIGESTS, 'outcome', 'reasonCode'}
            or not all(pin(receipt[k]) for k in DIGESTS) or not isinstance(receipt['outcome'], str)
            or receipt['outcome'] not in OUTCOMES
            or not isinstance(receipt['reasonCode'], str)):
        return end(GATE, 'RECEIPT_INVALID')

    trace.append('bootstrap')
    trusted = case['trustedPin']
    bootstrap = hexread(case['bootstrapBytes'])
    if (case['bootstrapSource'] not in ('independent-cache', 'independent-resolver') or not pin(trusted)
            or bootstrap is None or sha(bootstrap) != trusted or not case.get('bootstrapUsable', True)
            or case['manifest'] is None):
        return end(HOLD, 'BOOTSTRAP_UNAVAILABLE')

    trace.append('manifest')
    try:
        manifest = parse(hexread(case['manifest']))
    except ValueError:
        return end(GATE, 'PROFILE_SCHEMA_INVALID')
    if (not isinstance(manifest, dict) or set(manifest) != {'bootstrap', 'dependencies', 'schemaRoles', 'evaluator'}
            or not isinstance(manifest['dependencies'], dict) or not isinstance(manifest['schemaRoles'], list)
            or not isinstance(manifest['evaluator'], str) or not pin(manifest['bootstrap'])
            or manifest['dependencies'].get('bootstrap') != manifest['bootstrap']
            or not all(isinstance(r, str) and r in manifest['dependencies'] for r in manifest['schemaRoles'])
            or 'spec' not in manifest['dependencies'] or not all(pin(d) for d in manifest['dependencies'].values())):
        return end(GATE, 'PROFILE_SCHEMA_INVALID')

    trace.append('profile-identity')
    if sha(emit(manifest)) != receipt['verificationProfileDigest']:
        return end(GATE, 'SELECTED_PROFILE_DIGEST_MISMATCH')
    trace.append('bootstrap-agreement')
    if manifest['bootstrap'] != trusted:
        return end(GATE, 'BOOTSTRAP_PIN_MISMATCH')
    trace.append('dependency-pins')
    deps = {key: hexread(value) for key, value in case['deps'].items()}
    missing = any(deps.get(key) is None for key in manifest['dependencies'])
    wrong = any(deps.get(key) is not None and sha(deps[key]) != expected
                for key, expected in manifest['dependencies'].items())
    if missing:
        return end(HOLD, 'DEPENDENCY_UNAVAILABLE', facts=('DEPENDENCY_DIGEST_MISMATCH',) if wrong else ())
    if wrong:
        return end(HOLD, 'DEPENDENCY_DIGEST_MISMATCH')

    trace.append('descriptors')
    members = case['members']
    payloads = {key: hexread(value) for key, value in case['payloads'].items()}
    if all(locator(d) for d in members) and any(
            d['status'] == 'PRESENT' and payloads.get(d['id']) is None for d in members):
        return end(HOLD, 'PRESENT_PAYLOAD_UNAVAILABLE')

    trace.append('profile-capability')
    if not case['capability'] or manifest['evaluator'] != 'sha256-equals':
        return end(HOLD, 'UNSUPPORTED_PROFILE')
    trace.append('schema-ingress')
    try:
        spec = parse(deps['spec'])
    except ValueError:
        return end(GATE, 'AUTHENTICATED_SCHEMA_INVALID')
    if (not isinstance(spec, dict) or not isinstance(spec.get('dialects'), dict)
            or any(spec.get(k) is not None and not pin(spec[k]) for k in ('rawOriginalDigest','deliveryEvidenceDigest'))):
        return end(GATE, 'AUTHENTICATED_SCHEMA_INVALID')
    configuration = spec.get('graph', {})
    catalog_only = configuration.get('catalogOnly', []) if isinstance(configuration, dict) else []
    if (not isinstance(catalog_only, list) or any(not isinstance(role, str) or role not in manifest['schemaRoles']
            for role in catalog_only) or len(set(catalog_only)) != len(catalog_only)):
        return end(GATE, 'GRAPH_BINDING_INVALID')
    try:
        schemas = {role: parse(deps[role], identity=False) for role in manifest['schemaRoles'] if role not in catalog_only}
    except ValueError:
        return end(GATE, 'AUTHENTICATED_SCHEMA_INVALID')

    trace.append('dialect-bindings')
    invalid, unsupported, assertions, resources = analyze(schemas, spec, manifest['dependencies'])
    if invalid is not None:
        return end(GATE, invalid)
    trace.append('dialect-capabilities')
    if unsupported is not None:
        return end(HOLD, unsupported)
    if not case['exactNumeric']:
        return end(HOLD, 'NUMERIC_CAPABILITY_UNAVAILABLE')

    trace.append('constraints')
    validity = ['ok' if doc is True else 'unsatisfied' if doc is False else
                minimum_length(doc['minLength'], len(manifest['evaluator'])) if isinstance(doc, dict) and 'minLength' in doc else
                'ok' if isinstance(doc, dict) else 'invalid' for doc in assertions]
    if 'invalid' in validity:
        return end(GATE, 'AUTHENTICATED_SCHEMA_INVALID')
    if 'unsatisfied' in validity:
        return end(GATE, 'PROFILE_CONSTRAINTS_INVALID')
    trace.append('receipt-profile')
    if receipt['reasonCode'] not in OUTCOMES.values():
        return end(GATE, 'RECEIPT_PROFILE_INVALID')

    trace.append('original')
    supplied = hexread(case.get('originalHex'))
    raw_required = spec.get('rawOriginalDigest')
    if supplied is None and raw_required is not None:
        return end(HOLD, 'ORIGINAL_REPRESENTATION_REQUIRED')
    if supplied is not None:
        checks = 'FAILED'
        try:
            original = parse(supplied)
        except ValueError:
            raw = 'INGRESS_REJECTED'
            return end(GATE, 'ORIGINAL_SCHEMA_INVALID')
        raw = 'INGRESS_PASSED'
        if raw_required is not None and sha(supplied) != raw_required:
            return end(GATE, 'ORIGINAL_RAW_DIGEST_MISMATCH',
                       facts=('EMPTY_ORIGINAL_OBJECT',) if original == {} else ())
        if not shaped(original):
            return end(GATE, 'ORIGINAL_SCHEMA_INVALID')
        if sha(emit(original)) != receipt['resultDigest']:
            return end(GATE, 'ORIGINAL_RESULT_DIGEST_MISMATCH')
        if not projected(receipt, original):
            return end(GATE, 'ORIGINAL_PROJECTION_MISMATCH')
        checks = 'SUPPLIED_VALIDATED'

    delivery_pin = spec.get('deliveryEvidenceDigest')
    if delivery_pin is not None:
        delivery = hexread(case.get('deliveryEvidenceHex'))
        if delivery is None:
            return end(HOLD, 'ORIGINAL_DELIVERY_EVIDENCE_REQUIRED')
        if sha(delivery) != delivery_pin:
            return end(GATE, 'ORIGINAL_DELIVERY_EVIDENCE_INVALID')

    trace.append('candidate-closure')
    wrong_payload = any(locator(d) and d['status'] == 'PRESENT' and payloads.get(d['id']) is not None
                        and isinstance(d.get('byteLength'), str) and pin(d.get('digest'))
                        and (str(len(payloads[d['id']])) != d['byteLength'] or sha(payloads[d['id']]) != d['digest'])
                        for d in members)
    closure_facts = ('PAYLOAD_IDENTITY_MISMATCH',) if wrong_payload else ()
    if not all(locator(d) for d in members) or len({d['id'] for d in members}) != len(members):
        return end(GATE, 'CLOSURE_INVALID', facts=closure_facts)
    claim = case['claim']
    present_ids = {d['id'] for d in members if d['status'] == 'PRESENT'}
    if (not any(d['id'] == claim['evidenceMember'] for d in members) or set(payloads) != present_ids
            or any(set(d) != ({'id', 'status', 'byteLength', 'digest'} if d['status'] == 'PRESENT' else {'id','status'})
                   for d in members)):
        return end(GATE, 'CLOSURE_INVALID', facts=closure_facts)
    for descriptor in members:
        if descriptor['status'] == 'PRESENT':
            data = payloads[descriptor['id']]
            if str(len(data)) != descriptor['byteLength'] or sha(data) != descriptor['digest']:
                return end(GATE, 'PAYLOAD_IDENTITY_MISMATCH')

    trace.append('evaluate')
    evaluation_performed = True
    try:
        candidate = evaluate_profile(claim, payloads.get(claim['evidenceMember']), case['fault'])
    except EvaluatorFailure:
        return end('EVALUATION_FAILED', 'EVALUATOR_EXCEPTION')
    trace.append('candidate-result')
    candidate_bytes = emit(candidate)
    if not shaped(parse(candidate_bytes)):
        return end('EVALUATION_FAILED', 'CANDIDATE_RESULT_INVALID')
    trace.append('result-comparison')
    match = sha(candidate_bytes) == receipt['resultDigest']
    if supplied is None and not match:
        checks = 'NO_MATCHING_WITNESS'
        return end('DIVERGED', 'RESULT_DIGEST_DIVERGED_ORIGINAL_UNVALIDATED', candidate)
    if supplied is None:
        trace.append('reconstructed-checks')
        witness = parse(candidate_bytes)
        if not shaped(witness) or not projected(receipt, witness):
            checks = 'FAILED'
            return end(GATE, 'ORIGINAL_PROJECTION_MISMATCH')
        checks = 'MATCHING_WITNESS_VALIDATED'

    trace.append('final-identities')
    if match and sha(emit(claim)) == receipt['claimDigest'] and sha(emit(members)) == receipt['evidenceSetDigest']:
        return end('REPRODUCED', 'IDENTICAL', candidate)
    return end('DIVERGED', 'IDENTITY_DIVERGED', candidate)


if __name__ == '__main__':
    print(json.dumps([evaluate(row) for row in json.load(sys.stdin)], separators=(',', ':')))
