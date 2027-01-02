# ERC-8523 ACCF v0.1.5 independent verification

**APPROVE_SCOPED. Production HOLD.** The pinned v0.1.5 reference and the examined ERC-8523 Draft agree on observation-window selection and latest-statement semantics. The public-state replay covers both published policies for all four units at one Sepolia block. The experimental RVR profile has its own identity and this finding gives no permission to execute.

## Publication scope

**Independent consensus finality NOT_ESTABLISHED.** The Sepolia findings apply to state and execution relative to the pinned execution header.

The physical Solidity campaign detected **10/11** mutants. The survivor removes only the `windowDuration != 0` guard. If the bound is positive, the old and new predicates are identical. With a zero bound, the unsigned duration comparison is false under either expression. Statement issuance rejects an inverted observation window and these stored timestamps have no later write path in the pinned contract. The two variants may consume different gas. This review covers the evaluated ABI/receipt values at the supplied gas, without claiming gas equivalence. The survivor's diff, log and all comparison records are in the original evidence ZIP.

The new experimental RVR profile is scoped to ACCF v0.1.5 and has a distinct identity. The archived v0.1.4 profile, results and author corroboration remain in their original locations. ACCF completeness and a `VERIFIED` RVR receipt carry no execution authorization.

This page adds the public scope statement to the original report. The archived copy, manifest and ZIP bytes are unchanged.

## Versions and prior work

| Item | Verified pin |
| --- | --- |
| Initial reference v0.1.5 | `1703cee8b1b89459b0acc0f0c96ac53946d94922` |
| Author's regression | `a4b5911b49240cc50d5c5a4fc4ffcbef0d3f2397` |
| Reference main and Zealynx's corrected review pin | `d602c066d6be796944bbb1d259c7ac3d474ffffc` |
| ERCs #2237 v0.1.5 filing | `5679a54662757be3d93c274506586de0dc626989` |
| ERCs #2237 live head, open Draft proposal | `bff77233161e43a8d1f5ac1142decd02f2abefdb` |
| RVR #13 historical v0.1.4 public-state evidence | `801173b51ce64ffec846b5e4ff4e5e1bedd76271` |
| RVR #13 author-confirmation follow-up and live head | `3be44f6a1ba3a155a469c02298a579b7f2718bfb` |

