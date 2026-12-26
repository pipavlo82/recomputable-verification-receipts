"""Read-only RPC cache. Files record exact inputs, responses and transport failures."""
import hashlib,json,pathlib,requests,os,threading,datetime,time
P=pathlib.Path(__file__).resolve().parent;D=P/'data'
E=json.loads((D/'source/evidence.json').read_bytes())
N=12257378
def jwrite(p,x):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode())
def key(host,method,params):return hashlib.sha256(json.dumps([host,method,params],sort_keys=True,separators=(',',':')).encode()).hexdigest()
def rpc(host,m,args,timeout=12):
    k=key(host,m,args);q=D/'rpc'/host.replace('/','_')/(m+'-'+k+'.json')
    if q.exists():rec=json.loads(q.read_bytes())
    else:
        if os.environ.get('ACCF_OFFLINE'):raise KeyError((host,m,k))
        rec={'host':host,'method':m,'params':args}
        try:
            r=requests.post('https://'+host,json={'jsonrpc':'2.0','id':1,'method':m,'params':args},timeout=timeout)
            rec['http']=r.status_code
            try:rec['answer']=r.json()
            except ValueError:rec['body']=r.text[:1000]
        except requests.RequestException as exc:rec['transport']=type(exc).__name__
        jwrite(q,rec)
    if 'result' not in rec.get('answer',{}) or rec['answer']['result'] is None:raise ValueError(str(rec.get('answer',{}).get('error') or rec.get('transport') or rec.get('http')))
    return rec['answer']['result']
HOSTS=['ethereum-sepolia-rpc.publicnode.com','sepolia.gateway.tenderly.co','ethereum-sepolia.drpc.org','sepolia.drpc.org','ethereum-sepolia.api.onfinality.io/public','ethereum-sepolia.blockpi.network/v1/rpc/public','rpc.sepolia.ethpandaops.io','rpc.sepolia.org','eth-sepolia.public.blastapi.io','endpoints.omniatech.io/v1/eth/sepolia/public','sepolia.rpc.thirdweb.com','1rpc.io/sepolia','ethereum-sepolia.publicnode.com','sepolia.rpc.hoodi.ethpandaops.io']
def read(m,args,hosts=None):
    failures=[]
    for h in hosts or HOSTS[:3]:
        try:return rpc(h,m,args)
        except (KeyError,ValueError) as ex:failures.append((h,str(ex)))
    raise ValueError((m,failures))
def header():return read('eth_getBlockByNumber',[hex(N),False])
def at():return {'blockHash':header()['hash'],'requireCanonical':True}
if __name__=='__main__':
    from concurrent.futures import ThreadPoolExecutor
    import sys
    h=header();print(h['hash'],h['stateRoot'],h['timestamp'],flush=True)
    def probe(host):
        res={}
        for name,m,args in [('chain','eth_chainId',[]),('proof-hash','eth_getProof',[E['statements'],['0x0'],{'blockHash':h['hash'],'requireCanonical':True}]),('proof-height','eth_getProof',[E['statements'],['0x0'],hex(N)])]:
            try:
                v=rpc(host,m,args,7);res[name]=v if name=='chain' else ('PROOF' if v.get('accountProof') and v.get('storageProof') else 'EMPTY')
            except (KeyError,ValueError) as ex:res[name]=str(ex)
            if name=='chain' and res[name]!=hex(11155111):break
        print(host,res,flush=True);return host,res
    with ThreadPoolExecutor(5) as ex:rows=dict(ex.map(probe,HOSTS[:-1]))
    jwrite(D/'proof-probes.json',rows)
