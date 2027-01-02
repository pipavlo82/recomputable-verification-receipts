import subprocess as sp,requests,json,hashlib,pathlib,zipfile,shutil
P=pathlib.Path(__file__).resolve().parent
D=P/'data';U=D/'source';U.mkdir(exist_ok=True)
def write(p,obj):p.write_bytes((json.dumps(obj,sort_keys=True,indent=2)+'\n').encode())
def gh(path):return json.loads(sp.check_output(['gh','api',path]))
repo='garyyang-finchip/ai-cell-completeness';ref=gh('repos/'+repo+'/commits/main')['sha'];V='932b368cdfd433c4d8a1c6ab68f0b3a756b1cf02'
def raw(p):return requests.get(f'https://raw.githubusercontent.com/{repo}/{V}/{p}',timeout=18)
pins={}
for filename in ('transactions.json','evidence.json'):
    paths=['deployments/sepolia/v0.1.4/'+filename,'deployments/sepolia/'+filename]
    attempts=[]
    for path in paths:
        response=raw(path);attempts.append({'path':path,'status':response.status_code})
        if response.ok:break
    response.raise_for_status();data=response.content;(U/filename).write_bytes(data)
    info=gh('repos/'+repo+'/contents/'+path+'?ref='+V)
    assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==info['sha']
    pins[filename]={'gitBlob':info['sha'],'sha256':hashlib.sha256(data).hexdigest(),'attempts':attempts}
post=next(p for p in requests.get('https://ethereum-magicians.org/t/30539/15.json',timeout=15).json()['post_stream']['posts'] if p['post_number']==15)
write(U/'gary-post-15.json',{k:post[k] for k in ('id','post_number','username','version','created_at','updated_at','cooked')})
pr=gh('repos/pipavlo82/recomputable-verification-receipts/pulls/13')
pins.update(accfMain=ref,deploymentCommit=V,filing=gh('repos/ethereum/ERCs/pulls/2237')['head']['sha'],rvrHead=pr['head']['sha'],rvrMain=gh('repos/pipavlo82/recomputable-verification-receipts/commits/main')['sha'],vecaMain=gh('repos/trustless-ai/verifiable-execution-claim-authorization/commits/main')['sha'])
write(U/'pins.json',pins)
baseline=pathlib.Path('D:/PAVLO HQ/Workspaces/erc8523-accf-rvr-veca-lab-20261202')
archive=baseline/'ACCF_RVR_VECA_GARY_REVIEW_2026-12-02.zip'
assert hashlib.sha256(archive.read_bytes()).hexdigest()=='1244c32c27260fa2dce0483b00eaafa21eef760f7578af1c1dcc389c2fc9da91'
shutil.copyfile(archive,U/'historical-profile.zip')
for name in ('ACCFUnitRegistry','ACCFProfileRegistry','ACCFStatementRegistry','IACCFEvidenceAdapter'):
    a=json.loads((baseline/'accf/out'/(name+'.sol')/(name+'.json')).read_bytes());write(U/(name+'.abi.json'),a['abi'])
print(pins); e=json.loads((U/'evidence.json').read_bytes()); t=json.loads((U/'transactions.json').read_bytes());print('evidence',list(e));print('tx',str(t)[:650])
