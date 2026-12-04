"""Two upstream VECA Node dependencies, exactly pinned by its npm lock."""
import base64,hashlib,io,json,pathlib,tarfile,zipfile,urllib.request
P=pathlib.Path(__file__).resolve().parent
def install(root=None):
    with zipfile.ZipFile(P/'upstream/veca.zip') as z:lock=json.loads(z.read('research/formal-v1/crypto/package-lock.json'))
    for k,r in lock['packages'].items():
        if not k:continue
        if k not in ('node_modules/@noble/curves','node_modules/@noble/hashes'):raise ValueError('unexpected dependency')
        name=r['resolved'].split('/')[-1]
        path=P/'upstream'/name
        raw=urllib.request.urlopen(r['resolved'],timeout=20).read() if root is None else path.read_bytes()
        if 'sha512-'+base64.b64encode(hashlib.sha512(raw).digest()).decode()!=r['integrity']:raise ValueError('npm integrity')
        if root is None:path.write_bytes(raw);continue
        dest=root/k
        with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as t:
            for member in t:
                parts=pathlib.PurePosixPath(member.name).parts
                if not parts or parts[0]!='package' or '..' in parts or '\\' in member.name or ':' in member.name:raise ValueError('invalid archive path')
                if member.isdir():continue
                if not member.isfile():raise ValueError('unexpected archive member')
                file=dest.joinpath(*parts[1:]);file.parent.mkdir(parents=True,exist_ok=True)
                file.write_bytes(t.extractfile(member).read())
if __name__=='__main__':install()
