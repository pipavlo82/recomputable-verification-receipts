"""Fetch consensus-layer corroboration. It is an observation, not a consensus light client."""
from network import *
from headers import anchor
h=header();anchor(h);slot=int(h['slotNumber'],16)
def get(base,path):
    f=D/'beacon'/(base+'_'+path.replace('/','_')+'.json')
    if f.exists():return json.loads(f.read_bytes())
    if os.environ.get('ACCF_OFFLINE'):raise FileNotFoundError(f)
    try:
        r=requests.get('https://'+base+path,timeout=14);v={'status':r.status_code,'body':r.json()}
    except Exception as exc:v={'error':type(exc).__name__}
    jwrite(f,v);return v
rows=[]
for base in ['ethereum-sepolia-beacon-api.publicnode.com','lodestar-sepolia.chainsafe.io']:
    try:
        a=get(base,'/eth/v1/beacon/headers/'+str(slot))['body'];z=get(base,'/eth/v1/beacon/states/head/finality_checkpoints')['body'];p=get(base,'/eth/v1/beacon/blinded_blocks/'+str(slot))['body']
        if 'data' not in p:p=get(base,'/eth/v2/beacon/blocks/'+str(slot))['body']
        msg=p['data']['message'];body=msg['body'];bid=body['signed_execution_payload_bid']['message']
        head=a['data']['header']['message'];chunks=[int(head[k]).to_bytes(32,'little') for k in ('slot','proposer_index')]+[bytes.fromhex(head[k][2:]) for k in ('parent_root','state_root','body_root')]+[bytes(32)]*3
        while len(chunks)>1:chunks=[hashlib.sha256(l+r).digest() for l,r in zip(chunks[::2],chunks[1::2])]
        rows.append(dict(host=base,slot=slot,root=a['data']['root'],headerSszMatches='0x'+chunks[0].hex()==a['data']['root'],canonical=a['data']['canonical'],finalized=a.get('finalized'),executionOptimistic=a.get('execution_optimistic'),bidBlockHashMatches=bid['block_hash'].lower()==h['hash'] and bid['parent_block_hash']==h['parentHash'] and int(bid['slot'])==int(msg['slot'])==slot,finalizedCheckpoint=z['data']['finalized']))
    except Exception as exc:rows.append(dict(host=base,error=repr(exc)))
jwrite(D/'header-trust.json',rows);print(rows)
