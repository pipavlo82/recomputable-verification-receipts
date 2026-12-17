"""Offline §9.2 computation on caller-trusted, block-scoped registry reads."""
from eth_abi import encode, decode
from eth_utils import keccak
import hashlib, json

ZERO=bytes(32)
B='bytes32'
CONTEXT='uint256 uint256 uint48 address address address bytes32 bytes32 bytes32'
UNIT='bytes32 bytes32 bytes32 bytes32 bytes32 uint32 uint32 uint32 uint32 uint8 bool bool uint256[3]'
POLICY='(address,bytes32,uint48,uint8,uint8,uint8,bool,bytes32,(address,uint8)[],bytes32[],(uint256,uint48)[])'
STATEMENT='bytes32 bytes32 address uint8 uint8 uint256 uint48 uint48 uint48 uint48 uint48 uint48 uint256 bytes32 bytes32 bytes32 bytes32 bytes[]'
REF='address address bytes32 bytes32 bool bytes32 bool bytes'
ORACLE='uint8 uint8[3] bool bool bool uint8 uint32 uint48 uint256 bytes32'
class Unavailable(ValueError): pass
def need(test, reason):
    if not test: raise Unavailable(reason)
def canonical(obj):
    if isinstance(obj, dict):
        for k,v in obj.items(): canonical(k);canonical(v)
    elif isinstance(obj,list):
        for v in obj: canonical(v)
    elif obj is not None and not isinstance(obj,(str,bool)): raise ValueError("RVR JSON numbers forbidden")
    return json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
def digest(data): return hashlib.sha256(data).hexdigest()
def dec(types, data):
    values=decode(types.split(),data)
    need(encode(types.split(),values)==data,'ambiguous ABI')
    return values
def commit(types,*vals): return keccak(encode(types.split(),vals))
def hx(x):return '0x'+x.hex()
def fold(values):
    return 2 if 2 in values else 0 if not values or 0 in values else 1
def merge(matrix,masks,assessors,mixing,rule):
    size=len(matrix[0])
    def indices(axis):return [i for i in range(size) if masks[axis]>>i&1]
    def voters(axis):return [k for k,(_,axes) in enumerate(assessors) if axes>>axis&1]
    conflict=False
    def combine(values,track=True):
        nonlocal conflict
        values=[1 if v==3 else v for v in values]
        if rule==1:return next((v for v in values if v),0)
        if rule==2:return fold(values)
        if 1 in values and 2 in values:
            if track: conflict=True
            return 0
        return 2 if 2 in values else int(1 in values)
    if mixing==2:
        axes=[fold([combine([matrix[k][i] for k in voters(a)]) for i in indices(a)]) for a in range(3)]
    else:
        individual=[[fold([row[i] for i in indices(a)]) for a in range(3)] for row in matrix]
        axes=[combine([individual[k][a] for k in voters(a)],mixing==1) for a in range(3)]
        if mixing==0:
            overall=combine([fold(individual[k]) for k,(_,allowed) in enumerate(assessors) if allowed==7])
            return overall,axes,conflict
    return fold(axes),axes,conflict
def evaluate(raw,claim):
    context=dec(CONTEXT,raw['context'])
    uid,pid,pfid,root,desc,bv,cv,revision,mv,state,baseline,deprecated,masks=dec(UNIT,raw['unit'])
    chain,block,now,*contracts=context
    need(claim['policy']==hx(pid),'policy choice')
    need(claim['unit']==hx(uid) and claim['accfProfile']==hx(pfid),'unit/profile choice')
    need(claim['authorizationRevision']==str(revision),'authorization revision')
    need(claim['chain']==str(chain) and claim['block']==str(block) and claim['timepoint']==str(now),'chain/block/time')
    need(claim['registries']==list(contracts[:3]) and claim['runtimeHashes']==[hx(x) for x in contracts[3:]],'registry identities')
    (p,)=dec(POLICY,raw['policy'])
    owner,policyProfile,age,mixing,rule,states,live,content,assessors,methods,limits=p
    need(policyProfile==pfid and mixing<3 and rule<3 and 0<len(assessors)<=16,'policy shape')
    bitmap=masks[0]|masks[1]|masks[2]; count=bitmap.bit_length()
    need(0<count<=256 and bitmap==(1<<count)-1 and sum(masks)==bitmap and state in range(1,6),'profile masks or state')
    (rows,)=dec('bytes[]',raw['rows'])
    need(len(rows)==count*len(assessors),'consulted set')
    accepted=bool(states>>state&1)
    flags=(0 if baseline else 512)|(1024 if deprecated else 0)|(0 if accepted else 256)
    consulted=ZERO; support=0; matrix=[]; current=[]; traces=[]
    for k,(assessor,axes) in enumerate(assessors):
        rr=[0]*count; cc=[0]*count
        for i in range(count):
            axis=next(a for a in range(3) if masks[a]>>i&1)
            if not axes>>axis&1:continue
            sid,body=dec('bytes32 bytes',rows[k*count+i]); f=0; result=0
            if sid!=ZERO:
                unit,profile,issuer,stAxis,v,coverage,issued,start,end,expiry,revoked,authExpiry,deps,old,new,method,evidence,refs=dec(STATEMENT,body)
                need((unit,profile,issuer,stAxis)==(uid,pfid,assessor,axis) and coverage>>i&1 and v<=3 and start<=end<=issued<=now and expiry>issued and revoked<=now and evidence!=ZERO,'record binding')
                if revoked:f|=8
                if now>=expiry or (age and now>issued+age):f|=4
                if methods and method not in methods:f|=64
                if old!=new:f|=16
                if authExpiry and now>authExpiry:f|=2048
                if f==0:
                    for ref in refs:
                        adapter,source,rid,refCommit,dynamic,code,ok,ret=dec(REF,ref)
                        if not live:
                            if dynamic:f|=4096
                        elif not ok or len(ret)!=64:f|=2
                        else:
                            status,until=dec('uint256 uint256',ret)
                            if status>2 or until>=1<<48:f|=2
                            elif status==2 or (status==1 and until and until<=now):f|=32
                            elif status==0:f|=128
                if any(mask>>i&1 and now>end+limit for mask,limit in limits):f|=4
                result=v if (f & ~4096)==0 else 0
            else:need(body==b'','missing statement with body')
            rr[i]=result;cc[i]=0 if f&4096 else result
            if result in (1,3):support|=1<<i
            flags|=f
            consulted=commit('bytes32 uint256 uint256 bytes32 uint32 uint8',consulted,k,i,sid,f,result)
            traces.append([str(k),str(i),hx(sid),str(f),str(result)])
        matrix.append(rr);current.append(cc)
    overall,axes,conflict=merge(matrix,masks,assessors,mixing,rule)
    verified,_,_=merge(current,masks,assessors,mixing,rule)
    if conflict:flags|=1
    complete=overall==verified==1 and baseline and accepted
    inner=commit('bytes32 bytes32 bytes32 bytes32 bytes32 uint32 uint32 uint32 uint32 uint8 uint48',uid,pid,pfid,root,desc,bv,cv,revision,mv,state,now)
    receipt=commit('bytes32 bytes32 uint8 uint8[3] uint32',inner,consulted,overall,axes,flags)
    outcome='VERIFIED' if complete else 'REFUTED' if verified==2 and overall==2 else 'UNVERIFIABLE'
    fields=(overall,tuple(axes),complete,baseline,accepted,state,flags,now,bitmap&~support,receipt)
    return outcome,fields,traces
