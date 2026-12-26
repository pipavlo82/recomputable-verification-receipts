# Minimal boundary counterexamples

Normative snapshot: ethereum/ERCs@9952d15e9791afe661e6e6d2510009d00e14035f, ERCS/erc-8404.md; SHA-256 2a3937f28fe36ec3962183608ae7af85e03fbaeb9e011d35603a4d67780b075d. Exact text is normative/erc-8404.md.

## BOM: input interoperability differential, not established specification defect

Input bytes: `ef bb bf 7b 7d` (UTF-8 BOM followed by `{}`). Control: `7b 7d`.
Unchanged RVR Python byte ingress rejects the former; TypeScript byte ingress strips the BOM and emits `{}`. Both accept the control. edge_inputs.json case `bom` uses REJECT as an experimental strict-input policy; its mismatch is NOT a normative nonconformance verdict.

[ERC Canonical byte contract](https://github.com/ethereum/ERCs/blob/9952d15e9791afe661e6e6d2510009d00e14035f/ERCS/erc-8404.md#canonical-byte-contract) requires strict syntax, decoding escapes and UTF-8 canonical output, but does not expressly choose a BOM ingress policy. [RFC 8259 §8.1](https://www.rfc-editor.org/rfc/rfc8259.html#section-8.1) prohibits generators adding a BOM to network JSON but permits parsers to ignore an existing BOM. Output requirements do not uniquely settle input admission. No unilateral defect claim follows from this differential.

## Embedded terminal newline: external implementation finding

minimal_newline.json contains one PRESENT evidence member. Start with byteLength `3` and a 64-character lowercase digest. Independently replace byteLength with the JSON string `"3\n"`, or append `\n` inside the digest string. These are decoded embedded U+000A characters, not whitespace after a JSON document. The control `{}\n` after the document is legal JSON whitespace.

The preceding private-local run of external rvr_canon.py SHA-256 8d1943950a436120e3a713bbe326db2450ab4fdcc884bcac6ef40bceee089971 accepted both embedded-newline variants in normalize_evidence_set. Frozen RVR Python/TypeScript schema entry points reject both. Public CI reruns the latter boundary controls; the external observation requires an authorized copy and is NOT_EXECUTED by public CI. Use probe_external.py to test that exact file without editing it.

Normative grounds: ERC Canonical byte contract requires quantities to be **canonical unsigned decimal strings**, with its printed pattern `^(?:0|[1-9][0-9]*)$`; Identity rules require SHA-256 output encoded as **lowercase hexadecimal without a prefix**; Evidence set defines byteLength as committed byte length and digest as SHA-256 of exact payload bytes. U+000A is neither a decimal digit nor a hexadecimal digit. Receipt format separately specifies 64 lowercase hexadecimal characters for receipt digests; that receipt-specific rule is not silently substituted for evidence-member wording.

Python regex `$` may match before a final newline. Thus a pattern match alone is insufficient to establish full-string canonical form. This is an external normalization acceptance finding against the prose canonical representation, and a regex portability clarification opportunity. It does not establish an internally inconsistent specification, payload acceptance, execution authorization bypass, or that every possible downstream external validation path accepts the descriptor.
