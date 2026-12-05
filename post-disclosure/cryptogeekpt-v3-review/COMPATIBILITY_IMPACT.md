# Compatibility impact of the local ERC-8404 V3 candidate

| Change | Classification | Observable effect |
| --- | --- | --- |
| Replace the quantity regex with a complete ASCII string grammar | Normative clarification of a dialect ambiguity | Correct full-string validators preserve their accepted domain. Validators that admitted a prefix before LF or other line terminators must reject the affected strings when claiming conformance to this text. |
| Terminal-LF rejection for digest fields | Illustrative coverage of the existing exact field format | No digest encoding change. The example covers an existing field requirement and an externally acknowledged implementation error. |
| A profile digest and complete six-field receipt in Test Cases | Editorial coverage | Pins canonical bytes of an existing fixture. Receipt membership and serialization stay the same. |
| Original byte stream unavailable at step 4 | Semantic addition for an unspecified input | Explicit `CANNOT_RECOMPUTE` with no evaluation after earlier profile and schema checks. Earlier implementations may throw, gate, return a different local diagnostic, or proceed using the candidate. |
| Invalid, empty or null original bytes | Clarification of presence versus supplied value | Existing original validation still applies. Provided JSON `null` cannot satisfy the object result contract even when its canonical hash is committed. |
| Attribution for B3 and B5 | Additive source correction | Historical findings and evidence bytes are retained. |

Step 3 availability, capability before original validation, original shape/digest/projection order, and step 5 candidate closure stay in V2 order. The rule for an absent original adds a comparison against candidate closure. It leaves earlier contradictions or unavailable dependencies to their existing checks. Detailed reason strings, traces and report serialization in this evidence are a local contract.

The candidate preserves the UTF-8 BOM rule, trusted bootstrap pin, schema dialect boundary, V2 diagnostic and execution authority boundary. Frozen profiles retain their bytes and semantics. Any implementation changing a frozen profile's procedure must respect that profile's identity and migration boundaries.
