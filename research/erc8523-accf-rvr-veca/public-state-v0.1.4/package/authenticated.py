"""Offline export construction from authenticated getters, plus online witness acquisition when requested."""
import differential as df
from evm import *
from network import rpc,at,header,read
from witness import capture
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict
import sys,threading,os
def acquire():
    h=header();db,cov=db_for(h,loadw());seen={}
    for fp in sorted((D/'rpc').glob('*/eth_call-*.json')):
        r=json.loads(fp.read_bytes())
        if isinstance(r.get('answer',{}).get('result'),str) and r['params'][1]==at():
            call=r['params'][0];seen[json.dumps(call,sort_keys=True)]=call
    def investigate(c):
        try:execute(h,db,cov,c,gas=200000 if 'from' in c else 30000000);return {}
        except Gap:
            result=read('eth_createAccessList',[c,hex(N)],['sepolia.rpc.thirdweb.com','rpc.sepolia.ethpandaops.io','sepolia.gateway.tenderly.co','ethereum-sepolia-rpc.publicnode.com'])
            need('error' not in result,'access list execution error');return {r['address'].lower():list(map(num,r['storageKeys'])) for r in result['accessList']}
    def safe(c):
        try:return investigate(c),None
        except Exception as e:return {},[c,str(e)[:400]]
    with ThreadPoolExecutor(4) as ex:rs=list(ex.map(safe,seen.values()))
    union=defaultdict(set);errors=[]
    for acc,err in rs:
        if err:errors.append(err)
        for a,ks in acc.items():union[a].update(ks)
    addrs=[]
    for a,ks in union.items():
        if ub(a) not in cov or ks-cov.get(ub(a),set()):addrs.append(capture(a,ks,h))
    jwrite(D/'getter-acquisition.json',dict(calls=len(seen),additions=addrs,errors=errors))
def run(w=None):
    h=json.loads((D/'target-header.json').read_bytes());db,cov=db_for(h,w if w is not None else loadw());seen={};calls=set();lock=threading.Lock()
    def offline(method,args,hosts=None):
        if args[1]!={'blockHash':h['hash'],'requireCanonical':True}:raise ValueError('unbound getter')
        if method=='eth_getCode':
            a=args[0].lower();need(ub(a) in cov,'missing account '+a)
            return (w if w is not None else witness)[a]['code']
        if method!='eth_call':raise ValueError('unexpected method')
        c=args[0];local={};ret=execute(h,db,cov,c,local,200000 if 'from' in c else 30000000)
        with lock:
            calls.add(json.dumps(c,sort_keys=True))
            for a,ks in local.items():seen.setdefault(a,set()).update(ks)
        return hx(ret)
    witness=w if w is not None else loadw()
    saved=df.read,df.header,df.at
    df.read=offline;df.header=lambda:h;df.at=lambda:{'blockHash':h['hash'],'requireCanonical':True}
    rows={}
    try:
        for n in U:
            df.getter.cache_clear();df.codehash.cache_clear()
            try:
                claim,raw=df.gather(n);file=json.loads((D/'exports'/(n+'.json')).read_bytes())
                match=claim==file['claim'] and {k:hx(v) for k,v in raw.items()}==file['raw']
                result=df.verify(n,claim,raw);rows[n]=dict(allExportBytesMatch=match,fullReturnMatch=result['fullReturnMatch'],receiptMatch=result['publishedReceiptMatch'],status=result['outcome'])
            except Exception as exc:rows[n]=dict(error=type(exc).__name__+': '+str(exc))
            print('authenticated',n,rows[n],flush=True)
    finally:
        df.read,df.header,df.at=saved;df.getter.cache_clear();df.codehash.cache_clear()
    return dict(units=rows,calls=len(calls),reads={a:sorted(ks) for a,ks in seen.items()})
if __name__=='__main__':
    if '--collect' in sys.argv:acquire()
    jwrite(D/'authenticated-getters.json',run())
