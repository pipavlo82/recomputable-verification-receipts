"""Restore captured account code/storage in a fresh test VM; needs no network."""
import argparse,json,pathlib,shutil,sys,tempfile,zipfile
from collect import P,U,A,run
from hashlib import sha256
def copy_allocs():
    dest=P/'allocations';dest.mkdir(exist_ok=True)
    for f in (A/'deployments').glob('allocation-*.json'):
        val=json.loads(f.read_bytes())
        out=json.dumps(val,sort_keys=True,ensure_ascii=True,separators=(',',':')).encode()
        (dest/f.name).write_bytes(out)
def execute(dest,forge):
    dest.mkdir(parents=True,exist_ok=False)
    with zipfile.ZipFile(U/'accf.zip') as z:z.extractall(dest)
    with zipfile.ZipFile(U/'forge-std.zip') as z:z.extractall(dest/'lib/forge-std')
    for sub in ('fixtures','allocations'):
        for f in (P/sub).glob('*.json'):shutil.copyfile(f,dest/'deployments'/f.name)
    names=sorted(f.stem[4:] for f in (P/'fixtures').glob('lab-*.json'))
    (dest/'deployments/replay-names.json').write_bytes(json.dumps({'cases':names}).encode())
    shutil.copyfile(P/'StateReplay.t.sol',dest/'test/StateReplay.t.sol')
    unix=['wsl','-d','Ubuntu','--cd',str(dest),'--exec'] if sys.platform=='win32' else []
    return run('allocation-evm-replay',unix+[forge,'test','--match-contract','StateReplay','-vv'],dest)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('dest',type=pathlib.Path);a.add_argument('--collect',action='store_true');a.add_argument('--forge',default='/home/msi/.foundry/bin/forge' if sys.platform=='win32' else 'forge');o=a.parse_args()
    if o.collect:copy_allocs()
    sys.exit(execute(o.dest.resolve(),o.forge))
