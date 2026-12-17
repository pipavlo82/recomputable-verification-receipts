# ERC-8404 consolidated normative review

3 December 2026 · **REVIEW_CANDIDATE_READY** for external review · **Production HOLD**

The local candidate preserves the six receipt fields, canonical identity function and profile-defined verification outcome. It makes the trusted bootstrap input explicit, gives common failures one observable stage order, and proposes an explicit decision on UTF-8 BOM admission. The proposed changes to admission and failure semantics are identified below. Review readiness applies to this local candidate and its evidence. ERC-8404 remains Draft.

## Verified baselines

| Item | Live observation |
| --- | --- |
| ethereum/ERCs master | `d2a890e9f118f2faf784d842fb9b8cc0c9645836`. The ERC-8404 file has two recorded commits. Creation was `1924c2923704c2cf1d359bcf958e4e612e13fc95`; merged #2261 last changed it at `9952d15e9791afe661e6e6d2510009d00e14035f`. Both current and pinned file bytes hash to `2a3937f28fe36ec3962183608ae7af85e03fbaeb9e011d35603a4d67780b075d`. |
| RVR main | `9dd36e882dd372f264b77b179130948aa5adcbde`. |
| RVR #11 | Open, ready for review, head `b46c9b8d08f65fb8884074a793ac4f7ae59f9fa3`. Exact-head conformance and migration CI passed. Four conversation comments cover the decoder-limit fix and Judge Protocol owner's scoped recheck. No formal reviews or inline review comments were present. Vijay's exact-head recheck covered the Judge native gate and unrouted hold. His report leaves published-v0 replay outside its scope. |
| RVR #15 | Open Draft at `5dbdb0fd0798a508eb473543d812afa8d9a23a5d`. Exact-head research and conformance CI passed. No formal review, inline review comment, or conversation comment observed. |
| RVR #16 | Existing open Draft at `fb5ca52ee622159a2377f898cd10e2feaad7ebb0`. Exact-head research and conformance CI passed. Clean-clone public replay ran in normal, repeat, and optimized Python. No duplicate PR or additional publication was needed. |
| Issue #14 | Open. CryptoGeekPT identified the source-level precedence mismatch. Pavlo's later execution confirmed the differential in Python and TypeScript and linked the public research. |

