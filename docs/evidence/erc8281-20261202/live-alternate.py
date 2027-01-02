import hashlib, json, pathlib, urllib.request, sys, importlib.util, copy
root=pathlib.Path(__file__).parent
p=root/'rvr'/'profiles'/'erc8281-committed-receipt-snapshot-v0'
s=importlib.util.spec_from_file_location('ocp_adapter',p/'adapter.py');a=importlib.util.module_from_spec(s);sys.modules[s.name]=a;s.loader.exec_module(a)
_,pd,sc,_=a.audit_profile()
def request(url, data=None):
    req=urllib.request.Request(url,data=data,headers={'User-Agent':'RVR-OCP-compat-review','Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=12) as resp:return resp.read()
def rpc(url,method,params):
    r=json.loads(request(url,json.dumps({'jsonrpc':'2.0','id':1,'method':method,'params':params}).encode()))
    if 'error' in r: raise RuntimeError(str(r['error']))
    return r['result']
tx='0xf2e1f6c085768b4e3d60463717d52bb2a338803a74a4cfd48aea5738d2595ddd'
contract='0x0963Fd33DF80c94360F2DC22e5c09517AeE7ED5c'
expected='14cca453684a18c1ef3e1c0b9a7744cfa06942660719bba373ef5fc36208bf73'
obs=None
try:
    obs=request('https://raw.githubusercontent.com/damonzwicker/observation-commitment-protocol/main/examples/example-observation.txt')
    (root/'live-observation.txt').write_bytes(obs)
    print('OBS_SHA256',hashlib.sha256(obs).hexdigest(),'EXPECTED',expected)
    print('OBS_GIT_BLOB',hashlib.sha1(b'blob '+str(len(obs)).encode()+b'\x00'+obs).hexdigest())
except Exception as e: print('OBS_ERROR',repr(e))
data=[]
for url in ['https://sepolia.base.org','https://base-sepolia.drpc.org']:
    try:
        chain=rpc(url,'eth_chainId',[]);r=rpc(url,'eth_getTransactionReceipt',[tx]);assert int(chain,16)==84532 and r and r['transactionHash'].lower()==tx
        positions=[i for i,l in enumerate(r['logs']) if l['address'].lower()==contract.lower() and len(l['topics'])==3 and l['topics'][0].lower()==a.TOPIC0 and l['topics'][1].lower()=='0x'+expected]
        row={'url':url,'chainId':chain,'receipt':r,'positions':positions}
        data.append(row);print('RPC',url,'chain',chain,'block',int(r['blockNumber'],16),'status',r.get('status'),'positions',positions,'blockHash',r['blockHash'])
    except Exception as e:print('RPC_ERROR',url,repr(e))
(root/'live-rpc-alternate.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
if len(data)==2:
    print('RPC_RECEIPTS_EQUAL',data[0]['receipt']==data[1]['receipt'])
if not data or not obs or hashlib.sha256(obs).hexdigest()!=expected:
    print('FULL_LIVE_REPLAY_NOT_RUN: exact observation or receipt missing/mismatched');sys.exit(0)
def checksum(addr):
    low=addr.lower().removeprefix('0x');h=a.observation_hash('keccak-256',low.encode())
    return '0x'+''.join(c.upper() if int(h[i],16)>=8 else c for i,c in enumerate(low))
for row in data:
    r=row['receipt']
    if len(row['positions'])!=1 or r.get('status')!='0x1':print('LIVE_LOG_NOT_VERIFIED');continue
    pos=row['positions'][0];l=r['logs'][pos]
    env={'version':'erc8281/1','digest':'0x'+expected,'hash_function':'sha2-256','chain_id':'84532','contract':contract,'tx_hash':tx,'block_number':str(int(r['blockNumber'],16)),'receipt_log_position':str(pos),'committer':checksum(l['topics'][2][-40:]),'block_hash':r['blockHash'].lower()}
    snap={'schema':'rvr.erc8281.receipt-snapshot.v0','snapshotAssurance':'COMMITTED_RECEIPT_SNAPSHOT','chainId':'84532','transactionHash':tx,'blockNumber':env['block_number'],'blockHash':env['block_hash'],'status':'SUCCESS','logs':[{'address':q['address'].lower(),'topics':[t.lower() for t in q['topics']],'logIndex':str(int(q['logIndex'],16))} for q in r['logs']]}
    claim=copy.deepcopy(json.loads((p/'vectors.json').read_text(encoding='utf-8'))['baseCase']['claim']);claim['envelopeProjection']=a.derive_envelope_projection(env,sc)
    bundle=a.make_bundle(claim,obs,snap,pd,sc);a.validate_bundle(bundle,pd,sc)
    replay=a.recompute(bundle,claim,bundle['evidenceSet'],bundle['payloads'],pd,sc)
    print('LIVE',row['url'],bundle['receipt']['outcome'],replay['recomputationStatus'],'RESULT_DIGEST',bundle['receipt']['resultDigest'])
    (root/('live-rvr-alt-'+str(data.index(row))+'.json')).write_text(json.dumps({'envelope':env,'snapshot':snap,'receipt':bundle['receipt'],'result':bundle['canonicalResult'],'replay':replay},indent=2),encoding='utf-8')


