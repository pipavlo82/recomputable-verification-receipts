import shutil,sys,subprocess,json,os
from pathlib import Path
R=Path(__file__).resolve().parent;D=R/'execution/rust-reviewer';shutil.copytree(R/'sources/published/review/rc2-independent-rust',D,dirs_exist_ok=True)
rows=[]
def run(label,cmd,env=None):
 p=subprocess.run(list(map(str,cmd)),cwd=R,capture_output=True,timeout=240,env=env);(R/'logs'/(label+'.stdout')).write_bytes(p.stdout);(R/'logs'/(label+'.stderr')).write_bytes(p.stderr);rows.append(dict(label=label,exit=p.returncode));print(label,p.returncode,flush=True)
 if 'matrix' in label and p.returncode==0:
  line=next(x for x in p.stdout.decode().splitlines() if x.startswith('RESEARCH_MATRIX='));(R/'results'/(label+'.json')).write_text(line.split('=',1)[1]+'\n',encoding='utf-8',newline='\n')
for mode in ['normal','repeat']:run('rust-gate-'+mode,['cargo','run','--locked','--manifest-path',D/'Cargo.toml','--','--package-root',R/'sources/rc2'])
p=D/'src/main.rs';p.write_bytes(p.read_bytes()+(R/'rust_probe.rs').read_bytes())
env=os.environ.copy();env['RESEARCH_INPUT']=str(R/'inputs/generic-rc2.json')
for mode in ['normal','repeat']:run('rust-matrix-'+mode,['cargo','test','--locked','--manifest-path',D/'Cargo.toml','research_precedence','--','--nocapture'],env)
(R/'RUST_RUNS.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf-8',newline='\n')
