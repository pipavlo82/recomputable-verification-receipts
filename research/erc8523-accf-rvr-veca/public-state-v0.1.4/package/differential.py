"""Reconstruct export ABI from historical getters; never read evaluate() to build evaluator inputs."""
from network import *
from headers import anchor,b
from views import U
import zipfile,types
from eth_utils import keccak
from eth_abi import encode,decode
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
archive=D/'source/historical-profile.zip'
def historical():
    if hashlib.sha256(archive.read_bytes()).hexdigest()!='1244c32c27260fa2dce0483b00eaafa21eef760f7578af1c1dcc389c2fc9da91':raise ValueError('historical package pin')
    with zipfile.ZipFile(archive) as z:source=z.read('profile/accf.py')
    mod=types.ModuleType('frozen_accf');exec(compile(source,'historical/profile/accf.py','exec'),mod.__dict__);return mod
accf=historical()
ABI={x['name']:x for p in (D/'source').glob('*.abi.json') for x in json.loads(p.read_bytes()) if x.get('type')=='function'}
def typ(x):return '('+','.join(map(typ,x['components']))+')'+x['type'][5:] if x['type'].startswith('tuple') else x['type']
def hx(x):return '0x'+x.hex()
@lru_cache(None)
def getter(a,name,*args,sender=None):
    abi=ABI[name];ins=list(map(typ,abi['inputs']));sel=keccak(text=name+'('+','.join(ins)+')')[:4];payload=sel+encode(ins,args);call={'to':a,'data':hx(payload)}
    if sender:call.update({'from':sender,'gas':hex(200000+21000+sum(16 if v else 4 for v in payload))})
    raw=b(read('eth_call',[call,at()],['ethereum-sepolia-rpc.publicnode.com','sepolia.gateway.tenderly.co','sepolia.rpc.thirdweb.com']))
    outs=list(map(typ,abi['outputs']));vals=decode(outs,raw)
    if encode(outs,vals)!=raw:raise ValueError('noncanonical '+name)
    return raw,vals
def struct(a,method,*args):
    _,(vals,)=getter(a,method,*args);return dict(zip([i['name'] for i in ABI[method]['outputs'][0]['components']],vals,strict=True))
@lru_cache(None)
def codehash(a):return keccak(b(read('eth_getCode',[a,at()],['sepolia.rpc.thirdweb.com','ethereum-sepolia-rpc.publicnode.com','sepolia.gateway.tenderly.co'])))
def pack(t,*x):return encode(t.split(),x)
def gather(n):
    u,pf,p=map(b,[E[n]['unitId'],E['profileId'],E['policyId']]);unit,profile,st=[E[k] for k in ('units','profiles','statements')]
    h=header();anchor(h);now=int(h['timestamp'],16)
    uu=struct(unit,'unitOf',u);pp=struct(profile,'profileOf',pf);po=struct(st,'policyOf',p)
    identities=list(map(str.lower,(unit,profile,st)));hh=list(map(codehash,identities))
    claim=dict(policy=hx(p),unit=hx(u),accfProfile=hx(pf),authorizationRevision=str(uu['authorizationRevision']),chain=str(E['chainId']),block=str(N),timepoint=str(now),registries=identities,runtimeHashes=list(map(hx,hh)))
    context=pack(accf.CONTEXT,E['chainId'],N,now,*identities,*hh)
    data=pack(accf.UNIT,u,p,pf,*[uu[k] for k in ('manifestRoot','descriptorHash','boundaryVersion','controlVersion','authorizationRevision','manifestVersion','state')],pp['baseline'],pp['deprecated'],pp['axisMasks'])
    def row(pair):
        a,i=pair
        _,(sid,)=getter(st,'latestOf',u,pf,a,i)
        if sid==bytes(32):return pack('bytes32 bytes',sid,b'')
        s=struct(st,'statementOf',sid);_,(refs,)=getter(st,'evidenceOf',sid);reads=[]
        for adapter,src,rid,com,dyn in refs:
            ok=False;ret=b''
            if po['liveEvidence']:
                ret,_=getter(adapter,'probe',unit,u,src,rid,com,sender=st);ok=True
            reads.append(pack(accf.REF,adapter,src,rid,com,dyn,codehash(adapter),ok,ret))
        _,(dep,)=getter(unit,'dependencyDigest',u,s['dependencies'])
        keys='unitId profileId assessor axis result coverage issuedAt observedFrom observedTo validUntil revokedAt authorizationExpiry dependencies dependencyDigest'.split()
        rec=pack(accf.STATEMENT,*[s[k] for k in keys],dep,s['methodId'],s['evidenceHash'],reads)
        return pack('bytes32 bytes',sid,rec)
    items=[(a,i) for a,_ in po['assessors'] for i in range(pp['count'])]
    with ThreadPoolExecutor(5) as ex:rows=list(ex.map(row,items))
    raw={'unit':data,'context':context,'policy':getter(st,'policyOf',p)[0],'rows':pack('bytes[]',rows)}
    return claim,raw
def verify(n,claim,raw):
    rt=b(json.loads((D/'views'/(n+'.json')).read_bytes())['return']);out,values,trace=accf.evaluate(raw,claim);calc=pack(accf.ORACLE,*values)
    dep=E[n];fields=dict(zip('overall axes cellComplete baseline stateAccepted state flags timepoint open receipt'.split(),values));fields['receipt']=hx(fields['receipt'])
    return dict(unit=n,computed=fields,outcome=out,fullReturnMatch=calc==rt,publishedReceiptMatch=fields['receipt']==dep['receipt'],publishedFieldsMatch=all(fields[k]==dep[k] for k in ('overall','cellComplete','state','flags','open')),consulted=len(trace),pythonReturn=hx(calc),solidityReturn=hx(rt))
def replay(acquire):
    rows={}
    for n in U:
        try:
            f=D/'exports'/(n+'.json')
            if acquire and not f.exists():
                claim,raw=gather(n);jwrite(f,dict(claim=claim,raw={k:hx(v) for k,v in raw.items()}))
            d=json.loads(f.read_bytes());rows[n]=verify(n,d['claim'],{k:b(v) for k,v in d['raw'].items()})
        except Exception as exc:rows[n]={'error':type(exc).__name__+': '+str(exc)[:450]}
        print(n,rows[n].get('fullReturnMatch'),rows[n].get('error',''),flush=True);jwrite(D/'differential.json',rows)
    return rows
if __name__=='__main__':
    import sys
    replay('--acquire' in sys.argv)
