"""Verify the complete distributed tree, rejecting missing and extra members."""
import hashlib,pathlib,re,sys
P=pathlib.Path(__file__).resolve().parent
def verify():
    entries={}
    for line in (P/'SHA256SUMS').read_text('utf-8').splitlines():
        m=re.fullmatch(r'([0-9a-f]{64})  (.+)',line)
        if not m:raise ValueError('malformed manifest')
        h,n=m.groups();path=pathlib.PurePosixPath(n)
        if path.is_absolute() or '\\' in n or ':' in n or any(s in ('','.','..') for s in n.split('/')) or n in entries:raise ValueError('invalid manifest path')
        entries[n]=h
    files={f.relative_to(P).as_posix():f for f in P.rglob('*') if f.is_file() and f!=P/'SHA256SUMS'}
    mismatches=sorted(k for k in entries.keys() & files.keys() if hashlib.sha256(files[k].read_bytes()).hexdigest()!=entries[k])
    different=sorted(entries.keys() ^ files.keys())
    print('files:',len(entries),'changed:',mismatches,'missing/extra:',different)
    return not mismatches and not different
if __name__=='__main__':sys.exit(int(not verify()))
