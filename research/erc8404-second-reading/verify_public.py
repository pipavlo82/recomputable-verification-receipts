"""Verify the public projection and replay owned reduced sequencing controls."""
import copy
import hashlib
import importlib.util
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODES = ("normal", "repeat", "optimized")
READERS = ("r1", "r2", "r3")
DIALECT = "https://json-schema.org/draft/2020-12/schema"
LEGACY = "http://json-schema.org/draft-07/schema#"
MUTANT = "accept-legacy-draft-07-dialect"
UNAVAILABLE = {"PROFILE_UNAVAILABLE", "UNSUPPORTED_PROFILE", "UNSUPPORTED_DIALECT",
               "DEPENDENCY_UNAVAILABLE", "DEPENDENCY_DIGEST_MISMATCH", "PAYLOAD_UNAVAILABLE"}
MEMBERS = {
    "CONTROL_OBSERVATIONS.json", "COUNTEREXAMPLES.json", "FINDINGS_MATRIX.json",
    "FINAL_REPORT_EN.md", "MUTATION_REPORT.md", "MUTATION_RESULTS.json",
    "OPEN_NORMATIVE_QUESTIONS.md", "PROPOSED_ERC_WORDING.md", "PUBLIC_PR_COMPARISON.json",
    "READER_RESULTS.json", "READER_SOURCE_REVIEW.json", "REPRODUCE.md",
    "UNAVAILABLE_RESULT.json", "verify_public.py",
}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def read(name):
    return json.loads((HERE / name).read_bytes())


def manifest():
    paths = {p.relative_to(HERE).as_posix() for p in HERE.rglob("*") if p.is_file()}
    require(paths == MEMBERS | {"SHA256SUMS"}, "Unexpected public file")
    rows = (HERE / "SHA256SUMS").read_text(encoding="ascii").splitlines()
    parsed = [re.fullmatch(r"([a-f0-9]{64})  ([A-Za-z0-9_.-]+)", row) for row in rows]
    require(all(parsed), "Manifest line format")
    members = {match[2]: match[1] for match in parsed}
    require(set(members) == MEMBERS and len(rows) == len(MEMBERS), "Manifest inventory")
    for name, expected in members.items():
        raw = (HERE / name).read_bytes()
        require(b"\r" not in raw and digest(raw) == expected, name)


def reader_results():
    rows = read("READER_RESULTS.json")["rows"]
    reference = {}
    identities = set()
    for row in rows:
        key = (row["mode"], row["reader"], row["pair"])
        require(key not in identities, "duplicate reader case")
        identities.add(key)
        raw = canon(row["report"])
        require(len(raw) == row["bytes"] and digest(raw) == row["sha256"]
                and row["equal"] is True and row["schema_valid"] is True, key)
        require(row["report"]["schema"] == "rvr.recomputation-report.lab.v1", key)
        require(reference.setdefault(row["pair"], raw) == raw, key)
    require(identities == {(m,r,p) for m in MODES for r in READERS for p in range(1,6)}, "reader inventory")
    require(reference[3] == reference[5], "paired availability control")
    reasons = [json.loads(reference[n])["reason"] for n in range(1,6)]
    require(reasons == ["IDENTICAL","DERIVATION_DIFFERS","PAYLOAD_UNAVAILABLE",
                         "ORIGINAL_RESULT_DIGEST_MISMATCH","PAYLOAD_UNAVAILABLE"], "baseline reasons")


def reduced_reason(facts, allow_legacy=False):
    if facts.get("profile_missing"):
        return "PROFILE_UNAVAILABLE"
    if facts.get("identity_number"):
        return "MALFORMED_INPUT"
    if facts.get("bootstrap_pin_conflict"):
        return "PROFILE_CONTRACT_INVALID"
    if facts.get("generic_shape_wrong"):
        return "MALFORMED_INPUT"
    if facts.get("profile_digest_wrong") or facts.get("caller_pin_wrong"):
        return "PROFILE_DIGEST_MISMATCH"
    if facts.get("profile_unsupported"):
        return "UNSUPPORTED_PROFILE"
    if facts.get("dependency_missing"):
        return "DEPENDENCY_UNAVAILABLE"
    if facts.get("dependency_digest_wrong"):
        return "DEPENDENCY_DIGEST_MISMATCH"
    dialect = facts.get("dialect", DIALECT)
    if dialect != DIALECT and not (allow_legacy and dialect == LEGACY):
        return "UNSUPPORTED_DIALECT"
    if facts.get("payload_missing"):
        return "PAYLOAD_UNAVAILABLE"
    if facts.get("original_digest_wrong"):
        return "ORIGINAL_RESULT_DIGEST_MISMATCH"
    if facts.get("unavailable") and facts.get("contradictory_payload"):
        return "EVIDENCE_CLOSURE_INVALID"
    return "DERIVATION_DIFFERS" if facts.get("candidate_changed") else "IDENTICAL"


