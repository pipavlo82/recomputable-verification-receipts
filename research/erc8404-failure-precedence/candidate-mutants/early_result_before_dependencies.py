"""Unintegrated sequencing experiment. No new profile identity or execution authority."""
def recompute(a,x):
 b=x['bundle'];c=x['candidate'];pd=x['profileDigest'];schema=x['schema']
 # Early generic shape and profile identity admission. Do not validate result projections yet.
 a.require_schema(b['receipt'],schema,label='receipt')
 a.require_schema(b['verificationProfile'],a.load_json(a.PROFILE_MANIFEST_SCHEMA_PATH),label='profile envelope')
 if a.canonical_digest(b['verificationProfile'])!=pd or b['receipt']['verificationProfileDigest']!=pd:
  raise a.GateRejection('rvr.gate.identity_mismatch','profile commitment mismatch')
 a.validate_receipt_envelope(b,pd,schema)
 overrides={k:bytes.fromhex(v) for k,v in x['overrides'].items()}
 failure=a.required_dependency_failure(b['verificationProfile'],set(x['missing']),overrides)
 if failure is not None:
  return dict(recomputationStatus='CANNOT_RECOMPUTE',evaluationPerformed=False,reasonCode='research.required_dependency_'+failure['kind'].lower())
 a.require_schema(c['evidenceSet'],schema,'#/$defs/evidenceSet','candidate evidence')
 if a.unresolved_present_member(c['evidenceSet'],c['payloadsBase64']) is not None:
  return dict(recomputationStatus='CANNOT_RECOMPUTE',evaluationPerformed=False,reasonCode='research.present_payload_unresolved')
 # All original projection, identity, closure and evaluation checks are retained.
 return a.recompute(b,c,pd,schema,set(x['missing']),None,overrides)
