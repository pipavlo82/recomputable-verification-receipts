"""Finite precedence matrix. The independent oracle is a table of ordered winning facts."""
from itertools import product
from cases import Case, D, G, H, R, ZERO, b64, missing


def matrix():
    axes = [
        ("intact", "lost", "substituted"),
        ("present", "unresolved", "wrong", "twice", "deferred", "no-digest"),
        ("supplied", "absent", "null", "malformed"),
        ("ok", "outcome", "reason", "both", "unknown"),
        ("equal", "changed"),
    ]
    for dep, payload, raw, projection, result in product(*axes):
        c = Case("/".join(["matrix", dep, payload, raw, projection, result]))
        if dep == "lost":
            c.missing("catalog.bin")
        if dep == "substituted":
            c.supply("catalog.bin", b"substitute")
        if payload in ("unresolved", "deferred", "no-digest"):
            c.no_payload()
        if payload == "wrong":
            c.c["payloadsBase64"]["subject"] = b64(b"wrong")
        elif payload == "twice":
            del c.c["payloadsBase64"]
            c.c["payloads"] = [{"id": "subject", "base64": b64(b"alpha")}] * 2
        elif payload == "deferred":
            c.members.append(missing(""))
        elif payload == "no-digest":
            del c.members[0]["digest"]
        if raw == "absent":
            c.no_original()
        elif raw in ("null", "malformed"):
            c.r["originalBase64"] = b64(b"null" if raw == "null" else b"{")
        if projection in ("outcome", "both"):
            c.conflict()
        if projection in ("reason", "both", "unknown"):
            c.h["reasonCode"] = "unlisted" if projection == "unknown" else "rvr.v0.digest_mismatch"
        if result == "changed":
            c.h["resultDigest"] = ZERO
        table = [
            (dep == "lost", "3", H, "DEPENDENCY_UNAVAILABLE", "skip"),
            (dep == "substituted", "3", H, "DEPENDENCY_DIGEST_MISMATCH", "skip"),
            (payload in ("unresolved", "no-digest"), "3", H, "PRESENT_PAYLOAD_UNAVAILABLE", "skip"),
            (projection == "unknown", "4c", G, "UNKNOWN_REASON", "skip"),
            (raw == "null", "4d", G, "ORIGINAL_RESULT_INVALID", "bad"),
            (raw == "malformed", "4d", G, "ORIGINAL_INGRESS_INVALID", "raw"),
            (raw == "supplied" and result == "changed", "4d", G, "ORIGINAL_RESULT_DIGEST_MISMATCH", "bad"),
            (raw == "supplied" and projection != "ok", "4d", G, "ORIGINAL_PROJECTION_MISMATCH", "bad"),
            (payload != "present", "5", G, "CLOSURE_INVALID", "skip" if raw == "absent" else "ok"),
            (result == "changed", "9", D, "RESULT_DIGEST_DIVERGED_ORIGINAL_UNVALIDATED", "absent"),
            (projection != "ok", "9", G, "ORIGINAL_PROJECTION_MISMATCH", "late"),
            (True, "10", R, "IDENTICAL", "witness" if raw == "absent" else "ok"),
        ]
        yield c.done(*next(row[1:] for row in table if row[0]))
