"""Each counterexample is a materialized input file. A harness error is INVALID, never KILLED."""
from evm import *
from differential import accf,verify,pack
from proofs import verify_one
from trie.exceptions import BadTrieProof
from eth_abi import decode
from eth_utils import keccak
from hashlib import sha256
from copy import deepcopy
from pathlib import Path
import tempfile
H=json.loads((D/'target-header.json').read_bytes())
W=loadw();unit='alpha';addr=E['statements'].lower();ext=E['referenceAsfBindings'].lower()
original=json.loads((D/'exports/alpha.json').read_bytes())
expected=json.loads((D/'views/alpha.json').read_bytes())['return']
def flip(s):
    value=bytearray(ub(s));value[-1]^=1;return hx(bytes(value))
def state_run(h,w):
    db,cov=db_for(h,w)
    return hx(execute(h,db,cov,callargs(unit)))
def evaluator(x):return verify(unit,x['claim'],{k:ub(v) for k,v in x['raw'].items()})
def run():
    results={};fixtures=D/'mutants';fixtures.mkdir(exist_ok=True)
    def check(name,base,mut,test,expected_ex=(),reason=None,semantic=None):
        p=fixtures/(name+'.json');jwrite(p,mut);changed=json.loads(p.read_bytes())
        digest=lambda x:sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        rec=dict(originalSha256=digest(base),mutatedSha256=digest(changed),fileSha256=sha256(p.read_bytes()).hexdigest())
        try:
            if rec['originalSha256']==rec['mutatedSha256']:raise RuntimeError('no physical change')
            if test(base) is not True:raise RuntimeError('unhealthy baseline')
            rec['healthy']=True
            try:
                v=test(changed)
                rec['classification']='KILLED' if semantic and semantic(v) else 'SURVIVED';rec['observed']=v
            except expected_ex as exc:
                rec['observed']=type(exc).__name__+': '+str(exc)[:200]
                rec['classification']='KILLED' if reason is None or reason in str(exc) else 'INVALID'
            if test(base) is not True:raise RuntimeError('restoration failed')
            rec['restored']=True
        except Exception as exc:rec.update(classification='INVALID',error=repr(exc)[:240])
        results[name]=rec;print(name,rec['classification'],flush=True)
    for key in ('stateRoot','hash'):
        m=dict(H);m[key]=flip(H[key]);check('wrong-'+key,H,m,lambda h:(anchor(h) or True),(ValueError,),'target header hash')
    record=next(r for r in W[ext]['proofs'] if r['slots'])
    def trie(x,h=H):verify_one(h,ext,list(map(num,x['slots'])),x['proof'],ub(W[ext]['code']),{});return True
    m=deepcopy(record);node=m['proof']['storageProof'][0]['proof'];node[-1]=flip(node[-1])
    check('altered-storage-node',record,m,trie,(BadTrieProof,))
    m=deepcopy(record);m['proof']['codeHash']=flip(m['proof']['codeHash']);check('counterfeit-codeHash',record,m,trie,(ValueError,),'account/code preimage')
    check('altered-runtime-bytes',W[ext]['code'],flip(W[ext]['code']),lambda code:(verify_one(H,ext,list(map(num,record['slots'])),record['proof'],ub(code),{}) or True),(ValueError,),'account/code preimage')
    root=H['stateRoot'];check('wrong-trie-root',root,flip(root),lambda x:(trie(record,dict(H,stateRoot=x))),(BadTrieProof,))
    observed=json.loads((D/'evm-results.json').read_bytes())['alpha']['reads'];ks=observed[ext];key=ks[0]
    m=deepcopy(W[ext])
    for r in m['proofs']:
        r['slots']=[s for s in r['slots'] if num(s)!=num(key)]
        r['proof']['storageProof']=[x for x in r['proof']['storageProof'] if num(x['key'])!=num(key)]
    check('omitted-consumed-slot',W[ext],m,lambda record:state_run(H,dict(W,**{ext:record}))==expected,(Gap,),key)
    check('missing-external-registry',sorted(W),sorted(set(W)-{ext}),lambda keys:state_run(H,{a:W[a] for a in keys})==expected,(Gap,),ext)
    for key,mut in [('policy',flip(original['claim']['policy'])),('authorizationRevision',str(int(original['claim']['authorizationRevision'])+1))]:
        m=deepcopy(original);m['claim'][key]=mut
        check('wrong-'+key,original,m,lambda x:evaluator(x)['fullReturnMatch'],(accf.Unavailable,), 'policy choice' if key=='policy' else 'authorization revision')
    prior=json.loads((D/'adjacent.json').read_bytes());need(prior['block']['hash']==H['parentHash'],'adjacent block')
    verify_one(prior['block'],addr,[],prior['proof'],ub(prior['code']),{})
    base=deepcopy(W[addr]['proofs'][0]);m=dict(base,proof=prior['proof'],slots=[])
    check('predecessor-proof-under-target-root',base,m,lambda r:(verify_one(H,addr,list(map(num,r['slots'])),r['proof'],ub(W[addr]['code']),{}) or True),(BadTrieProof,))
    m=deepcopy(original);rows=list(accf.dec('bytes[]',ub(m['raw']['rows']))[0]);done=False
    for i,x in enumerate(rows):
        sid,body=accf.dec('bytes32 bytes',x)
        if not body:continue
        s=list(accf.dec(accf.STATEMENT,body));refs=list(s[-1])
        for j,rr in enumerate(refs):
            ref=list(accf.dec(accf.REF,rr))
            if ref[4] and ref[6] and accf.dec('uint256 uint256',ref[7])[0]==1:
                ref[7]=pack('uint256 uint256',2,0);refs[j]=pack(accf.REF,*ref);s[-1]=refs;rows[i]=pack('bytes32 bytes',sid,pack(accf.STATEMENT,*s));done=True;break
        if done:break
    need(done,'no supported live evidence');m['raw']['rows']=hx(pack('bytes[]',rows))
    def dynamic(x):
        out=evaluator(x)
        if out['fullReturnMatch'] and out['computed']['cellComplete']:return True
        return dict(receipt=out['computed']['receipt'],flags=out['computed']['flags'],complete=out['computed']['cellComplete'],oracleMatch=out['fullReturnMatch'])
    check('changed-dynamic-evidence',original,m,dynamic,semantic=lambda x:isinstance(x,dict) and x['flags']&32 and not x['complete'] and not x['oracleMatch'])
    return results
if __name__=='__main__':
    import sys
    r=run();jwrite(D/'controls.json',r);sys.exit(int(any(x['classification']!='KILLED' for x in r.values())))
