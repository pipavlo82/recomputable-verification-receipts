"""Recompute the public ERC-8281 vector 34 report. No RPC or external packages."""

import argparse
import base64
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
PROFILE = HERE.parents[2] / "profiles/erc8281-committed-receipt-snapshot-v0"
MERGE = "ef6cf0419ca318d3ad217e88ae19b9d8ffe168c7"
PARENT = "899c3000c277870836e9985f36102da250c09cb4"
PINS = {
    (MERGE, "test-vectors.json"): "50e734ec67f60d4ccb4b90c094a62defcfbd7792cd99435f5450b14b59b20e39",
    (MERGE, "run_vectors.mjs"): "219f5d05929bab846e0a9a23242e6f239af70b33e70d4c927153c0caa2aaaa73",
    (MERGE, "verify.mjs"): "330a1f81299e82bce91a072c73f2ccb9cb0092361c85e8f38ff6a87255de9037",
    (PARENT, "verify.mjs"): "3554e16f6d603cb4105955a40892427d703f693eec332f8749b5675123356e35",
}
PACKAGE_DIGEST = "dadc31725fa9f5a5cfb3e20c6849b4043e78d29b30bd7a016aca9184cb8588ba"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sources(checkout):
    files = {}
    for (rev, name), expected in PINS.items():
        path = "assets/erc-8281/" + name
        if checkout is None:
            url = f"repos/ethereum/ERCs/contents/{path}?ref={rev}"
            cmd = ["gh", "api", url, "-H", "Accept: application/vnd.github.raw+json"]
        else:
            cmd = ["git", "-C", str(checkout), "cat-file", "blob", f"{rev}:{path}"]
        data = subprocess.check_output(cmd, timeout=60)
        require(hashlib.sha256(data).hexdigest() == expected, f"source mismatch {rev}/{name}")
        files[rev, name] = data
    return files


def reference(files):
    # Run the published suite unchanged. Repeat with only verify.mjs replaced.
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for (rev, name), raw in files.items():
            if rev == MERGE:
                (folder / name).write_bytes(raw)
        (folder / "probe.mjs").write_bytes((HERE / "probe.mjs").read_bytes())

        def node(script, code=0):
            env = {k: v for k, v in os.environ.items() if k.upper() in ("PATH", "SYSTEMROOT", "WINDIR")}
            p = subprocess.run(["node", script], cwd=folder, capture_output=True, timeout=30, env=env)
            require(p.returncode == code and not p.stderr, f"{script} failed: {p.stderr!r}")
            return p.stdout.decode("utf-8")

        merged = node("run_vectors.mjs")
        require(merged.strip().endswith("34 passed, 0 failed"), "merged suite")
        report = json.loads(node("probe.mjs"))
        (folder / "verify.mjs").write_bytes(files[PARENT, "verify.mjs"])
        control = node("run_vectors.mjs", 1)
        failed = [line for line in control.splitlines() if line.startswith("FAIL")]
        require(control.strip().endswith("33 passed, 1 failed") and len(failed) == 1
                and failed[0].split()[1] == "34" and 'got: {"valid":true}' in failed[0],
                "expected the parent verifier to accept only ID 34 in error")
        report["suite"] = {"merge": MERGE, "passed": 34, "parentVerifier": PARENT,
                           "passedWithParentVerifier": 33, "failedWithParentVerifier": ["34"]}
        return report


def load_profile():
    spec = importlib.util.spec_from_file_location("snapshot_v0", PROFILE / "adapter.py")
    adapter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(adapter)
    require(adapter.audit_manifest() == (PACKAGE_DIGEST, 12), "snapshot profile package changed")
    return adapter


def snapshot(v):
    """Exact conversion for the two successful one-log fixtures in this pair."""
    receipt = v["fixtures"]["receipt"]
    log, = receipt["logs"]
    require(receipt["status"] == "0x1" and log["data"] == "0x", "unexpected input")
    return {
        "schema": "rvr.erc8281.receipt-snapshot.v0",
        "snapshotAssurance": "COMMITTED_RECEIPT_SNAPSHOT",
        "chainId": str(int(v["fixtures"]["eth_chainId"], 16)),
        "transactionHash": receipt["transactionHash"],
        "status": "SUCCESS",
        "blockNumber": str(int(receipt["blockNumber"], 16)),
        "blockHash": receipt["blockHash"],
        "logs": [{"address": log["address"], "topics": log["topics"],
                  "logIndex": str(int(log["logIndex"], 16))}],
    }


