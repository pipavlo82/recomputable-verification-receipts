# ERC-8404 V4 candidate for external review

**ITERATE / READY_FOR_EXTERNAL_REVIEW. ERC-8404 Draft. Production HOLD.** This is an additive candidate in RVR Draft PR #17. The candidate includes semantic changes. The open decisions require external review and a separate adoption decision.

| Review artifact | Link |
| --- | --- |
| Candidate text, exact V3 delta, and patch from the pinned upstream preimage | [V4](ERC8404_CANDIDATE_V4.md) · [V3 → V4](ERC8404_V3_TO_V4.diff) · [Full patch](PROPOSED_ERC8404_V4.diff) |
| Decision matrix, report and compatibility | [Decisions](NORMATIVE_DECISION_MATRIX.md) · [Report](FINAL_REPORT_EN.md) · [Compatibility](COMPATIBILITY_IMPACT.md) |
| Replay and physical mutation audit | [Reproduction](REPRODUCE.md) · [Mutation results](MUTATION_RESULTS.json) · [Publication audit](MUTATION_PUBLICATION_AUDIT.json) |
| Evidence ZIPs | [V4](ERC8404_V4_LOCAL_20261204.zip) · [Federico Blanco follow-up](ERC8404_FEDERICO_ABSENT_RESULT_PUBLIC_20261204.zip) · [Toshikatsu Oga follow-up](ERC8404_TOSHIKATSU_FOLLOWUP_PUBLIC_20261204.zip) |
| Pins and inventory | [Publication pins](PUBLICATION_PINS.json) · [SHA-256 manifest](SHA256SUMS) |

## Attribution and evidence boundaries

Federico Blanco (`@babyblueviper1`) identified the absent-original counterexample and proposed evaluating before validating a matching reconstructed witness. CryptoGeekPT identified the availability and projection precedence issue and the absent-original gap. Toshikatsu Oga contributed the bootstrap, descriptor sequence, schema precedence, dependency ingress and report observations. The new oracle, reduced models and public follow-up packages are locally produced evidence. [Federico's review](https://github.com/pipavlo82/recomputable-verification-receipts/pull/17#issuecomment-7414661206) · [CryptoGeekPT's review](https://github.com/pipavlo82/recomputable-verification-receipts/pull/17#issuecomment-7409978536) · [Issue #14](https://github.com/pipavlo82/recomputable-verification-receipts/issues/14).

The V4 archive is an exact copy of the verified 29-payload sealed package. Public follow-up projections include the replay, result files, and source code for the local reduced models. Federico's projection omits the archived comment export, expands the attribution in the report title, and uses LF in the historical replay transcript. Toshikatsu's projection replaces the report introduction with a public attribution and scope statement. The private review, message metadata, attachments, private readers and unsent replies remain outside the distribution. The source archives retain their original hashes.

The V4 campaign records 34/38 canonical contract-output detections. Of those, 30 change the result or required report scope, two change the first-failure stage and its reported reason, and two change only the opted-in diagnostic reason. Two additional trace-only detections and two equivalent survivors are separately recorded and excluded from the 34. A split campaign from either follow-up retains its published classifications and the original oracle mismatch remains in evidence.

`REPRODUCED` on an absent-original case validates a matching canonical witness. It establishes no parseability, possession or delivery of an unseen file. If the recomputed digest differs, `DIVERGED` records the comparison and discloses that the original shape and projections remain unvalidated. A profile requiring actual bytes or delivery evidence still requires them. No result, diagnostic or disposition grants execution authorization.

## Open decisions

- **OPEN-1** Portable schema-role binding and interoperability across embedded or referenced schema resources. See the candidate's requirements for authenticated authority and order and the decision matrix's next gate for independent implementations.
- **OPEN-2** Discovery of V4 procedure support, historical report migration and interoperable evaluator-failure serialization. Adoption still requires separate routing and report-consumer checks.

To verify the public projection from a clean checkout on Windows with Python 3.12.10, Bun 1.3.14, Node 22.15.0 and Git, run `python -B post-disclosure/consolidated-v4/verify_publication.py`. The individual ZIPs contain their own manifests and replay commands. The V4 workflow runs the same distribution check.
