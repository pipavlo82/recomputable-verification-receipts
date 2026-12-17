import sys,importlib.util,json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parent
def load(name,p):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
a=load('frozen_adapter',R/'sources/published/conformance/rvr-v0/adapter.py');c=load('research_candidate',Path(sys.argv[1]))
rows=[]
for x in json.loads((R/'inputs/generic-published.json').read_bytes()):
 try:r=c.recompute(a,x);actual=r['recomputationStatus'];error=None
 except a.GateRejection as e:r=dict(reasonCode=e.reason_code,evaluationPerformed=False);actual='GATE_REJECTED';error=None
 except Exception as e:r=None;actual='RUNTIME_ERROR';error=repr(e)
 rows.append(dict(id=x['id'],expected=x['expected'],actual=actual,result=r,error=error,match=actual==x['expected']))
Path(sys.argv[2]).write_text(json.dumps(dict(rows=rows,passed=sum(x['match'] for x in rows),total=len(rows),crashes=sum(x['actual']=='RUNTIME_ERROR' for x in rows)),indent=2)+'\n',encoding='utf-8',newline='\n')
print(sum(x['match'] for x in rows),len(rows))
