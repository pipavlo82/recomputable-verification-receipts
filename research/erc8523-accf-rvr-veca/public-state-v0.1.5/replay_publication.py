"""Verify the exact published ACCF research shipment, then replay it in scratch space."""
import argparse
import hashlib
from pathlib import Path, PurePosixPath
import stat
import subprocess
import sys
import tempfile
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parent
ARCHIVE = "ACCF_V015_INDEPENDENT_VERIFICATION_20261203.zip"
ZIP_SHA256 = "e024a6913514b765a3f47cb393801e2f847de22101f283a40fb982c2864bd896"
MANIFEST_SHA256 = "16f39858f3d84687463db12521dd28b06653b7adda4d8a2b9b2904511711cd2a"


def require(condition, description):
    if not condition:
        raise ValueError(description)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def parse_manifest(data):
    declared = {}
    for row in data.decode("ascii").splitlines():
        digest, name = row.split("  ", 1)
        require(name not in declared, f"duplicate manifest path: {name}")
        declared[name] = digest
    return declared


def safe_path(name):
    path = PurePosixPath(name)
    return not path.is_absolute() and not {"..", "."}.intersection(path.parts) and ":" not in name and "\\" not in name


def extract(archive, destination):
    require(sha256(archive.read_bytes()) == ZIP_SHA256, "original evidence ZIP SHA-256")
    with ZipFile(archive) as source:
        manifest = source.read("SHA256SUMS")
        require(sha256(manifest) == MANIFEST_SHA256, "original inner manifest SHA-256")
        declared = parse_manifest(manifest)
        entries = source.infolist()
        names = [entry.filename for entry in entries]
        require(len(declared) == 649 and len(entries) == 650 and set(names) == set(declared) | {"SHA256SUMS"},
                "exact archive entry set")
        for entry in entries:
            mode = entry.external_attr >> 16
            require(safe_path(entry.filename) and stat.S_ISREG(mode), f"unsafe archive member: {entry.filename}")
            content = source.read(entry)
            if entry.filename in declared:
                require(sha256(content) == declared[entry.filename], entry.filename)
            if destination is not None:
                path = destination / entry.filename
                path.parent.mkdir(exist_ok=True, parents=True)
                path.write_bytes(content)
    print("Original ZIP and 649/649 manifested payloads verified.", flush=True)
    return declared


def replay(archive, extract_to=None):
    def run(directory):
        declared = extract(archive, directory)
        command = [sys.executable, "-B", *(["-O"] if sys.flags.optimize else []), "verify_evidence.py"]
        subprocess.run(command, check=True, cwd=directory)
        require({f.relative_to(directory).as_posix() for f in directory.rglob("*") if f.is_file()} ==
                set(declared) | {"SHA256SUMS"}, "files after replay")
        for name, digest in declared.items():
            require(sha256((directory / name).read_bytes()) == digest, f"replay changed {name}")
        print("649/649 payloads remained byte-identical after replay.", flush=True)

    if extract_to:
        extract_to.mkdir(parents=True)
        run(extract_to)
    else:
        with tempfile.TemporaryDirectory(prefix="accf-v015-") as temp:
            run(Path(temp))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--extract-to", type=Path)
    options = parser.parse_args()
    replay(ROOT / ARCHIVE, options.extract_to)
