# ERC-8404 V4 local normative candidate

**Prepared for owner approval. ERC-8404 remains Draft. Production HOLD.** This single candidate combines the two sealed follow-ups on top of RVR Draft PR #17 at `c4f0b46784817496f29ce9a6c45f0177a5b50b1c`. The candidate introduces semantic changes as well as clarifications and an editorial example note. Both patches reconstruct identical V4 bytes. See `REVISION_PINS.json` for the candidate, patch and preimage hashes. [Draft PR #17](https://github.com/pipavlo82/recomputable-verification-receipts/pull/17), [official ERC-8404](https://github.com/ethereum/ERCs/blob/9952d15e9791afe661e6e6d2510009d00e14035f/ERCS/erc-8404.md).

## Decision on absent original bytes

Adopt Federico's proposal in the canonical-witness scope established by the sealed follow-up. Earlier receipt, trust, required input and schema gates retain precedence. If those checks pass and the profile supports operation without the original representation, evaluate using valid candidate closure. A matched digest lets the verifier validate an actual canonical opening under the authenticated profile, including both receipt projections. It gives no evidence about an unseen raw file or issuer possession or delivery. Explicit original-byte and delivery obligations still require the corresponding evidence. A supplied empty, malformed or `null` representation is present and follows the supplied-input gate.

| Selected control | Required V4 disposition | Invocation and result scope |
| --- | --- | --- |
| All identities and reconstructed witness match | `REPRODUCED` | Evaluation ran. Canonical witness checked. Raw original ingress not performed. |
| Different-shaped commitment with no supplied original | `DIVERGED` | Evaluation ran. Candidate digest differs. Original shape and projections unresolved. The candidate outcome in the fixture is `VERIFIED`. |
| Same different-shaped opening is supplied | Gate rejection | Original shape fails before evaluation. |
| Matching witness, contradictory projection and different claim identity | Gate rejection | Evaluation ran. Projection failure wins. The gate carries no semantic verification outcome. |
| Missing original delivery evidence required by the profile | `CANNOT_RECOMPUTE` | Evaluation did not run. Matching candidate data cannot satisfy delivery. |
| Missing required dependency, malformed schema and contradictory projection | `CANNOT_RECOMPUTE` | Evaluation did not run. Dependency availability decides first. |
| Restored dependencies, malformed schema and unsupported dialect in two documents | Gate rejection in either order | Evaluation did not run. Authenticated ingress decides before dialect capability. |
| Missing payload and unusable descriptor | Defer the whole sequence | Step 5 gates on the unusable descriptor when intervening checks pass. |

On an absent original, unequal digests prove a difference from the commitment. Equality establishes an opening through the validated witness. Interpreting equality as binding a previously known canonical original relies on SHA-256 second-preimage resistance. An issuer selecting both openings raises collision resistance. The tests exercise the scoped interpretation of hash comparison. They do not measure cryptographic strength or provenance.

## Interactions carried into V4

Bootstrap schema bytes and digest come from sources independent of the supplied package. This is a stricter choice than V3. With the same authenticated independent bytes and capabilities, cache and resolver routes have the same decision. Missing authenticated bootstrap bytes can yield a different disposition and hide a generic-envelope or profile defect. A required package copy retains its exact step-3 pin and availability check. Explicit profile constraints have no authority over step-3 work.

Authenticated schema JSON is decoded before dialect support is assessed. Resolve dialect authority from declarations or authenticated bindings committed by the profile. The strict dependency ingress rule rejects ambiguous encodings and duplicate decoded names after pinning exact bytes. The dialect governs exact JSON Schema numbers. The prior identity-JSON number restriction still applies to identity-bearing JSON. The tested `minLength:1.0` and `minLength:13.0000000000000001` examples exercise prior reduced Python and TypeScript discrepancies. [RFC 8259](https://www.rfc-editor.org/rfc/rfc8259.html), [JSON Schema Core §8.1.1](https://json-schema.org/draft/2020-12/json-schema-core#section-8.1.1), [JSON Schema Validation §6.1.1](https://json-schema.org/draft/2020-12/json-schema-validation#section-6.1.1).

Local report tie-breaks operate within the selected stage and disposition. Profile evaluation invocation is tracked separately from admission. The profile-scoped unavailable example remains exactly 290 bytes without trailing LF. Results, gates, candidate outcomes and diagnostics have no execution authorization effect.

## Evidence

- **109/109** controls in each of Python normal, repeat and optimized and TypeScript normal and repeat. The hand-specified oracle compares full canonical report and result bytes, report reasons, `evaluationPerformed`, original-check scope and ordered traces. Both subject models are reduced; they share prescribed fixture semantics, and the oracle imports neither subject nor its parser. The matrix includes cross-stage interactions and full expected output in hex.
- **34/38** physical source mutations detected by changes to the canonical contract outputs. Each language contributed 17 output detections, one trace-only change and one equivalent survivor. The redundant matching-digest guard repeats a predicate already established over unchanged bytes. Trace-only changes and the two equivalent survivors remain separately recorded. No process failures contributed to the score.
- The two sealed source studies verified **15/15** Federico and **20/20** Toshikatsu manifest payloads, with outer hashes recorded in `PRESERVATION.json`. Their original results remain separate. Federico has 16/20 output detections and Toshikatsu has 26/30. Both have two trace-only and two equivalent mutants. The original Toshikatsu oracle placed four numeric meta-schema cases at the lexical ingress stage. The unchanged issue record retains the initial stage error and the unscored mutation tally.
- The historical replay matched 53 consolidated controls, 43 combined-failure controls and 90 terminal-LF adapter executions. Public V3 replay matched 53 field controls, five canonical byte strings, 41 availability controls per arm, and all ten generated artifacts. The two expected `python -I` import failures from the historical runs remain in the historical record. No V1, V2 or V3 source files or evidence were rewritten. The local V3 checkout stayed clean. V3 preserves 122 inherited Git entries and the recorded V3 tree has 141 entries. Seven source ZIPs matched the pinned outer and inner hashes.

Federico's V3 reproduction and CryptoGeekPT's latest 48/48 are externally reported. This V4 campaign and the pinned local historical replay are separately identified. Toshikatsu's private review and external reader materials are excluded. See `ATTRIBUTION.md` for source labels and the preserved V3 B3/B5 correction.

## Open decisions and next gate

- **OPEN-1** covers portable schema-role binding and full embedded and referenced resource interoperability. The candidate uses profile-committed authority and defines stage ordering. Independent implementations of the same authenticated resource graph are the next gate.
- **OPEN-2** covers V4 procedure discovery, historical report migration and interoperable evaluator-failure serialization. The candidate fixes semantics and leaves wire encoding to the profiled or opted-in report contract. Downstream routing and consumer tests are the next gate.

Owner approval should explicitly address the stricter bootstrap availability rule and absent-result report semantics. The evidence supports a bounded local candidate. An independently implemented production verifier, production authorization workflow, full JSON Schema ecosystem and external V4 approval remain unestablished.
