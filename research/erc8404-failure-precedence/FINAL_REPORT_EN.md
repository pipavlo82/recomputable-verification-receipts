# Independent reproduction of CryptoGeekPT's ERC-8404 / RVR first-pass review

Public research package, 2026-12-02. AI-assisted development and analysis by Pavlo with Codex. Production HOLD. Research only: no merge, production integration, ERC edit, profile re-identification or security certification. Private author files and the private evidence ZIP are excluded; redistribution permission is NOT_ESTABLISHED.

## Results

In the preceding private-local experiment, the delivered external canonicalizer and runner reproduced **45/45** on the exact reported ERC text, and **13/13** canonical-byte vectors. Normal, repeat and Python -O agree. Both frozen RC2 and published-v0 profile and package identities match their own pinned manifests; they are not interchangeable.

The issue #14 source-reading prediction is confirmed by executed combined cases in unchanged Python and TypeScript functions. Published-v0 and the PR11 generic package reject contradictory outcome/reason/result identity before missing PRESENT payloads or unavailable/bad-pin required dependencies can return CANNOT_RECOMPUTE. Five of the 16 controls disagree with the current normative ordering. Frozen RC2 has those ordering failures plus rejects a missing PRESENT payload alone as a gate error (six mismatches). This assesses old implementations against the cited current ERC; it does not backfill changed semantics into their frozen identities.

All 16 controls match on the Judge Protocol native profile. Invino v0, Invino v1 and ERC-8281 exhibit early projection rejection on applicable combined controls. Their recompute APIs expose a dependencies_available boolean, not a dependency-byte override: the two digest-mismatch cells are explicitly NOT_APPLICABLE at that interface, not passed. Native profile gates also ran unchanged. This is local replay of external-profile code, not a new author endorsement.

Rust's normal and repeat RC2 review gate passes. An appended test, preserving all original Rust implementation bytes, calls its typed internal recompute function. It returns REPRODUCED for contradictory outcome/reason, DIVERGED for wrong stored resultDigest and an unstructured Result::Err for missing/bad payload. Dependencies and malformed envelope ingress are not arguments to that helper. These observations are kept separate from the full adapters: no invented CANNOT_RECOMPUTE result and no claim that an unstructured error is a gate report. This reveals a reviewer coverage/interface limit; the original gate's projection check is separate from recompute.

## Pins and original evidence

ERC source: ethereum/ERCs commit 9952d15e9791afe661e6e6d2510009d00e14035f, ERCS/erc-8404.md, 34,530 bytes; SHA-256 `2a3937f28fe36ec3962183608ae7af85e03fbaeb9e011d35603a4d67780b075d`, exactly the author's reported text.

RC2 `f4476754c92e0bea549474722108ec60ded1385a`; published-v0 `9dd36e882dd372f264b77b179130948aa5adcbde`; PR11 review candidate and observed head `b46c9b8d08f65fb8884074a793ac4f7ae59f9fa3`. PR11 remains open/unmerged; issue14 remains open. Exact acquisitions, timestamps and end-of-run states are retained.

Delivered rvr_canon.py is 5,359 bytes, SHA-256 `8d1943950a436120e3a713bbe326db2450ab4fdcc884bcac6ef40bceee089971`; run_cases.py is 5,485 bytes, SHA-256 `7a5624b85c109b9021a181e53b8666f2f03eb79e7990eb84d28dc8d7356b5255`. Original notes are preserved and hashed; no independently supplied expected digest for the notes was claimed.

Reversing the one reported U+FEFF spelling change in a separate derivative reconstructs 5,356 bytes with the reported pre-test SHA-256 `28eb833cb4821f9fa21d9dbdd29163d933625cf0015e6634d1cce9f6b1d67801` and equal AST. This is a verified reconstruction, not a separately received original and not external proof of code-before-exposure chronology. No author implementation was corrected.

| Version | Profile SHA-256 | Package SHA-256 |
|---|---|---|
| rc2 | `ac16ba13abe00d8b7fac14bf5c35ee3175de3dbd7d70a296be27a094a99ef29c` | `e2c7712e4ce5551628cf2d1b65b0ae4458d5d2f7aaed7ffd3c969505ee29d63c` |
| published | `51f79442e96339ca45e9e6cc0c8232833efbee20e7480df00987dbc97da72948` | `c56fa659590247b302cf670245523ed3b02902157c27b0d710bad653cb3a0eee` |
| pr11 | `51f79442e96339ca45e9e6cc0c8232833efbee20e7480df00987dbc97da72948` | `c56fa659590247b302cf670245523ed3b02902157c27b0d710bad653cb3a0eee` |

## Full findings review

FINDINGS_MATRIX.json contains every C1-C3, T1-T6 and R1-R6, its classification, scope and evidence pointers. Coverage comments concern the ERC Test Cases section, not an assertion that no repository controls exist. All T1-T6 are confirmed in that scope. C1 is confirmed as an input-boundary ambiguity, C2 is not confirmed because the canonical input domain expressly includes scalar values, and C3 is partially confirmed as an editorial opportunity despite the global lowercase-hex rule. R1-R3 and R5-R6 are confirmed with version/provenance limits; R4 is partial because generated runtime receipts and tests exist even without a complete JSON fixture.

