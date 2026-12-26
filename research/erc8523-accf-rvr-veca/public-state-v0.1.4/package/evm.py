"""Read-only native EVM replay from a sparse EIP-1186 witness. No network in execute()."""
from proofs import ub,hx,num,q32,verify_one,need
from network import D,E,N,jwrite
from headers import anchor
from views import U,callargs
from eth.vm.forks.prague import PragueVM
from eth.db.atomic import AtomicDB
from eth.db.backends.memory import MemoryDB
from eth.vm.execution_context import ExecutionContext
from eth.vm.message import Message
from eth.vm.transaction_context import BaseTransactionContext
import json
class Gap(Exception):
    def __init__(self,a,k=None):
        self.address=hx(a);self.slot=k;super().__init__(self.address+((' '+q32(k)) if k is not None else ' (account)'))
def loadw():
    return {p.stem:json.loads(p.read_bytes()) for p in (D/'witness').glob('*.json')}
def db_for(h,w):
    anchor(h);db={};covered={}
    for a,d in w.items():
        need(a==d['address'] and bool(d['proofs']),'witness address');slots=set()
        for record in d['proofs']:
            need(record['blockHash']==h['hash'],'witness block binding')
            ks=list(map(num,record['slots']));verify_one(h,a,ks,record['proof'],ub(d['code']),db);slots.update(ks)
        covered[ub(a)]=slots
    return db,covered
def execute(h,db,cov,call,access=None,gas=30000000):
    anchor(h)
    reads=access if access is not None else {}
    def account(a):
        if a not in cov:raise Gap(a)
        reads.setdefault(hx(a),set())
    class WitnessState(PragueVM.get_state_class()):
        def set_system_contracts(self):
            # This is an existing post-state. Genesis/system deployment writes do not belong in a read-only call.
            pass
        def get_ancestor_hash(self,block_number):
            raise ValueError('unwitnessed BLOCKHASH lookup '+str(block_number))
        def get_storage(self,address,slot,from_journal=True):
            account(address)
            if slot not in cov[address]:raise Gap(address,slot)
            reads[hx(address)].add(q32(slot));return super().get_storage(address,slot,from_journal)
        def get_code(self,address):account(address);return super().get_code(address)
        def get_code_hash(self,address):account(address);return super().get_code_hash(address)
        def get_balance(self,address):account(address);return super().get_balance(address)
        def get_nonce(self,address):account(address);return super().get_nonce(address)
        def account_exists(self,address):account(address);return super().account_exists(address)
        def account_is_empty(self,address):account(address);return super().account_is_empty(address)
    ctx=ExecutionContext(ub(h['miner']),num(h['timestamp']),N,num(h['difficulty']),ub(h['mixHash']),num(h['gasLimit']),[],11155111,num(h['baseFeePerGas']),num(h['excessBlobGas']))
    st=WitnessState(AtomicDB(MemoryDB(dict(db))),ctx,ub(h['stateRoot']))
    target=ub(call['to']);sender=ub(call.get('from','0x'+'00'*20))
    for a in (target,sender,ctx.coinbase):st.mark_address_warm(a)
    for a in st.computation_class.get_precompiles():st.mark_address_warm(a)
    m=Message(gas,target,sender,0,ub(call['data']),st.get_code(target),should_transfer_value=False,is_static=True)
    result=st.computation_class.apply_computation(st,m,BaseTransactionContext(0,sender))
    if result.is_error:raise ValueError('EVM: '+repr(result.error))
    return bytes(result.output)
def verify():
    h=json.loads((D/'target-header.json').read_bytes());db,cov=db_for(h,loadw());results={}
    for n in U:
        reads={}
        try:
            value=execute(h,db,cov,callargs(n),reads);expected=json.loads((D/'views'/(n+'.json')).read_bytes())['return']
            results[n]=dict(status='MATCH' if hx(value)==expected else 'MISMATCH',evmReturn=hx(value))
        except Exception as e:results[n]=dict(status='UNVERIFIABLE',error=type(e).__name__+': '+str(e))
        results[n]['reads']={a:sorted(ks) for a,ks in reads.items()}
        print(n,results[n]['status'],results[n].get('error',''),flush=True)
    jwrite(D/'evm-results.json',results);return results
if __name__=='__main__':verify()