The two ERC filing revisions after `5679a54` add reference mappings for ERC-8434, ERC-8454 and ERC-8525. The WindowLimit and latest-statement language is identical. Source file SHA-256 is `0a1e8aa7d4a6b5d93644e0375761b079871adb0423617506d480449b87dd3f75` at the filing and `77212e7673722fcb47c61dc53646ba87e4543778b5f6bf6b0a3730c01944f2fa` at the examined head. The checked filing [workflow succeeded](https://github.com/ethereum/ERCs/actions/runs/47129165785). The reference repository exposed zero hosted status checks or check-runs for `d602c06`. The 139-test result below came from a local run. [ERCs #2237](https://github.com/ethereum/ERCs/pull/2237), [reference revisions](https://github.com/garyyang-finchip/ai-cell-completeness/compare/1703cee...d602c06).

RVR #13 remains open. The exact-head historical RVR workflow passed. The historical v0.1.4 profile canonical SHA-256 is `16577c534edaba05fc7f8685c98b6d967e989b2f25f14423f48d80088d56f1b2`. Local context came from the ERC-8523 topic and both workspaces below. The prior package pins were rehashed. The original public-state experiment was carried forward as historical evidence. [Prior RVR #13](https://github.com/pipavlo82/recomputable-verification-receipts/pull/13), [historical RVR workflow](https://github.com/pipavlo82/recomputable-verification-receipts/actions/runs/47209170281).

| Historical local workspace | Archive SHA-256 |
| --- | --- |
| `D:/PAVLO HQ/Workspaces/erc8523-accf-rvr-veca-lab-20261202` | `1244c32c27260fa2dce0483b00eaafa21eef760f7578af1c1dcc389c2fc9da91` |
| `D:/PAVLO HQ/Workspaces/erc8523-sepolia-v014-followup` | `6ec6e1602c59a527b72fa3412480a3e5d777d80e78a5dac2def07e8c7ac61e50` |

## WindowLimit

ERC-8523 §9.1 chooses the smallest positive `maxAge` and the largest `minDuration` among limits applicable to the same requirement. Zero means an absent bound. Registration rejects an entry with both fields zero. Once applied, an observation ending exactly at the maximum age and lasting exactly the minimum duration qualifies. One second outside either bound yields Undetermined for that assessor and requirement and sets `WINDOW` (bit 13, 8192, §9.4). Policy-wide statement age, based on issuance time, is separate.

The v0.1.5 full suite passed **139/139**. A physical replacement with the v0.1.4 age selection expression, using the v0.1.5 ABI and tests unchanged, passed **138/139**. The sole failure was the assertion in `test_policy_takes_the_smallest_maximum_age_in_either_order_of_the_limits`. The guard already exists at `1703cee` and is unchanged through `d602c06`. Gary's test adds regression coverage for an already-present fix. A direct transplant of the regression to the actual v0.1.4 contracts fails to compile because their WindowLimit takes two fields and their interface lacks `FLAG_WINDOW`. The two native v0.1.4 window tests passed independently in an isolated checkout. [Gary's findings and test rationale](https://ethereum-magicians.org/t/erc-8523-ai-cell-completeness-framework-accf/30539/20), [Zealynx's correction](https://ethereum-magicians.org/t/erc-8523-ai-cell-completeness-framework-accf/30539/21).

The new matrix contains **20 ABI cases and one rejected registration**. Six permutations combine a 30-day age/60-day duration, a duration-only 90-day limit, and an age-only 60-day limit. Each permutation exercises equality at both thresholds, age one second too high and duration one second too short. All six agree on the projected decision in each boundary category. They have distinct registered policy IDs and native receipts. Additional controls exercise age zero at 150 days and duration zero with an observation of length zero. Both runtimes agreed on every ABI byte, including the receipt.

## Latest statement

ERC-8523 §8.2 sets the latest pointer for every requirement covered by each accepted statement from that assessor. §9.2 step 1 selects the pointer before eligibility checks. Under a 90-day minimum for Class 21, a later 30-day statement from the same assessor consequently yields Undetermined and `WINDOW`. The previous 90-day statement remains recorded. Replacing only the Class 21 row with it at the *later* timepoint in the independent evaluator yields a hypothetical complete result. That experiment isolates the effect of selecting latest qualifying instead of latest.

The matrix also verifies 30-day → 90-day recovery, a second assessor filling the open requirement under per-requirement mixing, retention of the Class 22 pointer, explicit `supersedes`, same-clock updates ordered by registry acceptance, revocation of the latest, and its exclusive validity deadline. At expiry both `STALE` and `WINDOW` may be present. A flag from one assessor can remain in the aggregate even when a second assessor supplies support. This is a specified recency constraint and creates an availability trade-off for consumers that want earlier eligible statements. [Zealynx's explanation](https://ethereum-magicians.org/t/erc-8523-ai-cell-completeness-framework-accf/30539/21).

Overall **33/33** local Python evaluations matched complete Solidity ABI outputs, including nine latest-statement cases and four dynamic-evidence or revision controls. The physical Solidity laboratory campaign detected **10/11** mutations by ABI output or the rejection selector, with zero compile/runtime failures in the scored campaign. The survivor removes a redundant nonzero guard from an unsigned duration comparison. Zero remains impossible to undershoot on this path, and all outputs matched. The first-statement and same-clock mutations change pointer handling. The hypothetical latest-qualifying fallback is separate from those physical mutations.

## Sepolia replay

Chain ID **11155111**, block **12257600**, block hash `0x61018a01d80dfc4715ca2e87dcd7824af8e17681f0599a13e4a4986582c6d561`, state root `0xa1231000f8405f4361f95f781702f7640aee64144a5472e9089986fb61a36782`, timepoint **1796226504**. The standard policy `0xa2e4cc3ed9974a1f02a661659f9cb5a79a51a341c63a30653d0f62c77e453115` sets Class 21's maximum observation age to 90 days with no minimum duration. The sustained policy `0x598035539f1d9373092ba784912bf5ac2f5b6c12a7b03cbc0fea611c0d88b679` sets a 30-day maximum age and 90-day minimum duration on Class 21. Both triples were decoded independently from authenticated getters. [Deployment narrative](https://github.com/garyyang-finchip/ai-cell-completeness/blob/d602c066d6be796944bbb1d259c7ac3d474ffffc/docs/sepolia-evidence.md).

Verified **58/58 signed transactions and receipts** in **31 transaction-bearing blocks**, rebuilt both tries for those blocks, and checked **65 linked execution headers** ending at the pin. Seven CREATE addresses match recovered sender and signed nonce. Authenticated **16 account/code witnesses and 598 consumed storage slots** against the specified state root. The statement interface XOR and deployed ERC-165 getter agree on `0x2702b483`. Exact addresses, code hashes, calls, return bytes and native receipt hashes are in `sepolia/data/identity-audit.json`, `transaction-audit.json` and `differential.json`, under the same evidence directory.

| Unit | Standard complete / flags / open | Sustained complete / flags / open |
| --- | --- | --- |
| Alpha | yes / 0 / 0 | no / 8192 / 1048576 |
| Beta | yes / 0 / 0 | no / 8192 / 1048576 |
| Child | no / 272 / 134217727 | no / 8464 / 134217727 |
| Group | yes / 0 / 0 | no / 8192 / 1048576 |

All eight raw ABI returns and native Keccak-256 receipt hashes matched across pinned public calls, local EVM execution from Merkle witnesses, and an independent Python evaluator supplied by **163 authenticated getter calls**. The offline getter replay reproduced every exported input byte. Two public endpoints returned Alpha standard and PublicNode declined that archive call without a token. Seven other calls agreed across all three. The initial proof collection also hit rate limits and archive limits. Its partial record is preserved, and archive providers supplied the completed witness.

The execution header hash is a caller pin corroborated by three public RPC endpoints. The replay validates membership and execution relative to that hash. It does not run a consensus client, attest production correctness, or rebuild all deployed bytecode from source. The tests do not validate the underlying assertion truth, private evidence availability, every adapter or unrelated gate execution path.

## Authorization boundary

The unchanged VECA consumer passed **8/8** controls. Its existing signed positive fixture authorized only within its own test scope. Direct selection of the new ACCF RVR profile was rejected as unsupported. A supported generic byte-identity profile returned RVR `VERIFIED` for the authenticated native Alpha receipt bytes and for the six-field ACCF RVR receipt bytes. Neither artifact authorized when signatures belonged to another artifact, signed authorities were absent, or the action contract was absent. The test changes the input evidence only and does not install ACCF into VECA.

The result covers this experimental profile, local controls, and one pinned Sepolia deployment. A consumer wanting a latest-qualifying procedure needs a separately specified semantics and identity. The evidence is local for owner review.
