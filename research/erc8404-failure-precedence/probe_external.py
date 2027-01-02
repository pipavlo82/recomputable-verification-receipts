"""Run only with an independently authorized, exact external canonicalizer."""
import sys,hashlib,importlib.util,json,copy
from pathlib import Path
if len(sys.argv)!=2:raise SystemExit('Usage: python -B probe_external.py AUTHORIZED_RVR_CANON_PY')
p=Path(sys.argv[1]);sha=hashlib.sha256(p.read_bytes()).hexdigest()
if sha!='8d1943950a436120e3a713bbe326db2450ab4fdcc884bcac6ef40bceee089971':raise SystemExit('Wrong external version; no execution')
s=importlib.util.spec_from_file_location('external_author',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
base=json.loads(Path(__file__).with_name('minimal_newline.json').read_bytes());rows=[]
for field in [None,'byteLength','digest']:
 x=copy.deepcopy(base)
 if field:x['members'][0][field]+='\n'
 try:m.normalize_evidence_set(x);actual='ACCEPT'
 except Exception as e:actual='REJECT';rows.append({'case':field or 'control','actual':actual,'exception':type(e).__name__});continue
 rows.append({'case':field or 'control','actual':actual})
print(json.dumps({'source_sha256':sha,'scope':'normalizer only, not downstream verification','rows':rows},indent=2))
