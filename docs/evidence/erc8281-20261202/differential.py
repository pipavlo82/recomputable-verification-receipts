import copy, hashlib, importlib.util, json, pathlib, sys
root=pathlib.Path(__file__).parent
p=root/'rvr'/'profiles'/'erc8281-committed-receipt-snapshot-v0'
s=importlib.util.spec_from_file_location('ocp_adapter',p/'adapter.py')
a=importlib.util.module_from_spec(s);sys.modules[s.name]=a;s.loader.exec_module(a)
_,pd,sc,_=a.audit_profile()
suite=json.loads((root/'upstream'/'test-vectors.json').read_text(encoding='utf-8'))
base=json.loads((p/'vectors.json').read_text(encoding='utf-8'))['baseCase']['claim']
def lane(v, enrich):
    if v['expect']=='constants':
        k=a.observation_hash('keccak-256',b'Recorded(bytes32,address)')
        i=a.observation_hash('keccak-256',b'record(bytes32)')
        return ('CONSTANTS_MATCH' if '0x'+k==suite['constants']['topic0'] and '0x'+i[:8]==suite['constants']['erc165_interface_id'] else 'CONSTANTS_MISMATCH','')
    e=copy.deepcopy(v['envelope']); f=v['fixtures']; r=f.get('receipt')
    # Only the explicit snapshot-compatibility lane may augment omitted optional block_hash.
    if enrich and 'block_hash' not in e and r is not None and r.get('transactionHash')==e.get('tx_hash'):
        e['block_hash']=r['blockHash']
    try:
        proj=a.derive_envelope_projection(e,sc)
        if r is None or r.get('transactionHash')!=e.get('tx_hash'):
            return ('NOT_EVALUATED','receipt unavailable at requested hash')
        snap={'schema':'rvr.erc8281.receipt-snapshot.v0','snapshotAssurance':'COMMITTED_RECEIPT_SNAPSHOT','chainId':str(int(f['eth_chainId'],16)), 'transactionHash':r['transactionHash'].lower(),'blockNumber':str(int(r['blockNumber'],16)), 'blockHash':r['blockHash'].lower(),'logs':[{'address':l['address'].lower(),'topics':[t.lower() for t in l['topics']],'logIndex':str(int(l['logIndex'],16))} for l in r['logs']]}
        if r.get('status') is not None:
            snap['status']='SUCCESS' if int(r['status'],16)==1 else 'REVERTED'
        claim=copy.deepcopy(base);claim['envelopeProjection']=proj
        b=a.make_bundle(claim,bytes.fromhex(v['observation_hex'][2:]),snap,pd,sc)
        a.validate_bundle(b,pd,sc)
        rr=a.recompute(b,claim,b['evidenceSet'],b['payloads'],pd,sc)
        return (b['receipt']['outcome'],b['receipt']['reasonCode']+'; '+rr['recomputationStatus'])
    except a.GateRejected as ex:
        return ('GATE_REJECTED',ex.reason_code+': '+str(ex))
    except Exception as ex:
        return ('ERROR',repr(ex))
rows=[]
for v in suite['vectors']:
    raw=lane(v,False);enriched=lane(v,True)
    row={'id':v['id'],'expected':v['expect'],'expected_reason':v.get('reject_reason'),'raw':raw,'snapshot_projection':enriched,'upstream_block_hash_present':'block_hash' in v.get('envelope',{})}
    rows.append(row)
    print(v['id'],v['expect'],raw,enriched)
(root/'differential.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
print('SUMMARY',json.dumps({'raw_verified':[r['id'] for r in rows if r['raw'][0]=='VERIFIED'],'projection_verified':[r['id'] for r in rows if r['snapshot_projection'][0]=='VERIFIED'],'projection_refuted':[r['id'] for r in rows if r['snapshot_projection'][0]=='REFUTED'],'projection_rejected':[r['id'] for r in rows if r['snapshot_projection'][0]=='GATE_REJECTED'],'projection_not_evaluated':[r['id'] for r in rows if r['snapshot_projection'][0]=='NOT_EVALUATED'],'errors':[r['id'] for r in rows if 'ERROR' in [r['raw'][0],r['snapshot_projection'][0]]]},indent=2))

