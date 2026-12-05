"""Independently specify the bounded counterexamples and their expected observations."""
from copy import deepcopy
from hashlib import sha256
import json

D = 'https://json-schema.org/draft/2020-12/schema'
E = 'urn:rvr:lab:constraints-v1'
U = 'urn:rvr:lab:unknown'
A, B = ('https://example.invalid/' + segment + '/root' for segment in ('a', 'b'))
C = 'https://example.invalid/a/child'
ALIAS = 'https://example.invalid/alias'
ZERO = '0' * 64


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf8')


def digest(content):
    return sha256(content).hexdigest()


def decode(value):
    return json.loads(bytes.fromhex(value))


def result(payload):
    """Direct oracle for the small pinned SHA256_EQUALS profile in this suite."""
    expected = digest(b'abc')
    hashed = None if payload is None else digest(payload)
    outcome, reason = {
        'none': ('UNVERIFIABLE', 'required_evidence_unavailable'),
        'match': ('VERIFIED', 'digest_match'),
        'different': ('REFUTED', 'digest_mismatch'),
    }['none' if hashed is None else 'match' if hashed == expected else 'different']
    return {'evaluation': {'evidenceMember': 'artifact', 'expectedDigest': expected, 'observedDigest': hashed,
                           'operation': 'SHA256_EQUALS'},
            'outcome': outcome, 'reasonCode': 'rvr.v0.' + reason, 'schema': 'rvr.canonical-result.v0'}


def expectation(kind, stage, reason, *, invoked=False, raw='NOT_PERFORMED', checks='NOT_REACHED',
                candidate=None, facts=(), opted=None, resources=()):
    data = None if candidate is None else encoded(candidate)
    semantic = {
        'admissionDisposition': 'GATE_REJECTED' if kind == 'gate' else None,
        'recomputationStatus': {'ok': 'REPRODUCED', 'hold': 'CANNOT_RECOMPUTE', 'diverge': 'DIVERGED'}.get(kind),
        'verificationOutcome': candidate['outcome'] if candidate is not None else None,
        'verificationOutcomeScope': 'CANDIDATE' if candidate is not None else None,
        'evaluationPerformed': invoked,
        'originalValidationScope': {'rawOriginal': raw, 'originalChecks': checks},
        'localEvaluatorFailure': (('EVALUATOR_EXCEPTION' if reason == 'EVALUATOR_EXCEPTION' else
                                  'INVALID_CANDIDATE_RESULT') if kind == 'failure' else None),
        'checkpoint': stage,
        'canonicalResultDigest': digest(data) if data is not None else None,
    }
    reports = {}
    for mode, tag in [('default', 'lab-default-v1'), ('opt', 'lab-opt-in-v1')]:
        diagnostics = {'contract': tag, 'reason': opted if mode == 'opt' and opted else reason, 'facts': list(facts)}
        reports[mode] = {'reportHex': encoded({'semantic': semantic, 'diagnostics': diagnostics}).hex(),
                         'diagnostics': diagnostics}
    return {'semantic': semantic, 'resultHex': data.hex() if data is not None else None, 'reports': reports,
            'requiredGraphIdentities': [list(x) for x in resources]}


def ok(**kw):
    return expectation('ok', 'final-identities', 'IDENTICAL', invoked=True, checks='MATCHING_WITNESS_VALIDATED',
                       candidate=result(b'abc'), **kw)


def gate(stage, reason, **kw):
    return expectation('gate', stage, reason, **kw)


def hold(stage, reason, **kw):
    return expectation('hold', stage, reason, **kw)


def schema(**kw):
    return {'$schema': D, **kw}


def embedded(target, **child):
    return schema(**{'$defs': {'c': {'$id': 'child', **child}},
                     **({'allOf': [{'$ref': target}]} if target else {})})


