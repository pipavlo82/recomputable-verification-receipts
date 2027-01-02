"""One offline conformance entry point, with optional verification of frozen public inputs."""
from __future__ import annotations

import argparse
import base64
import collections
import json
import sys
from pathlib import Path

if not __debug__:
    raise SystemExit("Run without -O so that every assertion is active.")
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tests"))
from cases import ALPHA, G, H, HEADER, PKG, PROFILE, VECTORS, b64, controls, encode, examples, sha
from contracts import codec_cases, comparison_cases, digests
from extra import extra
from differential import differential
from interop import WORKERS, call, check_cli, legacy_gate
from matrix import matrix

PIN = "5851d0dc41a18c5d6c570f79b5f95bdcfc7632883d65378a38fbac81a529fea1"
DOC = "a6f18d2dbbb54d6f6e66d3c4d4d28e820c35459e6b47edf8d9c0eee70322ce1f"
BOOT = "148afeb484d3866c1caae82e574182c1b748dd461dfaeb1d8095ecf4905690c1"
REV = "1325d22d77de61030c2a4b7fe26a7b74c286486a"


def audit(reference):
    m = json.loads((PKG / PROFILE).read_bytes())
    assert sha(encode(m)) == PIN == HEADER["verificationProfileDigest"]
    assert sha((ROOT / "trust/manifest.schema.json").read_bytes()) == BOOT
    assert sha((PKG / "manifest.schema.json").read_bytes()) == BOOT
    vectors = m["conformanceVectorSet"]
    deps = [*m["profileSchemaContract"].values(), m["verificationSpecification"],
            *m["schemaContracts"], *vectors["members"]]
    assert len(deps) == len({d["id"] for d in deps})
    for d in deps:
        p = (PKG / d["path"]).resolve(strict=True)
        assert PKG in p.parents and sha(p.read_bytes()) == d["sha256"]
    rows = sorted(x["path"] + "\t" + x["sha256"] + "\n" for x in vectors["members"])
    assert sha("".join(rows).encode()) == vectors["digest"]
    assert {p.name for p in PKG.iterdir()} == {d["path"] for d in deps} | {PROFILE}
    assert sha(encode(ALPHA["candidate"]["claim"])) == HEADER["claimDigest"]
    assert sha(encode(ALPHA["candidate"]["evidenceSet"])) == HEADER["evidenceSetDigest"]
    assert sha(encode(VECTORS["canonicalResult"])) == HEADER["resultDigest"]
    assert ALPHA["candidate"] == VECTORS["alpha"]
    assert {k for k in HEADER if HEADER[k] != VECTORS["publishedV0Receipt"][k]} == {"verificationProfileDigest"}
    assert len(encode(HEADER)) == len(encode(VECTORS["publishedV0Receipt"])) == 402
    assert len(encode(VECTORS["unavailableResult"])) == 290
    for raw, digest in digests():
        assert sha(raw) == digest, "printed example " + digest
    if reference is None:
        return "pinned extracts"
    data = reference.read_bytes()
    assert sha(data) == DOC
    lines = data.decode().splitlines()
    tick = chr(96)
    for key, start, end in [("combinedExamples",714,723), ("availabilityExamples",730,733)]:
        assert VECTORS[key] == [json.loads(lines[i-1].split(tick)[-2]) for i in range(start,end)]
    assert VECTORS["availabilityControls"] == [
        [c.strip().replace(tick,"") for c in lines[i-1].strip("|").split("|")] for i in range(758,766)]
    for i, index in [(593,5), (605,6), (617,7), (633,8), (741,9)]:
        assert lines[i-1].encode() == digests()[index][0]
    assert all(h.encode() in data for _, h in digests())
    return "verified exact file"


def disposition(o):
    keys = ("admissionDisposition","recomputationStatus","localEvaluatorFailure")
    tags = [o[k] for k in keys if k in o]
    assert len(tags) == 1
    return tags[0]


def check_rows(reports):
    def material(key):
        report = json.loads(reports[key])
        return report["observation"], report["diagnostic"]
    for i, formula in enumerate(VECTORS["combinedExamples"],1):
        obs, note = material("C"+str(i))
        assert {"status":disposition(obs),"reason":note["reason"],
                "evaluationPerformed":obs["evaluationPerformed"]} == formula
    for i, formula in enumerate(VECTORS["availabilityExamples"],1):
        raw = reports["A"+str(i)]
        obs, note = material("A"+str(i))
        record = dict(obs["originalValidationScope"], evaluationPerformed=obs["evaluationPerformed"],
                      reason=note["reason"])
        record["disposition" if disposition(obs) == G else "status"] = disposition(obs)
        if i == 2:
            result = json.loads(base64.b64decode(json.loads(raw)["canonicalResultBase64"]))
            record.update(candidateOutcome=obs["verificationOutcome"], candidateReason=result["reasonCode"])
        assert record == formula
    for i, row in enumerate(VECTORS["availabilityControls"],1):
        for name, cell in (("a",row[1]),("b",row[3])):
            obs, note = material("P"+str(i)+name)
            assert obs["evaluationPerformed"] is False
            assert disposition(obs) in (G,H)
            title = "gate" if disposition(obs) == G else H
            assert cell == "Step " + note["step"] + " " + title
    assert len(VECTORS["availabilityControls"]) == 8
    assert len(VECTORS["availabilityExamples"]) == 3
    assert len(VECTORS["combinedExamples"]) == 9
    before = json.loads(reports["A1"])
    after = json.loads(reports["media-only"])
    assert before["canonicalResultBase64"] == after["canonicalResultBase64"]
    assert before["observation"]["originalValidationScope"] == after["observation"]["originalValidationScope"]
    assert before["observation"]["recomputationStatus"] == "REPRODUCED"
    assert after["observation"]["recomputationStatus"] == "DIVERGED"
    assert reports["base"] == reports["no-optional"] == reports["wrong-optional"]


