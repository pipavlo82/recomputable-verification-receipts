"""Offline validation of pinned source members, filed blobs and historical RPC reads."""
import argparse,hashlib,json,pathlib,zipfile
from eth_abi import decode
from eth_utils import keccak
P=pathlib.Path(__file__).resolve().parent;U=P/'upstream';O=P/'observations'
def sha(b):return hashlib.sha256(b).hexdigest()
def audit():
    pins=json.loads((P/'pins.json').read_bytes());source={}
    for name,ref in pins['sources'].items():
        f=U/(name+'.zip');index=json.loads((U/(name+'-files.json')).read_bytes())
        with zipfile.ZipFile(f) as z:
            rows={n:sha(z.read(n)) for n in z.namelist() if not n.endswith('/')}
        source[name]={'members':len(rows),'pass':sha(f.read_bytes())==ref['archiveSHA256'] and rows==index}
    with zipfile.ZipFile(U/'accf.zip') as z:
        matched=0
        for row in pins['filingFiles']:
            b=z.read(row['path']);blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest();matched+=blob==row['filingGitBlob']
        spec=z.read('ERCS/erc-8523.md');summary=json.loads(z.read('deployments/sepolia/evidence.json'))
    checks={'matched':matched,'total':len(pins['filingFiles']),'specExact':spec==(U/'official-8523.md').read_bytes()}
    units={v['unitId'][2:]:k for k,v in summary.items() if isinstance(v,dict) and 'unitId' in v}
    historical={}; anchor=None
    for file in sorted(list(O.glob('historical-*.json'))+list(O.glob('sepolia-*.json'))):
        records=json.loads(file.read_bytes())
        chain=next((x.get('response',{}).get('result') for x in records if x.get('request',{}).get('method')=='eth_chainId'),None)
        header=next((x.get('response',{}).get('result') for x in records if x.get('request',{}).get('method') in ('eth_getBlockByHash','eth_getBlockByNumber')),None)
        if chain!=hex(summary['chainId']) or not header:continue
        if int(header['number'],16)!=summary['block']:raise ValueError('height')
        block={'blockHash':header['hash'],'requireCanonical':True}
        tup=(chain,header['hash'],header['stateRoot'],header['timestamp'])
        if anchor is not None and tup!=anchor:raise ValueError('inconsistent historical header')
        anchor=tup;outputs={}
        for x in records:
            if x.get('request',{}).get('method')!='eth_call':continue
            call,at=x['request']['params']
            if call['to'].lower()!=summary['statements'].lower() or at!=block:raise ValueError('wrong target or block')
            data=call['data'];key=units[data[10:74]]
            if data[:10]!='0x'+keccak(text='evaluate(bytes32,bytes32)')[:4].hex() or data[74:]!=summary['policyId'][2:]:raise ValueError('wrong function or policy')
            val=x.get('response',{}).get('result')
            if val is None:outputs[key]='UNAVAILABLE';continue
            v=decode(['uint8','uint8[3]','bool','bool','bool','uint8','uint32','uint48','uint256','bytes32'],bytes.fromhex(val[2:]));s=summary[key]
            same=(v[0],v[2],v[5],v[6],v[7],v[8],'0x'+v[-1].hex())==(s['overall'],s['cellComplete'],s['state'],s['flags'],int(header['timestamp'],16),s['open'],s['receipt'])
            outputs[key]='MATCH' if same else 'MISMATCH'
        historical[file.name]=outputs
    matched_units=sorted({k for obs in historical.values() for k,v in obs.items() if v=='MATCH'})
    return {'archives':source,'filing':checks,'erc8404Spec':sha((U/'official-8404.md').read_bytes()),'historicalAnchor':anchor,'v013Rpc':historical,'matchingUnits':matched_units,'pass':all(x['pass'] for x in source.values()) and matched==checks['total'] and checks['specExact'] and len(matched_units)==4 and all(v!='MISMATCH' for x in historical.values() for v in x.values())}
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=pathlib.Path);a=ap.parse_args();r=audit()
    if a.out:a.out.write_bytes((json.dumps(r,indent=2,sort_keys=True)+'\n').encode())
    print(r['archives'],r['filing'],r['matchingUnits'],r['pass']);raise SystemExit(int(not r['pass']))
