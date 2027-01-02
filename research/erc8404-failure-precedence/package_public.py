"""Build deterministic, public-only inventory and evidence ZIP."""
from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parent
excluded={'MANIFEST.json','SHA256SUMS.txt','public-evidence.zip','public-evidence.zip.sha256'}
files=[p for p in sorted(R.rglob('*')) if p.is_file() and not any(x in ('_work','__pycache__') for x in p.relative_to(R).parts) and p.name not in excluded]
manifest={p.relative_to(R).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
(R/'MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8',newline='\n')
(R/'SHA256SUMS.txt').write_text(''.join(h+'  '+n+'\n' for n,h in manifest.items()),encoding='utf-8',newline='\n')
with zipfile.ZipFile(R/'public-evidence.zip','w',zipfile.ZIP_DEFLATED) as z:
 for p in files+[R/'MANIFEST.json',R/'SHA256SUMS.txt']:
  info=zipfile.ZipInfo(p.relative_to(R).as_posix(),(2026,12,2,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16;z.writestr(info,p.read_bytes())
sha=hashlib.sha256((R/'public-evidence.zip').read_bytes()).hexdigest()
(R/'public-evidence.zip.sha256').write_text(sha+'  public-evidence.zip\n',encoding='utf-8',newline='\n')
print(len(files),sha)
