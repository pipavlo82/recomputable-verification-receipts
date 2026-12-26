"""New independently specified V5 input and observation contracts."""
from controls import A, B, C, D, U, ZERO, decode, digest, embedded, encoded, expectation, gate, hold, ok, schema


def extend(add, seed):
    malformed_catalog = {'a': schema(), 'opaque': b'\xff{'}
    catalog = {'catalogOnly': ['opaque']}
    add('V5C', 'catalog-bytes-integrity-only', ok(), malformed_catalog, graph=catalog)
    add('V5C', 'bad-catalog-pin', hold('dependency-pins','DEPENDENCY_DIGEST_MISMATCH'),
        malformed_catalog, graph=catalog, wrong=('opaque',))
    add('V5C', 'missing-catalog-precedes-active-ingress', hold('dependency-pins','DEPENDENCY_UNAVAILABLE'),
        {'a': b'{','opaque': b'\xff{'}, graph=catalog, missing=('opaque',))
    add('V5C', 'wrong-catalog-pin-precedes-active-ingress', hold('dependency-pins','DEPENDENCY_DIGEST_MISMATCH'),
        {'a': b'{','opaque': b'\xff{'}, graph=catalog, wrong=('opaque',))
    add('V5C', 'reachable-ingress-same-invalid-bytes', gate('schema-ingress','AUTHENTICATED_SCHEMA_INVALID'),
        malformed_catalog)
    add('V5C', 'unknown-catalog-role', gate('schema-ingress','GRAPH_BINDING_INVALID'),
        malformed_catalog, graph={'catalogOnly':['unlisted']})
    add('V5C', 'duplicate-catalog-role', gate('schema-ingress','GRAPH_BINDING_INVALID'),
        malformed_catalog, graph={'catalogOnly':['opaque','opaque']})
    add('V5C', 'catalog-role-cannot-be-entry', gate('dialect-bindings','GRAPH_BINDING_INVALID'),
        malformed_catalog, graph={**catalog,'entries':['opaque']})
    add('V5C', 'reference-cannot-import-catalog-declaration', gate('dialect-bindings','RESOURCE_REFERENCE_UNBOUND'),
        {'a':schema(**{'$ref':B}),'opaque':schema(**{'$id':B})}, graph=catalog)
    add('V5C', 'unused-opaque-bytes-are-not-registry-collision', ok(resources=[(B,D)]),
        {'a':schema(**{'$id':B}),'opaque':schema(minLength=100, **{'$id':B, '$schema':U})}, graph=catalog)
    add('V5C', 'catalog-with-no-declared-schema-use', ok(), {'opaque': b'opaque'}, graph=catalog)
    add('V5C', 'malformed-discovery-beats-unsupported', gate('schema-ingress','AUTHENTICATED_SCHEMA_INVALID'),
        {'a':schema(**{'$schema':U}),'b':b'\xff','opaque':b'\xff'}, graph=catalog)

    alias = 'https://example.invalid/signed-alias'
    alias2 = 'https://example.invalid/signed-alias-2'
    linked = {'a':embedded(alias)}
    graph = {'bases': {'a': A}, 'resourceAliases': {alias:C}}
    add('V5A','authenticated-direct-alias',ok(resources=[(C,D)]),linked,graph=graph)
    add('V5A','spec-pin-check-precedes-alias-use',hold('dependency-pins','DEPENDENCY_DIGEST_MISMATCH'),
        linked,graph=graph,wrong=('spec',))
    add('V5A','missing-authority-for-alias',gate('dialect-bindings','RESOURCE_REFERENCE_UNBOUND'),
        linked,graph={'bases':{'a':A}})
    add('V5A','alias-chain',gate('dialect-bindings','GRAPH_BINDING_INVALID'),
        linked,graph={'bases':{'a':A},'resourceAliases':{alias:alias2,alias2:C}})
    add('V5A','alias-cycle',gate('dialect-bindings','GRAPH_BINDING_INVALID'),
        linked,graph={'bases':{'a':A},'resourceAliases':{alias:alias2,alias2:alias}})
    add('V5A','binding-cannot-target-alias',gate('dialect-bindings','GRAPH_BINDING_INVALID'),
        linked,graph={**graph,'resourceBindings':{alias:D}})
    add('V5A','malformed-base',gate('dialect-bindings','GRAPH_BINDING_INVALID'),
        linked,graph={'bases':{'a':'relative/base'},'resourceAliases':{alias:C}})
    add('V5A','role-binding-vs-root-resource-binding',gate('dialect-bindings','SCHEMA_DIALECT_INVALID'),
        {'a': {}}, graph={'bases':{'a':A}, 'resourceBindings':{A:U}}, role_dialects={'a':D})
    add('V5A','same-digest-different-location-collides',gate('dialect-bindings','RESOURCE_ID_CONFLICT'),
        {'a':schema(**{'$defs':{'one':{'$id':C},'two':{'$id':C}},'$ref':C})}, graph={'bases':{'a':A}})
    add('V5A','inherit-parent-dialect-for-static-child',ok(resources=[(A,D),(C,D)]),
        {'a':{'$defs':{'child':{'$id':'child'}},'$ref':'child'}}, graph={'bases':{'a':A}}, role_dialects={'a':D})

    contradictory = {'outcome':'REFUTED','reasonCode':'rvr.v0.digest_mismatch'}
    add('V5R','pre-evaluation-gate-has-no-candidate',gate('receipt','RECEIPT_INVALID'),
        receipt_edit={'claimDigest':'not-a-digest'})
    add('V5R','cannot-recompute-has-no-outcome',hold('dependency-pins','DEPENDENCY_UNAVAILABLE'),
        missing=('a',),changes={'fault':'evaluator-error'})
    add('V5R','reported-evaluator-exception',expectation('failure','evaluate','EVALUATOR_EXCEPTION',invoked=True),
        changes={'fault':'evaluator-error'})
    add('V5R','invalid-output-not-divergence',expectation('failure','candidate-result','CANDIDATE_RESULT_INVALID',invoked=True),
        receipt_edit={'resultDigest':ZERO},changes={'fault':'result-shape'})
    add('V5R','late-witness-gate-has-no-candidate',gate('reconstructed-checks','ORIGINAL_PROJECTION_MISMATCH',
        invoked=True, checks='FAILED'),receipt_edit=contradictory)
    add('V5R','positive-reconstructed-candidate',ok())

    fake_kind = [
        ('null',b'null'),('true',b'true'),('false',b'false'),('string-integer',b'"0"'),
        ('string-exponent',b'"0e4"'),('empty-array',b'[]'),('number-array',b'[0]'),
        ('fake-numeric-array',b'[{"lexeme":"0"}]'),('empty-object',b'{}'),('fake-integer',b'{"lexeme":"0"}'),
        ('fake-fraction',b'{"lexeme":"1.00"}'),('fake-exponent',b'{"lexeme":"0e4"}'),
        ('fake-unsafe-integer',b'{"lexeme":"9007199254740993"}'),('fake-number-member',b'{"lexeme":0}'),
        ('fake-null-member',b'{"lexeme":null}'),('fake-boolean-member',b'{"lexeme":true}'),
        ('fake-nested-member',b'{"lexeme":{"lexeme":"0"}}'),
        ('fake-extra-member',b'{"lexeme":"0","extra":1}'),
        ('fake-unicode-member-escape',rb'{"l\u0065xeme":"0"}'),
        ('fake-prototype-spelling',b'{"__proto__":{"lexeme":"0"},"lexeme":"0"}'),
        ('escaped-symbol-looking-key',b'{"Symbol(decoded schema number)":true,"lexeme":"0"}'),
        ('positive-fraction',b'0.1'),('negative-fraction',b'-0.1'),('negative-integer',b'-1'),
        ('rounded-down-binary64',b'13.0000000000000001'),('rounded-up-binary64',b'12.9999999999999999'),
        ('fraction-beyond-safe-integer',b'9007199254740992.1'),('tiny-fraction',b'1e-99999999999999999999'),
    ]
    good = [('zero',b'0'),('negative-zero',b'-0'),('negative-zero-exponent',b'-0.0e+100000000000000000000'),
            ('integer-at-bound',b'13'),('integer-decimal',b'13.00'),('integer-with-exponent',b'130e-1'),
            ('small-exponent-cancel',b'0.001e3'),('long-exponent-leading-zeros',b'13e+'+b'0'*5000)]
    large = [('above-bound',b'14'),('huge-exact-integer',b'9007199254740993'),
             ('huge-positive-exponent',b'1e999999999999999999999999'),('long-integer',b'1'+b'0'*5000)]
    malformed = [('leading-zero',b'01'),('explicit-plus',b'+1'),('nan',b'NaN'),('infinity',b'Infinity'),
                 ('empty-exponent',b'1e'),('duplicate-decoded-member',rb'0,"min\u004cength":1')]
    for rows, target in (
        (fake_kind, gate('constraints','AUTHENTICATED_SCHEMA_INVALID')),
        (good, ok()), (large, gate('constraints','PROFILE_CONSTRAINTS_INVALID')),
        (malformed, gate('schema-ingress','AUTHENTICATED_SCHEMA_INVALID')),
    ):
        for label, token in rows:
            add('V5N',label,target,{'a':b'{"$schema":'+encoded(D)+b',"minLength":'+token+b'}'})


