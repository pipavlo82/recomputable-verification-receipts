import sys,subprocess,json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parent;s=(R/'candidate.py').read_text(encoding='utf-8');D=R/'candidate-mutants';D.mkdir(exist_ok=True)
mutations={
 'early_result_before_dependencies':(" overrides={k:bytes.fromhex(v) for k,v in x['overrides'].items()}"," a.validate_receipt_envelope(b,pd,schema)\n overrides={k:bytes.fromhex(v) for k,v in x['overrides'].items()}"),
 'early_result_before_payload':(" a.require_schema(c['evidenceSet'],schema,'#/$defs/evidenceSet','candidate evidence')"," a.validate_receipt_envelope(b,pd,schema)\n a.require_schema(c['evidenceSet'],schema,'#/$defs/evidenceSet','candidate evidence')"),
 'availability_before_profile':(" if a.canonical_digest(b['verificationProfile'])!=pd or b['receipt']['verificationProfileDigest']!=pd:"," if False:")}
for name,(old,new) in mutations.items():
 assert s.count(old)==1;(D/(name+'.py')).write_text(s.replace(old,new),encoding='utf-8',newline='\n')
rows=[]
for mode in ['normal','repeat','optimized']:
 for name,p in [('healthy',R/'candidate.py')]+[(n,D/(n+'.py')) for n in mutations]:
  dest=R/'results'/('candidate-'+name+'-'+mode+'.json')
  cmd=[sys.executable,'-B']+(['-O'] if mode=='optimized' else [])+[str(R/'candidate_test.py'),str(p),str(dest)]
  run=subprocess.run(cmd,capture_output=True,timeout=60);(R/'logs'/('candidate-'+name+'-'+mode+'.log')).write_bytes(run.stdout+run.stderr)
  data=json.loads(dest.read_bytes());status='CRASHED' if run.returncode or data['crashes'] else 'KILLED' if data['passed']<data['total'] else 'SURVIVED' if name!='healthy' else 'PASS'
  rows.append(dict(name=name,mode=mode,status=status,passed=data['passed'],total=data['total'],source_sha256=hashlib.sha256(p.read_bytes()).hexdigest()));print(rows[-1],flush=True)
(R/'CANDIDATE_MUTATIONS.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf-8',newline='\n')
