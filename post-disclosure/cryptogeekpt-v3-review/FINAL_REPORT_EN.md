# ERC-8404 CryptoGeekPT follow-up

**Local V3 candidate for owner review. ERC-8404 Draft. Production HOLD.** V3 makes the quantity grammar independent of regular-expression dialects and specifies what happens when the original result bytes are unavailable. It preserves the order of the checks already defined by V2. The disposition for the previously unspecified input is a semantic addition.

The reviewed RVR Draft PR #17 HEAD was `f68e6ffd18a6f95b88a86eeac47d8bb439e8bd19`. V2 text SHA-256 is `cc10c495bc25e763a1582f98710b121527129fb29d983c1569c0c2783acff4ba`. The full candidate patch starts from Ethereum ERCs `d2a890e9f118f2faf784d842fb9b8cc0c9645836`, whose ERC-8404 file hashes to `2a3937f28fe36ec3962183608ae7af85e03fbaeb9e011d35603a4d67780b075d`. GitHub reported `9952d15e9791afe661e6e6d2510009d00e14035f` as the last upstream change to this file. [Draft PR #17](https://github.com/pipavlo82/recomputable-verification-receipts/pull/17), [CryptoGeekPT's full review](https://github.com/pipavlo82/recomputable-verification-receipts/pull/17#issuecomment-7409978536).

## Terminal LF and field grammar

The quantity pattern `^(?:0|[1-9][0-9]*)$` permits a practical dialect-dependent reading. For the decoded value `3` followed by U+000A, Python `re.match` accepts the digit prefix and stops immediately before the final LF. ECMAScript without `m` rejects it. ECMAScript with `m` can accept a line prefix and also differs on CR, CRLF and Unicode line and paragraph separators. Python `re.fullmatch` and the independent TypeScript character-by-character ASCII check reject all in-string terminators. The proposed rule defines the accepted characters and positions across the entire decoded string. It retains `0` and all unsigned ASCII decimal integers without leading zeros, with no implied machine-integer limit.

The exact lowercase hexadecimal SHA-256 form and the receipt's 64-character rule already exclude LF. CryptoGeekPT identified his earlier digest validator as the implementation error. An LF within a decoded quantity or digest is distinct from framing whitespace after a JSON document and from a byte in a raw payload that affects its length and hash. The historical E2 resolution is preserved as implementation evidence. This addendum classifies the quantity wording as an ambiguity and proposes explicit whole-string semantics.

The new matrix matched **53/53** field controls in Python normal, repeat and optimized and TypeScript normal and repeat. It covers both escaped LF spellings, CR, CRLF, U+2028/U+2029, whitespace, non-ASCII digits, leading zeros, large values and valid JSON framing. The historical public terminal-LF replay matched its prior output in all **90/90** executions across RC2, published-v0 and #11. [PR #15 terminal-LF evidence](https://github.com/pipavlo82/recomputable-verification-receipts/blob/5dbdb0fd0798a508eb473543d812afa8d9a23a5d/research/erc8404-failure-precedence/post-disclosure/terminal-lf/EXTERNAL_FIX_VALIDATION.md).

CryptoGeekPT's latest **48/48** on V1 and V2 and his amended runner's exit 1 on 46/48 are **externally reported**. His exact new runner was unavailable for this replay. The frozen earlier experiment used a different runner and the pinned official ERC text. It records 45/45 original/original, 46/48 original/revised and 48/48 corrected/revised, including the earlier runner's exit 0 on failure. Both histories retain separate source pins.

## Normative examples

The proposed examples add a real `verificationProfileDigest`, a complete canonical six-field receipt, and field acceptance and rejection, including terminal LF. The independent Python and TypeScript encoders matched five full byte preimages and digests for the pinned published-v0 positive fixture. The manifest digest is `51f79442e96339ca45e9e6cc0c8232833efbee20e7480df00987dbc97da72948` (3,751 canonical bytes). The full receipt is 402 bytes with SHA-256 `3c44b5cd080a6f548507ecb8fc4548b6b8c8acfdbb1e26ce1fb94b51c5250a8f`. The latter identifies the example text. The receipt still has exactly six members. The entire manifest preimage and four related byte strings are supplied as hex in `NORMATIVE_EXAMPLE_BYTES.json`.

## Original-result availability

V2 lists the original canonical result among the required inputs to the recomputation procedure. Its status table defines unavailable required inputs as `CANNOT_RECOMPUTE`. Step 4 validates the original, its digest and its receipt projections, but leaves the exact disposition and insertion point for absent bytes unspecified. The V2 reduced subjects demonstrate the gap. Python raised `AttributeError` for the transport's null sentinel and `KeyError` for an omitted slot. TypeScript returned `ORIGINAL_SCHEMA_INVALID` for both. These observations describe the reduced models.