def reduced_controls():
    fixture = read("COUNTEREXAMPLES.json")
    observations = read("CONTROL_OBSERVATIONS.json")
    cases = fixture["cases"]
    require(type(json.loads(fixture["identity_number_bytes"])["profileId"]) is int, "number input")
    require(type(json.loads(fixture["numeric_schema_bytes"])["minLength"]) is int, "schema input")
    require(len(cases) == len(observations) == 21 and set(cases) == {r["id"] for r in observations}, "cases")
    matches = 0
    for row in observations:
        case = row["id"]
        expected = row["oracle"]
        actual = reduced_reason(cases[case])
        require(actual == expected["reason"] and set(row["readers"]) == set(READERS), case)
        require(expected["evaluationPerformed"] == (actual in {"IDENTICAL","DERIVATION_DIFFERS"}), case)
        if actual in UNAVAILABLE:
            require(expected["recomputationStatus"] == "CANNOT_RECOMPUTE" and expected["diagnostics"] is None, case)
        observed = {name for name,value in row["readers"].items() if value == expected}
        require(observed == set(row["matches"]), "reader comparison " + case)
        matches += len(observed)
    require(matches == 49, "retained matches")
    extra = fixture["separate_draft07_followup"]
    require(reduced_reason(extra) == "UNSUPPORTED_DIALECT" and reduced_reason(extra, allow_legacy=True)
            == "IDENTICAL", "separate legacy dialect control")
    b = (HERE / "UNAVAILABLE_RESULT.json").read_bytes()
    require(canon(json.loads(b)) == b and digest(b) ==
            "7783903eeffeb867b67412894a54dddc8cec6979ef7ecf95d228f7abec2e3dd1", "unavailable bytes")


def mutation_history():
    data = read("MUTATION_RESULTS.json")
    initial, extra = data["historical_initial"], data["separate_draft07_followup"]["modes"]
    require(len(initial) == 13 and set(extra) == set(MODES), "mutation inventory")
    for mode in MODES:
        passes, survivors = 0, set()
        for name, record in initial.items():
            item = record["modes"][mode]
            counts = item["counts"]
            require(sum(counts.values()) == 21 and counts["ERROR"] == 0, (mode,name))
            require(counts["DIFFERS"] == len(item["nonmatching"])
                    and all(r["exit"] == 0 and r["status"] == "DIFFERS" for r in item["nonmatching"]), (mode,name))
            if name == "baseline":
                require(counts["MATCH"] == 21, mode)
            elif item["verdict"] == "KILLED":
                require(counts["DIFFERS"] > 0, (mode,name))
                passes += 1
            else:
                require(item["verdict"] == "SURVIVED" and counts["MATCH"] == 21, (mode,name))
                survivors.add(name)
        require(passes == 11 and survivors == {MUTANT}, "historical count")
        healthy, changed = extra[mode]["baseline"], extra[mode][MUTANT]
        require(healthy["exit"] == changed["exit"] == 0 and healthy["equal"] is True
                and changed["equal"] is False and healthy["result"]["reason"] == "UNSUPPORTED_DIALECT"
                and changed["result"]["reason"] == "IDENTICAL", mode)


def native_witnesses():
    path = HERE.parents[1] / "conformance/rvr-v0/adapter.py"
    require(digest(path.read_bytes()) == "03505efc8ee993f118fad2c71f706870d25de0da61a393a1f18f7b310bded235",
            "public adapter pin")
    spec = importlib.util.spec_from_file_location("public_v0", path)
    adapter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(adapter)
    profile = adapter.load_json(adapter.PROFILE_PATH)
    pin = adapter.canonical_digest(profile)
    schema = adapter.load_json(adapter.PACKAGE / "rvr.schema.json")
    candidate = adapter.load_json(adapter.PACKAGE / "vectors.json")["verificationCases"]["reproduced"]
    original = adapter.make_bundle(candidate, profile, pin, schema)
    member = next(m["id"] for m in candidate["evidenceSet"]["members"] if m["status"] == "PRESENT")
    dependency = profile["profileSchemaContract"]["manifest"]["id"]
    for label, projection_wrong, missing_payload, bad_dependency, wanted in (
        ("baseline", False, False, False, "REPRODUCED"),
        ("missing-payload", False, True, False, "CANNOT_RECOMPUTE"),
        ("wrong-dependency", False, False, True, "CANNOT_RECOMPUTE"),
        ("projection-and-payload", True, True, False, "rvr.gate.result_projection_mismatch"),
        ("projection-and-dependency", True, False, True, "rvr.gate.result_projection_mismatch"),
    ):
        a, c = copy.deepcopy(original), copy.deepcopy(candidate)
        if projection_wrong:
            a["receipt"]["outcome"] = "REFUTED"
        if missing_payload:
            del c["payloadsBase64"][member]
        overrides = {dependency: b"{}\n"} if bad_dependency else None
        try:
            row = adapter.recompute(a, c, pin, schema, candidate_dependency_bytes=overrides)
            actual = row["recomputationStatus"]
            require(row["evaluationPerformed"] == (wanted == "REPRODUCED"), label)
        except adapter.GateRejection as failure:
            actual = failure.reason_code
        require(actual == wanted, (label,actual,wanted))


if __name__ == "__main__":
    manifest()
    reader_results()
    reduced_controls()
    mutation_history()
    native_witnesses()
    print("PASS: 45 recorded report byte pins, 21 reduced controls, 5 native witnesses, "
          "historical 11/12 and separate Draft-07 follow-up.")
