# ERC-8404 absent-original follow-up to Federico Blanco

**Finding: conditionally supported for a reconstructed canonical witness. Production HOLD.** The matched-digest path can check canonical ingress, result shape, digest and both projections on the independently recomputed witness. An unequal digest establishes divergence from the committed result identity and leaves original validation unresolved. A matching digest cannot inspect a withheld wire representation or establish that an issuer ever held or delivered it. These are different guarantees. This study preserves V3 and records a possible input-mode change for a single later V4 decision.

Federico reported 17/17 distribution hashes, 40/40 evidence hashes, 53 field and 41 availability cases per mode, and ten exact deliverables. His run used Python 3.12.3 and Bun 1.3.14. These claims are externally reported. The independent replay here used Python 3.12.10 and Bun 1.3.14 and started from Draft PR #17 HEAD `c4f0b46784817496f29ce9a6c45f0177a5b50b1c`. [Federico’s full review](https://github.com/pipavlo82/recomputable-verification-receipts/pull/17#issuecomment-7414661206).

## Observations

| Minimal paired witness | V3 | Skip original validation | Evaluate then validate |
| --- | --- | --- | --- |
| Federico’s `absent-plus-different-shaped-commitment` | `CANNOT_RECOMPUTE`, evaluation false | `DIVERGED`, evaluation true | `DIVERGED`, evaluation true, original unvalidated |
| Omit original bytes, matching digests and projections | `CANNOT_RECOMPUTE` | `REPRODUCED` | `REPRODUCED` after checking the reconstructed witness |
| Same matching digest, change only receipt outcome or reason to another allowed projection | `CANNOT_RECOMPUTE` | `REPRODUCED` | Gate rejection, evaluation true |
| Same contradiction, also change `claimDigest` | `CANNOT_RECOMPUTE` | `DIVERGED` | Gate rejection, evaluation true |
| Original absent, valid digest field commits canonical JSON `null` | `CANNOT_RECOMPUTE` | `DIVERGED` | `DIVERGED`, original unvalidated |
| Supply that same `null`, keep the digest field and candidate fixed | Gate rejection, evaluation false | Same | Same |
| Matching canonical anchor, supply a BOM-prefixed JSON representation or duplicate member | Gate rejection, evaluation false | Same | Same |
| Withhold those raw bytes, keep the anchor and candidate fixed | `CANNOT_RECOMPUTE` | `REPRODUCED` | `REPRODUCED` for the valid reconstructed witness |
| Withhold original and a required dependency or committed-present payload, or lack a required capability | Earlier `CANNOT_RECOMPUTE` | Same | Same |
| Withhold original, supply wrong resolved payload bytes | `CANNOT_RECOMPUTE` at step 4 | Candidate closure gate | Candidate closure gate |

The exact named example produces a candidate verification outcome of **VERIFIED**. Its recomputation status is **DIVERGED** under the alternatives. A separate vector produces a real candidate **REFUTED**, and another produces **UNVERIFIABLE**. The report preserves each outcome only as the candidate's evaluated result. A digest mismatch before a supplied original's gate and a recomputed digest mismatch on the absent lane are distinct conditions.

For the matching lane, a valid recomputed canonical preimage gives an executable witness under the same canonicalization and profile-result contract. Parse it, validate the object, check the digest, and validate both projections even if another candidate identity already differs. Only then distinguish `REPRODUCED` from remaining identity divergence. This addresses the false `REPRODUCED` of the earlier skip arm. For a different recomputed digest, the mismatch is real even when the commitment is syntactically valid but has no valid original under the profile. The local report reason `RESULT_DIGEST_DIVERGED_ORIGINAL_UNVALIDATED` records that scope. An independently decidable malformed receipt field still gates early, including an out-of-namespace reason in the checked profile. A supplied malformed original never enters the missing-original lane.

## What the hash does and does not bind

Byte equality implies SHA-256 equality under fixed hash and canonicalization rules. An unequal hash rules out equality to any canonical object opening the stated commitment. For a known fixed valid original, treating a matched hash as canonical byte equality assumes second-preimage resistance. When an issuer can choose both openings, the corresponding assumption is collision resistance. No hash collision was attempted or observed. A checked matching witness establishes existence of a conforming opening to the stated digest under the trusted profile. It adds neither authenticity nor a proof of the issuer's possession, disclosure history, or the parseability of any other withheld wire bytes. A valid spelling with a transport LF can canonicalize to the same object. A BOM-prefixed or duplicate-member representation fails when actually supplied. Where a profile independently requires authenticated raw bytes, that remains a separate prerequisite under its existing closure.

## Compatibility and a potential V4 boundary

The supported change concerns absent original bytes only. It must define reconstructed-witness validation and state explicitly that mismatch on this lane conveys no original shape or projection validation. If the desired normative guarantee is validation of an issuer's actual original delivery before any recomputation status, the paired BOM and hidden-null controls justify retaining the V3 requirement. An unconditional replacement claiming all V3 guarantees fails these witnesses.

Under the conditional design, the order of receipt/profile admission, required dependency pins, committed-present availability, capability and schemas remains intact. Step 5 candidate closure can now determine the absent-lane disposition before evaluation. A matched witness can yield a late projection gate after evaluation. This requires an explicit exception to V3's statement that every gate has `evaluationPerformed=false`. That rejection still has no recomputation status or semantic verification outcome, and the receipt still has six fields. The model's named reasons and traces are diagnostics. No path confers execution authorization. A possible unified V4 should describe these changes as semantic and keep the prior supplied-byte lane.

The 67 cases passed for each of three arms in Python normal, repeat and optimized modes and TypeScript normal and repeat. Against V3, 26 reports and statuses change. Against skip, 14 reports and six statuses change. All 53 pre-existing supplied-original lane observations matched per mode. Of 20 physical Python and TypeScript mutations, 16 changed canonical report or result bytes, two changed only a trace label, and two rewrote the same digest predicate and survived. No process error was counted as a mutation kill.

The historical V1/V2 checks, 53 consolidated cases, 43 combined-failure cases, 90 terminal-LF executions and all ten V3 generated artifacts matched their pinned records. The two expected isolated import failures remain recorded. V1, V2 and V3 were used read-only. This evidence provides proposed semantics, with no separate candidate revision or patch.