def check_hidden(rows, reports):
    """Show why the rejected value matters, with no change to the payload."""
    packets = {name: test for name, test, _ in rows}

    def request(name):
        packet = packets[name]
        assert set(packet) == {"request", "files"} and packet["files"] == {}
        return json.loads(base64.b64decode(packet["request"], validate=True))

    def result(name):
        raw = json.loads(reports[name])["canonicalResultBase64"]
        return json.loads(base64.b64decode(raw, validate=True))

    hidden = request("hidden")
    override = hidden["candidate"].pop("context")
    assert override == {"name": "expectedDigestOverride", "value": sha(b"beta"), "commitment": None}
    assert encode(hidden) == encode(request("base")) == encode(ALPHA)
    hidden["candidate"]["claim"]["expectedDigest"] = override["value"]
    assert encode(hidden) == encode(request("hidden-declared"))

    before, after = result("base"), result("hidden-declared")
    assert before["outcome"] == "VERIFIED" and after["outcome"] == "REFUTED"
    assert after["evaluation"] == {**before["evaluation"], "expectedDigest": override["value"]}
    assert reports["hidden"] == reports["hidden-unbound"]
    assert json.loads(reports["hidden"])["observation"]["evaluationPerformed"] is False


def run_both(items):
    packet = encode(items)
    out = []
    for cmd in WORKERS:
        raw = call(cmd, packet)
        decoded = json.loads(raw)
        assert encode(decoded) == raw
        assert len(decoded) == len(items)
        out.append(decoded)
    if out[0] != out[1]:
        raise AssertionError("adapters disagree at " + str(next(
            i for i,(a,b) in enumerate(zip(*out)) if a != b)))
    return out[0]


def exercise():
    listed = [*examples(), *controls(), *extra()]
    grid = list(matrix())
    rows = listed + grid
    assert len(listed) == 185 and len(grid) == 720
    assert len(rows) == len({name for name, _, _ in rows})
    answers = run_both([test for _, test, _ in rows])
    evidence = {}
    reports = {}
    for (name, test, expected), output in zip(rows, answers):
        actual = base64.b64decode(output["bytes"], validate=True)
        assert actual == expected, name + " violates the independent oracle"
        obs = json.loads(actual)["observation"]
        assert output["called"] == ("1" if obs["evaluationPerformed"] else "0"), name
        assert "vectors.json" not in output["read"] and len(set(output["read"])) == len(output["read"]), name
        reports[name] = actual
        evidence[name] = {"inputSha256":sha(encode(test)), "reportSha256":sha(actual),
                          "calls":output["called"], "read":output["read"], "report":json.loads(actual)}
    check_rows(reports)
    check_hidden(listed, reports)
    codecs = list(codec_cases())
    comparisons = list(comparison_cases(reports, evidence))
    results = run_both([{"codec":b64(raw)} for _,raw,_ in codecs] + [c for _,c,_ in comparisons])
    for (label, _, expected), got in zip(codecs,results):
        assert got == ({"invalid":True} if expected is None else {"bytes":b64(expected)}), label
    for (label, _, decision), got in zip(comparisons,results[len(codecs):]):
        assert got == {"decision":decision}, label
    assert len(codecs) == 63 and len(comparisons) - len(rows) == 24
    unique = len({entry["inputSha256"] for entry in evidence.values()})
    totals = collections.Counter(disposition(row["report"]["observation"]) for row in evidence.values())
    counts = {"taggedRequests":len(rows), "named":len(listed), "precedenceMatrix":len(grid),
              "distinctTestPackets":unique, "rawIdenticalReports":len(reports),
              "dispositions":dict(totals), "combined":9, "availabilityControlSides":16,
              "originalAvailability":3, "unavailableExamples":3, "printedSHA256":len(digests()),
              "codec":len(codecs), "strictNegativeCodec":sum(want is None for _,_,want in codecs),
              "validatedReportPairs":len(reports), "comparisonControls":len(comparisons)-len(reports)}
    assert sum(totals.values()) == len(rows)
    return counts, evidence, reports


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--legacy", action="store_true", help="also require the frozen v0 package next to this profile")
    p.add_argument("--reference", type=Path, help="authenticate the full pinned ERCS/erc-8404.md file")
    p.add_argument("--records", type=Path, help="create a new deterministic JSON record, without overwriting")
    args = p.parse_args()
    reference = audit(args.reference)
    counts, evidence, reports = exercise()
    interop = check_cli(reports)
    additional = differential(run_both)
    legacy = legacy_gate() if args.legacy else {"state":"not requested"}
    summary = {"status":"PASS", "scope":"local SHA256_EQUALS profile plus bounded synthetic controls",
               "ercRevision":REV, "ercSHA256":DOC, "reference":reference,
               "profileDigest":PIN, "definitionSha256":sha((ROOT/"report-contract.json").read_bytes()),
               "checks":counts, "interop":interop, "legacy":legacy, "differential":additional,
               "checkedReportsSHA256":sha(encode(evidence))}
    if args.records is not None:
        with args.records.open("xb") as f:
            f.write(encode({"summary":summary, "records":evidence}) + b"\n")
    sys.stdout.buffer.write(encode(summary) + b"\n")


if __name__ == "__main__":
    main()
