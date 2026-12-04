from network import *
from headers import header_hash
from proofs import *
def capture_adjacent():
    prior=read('eth_getBlockByNumber',[hex(N-1),False]);h=header()
    need(prior['hash']==h['parentHash']==header_hash(prior),'prior header');a=E['statements'].lower()
    for host in ['rpc.sepolia.ethpandaops.io','sepolia.rpc.thirdweb.com','sepolia.gateway.tenderly.co']:
        try:
            pr=rpc(host,'eth_getProof',[a,[],hex(N-1)])
            code=ub(read('eth_getCode',[a,hex(N-1)],['ethereum-sepolia-rpc.publicnode.com','sepolia.rpc.thirdweb.com']))
            verify_one(prior,a,[],pr,code,{});jwrite(D/'adjacent.json',dict(block=prior,address=a,proof=pr,code=hx(code),provider=host));print('authenticated predecessor',prior['hash']);return
        except ValueError as e:print(host,str(e)[:100])
    raise RuntimeError('prior proof unavailable')
if __name__=='__main__':capture_adjacent()
