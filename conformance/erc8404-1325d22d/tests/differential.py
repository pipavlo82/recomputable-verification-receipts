"""Additional deterministic differential exercises. These are counted outside the decision suite."""
import copy
import json
import random

from cases import ALPHA, G, H, PROFILE, Case, b64, encode, sha


def pointer_cases():
    """Exercise both bootstrap pointer patterns before profile capability checks."""
    for field in ("outcomeProjection", "schemaPointer"):
        prefix = "#/" if field == "schemaPointer" else "/"
        for char in ("\n", "\r", "\u2028", "\u2029", "\u0085"):
            case = Case(f"{field}-U+{ord(char):04X}")
            case.manifest["canonicalResultContract"][field] = prefix + "a" + char + "b"
            raw = encode(case.manifest)
            case.supply(PROFILE, raw)
            case.h["verificationProfileDigest"] = sha(raw)
            if char == "\u0085":  # Not an ECMAScript line terminator.
                yield case.done("4", H, "PROFILE_UNSUPPORTED", "skip")
            else:
                yield case.done("1", G, "PROFILE_SCHEMA_INVALID", "skip")


def differential(run_both):
    pointers = list(pointer_cases())
    results = run_both([packet for _, packet, _ in pointers])
    for (name, _, expected), result in zip(pointers, results, strict=True):
        assert result["called"] == "0" and result["bytes"] == b64(expected), name

    rng = random.Random(8404)

    def point():
        x = rng.randrange(0x110000 - 2048)
        return chr(x + 2048 if x >= 0xd800 else x)

    def string():
        return "".join(rng.choice([point(), chr(rng.randrange(128)), point(),
                                   chr(rng.randrange(0x2800, 0x280f))]) for _ in range(rng.randint(0, 8)))

    def tree(depth):
        if not depth:
            return rng.choice([string(), None, False, True])
        if rng.randrange(2):
            return [tree(depth - 1) for _ in range(rng.randrange(5))]
        return {string():tree(depth - 1) for _ in range(rng.randrange(5))}

    vectors = []
    for i in range(800):
        value = tree(i % 5)
        raw = json.dumps(value, ensure_ascii=(i % 3 != 0), indent=i % 4).encode()
        vectors.append((raw, encode(value)))
    actual = run_both([{"codec":b64(raw)} for raw,_ in vectors])
    assert all({"bytes":b64(want)} == got for (_,want),got in zip(vectors,actual))

    paths = []

    def visit(obj, address):
        paths.append(address)
        if isinstance(obj,dict):
            for k, child in obj.items():
                visit(child, address + [k])
        if isinstance(obj,list):
            for i, child in enumerate(obj):
                visit(child, address + [i])

    visit(ALPHA, [])
    changes = [None, False, True, 0, -1, 1.0, [], [[]], {}, {"lexeme":"0"}, "", "0\n", "%", "Þ",
               "__proto__", "constructor", "length", "toString", "a" * 64, {"id":"subject","base64":False}]
    packets = []
    for trail in paths[1:]:
        for value in changes:
            c = copy.deepcopy(ALPHA)
            node = c
            for k in trail[:-1]:
                node = node[k]
            node[trail[-1]] = value
            packets.append({"request":b64(encode(c)), "files":{}})
    observations = run_both(packets)
    return {"pointerCases":len(pointers), "unicodeTrees":len(vectors), "fieldSubstitutions":len(packets),
            "fieldReportsSHA256":sha(encode(observations))}
