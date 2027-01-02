from network import *
from eth_utils import keccak
from concurrent.futures import ThreadPoolExecutor
U=['alpha','beta','child','group']
def callargs(n):
    return {'to':E['statements'],'data':'0x'+keccak(text='evaluate(bytes32,bytes32)')[:4].hex()+E[n]['unitId'][2:]+E['policyId'][2:]}
def get(n):
    a=callargs(n);v=read('eth_call',[a,at()],['sepolia.gateway.tenderly.co','ethereum-sepolia-rpc.publicnode.com','sepolia.rpc.thirdweb.com'])
    jwrite(D/'views'/(n+'.json'),{'call':a,'block':at(),'return':v});print(n,'view',len(v),flush=True)
    for host,method,params in [
        ('sepolia.rpc.thirdweb.com','eth_createAccessList',[a,hex(N)]),
        ('sepolia.gateway.tenderly.co','eth_createAccessList',[a,hex(N)]),
        ('ethereum-sepolia-rpc.publicnode.com','eth_createAccessList',[a,hex(N)]),
        ('sepolia.gateway.tenderly.co','debug_traceCall',[a,hex(N),{'tracer':'prestateTracer'}])]:
        try:
            res=rpc(host,method,params,25)
            if 'error' in res:raise ValueError(str(res['error']))
            if method=='eth_createAccessList':acc={r['address'].lower():r['storageKeys'] for r in res['accessList']}
            else:acc={k.lower():list(val.get('storage',{})) for k,val in res.items()}
            if sum(map(len,acc.values()))<1:raise ValueError('empty access list')
            print(n,host,'accounts/slots',len(acc),sum(map(len,acc.values())),flush=True);jwrite(D/'access'/(n+'.json'),acc);return
        except ValueError as exc:print(n,host,str(exc)[:70],flush=True)
if __name__=='__main__':
    with ThreadPoolExecutor(3) as ex:list(ex.map(get,U))
