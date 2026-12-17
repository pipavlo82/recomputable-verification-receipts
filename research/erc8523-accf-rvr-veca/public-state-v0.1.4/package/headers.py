from network import *
import rlp
from eth_utils import keccak
PIN='0x7722120612c41d75d633bdea522d82fc934df60d5968912d80ec93ddf3b6bf0b'
def require(v,m):
    if not v:raise ValueError(m)
def b(x):return bytes.fromhex(x[2:])
def header_hash(h):
    names='parentHash sha3Uncles miner stateRoot transactionsRoot receiptsRoot logsBloom difficulty number gasLimit gasUsed timestamp extraData mixHash nonce baseFeePerGas withdrawalsRoot blobGasUsed excessBlobGas parentBeaconBlockRoot requestsHash blockAccessListHash slotNumber'.split()
    nums={'difficulty','number','gasLimit','gasUsed','timestamp','baseFeePerGas','blobGasUsed','excessBlobGas','slotNumber'}
    raw=rlp.encode([int(h[name],16) if name in nums else b(h[name]) for name in names if name in h])
    return '0x'+keccak(raw).hex()
def anchor(h):
    require(header_hash(h)==h['hash']==PIN and int(h['number'],16)==N,'target header hash')
if __name__=='__main__':
    h=header();print(header_hash(h),h['hash']);anchor(h);jwrite(D/'target-header.json',h)
