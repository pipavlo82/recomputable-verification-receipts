"""Physical disk copies. Only well-formed returned observations can kill."""
from pathlib import Path
import argparse,hashlib,json,shutil,subprocess,sys,tempfile
from concurrent.futures import ThreadPoolExecutor
P=Path(__file__).resolve().parent
# name, target file, exact old/new bytes, independent witness
M=[
('revocation','accf','if revoked:f|=8','if False:f|=8','revoked-negative'),
('expiry_inclusive','accf','now>=expiry','now>expiry','expiry-at'),
('issued_age_boundary','accf','now>issued+age','now>=issued+age','age-at'),
('window_boundary','accf','now>end+limit','now>=end+limit','window-at'),
('widest_limit','accf','if any(mask>>i&1 and now>end+limit for mask,limit in limits):','if limits and now>end+max(lim for _,lim in limits):','window-after'),
('grant_expiry_boundary','accf','now>authExpiry','now>=authExpiry','grant-at'),
('dependency_match','accf','if old!=new:f|=16','if False:f|=16','revision-changed'),
('revision_receipt','accf','desc,bv,cv,revision,mv,state,now)','desc,bv,cv,0,mv,state,now)','complete'),
('snapshot_as_current','accf','cc[i]=0 if f&4096 else result','cc[i]=result','snapshot'),
('unsupported_probe_as_support','accf','if status==2 or (status==1','if False or (status==1','live-lapsed'),
('error_as_refutation','accf',"if verified==2 and overall==2 else","if (verified==2 and overall==2) or flags&2 else",'live-error'),
('pending_as_refutation','accf','if verified==2 and overall==2 else','if overall in (0,2) else','missing'),
('snapshot_negative_as_current','accf','if verified==2 and overall==2 else','if overall==2 else','snapshot-negative'),
('consulted_index','accf','consulted,k,i,sid,f,result','consulted,k,0,sid,f,result','complete'),
('conflict_first_wins','accf','if rule==1:return next','if rule in (0,1):return next','axis-conflict'),
('policy_selection','accf',"need(claim['policy']==hx(pid),'policy choice')","need(True,'policy choice')",'@selector_policy'),
('chain_selection','accf',"claim['chain']==str(chain) and ","",'@selector_chain'),
('caller_authorization_revision','accf',"need(claim['authorizationRevision']==str(revision),","need(True,",'@selector_authorizationRevision'),
('capture_integrity','engine',"need(esid==trust['readsetDigest'] and esid==claim['captureDigest'],","need(True,",'@dynamic_read_from_other_state'),
('authorization_from_receipt_alone','veca',"'authorized': status == V","'authorized': core['consumer_status'] == V",'!verified_receipt_bytes_without_action_contract'),
('allocation_runtime_binding','engine',"code.startswith('0x') and hx(keccak(bytes.fromhex(code[2:])))==expected_code","True",'@registry_runtime_disagrees_with_state'),
]
def sha(b):return hashlib.sha256(b).hexdigest()
def obs(dest,witness):
    if witness.startswith('!'):
        # Import a single physically altered VECA source tree; never touch the pinned ZIP.
        code="""import sys,json,base64
from pathlib import Path
sys.path.insert(0,str(Path('veca').resolve()))
from src.erc8404.cases import base
from src.erc8404.engine import decide
c=base();c['contract_bytes']=None
v=decide(c,'C');print(json.dumps({'pass':v['rvr']['verificationOutcome']=='VERIFIED' and not v['authorized'],'status':v['status'],'authorization':v['authorized']}))
"""
    elif witness.startswith('@'):
        code="import controls,json;print(json.dumps(controls.run()["+repr(witness[1:])+"]))"
    else:
        code="import replay,json;print(json.dumps(replay.suite(one="+repr(witness)+")["+repr(witness)+"]))"
    p=subprocess.run([sys.executable,'-B','-c',code],cwd=dest,capture_output=True)
    try: obj=json.loads(p.stdout) if p.returncode==0 else None
    except ValueError:obj=None
    return {'exit':p.returncode,'observation':obj,'stderr':p.stderr.decode(errors='replace')}
def run_one(item):
    name,module,old,new,witness=item
    with tempfile.TemporaryDirectory(prefix='accf-mut-') as temp:
        d=Path(temp)
        if module=='veca':
            import zipfile
            with zipfile.ZipFile(P/'upstream/veca.zip') as z:z.extractall(d/'veca')
            f=d/'veca/src/erc8404/engine.py'
        else:
            for n in ('profile','fixtures','allocations'):shutil.copytree(P/n,d/n)
            for n in ('replay.py','controls.py','caller-selections.json','PROFILE_SHA256'):shutil.copyfile(P/n,d/n)
            f=d/'profile'/(module+'.py')
        initial=f.read_bytes();o=old.encode();n=new.encode()
        record={'id':name,'module':module,'old':old,'new':new,'witness':witness,'initial':sha(initial)}
        if initial.count(o)!=1 or o==n:return {**record,'classification':'INVALID'}
        healthy=obs(d,witness);f.write_bytes(initial.replace(o,n));after=sha(f.read_bytes())
        changed=obs(d,witness);f.write_bytes(initial);restored=obs(d,witness)
        def value(r): return (r['observation'] or {}).get('pass')
        valid=after!=sha(initial) and sha(f.read_bytes())==sha(initial) and value(healthy) is True and healthy==restored
        status='KILLED' if valid and value(changed) is False else 'SURVIVED' if valid and value(changed) is True else 'INVALID'
        return {**record,'physicalDigest':after,'restoredDigest':sha(f.read_bytes()),'healthy':healthy,'changed':changed,'restored':restored,'classification':status}
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--out',type=Path);a.add_argument('--initial',action='store_true');o=a.parse_args()
    campaign=[(*m[:-1],'revision-changed') if m[0]=='revision_receipt' and not o.initial else m for m in M if not (o.initial and m[0]=='allocation_runtime_binding')]
    with ThreadPoolExecutor(4) as pool:records=list(pool.map(run_one,campaign))
    counts={k:sum(x['classification']==k for x in records) for k in ('KILLED','SURVIVED','INVALID','EQUIVALENT','NOT_TESTED')}
    print(counts,[(x['id'],x['classification']) for x in records if x['classification']!='KILLED'])
    if o.out:o.out.write_bytes((json.dumps({'counts':counts,'mutations':records},indent=2,sort_keys=True)+'\n').encode())
    sys.exit(int(counts['KILLED']!=len(campaign)))
