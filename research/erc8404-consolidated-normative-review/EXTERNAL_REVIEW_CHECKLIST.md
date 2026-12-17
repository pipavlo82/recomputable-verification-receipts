# External review checklist

ERC-8404 remains Draft. Production HOLD. Feedback stays pending until a reviewer provides an attributable response. Passing CI and silence confer no approval.

| Item | State | Review question |
| --- | --- | --- |
| Normative correctness | `PENDING_EXTERNAL_REVIEW` | Do the prose, ordered procedure and worked examples agree, including UNAVAILABLE evidence and capability failure? |
| Failure precedence | `PENDING_EXTERNAL_REVIEW` | Is the first dispositive stage correct for combinations of dependency, payload, digest, projection and schema failures? |
| Bootstrap trust assumptions | `PENDING_EXTERNAL_REVIEW` | Can a verifier establish the independent pin before using a schema carried by the package? Are both the trusted and package-copy roles clear? |
| Canonical encoding | `PENDING_EXTERNAL_REVIEW` | Is explicit UTF-8 BOM rejection the right semantic choice? Are exact raw bytes and canonical JSON distinguished, and are #2261 rules preserved? |
| Profile/report-contract separation | `PENDING_EXTERNAL_REVIEW` | Do the ERC, committed verification profile and optional report contract each have the correct responsibilities for outcomes, reasons, schema dialects and evaluation flags? |
| Backward compatibility | `PENDING_EXTERNAL_REVIEW` | Are observable changes and migration boundaries stated clearly while preserving historical identity and replay? |
| Independent reproduction | `PENDING_EXTERNAL_REVIEW` | Does a fresh replay match the complete results or expose a discrepancy? Record the exact commit, runtime, inputs and observed bytes. |
| Remaining gaps | `PENDING_EXTERNAL_REVIEW` | Which uncovered cases affect the normative wording? Physical TypeScript mutation testing remains NOT_RUN. |
