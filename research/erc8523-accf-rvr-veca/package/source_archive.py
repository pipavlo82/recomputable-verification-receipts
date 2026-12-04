"""Create ZIP members directly from Git blobs; preserve modes and line endings."""
import pathlib,subprocess as sp,zipfile,datetime,hashlib
def archive(repo,sha,names,output):
    def git(*args):return sp.check_output(['git','-C',str(repo),*args])
    moment=datetime.datetime.fromtimestamp(int(git('show','-s','--format=%ct',sha)),datetime.timezone.utc).timetuple()[:6]
    entries=git('ls-tree','-rz',sha,'--',*names).split(b'\0')
    p=sp.Popen(['git','-C',str(repo),'cat-file','--batch'],stdin=sp.PIPE,stdout=sp.PIPE)
    try:
        with zipfile.ZipFile(output,'w',compression=zipfile.ZIP_DEFLATED) as z:
            for e in filter(None,entries):
                meta,path=e.split(b'\t',1);mode,kind,key=meta.split()
                if kind!=b'blob':raise ValueError('unresolved submodule')
                p.stdin.write(key+b'\n');p.stdin.flush()
                ident,kind,length=p.stdout.readline().split();b=p.stdout.read(int(length))
                if p.stdout.read(1)!=b'\n' or hashlib.sha1(b'blob '+length+b'\0'+b).hexdigest()!=key.decode():raise ValueError('blob identity')
                info=zipfile.ZipInfo(path.decode(),moment);info.create_system=3;info.external_attr=int(mode,8)<<16
                z.writestr(info,b,compress_type=zipfile.ZIP_DEFLATED)
    finally:p.stdin.close();p.wait()
if __name__=='__main__':
    from collect import A,V,R,U
    archive(A,'7fbbf3b8c3dc5a8de098a656ca6474ca9b9115d4',[],U/'accf.zip')
    archive(V,'29155372c6a16f23d1bc2091f2f3671c51e0da4c',['LICENSE','src/erc8404','fixtures/erc8404','evidence/erc8404/core','src/v2/crypto.mjs','research/formal-v1/crypto/package.json','research/formal-v1/crypto/package-lock.json'],U/'veca.zip')
    archive(R,'9dd36e882dd372f264b77b179130948aa5adcbde',['LICENSE','conformance/rvr-v0','docs/spec/RECOMPUTABLE_VERIFICATION_RECEIPTS_V0.md'],U/'rvr.zip')
    archive(A/'lib/forge-std','77041d2ce690e692d6e03cc812b57d1ddaa4d505',[],U/'forge-std.zip')
