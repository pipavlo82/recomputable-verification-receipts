"""EIP-1186. Match all response fields against trie leaves, including nonmembership."""
from network import *
from eth_utils import keccak
from trie import HexaryTrie
import rlp
from concurrent.futures import ThreadPoolExecutor
from eth.constants import BLANK_ROOT_HASH,EMPTY_SHA3
def need(cond,msg):
    if not cond:raise ValueError(msg)
def ub(h):return bytes.fromhex(h.removeprefix('0x'))
def num(h):return int(h,16)
def hx(b):return '0x'+b.hex()
def q32(n):return '0x'+n.to_bytes(32,'big').hex()
def get_leaf(root,path,proof,db):
    nodes=[ub(x) for x in proof]
    for x in nodes: db[keccak(x)]=x
    return HexaryTrie.get_from_proof(root,path,[rlp.decode(x) for x in nodes])
def verify_one(anchor,address,slots,proof,code,db):
    need(proof['address'].lower()==address,'account selection')
    root=ub(anchor['stateRoot'])
    raw=get_leaf(root,keccak(ub(address)),proof['accountProof'],db)
    if raw:nonce,bal,sroot,chash=rlp.decode(raw)
    else:nonce,bal,sroot,chash=b'',b'',BLANK_ROOT_HASH,EMPTY_SHA3
    need(int.from_bytes(nonce,'big')==num(proof['nonce']) and int.from_bytes(bal,'big')==num(proof['balance']),'account scalars')
    need(sroot==ub(proof['storageHash']) and chash==ub(proof['codeHash']) and keccak(code)==chash,'account/code preimage')
    db[chash]=code
    rows=proof['storageProof'];got={num(s['key']) for s in rows}
    need(len(rows)==len(got) and got==set(slots),'storage proof coverage')
    for x in rows:
        n=num(x['key']);leaf=get_leaf(sroot,keccak(n.to_bytes(32,'big')),x['proof'],db)
        value=int.from_bytes(rlp.decode(leaf),'big') if leaf else 0
        need(value==num(x['value']),'storage leaf')
def collect(address,slots):
    slots=sorted(set(slots))
    hosts=['sepolia.rpc.thirdweb.com','sepolia.gateway.tenderly.co','ethereum-sepolia-rpc.publicnode.com']
    # Some providers cap response size or number of keys. Accept only a proved value at the selected root.
    out=[];h=header()
    code=ub(read('eth_getCode',[address,at()],hosts))
    chunks=[slots[i:i+12] for i in range(0,len(slots),12)] or [[]]
    for chunk in chunks:
        errs=[]
        for host in hosts:
            try:
                pr=rpc(host,'eth_getProof',[address,[q32(n) for n in chunk],at()],22)
                verify_one(h,address,chunk,pr,code,{})
                out.append({'host':host,'blockHash':h['hash'],'slots':[q32(n) for n in chunk],'proof':pr});break
            except Exception as e:errs.append((host,str(e)[:200]))
        else:raise ValueError((address,chunk,errs))
    return {'address':address,'code':hx(code),'proofs':out}
def initial():
    union={}
    for f in (D/'access').glob('*.json'):
        for addr,slots in json.loads(f.read_bytes()).items():union.setdefault(addr,set()).update(map(num,slots))
    for k in ('statements','units','profiles','adapter8419','adapter8468','adapter8490','referenceAsfBindings','referenceAsfSpecifications','referenceKya','referenceKyaSchemes','referenceMeditation','gate'):
        union.setdefault(E[k].lower(),set())
    union.setdefault('0x'+'00'*20,set())
    def one(k):
        try:
            view=collect(k,union[k]);jwrite(D/'witness'/(k+'.json'),view);return k,len(union[k]),'OK'
        except Exception as ex:return k,len(union[k]),str(ex)[:650]
    with ThreadPoolExecutor(4) as pool:r=list(pool.map(one,sorted(union)))
    jwrite(D/'proof-collection.json',r);print(r)
if __name__=='__main__':initial()
