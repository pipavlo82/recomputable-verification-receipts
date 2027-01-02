"""Run in a disposable upstream checkout. 'lab' installs only the extra test."""
import shutil, sys
from collect import A,P,run
prefix=['wsl','-d','Ubuntu','--cd',str(A),'--exec'] if sys.platform=='win32' else []
import os
forge=os.environ.get('FORGE','/home/msi/.foundry/bin/forge' if sys.platform=='win32' else 'forge')
def call(n,*args): return run(n,prefix+list(args),A)
if sys.argv[1]=='baseline':
    if call('forge-setup','bash','scripts/setup.sh'): sys.exit(1)
    call('forge-std-pin','git','-C','lib/forge-std','rev-parse','HEAD')
    call('forge-version',forge,'--version')
    sys.exit(call('forge-suite',forge,'test','--fuzz-seed','0x8523','--no-match-contract','ExternalExport'))
if sys.argv[1]=='lab':
    shutil.copyfile(P/'ExternalExport.t.sol',A/'test/ExternalExport.t.sol')
    code=call('forge-export',forge,'test','--match-contract','ExternalExport','-vv')
    if code==0:
        for f in (A/'deployments').glob('lab-*.json'):
            (P/'fixtures').mkdir(exist_ok=True)
            shutil.copyfile(f,P/'fixtures'/f.name)
    sys.exit(code)
