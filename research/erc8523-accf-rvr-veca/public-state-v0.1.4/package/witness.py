from proofs import *
def required():
    acc={}
    for f in sorted((D/'access').glob('*.json')):
        for a,ks in json.loads(f.read_bytes()).items():acc.setdefault(a.lower(),set()).update(map(num,ks))
    for k in ('units','profiles','statements','gate','adapter8419','adapter8468','adapter8490','referenceKya','referenceKyaSchemes','referenceMeditation','referenceAsfBindings','referenceAsfSpecifications'):acc.setdefault(E[k].lower(),set())
    acc.setdefault('0x'+'00'*20,set())
    return acc
def capture(a,keys,h):
    out=D/'witness'/(a+'.json');keys=set(keys);db={};records=[];seen=set()
    if out.exists():
        saved=json.loads(out.read_bytes());code=ub(saved['code'])
        for rec in saved['proofs']:
            ks=list(map(num,rec['slots']));verify_one(h,a,ks,rec['proof'],code,db);seen.update(ks);records.append(rec)
    else:
        code=ub(read('eth_getCode',[a,at()],['sepolia.rpc.thirdweb.com','ethereum-sepolia-rpc.publicnode.com','sepolia.gateway.tenderly.co']))
    for fp in (D/'rpc').glob('*/eth_getProof-*.json'):
        x=json.loads(fp.read_bytes());target,ks,block=x['params'];pr=x.get('answer',{}).get('result')
        if not pr or target.lower()!=a or block not in (hex(N),at()):continue
        ks=list(map(num,ks))
        if records and not set(ks)-seen:continue
        verify_one(h,a,ks,pr,code,db);seen.update(ks);records.append(dict(host=x['host'],blockHash=h['hash'],slots=list(map(q32,ks)),proof=pr))
    def save():
        if records:jwrite(out,dict(address=a,code=hx(code),proofs=records))
    save();missing=sorted(keys-seen);chunks=[missing[i:i+48] for i in range(0,len(missing),48)] or ([[]] if not records else [])
    errors=[]
    for chunk in chunks:
        for host,tag in [('rpc.sepolia.ethpandaops.io',hex(N)),('sepolia.rpc.thirdweb.com',at()),('ethereum-sepolia.gateway.tatum.io',hex(N)),('ethereum-sepolia.gateway.tenderly.co',hex(N)),('sepolia.gateway.tenderly.co',hex(N))]:
            try:
                pr=rpc(host,'eth_getProof',[a,list(map(q32,chunk)),tag],18)
                verify_one(h,a,chunk,pr,code,db);records.append(dict(host=host,blockHash=h['hash'],slots=list(map(q32,chunk)),proof=pr));seen.update(chunk);save();break
            except Exception as exc:errors.append([host,type(exc).__name__,str(exc)[:120]])
    return dict(address=a,required=len(keys),proved=len(keys&seen),present=bool(records),missing=list(map(q32,sorted(keys-seen))),errors=errors)
if __name__=='__main__':
    h=header();items=required();allrows=[]
    for a,ks in sorted(items.items(),key=lambda i:len(i[1]),reverse=True):
        try:row=capture(a,ks,h)
        except Exception as exc:row=dict(address=a,required=len(ks),error=str(exc)[:230])
        allrows.append(row);jwrite(D/'coverage.json',allrows);print(a,row.get('proved'),len(ks),flush=True)
