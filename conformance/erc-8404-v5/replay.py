"""Replay the public V5 corpus against both published lab models."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import sys
import json

from adapter import answer, SUBJECTS
from score import disagreements, exact, read_json

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'oracles'))
from v5_controls import check_report

MODES={'python':('normal','repeat','optimized','isolated','isolated-optimized'),
       'typescript':('normal','repeat')}


def semantic_view(answers):
    return {k:{'kind':v['kind'],'observation':v['observation']} for k,v in answers.items()}


def run(bun, subjects, output):
    questions=read_json(HERE/'INPUTS.json')
    expected=read_json(HERE/'EXPECTED.json')
    rejects=read_json(HERE/'NEGATIVE_REPORTS.json')
    if (len(questions),len(expected),len(rejects))!=(331,331,18):
        raise ValueError('public corpus inventory')
    if {row['name'] for row in questions}!=expected.keys():
        raise ValueError('expected names differ from questions')
    if any(check_report(report,result) for _,report,result in rejects):
        raise ValueError('invalid report accepted by structural oracle')
    baseline=None
    ledger={}
    for language,modes in MODES.items():
        for mode in modes:
            for opted in (False,True):
                tag=language+'/'+mode+('/opt' if opted else '/default')
                data=answer(questions,language,mode,opted,bun,subjects)
                errors=disagreements(expected,data,'named-lab',opted)
                if errors:
                    raise ValueError(f'{tag} observation mismatch: {errors}')
                shaped=[key for key,row in data.items() if row['kind']=='graph'
                        and not check_report(row['observation']['report'],row['observation']['resultHex'])]
                if shaped:
                    raise ValueError(f'{tag} malformed named observation: {shaped}')
                view=semantic_view(data)
                if baseline is None:
                    baseline=view
                elif not exact(baseline,view):
                    raise ValueError(f'{tag} broke cross-language, repeat or opt-in invariance')
                raw=(json.dumps(data,sort_keys=True,separators=(',',':'),ensure_ascii=True)+'\n').encode()
                ledger[tag]={'cases':len(data),'answerSha256':sha256(raw).hexdigest()}
    record={'graph':sum(1 for row in questions if row['kind']=='graph'),
            'uri':sum(1 for row in questions if row['kind']=='uri'),
            'reportShapeNegatives':len(rejects),'runs':ledger}
    raw=(json.dumps(record,indent=2,sort_keys=True)+'\n').encode()
    if output is not None:
        output.write_bytes(raw)
    print(f"{record['graph']} graph and {record['uri']} URI cases across {len(ledger)} batches; {len(rejects)} report-shape negatives rejected")


if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--bun',default='bun')
    p.add_argument('--subjects',type=Path,default=SUBJECTS)
    p.add_argument('--output',type=Path)
    a=p.parse_args()
    run(a.bun,a.subjects.resolve(),a.output)
