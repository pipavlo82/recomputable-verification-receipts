# ERC-8281 vector 34 · Same observation, different transaction

The receipt in [vector 34](https://github.com/ethereum/ERCs/blob/ef6cf0419ca318d3ad217e88ae19b9d8ffe168c7/assets/erc-8281/test-vectors.json#L1284-L1324)
contains the expected observation digest. It names a different transaction.
The merged verifier rejects it. Keeping direct delivery fixed and changing
only the returned `transactionHash` to the requested hash makes it pass.

This replay covers [ethereum/ERCs#2402](https://github.com/ethereum/ERCs/pull/2402)
and the existing RVR committed receipt snapshot profile. The original envelope
and the derived RVR control have different inputs. Only the control reaches
the profile's transaction comparison.

## What the endpoint returns

IDs 01, 31 and 34 use the same observation bytes and envelope. IDs 31 and 34
also carry the same receipt fixture. The [runner](https://github.com/ethereum/ERCs/blob/ef6cf0419ca318d3ad217e88ae19b9d8ffe168c7/assets/erc-8281/run_vectors.mjs#L30-L36)
normally looks up the receipt by hash. ID 34 sets `fixtures.provider_mode`
to `return_fixture`, so the verifier sees the returned receipt directly.

| ID | Response under the published runner | Reference result |
| --- | --- | --- |
| 01 | Receipt for the requested transaction | Valid |
| 31 | No receipt at that hash | `receipt_not_found` |
| 34 | Receipt for another transaction | `receipt_tx_hash_mismatch` |

The suite passed **34/34** at [`ef6cf04`](https://github.com/ethereum/ERCs/commit/ef6cf0419ca318d3ad217e88ae19b9d8ffe168c7).
Keeping that runner and those vectors fixed, the [parent verifier](https://github.com/ethereum/ERCs/blob/899c3000c277870836e9985f36102da250c09cb4/assets/erc-8281/verify.mjs)
passed **33/34**. It accepted ID 34.

One case checks constants. For the other 33, [the probe](probe.mjs)
repeats the merged verifier under three lookup conventions. All 33 verdicts
agree in each run. The published convention matches all 27 expected rejection
reasons. Indexed lookup throughout changes the reason for 34. Direct delivery
throughout changes it for 31. These diagnostics depend on the provider
fixture. [Extraction step 1](https://github.com/ethereum/ERCs/blob/ef6cf0419ca318d3ad217e88ae19b9d8ffe168c7/ERCS/erc-8281.md?plain=1#L135)
requires rejection in both cases.

## What RVR can reproduce

**Original inputs.** All three envelopes omit `block_hash`. The
[snapshot profile](../../../profiles/erc8281-committed-receipt-snapshot-v0/SPEC.md?plain=1#L92-L97)
requires that field, so it rejects them at admission with
`rvr.gate.schema_invalid`. No semantic evaluation runs and no RVR receipt
is issued for these raw envelopes.

The [earlier comparison](https://github.com/pipavlo82/recomputable-verification-receipts/blob/a82762c5b96c4a807743c1680d1d88f91bfa52d5/docs/evidence/erc8281-20261202/differential.py#L14-L17)
would fill in a missing block hash only for a matching transaction. That
condition fails for 34. The [profile itself](https://github.com/pipavlo82/recomputable-verification-receipts/blob/a82762c5b96c4a807743c1680d1d88f91bfa52d5/profiles/erc8281-committed-receipt-snapshot-v0/adapter.py#L586-L596)
already compared transaction hashes when given a complete claim and snapshot.

**Derived control.** For 01 and 34, the replay adds only the block hash
already recorded in the profile's [base example](../../../profiles/erc8281-committed-receipt-snapshot-v0/vectors.json#L11-L26).
The claim is identical in both runs. Each snapshot uses the corresponding
returned receipt, retaining its transaction hash and log index. ID 31 has no
returned receipt to convert.

| Derived from | [Profile check 6](../../../profiles/erc8281-committed-receipt-snapshot-v0/SPEC.md?plain=1#L178-L184) | Outcome | Replay against own receipt | Against the other receipt |
| --- | --- | --- | --- | --- |
| 01 | Transaction hash matches | `VERIFIED` | `REPRODUCED` | `DIVERGED` |
| 34 | Transaction hash differs | `REFUTED` | `REPRODUCED` | `DIVERGED` |

The two [receipts](results.json) share their claim and profile digests.
Their evidence and result digests differ. For the control derived from 34,
`REPRODUCED` means the same evidence yielded the same refutation,
`rvr.erc8281.v0.transaction_hash_mismatch`.

## Reproduce the report

From the RVR repository root, run either command with Python 3.12 and Node.js
22.15.0. No third-party packages are required.

```sh
# Fetch the four pinned upstream files through GitHub CLI.
python -I -B docs/evidence/erc8281-vector34-20261219/replay.py --github

# Or use an offline Ethereum ERCs Git clone containing the merge and its parent.
python -I -B docs/evidence/erc8281-vector34-20261219/replay.py --ercs /path/to/ERCs
```

[The replay](replay.py) checks upstream file hashes, runs the two verifier
versions in a temporary directory, checks the public profile package and
compares the regenerated report byte for byte with [results.json](results.json).
The [RVR baseline](https://github.com/pipavlo82/recomputable-verification-receipts/tree/0c3bdc274c3463a8757bbca8bcc192ccc10d1f67/profiles/erc8281-committed-receipt-snapshot-v0)
retains its historical specification pins.

This is a separate follow-up to [RVR #12](https://github.com/pipavlo82/recomputable-verification-receipts/pull/12).
[CryptoGeekPT's text-only analysis](https://github.com/ethereum/ERCs/pull/2402#issuecomment-7858141141)
and the expected results were known before this implementation replay.
The fixtures provide no evidence of live chain inclusion, endpoint accuracy
or finality.
