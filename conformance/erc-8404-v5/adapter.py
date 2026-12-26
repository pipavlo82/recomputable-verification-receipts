"""Run one candidate subject against a questions-only batch."""
from argparse import ArgumentParser
from pathlib import Path
import json
import subprocess
import sys

HERE=Path(__file__).resolve().parent
SUBJECTS=HERE.parents[1]/'post-disclosure/consolidated-v5/subjects'
ENTRY="""import runpy,sys
from pathlib import Path
script=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(script.parent))
runpy.run_path(str(script),run_name='__main__')
"""


def launch(path, language, mode, rows, bun):
    if language=='python':
        flags=['-B']
        if 'isolated' in mode:
            flags.append('-I')
        if 'optimized' in mode:
            flags.append('-O')
        entry=['-c',ENTRY,str(path)] if 'isolated' in mode else [str(path)]
        command=[sys.executable,*flags,*entry]
    else:
        command=[bun,str(path)]
    result=subprocess.run(command,input=json.dumps(rows,ensure_ascii=True).encode(),
                          capture_output=True,check=True,timeout=90,cwd=path.parent)
    data=json.loads(result.stdout)
    if not isinstance(data,list) or len(data)!=len(rows):
        raise ValueError('subject response inventory')
    return data


def answer(questions, language, mode, opt_in, bun='bun', subjects=SUBJECTS):
    if len({row['name'] for row in questions})!=len(questions):
        raise ValueError('duplicate questions')
    if any(row['kind'] not in ('graph','uri') for row in questions):
        raise ValueError('unknown question kinds')
    graph=[r for r in questions if r['kind']=='graph']
    uri=[r for r in questions if r['kind']=='uri']
    suffix='py' if language=='python' else 'ts'
    output={}
    results=launch(subjects/f'model.{suffix}',language,mode,
                   [{**r['input'],'reportOptIn':opt_in} for r in graph],bun)
    for item,observed in zip(graph,results,strict=True):
        report=observed['reportV5']
        result_hex=observed['resultHex']
        output[item['name']]={'kind':'graph','observation':{'report':report,'resultHex':result_hex},
                             'lab':{'checkpoint':observed['trace'][-1],'reason':observed['diagnostics']['reason']}}
    components=launch(subjects/f'uri_probe.{suffix}',language,mode,[r['input'] for r in uri],bun)
    for item,value in zip(uri,components,strict=True):
        output[item['name']]={'kind':'uri','observation':value}
    return output


if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('questions',type=Path)
    p.add_argument('answers',type=Path)
    p.add_argument('--language',choices=('python','typescript'),required=True)
    p.add_argument('--mode',choices=('normal','repeat','optimized','isolated','isolated-optimized'),default='normal')
    p.add_argument('--opt-in',action='store_true')
    p.add_argument('--bun',default='bun')
    p.add_argument('--subjects',type=Path,default=SUBJECTS)
    a=p.parse_args()
    items=answer(json.loads(a.questions.read_bytes()),a.language,a.mode,a.opt_in,a.bun,a.subjects.resolve())
    a.answers.write_bytes((json.dumps(items,sort_keys=True,separators=(',',':'),ensure_ascii=True)+'\n').encode())
