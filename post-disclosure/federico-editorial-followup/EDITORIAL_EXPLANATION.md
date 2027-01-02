# ERC-8404 Federico editorial follow-up

Local review revision against PR #17 at `7f683c2639d3d2a56a1fe6b9cbac0364c125a6b2`. ERC-8404 remains Draft. Production HOLD.

## Editor's changes

1. The consolidated reproduction guide now explains that `controls/replay.py` imports its sibling `fixtures.py` from the script directory. The supported command is `python -B`. Python isolated mode `-I` excludes that directory from the import path. The separate historical second-reading entry point retains its own instructions.
2. Security Considerations now records that a verifier can compare the digest of a locally supplied original result after successful ERC canonicalization, as a separate local diagnostic. The ordered procedure continues to determine the first-failure disposition. `CANNOT_RECOMPUTE` gives no assurance that later checks ran or passed and conveys no authorization to execute.

Both changes are additive prose. The candidate V2 differs from the original by one paragraph in Security Considerations. It adds no gate, check, report field, reason, or authorization rule. The reproduction-guide revision adds one paragraph. `EDITORIAL_FOLLOWUP.diff` is the exact textual comparison with the two files in PR #17. The full patch `PROPOSED_ERC8404_V2.diff` applies to the pinned upstream ERC source and reconstructs `ERC8404_CANDIDATE_V2.md` byte for byte. Both patches were applied and verified in disposable directories. The original candidate, original diff, archives and manifests retain their identities.

## Verified reproduction

| Local operation | Observation |
| --- | --- |
| Consolidated replay with `python -B`, V1 and V2 | Exit 0, with byte-identical saved output `4c39143b63dedfab7754623b85f500042612527536e1c6d3f8fd80af460f4557`. Each variant reproduced 53/53 controls per mode and the 18 original physical Python mutation outcomes. |
| Consolidated replay with `python -I -B` | Exit 1 before replay, `ModuleNotFoundError: No module named 'fixtures'`. No output report was created. |
| Original and revised normative examples | The ten complete canonical reports and the 290-byte canonical result match. |
| Federico combined-failure replay with `python -B` | Exit 0 and byte-identical vector inventory, full matrix, and mutation record. All 43 controls matched per arm and per runtime mode. |
| Federico combined-failure replay with `python -I -B` | Exit 1 before replay, `ModuleNotFoundError: No module named 'oracle'`. No evidence outputs were created. |

The combined-failure fixtures, output bytes, flags, traces and mutation outcomes remain as published. The comparison records 17 reports and 12 statuses changed under the early Step 1 gate, 12 reports and 10 statuses under early Step 2, and zero under optional local diagnostics. The 12-variant Python record retains 10 canonical-output detections, one diagnostic-only detection, and one survivor. Physical TypeScript mutations remain NOT_RUN. Both isolated-mode failures are preserved with exact standard error in `REPRODUCTION_RESULTS.json`. These are import failures, separate from the semantic and mutation campaigns.

Federico's independent fresh-clone results on Python 3.12.3 and Bun 1.3.14 are **externally reported**. This follow-up independently reproduced the relevant behavior on Python 3.12.10 and Bun 1.3.14. The PR shows his review and resolution of the ordering question as conversation comments. No formal GitHub approval was observed. [Original external run](https://github.com/pipavlo82/recomputable-verification-receipts/pull/17#issuecomment-7395653288) · [Follow-up comment](https://github.com/pipavlo82/recomputable-verification-receipts/pull/17#issuecomment-7397014422).
