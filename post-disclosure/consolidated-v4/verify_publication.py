"""Verify and replay the three public ERC-8404 V4 evidence archives."""
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


HERE = Path(__file__).resolve().parent


def sha(blob):
    return sha256(blob).hexdigest()


def require(ok, label):
    if not ok:
        raise ValueError(label)


def manifest(data):
    files = {}
    for line in data.decode('ascii').splitlines():
        h, name = line.split('  ',1)
        p = PurePosixPath(name)
        require(re.fullmatch('[a-f0-9]{64}',h) and name not in files and not p.is_absolute()
                and not {'..',''} & set(p.parts) and '\\' not in name, 'invalid manifest entry: '+name)
        files[name] = h
    return files


def verify_distribution():
    entries = manifest((HERE/'SHA256SUMS').read_bytes())
    require({p.name for p in HERE.iterdir()} == {'SHA256SUMS',*entries}, 'distribution inventory')
    require(all(sha((HERE/name).read_bytes()) == digest for name,digest in entries.items()), 'distribution digest')
    print(f'{len(entries)}/{len(entries)} distribution payloads verified',flush=True)


def extract(published, target):
    package = HERE/published['file']
    require(sha(package.read_bytes())==published['sha256'],'ZIP pin: '+package.name)
    with ZipFile(package) as z:
        raw = z.read('SHA256SUMS')
        files = manifest(raw)
        require(sha(raw)==published['manifestSha256'] and len(files)==published['entries']
                and len(z.namelist())==len(files)+1 and set(z.namelist())=={'SHA256SUMS',*files}
                and z.testzip() is None,'ZIP inventory or manifest: '+package.name)
        require(all(sha(z.read(name))==h for name,h in files.items()), 'ZIP payload digest: '+package.name)
        z.extractall(target)
    print(f'{len(files)}/{len(files)} payloads verified for {package.name}',flush=True)
    return files


def replay(case, target, output):
    scripts = {'v4':['verify.py','--replay'],'federico':['study.py',str(output)],'toshikatsu':['run_study.py',str(output)]}
    subprocess.run([sys.executable,'-B',*scripts[case]],cwd=target,check=True)
    if case == 'v4':
        return
    if case == 'toshikatsu':
        subprocess.run([sys.executable,'-B','legacy_probe.py',str(output/'LEGACY_AND_HOST_PROBES.json')],cwd=target,check=True)
    expected = {f.name:f.read_bytes() for f in (target/'study-results').iterdir()}
    actual = {f.name:f.read_bytes() for f in output.iterdir()}
    require(actual==expected, f'{case} differs from frozen generated results')
    print(f'{len(actual)}/{len(actual)} {case} replay artifacts reproduced byte for byte',flush=True)


def main():
    verify_distribution()
    pins = json.loads((HERE/'PUBLICATION_PINS.json').read_bytes())
    for case,published in pins['archives'].items():
        with TemporaryDirectory(prefix=f'erc8404-{case}-') as tmp:
            target = Path(tmp)/'package'
            entries = extract(published,target)
            if case == 'v4':
                require(all((HERE/name).read_bytes()==(target/name).read_bytes() for name in pins['mirroredV4Files']),
                        'mirrored V4 file mismatch')
            else:
                require((HERE/f'{case.upper()}_FOLLOWUP_EN.md').read_bytes()==(target/'FINAL_REPORT_EN.md').read_bytes(),
                        case+' report byte mismatch')
            replay(case,target,Path(tmp)/'replay')
            require(all(sha((target/name).read_bytes())==expected for name,expected in entries.items()),case+' replay preservation')
    verify_distribution()


if __name__=='__main__':
    main()
