"""Public-only replay; preserves package and historical observations."""
import sys,os,json,hashlib,subprocess,shutil,zipfile,platform
from pathlib import Path
R=Path(__file__).resolve().parent
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
manifest=json.loads((R/'MANIFEST.json').read_bytes())
for name,sha in manifest.items():
 if digest(R/name)!=sha:raise RuntimeError('Manifest mismatch: '+name)
if len(sys.argv)!=2:raise SystemExit('Usage: python -B reproduce.py NEW_OUTPUT_DIRECTORY')
D=Path(sys.argv[1]).resolve()
if D.exists():raise SystemExit('Output must not exist')
D.mkdir(parents=True)
for name in ['logs','results','sources','execution']:(D/name).mkdir()
for p in (R/'harness').glob('*'):
 if p.is_file():shutil.copyfile(p,D/p.name)
shutil.copytree(R/'inputs',D/'inputs');shutil.copyfile(R/'edge_inputs.json',D/'edge_inputs.json')
before={}
for v in ['rc2','published','pr11']:
 with zipfile.ZipFile(R/'source-archives'/f'{v}.zip') as z:
  for n in z.namelist():
   if not (D/'sources'/v/n).resolve().is_relative_to((D/'sources'/v).resolve()):raise RuntimeError('Unsafe archive member')
  z.extractall(D/'sources'/v)
 shutil.copytree(D/'sources'/v,D/'execution'/v)
 for p in (D/'sources'/v).rglob('*'):
  if p.is_file():before[str(p.relative_to(D))]=digest(p)
 for kind in ['precedence','edges']:
  p=D/f'execution/{v}/conformance/rvr-v0/{kind}.ts'
  p.write_bytes((D/f'sources/{v}/conformance/rvr-v0/adapter.ts').read_bytes()+(R/f'harness/{kind}-{v}.ts').read_bytes())
records=[]
def run(label,args,env=None,marker=None):
 p=subprocess.run([str(x) for x in args],cwd=D,capture_output=True,timeout=600,env=env)
 (D/'logs'/f'{label}.log').write_bytes(p.stdout+p.stderr)
 records.append({'label':label,'exit':p.returncode})
 print(label,p.returncode,flush=True)
 if p.returncode:raise RuntimeError(label+' failed; inspect log')
 if marker:
  line=next(x for x in p.stdout.decode().splitlines() if x.startswith(marker))
  (D/'results'/f'{label}.json').write_text(line[len(marker):]+'\n',encoding='utf-8',newline='\n')
def semantic(x):
 # Exception rendering and local paths are not cross-platform semantics.
 if isinstance(x,list):return [semantic(y) for y in x]
 if isinstance(x,dict):return {k:semantic(v) for k,v in x.items() if k not in ('error','packageRoot')}
 return x
comparisons=[]
def compare(actual,expected=None):
 a=json.loads((D/'results'/actual).read_bytes());b=json.loads((R/'observations'/(expected or actual)).read_bytes())
 if semantic(a)!=semantic(b):raise RuntimeError('Observation mismatch: '+actual)
 comparisons.append(actual)
for mode in ['normal','repeat','optimized']:
 py=[sys.executable,'-B']+(['-O'] if mode=='optimized' else [])
 for v in ['rc2','published','pr11']:
  label=f'python-v2-{v}-{mode}'
  run(label,py+[D/'generic_worker_v2.py',v,D/'results'/f'{label}.json']);compare(label+'.json')
  if json.loads((D/f'inputs/generic-{v}.json').read_bytes())!=json.loads((R/f'inputs/generic-{v}.json').read_bytes()):raise RuntimeError('Vector drift')
  label=f'edges-py-{v}-{mode}'
  run(label,py+[D/'edge_worker.py',v,D/'results'/f'{label}.json']);compare(label+'.json')
  run(f'gate-py-{v}-{mode}',py+[D/f'sources/{v}/conformance/rvr-v0/adapter.py','--check'])
  if mode!='optimized':
   env=os.environ.copy();env.update(RESEARCH_VERSION=v,RESEARCH_INPUT=str(D/f'inputs/generic-{v}.json'),RESEARCH_EDGES=str(D/'edge_inputs.json'))
   label=f'ts-matrix-{v}-{mode}'
   run(label,['bun',D/f'execution/{v}/conformance/rvr-v0/precedence.ts','--check'],env,'RESEARCH_MATRIX=')
   compare(label+'.json',f'ts-matrix-{v}-v2-{mode}.json' if v=='rc2' else None)
   label=f'edges-ts-{v}-{mode}'
   run(label,['bun',D/f'execution/{v}/conformance/rvr-v0/edges.ts','--check'],env,'EDGE_MATRIX=');compare(label+'.json')
 for name in ['judge-protocol-rvr-v0','invinoveritas-signed-verdict-v0','invinoveritas-signed-verdict-v1','erc8281-committed-receipt-snapshot-v0']:
  label=f'external-v2-{name}-{mode}'
  run(label,py+[D/'external_profiles_v2.py',name,D/'results'/f'{label}.json']);compare(label+'.json')
run('candidate-campaign',[sys.executable,'-B',D/'run_candidate.py'])
mutants=json.loads((D/'CANDIDATE_MUTATIONS.json').read_bytes())
for x in mutants:
 expected='PASS' if x['name']=='healthy' else 'KILLED'
 if x['status']!=expected:raise RuntimeError('Candidate or mutation failure '+str(x))
 compare(f"candidate-{x['name']}-{x['mode']}.json")
for p in (R/'candidate-mutants').glob('*.py'):
 if digest(p)!=digest(D/'candidate-mutants'/p.name):raise RuntimeError('Mutant source drift')
run('rust-campaign',[sys.executable,'-B',D/'run_rust.py'])
for x in json.loads((D/'RUST_RUNS.json').read_bytes()):
 if x['exit']:raise RuntimeError('Rust failed '+str(x))
for mode in ['normal','repeat']:compare(f'rust-matrix-{mode}.json')
for name,sha in before.items():
 if digest(D/name)!=sha:raise RuntimeError('Source changed '+name)
out={'status':'RECORDED_PUBLIC_OBSERVATIONS_REPRODUCED','comparisons':comparisons,'runs':records,'candidate_mutations':mutants,'source_preservation':True,'private_author_45_and_13':'NOT_EXECUTED: private inputs excluded','external_newline_probe':'NOT_EXECUTED: requires authorized file','python':sys.version,'platform':platform.platform()}
(D/'PUBLIC_REPLAY.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8',newline='\n')
print('Public replay complete; known disagreements reproduced, not certified conformant.')
