"""Verify transaction and receipt tries and the parent links to the pinned header."""
from headers import *
from trie import HexaryTrie
from concurrent.futures import ThreadPoolExecutor
from eth_account import Account
from eth_bloom import BloomFilter
from collections import Counter
q=lambda x:int(x,16)
chain=11155111
def signed(t):
    typ=q(t.get('type','0x0'))
    al=[[b(i['address']),list(map(b,i['storageKeys']))] for i in t.get('accessList',[])]
    base=[q(t['gas']),b(t['to']) if t['to'] else b'',q(t['value']),b(t['input'])]
    sig=[q(t.get('yParity',t['v']) if typ else t['v']),q(t['r']),q(t['s'])]
    if not typ:return rlp.encode([q(t['nonce']),q(t['gasPrice']),*base,*sig])
    require(typ in (1,2,3,4),'unhandled tx type '+str(typ))
    fees=[q(t['gasPrice'])] if typ==1 else [q(t['maxPriorityFeePerGas']),q(t['maxFeePerGas'])]
    extra=[]
    if typ==3:extra=[q(t['maxFeePerBlobGas']),list(map(b,t['blobVersionedHashes']))]
    if typ==4:extra=[[[q(v['chainId']),b(v['address']),q(v['nonce']),q(v.get('yParity',v.get('v'))),q(v['r']),q(v['s'])] for v in t['authorizationList']]]
    return bytes([typ])+rlp.encode([q(t['chainId']),q(t['nonce']),*fees,*base,al,*extra,*sig])
def receipt(r):
    typ=q(r.get('type','0x0'));logs=[[b(l['address']),list(map(b,l['topics'])),b(l['data'])] for l in r['logs']]
    return (bytes([typ]) if typ else b'')+rlp.encode([q(r['status']),q(r['cumulativeGasUsed']),b(r['logsBloom']),logs])
def audit():
    rows=json.loads((D/'source/transactions.json').read_bytes())['transactions']
    require(len(rows)==len(set(r['hash'] for r in rows))==57,'unique declared hashes')
    hosts=['ethereum-sepolia-rpc.publicnode.com','sepolia.gateway.tenderly.co','sepolia.rpc.thirdweb.com']
    def one(n):
        records=[];h=read('eth_getBlockByNumber',[hex(n),False],hosts)
        require(header_hash(h)==h['hash'] and q(h['number'])==n,'header '+str(n))
        subset=[r for r in rows if r['block']==n]
        if subset:
            try:
                hf=read('eth_getBlockByNumber',[hex(n),True],hosts);rs=read('eth_getBlockReceipts',[hex(n)],hosts)
                ts=hf['transactions'];require(hf['hash']==h['hash'] and len(rs)==len(ts),'block selected')
                tt=HexaryTrie({});rr=HexaryTrie({})
                for i,(t,r) in enumerate(zip(ts,rs)):
                    key=rlp.encode(i);raw=signed(t);tt[key]=raw;rr[key]=receipt(r)
                    require('0x'+keccak(raw).hex()==t['hash']==r['transactionHash']==h['transactions'][i] and q(r['transactionIndex'])==i,'tx/receipt position')
                require(tt.root_hash==b(h['transactionsRoot']) and rr.root_hash==b(h['receiptsRoot']),'transaction or receipt root')
                member=True;problem=None
            except Exception as exc:
                member=False;problem=str(exc)[:300]
            for row in subset:
                try:
                    i=h['transactions'].index(row['hash']);tx=h['transactions'][i]
                    if member:
                        t=ts[i];r=rs[i];require(q(r['gasUsed'])==q(r['cumulativeGasUsed'])-(q(rs[i-1]['cumulativeGasUsed']) if i else 0),'cumulative gas delta')
                    else:
                        r=read('eth_getTransactionReceipt',[tx],hosts);t=read('eth_getTransactionByHash',[tx],hosts)
                    require(r['blockHash']==h['hash']==t['blockHash'] and r['transactionHash']==tx==t['hash'] and q(r['transactionIndex'])==i and q(r['blockNumber'])==n,'position')
                    require(q(r['status'])==row['status'] and q(r['gasUsed'])==row['gasUsed'] and q(h['timestamp'])==row['timestamp'],'manifest mismatch')
                    require(q(t['chainId'])==chain,'Sepolia signing chain')
                    raw=signed(t);require('0x'+keccak(raw).hex()==tx and Account.recover_transaction(raw).lower()==t['from'].lower(),'signed transaction')
                    if row['from'] in E and isinstance(E[row['from']],str):require(t['from'].lower()==E[row['from']].lower(),'sender alias mismatch')
                    records.append(dict(hash=tx,block=n,call=row['call'],status=row['status'],sender=t['from'],destination=t['to'],index=i,verified=True,tries=member,triesError=problem))
                except Exception as exc:records.append(dict(hash=row['hash'],block=n,verified=False,error=str(exc)[:350],triesError=problem))
        return h,records
    def safe(n):
        try:return one(n)
        except Exception as exc:return {'number':hex(n),'error':str(exc)[:400]},[]
    with ThreadPoolExecutor(5) as pool:results=list(pool.map(safe,range(min(r['block'] for r in rows),N+1)))
    hs=[h for h,_ in results];linked=all('hash' in a and a['hash']==z.get('parentHash') for a,z in zip(hs,hs[1:])) and hs[-1].get('hash')==PIN
    matches=[r for _,records in results for r in records];summary={'parentLinksToPin':linked,'headers':[{k:h[k] for k in ('number','hash','parentHash','error') if k in h} for h in hs],'results':matches,'verified':sum(r['verified'] for r in matches),'trieVerified':sum(r['verified'] and r.get('tries',False) for r in matches)}
    jwrite(D/'transaction-audit.json',summary);print('tx',len(matches),summary['verified'],summary['trieVerified'],linked)
if __name__=='__main__':audit()