def compare(vectors):
    a = load_profile()
    _, profile_id, schema, _ = a.audit_profile()
    base = a.load_json(PROFILE / "vectors.json")["baseCase"]
    anchor = base["rawEnvelope"]["block_hash"]
    original = {}
    for key in ("01", "31", "34"):
        envelope = vectors[key]["envelope"]
        require(set(base["rawEnvelope"]) - set(envelope) == {"block_hash"}, "raw field set")
        try:
            a.derive_envelope_projection(envelope, schema)
        except a.GateRejected as error:
            require(error.reason_code == "rvr.gate.schema_invalid" and "block_hash" in str(error),
                    "unexpected rejection")
            original[key] = {"gate": "REJECTED", "reasonCode": error.reason_code,
                             "missing": "block_hash", "evaluationPerformed": False}
        else:
            raise ValueError("unexpected raw admission")

    # Use the pre-existing claim. Never take the block anchor from the tested response.
    # ID 31 returns null under published lookup, so there is no snapshot to convert.
    pair = {}
    for key in ("01", "34"):
        v = vectors[key]
        augmented = dict(v["envelope"], block_hash=anchor)
        projection = a.derive_envelope_projection(augmented, schema)
        require(projection == base["claim"]["envelopeProjection"], "control changed the claim")
        obs = bytes.fromhex(v["observation_hex"][2:])
        require(obs == base64.b64decode(base["observationBase64"]), "observation changed")
        snap = snapshot(v)
        digest = "0x" + hashlib.sha256(obs).hexdigest()
        require(digest == projection["digest"] == snap["logs"][0]["topics"][1], "digest mismatch")
        bundle = a.make_bundle(base["claim"], obs, snap, profile_id, schema)
        a.validate_bundle(bundle, profile_id, schema)
        pair[key] = bundle

    def rerun(stored, candidate):
        result = a.recompute(stored, candidate["claim"], candidate["evidenceSet"],
                             candidate["payloads"], profile_id, schema)
        require(result["evaluationPerformed"] and result["canonicalResult"] == candidate["canonicalResult"],
                "recomputation differs from candidate result")
        return result["recomputationStatus"]

    receipts = {}
    for key, other, expected, reason in (
        ("01", "34", "VERIFIED", "commitment_verified"),
        ("34", "01", "REFUTED", "transaction_hash_mismatch"),
    ):
        item = pair[key]
        receipt = item["receipt"]
        require(receipt["outcome"] == expected and receipt["reasonCode"] == "rvr.erc8281.v0." + reason,
                "unexpected profile verdict")
        same, cross = rerun(item, item), rerun(pair[other], item)
        require((same, cross) == ("REPRODUCED", "DIVERGED"), "unexpected replay status")
        receipts[key] = {"receipt": receipt, "againstSelf": same, "againstOtherReceipt": cross}

    return {"packageDigest": PACKAGE_DIGEST, "originalEnvelopes": original,
            "derivedPair": {"addedBlockHash": anchor, "results": receipts}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--github", action="store_true", help="fetch four pinned files with gh")
    group.add_argument("--ercs", type=Path, help="read both revisions from a local ERCs Git clone")
    args = parser.parse_args()
    files = sources(args.ercs)
    suite = json.loads(files[MERGE, "test-vectors.json"])
    vectors = {v["id"]: v for v in suite["vectors"]}
    require(len(vectors) == len(suite["vectors"]) == 34, "vector count or IDs")
    report = {"reference": reference(files), "snapshotProfile": compare(vectors)}
    actual = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode("utf-8")
    require(actual == (HERE / "results.json").read_bytes(), "results.json differs")
    print("PASS: 34/34 upstream, parent control isolated ID 34, snapshot pair and report reproduced.")


if __name__ == "__main__":
    main()
