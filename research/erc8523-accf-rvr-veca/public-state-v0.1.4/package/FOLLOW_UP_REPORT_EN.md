# ACCF v0.1.4 on Sepolia — independent public-state follow-up

Prepared for Gary Yang, 2 December 2026. Companion to RVR research PR #13.

**Result: PASS for the three published worked cases at execution block 12257378, conditional on the selected Sepolia block header. Production HOLD.** All 57 listed signed transactions and their receipts have authenticated membership. All four final unit evaluations reproduced from state proofs in a fresh local EVM. The historical Python evaluator reproduced every byte of the ABI return and every published receipt hash.

## Materials and pins

Gary’s post 15 identifies the 90-day Class 21 policy and warns that an external safety binding was used again after this run. He confirms the intended separation between completeness and permission. We used the earlier block exclusively for positive results. A real proof from its predecessor is used only as a negative control. [Author’s full review](https://ethereum-magicians.org/t/erc-8523-ai-cell-completeness-framework-accf/30539/15)

| Item | Identity |
|---|---|
| ACCF reference contract revision | `7fbbf3b8c3dc5a8de098a656ca6474ca9b9115d4` |
| ACCF deployment artifacts and observed upstream main | `932b368cdfd433c4d8a1c6ab68f0b3a756b1cf02` |
| ERC filing candidate | `4e99172f1a1684ef7383a00905e35790b57a4493` |
| RVR research PR #13 | `584cd9d90347633a18d5057018c3502dbc57b124` |
| VECA upstream observed | `29155372c6a16f23d1bc2091f2f3671c51e0da4c` |
| Historical profile SHA-256 | `16577c534edaba05fc7f8685c98b6d967e989b2f25f14423f48d80088d56f1b2` |
| Original research archive SHA-256 | `1244c32c27260fa2dce0483b00eaafa21eef760f7578af1c1dcc389c2fc9da91` |
| Transactions file SHA-256 | `2e8ec7777a4dcbc1f3d6da1be8a088609aaddf5ab4f9e92ae9349c50c6cc091d` |
| Evidence file SHA-256 | `5244b09afdf02fa684fd5c4b677f20663fb40e099cc569644775debef2634a46` |

The versioned paths quoted in the post returned HTTP 404 at the deployment commit. The two files were retrieved from `deployments/sepolia/` and checked against their Git blob IDs. All 16 contract source blobs in the historical reference subtree match the deployment revision. The complete historical review archive is included byte-for-byte. Its fixed evaluator consumes a separate public-state readset here. This follow-up does not assign that readset the identity of a historical lab fixture. [Deployment files](https://github.com/garyyang-finchip/ai-cell-completeness/tree/932b368cdfd433c4d8a1c6ab68f0b3a756b1cf02/deployments/sepolia) · [Historical research PR](https://github.com/pipavlo82/recomputable-verification-receipts/pull/13)

## Block and transaction evidence

Chain ID 11155111. Block hash `0x7722120612c41d75d633bdea522d82fc934df60d5968912d80ec93ddf3b6bf0b`. State root `0x37200050f1be82b4af81bb4626eb670b727f58f6ecd62c589fe2c50ac5d76c0d`. Timestamp 1796223504. The local verifier re-encoded all 86 execution headers, including the fork-specific fields, and checked every parent link back to block 12257293.

The 57 transactions occupy 32 blocks. We rebuilt both ordered Patricia tries from each of those complete blocks, recovered the senders from the signed transactions, and checked transaction hash, index, status, gas used and timestamp. A separate pass checked seven CREATE addresses, six value transfers and the remaining ABI selectors. Per-transaction rows, concrete senders and decoded gate events are in `data/transaction-audit.json` and `data/deployment-audit.json`. Transaction success includes two application-level refusals. The gate emitted refusal grounds 3 and 4 on the first two accept attempts, then emitted Accepted, Delivered and Receipted. Its terminal stage was 4. Its interaction receipt hash is `0x35a008e6c42a3c4b2f0659745bbabf1e7636a1675fe0d4e73fdef78032cb14fd`.

**Header trust.** Two public consensus API hosts reported beacon slot 11707492 as canonical, finalized and execution-nonoptimistic. We recomputed the SSZ root of the returned beacon header, `0x2492c33e43e02192f2b58721e1875128c7661a054fb4796b700a8293d09db73d`. The Gloas bid returned by each host names the same execution block and parent. These responses corroborate the choice of anchor. The verifier accepts the execution block hash as a caller pin. It does not perform a weak-subjectivity bootstrap, validate the beacon body and BLS signatures, or establish consensus finality independently of those sources. Agreement between RPCs plays no part in validating a state leaf.

## Worked cases and coverage

| Unit | Overall / axes | Cell complete | Flags | Open mask | Recomputed ACCF receipt hash |
|---|---|---|---:|---:|---|
| Alpha | 1 / 1,1,1 | yes | 0 | 0 | `0xc27b8e90b83a1abfb07dd0b34290e6aa4397196455c3997836dbe4d0cc8806e0` |
| Beta | 1 / 1,1,1 | yes | 0 | 0 | `0x78cd577b0853944cff6f560103c681736a4e67acb85f7cbc6771da37ef054409` |
| Child | 0 / 0,0,0 | no | 272 | 134217727 | `0xb086b252d88b91c374531af8772e3346c7f07ccba0088b072f3c0e5b0e93495a` |
| Group | 1 / 1,1,1 | yes | 0 | 0 | `0xf0fc1dcb886a88fd30ed25718be7cbb047df490efd78b0da0cb44b718ed82151` |

Case A concerns Alpha’s registration, evidence and upgrade. Case B includes derivation, succession and the retired child. Case C covers membership and the interaction of Alpha and Beta. The 384-byte comparison for each unit covers overall, axes, completeness, baseline, state acceptance, state, flags, timepoint, open mask and receipt. The retired child reproduced successfully as an evaluation. Its completeness claim has outcome **UNVERIFIABLE** under the frozen evaluator. State 5 was outside the policy’s accepted states, and flags 272 combine 256 and 16. All four units had 27 requirements. Nine additional view checks cover unit metadata, transition counts and the terminal interaction. The historical transactions were authenticated by inclusion. We did not re-execute every transaction or assert every intermediate narrated view.

**State reconstruction.** Valid EIP-1186 witnesses came from `rpc.sepolia.ethpandaops.io` and `sepolia.rpc.thirdweb.com`. Each proof was checked against the target state root, each slot against the account’s authenticated storage root, and each runtime preimage against the account’s codeHash. Requests specifying a block number had to meet the same root check as requests specifying a hash. Access lists served only to discover likely reads. A fresh py-evm Prague message executor ran the deployed runtime in static mode on the post-state trie, trapping uncovered account, code, storage and historical block-hash reads. This is a replay of these contract calls, not an Amsterdam block importer.

The witness contains **16 accounts and 600 distinct address/slot pairs**. The verified final reads consumed **599** pairs. The four main Solidity evaluations touched 188, 110, 104 and 110 slots respectively, with overlap. The Python calculation additionally required 162 distinct authenticated getter calls. Its independently rebuilt context, unit, policy and rows buffers matched the remotely observed getter exports byte for byte. Deposited policy `0x369078bca04af2337cf2872776206fa5fa16d91a9b3507b9e8c5ff00e2ffb3bc` carries mask 1048576 and limit 7776000 seconds for Class 21. Scope is the inputs and paths actually executed at this block. [Pinned deployment narrative](https://github.com/garyyang-finchip/ai-cell-completeness/blob/932b368cdfd433c4d8a1c6ab68f0b3a756b1cf02/docs/sepolia-evidence.md)

Coverage includes unit, profile and statement registries, the three adapters, both linked libraries, the example gate, KYA and its scheme registry, ASF bindings and specifications, the meditation registry and an additional runtime address. The per-address table with all 16 addresses, code hashes, storage roots, consumed/proved slot counts and providers is in `data/deployment-audit.json`. Some contracts supply code only on these paths.

## Falsification and authorization

All **12 physical input mutations** had a healthy baseline and a restored control. The target header checks detected alterations to stateRoot and blockHash. A separate check supplied the wrong root directly to the Patricia verifier. The remaining controls altered a storage node, the codeHash, runtime bytes, a consumed slot, an external registry account, the selected policy, the authorization revision, the proof’s block, or dynamic evidence. The mixed-block control first validated an actual Statement Registry proof at block 12257377. It failed against the target root. Replacing a supporting dynamic observation with a lapsed observation changed Alpha’s flags to 32, cleared completeness and changed its receipt hash. The mutated inputs and precise detection results are in `data/mutants/` and `data/controls.json`. A detected input substitution is evidence of sensitivity of the verifier to that input; these counts do not measure source-code mutation coverage.

Five controls ran the pinned VECA mode C implementation, including its signed positive control. With Alpha’s 32 public receipt-hash bytes as the artifact, the generic RVR adapter verified artifact identity. Without independently signed authority, VECA returned **UNVERIFIABLE** and `authorized=false`. Signatures for a different artifact produced **REFUTED** and `authorized=false`. Selecting the external profile directly produced `PROFILE_NOT_SUPPORTED`. VECA’s separately authorized positive fixture passed. The observed Sepolia interaction belongs to its example gate and supplies no authorization for a new action by a VECA consumer.

## Failures, reproducibility and scope

Earlier endpoint failures, proof-window and rate limits, the initial incomplete proof acquisition, and two EVM harness failures are preserved. The first consensus reader expected a pre-Gloas payload field. The corrected reader checks the Gloas bid. The first gate-event query keyed Refused by interaction ID; the deployed ABI indexes initiator, responder and slot instead. The final query binds both the signed call argument and those indexed fields. See `FAILURES.md` and the acquisition records. No historical FAIL was converted to a pass by counting an incomplete proof or a harness exception.

The accompanying replay starts in a scratch copy, checks the manifest, blocks Python sockets and regenerates the results from captured evidence. Findings apply only to v0.1.4 at this block and the specified consumer. Version 0.1.5, future state, independent consensus bootstrapping and production authorization are outside this result. **Production HOLD.**
