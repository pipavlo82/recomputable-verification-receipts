# Can an external RVR profile reproduce an ACCF completeness determination?

**Yes, for the pinned ACCF v0.1.4 implementation and the 29 captured local EVM states in this experiment.** An independent Python evaluation agreed byte for byte with the Solidity return in all 29 cases, including the native Keccak receipt. Loading the captured contract code and storage into a fresh EVM also reproduced all 29 returns. VECA withheld authorization when the only available support was a verified completeness receipt. The experimental profile and evidence are ready for Gary Yang's independent review. **Production HOLD.**

## Gary's proposal and the source boundary

Gary welcomed an external verification profile. He identified the relying party's prior choice of policy, the unit's versions including its authorization revision, the timepoint and every consulted statement as inputs. His reply also explains how dynamic references, snapshot-only support and explicit negative findings affect the determination. The following upstream revision introduced per-requirement observation-age limits. Both issuance age and observation age are exercised here. The archived forum records contain the complete replies. [Gary's response](https://ethereum-magicians.org/t/erc-8523-ai-cell-completeness-framework-accf/30539/10) · [v0.1.4 follow-up](https://ethereum-magicians.org/t/erc-8523-ai-cell-completeness-framework-accf/30539/11)

| Component | Revision used |
|---|---|
| ACCF reference and fixtures | `7fbbf3b8c3dc5a8de098a656ca6474ca9b9115d4` |
| ERC-8523 filing, ethereum/ERCs PR 2237 | `4e99172f1a1684ef7383a00905e35790b57a4493` |
| ERC-8404 normative text | `9952d15e9791afe661e6e6d2510009d00e14035f` |
| RVR generic profile envelope and Core conformance checkout | `9dd36e882dd372f264b77b179130948aa5adcbde` |
| VECA claim-aware mode C | `29155372c6a16f23d1bc2091f2f3671c51e0da4c` |
| Experimental verificationProfileDigest | `16577c534edaba05fc7f8685c98b6d967e989b2f25f14423f48d80088d56f1b2` |

All 52 filed files matched the corresponding release Git blobs. The exact ERC-8523 Markdown file has SHA-256 `29114fd33b1ce13ad7fb306d207291ee3d370026abe634ad55ed14169005bdf5`. The ACCF archive contains all 169 tracked files. The package carries the selected RVR and VECA source paths, their original licences, the Forge test dependency and VECA's two integrity-checked Node dependencies. File inventories and toolchain identities are in `pins.json` and `upstream/*-files.json`. [ACCF release](https://github.com/garyyang-finchip/ai-cell-completeness/tree/7fbbf3b8c3dc5a8de098a656ca6474ca9b9115d4) · [ERC-8523 filing](https://github.com/ethereum/ERCs/pull/2237)

## What was recomputed

The upstream Foundry suite passed **137/137** across seven suites, including worked cases A, B and C, real adapter contracts with their vendored reference registries, and fuzz tests. The independent run used Solc 0.8.28, Foundry 1.7.1 and a recorded fuzz seed. The upstream Node checker passed on 22 examples, six schemas, six vector files and 16 economic cases. Regeneration produced a clean tracked diff. These counts describe different test units.

The external verifier reads ordered latest-statement records, an immutable policy, unit state and adapter observations. It independently applies statement applicability, assessors' axis masks, mixing and conflict rules, two temporal limits, both snapshot and current-support folds, and the open-requirement bitmap. It computes every consulted-row commitment and the final Solidity ABI/Keccak receipt. The exported Solidity answer is used only by the differential test. The separate receipt verifier reads the original stored RVR result and compares independently derived identities.

| Boundary | Observed result |
|---|---|
| Three axes supported by current evidence | VERIFIED. The complete reference case produced native receipt `0x7aa079cd137641ecbc30e988c698b8f4e7d46676d67d1a98d982240f1c74424b`. |
| One applicable NOT_SATISFIED with other requirements open | REFUTED. Revoking that same negative statement changed the result to UNVERIFIABLE. |
| Statement expiry, issuance age, observation age, grant expiry | Statement validity ends at equality. Issuance-age and observation-age limits still admit equality. A recorded grant expiry lapses strictly after equality. Overlapping observation limits affect only matching requirements. |
| Authorization revision | Changing recovery authority changed the revision, dependency digests, native receipt and applicability. Selecting the wrong revision was rejected. |
| Dynamic and snapshot evidence | Live support verified. Withdrawal, overdue evidence and adapter failure yielded UNVERIFIABLE. Snapshot-only support could report Satisfied while cellComplete was false. The profile also withheld a finding on a snapshot-only negative. |
| Three external registries at once | ERC-8419, ERC-8468 and ERC-8490 jointly supported a current determination in the test VM. Suspension removed support, resumption restored it, and overdue or revoked evidence withheld it. |
| Competing assessors | The same conflicting evidence yielded UNVERIFIABLE, VERIFIED or REFUTED under the three explicitly selected policies in the corpus. |
| RVR gates | A recorded UNVERIFIABLE result was REPRODUCED. Missing committed bytes yielded CANNOT_RECOMPUTE. A substituted capture under the original pin was rejected. A different, separately pinned candidate evaluated against the original receipt yielded DIVERGED. |

The 29 states yielded **9 VERIFIED, 3 REFUTED and 17 UNVERIFIABLE**. The package includes three stand-alone example receipts. It also records 44 engine controls and 11 package controls, including Unicode canonicalization, profile substitution, descriptor integrity, missing bytes and adjacent-state substitution. Repeated executions use the same scenarios. [ERC-8404 text used](https://github.com/ethereum/ERCs/blob/9952d15e9791afe661e6e6d2510009d00e14035f/ERCS/erc-8404.md)

## What anchors the state

Each case binds its capture and full exported local allocation by SHA-256. It pins the chain ID, height, timestamp, unit, policy, ACCF profile, authorization revision, registry addresses and runtime hashes. The allocation contains code and storage sufficient to execute the view in a fresh VM. A separate Solidity harness restores each allocation and calls the original registry. Substituting the adjacent lapsed allocation while retaining the live-support selection changed the native return. This is a controlled local-state experiment. The fixture curator supplies the example trust anchors. The off-chain evaluator treats registry dependency-digest reads and adapter return bytes as evidence. The restore experiment exercises the original runtime implementations of those reads.

For an independent public observation we queried historical Sepolia block **12,248,968**, hash `0x2c95d3591cf332410b0ef0363b34c9507107c81d340faa56a55ea8568fb12af5`, with EIP-1898 block selection. All four recorded unit views across Gary's three worked cases matched the published receipts and every comparable summary field. Tenderly returned all four in one pass. PublicNode had intermittent unavailable reads. The deployment was **v0.1.3**. Its evidence remains separate from the v0.1.4 lab profile. Two providers declined historical account proofs because the block was outside their proof windows. Ethereum consensus finality, authenticated historical storage, a public v0.1.4 replay and independent truth of the assessors' underlying propositions remain unverified. [Upstream Sepolia record](https://github.com/garyyang-finchip/ai-cell-completeness/blob/7fbbf3b8c3dc5a8de098a656ca6474ca9b9115d4/docs/sepolia-evidence.md)

## VECA and falsification

The unchanged VECA consumer refused direct selection of the external profile with `PROFILE_NOT_SUPPORTED`. Its consumer-level REFUTED records that policy refusal. The external completeness verdict remains VERIFIED. In the supported generic profile, the frozen RVR adapter independently verified the exact bytes of the external receipt. VECA withheld authorization with signatures for another artifact, with missing authority documents, and with no action contract. The native, correctly signed positive control authorized only its stated artifact-identity review scope. All five expectations matched. [VECA consumer source](https://github.com/trustless-ai/verifiable-execution-claim-authorization/blob/29155372c6a16f23d1bc2091f2f3671c51e0da4c/src/erc8404/engine.py)

The first physical mutation campaign caught 19 of 20 changes. Replacing the receipt's authorization revision with zero survived against a healthy witness whose revision was already zero. The follow-up used a changed-revision witness and added an allocation/runtime-binding mutation. All **21/21** final mutants produced the targeted observable discrepancy with healthy and byte-restored controls. Crashes were ineligible. Initial SURVIVED and early tooling failures are preserved in `observations/`. An initial Windows archive applied checkout line-ending conversion. The distributed source archives were rebuilt directly from Git blobs and independently checked against the filing.

## Scope for independent review

The supported claim is current completeness under the supplied ACCF policy and selected state. The historical RPC observations carry the providers' trust assumptions. The narrow consumer bridge authenticates the identity of a receipt artifact. Action-specific authority still requires its own policy and evidence. Multi-chain finality, arbitrary adapter correctness, exhaustive combinations of every policy feature and an externally operated reproduction remain open.

The deliverable is local research for review. No upstream standard, frozen Core or VECA profile was edited, and no transaction was broadcast. See `REPRODUCE.md` for the shortest stored-receipt replay, the clean Solidity run and allocation restoration.
