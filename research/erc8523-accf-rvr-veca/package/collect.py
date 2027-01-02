"""Collect pinned sources, then replay published checks. Run from the bundle directory."""
import hashlib, json, os, pathlib, subprocess as sp, sys, urllib.request as req, zipfile
from concurrent.futures import ThreadPoolExecutor
P=pathlib.Path(__file__).resolve().parent
O=pathlib.Path(os.environ.get('ACCF_LOG_DIR',str(P/'observations')))
O.mkdir(parents=True,exist_ok=True)
U=P/'upstream'
A=P.parent/'accf'
R=pathlib.Path(os.environ.get('RVR_REPO','C:/Users/msi/dev/rvr-schema-string-repair'))
V=P.parent/'veca'
def run(name, args, cwd=P):
    with (O/(name+'.out')).open('wb') as out,(O/(name+'.err')).open('wb') as err:
        r=sp.run(args,cwd=cwd,stdout=out,stderr=err)
    (O/(name+'.command.json')).write_bytes(json.dumps({'argv':args,'cwd':str(cwd),'exit':r.returncode},indent=2).encode())
    return r.returncode
def pack():
    for label,repo,sha,files in [
        ('accf',A,'7fbbf3b8c3dc5a8de098a656ca6474ca9b9115d4',[]),
        ('veca',V,'29155372c6a16f23d1bc2091f2f3671c51e0da4c',['LICENSE','src/erc8404','fixtures/erc8404','evidence/erc8404/core','src/v3/public_crypto.mjs']),
        ('rvr',R,'9dd36e882dd372f264b77b179130948aa5adcbde',['LICENSE','conformance/rvr-v0','docs/spec/RECOMPUTABLE_VERIFICATION_RECEIPTS_V0.md'])]:
        from source_archive import archive
        if label=='veca':files=['LICENSE','src/erc8404','fixtures/erc8404','evidence/erc8404/core','src/v2/crypto.mjs','research/formal-v1/crypto/package.json','research/formal-v1/crypto/package-lock.json']
        archive(repo,sha,files,U/(label+'.zip'))
    for label,url in {
        'official-8523.md':'https://raw.githubusercontent.com/garyyang-finchip/ERCs/4e99172f1a1684ef7383a00905e35790b57a4493/ERCS/erc-8523.md',
        'official-8404.md':'https://raw.githubusercontent.com/ethereum/ERCs/9952d15e9791afe661e6e6d2510009d00e14035f/ERCS/erc-8404.md'}.items():
        (U/label).write_bytes(req.urlopen(url,timeout=30).read())
def forge():
    sp.run([sys.executable,'-B',str(P/'forge_replay.py'),'baseline'],check=True)
def node():
    if run('npm-ci',['npm.cmd','ci','--ignore-scripts'],A/'tools')==0:
        for arg in ('check','examples','vectors'):
            run('node-'+arg,['node','accf.mjs',arg],A/'tools')
if __name__=='__main__':
    pack();forge();node()
