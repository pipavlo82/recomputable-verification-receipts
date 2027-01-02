"""Deployment identities, phase labels, authenticated interaction logs and dependency inventory."""
from differential import ABI,typ
from evm import *
from headers import require
from network import read
from eth_abi import decode
from eth_utils import keccak
import rlp
def inspect():
    s=D/'source';txs=json.loads((D/'transaction-audit.json').read_bytes());need(txs['trieVerified']==57 and txs['parentLinksToPin'],'receipt trie prerequisite')
    hs={int(r['number'],16):r['hash'] for r in txs['headers']};rows=json.loads((s/'transactions.json').read_bytes())['transactions'];labels={k:v.lower() for k,v in E.items() if isinstance(v,str) and len(v)==42}
    named=dict(zip('ACCFUnitRegistry ACCFProfileRegistry ACCFStatementRegistry ACCFAdapter8419 ACCFAdapter8468 ACCFAdapter8490 ACCFInteractionGate'.split(),[labels[k] for k in 'units profiles statements adapter8419 adapter8468 adapter8490 gate'.split()]))
    selectors={}
    for f in s.glob('*.abi.json'):
        for x in json.loads(f.read_bytes()):
            if x.get('type')=='function':selectors.setdefault(x['name'],set()).add(hx(keccak(text=x['name']+'('+','.join(map(typ,x['inputs']))+')')[:4]))
    abi=json.loads((s/'ACCFInteractionGate.abi.json').read_bytes())
    events={hx(keccak(text=x['name']+'('+','.join(map(typ,x['inputs']))+')')):x for x in abi if x['type']=='event'}
    logs=[];audit=[];aliases={}
    for row,entry in zip(rows,sorted(txs['results'],key=lambda x:next(i for i,r in enumerate(rows) if r['hash']==x['hash'])),strict=True):
        require(entry['hash']==row['hash'],'tx position');n=row['block'];i=entry['index'];hf=read('eth_getBlockByNumber',[hex(n),True]);rs=read('eth_getBlockReceipts',[hex(n)])
        require(hf['hash']==hs[n],'header');t=hf['transactions'][i];r=rs[i];sender=t['from'].lower();label=row['call'];fn=label.split('.')[-1]
        aliases.setdefault(row['from'],set()).add(sender)
        if fn in named:
            calc=hx(keccak(rlp.encode([ub(sender),num(t['nonce'])]))[-20:])
            require(t['to'] is None and r['contractAddress'].lower()==calc==named[fn],'CREATE '+fn);kind='CREATE address'
        elif fn=='transfer':
            require(t['input']=='0x' and num(t['value'])>0,'value transfer');kind='value transfer'
        else:
            require(t['input'][:10].lower() in selectors[fn],fn+' calldata selector');kind='ABI selector'
        audit.append({'hash':t['hash'],'phase':row['phase'],'call':label,'verifiedAs':kind})
        for l in r['logs']:
            if l['address'].lower()!=labels['gate'] or not l['topics'] or l['topics'][0] not in events:continue
            event=events[l['topics'][0]];plain=[x for x in event['inputs'] if not x['indexed']];vals=decode([typ(x) for x in plain],ub(l['data']));fields={x['name']:hx(v) if isinstance(v,bytes) else v for x,v in zip(plain,vals)}
            logs.append(dict(event=event['name'],block=n,tx=t['hash'],indexed=l['topics'][1:],fields=fields,callArgument='0x'+t['input'][10:74]))
    ix=json.loads((D/'worked.json').read_bytes())['interaction interactionOf']['fields']
    selected=[l for l in logs if l['indexed'] and (l['indexed'][0]==E['interactionId'] or (l['event']=='Refused' and l['callArgument']==E['interactionId'] and l['indexed']==[ix['initiator'],ix['responder'],ix['slot']]))]
    require([l['event'] for l in selected]==['Offered','Refused','Refused','Accepted','Delivered','Receipted'],'gate sequence')
    slots={}
    for f in ['evm-results.json','worked.json']:
        for r in json.loads((D/f).read_bytes()).values():
            for a,ks in r['reads'].items():slots.setdefault(a,set()).update(ks)
    for a,ks in json.loads((D/'authenticated-getters.json').read_bytes())['reads'].items():slots.setdefault(a,set()).update(ks)
    w=loadw();h=json.loads((D/'target-header.json').read_bytes());db,cov=db_for(h,w);inv=[]
    names={v:k for k,v in labels.items()};names.update({'0x3c2301f1c7371b1eba5f9ac38a1f1e2058f2228a':'ACCFManifestLib','0x039a551961e0304c431bc254aa16fba712e45d45':'ACCFGrantLib','0x'+'00'*20:'default caller'})
    for a,d in sorted(w.items()):
        rr=d['proofs'][0]['proof'];needed=slots.get(a,set());require(set(map(num,needed))<=cov[ub(a)],'coverage')
        inv.append(dict(address=a,role=names.get(a,'additional runtime dependency'),codeHash=rr['codeHash'],storageRoot=rr['storageHash'],codeBytes=len(ub(d['code'])),provedSlots=len(cov[ub(a)]),consumedSlots=len(needed),providers=sorted({r['host'] for r in d['proofs']})))
    result=dict(calls=audit,gateSequence=selected,inventory=inv,senderAliases={a:sorted(v) for a,v in aliases.items()});jwrite(D/'deployment-audit.json',result);return result
if __name__=='__main__':
    r=inspect();print(len(r['calls']),[l['event'] for l in r['gateSequence']],sum(x['provedSlots'] for x in r['inventory']),sum(x['consumedSlots'] for x in r['inventory']))
