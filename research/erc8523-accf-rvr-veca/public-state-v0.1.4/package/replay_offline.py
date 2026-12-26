"""Validate every sealed file, then regenerate the results in a scratch copy."""
from pathlib import Path
import hashlib,json,shutil,tempfile,sys,os,subprocess,zipfile
p=Path(__file__).resolve().parent
def guard(v,m):
    if not v:raise ValueError(m)
def manifest():
    lines=(p/'SHA256SUMS').read_text(encoding='utf8').splitlines();declared=set()
    for l in lines:
        h,n=l.split('  ',1);f=(p/n).resolve()
        guard(f.is_relative_to(p) and n not in declared,'manifest path')
        guard(hashlib.sha256(f.read_bytes()).hexdigest()==h,n);declared.add(n)
    files={f.relative_to(p).as_posix() for f in p.rglob('*') if f.is_file() and '__pycache__' not in f.parts and f.name!='SHA256SUMS'}
    guard(files==declared,'manifest file set');return len(lines)
def child():
    def hook(event,args):
        if event in ('socket.connect','socket.connect_ex','socket.getaddrinfo','socket.sendto'):raise PermissionError('offline replay: '+event)
    sys.addaudithook(hook)
    from network import D,E,N,jwrite
    from differential import replay as df,accf
    from transactions import audit
    from evm import verify as evm
    from authenticated import run as getters
    from worked import tested
    from deployment import inspect
    from authorization import run as veca
    from controls import run as controls
    from headers import anchor
    from proofs import verify_one,ub
    def get(n):return json.loads((D/n).read_bytes())
    wanted=get('source/pins.json')
    for n in ['evidence.json','transactions.json']:
        raw=(D/'source'/n).read_bytes();guard(hashlib.sha256(raw).hexdigest()==wanted[n]['sha256'],'source digest '+n)
        guard(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==wanted[n]['gitBlob'],'git blob '+n)
    with zipfile.ZipFile(D/'source/historical-profile.zip') as z:
        guard(hashlib.sha256(accf.canonical(json.loads(z.read('profile/verification-profile.json')))).hexdigest()=='16577c534edaba05fc7f8685c98b6d967e989b2f25f14423f48d80088d56f1b2','frozen identity')
    audit();tx=get('transaction-audit.json');guard(tx['parentLinksToPin'] and tx['verified']==tx['trieVerified']==57,'transactions')
    r=evm();guard(len(r)==4 and all(x['status']=='MATCH' for x in r.values()),'native EVM')
    exported=df(False);guard(all(x['fullReturnMatch'] and x['publishedFieldsMatch'] and x['publishedReceiptMatch'] for x in exported.values()),'Python replay')
    g=getters();guard(len(g['units'])==4 and all(x['fullReturnMatch'] and x['receiptMatch'] and x['allExportBytesMatch'] for x in g['units'].values()),'offline getter bytes');jwrite(D/'authenticated-getters.json',g)
    fields=tested();guard(len(fields)==9 and all(x['match'] for x in fields.values()),'worked cases')
    dep=inspect();guard(len(dep['calls'])==57,'deployment')
    neg=controls();guard(len(neg)==12 and all(x['classification']=='KILLED' and x['healthy'] and x['restored'] for x in neg.values()),'physical controls');jwrite(D/'controls.json',neg)
    a=veca();guard(len(a)==5 and all(x['passCheck'] for x in a.values()),'authorization');jwrite(D/'veca.json',a)
    import runpy
    runpy.run_path(str(p/'beacon.py'),run_name='__main__')
    bc=get('header-trust.json');guard(len(bc)==2 and all(x.get('bidBlockHashMatches') and x['headerSszMatches'] for x in bc),'beacon API evidence')
    print('PASS target-relative state, 57 transaction and receipt inclusions, 4 native evaluations, 4 Python results, 9 state getters, 12 negative controls, 5 VECA controls. Production HOLD.')
if __name__=='__main__':
    if '--child' in sys.argv:child()
    else:
        count=manifest();print('Manifest verified',count,flush=True)
        with tempfile.TemporaryDirectory(prefix='accf-replay-') as tmp:
            w=Path(tmp)/'run';shutil.copytree(p,w,ignore=shutil.ignore_patterns('__pycache__'))
            deny=Path(tmp)/'offline.cjs';deny.write_text("const stop=()=>{throw Error('offline replay')};require('node:net').Socket.prototype.connect=stop;require('node:dgram').Socket.prototype.send=stop;require('node:dns').lookup=stop;\n",encoding='utf8')
            env=dict(os.environ,ACCF_OFFLINE='1',PYTHONDONTWRITEBYTECODE='1',NODE_OPTIONS='--require="'+deny.as_posix()+'"')
            subprocess.run([sys.executable,*(['-O'] if sys.flags.optimize else []),str(w/'replay_offline.py'),'--child'],check=True,env=env,cwd=w)
            for name in ('transaction-audit','evm-results','authenticated-getters','differential','worked','deployment-audit','veca','controls','header-trust'):
                file=Path('data')/(name+'.json');guard((p/file).read_bytes()==(w/file).read_bytes(),'nondeterministic '+name)
            print('Nine regenerated result files match byte for byte.',flush=True)