[Current ERC-8404](https://github.com/ethereum/ERCs/blob/d2a890e9f118f2faf784d842fb9b8cc0c9645836/ERCS/erc-8404.md) · [Merged #2261](https://github.com/ethereum/ERCs/pull/2261) · [RVR #11](https://github.com/pipavlo82/recomputable-verification-receipts/pull/11) · [Judge Protocol recheck](https://github.com/pipavlo82/recomputable-verification-receipts/pull/11#issuecomment-7334275628) · [RVR #15](https://github.com/pipavlo82/recomputable-verification-receipts/pull/15) · [RVR #16](https://github.com/pipavlo82/recomputable-verification-receipts/pull/16) · [Issue #14](https://github.com/pipavlo82/recomputable-verification-receipts/issues/14).

### Frozen provenance

| Profile | Source | Independently recomputed canonical profile SHA-256 |
| --- | --- | --- |
| RC2 | `f4476754c92e0bea549474722108ec60ded1385a` | `ac16ba13abe00d8b7fac14bf5c35ee3175de3dbd7d70a296be27a094a99ef29c` |
| Published-v0 | `9dd36e882dd372f264b77b179130948aa5adcbde` | `51f79442e96339ca45e9e6cc0c8232833efbee20e7480df00987dbc97da72948` |
| Experimental Unicode 17 | Package on #11 at `b46c9b8d08f65fb8884074a793ac4f7ae59f9fa3` | `7cf7c2c84795e941c03a24861ef1a0c4ee55dfdf20bd9d5374cc07a5173b89bf` |

The two original second-reading ZIPs and final private evidence ZIP match their published or locally agreed pins, with 14/14, 6/6, and 472/472 manifest entries rechecked this turn. The original campaign compared full report bytes and SHA-256 from three distinct implementation paths on five pairs. It recorded 15/15 in each of normal, repeat, and Python -O. The seven supplemental findings retain 3 CONFIRMED, 3 PARTIAL and 1 NOT_CONFIRMED. The original mutation campaign remains 11/12 detected. A separate Draft-07 control detected its survivor. Rechecking the archive inventory authenticates the local bytes against the recorded hashes. The public replay verifies 45 stored report pins, 63 recorded reader/control observations, 21 reduced controls and five native witnesses. It does not execute the private readers. The original review did not establish three independent human authors. [Public second-reading report](https://github.com/pipavlo82/recomputable-verification-receipts/blob/fb5ca52ee622159a2377f898cd10e2feaad7ebb0/research/erc8404-second-reading/FINAL_REPORT_EN.md).

## Normative decisions

1. **Bootstrap trust.** Establish the generic manifest schema's exact-byte identity through trusted verifier configuration. A matching manifest declaration and package copy establish internal integrity. If the same transport copy is used for bootstrap, the independent pin authorizes its use before profile validation. The manifest must then agree with that identity and any required package copy still has its dependency role.
2. **First failure.** Receipt ingress, required manifest and bootstrap availability, generic manifest shape, selected profile identity and bootstrap agreement, required dependency pins, then PRESENT payload availability. Only then check required authenticated capabilities, profile-specific constraints and original commitments. Within original admission, compare shape, resultDigest, then projection. Candidate closure, evaluation and final identity comparison follow.
3. **Reports.** Admission rejection remains separate from the three recomputation statuses. Successful evaluation can yield UNVERIFIABLE and either REPRODUCED or DIVERGED. CANNOT_RECOMPUTE leaves later checks unresolved. A detailed single-reason contract supplies its own deterministic within-stage tie-break. The candidate's complete report bytes are for an illustrative contract. The SHA256_EQUALS UNAVAILABLE example gives full result bytes under its scoped interpretation.
4. **Encoding.** Require strict UTF-8 and reject leading BOM on the identity JSON byte route. This is an explicit proposed semantic choice. A U+FEFF string character is preserved. JSON Schema documents are interpreted as authenticated raw-byte dependencies and can carry numeric keywords appropriate to their dialect. The existing exact length, digest, scalar ordering, escape and normalization rules are preserved.

A malformed or unavailable input can mask a later contradiction under first-failure semantics. Both the masked and restored cases have complete fixtures. The package includes compiled results by stage, local reasons, compatibility notes and unverified categories. [Findings matrix](NORMATIVE_FINDINGS_MATRIX.json) · [Failure precedence matrix](FAILURE_PRECEDENCE_MATRIX.json) · [Candidate diff](PROPOSED_ERC8404.diff) · [Compatibility](COMPATIBILITY_IMPACT.md).

## Implementation evidence and its limits

| Path | Evidence scope |
| --- | --- |
| Native RVR Python and TypeScript | Published-v0 and RC2 native results remain scoped by their exact pins. PR #15 reproduces the early projection/availability differential in both languages and an isolated sequencing model gives 16/16, with 3/3 physical controls detected. PR #11 separates migration routing and a new Unicode 17 profile. |
| Judge Protocol | Native profile-owner review and typed gate cases support the exact historical Judge profile. The #11 dispatcher intentionally holds on this unrouted profile. It has its own committed semantics. |
| Invino adapters | Published v12/v17 external-profile gate snapshots and CI support their scoped conformance checks. These boolean-facing adapters do not expose all failure axes studied here. |
| Rust reviewer | Frozen RC2 normal/repeat evidence and a typed internal helper. The helper does not take dependency or full receipt ingress inputs. Code separation does not establish human independence or full-envelope conformance. |
| Toshikatsu's three readers | Distinct implementation paths with overlaps in dependencies and inputs. Exact 45 baseline report observations cover the research report contract, with dissent on several supplemental controls. |
| CryptoGeekPT canonicalizer | Original/original 45/45, original/revised 46/48, fixed/revised 48/48 in each mode. The two fixed cases had LF at the end of a decoded field. Six new wire inputs gave 90/90 public adapter executions across historical snapshots and runtime modes. The runner returned exit 0 on the run with two printed failures. These are implementation and tooling findings under the existing field requirements. |
| TSUNAGI | The board published 38/38 for its own reader and for each of the native RVR Python and TypeScript adapter rows pinned to #11. This is exact canonical bytes or refusal on the ERC corpus, not a replay of the verification procedure. |

TSUNAGI main was `f9db90e4a3f4efc9e39fc738571e975d689441ed` at this check. The board measurement at 2026-12-03T19:59:56Z names source `b738aa3ba9d2d8a627f3b631d93578481129e032`. PR #101 merged as `8e180b6861331d7ed7bb7feff63351d087eab5b0`. From exact Git blobs, the corpus generator reproduced its 38-case file, the project reader self-test gave 38/38 and the published rule-removal counterfactual suite passed. A Windows sparse checkout initially produced CRLF copies and failed the pinned-text check. The Git blob and LF transport check resolved the checkout issue. The two publisher board rows are reported results, separate from that local self-test. [TSUNAGI board](https://github.com/ogasurfproject-jpg/horizon-shield/blob/f9db90e4a3f4efc9e39fc738571e975d689441ed/ops/tsunagi/BOARD.md) · [TSUNAGI #101](https://github.com/ogasurfproject-jpg/horizon-shield/pull/101) · [CryptoGeekPT fix validation](https://github.com/pipavlo82/recomputable-verification-receipts/blob/5dbdb0fd0798a508eb473543d812afa8d9a23a5d/research/erc8404-failure-precedence/post-disclosure/terminal-lf/EXTERNAL_FIX_VALIDATION.md).

## Candidate validation

53 controls matched a separately written oracle for complete report bytes, canonical result bytes where present, and short-circuit traces in each Python run (normal, repeat, -O) and in two Bun/TypeScript runs. The Python source mutation campaign detected 18/18 in all three modes, with no unrelated process errors or survivors. These numbers are a new campaign and do not change any historical tally. Both models handle real input bytes in a reduced SHA256_EQUALS fixture. They exercise the relevant schema keywords and dialect decisions, without providing general JSON Schema, package filesystem, remote resolution, or full profile conformance.

The decision points for external review are explicit in the [readiness checklist](REVIEW_READINESS_CHECKLIST.md). Historical receipt replay and new conformance claims must be governed by their exact versioned contracts.