def build(seed, extend=None):
    controls = []

    def add(family, case, expected, docs=None, *, graph=None, role_dialects=None, wrong=(), missing=(),
            changes=None, scope=None, receipt_edit=None, reverse=False):
        row = deepcopy(seed)
        row['id'] = family + '-' + case
        row.update(changes or {})
        manifest = decode(row['manifest'])
        for name in manifest['schemaRoles']:
            del manifest['dependencies'][name], row['deps'][name]
        documents = {'a': schema()} if docs is None else docs
        manifest['schemaRoles'] = list(reversed(documents)) if reverse else list(documents)
        spec = {'dialects': role_dialects or {}, 'rawOriginalDigest': None, 'deliveryEvidenceDigest': None}
        if graph is not None:
            spec['graph'] = graph
        spec.update(scope or {})
        for name, item in {**documents, 'spec': spec}.items():
            data = item if isinstance(item, bytes) else encoded(item)
            row['deps'][name] = data.hex()
            manifest['dependencies'][name] = digest(data)
        for key in wrong:
            manifest['dependencies'][key] = ZERO
        for key in missing:
            row['deps'].pop(key, None)
        row['manifest'] = encoded(manifest).hex()
        receipt = decode(row['receipt'])
        receipt['verificationProfileDigest'] = digest(bytes.fromhex(row['manifest']))
        receipt.update(receipt_edit or {})
        row['receipt'] = encoded(receipt).hex()
        controls.append({'family': family, 'input': row, 'expected': expected})

    bindings = {'bases': {'a': A, 'b': B}}
    right = 'https://example.invalid/b/child'
    add('S1', 'relative-under-separate-bases', ok(resources=[(C, D), (right, D)]),
        {'a': embedded('child'), 'b': embedded('child')}, graph=bindings)
    add('S1', 'resolved-dot-segments', ok(resources=[(C, D)]),
        {'a': embedded('../a/./child')}, graph={'bases': {'a': A}})
    add('S1', 'local-json-pointer', ok(),
        {'a': schema(**{'$defs': {'plain': {'minLength': 1}}, '$ref': '#/$defs/plain'})})
    for reverse in (False, True):
        add('S2', 'dialect-conflict-' + str(reverse), gate('dialect-bindings', 'RESOURCE_ID_CONFLICT'),
            {'a': embedded('child'), 'b': schema(**{'$id': C, '$schema': U})}, graph=bindings, reverse=reverse)
    active = {'a': embedded('child', **{'$schema': U})}
    inactive = {'a': embedded(None, **{'$schema': U})}
    for label, docs, extra, target in (
        ('required', active, {}, hold('dialect-capabilities', 'UNSUPPORTED_DIALECT')),
        ('unused-reachable', inactive, {}, ok()),
        ('unused-catalog', inactive, {'policy': 'catalog'}, hold('dialect-capabilities', 'UNSUPPORTED_DIALECT')),
    ):
        add('S3', label, target, docs, graph={'bases': {'a': A}, **extra})
    for mode in ('reachable', 'catalog'):
        add('S3', 'incorrect-pin-' + mode, hold('dependency-pins', 'DEPENDENCY_DIGEST_MISMATCH'), active,
            graph={'bases': {'a': A}, 'policy': mode}, wrong=('a',))
    add('S3', 'unavailable-committed-dependency', hold('dependency-pins', 'DEPENDENCY_UNAVAILABLE'), active,
        graph={'bases': {'a': A}}, missing=('a',))
    add('S3', 'uncommitted-url', gate('dialect-bindings', 'RESOURCE_REFERENCE_UNBOUND'),
        {'a': schema(**{'$ref': 'https://unavailable.example.invalid/schema'})})
    add('S3', 'required-cross-document-cycle', hold('dialect-capabilities', 'CYCLIC_ASSERTION_NOT_SUPPORTED'),
        {'a': schema(**{'$ref': B}), 'b': schema(**{'$ref': A})}, graph=bindings)
    add('S3', 'unused-self-cycle', ok(),
        {'a': embedded(None, **{'$ref': '#'})}, graph={'bases': {'a': A}})
    add('S3', 'dynamic-ref', hold('dialect-capabilities', 'DYNAMIC_REFERENCE_NOT_SUPPORTED'),
        {'a': schema(**{'$dynamicRef': '#'})})
    add('S3', 'unauthenticated-relative-base', gate('dialect-bindings', 'RESOURCE_ID_INVALID'),
        {'a': schema(**{'$id': 'child'})})
    add('S3', 'unresolved-relative-reference', gate('dialect-bindings', 'RESOURCE_REFERENCE_INVALID'),
        {'a': embedded('child')})
    for label, contents, token in [('inherited', {}, D), ('child-override', {'$schema': E}, E)]:
        doc = embedded('child', **contents)
        del doc['$schema']
        add('S4', label, ok(resources=[(A, D), (C, token)]), {'a': doc}, graph={'bases': {'a': A}},
            role_dialects={'a': D})
    add('S4', 'resource-binding-vs-explicit', gate('dialect-bindings', 'SCHEMA_DIALECT_INVALID'),
        {'a': embedded('child', **{'$schema': E})}, graph={'bases': {'a': A}, 'resourceBindings': {C: D}})
    ordinary = {'$schema': U}
    for label, doc, target in [
        ('misplaced', schema(allOf=[ordinary]), gate('dialect-bindings', 'SCHEMA_DIALECT_INVALID')),
        ('opaque-annotation', schema(examples=[ordinary]), hold('dialect-capabilities', 'UNSUPPORTED_DIALECT')),
        ('malformed-json', b'{', gate('schema-ingress', 'AUTHENTICATED_SCHEMA_INVALID')),
    ]:
        add('S5', label, target, {'a': doc, 'b': schema(**{'$schema': U})})
    for reverse in (False, True):
        add('S6', 'same-dialect-duplicate-' + str(reverse), gate('dialect-bindings', 'RESOURCE_ID_CONFLICT'),
            {'a': schema(minLength=1), 'b': schema(minLength=2, **{'$id': A})}, graph=bindings, reverse=reverse)
    add('S6', 'explicit-alias', ok(resources=[(C, D)]), {'a': embedded(ALIAS)},
        graph={'bases': {'a': A}, 'resourceAliases': {ALIAS: C}})
    add('S6', 'shadowing-alias', gate('dialect-bindings', 'GRAPH_BINDING_INVALID'), {'a': embedded('child')},
        graph={'bases': {'a': A}, 'resourceAliases': {A: C}})
    add('S6', 'dangling-alias', gate('dialect-bindings', 'GRAPH_BINDING_INVALID'), {'a': embedded('child')},
        graph={'bases': {'a': A}, 'resourceAliases': {ALIAS: B}})
    add('S6', 'unnormalized-alias-key', gate('dialect-bindings', 'GRAPH_BINDING_INVALID'), {'a': embedded('child')},
        graph={'bases': {'a': A}, 'resourceAliases': {'https://example.invalid/./alias': C}})
    add('S6', 'identical-pinned-coalescing', ok(resources=[(A, D)]),
        {'a': schema(**{'$id': A}), 'b': schema(**{'$id': A})})
    add('S7', 'unknown-role', gate('dialect-bindings', 'GRAPH_BINDING_INVALID'), role_dialects={'extra': D})
    add('S7', 'unknown-resource', gate('dialect-bindings', 'GRAPH_BINDING_INVALID'),
        graph={'resourceBindings': {ALIAS: D}})
    add('S7', 'unknown-entry', gate('dialect-bindings', 'GRAPH_BINDING_INVALID'), graph={'entries': ['unknown']})
    add('S7', 'inert-extension', ok(), graph={'extensions': {'future': {'extra': D}}})
    for label, token, bindings, alternatives, target in (
        ('exact-conflict', D+'#', {'a': D}, {}, gate('dialect-bindings', 'SCHEMA_DIALECT_INVALID')),
        ('authenticated-alias', D+'#', {'a': D}, {D+'#': D}, ok()),
        ('standalone-unsupported', D+'#', {}, {}, hold('dialect-capabilities', 'UNSUPPORTED_DIALECT')),
        ('case-variant', D.replace('https:', 'HTTPS:'), {}, {}, hold('dialect-capabilities', 'UNSUPPORTED_DIALECT')),
        ('lexical-rejection', D+'\n', {}, {}, gate('dialect-bindings', 'SCHEMA_DIALECT_INVALID')),
    ):
        add('S8', label, target, {'a': schema(**{'$schema': token})}, role_dialects=bindings,
            graph={'dialectAliases': alternatives})

    contradictory = {'outcome': 'REFUTED', 'reasonCode': 'rvr.v0.digest_mismatch'}
    add('R1', 'missing-dependency-and-projection', hold('dependency-pins', 'DEPENDENCY_UNAVAILABLE'),
        missing=('rule',), receipt_edit=contradictory)
    add('R1', 'missing-and-wrong-dependency', hold('dependency-pins', 'DEPENDENCY_UNAVAILABLE',
        facts=['DEPENDENCY_DIGEST_MISMATCH'], opted='REPORT_DEPENDENCY_PIN'), missing=('rule',), wrong=('a',),
        receipt_edit=contradictory)
    add('R2', 'late-witness-gate', gate('reconstructed-checks', 'ORIGINAL_PROJECTION_MISMATCH',
        invoked=True, checks='FAILED'), receipt_edit=contradictory)
    lost = {'id': 'other', 'status': 'LOST'}
    invalid_members = [*seed['members'], lost]
    add('R3', 'invoked-invalid-candidate', expectation('failure', 'candidate-result', 'CANDIDATE_RESULT_INVALID',
        invoked=True), changes={'fault': 'result-shape'})
    add('R3', 'early-gate-no-invocation', gate('candidate-closure', 'CLOSURE_INVALID'),
        changes={'members': invalid_members, 'fault': 'result-shape'})
    add('R4', 'ingress-precedes-raw-pin', gate('original', 'ORIGINAL_SCHEMA_INVALID',
        raw='INGRESS_REJECTED', checks='FAILED'), scope={'rawOriginalDigest': ZERO}, changes={'originalHex': b'{'.hex()})
    for label, extra in [('raw-and-shape', {}), ('also-missing-delivery', {'deliveryEvidenceDigest': ZERO})]:
        add('R5', label, gate('original', 'ORIGINAL_RAW_DIGEST_MISMATCH', raw='INGRESS_PASSED', checks='FAILED',
            facts=['EMPTY_ORIGINAL_OBJECT'], opted='REPORT_ORIGINAL_SHAPE'),
            scope={'rawOriginalDigest': ZERO, **extra}, changes={'originalHex': b'{}'.hex()})
    add('R5', 'other-invalid-shape-has-only-raw-fact', gate('original', 'ORIGINAL_RAW_DIGEST_MISMATCH',
        raw='INGRESS_PASSED', checks='FAILED'), scope={'rawOriginalDigest': ZERO}, changes={'originalHex': b'null'.hex()})
    add('R6', 'closure-only', gate('candidate-closure', 'CLOSURE_INVALID'), changes={'members': invalid_members})
    add('R6', 'closure-and-observed-payload', gate('candidate-closure', 'CLOSURE_INVALID',
        facts=['PAYLOAD_IDENTITY_MISMATCH'], opted='REPORT_PAYLOAD_IDENTITY'),
        changes={'members': invalid_members, 'payloads': {'artifact': b'def'.hex()}})
    add('R7', 'absent-different-commitment', expectation('diverge', 'result-comparison',
        'RESULT_DIGEST_DIVERGED_ORIGINAL_UNVALIDATED', invoked=True, checks='NO_MATCHING_WITNESS', candidate=result(b'abc')),
        receipt_edit={'resultDigest': ZERO})
    add('R7', 'required-delivery-evidence', hold('original', 'ORIGINAL_DELIVERY_EVIDENCE_REQUIRED'),
        receipt_edit={'resultDigest': ZERO}, scope={'deliveryEvidenceDigest': ZERO})
    add('R7', 'healthy-unavailable-evidence', expectation('ok', 'final-identities', 'IDENTICAL', invoked=True,
        checks='MATCHING_WITNESS_VALIDATED', candidate=result(None)), changes={
        'members': [{'id': 'artifact', 'status': 'UNAVAILABLE'}], 'payloads': {}}, receipt_edit={
        'resultDigest': digest(encoded(result(None))), 'evidenceSetDigest': digest(encoded([{'id':'artifact','status':'UNAVAILABLE'}])),
        'outcome': 'UNVERIFIABLE', 'reasonCode': 'rvr.v0.required_evidence_unavailable'})
    add('R8', 'disposition-decoder-witness', gate('reconstructed-checks', 'ORIGINAL_PROJECTION_MISMATCH',
        invoked=True, checks='FAILED'), receipt_edit=contradictory)
    add('X1', 'object-cannot-impersonate-exact-number', gate('constraints', 'AUTHENTICATED_SCHEMA_INVALID'),
        {'a': schema(minLength={'lexeme': '0'})})
    add('X1', 'noninteger-exact-number', gate('constraints', 'AUTHENTICATED_SCHEMA_INVALID'),
        {'a': b'{"$schema":"' + D.encode() + b'","minLength":9007199254740992.1}'})
    add('X1', 'exact-integer-with-fraction-and-exponent', ok(),
        {'a': b'{"$schema":"' + D.encode() + b'","minLength":0.10e1}'})
    add('X2', 'absent-plus-malformed-schema-and-contradictory-projection',
        gate('schema-ingress', 'AUTHENTICATED_SCHEMA_INVALID'), {'a': b'{'}, receipt_edit=contradictory)
    add('X2', 'same-with-missing-pinned-dependency', hold('dependency-pins', 'DEPENDENCY_UNAVAILABLE'),
        {'a': b'{'}, missing=('rule',), receipt_edit=contradictory)
    add('X2', 'independent-bootstrap-precedes-all', hold('bootstrap', 'BOOTSTRAP_UNAVAILABLE'),
        {'a': b'{'}, missing=('rule',), receipt_edit=contradictory, changes={'bootstrapSource': 'package-only'})
    if extend is not None:
        extend(add, seed)
    return controls
