import copy, importlib.util, json, pathlib, sys, hashlib
root=pathlib.Path(__file__).parent;p=root/'rvr'/'profiles'/'erc8281-committed-receipt-snapshot-v0'
s=importlib.util.spec_from_file_location('ocp_adapter',p/'adapter.py');a=importlib.util.module_from_spec(s);sys.modules[s.name]=a;s.loader.exec_module(a)
_,pd,sc,_=a.audit_profile()
live=json.loads((root/'live-rvr-0.json').read_text())
base=json.loads((p/'vectors.json').read_text())['baseCase']['claim']
claim=copy.deepcopy(base);claim['envelopeProjection']=live['envelope'];obs=(root/'live-observation.txt').read_bytes();snap=live['snapshot']
bundle=a.make_bundle(claim,obs,snap,pd,sc)
rows=[]
def record(name,actual,expected):
    rows.append({'name':name,'actual':actual,'expected':expected,'pass':actual==expected})
    print(name,actual,'PASS' if actual==expected else 'FAIL')
def evaluate(c,o,s):
    try:return a.make_bundle(c,o,s,pd,sc)['receipt']['outcome']
    except a.GateRejected as e:return 'GATE_REJECTED:'+e.reason_code
record('original',bundle['receipt']['outcome'],'VERIFIED')
record('one-byte tamper',evaluate(claim,bytes([obs[0]^1])+obs[1:],snap),'REFUTED')
s=copy.deepcopy(snap);del s['status'];record('status missing',evaluate(claim,obs,s),'GATE_REJECTED:rvr.gate.schema_invalid')
s=copy.deepcopy(snap);s['status']='REVERTED';record('reverted',evaluate(claim,obs,s),'REFUTED')
s=copy.deepcopy(snap);s['logs'][0]['topics'][0]='0x'+a.observation_hash('keccak-256',b'Recorded(bytes32,address,uint256)');record('legacy event',evaluate(claim,obs,s),'REFUTED')
s=copy.deepcopy(snap);s['chainId']='1';record('wrong chain',evaluate(claim,obs,s),'REFUTED')
s=copy.deepcopy(snap);s['blockHash']='0x'+'00'*32;record('wrong block hash',evaluate(claim,obs,s),'REFUTED')
pay=dict(bundle['payloads']);del pay['receipt-snapshot']
r=a.recompute(bundle,claim,bundle['evidenceSet'],pay,pd,sc);record('missing committed receipt snapshot',r['recomputationStatus'],'CANNOT_RECOMPUTE')
e=copy.deepcopy(claim['envelopeProjection']);e['tx_hash']='0x'+e['tx_hash'][2:].upper()
try:a.derive_envelope_projection(e,sc);out='ACCEPTED'
except a.GateRejected as x:out='GATE_REJECTED:'+x.reason_code
record('uppercase tx hash with block_hash present',out,'GATE_REJECTED:rvr.gate.schema_invalid')
record('missing observation',evaluate(claim,None,snap),'UNVERIFIABLE')
record('restored original',evaluate(claim,obs,snap),'VERIFIED')
(root/'live-controls.json').write_text(json.dumps(rows,indent=2))
print('CONTROL_SUMMARY',sum(r['pass'] for r in rows),'/',len(rows))
sys.exit(0 if all(r['pass'] for r in rows) else 1)

