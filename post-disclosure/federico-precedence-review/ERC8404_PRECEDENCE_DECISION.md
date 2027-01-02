# ERC-8404 original result digest precedence

3 December 2026 · Local decision for Draft PR #17 · **Production HOLD**

## Decision

**Retain availability before original-result admission.** An earlier digest-only comparison is technically possible for a well-formed receipt and a locally supplied original object that passes ERC canonicalization. Making a mismatch decisive in Step 1 or Step 2 changes the normative first-failure semantics. Use the comparison as optional local diagnostics if it is useful to the consumer. Keep its bytes, status and work trace separate from the normative report, and preserve the reviewed verdict when the diagnostic cannot finish. This review recommends no normative diff.

The profile is unnecessary for computing SHA-256 over those canonical bytes. It supplies the meaning and shape of the original result, the applicable schema and dialect, and the outcome and reason projections. A matching digest establishes that the supplied bytes match the commitment after canonicalization. It does not establish profile validity or a correct projection. A mismatch describes the **supplied object and committed digest**. By itself it cannot tell whether the receipt is defective or a different object was supplied.

## Federico's review

Federico reported a fresh-clone independent replay of `004601e9f493d0b62f224872573e7276c0ded95c`. It matched 19/19 manifest entries, ten complete example reports and the 290-byte canonical result. He reproduced the campaign output byte for byte, including the Python and TypeScript reference runs and 18 physical Python mutants, and confirmed exact patch application. His environment was Python 3.12.3 and Bun 1.3.14. The original Python pin was 3.12.10. He found the bootstrap explanation clear and the combined-failure table aligned with Steps 1–5. He asked whether independent integrity checks could run ahead of inputs that can be withheld, since consumers may interpret `CANNOT_RECOMPUTE` as retryable. He also noted the script-local import fails under Python `-I`. The original command already uses `-B`; this follow-up reproduced the isolated import error and documents the correct invocation. This is independent reproduction evidence with an open normative question. [Full public review](https://github.com/pipavlo82/recomputable-verification-receipts/pull/17#issuecomment-7395653288).

## Which order was tested

| Arm | Ordered checks and boundaries |
| --- | --- |
| Reviewed #17 | Generic receipt and authenticated profile ingress; selected profile identity and bootstrap pin agreement; required dependency pins and PRESENT availability; required capability, authenticated schemas, original shape, digest and projections; candidate closure and evaluation. |
| Early Step 1 | Add a decisive digest mismatch immediately after generic receipt admission, ahead of manifest and bootstrap availability or validation. Defer inputs whose original bytes cannot be interpreted as an ERC canonical JSON object. Keep the later original checks. |
| Early Step 2 | Make the same mismatch decisive after generic profile admission, selected profile identity and bootstrap agreement. It runs before required dependency or PRESENT availability and before use of authenticated profile constraints. |
| Diagnostic-only | Run the reviewed procedure unchanged. After it produces the normative report, optionally canonicalize the already local original and compare its digest. This particular policy runs the side diagnostic only if the reviewed trace reached the dependency stage. It never resolves profile dependencies or interprets projections for the diagnostic. |

The official ERC's [Recomputation procedure](https://github.com/ethereum/ERCs/blob/9952d15e9791afe661e6e6d2510009d00e14035f/ERCS/erc-8404.md#recomputation-procedure) places availability in Step 3 and original canonical result identity and projections in Step 4. Its [Identity rules](https://github.com/ethereum/ERCs/blob/9952d15e9791afe661e6e6d2510009d00e14035f/ERCS/erc-8404.md#identity-rules) define the digest input independently of the profile-specific interpretation. The reviewed candidate adds explicit capability and shape/digest/projection order. The official text and candidate both put availability before original admission. The experiment uses the #17 candidate's optional illustrative reason codes and trace labels. The ERC does not mandate those strings.

## Observed compatibility changes

43 cases matched the hand-set expectations in every run for each arm. Python ran normally, repeated, and under `-O`; TypeScript ran normally and repeated on Bun. The matrix contains the complete report and result bytes in UTF-8 and hex, hashes, flags, and both traces where applicable. Both subjects used the exact reviewed sources with local anchored edits for the alternatives. The new expected-value table was written without asking either subject for its expected result. This checks a reduced model of the decision, not full production conformance.

| Compared with reviewed #17 | Report bytes changed | Status changed | Reason changed | `evaluationPerformed` changed | Canonical result bytes changed | Normative trace changed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Early Step 1 | 17 | 12 | 17 | 0 | 0 | 42 |
| Early Step 2 | 12 | 10 | 12 | 0 | 0 | 37 |
| Diagnostic-only | 0 | 0 | 0 | 0 | 0 | 0 |

The flags remain false for the compared early failures. Matching flags do not establish compatible reports. Reports that previously said they could not recompute instead reject, even when evaluation was never reached. The digest-only predicate also changes the reason when an original is a canonicalizable object with invalid profile shape and a wrong digest. The reviewed shape gate wins after availability. Early Step 1 additionally masks some earlier ingress failures, including missing manifest, unavailable bootstrap, and wrong selected profile digest.

| Control | Reviewed report disposition and reason | Early Step 2 | Diagnostic-only observation |
| --- | --- | --- | --- |
| Wrong result digest + missing PRESENT | CANNOT_RECOMPUTE / PRESENT_PAYLOAD_UNAVAILABLE | GATE_REJECTED / ORIGINAL_RESULT_DIGEST_MISMATCH | MISMATCH |
| Wrong result digest + missing required dependency | CANNOT_RECOMPUTE / DEPENDENCY_UNAVAILABLE | GATE_REJECTED / ORIGINAL_RESULT_DIGEST_MISMATCH | MISMATCH |
| Correct result digest + contradictory projection + missing input | CANNOT_RECOMPUTE / the respective availability reason | Same | MATCH |
| Wrong result digest + unsupported profile | CANNOT_RECOMPUTE / UNSUPPORTED_PROFILE | GATE_REJECTED / ORIGINAL_RESULT_DIGEST_MISMATCH | MISMATCH |
| Canonicalizable wrong original shape + wrong digest, all inputs available | GATE_REJECTED / ORIGINAL_SCHEMA_INVALID | GATE_REJECTED / ORIGINAL_RESULT_DIGEST_MISMATCH | MISMATCH |
| Canonicalizable wrong original shape + matching digest | GATE_REJECTED / ORIGINAL_SCHEMA_INVALID | Same | MATCH |
| Malformed original JSON + missing PRESENT | CANNOT_RECOMPUTE / PRESENT_PAYLOAD_UNAVAILABLE | Same, no digest comparison possible | NOT_COMPARABLE |

With missing PRESENT and a wrong original digest, the reviewed and diagnostic-only arms both emit the same 96 canonical bytes:

```json
{"evaluationPerformed":false,"reason":"PRESENT_PAYLOAD_UNAVAILABLE","status":"CANNOT_RECOMPUTE"}
```

The early Step 2 arm instead emits:

```json
{"evaluationPerformed":false,"reason":"ORIGINAL_RESULT_DIGEST_MISMATCH","status":"GATE_REJECTED"}
```

The reviewed trace stops at `payload-availability`. Early Step 2 stops at `early-original-digest` without inspecting dependencies or payload availability. Diagnostic-only keeps the reviewed trace and creates a separate digest observation. The whitespace-and-escape positive control matches under ERC canonicalization and distinguishes a faulty hash of the raw transport.

## Meaning for the earlier reviews

CryptoGeekPT's issue #14 uses a **matching** original digest and a contradictory projection, combined with missing input. A digest-only probe cannot expose that contradiction. Earlier RVR projection checks and Federico's proposed digest-only gate are different predicates. Both can change what a caller sees in compound cases if given priority, but the two alternatives do not resolve the same fault. The terminal-LF implementation correction does not change this analysis. [Issue #14](https://github.com/pipavlo82/recomputable-verification-receipts/issues/14) · [Failure-precedence evidence](https://github.com/pipavlo82/recomputable-verification-receipts/pull/15).

Toshikatsu's F2 supported making original digest mismatch's existing gate disposition explicit **after** availability, with the exact reason confined to the opted-in report contract. F4 separates generic profile admission from authenticated profile-specific checks. F6 distinguishes profile support and authenticated dialect failures. The experiment preserves these distinctions for the reviewed order. The original second-reading mutation campaign remains 11/12, with a separate Draft-07 survivor control. [Second-reading open questions](https://github.com/pipavlo82/recomputable-verification-receipts/blob/fb5ca52ee622159a2377f898cd10e2feaad7ebb0/research/erc8404-second-reading/OPEN_NORMATIVE_QUESTIONS.md).

## Classification and recommendation

- **Early comparison that chooses the first-failure verdict:** semantic change. The compound-case status and reason shifts are reproducible. It changes the behavior a caller might use for retry policy and the canonical bytes of a contract that exposes those labels.
- **Optional comparison with a separate local diagnostic:** compatible with this tested report contract. It records an integrity signal without validating shape, projection, availability or support. A consumer that sees CANNOT_RECOMPUTE should treat any later original checks as unresolved. Retry policy can use the separate signal according to local policy without presenting a different normative result.
- **Text explaining the distinction:** editorial. If useful to reviewers, a possible informative sentence is: “A verifier can compare a locally supplied original result against its committed digest once ERC canonicalization succeeds. This independent diagnostic does not establish profile-specific validity or change the first-failure disposition.” This is a wording option for later agreement, not a patch.

The policy trade-off remains whether to give a known mismatch priority over unavailable input for all implementations. The present evidence establishes the differences and the limits of a digest-only check. It does not establish that a mandatory reorder is preferable. The current rule acknowledges the masking trade-off in [Misleading unavailability](https://github.com/pipavlo82/recomputable-verification-receipts/blob/004601e9f493d0b62f224872573e7276c0ded95c/research/erc8404-consolidated-normative-review/ERC8404_CANDIDATE.md#misleading-unavailability).

## Physical mutation evidence and limits

12 new Python source variants ran in each of three modes. Ten were killed by report or result changes. One was killed only by violation of the **local diagnostic** contract. One survived. Removing the duplicate late digest comparison in the experimental early-Step-2 arm changed no observations on these immutable in-memory inputs. This is consistent with the early comparison already covering canonicalizable objects that could reach that later check. It neither establishes safe removal from the reviewed order nor proves equivalence for streaming, mutable buffers, deferred reads, resource limits or other implementations. No process error or trace-only change counted as a kill. The survivor, source edits and all observed mutant differences are retained. Physical TypeScript mutations are **NOT_RUN**.

The models do not test concurrent mutation of a byte source, real transport resource ceilings or deployment retry policies. An optional diagnostic should use a bounded local snapshot and preserve both the normative report and its evaluation flag. Historical profile identities, historical evidence bytes and Draft PR #17 remain unchanged.
