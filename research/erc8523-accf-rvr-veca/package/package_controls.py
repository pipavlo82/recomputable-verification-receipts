from verify_receipt import *
from copy import deepcopy
def run():
    pin=(P/'PROFILE_SHA256').read_text().strip();out={}
    def test(id,b,d,t,expected):
        actual=verify(b,d,t,pin);out[id]={'observed':actual,'expected':expected,'pass':actual==expected}
    for n in ('complete','negative-open','snapshot'):
        b=strict((P/'results'/(n+'-bundle.json')).read_bytes());raw,t,_=case(n)
        test('stored_'+n,b,raw,t,'REPRODUCED')
    b=strict((P/'results/complete-bundle.json').read_bytes());raw,t,_=case('complete')
    a=deepcopy(b);a['evidenceSet']['members'].reverse();test('member_order',a,raw,t,'REPRODUCED')
    for field,value in [('byteLength','0'),('digest','0'*64),('id','foreign')]:
        a=deepcopy(b);a['evidenceSet']['members'][0][field]=value;test('tampered_'+field,a,raw,t,'GATE_REJECTED')
    a=deepcopy(b);a['evidenceSet']['members'].append(a['evidenceSet']['members'][0]);test('duplicate_descriptor',a,raw,t,'GATE_REJECTED')
    a=deepcopy(b);a['evidenceSet']['members'][0]={'id':'context','status':'UNAVAILABLE','reasonCode':'rvr.v0.evidence_unavailable'};test('unavailable_with_bytes',a,raw,t,'GATE_REJECTED')
    a=deepcopy(b);a['verificationProfile']['profileId']='alternate';test('embedded_foreign_profile',a,raw,t,'GATE_REJECTED')
    alt=strict((P/'results/negative-open-bundle.json').read_bytes());raw2,t2,_=case('negative-open')
    a={**alt,'canonicalResult':b['canonicalResult'],'receipt':b['receipt']};test('alternate_state_same_original',a,raw2,t2,'DIVERGED')
    return out
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path);a=ap.parse_args();m=run()
    if a.out:a.out.write_bytes((json.dumps(m,sort_keys=True,indent=2)+'\n').encode())
    print('external package checks',sum(v['pass'] for v in m.values()),'/',len(m))
    sys.exit(int(not all(v['pass'] for v in m.values())))
