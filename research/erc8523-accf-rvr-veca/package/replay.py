"""Offline replay. Do not regenerate the caller's trust inputs during review."""
import argparse,json,sys
from pathlib import Path
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P/'profile'))
from engine import *
def case(name):
    supplied=strict((P/'fixtures'/('lab-'+name+'.json')).read_bytes())
    selected=strict((P/'caller-selections.json').read_bytes())[name]
    raw={k:bytes.fromhex(supplied[k][2:]) for k in KEYS if k!='allocation'}
    raw['allocation']=(P/'allocations'/('allocation-'+name+'.json')).read_bytes()
    return raw, selected, bytes.fromhex(supplied['oracle'][2:])
def suite(out=None,one=None):
    pin=(P/'PROFILE_SHA256').read_text().strip();expected=strict((P/'profile/outcomes.json').read_bytes())
    matrix={};bundles={}
    for n in ([one] if one else sorted(expected)):
        raw,trust,observed=case(n);claim=trust['claim']
        r,cr,es=result(raw,claim,trust,pin);v=cr['view']
        projection=(int(v['overall']),tuple(map(int,v['axes'])),v['cellComplete'],v['baseline'],v['stateAccepted'],int(v['state']),int(v['flags']),int(v['timepoint']),int(v['open']),bytes.fromhex(v['receiptHash'][2:]))
        diff=encode(ORACLE.split(),projection)==observed
        status=replay(r,cr,raw,claim,trust,pin)
        matrix[n]={'expected':expected[n],'observed':r['outcome'],'replay':status,'entireSolidityReturnMatches':diff,'accfReceipt':v['receiptHash'],'flags':v['flags'],'open':v['open'],'overall':v['overall'],'axes':v['axes'],'consultedRows':len(v['consulted']),'pass':diff and r['outcome']==expected[n] and status=='REPRODUCED'}
        bundles[n]={'receipt':r,'canonicalResult':cr,'claim':claim,'evidenceSet':es,'verificationProfile':strict((P/'profile/verification-profile.json').read_bytes())}
    if out:
        out.mkdir(parents=True,exist_ok=True)
        (out/'differential.json').write_bytes((json.dumps(matrix,indent=2,sort_keys=True)+'\n').encode())
        for n in ('complete','negative-open','snapshot'):
            if n in bundles:(out/(n+'-bundle.json')).write_bytes((json.dumps(bundles[n],indent=2,sort_keys=True)+'\n').encode())
    return matrix
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path);parser.add_argument('--case');a=parser.parse_args()
    m=suite(a.out,a.case)
    print(json.dumps({n:x for n,x in m.items() if not x['pass'] or a.case},indent=2))
    print('identical native returns and expected outcome:',sum(x['pass'] for x in m.values()),'/',len(m))
    sys.exit(int(not all(x['pass'] for x in m.values())))
