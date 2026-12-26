"""Score semantic observations separately from the optional named diagnostics."""
from argparse import ArgumentParser
from pathlib import Path
import json


def exact(left,right):
    wire=lambda value:json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
    return wire(left)==wire(right)


def read_json(path):
    def unique(pairs):
        result={}
        for key,value in pairs:
            if key in result:
                raise ValueError('duplicate JSON member in '+path.name+': '+key)
            result[key]=value
        return result

    return json.loads(path.read_bytes(),object_pairs_hook=unique)


def disagreements(expected, observed, policy='semantic', opt_in=False):
    if not isinstance(observed,dict):
        raise ValueError('answers must be a name-indexed object')
    failures={key:['missing'] for key in expected.keys()-observed.keys()}
    failures.update({key:['unexpected'] for key in observed.keys()-expected.keys()})
    for name in expected.keys() & observed.keys():
        want,have=expected[name],observed[name]
        issue=[]
        if not isinstance(have,dict) or have.get('kind')!=want['kind'] or 'observation' not in have:
            issue.append('answer-contract')
        else:
            if not exact(have['observation'],want['observation']):
                issue.append('observation')
            if policy=='named-lab' and want['kind']=='graph':
                lab=want['lab']
                declared={'checkpoint':lab['checkpoint'],'reason':lab['reason']['opt' if opt_in else 'default']}
                if not exact(have.get('lab'),declared):
                    issue.append('lab')
        if issue:
            failures[name]=issue
    return failures


if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('expected',type=Path)
    p.add_argument('answers',type=Path)
    p.add_argument('--tier',choices=('semantic','named-lab'),default='semantic')
    p.add_argument('--opt-in',action='store_true')
    a=p.parse_args()
    reference=read_json(a.expected)
    observed=read_json(a.answers)
    failures=disagreements(reference,observed,a.tier,a.opt_in)
    print(json.dumps({'scored':len(reference),'disagreements':failures},sort_keys=True))
    raise SystemExit(bool(failures))
