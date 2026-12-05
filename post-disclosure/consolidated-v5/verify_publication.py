"""Verify the V5 public distribution and reproduce its exact public ledger."""
from hashlib import sha256
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import re
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
CORPUS=ROOT/'conformance/erc-8404-v5'
ARCHIVE='ERC8404_V5_PUBLIC_EVIDENCE.zip'
PIN_V4='e51d39b39e90607d700db55f08432e0576ba9c54348c2222abf31716a7e7e03f'
PIN_V5='56276bd522a0672daf7e1b938e70c6ae4fda5ee42f6ae091d28ccedee7ff59ee'
CANDIDATE='ERC8404_CANDIDATE_V5.md'


def sha(data):
    return sha256(data).hexdigest()


def require(condition, label):
    if not condition:
        raise ValueError(label)


def parse_manifest(raw):
    entries={}
    for line in raw.decode('ascii').splitlines():
        h,name=line.split('  ',1)
        path=PurePosixPath(name)
        require(re.fullmatch(r'[a-f0-9]{64}',h) and path.parts and not path.is_absolute() and
                '..' not in path.parts and '\\' not in name and path.as_posix()==name and name not in entries,
                'invalid manifest entry '+name)
        entries[name]=h
    return entries


def verified_tree(root, external=()):
    manifest=root/'SHA256SUMS'
    entries=parse_manifest(manifest.read_bytes())
    inventory={f.relative_to(root).as_posix() for f in root.rglob('*') if f.is_file()}
    require(inventory=={'SHA256SUMS',*entries,*external},'tree inventory '+root.name)
    require(all(sha((root/n).read_bytes())==h for n,h in entries.items()),'tree digest '+root.name)
    return {root.relative_to(ROOT).as_posix()+'/'+name:h for name,h in
            {'SHA256SUMS':sha(manifest.read_bytes()),**entries}.items()}


def verify_evidence():
    combined=verified_tree(HERE,(ARCHIVE,ARCHIVE+'.sha256'))
    combined.update(verified_tree(CORPUS))
    pinned=parse_manifest((HERE/(ARCHIVE+'.sha256')).read_bytes())
    require(pinned=={ARCHIVE:sha((HERE/ARCHIVE).read_bytes())},'public evidence ZIP digest')
    with ZipFile(HERE/ARCHIVE) as z:
        names=z.namelist()
        require(len(names)==len(set(names)) and set(names)==combined.keys() and z.testzip() is None,
                'public evidence ZIP inventory')
        require(all(sha(z.read(n))==h for n,h in combined.items()),'public evidence ZIP payload digest')
    print(f'{len(combined)} ZIP files match both public manifests',flush=True)


def verify_candidate(root):
    v4=(HERE.parent/'consolidated-v4/ERC8404_CANDIDATE_V4.md').read_bytes()
    target=HERE/CANDIDATE
    require(sha(v4)==PIN_V4 and sha(target.read_bytes())==PIN_V5,'candidate pins')
    base=root/'ERC8404_CANDIDATE_V4.md'
    base.write_bytes(v4)
    patch=HERE/'V4_TO_V5.diff'
    subprocess.run(['git','-c','core.autocrlf=false','-c','core.eol=lf','apply','--whitespace=error',str(patch)],
                   cwd=root,check=True)
    require(base.read_bytes()==target.read_bytes(),'V4-to-V5 reconstruction')
    print('V4-to-V5 delta reconstructs the exact pinned V5 text',flush=True)


def main():
    verify_evidence()
    with TemporaryDirectory(prefix='erc8404-v5-public-') as temp:
        tmp=Path(temp)
        verify_candidate(tmp)
        ledger=tmp/'PUBLIC_REPLAY.json'
        subprocess.run([sys.executable,'-B',str(CORPUS/'replay.py'),'--output',str(ledger)],cwd=ROOT,check=True)
        require(ledger.read_bytes()==(CORPUS/'PUBLIC_REPLAY.json').read_bytes(),'public replay ledger mismatch')
    print('Public replay ledger byte-identical',flush=True)


if __name__=='__main__':
    main()
