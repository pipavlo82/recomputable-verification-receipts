# ERC-8404 V3 for external review

**Additive research candidate. ERC-8404 Draft. Production HOLD.**

| Change | Classification |
| --- | --- |
| Complete decoded ASCII quantity grammar | Normative clarification of an ambiguous regex pattern |
| Digest terminal LF rejection | Existing requirement, with an externally acknowledged implementation error |
| Original result availability | Semantic addition for a previously unspecified input |
| Profile identity, six-field receipt and rejection cases | Additional conformance evidence |
| B3 and B5 attribution | Editorial source correction |

V3 checks availability of the original result at the point of consumption in step 4, after step 3 and after capability, authenticated schema and profile-constraint checks. Unavailable original bytes yield `CANNOT_RECOMPUTE` without evaluation. Supplied empty bytes, malformed JSON and JSON `null` proceed to original validation and fail the object-shaped contract at that step. With a valid original shape, digest comparison precedes receipt projection comparison. Both mismatches are gate rejections. The status and optional local diagnostics retain their separate roles.

The physical mutation record contains 28 canonical-output or field-admission detections, two trace-only observations and two equivalent survivors. The surviving guards add an explicit missing-key check to a predicate already true for missing or null values in the reduced JSON transport. These subjects consume ordinary JSON-decoded objects in a clean runtime. Python's dictionary lookup and the TypeScript input property read already capture omission under those conditions. The redundant predicates add no possible terminal disposition within that contract. The two trace mutations change a local marker only, with report and result bytes equal. Neither category contributes to normative detections.

The report identifies CryptoGeekPT's 48/48 as externally reported. Issue #14 remains associated with B1/B2. B3 and B5 retain their distinct documented sources.

[V3 text](ERC8404_CANDIDATE_V3.md) · [V2 to V3 diff](ERC8404_V2_TO_V3.diff) · [Full patch](PROPOSED_ERC8404_V3.diff) · [Report](FINAL_REPORT_EN.md) · [Reproduction](REPRODUCE.md)

The public evidence ZIP contains 40 unchanged payloads from the 41-entry local archive. The unsent reply draft remains local. The internal manifest excludes that one file. The original ZIP stays sealed at SHA-256 `ad371426e2920dd4620ef9a491deadaa2a2450b02dcd9a12b6f2d60467557be4`. `PUBLICATION_PINS.json` records both archive and manifest identities.

The historical V1, V2 and profile artifacts remain under their original commits and identities.
