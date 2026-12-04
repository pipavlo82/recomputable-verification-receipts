"""Use upstream VECA mode C without editing its adapter or policy."""
import argparse,base64,json,shutil,subprocess,sys,zipfile,os
from pathlib import Path
from replay import P,canonical,digest
def enc(data):return base64.b64encode(data).decode()
def execute(dep):
    dep.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(P/'upstream/veca.zip') as archive:archive.extractall(dep)
    crypto=dep/'build/formal-v1/crypto';crypto.mkdir(parents=True,exist_ok=True)
    for name in ('package.json','package-lock.json'):shutil.copyfile(dep/'research/formal-v1/crypto'/name,crypto/name)
    from locked_node import install
    install(crypto)
    sys.path.insert(0,str(dep));from src.erc8404 import engine as v
    from src.erc8404.cases import base
    z=json.loads((P/'results/complete-bundle.json').read_bytes());artifact=canonical(z['receipt']);out={}
    def check(id,c,expected,expected_rvr=None):
        val=v.decide(c,'C')
        if val['authorized'] and val['authorization_scope']['verified_claim_scope'].get('scope')!='artifact-byte-identity':raise RuntimeError('unexpected authorization scope')
        status=val['rvr'].get('verificationOutcome',val['rvr']['gate'])
        out[id]={'authorization':val,'expectedAuthorized':expected,'pass':val['authorized']==expected and (expected_rvr is None or expected_rvr==status)}
    c=base();check('original_independent_signed_positive',c,True,'VERIFIED')
    c=base();c.update(bundle_bytes=enc(canonical(z)),receipt_bytes=enc(artifact));check('external_profile_selected_directly',c,False,'PROFILE_NOT_SUPPORTED')
    c=base();generic=json.loads(base64.b64decode(c['bundle_bytes']));h=digest(artifact)
    generic['claim']['expectedDigest']=h
    generic['payloadsBase64']['artifact']=enc(artifact)
    generic['evidenceSet']['members'][0].update(byteLength=str(len(artifact)),digest=h)
    generic['canonicalResult']['evaluation'].update(expectedDigest=h,observedDigest=h)
    generic['receipt'].update(claimDigest=digest(canonical(generic['claim'])),evidenceSetDigest=digest(canonical(generic['evidenceSet'])),resultDigest=digest(canonical(generic['canonicalResult'])))
    c.update(bundle_bytes=enc(canonical(generic)),receipt_bytes=enc(canonical(generic['receipt'])))
    c['claim']['artifactSha256']=h
    check('verified_receipt_bytes_with_signatures_for_other_artifact',c,False,'VERIFIED')
    c['documents']={r:None for r in c['documents']};check('verified_receipt_bytes_without_signed_authorities',c,False,'VERIFIED')
    c['contract_bytes']=None;check('verified_receipt_bytes_without_action_contract',c,False,'VERIFIED')
    return out
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('deps',type=Path);p.add_argument('--out',type=Path);a=p.parse_args()
    m=execute(a.deps.resolve());data=json.dumps(m,indent=2,sort_keys=True)+'\n'
    if a.out:a.out.write_bytes(data.encode())
    print([(k,v['pass'],v['authorization']['status'],v['authorization']['rvr'].get('verificationOutcome',v['authorization']['rvr']['gate'])) for k,v in m.items()])
    sys.exit(int(not all(v['pass'] for v in m.values())))
