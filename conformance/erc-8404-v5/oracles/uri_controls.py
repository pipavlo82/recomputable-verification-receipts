"""Independent expectations for the URI grammar and authenticated graph."""
from copy import deepcopy
import json

from controls import digest

D = 'https://json-schema.org/draft/2020-12/schema'
A = 'https://example.invalid/a/root'
U = 'urn:independent:unsupported'


def encoded(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode('utf-8')


def components():
    records = []

    def add(group, name, mode, value, expect, base=''):
        records.append(dict(id=name,category=group,mode=mode,input=value,base=base,expected=expect))

    for name,value,expected in (
        ('empty','',[None,None,'',None,None]),('empty-authority','//',[None,'','',None,None]),
        ('all-parts','s://a@host:9/a//b?x?y#z?f',['s','a@host:9','/a//b','x?y','z?f']),
        ('query-empty','?',[None,None,'','',None]),('fragment-empty','#',[None,None,'',None,'']),
        ('colon-later-path','a/b:c',[None,None,'a/b:c',None,None]),
        ('scheme-opaque','x+y.z-1:token',['x+y.z-1',None,'token',None,None]),
        ('raw-user-empty','//u:@host:',[None,'u:@host:','',None,None]),
        ('registered-name-subdelim','//my!host/a',[None,'my!host','/a',None,None]),
        ('digit-authority-ambiguous-reg-name','//999.01.0.1/',[None,'999.01.0.1','/',None,None]),
        ('percent-host','//%65xample.invalid',[None,'%65xample.invalid','',None,None]),
        ('registered-escaped-at','//user%40name@example.invalid',[None,'user%40name@example.invalid','',None,None]),
    ):
        add('grammar',name,'parse',value,expected)
    for group,name,value in (
        ('authority','authority-two-at','https://u@x@a.invalid'),
        ('authority','bracket-in-regname','https://a]b.invalid/'),
        ('authority','unclosed-bracket','https://[::1/a'),
        ('authority','unbracketed-ipv6','https://::1/a'),
        ('authority','invalid-ipv6','https://[ff::zz]/'),
        ('authority','bad-ipv4-tail','https://[::ffff:192.001.2.1]/'),
        ('authority','zone-outside-rfc3986','https://[fe80::1%25eth0]/'),
        ('authority','ipvfuture-empty-address','https://[v1.]/'),
        ('authority','ipvfuture-bad-version','https://[vZ.a]/'),
        ('port','alphabetic-port','https://a.invalid:abc/'),
        ('port','negative-port','https://a.invalid:-1/'),
        ('port','pct-port','https://a.invalid:%38/'),
        ('port','ipv6-alpha-port','https://[::1]:a'),
        ('port','multiple-port-delimiters','https://a.invalid:80:90'),
        ('relative','bad-first-scheme','1bad:x'),
        ('relative','raw-backslash','https://a.invalid\\evil'),
        ('relative','trailing-lf','/a\n'),
        ('relative','raw-tab','a\tb'),
        ('relative','raw-iri','/é'),
        ('query','bracket-in-query','/a?x[2]'),
        ('query','literal-space','/a?x=a b'),
        ('fragment','second-delimiter','/a#k#f'),
        ('fragment','bracket-in-fragment','/a#[x]'),
        ('percent','pct-short-path','/a%2'),
        ('percent','pct-bad-query','/a?q=%GG'),
        ('percent','pct-bad-fragment','#x%'),
        ('percent','pct-bad-authority','https://a%XZ.invalid'),
    ):
        add(group,name,'parse',value,'INVALID_URI')
    for group,name,value,key in (
        ('authority','case-normal','HTTPS://ExAmPlE.INVALID','https://example.invalid/'),
        ('authority','escaped-host','https://%65xample.invalid/a','https://example.invalid/a'),
        ('authority','ipv4-host','http://192.0.2.1','http://192.0.2.1/'),
        ('authority','ipv6-rfc5952-first-tie','https://[2001:0:0:1:0:0:1:1]','https://[2001::1:0:0:1:1]/'),
        ('authority','ipv6-rfc5952-longest','https://[2001:0:0:1:0:0:0:1]','https://[2001:0:0:1::1]/'),
        ('authority','ipv6-rfc5952-one-zero','https://[2001:0:1:2:3:4:5:6]','https://[2001:0:1:2:3:4:5:6]/'),
        ('authority','ipv6-v4-tail','https://[::ffff:c000:201]','https://[::ffff:192.0.2.1]/'),
        ('authority','ipv6-other-v4-tail','https://[2001:db8::192.0.2.1]','https://[2001:db8::c000:201]/'),
        ('authority','future-literal','https://[VF.a:B]','https://[vf.a:b]/'),
        ('port','absent-port','https://a.invalid/','https://a.invalid/'),
        ('port','empty-port','https://a.invalid:/','https://a.invalid/'),
        ('port','https-default-port','https://a.invalid:00443/a','https://a.invalid/a'),
        ('port','http-default-port','http://a.invalid:80/a','http://a.invalid/a'),
        ('port','non-default-port','https://a.invalid:8443/a','https://a.invalid:8443/a'),
        ('port','zero-port-lexical','http://a.invalid:000/','http://a.invalid:0/'),
        ('port','numeric-port-no-transport','https://a.invalid:654321/','https://a.invalid:654321/'),
        ('query','empty-query-kept','https://a.invalid/a?','https://a.invalid/a?'),
        ('query','query-order-kept','https://a.invalid/a?b=2&a=1&b=3','https://a.invalid/a?b=2&a=1&b=3'),
        ('query','query-dot-data-kept','https://a.invalid/a?q=/.././x','https://a.invalid/a?q=/.././x'),
        ('query','query-plus-kept','https://a.invalid/a?q=ab+cd%2bef','https://a.invalid/a?q=ab+cd%2Bef'),
        ('query','query-escaped-reserved','https://a.invalid/a?q=x%26k%3dx','https://a.invalid/a?q=x%26k%3Dx'),
        ('fragment','id-empty-fragment','https://a.invalid/?x#','https://a.invalid/?x'),
        ('percent','unreserved-decode','https://a.invalid/%7e%41?q=%7E%41','https://a.invalid/~A?q=~A'),
        ('percent','reserved-preserve','https://a.invalid/a%2fb?x=%3f%23','https://a.invalid/a%2Fb?x=%3F%23'),
        ('percent','opaque-binary-escape','https://a.invalid/%ff','https://a.invalid/%FF'),
        ('percent','do-not-double-decode','https://a.invalid/%252e%252e','https://a.invalid/%252e%252e'),
        ('percent','encoded-dots-normalform','https://a.invalid/a/%2e%2e/c','https://a.invalid/c'),
        ('relative','double-slash-path-preserved','https://a.invalid/a//b','https://a.invalid/a//b'),
        ('urn','nid-case-nss-kept','URN:RvR:Case:%7e','urn:rvr:Case:%7E'),
        ('urn','nss-unreserved-literal-kept','urn:rvr:Case:~','urn:rvr:Case:~'),
        ('urn','nss-reserved-escape-kept','urn:rvr:Case:%2c','urn:rvr:Case:%2C'),
        ('urn','opaque-slash-dot-kept','urn:rvr:a/../Case','urn:rvr:a/../Case'),
    ):
        add(group,name,'id',value,[key,'' if value.endswith('#') else None])
    for group,name,value,outcome in (
        ('authority','http-empty-host','https:///a','INVALID_URI'),
        ('authority','userinfo-outside-profile','https://u:p@a.invalid/a','INVALID_URI'),
        ('authority','http-no-authority','https:item','INVALID_URI'),
        ('relative','relative-id-no-base','child','INVALID_URI'),
        ('fragment','id-nonempty-fragment','https://a.invalid/a#frag','INVALID_URI'),
        ('scheme','valid-ftp-outside-profile','ftp://a.invalid/a','UNSUPPORTED_URI'),
        ('scheme','valid-file-outside-profile','file:///path/a','UNSUPPORTED_URI'),
        ('urn','short-nid','urn:r:a','INVALID_URI'),
        ('urn','invalid-nid-trailing-hyphen','urn:rr-:a','INVALID_URI'),
        ('urn','missing-nss','urn:rvr:','INVALID_URI'),
        ('urn','urn-wrong-query-delimiter','urn:rvr:a?hello','INVALID_URI'),
        ('urn','empty-urn-component','urn:rvr:a?+','INVALID_URI'),
        ('urn','valid-urn-rq-unavailable','urn:rvr:a?+resolve?=accept=1','UNSUPPORTED_URI'),
        ('urn','valid-urn-q-unavailable','urn:rvr:a?=q=1','UNSUPPORTED_URI'),
        ('urn','urn-authority-not-allowed','urn://example.invalid/rvr:a','INVALID_URI'),
    ):
        add(group,name,'id',value,outcome)
    for name,base,value,target in (
        ('query-replaces','https://a.invalid/a?q=1','?q=2',['https://a.invalid/a?q=2',None]),
        ('empty-query-replaces','https://a.invalid/a?q=1','?',['https://a.invalid/a?',None]),
        ('empty-reference-inherits','https://a.invalid/a?old=1','',['https://a.invalid/a?old=1',None]),
        ('fragment-inherits-query','https://a.invalid/a?old=1','#sec',['https://a.invalid/a?old=1','sec']),
        ('path-clears-query','https://a.invalid/a?old=1','b',['https://a.invalid/b',None]),
        ('absolute-path-clears-query','https://a.invalid/a?old=1','/b',['https://a.invalid/b',None]),
        ('network-authority-replaces','https://a.invalid/a?old','//B.INVALID:443/path?q=2',['https://b.invalid/path?q=2',None]),
        ('absolute-host-clears-query','https://a.invalid/a?old','https://b.invalid',['https://b.invalid/',None]),
        ('ref-under-empty-path','https://a.invalid','b',['https://a.invalid/b',None]),
        ('root-merge-no-extra-slash','https://a.invalid/','b',['https://a.invalid/b',None]),
        ('double-slash-relative','https://a.invalid/x/y','z//w',['https://a.invalid/x/z//w',None]),
        ('encoded-absolute-looking-ref-is-relative','https://a.invalid/a','https%3a%2f%2fb.invalid',['https://a.invalid/https%3A%2F%2Fb.invalid',None]),
        ('urn-fragment-only','urn:rvr:Name','#x',['urn:rvr:Name','x']),
        ('urn-relative-outside-profile','urn:rvr:Name','sub','UNSUPPORTED_URI'),
        ('synthetic-role-pointer','@role:a','#/foo',['@role:a','/foo']),
        ('synthetic-role-no-query','@role:a','?x','INVALID_URI'),
    ):
        add('relative',name,'address',value,target,base)
    for name,fragment,target in (
        ('no-fragment',None,['','']),('empty-fragment','',['','']),
        ('pointer-escaped-slash','%2F%24defs%2Fa~1b',['pointer','/$defs/a~1b']),
        ('pointer-utf8','/%E2%82%AC',['pointer','/€']),
        ('pointer-nul','/a%00b',['pointer','/a\x00b']),
        ('pointer-single-decode','/%252F',['pointer','/%2F']),
        ('bad-pointer-tilde','/a~2','INVALID_URI'),('bad-pointer-trailing-tilde','/a~','INVALID_URI'),
        ('fragment-invalid-utf8','/%FF','INVALID_URI'),('fragment-lone-surrogate','/%ED%A0%80','INVALID_URI'),
        ('fragment-overlong','/%C0%AF','INVALID_URI'),('anchor-exact-case','Hi_2-1',['anchor','Hi_2-1']),
        ('anchor-unreserved-escaped','%41',['anchor','A']),('anchor-invalid-initial','1foo','INVALID_URI'),
        ('anchor-slash-in-name','a%2Fb','INVALID_URI'),
    ):
        add('fragment',name,'selector',fragment,target)
    return records


def graph_controls(frozen):
    seed = next(row for row in frozen if row['id']=='absent-matching')
    cases = []

    def add(name, schema, arm, reason, others=None, graph=None, dialects=None):
        row = deepcopy(seed)
        row['id']='new-uri-'+name
        docs={'a':schema,**(others or {})}
        manifest=json.loads(bytes.fromhex(row['manifest']))
        for old in manifest['schemaRoles']:
            manifest['dependencies'].pop(old)
            row['deps'].pop(old)
        manifest['schemaRoles']=list(docs)
        spec={'dialects': dialects or {},'deliveryEvidenceDigest':None,'rawOriginalDigest':None}
        if graph is not None:
            spec['graph']=graph
        for k,v in {**docs,'spec':spec}.items():
            data=encoded(v)
            manifest['dependencies'][k]=digest(data)
            row['deps'][k]=data.hex()
        raw=encoded(manifest)
        row['manifest']=raw.hex()
        receipt=json.loads(bytes.fromhex(row['receipt']))
        receipt['verificationProfileDigest']=digest(raw)
        row['receipt']=encoded(receipt).hex()
        cases.append({'input':row,'expectedArm':arm,'expectedReason':reason})

    def root(resource=A, **members):
        return {'$schema':D,'$id':resource,**members}

    success=('REPRODUCED','IDENTICAL')
    gate='GATE_REJECTED'
    hold='CANNOT_RECOMPUTE'
    for label,base,ref,target in (
        ('query-in-base-and-target',A+'?old=1','?mode=read',A+'?mode=read'),
        ('empty-query-identity',A+'?old=1','?',A+'?'),
        ('query-in-pointer',A+'?old=1','?mode=read#%2F%24defs%2Fa~1b',A+'?mode=read'),
        ('rfc-authority-replacement',A,'//OTHER.invalid:443/x','https://other.invalid/x'),
        ('default-port-and-host-case',A,'HTTPS://OTHER.INVALID:00443/x','https://other.invalid/x'),
        ('resolve-repeated-slash',A,'../x//p','https://example.invalid/x//p'),
        ('resolve-percent-unreserved',A,'../%7Eu','https://example.invalid/~u'),
    ):
        b = root(target, **({'$defs':{'a/b':{'minLength':1}}} if 'pointer' in label else {}))
        add(label,root(base,**{'$ref':ref}),*success,others={'b':b})
    add('empty-query-not-absent',root(**{'$ref':'?'}),gate,'RESOURCE_REFERENCE_UNBOUND')
    add('escaped-query-distinct',root(**{'$ref':'?q=x%26y'}),gate,'RESOURCE_REFERENCE_UNBOUND',
        others={'b':root(A+'?q=x&y')})
    add('query-order-distinct',root(**{'$ref':'?b=2&a=1'}),gate,'RESOURCE_REFERENCE_UNBOUND',
        others={'b':root(A+'?a=1&b=2')})
    add('query-reference-applies-target',root(**{'$ref':'?q=1'}),gate,'PROFILE_CONSTRAINTS_INVALID',
        others={'b':root(A+'?q=1',minLength=999)},graph={'entries':['a']})
    add('authority-percent-collision',root('https://%65xample.invalid/p'),gate,'RESOURCE_ID_CONFLICT',
        others={'b':root('https://example.invalid/p',minLength=2)})
    add('fragment-empty-id-collision',root(A+'#'),gate,'RESOURCE_ID_CONFLICT',
        others={'b':root(A,minLength=2)})
    add('urn-nid-case-collision',root('URN:RvR:Token'),gate,'RESOURCE_ID_CONFLICT',
        others={'b':root('urn:rvr:Token',minLength=2)})
    add('uri-limits-before-invalidity',root('ftp://other.invalid/a'),hold,'SCHEMA_URI_CAPABILITY_UNAVAILABLE')
    add('urn-query-capability',root('urn:rvr:name?=one'),hold,'SCHEMA_URI_CAPABILITY_UNAVAILABLE')
    add('invalid-port-over-capability',root('https://example.invalid:abc/a'),gate,'RESOURCE_ID_INVALID',
        others={'b':root('ftp://other.invalid/a')})
    add('userinfo-over-capability',root('https://u:p@example.invalid/a'),gate,'RESOURCE_ID_INVALID')
    add('ipv6-key-collision',root('https://[2001:db8:0:0:0:0:0:1]/a'),gate,'RESOURCE_ID_CONFLICT',
        others={'b':root('https://[2001:db8::1]/a',minLength=2)})
    add('urn-nss-case-distinct',root('urn:rvr:Token'),*success,
        others={'b':root('urn:rvr:token',minLength=2)})
    add('urn-nss-escape-distinct',root('urn:rvr:Token:%7e'),*success,
        others={'b':root('urn:rvr:Token:~',minLength=2)})
    add('urn-nss-escape-hex-case-collision',root('urn:rvr:Token:%7e'),gate,'RESOURCE_ID_CONFLICT',
        others={'b':root('urn:rvr:Token:%7E',minLength=2)})
    add('repeated-slash-distinct-id',root('https://example.invalid/a//p'),*success,
        others={'b':root('https://example.invalid/a/p',minLength=2)})
    add('fragment-not-allowed-in-id',root(A+'#root'),gate,'RESOURCE_ID_INVALID')
    add('malformed-percent-reference',root(**{'$ref':'?q=%0'}),gate,'RESOURCE_REFERENCE_INVALID')
    add('fragment-malformed-pointer',root(**{'$ref':'#/$defs/~2'}),gate,'RESOURCE_REFERENCE_INVALID')
    add('fragment-malformed-utf8',root(**{'$ref':'#/$defs/%FF'}),gate,'RESOURCE_REFERENCE_INVALID')
    add('fragment-invalid-byte-cannot-select-replacement',root(**{'$ref':'#/$defs/%FF','$defs':{'�':{'minLength':1}}}),
        gate,'RESOURCE_REFERENCE_INVALID')
    add('fragment-utf8-pointer',root(**{'$ref':'#/$defs/%E2%82%AC','$defs':{'€':{'minLength':1}}}),*success)
    add('fragment-anchor',root(**{'$ref':'#%61','$defs':{'x':{'$anchor':'a','minLength':1}}}),*success)
    add('fragment-anchor-target-assertion',root(**{'$ref':'#a','$defs':{'x':{'$anchor':'a','minLength':999}}}),
        gate,'PROFILE_CONSTRAINTS_INVALID')
    add('fragment-anchor-exact-case',root(**{'$ref':'#A','$defs':{'x':{'$anchor':'a'}}}),
        gate,'RESOURCE_REFERENCE_UNBOUND')
    add('anchor-collision',root(**{'$ref':'#a','$defs':{'one':{'$anchor':'a'},'two':{'$anchor':'a'}}}),
        gate,'RESOURCE_ID_CONFLICT')
    add('fragment-dynamic-anchor-static-ref',root(**{'$ref':'#a','$defs':{'x':{'$dynamicAnchor':'a','minLength':1}}}),*success)
    add('address-anchor-distinguishes-resource-query',root(**{'$ref':'?mode=A#x'}),
        gate,'PROFILE_CONSTRAINTS_INVALID',others={'b':root(A+'?mode=A',**{'$defs':{'n':{'$anchor':'x','minLength':999}}})},
        graph={'entries':['a']})
    add('authenticated-base-query',{'$schema':D,'$id':'?mode=A','$ref':'#x','$defs':{'n':{'$anchor':'x'}}},
        *success,graph={'bases':{'a':A+'?old'}})
    add('authenticated-alias-with-query',root(**{'$ref':'https://example.invalid/alias?x=#y'}),
        *success,others={'b':root(A+'?target',**{'$defs':{'n':{'$anchor':'y'}}})},
        graph={'resourceAliases':{'https://example.invalid/alias?x=':A+'?target'}})
    add('dialect-uri-components-remain-exact',root(**{'$schema':D+'#'}),gate,'SCHEMA_DIALECT_INVALID',dialects={'a':D})
    return cases
