import sys,json,copy,importlib.util,hashlib
from pathlib import Path
R=Path(__file__).resolve().parent;version=sys.argv[1];root=R/'execution'/version;path=root/'conformance/rvr-v0/adapter.py'
spec=importlib.util.spec_from_file_location('candidate',path);a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
profile=a.load_json(a.PROFILE_PATH);pd=a.canonical_digest(profile);schema=a.load_json(a.PACKAGE/'rvr.schema.json');vectors=a.load_json(a.PACKAGE/'vectors.json');case=vectors['verificationCases']['reproduced'];bundle=a.make_bundle(case,profile,pd,schema)
dep=next(x['id'] for x in a.dependency_entries(profile) if x['requiredForRecomputation']);member=next(x['id'] for x in case['evidenceSet']['members'] if x['status']=='PRESENT')
scenarios=[('positive',None,None),('outcome-only','outcome',None),('reason-only','reasonCode',None),('result-digest-only','resultDigest',None),('payload-missing',None,'missing'),('dependency-missing',None,'dep-missing'),('dependency-mismatch',None,'dep-mismatch'),('payload-mismatch',None,'payload-bad'),('outcome+payload-missing','outcome','missing'),('reason+payload-missing','reasonCode','missing'),('result-digest+payload-missing','resultDigest','missing'),('outcome+dependency-missing','outcome','dep-missing'),('outcome+dependency-mismatch','outcome','dep-mismatch'),('outcome+payload-mismatch','outcome','payload-bad'),('malformed+payload-missing','malformed','missing'),('profile+payload-missing','profile','missing')]
rows=[];inputs=[]
for name,fault,availability in scenarios:
 b=copy.deepcopy(bundle);c=copy.deepcopy(case);missing=[];overrides={}
 if fault=='outcome':b['receipt']['outcome']='REFUTED' if b['receipt']['outcome']!='REFUTED' else 'VERIFIED'
 if fault=='reasonCode':b['receipt']['reasonCode']='rvr.v0.digest_mismatch'
 if fault=='resultDigest':b['receipt']['resultDigest']='0'*64
 if fault=='malformed':b['receipt'].pop('outcome')
 if fault=='profile':b['receipt']['verificationProfileDigest']='0'*64
 if availability=='missing':c['payloadsBase64'].pop(member)
 if availability=='dep-missing':missing=[dep]
 if availability=='dep-mismatch':overrides={dep:b'bad-pin'}
 if availability=='payload-bad':
  import base64
  raw=bytearray(base64.b64decode(c['payloadsBase64'][member]));raw[0]^=1;c['payloadsBase64'][member]=base64.b64encode(raw).decode()
 expected='GATE_REJECTED' if fault in ['malformed','profile'] else 'CANNOT_RECOMPUTE' if availability in ['missing','dep-missing','dep-mismatch'] else 'GATE_REJECTED' if fault or availability=='payload-bad' else 'REPRODUCED'
 try:
  saved=None
  if version=='rc2' and overrides:
   item=next(x for x in a.dependency_entries(profile) if x['id']==dep);p=a.PROFILE_PACKAGE_ROOT/item['path'];saved=(p,p.read_bytes());p.write_bytes(b'bad-pin')
  try:result=a.recompute(b,c,pd,schema,set(missing),None) if version=='rc2' else a.recompute(b,c,pd,schema,set(missing),None,overrides)
  finally:
   if saved:saved[0].write_bytes(saved[1])
  kind=result.get('recomputationStatus','OTHER');error=None
 except a.GateRejection as e:kind='GATE_REJECTED';result=dict(reasonCode=e.reason_code,evaluationPerformed=False);error=None
 except Exception as e:kind='RUNTIME_ERROR';result=None;error=repr(e)
 rows.append(dict(id=name,expected=expected,actual=kind,result=result,error=error,match=kind==expected))
 inputs.append(dict(id=name,bundle=b,candidate=c,profileDigest=pd,schema=schema,missing=missing,overrides={k:v.hex() for k,v in overrides.items()},expected=expected))
out=dict(version=version,rows=rows,profileDigest=pd,positive_receipt=bundle['receipt'],source_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
Path(sys.argv[2]).write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8',newline='\n')
(R/'inputs').mkdir(exist_ok=True);(R/'inputs'/('generic-'+version+'.json')).write_text(json.dumps(inputs,indent=2)+'\n',encoding='utf-8',newline='\n')
print(version,[(x['id'],x['actual']) for x in rows if not x['match']])
