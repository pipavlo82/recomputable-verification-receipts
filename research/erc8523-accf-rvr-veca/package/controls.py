"""Independent, finite controls. Gate rejection is distinct from a refuted unit."""
from replay import *
from copy import deepcopy
import tempfile,shutil,engine
def run():
    pin=(P/'PROFILE_SHA256').read_text().strip()
    data,trust,_=case('live-support');claim=trust['claim']
    doc,original,_=result(data,claim,trust,pin)
    def check(**kw):
        args=dict(doc=doc,original_result=original,raw=data,claim=claim,trust=trust,pin=pin);args.update(kw)
        return replay(**args)
    m={}
    def capture(n,actual,wanted):
        m[n]={'observed':actual,'expected':wanted,'pass':actual==wanted}
    for k,v in {'policy':'0x'+'42'*32,'unit':'0x'+'31'*32,'accfProfile':'0x'+'01'*32,'chain':'1','block':'0','timepoint':'1799999999','authorizationRevision':'999','registries':claim['registries'][::-1],'runtimeHashes':claim['runtimeHashes'][::-1],'captureDigest':'aa'*32}.items():
        q={**claim,k:v}
        capture('selector_'+k,check(claim=q,trust={**trust,'claim':q}),'GATE_REJECTED')
    capture('producer_only_no_caller_anchor',check(trust=None),'CANNOT_RECOMPUTE')
    capture('unrecognized_anchor_kind',check(trust={**trust,'kind':'sepolia-summary'}),'GATE_REJECTED')
    capture('changed_profile',check(pin='0'*64),'GATE_REJECTED')
    capture('original_result_identity',check(doc={**doc,'resultDigest':'3'*64}),'GATE_REJECTED')
    capture('contradictory_projection',check(doc={**doc,'outcome':'REFUTED','reasonCode':WHY['REFUTED']}),'GATE_REJECTED')
    capture('seventh_core_field',check(doc={**doc,'authorized':True}),'GATE_REJECTED')
    for k in KEYS:
        thin={x:b for x,b in data.items() if x!=k}
        capture('missing_'+k,check(raw=thin),'CANNOT_RECOMPUTE')
        edited={**data,k:data[k][:-1]+bytes([data[k][-1]^1])}
        capture('changed_'+k,check(raw=edited),'GATE_REJECTED')
    capture('extraneous_payload',check(raw={**data,'action':b'run'}),'GATE_REJECTED')
    changed,selected,_=case('live-lapsed')
    capture('alternative_authenticated_state',check(raw=changed,claim=selected['claim'],trust=selected),'DIVERGED')
    capture('dynamic_read_from_other_state',check(raw={**data,'rows':changed['rows']}),'GATE_REJECTED')
    capture('allocation_from_adjacent_state',check(raw={**data,'allocation':changed['allocation']}),'GATE_REJECTED')
    wrong={**claim,'allocationSha256':'1'*64}
    capture('wrong_allocation_sha256',check(claim=wrong,trust={**trust,'claim':wrong}),'GATE_REJECTED')
    alloc=strict(data['allocation']);alloc[claim['registries'][2]]['code']='0x6000'
    altdata={**data,'allocation':canonical(alloc)}
    record_id=digest(canonical(descriptor(altdata)))
    alternative={**claim,'captureDigest':record_id,'allocationSha256':digest(altdata['allocation'])}
    capture('registry_runtime_disagrees_with_state',check(raw=altdata,claim=alternative,trust={**trust,'claim':alternative,'readsetDigest':record_id}),'GATE_REJECTED')
    capture('valid_snapshot_for_other_policy',check(raw=case('snapshot')[0]),'GATE_REJECTED')
    for name,update in [('missing',lambda b:None),('wrong_bytes',lambda b:b+b' ')]:
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/'profile';shutil.copytree(engine.HERE,dest)
            f=dest/'schema.json';v=update(f.read_bytes())
            if v is None:f.unlink()
            else:f.write_bytes(v)
            old=engine.HERE
            try:engine.HERE=dest;capture('required_schema_'+name,check(),'CANNOT_RECOMPUTE')
            finally:engine.HERE=old
    for n,raw in {'number':'{"a":1}','escaped_duplicate':r'{"a":"x","\u0061":"y"}','high_surrogate':r'"\ud800"','low_surrogate':r'"\udc00"','duplicate':'{"a":true,"a":false}'}.items():
        try:strict(raw);a='ACCEPT'
        except (UnicodeError,ValueError):a='REJECT'
        capture(n,a,'REJECT')
    capture('optional_escapes',canonical(strict(r'{"\u0061":"\/\u2028\u000a"}')).hex(),'7b2261223a222fe280a85c6e227d')
    capture('unicode_scalar_order',digest(canonical(strict(r'{"\ud83d\ude00":"b","\uff61":"a"}'))),'d3de80fa0633739b82cd52ea8b5f72f67bc8b853f18a0ad984d077525df331df')
    capture('arrays_preserve_order',canonical(['a','a','b'])!=canonical(['a','b','a']),True)
    capture('no_unicode_normalization',canonical('\u00e9')!=canonical('e\u0301'),True)
    return m
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--out',type=Path);o=a.parse_args()
    m=run();print('controls',sum(z['pass'] for z in m.values()),'/',len(m),[k for k,v in m.items() if not v['pass']])
    if o.out:o.out.write_bytes((json.dumps(m,indent=2,sort_keys=True)+'\n').encode())
    sys.exit(int(not all(v['pass'] for v in m.values())))
