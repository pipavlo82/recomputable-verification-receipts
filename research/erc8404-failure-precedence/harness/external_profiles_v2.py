import sys,json,copy,importlib.util
from pathlib import Path
R=Path(__file__).resolve().parent;name=sys.argv[1];path=R/'sources/pr11/profiles'/name/'adapter.py'
spec=importlib.util.spec_from_file_location('external_profile',path);a=importlib.util.module_from_spec(spec);sys.modules[spec.name]=a;spec.loader.exec_module(a)
captured=[]
def trace(frame,event,arg):
 if event=='return' and frame.f_code.co_name=='make_bundle' and frame.f_code.co_filename==str(path) and not captured and isinstance(arg,dict):captured.append((copy.deepcopy(arg),dict(frame.f_locals)))
 return trace
sys.setprofile(trace)
try:gate=a.run_gate()
finally:sys.setprofile(None)
bundle,local=captured[0];judge=name.startswith('judge');pd=bundle['receipt']['verificationProfileDigest'];schema=local.get('rvr_schema',local.get('ctx',{}).get('rvrSchema'))
dep=next(x['id'] for x in a.profile_dependencies(a.load_envelope()['profile']) if x['requiredForRecomputation']) if judge else None
scenarios=json.loads((R/'inputs/generic-published.json').read_bytes());rows=[]
for row in scenarios:
 id=row['id'];b=copy.deepcopy(bundle);claim=copy.deepcopy(b['claim']);evidence=copy.deepcopy(b['evidenceSet']);payloads=copy.deepcopy(b['payloads']);member=next(x['id'] for x in evidence['members'] if x['status']=='PRESENT')
 if id.startswith('outcome'):b['receipt']['outcome']='REFUTED' if b['receipt']['outcome']!='REFUTED' else 'VERIFIED'
 if id.startswith('reason'):b['receipt']['reasonCode']=next(v for v in schema['$defs']['verificationReasonCode']['enum'] if v!=b['receipt']['reasonCode'])
 if id.startswith('result-digest'):b['receipt']['resultDigest']='0'*64
 if id.startswith('malformed'):b['receipt'].pop('outcome')
 if id.startswith('profile+'):b['receipt']['verificationProfileDigest']='0'*64
 if 'payload-missing' in id:payloads.pop(member)
 if 'payload-mismatch' in id:
  raw=bytearray(payloads[member]);raw[0]^=1;payloads[member]=bytes(raw)
 missing=('dependency-missing' in id);mismatch=('dependency-mismatch' in id)
 if mismatch and not judge:
  rows.append(dict(id=id,actual='NOT_APPLICABLE',explanation='Recompute API exposes only dependencies_available, no individual dependency-byte override. Do not equate false availability with digest mismatch.'));continue
 try:
  if judge:res=a.recompute(b,claim,evidence,payloads,missing=(dep,) if missing else (),overrides={dep:b'bad-pin'} if mismatch else {})
  else:res=a.recompute(b,claim,evidence,payloads,pd,schema,dependencies_available=not missing)
  status=res.get('recomputationStatus','OTHER');err=None
 except a.GateRejected as e:status='GATE_REJECTED';res=dict(reasonCode=e.reason_code,evaluationPerformed=False);err=None
 except Exception as e:status='RUNTIME_ERROR';res=None;err=repr(e)
 rows.append(dict(id=id,expected=row['expected'],actual=status,result=res,error=err,match=status==row['expected']))
Path(sys.argv[2]).write_text(json.dumps(dict(profile=name,profileDigest=pd,gate=gate,rows=rows),indent=2)+'\n',encoding='utf-8',newline='\n')
print(name,[(x['id'],x['actual']) for x in rows if not x.get('match',False)])
