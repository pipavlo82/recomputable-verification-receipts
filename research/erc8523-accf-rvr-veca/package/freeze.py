"""Fixture curator only. Normal offline replay NEVER calls this script."""
from pathlib import Path
import sys, zipfile, json
P=Path(__file__).resolve().parent
Q=P/'profile';sys.path.insert(0,str(Q))
from engine import descriptor,KEYS,WHY
from accf import *
def write(f,x):f.write_bytes((json.dumps(x,indent=2,sort_keys=True)+'\n').encode())
def obj(props):return {'type':'object','additionalProperties':False,'required':list(props),'properties':props}
def fixed(x):return {'const':x}
def arr(x):return {'type':'array','items':x}
string={'type':'string'};boolean={'type':'boolean'}
number={'type':'string','pattern':'^(0|[1-9][0-9]*)$'}
hex32={'type':'string','pattern':'^0x[0-9a-f]{64}$'}
address={'type':'string','pattern':'^0x[0-9a-f]{40}$'}
def arsize(t,n):return {**arr(t),'minItems':n,'maxItems':n}
def expected(n):
    complete={'complete','expiry-before','grant-at','window-at','age-at','live-support','axis-priority','native-three','native-resumed'}
    negative={'negative-open','require-unanimous','live-negative'}
    return 'VERIFIED' if n in complete else 'REFUTED' if n in negative else 'UNVERIFIABLE'
def provision():
    with zipfile.ZipFile(P/'upstream/rvr.zip') as z:
        base='conformance/rvr-v0/'
        m=json.loads(z.read(base+'verification-profile.json'))
        (Q/'generic.schema.json').write_bytes(z.read(base+'verification-profile-manifest.schema.json'))
        defs=json.loads(z.read(base+'rvr.schema.json'))['$defs']
    keys=('context','policy','rows','unit')
    schema={'$schema':'https://json-schema.org/draft/2020-12/schema','$defs':{k:defs[k] for k in ('identifier','digest','decimalLength','presentEvidenceMember','unavailableEvidenceMember','evidenceSet')}}
    schema['$defs']['claim']=obj({'kind':fixed('accf.cell-complete.v0.1.4'),'policy':hex32,'unit':hex32,'accfProfile':hex32,'chain':number,'block':number,'timepoint':number,'authorizationRevision':number,'registries':arsize(address,3),'runtimeHashes':arsize(hex32,3),'captureDigest':defs['digest']})
    view=obj({'overall':number,'axes':arsize(number,3),'cellComplete':boolean,'baseline':boolean,'stateAccepted':boolean,'state':number,'flags':number,'timepoint':number,'open':number,'receiptHash':hex32,'consulted':arr(arsize(string,5))})
    schema['$defs']['claim']['properties']['allocationSha256']=defs['digest']
    schema['$defs']['claim']['required'].append('allocationSha256')
    schema['$defs']['result']=obj({'schema':fixed('accf.external.result.v0'),'outcome':{'enum':list(WHY)},'reasonCode':{'enum':list(WHY.values())},'view':view,'claimDigest':defs['digest']})
    write(Q/'schema.json',schema)
    id='accf-cell-completeness-experimental-v0'
    write(Q/'constraints.schema.json',{'$schema':schema['$schema'],'type':'object','properties':{'profileId':fixed(id),'externalContextPolicy':{'properties':{'mode':fixed('COMMITTED_SNAPSHOTS_ONLY')}}},'required':['profileId','externalContextPolicy']})
    outcomes={f.stem[4:]:expected(f.stem[4:]) for f in sorted((P/'fixtures').glob('lab-*.json'))}
    write(Q/'outcomes.json',outcomes)
    def dep(path,id,required=True):return {'id':id,'path':path,'sha256':digest((Q/path).read_bytes()),'requiredForRecomputation':required}
    m['profileId']=id
    m['profileSchemaContract']={'manifest':dep('generic.schema.json','manifest-schema'),'constraints':dep('constraints.schema.json','profile-constraints')}
    m['verificationSpecification']=dep('SPEC.md','external-accf-spec')
    cv=dep('outcomes.json','lab-outcomes',False);m['conformanceVectorSet']={'id':'external-accf-lab','members':[cv],'digest':digest((cv['path']+'\t'+cv['sha256']+'\n').encode()),'digestRule':m['conformanceVectorSet']['digestRule']}
    s=dep('schema.json','external-accf-schema');m['schemaContracts']=[s]
    for key,pointer in [('canonicalResultContract','result'),('evidenceSetContract','evidenceSet')]:
        m[key].update(schemaPath=s['path'],schemaSha256=s['sha256'],schemaPointer='#/$defs/'+pointer)
    m['reasonCodeNamespace']['verification']=list(WHY.values())
    m['externalContextPolicy']={'mode':'COMMITTED_SNAPSHOTS_ONLY','ambientInputs':'FORBIDDEN','immutableCommitments':['claim.captureDigest','claim.policy','claim.unit','claim.accfProfile','claim.authorizationRevision','claim.chain','claim.block','claim.timepoint','claim.registries','claim.runtimeHashes']}
    m['externalContextPolicy']['immutableCommitments'].append('claim.allocationSha256')
    write(Q/'verification-profile.json',m)
    profile_pin=digest(canonical(m))
    trust={}
    for f in sorted((P/'fixtures').glob('lab-*.json')):
        j=json.loads(f.read_bytes());raw={k:bytes.fromhex(j[k][2:]) for k in keys}
        raw['allocation']=(P/'allocations'/('allocation-'+f.stem[4:]+'.json')).read_bytes()
        c=dec(CONTEXT,raw['context']);u=dec(UNIT,raw['unit']);esid=digest(canonical(descriptor(raw)))
        claim={'kind':'accf.cell-complete.v0.1.4','chain':str(c[0]),'block':str(c[1]),'timepoint':str(c[2]),'registries':list(c[3:6]),'runtimeHashes':[hx(x) for x in c[6:]],'unit':hx(u[0]),'policy':hx(u[1]),'accfProfile':hx(u[2]),'authorizationRevision':str(u[7]),'captureDigest':esid}
        claim['allocationSha256']=digest(raw['allocation'])
        trust[f.stem[4:]]={'kind':'caller-pinned-local-evm-readset-v1','profile':profile_pin,'readsetDigest':esid,'claim':claim}
    write(P/'caller-selections.json',trust)
    (P/'PROFILE_SHA256').write_bytes((profile_pin+'\n').encode())
if __name__=='__main__':provision()
