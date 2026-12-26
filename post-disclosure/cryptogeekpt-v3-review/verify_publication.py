"""Verify and replay the public ERC-8404 V3 evidence projection in scratch space."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import stat
import subprocess
import sys
import tempfile
from zipfile import ZipFile


HERE = Path(__file__).resolve().parent


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def manifest(data):
    members = {}
    for line in data.decode('ascii').splitlines():
        digest, path = line.split('  ', 1)
        require(path not in members, 'duplicate manifest member')
        members[path] = digest
    return members


def check_exports():
    external = manifest((HERE / 'SHA256SUMS').read_bytes())
    for name, digest in external.items():
        require(sha((HERE / name).read_bytes()) == digest, 'Git distribution mismatch: ' + name)
    pins = json.loads((HERE / 'PUBLICATION_PINS.json').read_bytes())
    published = pins['publicEvidence']
    archive = HERE / published['file']
    require(sha(archive.read_bytes()) == published['sha256'], 'public ZIP SHA-256')
    with ZipFile(archive) as z, tempfile.TemporaryDirectory(prefix='erc8404-v3-') as temp:
        base = Path(temp)
        listing = z.read('SHA256SUMS')
        require(sha(listing) == published['manifestSha256'] and listing == (HERE / 'EVIDENCE_SHA256SUMS').read_bytes(),
                'evidence manifest mismatches')
        files = manifest(listing)
        names = z.namelist()
        require(len(files) == published['entries'] == 40 and len(names) == 41
                and set(names) == set(files) | {'SHA256SUMS'}, 'ZIP inventory')
        for member in z.infolist():
            name = member.filename
            path = PurePosixPath(name)
            require(path.parts and not path.is_absolute() and '..' not in path.parts and ':' not in name
                    and '\\' not in name and stat.S_ISREG(member.external_attr >> 16), 'unsafe member: ' + name)
            data = z.read(member)
            if name in files:
                require(sha(data) == files[name], 'evidence member mismatch: ' + name)
            f = base / name
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(data)
        for name in pins['mirroredEvidenceFiles']:
            require((HERE / name).read_bytes() == (base / name).read_bytes(), 'public file differs from evidence: ' + name)
        print(f'{len(external)}/{len(external)} Git distribution payloads and 40/40 evidence payloads match.', flush=True)
        subprocess.run([sys.executable, '-B', 'replay.py'], cwd=base, check=True)
        observed = {p.relative_to(base).as_posix(): sha(p.read_bytes()) for p in base.rglob('*') if p.is_file()}
        require(observed == {**files, 'SHA256SUMS': sha(listing)}, 'replay changed evidence')
        print('40/40 archive payloads remained byte-identical after replay.', flush=True)


if __name__ == '__main__':
    check_exports()
