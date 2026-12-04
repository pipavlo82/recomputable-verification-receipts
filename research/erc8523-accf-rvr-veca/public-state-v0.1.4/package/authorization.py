"""Exercise VECA mode C using the exact 32-byte public alpha completeness digest as an artifact."""
from network import D,E,jwrite
from pathlib import Path
import hashlib,json,zipfile,os,sys,shutil,base64,importlib.util,tempfile
def run():
    archive=D/'source/historical-profile.zip'
    if hashlib.sha256(archive.read_bytes()).hexdigest()!='1244c32c27260fa2dce0483b00eaafa21eef760f7578af1c1dcc389c2fc9da91':raise ValueError('historical pin')
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp);dep=p/'veca'
        with zipfile.ZipFile(archive) as z:
            for name in z.namelist():
                if name=='locked_node.py' or name.startswith('upstream/') or name=='results/complete-bundle.json':z.extract(name,p)
        with zipfile.ZipFile(p/'upstream/veca.zip') as z:z.extractall(dep)
        crypto=dep/'build/formal-v1/crypto';crypto.mkdir(parents=True,exist_ok=True)
        for name in ('package.json','package-lock.json'):shutil.copyfile(dep/'research/formal-v1/crypto'/name,crypto/name)
        spec=importlib.util.spec_from_file_location('lock',p/'locked_node.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);module.install(crypto)
        sys.path.insert(0,str(dep))
        from src.erc8404 import engine as v
        from src.erc8404.cases import base
        enc=lambda data:base64.b64encode(data).decode()
        def run_case(name,c,required,status):
            x=v.decide(c,'C');o=x['rvr'].get('verificationOutcome',x['rvr']['gate'])
            rows[name]=dict(expected=required,expectedRvr=status,observed=x,passCheck=(x['authorized'] is required and o==status))
        rows={};c=base();run_case('healthy signed authority',c,True,'VERIFIED')
        z=json.loads((p/'results/complete-bundle.json').read_bytes())
        c=base();c.update(bundle_bytes=enc(v.canonical(z)),receipt_bytes=enc(v.canonical(z['receipt'])));run_case('frozen external profile directly selected',c,False,'PROFILE_NOT_SUPPORTED')
        ev=json.loads((D/'evm-results.json').read_bytes())['alpha'];df=json.loads((D/'differential.json').read_bytes())['alpha']
        if ev['status']!='MATCH' or not df['computed']['cellComplete'] or df['computed']['receipt']!=E['alpha']['receipt'] or not ev['evmReturn'].endswith(E['alpha']['receipt'][2:]):raise ValueError('positive public input unavailable')
        payload=bytes.fromhex(E['alpha']['receipt'][2:]);digest=v.sha(payload);c=base();g=json.loads(base64.b64decode(c['bundle_bytes']))
        g['claim']['expectedDigest']=digest;g['payloadsBase64']['artifact']=enc(payload);g['evidenceSet']['members'][0].update(byteLength=str(len(payload)),digest=digest);g['canonicalResult']['evaluation'].update(expectedDigest=digest,observedDigest=digest)
        for k,source in [('claimDigest','claim'),('evidenceSetDigest','evidenceSet'),('resultDigest','canonicalResult')]:g['receipt'][k]=v.sha(v.canonical(g[source]))
        c.update(bundle_bytes=enc(v.canonical(g)),receipt_bytes=enc(v.canonical(g['receipt'])));c['claim']['artifactSha256']=digest
        run_case('public alpha receipt with signatures for another artifact',c,False,'VERIFIED')
        c['documents']={r:None for r in c['documents']};run_case('public alpha receipt without signed authorities',c,False,'VERIFIED')
        c['contract_bytes']=None;run_case('public alpha receipt without action contract',c,False,'VERIFIED')
        return rows
if __name__=='__main__':
    rows=run();jwrite(D/'veca.json',rows);print({n:r['passCheck'] for n,r in rows.items()});sys.exit(int(not all(r['passCheck'] for r in rows.values())))