BASE = {'evaluationPerformed','originalValidationScope'}
RESULT = {'verificationOutcome','verificationOutcomeScope','canonicalResultDigest'}


def expected_report(expected):
    """Independent five-arm wire contract derived from each predeclared observation."""
    s = expected['semantic']
    report = {k:s[k] for k in BASE}
    if s['admissionDisposition'] is not None:
        return {**report,'admissionDisposition':'GATE_REJECTED'}
    if s['localEvaluatorFailure'] is not None:
        return {**report,'localEvaluatorFailure':'EVALUATION_FAILED'}
    report['recomputationStatus'] = s['recomputationStatus']
    if s['recomputationStatus'] in ('REPRODUCED','DIVERGED'):
        report.update({k:s[k] for k in RESULT})
    return report


def check_report(report, result_hex):
    """Reject inadmissible field combinations independently of subject status mapping."""
    if not isinstance(report,dict) or any(k not in report for k in BASE):
        return False
    invoked = report['evaluationPerformed']
    scope = report['originalValidationScope']
    if (type(invoked) is not bool or not isinstance(scope,dict) or set(scope) != {'rawOriginal','originalChecks'}
            or scope['rawOriginal'] not in ('NOT_PERFORMED','INGRESS_PASSED','INGRESS_REJECTED')
            or scope['originalChecks'] not in ('NOT_REACHED','FAILED','SUPPLIED_VALIDATED','NO_MATCHING_WITNESS','MATCHING_WITNESS_VALIDATED')):
        return False
    raw, checks = scope['rawOriginal'], scope['originalChecks']
    original_validated = ('SUPPLIED_VALIDATED','MATCHING_WITNESS_VALIDATED')
    if ((raw == 'INGRESS_REJECTED' and checks != 'FAILED') or
        (raw == 'INGRESS_PASSED' and checks not in ('FAILED','SUPPLIED_VALIDATED')) or
        (raw == 'NOT_PERFORMED' and checks == 'SUPPLIED_VALIDATED')):
        return False
    fields = set(report) - BASE
    if fields == {'admissionDisposition'}:
        return (report['admissionDisposition'] == 'GATE_REJECTED' and result_hex is None and
                ((raw == 'NOT_PERFORMED' and checks == 'FAILED') if invoked else
                 (checks in ('NOT_REACHED','FAILED','SUPPLIED_VALIDATED') and
                  (checks != 'FAILED' or raw != 'NOT_PERFORMED'))))
    if fields == {'localEvaluatorFailure'}:
        return (invoked and report['localEvaluatorFailure'] == 'EVALUATION_FAILED' and result_hex is None
                and checks in ('NOT_REACHED','SUPPLIED_VALIDATED'))
    status = report.get('recomputationStatus')
    if status == 'CANNOT_RECOMPUTE':
        return not invoked and fields == {'recomputationStatus'} and result_hex is None and checks in ('NOT_REACHED','SUPPLIED_VALIDATED')
    if (status not in ('REPRODUCED','DIVERGED') or not invoked or fields != RESULT|{'recomputationStatus'}
            or result_hex is None or report['verificationOutcomeScope'] != 'CANDIDATE'
            or checks not in (*original_validated, 'NO_MATCHING_WITNESS')
            or (status == 'REPRODUCED' and checks not in original_validated)):
        return False
    try:
        result = decode(result_hex)
        return (isinstance(result,dict) and encoded(result).hex() == result_hex
                and result['outcome'] in ('VERIFIED','REFUTED','UNVERIFIABLE') and result['outcome'] == report['verificationOutcome']
                and digest(bytes.fromhex(result_hex)) == report['canonicalResultDigest'])
    except (ValueError,TypeError,KeyError):
        return False


