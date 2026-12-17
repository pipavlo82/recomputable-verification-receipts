# ERC-8404 second reading and open questions

Three supplied Python readers matched independently derived canonical report bytes and SHA-256 for each of five pairs. The private-local replay matched 15/15 in each of normal, repeat and Python -O, for 45 executions. Three reports exercise admission and availability. Two exercise evaluated results. Pairs 3 and 5 are byte-identical because the missing PRESENT payload decides before the original result is checked.

| Pair | Original and candidate | Report disposition |
| --- | --- | --- |
| 1 | A + 1 | REPRODUCED, evaluation performed |
| 2 | A + 2 | DIVERGED with REFUTED diagnostic, evaluation performed |
| 3 | A + 3 | CANNOT_RECOMPUTE because the PRESENT payload is missing |
| 4 | B + 1 | Gate rejection for wrong original result digest |
| 5 | B + 3 | CANNOT_RECOMPUTE because the PRESENT payload is missing |

[Reader results](READER_RESULTS.json) contains the derived canonical reports, byte lengths and hashes. [Reader source review](READER_SOURCE_REVIEW.json) records code hashes and dependencies. Reader 1 reuses Toshikatsu's earlier canonicalizer and jsonschema. Readers 2 and 3 implement separate paths and schema subsets using the Python standard library. All readers share the same fixtures and authorities. The oracle reconstructed all six fields of receipt A, compared full report bytes, and then checked the sender's digest pins. Toshikatsu reported separate writing and exposure. The provenance of distinct human authorship is unestablished.

## Verified findings

The [second-reading matrix](FINDINGS_MATRIX.json) records three confirmed observations, three partial observations and one unconfirmed normative defect. The clearest ordering difference appears when the generic profile is schema-invalid. All three tested readers chose a digest mismatch when both generic shape and profile digest were wrong. With a schema-invalid profile and a missing required dependency, Reader 2 chose dependency absence and Reader 3 chose a profile contract gate. Reader 1's fixed identity did not route the changed profile. Across 21 new controls and 63 private-local reader observations, 49 matched the proposed oracle. The other 14 are retained. Some reflect the fixed caller pin rather than a comparison under the same selected profile.

For [issue #14](https://github.com/pipavlo82/recomputable-verification-receipts/issues/14), a missing step-3 input precedes step-4 checks after envelope and profile identity admission. An original with a contradictory projection or wrong result digest can therefore produce CANNOT_RECOMPUTE when a required dependency or PRESENT payload is absent. That report gives no result about the later contradiction. Combined tests distinguish this from the step-5 rejection of resolved bytes that conflict with their descriptor.

The frozen published-v0 Python adapter in PR #11 and PR #15 used the same source bytes during this study. In the native comparison, both gated early on a wrong original digest combined with missing payload or wrong bootstrap dependency bytes. [PR #15's precedence study](https://github.com/pipavlo82/recomputable-verification-receipts/tree/5dbdb0fd0798a508eb473543d812afa8d9a23a5d/research/erc8404-failure-precedence) separately recorded Python and TypeScript projection differentials and an isolated candidate. Its 16 controls and three mutations belong to that campaign. Native reports, Rust helper outputs and dispatcher HOLD records retain their own schemas. See the [native comparison](PUBLIC_PR_COMPARISON.json).

## Four distinct scopes

| Scope | What determines behavior |
| --- | --- |
| Universal ERC-8404 | Canonical identity domain, receipt commitments and projections, ordered gates, dependency authentication and evidence closure. A generic schema document can contain numeric keywords because its file identity covers raw bytes. |
| Verification profile | Meaning of outcomes, exact canonical result object, reason namespace, admissible inputs and semantic effect of committed UNAVAILABLE. The included worked result with observedDigest null is specific to the laboratory SHA256_EQUALS profile. |
| Laboratory report contract | Six report fields, branch-specific reasons, exact serialization and tie-breaks for the worked example. It is separate from the six-field receipt and has opt-in scope. |
| Bootstrap trust policy | Choice and provenance of the generic schema identity used for admission. A matching raw hash demonstrates byte agreement with a selected pin. An in-package checksum authenticates no independent selection. A deployment can pin the identity through its authenticated configuration or an authenticated distribution. |

The [consolidated matrix](OPEN_NORMATIVE_QUESTIONS.md) includes the second-reading findings, CryptoGeekPT's first-pass questions and issue #14. The [wording proposal](PROPOSED_ERC_WORDING.md) focuses on admission sequence, the original result gate, and combined availability tests. The [mutation report](MUTATION_REPORT.md) retains 11/12 for the original 21-control campaign and identifies the separate Draft-07 control that detected the survivor.

## Public reproduction scope

The public workflow verifies the published report bytes, cross-checks the summarized observations and executes reduced synthetic controls plus the repository's native public adapter witness. The original inputs, reader source, raw private logs and original archives are held separately. The privately run reader and physical mutation campaigns are recorded evidence. See [reproduction instructions](REPRODUCE.md).

Anchors: [ERC draft at 9952d15e](https://github.com/ethereum/ERCs/blob/9952d15e9791afe661e6e6d2510009d00e14035f/ERCS/erc-8404.md), [PR #11](https://github.com/pipavlo82/recomputable-verification-receipts/pull/11), and [PR #15](https://github.com/pipavlo82/recomputable-verification-receipts/pull/15). AI-assisted review and reproduction by Pavlo with Codex. Production HOLD.
