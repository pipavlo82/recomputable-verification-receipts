"""Pinned canonical-byte examples, strict negative vectors and comparison counterexamples."""
from cases import ALPHA, HERE, VECTORS, ZERO, b64, encode, json, sha

ABC_CLAIM = b'{"evidenceMember":"artifact","expectedDigest":"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad","operation":"SHA256_EQUALS","schema":"rvr.claim.sha256-equals.v0"}'
ABC_RESULT = b'{"evaluation":{"evidenceMember":"artifact","expectedDigest":"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad","observedDigest":"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad","operation":"SHA256_EQUALS"},"outcome":"VERIFIED","reasonCode":"rvr.example.digest_match","schema":"rvr.canonical-result.example.v0"}'
ABC_DESCRIPTOR = b'{"members":[{"byteLength":"3","digest":"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad","id":"artifact","mediaType":"application/octet-stream","status":"PRESENT"}],"schema":"rvr.evidence-set.v0"}'


def digests():
    return [
        (b"{}", "44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a"),
        (b'{"a":false,"z":true}', "2d4c5e658033e60d493bb262f74a47856d87537f8084d73a2f7b16fb1221f181"),
        (bytes.fromhex("22e280a8e280a922"), "e3a0e2262ac7790f4df36b522a8fbdd4ee3370d568eb15dc25c5f1775f14ed6c"),
        (bytes.fromhex("7b22efbda1223a2261222c22f09f9880223a2262227d"),
         "d3de80fa0633739b82cd52ea8b5f72f67bc8b853f18a0ad984d077525df331df"),
        (b"abc","ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"),
        (ABC_CLAIM, "1a3e1868528b22a4a7b33943922cc968ae84c5d3a8b588b56ccb17c6e4d022c9"),
        (ABC_DESCRIPTOR,"ad2e277f24b256b63cbdfffefa750fa2fea84b93dea0cb18a38ba52ec66e2f99"),
        (ABC_RESULT,"6b5d6e0529e10b3bda66e187b774942cab2d7e69a579222f4892168bb28894dd"),
        (encode(VECTORS["publishedV0Receipt"]), "3c44b5cd080a6f548507ecb8fc4548b6b8c8acfdbb1e26ce1fb94b51c5250a8f"),
        (encode(VECTORS["unavailableResult"]), "7783903eeffeb867b67412894a54dddc8cec6979ef7ecf95d228f7abec2e3dd1"),
    ]


def codec_cases():
    for i, (raw, _) in enumerate(digests()):
        if raw != b"abc":
            yield "printed-" + str(i), raw, raw
    yield "sort", b'{"z":true,"a":false}', digests()[1][0]
    yield "astral", br'{"\ud83d\ude00":"b","\uff61":"a"}', digests()[3][0]
    yield "number-keys", br'{"2":true,"10":null}', b'{"10":null,"2":true}'
    yield "escapes", br'"\r\b\t\n\f\"\\\/"', br'"\r\b\t\n\f\"\\/"'
    yield "embedded-bom", br'"\ufeff"', bytes.fromhex("22efbbbf22")
    yield "array-1", b'["a","a","b"]', b'["a","a","b"]'
    yield "array-2", b'["a","b","a"]', b'["a","b","a"]'
    yield "composed", br'"\u00e9"', bytes.fromhex("22c3a922")
    yield "decomposed", br'"e\u0301"', bytes.fromhex("2265cc8122")
    yield "constructor", br'{"prototype":"x","__proto__":true}', b'{"__proto__":true,"prototype":"x"}'
    for i, (raw, h) in enumerate([(br'"\/"',"222f22"), (br'"\u0041"',"224122"),
                                  (br'"\u2028"',"22e280a822"), (br'"\ud83d\ude00"',"22f09f988022"),
                                  (br'"\u001F"',"225c753030316622"), (br'"\u000a"',"225c6e22")]):
        expected = bytes.fromhex(h)
        yield "string-" + str(i), raw, expected
        yield "key-" + str(i), b"{" + raw + b":null}", b"{" + expected + b":null}"
    invalid = [
        b"", b"0", b"-0", b"-2e5", b'{"i":1}', b"[1]", b"NaN", b"Infinity",
        b"true true", b"null,", b'{"x":1e3}', b'[null,]', b'{"x":null,}', b'"\t"', b'"\n"',
        b"\xef\xbb\xbf{}", b'{\xff}', b'"\xed\xa0\x80"', b'"\xc0\x80"', b'"\xf4\x90\x80\x80"',
        b'"\xf0\x9f"', br'{"x":null,"\u0078":false}', b'{"x":null,"x":null}',
        br'{"x":{"a":true,"\u0061":true}}', br'"\ud800"', br'"\udc00"', br'{"\udc00":null}',
        br'"\udc00\ud800"', br'"\u00gg"', br'"\v"', b'\xff\xfe{\0}\0',
        br'{"\ud83d\ude00":true,' + '"\U0001f600":false}'.encode(),
    ]
    for i, value in enumerate(invalid):
        yield "reject-" + str(i), value, None


def comparison_cases(reports, evidence):
    name = "rvr.ordered.observation"
    base = {"contextDigest":sha(encode(ALPHA)), "contract":name, "version":"1", "options":{},
            "definitionSha256":sha((HERE / "report-contract.json").read_bytes())}
    opts = encode(base)
    other = encode({**base, "options":{"wire":"json"}})
    good = reports["base"]
    def pair(label, result, x=good, y=good, a=opts, b=opts):
        return label, {"compare":[b64(v) for v in (x,y,a,b)]}, result
    for k, raw in reports.items():
        context = encode({**base,"contextDigest":evidence[k]["inputSha256"]})
        yield pair("self-" + k, "MATCH", raw, raw, context, context)
    no = "NOT_COMPARABLE_BY_BYTES"
    bad = "REPORT_CONTRACT_VIOLATION"
    yield pair("implicit-default","MATCH", b=encode({**base,"options":{"wire":"canonical"}}))
    yield pair("diff-options",no,b=other)
    yield pair("valid-different","DIFFERENT_BYTES",x=good+b"\n",a=other,b=other)
    yield pair("not-canonical",bad,x=good+b"\n")
    yield pair("options-before-invalid-report",no,x=b"null",a=other)
    for key, value in [("version","2"),("contextDigest",ZERO),("contract","unknown"),
                       ("definitionSha256",ZERO),("options",{"extra":"x"})]:
        yield pair("different-" + key, no, b=encode({**base,key:value}))
    dup = opts.replace(b'"options":{}',br'"options":{"wire":"canonical","\u0077ire":"canonical"}')
    yield pair("repeated-option",no,a=dup)
    yield pair("repeated-option-other",no,b=dup,y=b"{}")
    yield pair("no-context",no,a=b"{}")
    for k, value in [("evaluationPerformed",False),("verificationOutcomeScope","ORIGINAL"),
                     ("verificationOutcome","REFUTED"), ("canonicalResultDigest",ZERO),
                     ("localEvaluatorFailure",None),("originalValidationScope",{})]:
        out = json.loads(good)
        out["observation"][k] = value
        yield pair("report-" + k,bad,y=encode(out))
    for k in ("A3","C4","evaluator-empty-raw"):
        out = json.loads(reports[k])
        out["canonicalResultBase64"] = json.loads(good)["canonicalResultBase64"]
        yield pair("no-result-" + k,bad,x=encode(out))
    out = json.loads(good)
    del out["canonicalResultBase64"]
    yield pair("missing-bytes",bad,x=encode(out))
    yield pair("no-report",bad,x=b"null")
