"""Build the public questions and independently specified expected observations."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE/'oracles'))
from controls import build, encoded, expectation, ok
from v5_controls import expected_report, extend, shape_negatives
from uri_controls import components, graph_controls

V4_ZIP = '5cab5ffa293e54374af05751755875156ac93b6b6bf8059b05c1197fb30f8538'
RFC_TEXT = '3102dae4b68cebe40337730312fcb612297b8928547267e8b3d1ee6002b2d683'


def rfc_examples(blob):
    if sha256(blob).hexdigest() != RFC_TEXT:
        raise ValueError('RFC 3986 text digest')
    text = blob.decode()
    start = text.index('\n5.4.1.  Normal Examples\n')
    stop = text.index('\n6.  Normalization and Comparison\n', start)
    pairs = re.findall(r'^\s+"([^"]*)"\s+=\s+"([^"]*)"', text[start:stop], re.M)
    if len(pairs) != 42:
        raise ValueError('RFC §5.4 strict examples inventory')
    return [dict(id=f'rfc3986-5.4-{i:02}',category='RFC3986-5.4',mode='resolve',
                 base='http://a/b/c/d;p?q',input=ref,expected=target)
            for i,(ref,target) in enumerate(pairs,1)]


def graph_expectation(row):
    arm,reason = row['expectedArm'],row['expectedReason']
    if arm == 'REPRODUCED':
        if reason != 'IDENTICAL':
            raise ValueError('unrecognized positive independent graph oracle')
        return ok()
    if arm == 'CANNOT_RECOMPUTE' and reason == 'SCHEMA_URI_CAPABILITY_UNAVAILABLE':
        return expectation('hold','dialect-capabilities',reason)
    if arm == 'GATE_REJECTED':
        stage = 'constraints' if reason == 'PROFILE_CONSTRAINTS_INVALID' else 'dialect-bindings'
        return expectation('gate',stage,reason)
    raise ValueError('unrecognized independent graph oracle')


def make(v4_path, rfc_path, out):
    if sha256(v4_path.read_bytes()).hexdigest() != V4_ZIP:
        raise ValueError('frozen public V4 ZIP digest')
    with ZipFile(v4_path) as z:
        name, = [n for n in z.namelist() if n.rsplit('/',1)[-1]=='VECTORS.json']
        frozen = json.loads(z.read(name))
    seed = next(row for row in frozen if row['id']=='absent-matching')
    previous = build(seed,extend)
    graph = previous + [{'input':row['input'],'expected':graph_expectation(row)} for row in graph_controls(frozen)]
    uri = components() + rfc_examples(rfc_path.read_bytes())
    if (len(previous),len(graph),len(uri)) != (134,172,159):
        raise ValueError('unexpected corpus inventory')
    questions, answers = [], {}
    for entry in graph:
        row,want = entry['input'],entry['expected']
        name = row['id']
        questions.append({'name':name,'kind':'graph','input':row})
        answers[name] = {
            'kind':'graph','observation':{'report':expected_report(want),'resultHex':want['resultHex']},
            'lab':{'checkpoint':want['semantic']['checkpoint'],
                   'reason':{key:value['diagnostics']['reason'] for key,value in want['reports'].items()}}
        }
    for row in uri:
        questions.append({'name':row['id'],'kind':'uri','input':{k:row[k] for k in ('mode','base','input')}})
        answers[row['id']] = {'kind':'uri','observation':row['expected']}
    if len(answers) != len(questions):
        raise ValueError('duplicate case name')
    out.mkdir(parents=True,exist_ok=True)
    for name,value in {
        'INPUTS.json':questions,'EXPECTED.json':answers,'NEGATIVE_REPORTS.json':shape_negatives(previous),
    }.items():
        (out/name).write_bytes(encoded(value)+b'\n')


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('--v4',type=Path,required=True)
    parser.add_argument('--rfc',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    make(args.v4,args.rfc,args.out)
