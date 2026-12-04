"""Record release commits, raw fixture hashes, version and file identity."""
from collect import *
import importlib.metadata as im,platform,datetime
def gh(url):
    return json.loads(sp.check_output(['gh','api',url]))
def d(b):return hashlib.sha256(b).hexdigest()
z=json.loads((U/'forum-10.json').read_bytes())
pins={'sources':{},'observedUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'garyReply':{'post':z['id'],'version':z['version'],'postNumber':10,'url':'https://ethereum-magicians.org/t/erc-8523-ai-cell-completeness-framework-accf/30539/10'}}
for k,repo,sha in [('accf','garyyang-finchip/ai-cell-completeness','7fbbf3b8c3dc5a8de098a656ca6474ca9b9115d4'),('veca','trustless-ai/verifiable-execution-claim-authorization','29155372c6a16f23d1bc2091f2f3671c51e0da4c'),('rvr','pipavlo82/recomputable-verification-receipts','9dd36e882dd372f264b77b179130948aa5adcbde')]:
    live=gh('repos/'+repo+'/commits/main')['sha']
    pins['sources'][k]={'repo':repo,'selected':sha,'observedMain':live,'archiveSHA256':d((U/(k+'.zip')).read_bytes())}
    with zipfile.ZipFile(U/(k+'.zip')) as f:
        rows={n:d(f.read(n)) for n in sorted(f.namelist()) if not n.endswith('/')}
        (U/(k+'-files.json')).write_bytes(json.dumps(rows,indent=2).encode())
pr=gh('repos/ethereum/ERCs/pulls/2237')
pins['accfFiling']={'pr':2237,'state':pr['state'],'head':pr['head']['sha'],'repo':pr['head']['repo']['full_name'],'originalSpecSha256':d((U/'official-8523.md').read_bytes())}
pins['erc8404']={'mergedUpdateCommit':'9952d15e9791afe661e6e6d2510009d00e14035f','sha256':d((U/'official-8404.md').read_bytes())}
r=gh('repos/ethereum/ERCs/commits?path=ERCS/erc-8404.md&per_page=1')[0];pins['erc8404']['latestFileCommit']=r['sha']
filing=gh('repos/ethereum/ERCs/pulls/2237/files?per_page=100')
with zipfile.ZipFile(U/'accf.zip') as z:
    check=[]
    for f in filing:
        n=f['filename']
        if n not in z.namelist():check.append({'path':n,'checkoutMatch':None});continue
        b=z.read(n);blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
        check.append({'path':n,'checkoutMatch':blob==f['sha'],'filingGitBlob':f['sha'],'releaseGitBlob':blob})
pins['filingFiles']=check
pins['tools']={'python':sys.version,'system':platform.platform(),'node':sp.check_output(['node','-v']).decode().strip(),'npm':sp.check_output(['npm.cmd','-v']).decode().strip(),'forge':(O/'forge-version.out').read_text().strip(),'forgeStd':(O/'forge-std-pin.out').read_text().strip(),'solc':'0.8.28','pythonPackages':{k:im.version(k) for k in ('jsonschema','eth-abi','eth-utils','eth-hash','pycryptodome')}}
(P/'pins.json').write_bytes((json.dumps(pins,indent=2,sort_keys=True)+'\n').encode())
