import sys,json,importlib.util,copy
from pathlib import Path
R=Path(__file__).resolve().parent;ver=sys.argv[1];s=importlib.util.spec_from_file_location('a',R/'sources'/ver/'conformance/rvr-v0/adapter.py');a=importlib.util.module_from_spec(s);s.loader.exec_module(a)
rows=[]
for x in json.loads((R/'edge_inputs.json').read_bytes()):
 try:
  if x['kind']=='parse':actual=a.canonical_json(a.parse_json_bytes(bytes.fromhex(x['hex']),'research'))
  elif x['kind']=='schema':a.require_schema(x['value'],a.load_json(a.PACKAGE/'rvr.schema.json'),x['pointer']);actual='ACCEPT'
  else:actual=[v['id'] for v in a.normalize_evidence_set(x['value'])['members']]
  error=None
 except a.RvrError as e:actual='REJECT';error=type(e).__name__+': '+str(e)
 except Exception as e:actual='RUNTIME_ERROR';error=repr(e)
 rows.append(dict(id=x['id'],expected=x['expected'],actual=actual,error=error,match=actual==x['expected']))
Path(sys.argv[2]).write_text(json.dumps(rows,indent=2)+'\n',encoding='utf-8',newline='\n')
