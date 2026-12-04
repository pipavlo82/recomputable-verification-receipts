"""Supplementary public read-only observations for the older Sepolia deployment."""
import json,urllib.request,concurrent.futures
from eth_utils import keccak
from eth_abi import decode
from collect import A,O
def run(host):
    summ=json.loads((A/'deployments/sepolia/evidence.json').read_bytes())
    reference=json.loads((O/'sepolia-ethereum-sepolia-rpc.publicnode.com.json').read_bytes())[1]['response']['result']
    block={'blockHash':reference['hash'],'requireCanonical':True}
    registry=summ['statements']; log=[]
    def call(method,params):
        body={'jsonrpc':'2.0','id':1,'method':method,'params':params}
        try:
            req=urllib.request.Request('https://'+host,data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
            answer=json.load(urllib.request.urlopen(req,timeout=8));log.append({'request':body,'response':answer});return answer.get('result')
        except Exception as e:log.append({'request':body,'error':str(e)})
    if call('eth_chainId',[])==hex(summ['chainId']):
        header=call('eth_getBlockByHash',[reference['hash'],False])
        if header and header['stateRoot']==reference['stateRoot']:
            call('eth_getProof',[registry,[],block])
            for k in ('alpha','beta','child','group'):
                s=summ[k];payload='0x'+keccak(text='evaluate(bytes32,bytes32)')[:4].hex()+s['unitId'][2:]+summ['policyId'][2:]
                data=call('eth_call',[{'to':registry,'data':payload},block])
                if data:
                    view=decode(['uint8','uint8[3]','bool','bool','bool','uint8','uint32','uint48','uint256','bytes32'],bytes.fromhex(data[2:]))
                    log.append({'unit':k,'receipt':view[-1].hex(),'allComparableFieldsMatch':(view[0],view[2],view[5],view[6],view[7],view[8],'0x'+view[9].hex())==(s['overall'],s['cellComplete'],s['state'],s['flags'],int(header['timestamp'],16),s['open'],s['receipt'])})
    (O/('historical-'+host+'.json')).write_bytes(json.dumps(log,indent=2).encode())
if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(2) as pool:list(pool.map(run,['sepolia.gateway.tenderly.co','ethereum-sepolia-rpc.publicnode.com']))