Additional edge probes cover malformed/truncated/overlong UTF-8, leading BOM, scalar values, whitespace after JSON, quantities including terminal LF/CRLF, evidence digest encoding, member ordering, and six-field receipt admission. Python rejects leading BOM while TypeScript strips it; both reject tested malformed UTF-8. Since the input BOM policy is not explicit, this is a differential, not a unilateral normative verdict.

The external canonicalizer accepts byteLength "3\n" and a lowercase 64-hex evidence digest followed by LF. Its regex match/$ permits the final newline; these violate the canonical decimal/digest form. Frozen Python/TypeScript schema entry points reject both. This was absent from the original 45/13 controls; all initial passing results stay intact.

## Ordering and status boundaries

Step1 envelope/schema admission and step2 verificationProfileDigest equality precede dependency/payload availability. Combined malformed-receipt or wrong-profile controls therefore remain gate rejections. Once those pass, step3 unavailable required dependencies, bad dependency pins or unresolved PRESENT payloads produce CANNOT_RECOMPUTE with evaluationPerformed=false. Contradictory result projections are checked at step4, before resolved payload length/digest mismatch at step5. A resolved mismatch is a gate error, not unavailability.

REPRODUCED/DIVERGED concern recomputation; UNVERIFIABLE is a semantic verification outcome. Native baseline gates separately exercise DIVERGED and UNVERIFIABLE_REPRODUCED. Neither is substituted for gate rejection or CANNOT_RECOMPUTE in the matrix. Rust Result::Err and Python harness runtime errors are explicitly distinct.

Under this ordered procedure, withholding committed bytes can mask a later detectable contradiction behind CANNOT_RECOMPUTE. That is an availability/diagnostic limitation, not validation or authorization of the contradictory receipt.

## Isolated candidate and physical mutations

Only after source behavior was recorded, candidate.py added a research sequencing coordinator around the unchanged published adapter. It performs early receipt/profile shape and profile-digest checks, then dependency and PRESENT availability, then retains every original projection/identity/closure/evaluation check. It does not edit a pinned package or claim a conforming new profile identity. Diagnostic research reason codes are explicitly not a production namespace migration.

Candidate: 16/16 normal, repeat, -O. Three physical source mutants are detected in each mode: early result validation before dependencies (5 failed controls), early result validation before payload availability (3), and postponing profile identity admission (1). Zero runtime errors were counted as kills. Exact mutation source/digests and per-case observations are retained. This finite sequencing experiment is ITERATE, not a deployable repair or security certification. No repaired TypeScript/Rust implementation was produced.

## Failed attempts and limitations

The first generic harness passed the published seven-argument API to RC2's six-argument function. All 16 initial RC2 rows are retained as RUNTIME_ERROR, not implementation findings. The corrected harness uses the actual signature and temporarily substitutes dependency bytes only in a disposable execution copy, restoring them afterward.

The first TypeScript RC2 harness assumed a dependencies property rather than the adapter's dependencyEntries accessor, causing two harness runtime errors. The original outputs remain; v2 fixes only appended harness code. Initial external-profile reason substitution used an out-of-namespace value; final v2 selects a different allowed profile reason, preserving the initial observations but not using them as projection-only evidence.

Python -O was actually executed for Python only. TypeScript's three labels are repeated Bun executions; Python optimization does not apply to Bun/Rust. Rust ran debug normal/repeat, not a new release-build or cross-OS campaign. Individual digest-mismatch injection was not implemented for the three boolean-only external-profile APIs. Rust's typed helper cannot provide a full-envelope test. No universal coverage, production authorization, independent human authorship or trusted timestamp assertion is made.

See ENVIRONMENT.json for actual tool versions; Python 3.12.10, Bun 1.3.14 and rustc 1.97.1 were used. In the preceding private experiment, ORIGINALS_MANIFEST.json checked all original inputs; no source changed. That inventory and private ZIP stay local. This publication has its own MANIFEST.json and cleaned public-evidence.zip; no external private files are included.

## Public reproduction scope

REPRODUCE.md and reproduce.py rebuild the public implementation comparisons, independent vectors, edge probes, isolated candidate and physical mutations. A green CI means the recorded observations (including normative counterexamples) reproduce; it does not mean all historical implementations conform. observations/ contains our final observations, not the private author's source or runner. The 45/45 and 13/13 private-local claims are not rerun by public CI. Historical private artifacts remain unchanged outside this repository.

FINDINGS_MATRIX evidence references to withheld inputs are provenance pointers, not included files. Public source snapshots preserve original licenses. BOM_NEWLINE.md supplies minimal independent inputs, exact normative grounds and limits. probe_external.py requires an independently authorized copy; it does not download or redistribute the external implementation. Failed initial harness attempts remain in the private archive; HISTORY.md records their impact without publishing private material. No changes to existing repository files are part of this PR.
