"""Verify the external selectors and return a six-field Core receipt."""
from pathlib import Path
import json
from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError
from eth_abi.exceptions import DecodingError
from accf import *
HERE=Path(__file__).resolve().parent
KEYS=('allocation','context','policy','rows','unit')
WHY={'VERIFIED':'accf.v0.current_complete','REFUTED':'accf.v0.applicable_negative','UNVERIFIABLE':'accf.v0.current_support_insufficient'}
def strict(raw):
    def pairs(items):
        d={}
        for k,v in items:
            if k in d:raise ValueError('duplicate JSON key')
            d[k]=v
        return d
    obj=json.loads(raw,object_pairs_hook=pairs); canonical(obj);return obj
class DependencyUnavailable(ValueError): pass
BOOTSTRAP='148afeb484d3866c1caae82e574182c1b748dd461dfaeb1d8095ecf4905690c1'
def load_profile(expected):
    p=strict((HERE/'verification-profile.json').read_bytes())
    need(digest(canonical(p))==expected,'profile pin')
    references=[*p['schemaContracts'],*p['profileSchemaContract'].values(),p['verificationSpecification']]
    content={}
    for r in references:
        rel=r['path']
        need(all(x not in ('','.','..') for x in rel.split('/')) and ':' not in rel and chr(92) not in rel,'dependency locator')
        path=(HERE/rel).resolve()
        need(path.is_relative_to(HERE),'package boundary')
        try:data=path.read_bytes()
        except OSError as exc:raise DependencyUnavailable(rel) from exc
        if digest(data)!=r['sha256']:raise DependencyUnavailable(rel)
        content[rel]=data
    need(p['profileSchemaContract']['manifest']['sha256']==BOOTSTRAP,'bootstrap pin')
    for k in ('manifest','constraints'):
        schema=json.loads(content[p['profileSchemaContract'][k]['path']]);Draft202012Validator(schema).validate(p)
    return json.loads(content[p['schemaContracts'][0]['path']])
def descriptor(raw):
    return {'schema':'rvr.evidence-set.v0','members':[{'id':k,'status':'PRESENT','mediaType':'application/octet-stream','byteLength':str(len(raw[k])),'digest':digest(raw[k])} for k in KEYS]}
def result(raw,claim,trust,profile_pin,schema=None):
    if schema is None:schema=load_profile(profile_pin)
    need(trust['kind']=='caller-pinned-local-evm-readset-v1','unsupported trust anchor')
    need(trust['profile']==profile_pin and claim==trust['claim'],'caller selection')
    need(set(raw)==set(KEYS),'incomplete capture')
    es=descriptor(raw);esid=digest(canonical(es))
    need(esid==trust['readsetDigest'] and esid==claim['captureDigest'],'readset pin')
    need(digest(raw['allocation'])==claim['allocationSha256'],'state allocation pin')
    alloc=strict(raw['allocation'])
    need(canonical(alloc)==raw['allocation'],'ambiguous allocation')
    for address,expected_code in zip(claim['registries'],claim['runtimeHashes'],strict=True):
        code=alloc[address]['code']
        need(code.startswith('0x') and hx(keccak(bytes.fromhex(code[2:])))==expected_code,'runtime at state')
    outcome,view,trace=evaluate(raw,claim)
    overall,axes,complete,base,stateOK,state,flags,t,opened,receipt=view
    v={'overall':str(overall),'axes':list(map(str,axes)),'cellComplete':complete,'baseline':base,'stateAccepted':stateOK,'state':str(state),'flags':str(flags),'timepoint':str(t),'open':str(opened),'receiptHash':hx(receipt),'consulted':trace}
    cr={'schema':'accf.external.result.v0','claimDigest':digest(canonical(claim)),'outcome':outcome,'reasonCode':WHY[outcome],'view':v}
    for entity,x in [('claim',claim),('evidenceSet',es),('result',cr)]:
        Draft202012Validator({**schema,'$ref':'#/$defs/'+entity}).validate(x)
    r={'claimDigest':digest(canonical(claim)),'evidenceSetDigest':esid,'verificationProfileDigest':profile_pin,'resultDigest':digest(canonical(cr)),'outcome':outcome,'reasonCode':WHY[outcome]}
    return r,cr,es
def replay(doc,original_result,raw,claim,trust,pin):
    if trust is None:return 'CANNOT_RECOMPUTE'
    if set(doc)!=set(('claimDigest','evidenceSetDigest','verificationProfileDigest','resultDigest','outcome','reasonCode')) or doc['verificationProfileDigest']!=pin:
        return 'GATE_REJECTED'
    if doc['outcome'] not in WHY or WHY[doc['outcome']]!=doc['reasonCode']:return 'GATE_REJECTED'
    import re
    if any(not isinstance(doc[k],str) or not re.fullmatch('[0-9a-f]{64}',doc[k]) for k in ('claimDigest','evidenceSetDigest','verificationProfileDigest','resultDigest')):return 'GATE_REJECTED'
    try:
        schema=load_profile(pin)
        if any(k not in raw for k in KEYS):return 'CANNOT_RECOMPUTE'
        Draft202012Validator({**schema,'$ref':'#/$defs/result'}).validate(original_result)
        if doc['resultDigest']!=digest(canonical(original_result)) or any(doc[k]!=original_result[k] for k in ('outcome','reasonCode','claimDigest')):return 'GATE_REJECTED'
        r,_,_=result(raw,claim,trust,pin,schema)
    except DependencyUnavailable:return 'CANNOT_RECOMPUTE'
    except (KeyError,ValueError,OSError,ValidationError,DecodingError,TypeError):return 'GATE_REJECTED'
    return 'REPRODUCED' if doc==r else 'DIVERGED'