V3 proposes the check at the point of consumption in **step 4**, after step 3 dependency and PRESENT availability and after step 4 profile capability, authenticated schema and profile-constraint validation. It occurs immediately before interpreting the original. Return `CANNOT_RECOMPUTE` without evaluation if bytes are unavailable. `ORIGINAL_RESULT_UNAVAILABLE` is a diagnostic name local to this evidence. The proposal defines no required reason enum or report shape. Verifier interfaces can signal absence in their own way while distinguishing it from supplied bytes.

| Selected input state or earlier fault | Proposed first disposition |
| --- | --- |
| Original byte stream absent or unavailable and earlier checks pass | Step 4 `CANNOT_RECOMPUTE` with evaluation false |
| Supplied empty bytes, malformed JSON/UTF-8, or JSON `null` under the object result contract | Step 4 gate rejection on original shape |
| Original shape valid and canonical digest disagrees | Step 4 gate rejection on digest. Projection remains unresolved. |
| Canonical digest agrees and the outcome or reason projection contradicts the receipt | Step 4 gate rejection on projection |
| Original absent and a dependency is missing, has the wrong pin, or a committed-present payload is withheld | Step 3 `CANNOT_RECOMPUTE` at the first applicable required-input check |
| Original absent and required profile or schema dialect is unsupported | Earlier step 4 `CANNOT_RECOMPUTE` on that capability |
| Original absent and authenticated schema is malformed or applicable constraints fail | Earlier step 4 gate rejection |
| Original absent and the payload was resolved with wrong bytes, or the candidate closure is malformed | Original availability is first. Step 5 remains unresolved. |
| Original absent and receipt `resultDigest` field is missing or malformed | Step 1 receipt gate |

A supplied value with bytes `6e756c6c` is JSON `null`. A well-formed digest commitment without its original preimage gives no basis to report a digest mismatch or projection contradiction. The committed `UNAVAILABLE` evidence descriptor remains a profile-defined input. Its valid `UNVERIFIABLE` result can still be reproduced. Federico's optional diagnostic requires successfully canonicalized local bytes and leaves the normative order and execution authority boundary unchanged.

### Alternatives and minimal witnesses

The oracle specifies the complete canonical report, exact result bytes, status, diagnostic, evaluation flag and ordered trace. The Python and TypeScript subjects matched **41/41** per arm in five modes.

| Alternative compared with proposed step 4 placement | Changed canonical reports | Changed statuses | Consequence |
| --- | ---: | ---: | --- |
| Declare missing original at end of step 3 | 5 | 3 | Masks three supported-schema or constraint gates and changes two capability diagnostics |
| Gate at step 4 when the original is absent | 7 | 7 | Treats missing data as an admission failure |
| Skip original checks and evaluate from the candidate | 7 | 7 | Can report `REPRODUCED` with an unchecked contradictory receipt projection |

Minimal paired changes start from a healthy vector by omitting only its original byte stream, supplying zero bytes, or supplying the four bytes of JSON `null`. Supplying the valid original and replacing only the committed digest tests hash mismatch. Changing only the receipt outcome or reason while preserving the original and digest tests projection contradiction. Adding one missing dependency, one withheld payload, one unsupported dialect or one authenticated invalid schema to the absent-original case exercises the disputed insertion points. Restoring the original in the case with wrong resolved payload bytes reaches step 5. The named wire vectors and full expected reports are in the availability matrix and `AVAILABILITY_VECTORS.json`.

## Attribution and preservation

CryptoGeekPT retains attribution for B1/B2 and Issue #14. B3 uses Toshikatsu Oga's second-reading F6 and the public research team's pin-before-use controls. B5 is traceable to Pavlo's PR #15 reproduction harness and the consolidated controls. An earlier external source for the exact B5 comparison is unestablished. `ATTRIBUTION_CORRECTION.md` gives the source pins. [Issue #14](https://github.com/pipavlo82/recomputable-verification-receipts/issues/14).

The original **53/53** consolidated and **43/43** combined-failure controls matched the recorded artifacts byte-for-byte in all five modes. These artifacts include full reports, statuses, reasons, evaluation flags and traces. The V3 reduced model also matched all 53 supplied-original cases after removing its added, successful availability trace marker. V1, V2 and V3 contain the same ten prior report examples and the same 290-byte UNAVAILABLE result. The RVR checkout remained clean at the same 122-entry tree. The historical 18-mutation consolidated results and the combined campaign's ten canonical detections, one diagnostic-only detection and one survivor are unchanged. The two isolated-import errors are reproduced and retained.

The new physical campaigns detected **28/32** source variants by canonical report, result or field-admission output. Two trace-marker-only edits changed no canonical output, and two redundant omission guards survived. The latter add a condition already included by the null-or-missing test for this JSON transport. Both languages ran physical variants from separate files. Process failures never count as detections. Both patches reconstruct the same V3 bytes. The initial disposable patch check inherited Windows CRLF conversion. Pinning LF in the apply command corrected it, and the failure is recorded.
