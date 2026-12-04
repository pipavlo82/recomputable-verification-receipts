"""Verify every published unit field and the example gate's terminal stage at the same post-state."""
from differential import ABI,typ,pack,hx
from evm import *
from network import read,at,header
from eth_abi import decode,encode
from eth_utils import keccak
from witness import capture
import sys
def casecalls():
    for n in U:
        for method in ['unitOf','transitionCount']:yield n,method,E['units'],E[n]['unitId']
    yield 'interaction','interactionOf',E['gate'],E['interactionId']
def tested(acquire=False):
    h=json.loads((D/'target-header.json').read_bytes());out={}
    for name,method,to,arg in casecalls():
        a=ABI[method];types=list(map(typ,a['outputs']));call={'to':to,'data':hx(keccak(text=method+'(bytes32)')[:4])+arg[2:]}
        if acquire:
            observed=read('eth_call',[call,at()]);access=read('eth_createAccessList',[call,hex(N)],['rpc.sepolia.ethpandaops.io','sepolia.rpc.thirdweb.com','ethereum-sepolia-rpc.publicnode.com'])
            for r in access['accessList']:
                addr=r['address'].lower();ks=set(map(num,r['storageKeys']));w=loadw().get(addr)
                have={num(k) for x in (w or {}).get('proofs',[]) for k in x['slots']}
                if not w or ks-have:capture(addr,ks,h)
        else:observed=read('eth_call',[call,{'blockHash':h['hash'],'requireCanonical':True}])
        db,cov=db_for(h,loadw());rd={};v=execute(h,db,cov,call,rd);values=decode(types,v)
        need(encode(types,values)==v and hx(v)==observed,'full return mismatch '+method)
        if method=='unitOf':
            obj=dict(zip([c['name'] for c in a['outputs'][0]['components']],values[0]))
            data={k:(hx(val) if isinstance(val,bytes) else val) for k,val in obj.items() if k in E[name]}
            match=all(str(val).lower()==str(E[name][k]).lower() for k,val in data.items())
        elif method=='transitionCount':data={'transitions':values[0]};match=values[0]==E[name]['transitions']
        else:
            data=dict(zip([c['name'] for c in a['outputs'][0]['components']],[hx(v) if isinstance(v,bytes) else v for v in values[0]]))
            match=data['stage']==E['interactionStage']==4 and data['receiptHash']!='0x'+'00'*32
        out[name+' '+method]=dict(match=match,fields=data,reads={k:sorted(v) for k,v in rd.items()})
    jwrite(D/'worked.json',out);return out
if __name__=='__main__':
    r=tested('--acquire' in sys.argv);print({k:v['match'] for k,v in r.items()});sys.exit(int(not all(v['match'] for v in r.values())))
