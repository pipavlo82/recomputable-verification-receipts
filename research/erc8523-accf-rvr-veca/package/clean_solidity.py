"""Fresh upstream checkout from exact archive; no RPC or broadcasts."""
from pathlib import Path
import argparse,shutil,sys,subprocess as sp,tempfile,hashlib,zipfile,os,json
from collect import P,U,run
def verify(dest,forge):
    dest.mkdir(parents=True,exist_ok=False)
    for name,path in [('accf',dest),('forge-std',dest/'lib/forge-std')]:
        with zipfile.ZipFile(U/(name+'.zip')) as z:z.extractall(path)
    unix=['wsl','-d','Ubuntu','--cd',str(dest),'--exec'] if sys.platform=='win32' else []
    def cmd(args):return unix+[forge]+args
    if run('clean-forge',cmd(['test','--fuzz-seed','0x8523']),dest):return 1
    shutil.copyfile(P/'ExternalExport.t.sol',dest/'test/ExternalExport.t.sol')
    if run('clean-forge-export',cmd(['test','--match-contract','ExternalExport','-vv']),dest):return 1
    a=sorted((P/'fixtures').glob('lab-*.json'));b=sorted((dest/'deployments').glob('lab-*.json'))
    matches=len(a)==len(b)>0 and all(f.name==g.name and f.read_bytes()==g.read_bytes() for f,g in zip(a,b))
    print('Fresh Foundry fixtures byte-identical:',matches,'count',len(b))
    stored=sorted((P/'allocations').glob('allocation-*.json'))
    generated=sorted((dest/'deployments').glob('allocation-*.json'))
    allocation_ok=len(stored)==len(generated)==len(a) and all(f.name==g.name and f.read_bytes()==json.dumps(json.loads(g.read_bytes()),sort_keys=True,separators=(',',':')).encode() for f,g in zip(stored,generated))
    print('Fresh canonical allocations byte-identical:',allocation_ok,'count',len(generated))
    return int(not (matches and allocation_ok))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('dest',type=Path);ap.add_argument('--forge',default=os.environ.get('FORGE','/home/msi/.foundry/bin/forge' if sys.platform=='win32' else 'forge'));args=ap.parse_args()
    sys.exit(verify(args.dest.resolve(),args.forge))
