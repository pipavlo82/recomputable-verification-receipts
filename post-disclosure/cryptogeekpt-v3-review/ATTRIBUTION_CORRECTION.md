# Additive attribution correction for ERC-8404

The frozen `NORMATIVE_FINDINGS_MATRIX.json` at Draft PR #17 HEAD `f68e6ffd18a6f95b88a86eeac47d8bb439e8bd19` remains unchanged. Apply the following attributions when interpreting B1 through B5.

| Row | Verified attribution and scope |
| --- | --- |
| B1 and B2 | CryptoGeekPT (Tiago Pinto). Issue #14 isolates missing required dependency and withheld `PRESENT` payload, each combined with a contradictory original projection and a matching original result digest. |
| B3 | Toshikatsu Oga's second-reading F6 supplies the distinction between unsupported profile and authenticated unsupported dialect, including a changed schema artifact without repinning. Wrong dependency bytes before interpreting a purported dialect and wrong dependency bytes before original projection are research controls. Issue #14 covers missing inputs and withheld payloads. |
| B5 | Pavlo's independent PR #15 harness contains `payload-mismatch` and `outcome+payload-mismatch`. The consolidated control `projection-before-resolved-payload-mismatch` restates the step 4/step 5 comparison. An earlier external reviewer origin for the exact B5 pair is **NOT_ESTABLISHED**. |

The source trails are [CryptoGeekPT's issue and scope correction](https://github.com/pipavlo82/recomputable-verification-receipts/issues/14), [second-reading F6](https://github.com/pipavlo82/recomputable-verification-receipts/blob/fb5ca52ee622159a2377f898cd10e2feaad7ebb0/research/erc8404-second-reading/FINDINGS_MATRIX.json), [PR #15 original combined control](https://github.com/pipavlo82/recomputable-verification-receipts/blob/331bb2aa55bd175f76e2d4c448a6013bc596c7c8/research/erc8404-failure-precedence/harness/generic_worker_v2.py), and [consolidated control](https://github.com/pipavlo82/recomputable-verification-receipts/blob/004601e9f493d0b62f224872573e7276c0ded95c/research/erc8404-consolidated-normative-review/controls/fixtures.py).

The whole-string quantity recommendation and absent-original question come from CryptoGeekPT's new review. CryptoGeekPT also identified his original digest-LF behavior as an implementation error. Federico's earlier input concerns optional digest diagnostics on a supplied original after canonicalization. [CryptoGeekPT review](https://github.com/pipavlo82/recomputable-verification-receipts/pull/17#issuecomment-7409978536), [Federico follow-up](https://github.com/pipavlo82/recomputable-verification-receipts/pull/17#issuecomment-7397014422).
