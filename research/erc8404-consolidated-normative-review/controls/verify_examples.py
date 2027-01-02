"""Compare candidate examples against the declared result bytes and checked matrix."""
import json
from pathlib import Path
import re
from hashlib import sha256


BASE = Path(__file__).resolve().parent.parent


def need(value, message):
    if not value:
        raise SystemExit(message)


def main():
    text = (BASE / "ERC8404_CANDIDATE.md").read_text(encoding="utf-8")
    matrix = json.loads((BASE / "FAILURE_PRECEDENCE_MATRIX.json").read_bytes())
    findings = json.loads((BASE / "NORMATIVE_FINDINGS_MATRIX.json").read_bytes())["findings"]
    need("\nstatus: Draft\n" in text, "ERC status changed")
    controls = {entry for row in findings for entry in row["new_controls"]}
    need(not controls - set(matrix), f"Unresolved matrix links: {controls - set(matrix)}")
    expectation_ids = (
        "schema-before-profile-digest",
        "profile-digest-before-availability",
        "missing-payload-before-original-digest",
        "missing-dependency-before-projection",
        "wrong-dependency-before-dialect",
        "original-digest-before-projection",
        "projection-before-resolved-payload-mismatch",
        "declared-unavailable-reproduced",
        "declared-unavailable-diverged",
        "present-missing",
    )
    actual_reports = re.findall(r"`(\{\"evaluationPerformed\":[^`]+\})`", text)
    need(actual_reports == [matrix[key]["report_utf8"] for key in expectation_ids], "Candidate report bytes differ")
    result = matrix["declared-unavailable-reproduced"]["canonical_result_utf8"]
    result_bytes = result.encode()
    result_pin = sha256(result_bytes).hexdigest()
    need(result in text and len(result_bytes) == 290 and result_pin in text, "Candidate UNAVAILABLE bytes differ")
    need("d3de80fa0633739b82cd52ea8b5f72f67bc8b853f18a0ad984d077525df331df" in text, "#2261 example absent")
    print(f"{len(actual_reports)} full report examples and one exact 290-byte canonical result match")


if __name__ == "__main__":
    main()
