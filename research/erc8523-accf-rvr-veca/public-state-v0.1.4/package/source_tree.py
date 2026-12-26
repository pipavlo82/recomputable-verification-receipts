"""Record Git tree identity for v0.1.4 contract sources at filing and deployment commits."""
from network import D,jwrite
import subprocess,json
repo='garyyang-finchip/ai-cell-completeness'
def tree(sha):
    r=json.loads(subprocess.check_output(['gh','api','repos/'+repo+'/git/trees/'+sha+'?recursive=1']))
    if r['truncated']:raise ValueError('truncated git tree')
    return {i['path']:i['sha'] for i in r['tree'] if i['type']=='blob' and i['path'].startswith('assets/erc-8523/contracts/')}
old='7fbbf3b8c3dc5a8de098a656ca6474ca9b9115d4';new=json.loads((D/'source/pins.json').read_bytes())['deploymentCommit'];a,b=tree(old),tree(new)
jwrite(D/'source/source-trees.json',dict(referenceRevision=old,deploymentRevision=new,old=a,deployment=b,identical=a==b));print(len(a),len(b),a==b)
