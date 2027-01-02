"""Read historical public RPCs only. These are observations for v0.1.3."""
from collect import A,O
from concurrent.futures import ThreadPoolExecutor
from eth_utils import keccak
import urllib.request,json
summary=json.loads((A/'deployments/sepolia/evidence.json').read_bytes())
def capture(host):
    rows=[]
    def rpc(method,params):
        request={'jsonrpc':'2.0','id':1,'method':method,'params':params}
        post=urllib.request.Request('https://'+host,data=json.dumps(request).encode(),headers={'Content-Type':'application/json','User-Agent':'ACCF-profile-research/1'})
        try:
            answer=json.load(urllib.request.urlopen(post,timeout=9))
            rows.append({'request':request,'response':answer})
            return answer.get('result')
        except Exception as e: rows.append({'request':request,'error':str(e)})
    def record(): (O/('sepolia-'+host+'.json')).write_bytes(json.dumps(rows,indent=2).encode())
    chain=rpc('eth_chainId',[]);header=rpc('eth_getBlockByNumber',[hex(summary['block']),False])
    if isinstance(header,dict) and chain==hex(summary['chainId']):
        block={'blockHash':header['hash'],'requireCanonical':True}
        rpc('eth_getCode',[summary['statements'],block])
        for key,s in summary.items():
            if isinstance(s,dict) and 'unitId' in s and 'receipt' in s:
                data=keccak(text='evaluate(bytes32,bytes32)')[:4].hex()+s['unitId'][2:]+summary['policyId'][2:]
                result=rpc('eth_call',[{'to':summary['statements'],'data':'0x'+data},block]);rows.append({'unit':key,'matchesRecordedReceipt':bool(result and result.endswith(s['receipt'][2:]))})
    record()
if __name__=='__main__':
    with ThreadPoolExecutor(2) as pool:list(pool.map(capture,['ethereum-sepolia-rpc.publicnode.com','sepolia.drpc.org']))