def shape_negatives(items):
    indexed = {item['input']['id']:item['expected'] for item in items}
    hold = indexed['V5R-cannot-recompute-has-no-outcome']
    rejected = indexed['V5R-late-witness-gate-has-no-candidate']
    failed = indexed['V5R-invalid-output-not-divergence']
    good = indexed['V5R-positive-reconstructed-candidate']
    result = good['resultHex']
    omission = expected_report(good); del omission['verificationOutcomeScope']
    absent_scope = expected_report(rejected); del absent_scope['originalValidationScope']
    return [
        ('hold-with-outcome',{**expected_report(hold),'verificationOutcome':'UNVERIFIABLE'},None),
        ('hold-after-invocation',{**expected_report(hold),'evaluationPerformed':True},None),
        ('late-gate-with-status',{**expected_report(rejected),'recomputationStatus':'DIVERGED'},None),
        ('late-gate-with-result',expected_report(rejected),result),
        ('gate-with-raw-scope-omitted',absent_scope,None),
        ('failure-with-empty-result',expected_report(failed),'7b7d'),
        ('failure-with-null-outcome-field',{**expected_report(failed),'verificationOutcome':None},None),
        ('failure-before-invocation',{**expected_report(failed),'evaluationPerformed':False},None),
        ('failure-with-admission',{**expected_report(failed),'admissionDisposition':'GATE_REJECTED'},None),
        ('result-without-scope',omission,result),
        ('result-with-wrong-digest',{**expected_report(good),'canonicalResultDigest':ZERO},result),
        ('result-with-wrong-outcome',{**expected_report(good),'verificationOutcome':'REFUTED'},result),
        ('result-without-result-bytes',expected_report(good),None),
        ('reproduced-without-validated-original',{**expected_report(good),'originalValidationScope':
           {'rawOriginal':'NOT_PERFORMED','originalChecks':'NO_MATCHING_WITNESS'}},result),
        ('supplied-validation-without-raw-ingress',{**expected_report(good),'originalValidationScope':
           {'rawOriginal':'NOT_PERFORMED','originalChecks':'SUPPLIED_VALIDATED'}},result),
        ('failure-claiming-matching-witness',{**expected_report(failed),'originalValidationScope':
           {'rawOriginal':'NOT_PERFORMED','originalChecks':'MATCHING_WITNESS_VALIDATED'}},None),
        ('late-gate-with-before-evaluation-scope',{**expected_report(rejected),'originalValidationScope':
           {'rawOriginal':'NOT_PERFORMED','originalChecks':'NOT_REACHED'}},None),
        ('hold-claiming-original-failure',{**expected_report(hold),'originalValidationScope':
           {'rawOriginal':'INGRESS_REJECTED','originalChecks':'FAILED'}},None),
    ]
