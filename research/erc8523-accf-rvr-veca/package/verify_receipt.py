"""Verify an existing evidence package; the caller supplies the selection separately."""
import argparse,json,sys
from pathlib import Path
from replay import P,case
from engine import *
def verify(bundle,raw,trust,pin):
    if trust is None:return 'CANNOT_RECOMPUTE'
    try:
        schema=load_profile(pin)
        if digest(canonical(bundle['verificationProfile']))!=pin:return 'GATE_REJECTED'
        original=bundle['canonicalResult'];doc=bundle['receipt']
        es=bundle['evidenceSet'];Draft202012Validator({**schema,'$ref':'#/$defs/evidenceSet'}).validate(es)
        members=es['members'];ids=[x['id'] for x in members]
        if len(set(ids))!=len(ids) or set(ids)!=set(KEYS) or set(raw)-set(ids):return 'GATE_REJECTED'
        for m in members:
            id=m['id']
            if m['status']!='PRESENT':return 'GATE_REJECTED' if id in raw else 'CANNOT_RECOMPUTE'
            if id not in raw:return 'CANNOT_RECOMPUTE'
            if str(len(raw[id]))!=m['byteLength'] or digest(raw[id])!=m['digest']:return 'GATE_REJECTED'
        normalized={**es,'members':sorted(members,key=lambda m:m['id'])}
        if digest(canonical(normalized))!=trust['readsetDigest']:return 'GATE_REJECTED'
        return replay(doc,original,raw,bundle['claim'],trust,pin)
    except DependencyUnavailable:return 'CANNOT_RECOMPUTE'
    except (KeyError,TypeError,ValueError,ValidationError,OSError):return 'GATE_REJECTED'
def verify_files(package,capture,selection,case_name,pin,allocation):
    # Parse external files strictly; the Forge oracle member is not consumed by the verifier.
    b=strict(package.read_bytes());source=strict(capture.read_bytes())
    if set(source)-set(KEYS)-{'oracle'}:return 'GATE_REJECTED'
    if any(k in source and (not isinstance(source[k],str) or not source[k].startswith('0x')) for k in KEYS):return 'GATE_REJECTED'
    raw={k:bytes.fromhex(source[k][2:]) for k in KEYS if k in source}
    raw['allocation']=allocation.read_bytes()
    return verify(b,raw,strict(selection.read_bytes())[case_name],pin)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('package',type=Path);ap.add_argument('capture',type=Path);ap.add_argument('selection',type=Path);ap.add_argument('case_name');ap.add_argument('profile_sha256');ap.add_argument('--allocation',type=Path,required=True);a=ap.parse_args()
    try:status=verify_files(a.package,a.capture,a.selection,a.case_name,a.profile_sha256,a.allocation)
    except FileNotFoundError:status='CANNOT_RECOMPUTE'
    except (KeyError,ValueError,TypeError):status='GATE_REJECTED'
    print(status);sys.exit({'REPRODUCED':0,'GATE_REJECTED':1,'CANNOT_RECOMPUTE':2,'DIVERGED':3}[status])
