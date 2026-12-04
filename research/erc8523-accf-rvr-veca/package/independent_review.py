"""Re-run the sealed package in a separate output folder; compare prior outputs."""
import argparse,hashlib,json,pathlib,subprocess as sp,sys,os,zipfile
P=pathlib.Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def review(work,mutations=True):
    work=work.resolve();work.mkdir(parents=True,exist_ok=True)
    if work==P or P in work.parents:raise ValueError('choose output outside evidence directory')
    rows=[]
    def cmd(label,args):
        proc=sp.run(args,cwd=P,capture_output=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
        (work/(label+'.stdout')).write_bytes(proc.stdout);(work/(label+'.stderr')).write_bytes(proc.stderr)
        rows.append({'name':label,'argv':args,'exit':proc.returncode})
    for label,flag in [('normal',[]),('repeat',[]),('optimized',['-O'])]:
        q=work/label;q.mkdir(exist_ok=True);python=[sys.executable,'-B',*flag]
        cmd(label+'-differential',python+['replay.py','--out',str(q)])
        for name,script in [('controls','controls'),('package-controls','package_controls'),('source-audit','audit_sources')]:
            cmd(label+'-'+name,python+[script+'.py','--out',str(q/(name+'.json'))])
        for f in ('complete-bundle','negative-open-bundle','snapshot-bundle','differential','controls','package-controls','source-audit'):
            file=q/(f+'.json');ref=P/'results'/(f+'.json')
            rows.append({'name':label+'-'+f+'-bytes','match':file.exists() and sha(file)==sha(ref)})
    cmd('native-veca',[sys.executable,'-B','veca_controls.py',str(work/'veca-deps'),'--out',str(work/'veca.json')])
    rows.append({'name':'veca-bytes','match':(work/'veca.json').exists() and sha(work/'veca.json')==sha(P/'results/veca.json')})
    if mutations:
        cmd('physical-mutations',[sys.executable,'-B','mutations.py','--out',str(work/'mutations.json')])
        rows.append({'name':'mutations-bytes','match':(work/'mutations.json').exists() and sha(work/'mutations.json')==sha(P/'results/mutations.json')})
    # Exercise the historical frozen generic gate in its own extracted source tree.
    with zipfile.ZipFile(P/'upstream/rvr.zip') as z:z.extractall(work/'rvr-core')
    cmd('rvr-source-gate',[sys.executable,'-B',str(work/'rvr-core/conformance/rvr-v0/adapter.py'),'--check'])
    ok=all(r.get('exit',0)==0 and r.get('match',True) for r in rows)
    (work/'review.json').write_bytes((json.dumps({'ok':ok,'checks':rows},indent=2)+'\n').encode())
    print('Successful:',ok,'checks:',len(rows),'failures:',[r['name'] for r in rows if r.get('exit',0)!=0 or not r.get('match',True)])
    return ok
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('work',type=pathlib.Path);a.add_argument('--skip-mutations',action='store_true');o=a.parse_args()
    sys.exit(int(not review(o.work,not o.skip_mutations)))
