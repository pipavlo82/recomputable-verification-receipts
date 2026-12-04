# Experimental ACCF v0.1.5 RVR profile

- Identifier `accf-cell-completeness-experimental-v015-sepolia`
- Canonical profile SHA-256 `e2ed18c420fc40b5f6f9435924c20ceff81cf5020c4984dbeaf2d11f6e8c0490`
- Manifest file SHA-256 `aeefdab3fbd2b083310111a3192646ac255977fb784ba8062e63e478630f741a`
- ACCF reference `d602c066d6be796944bbb1d259c7ac3d474ffffc`, statement interface `0x2702b483`
- Intended use: recompute a block-pinned current completeness claim in this research package.

The manifest and schemas live in `profile/`. The verifier reads its bootstrap schema against the independently supplied hash constant and checks the caller's canonical profile digest. The bootstrap schema is an unchanged copy from the prior RVR lab. The claim, result, and profile constraints are explicitly versioned for this experiment. `profile/SPEC.md` defines the procedure and trust boundary.

| Binding | Evidence |
| --- | --- |
| Selected policy | Authenticated `policyOf` at the exact policy ID, including all WindowLimit triples and orders |
| Unit and authorization revision | Authenticated `unitOf`, manifest root, descriptor, state and control/boundary/manifest versions |
| Requirements and latest pointers | Authenticated profile masks and `latestOf` per assessor, unit, ACCF profile and requirement |
| Statements and dependencies | Exact statement IDs, ABI records, current and committed dependency digests, deadlines and observation windows |
| Dynamic evidence | References, witnessed code hashes and exact EVM adapter probe bytes from the statement registry sender |
| Timepoint and registries | Block hash, state root, block number, chain ID, timestamp, and address/codeHash tuples |
| Result | Full ten-field native value, on-chain receipt Keccak, and consulted trace |

`sepolia/authenticated.py` reconstructs the four evidence buffers from block-bound local getter execution. `profile/recompute.py` needs a caller-selected profile and previously authenticated read-set commitment. `verify_evidence.py` verifies that those two steps join at the identical evidence bytes and block anchor. The profile creates a SHA-256 RVR envelope over claim, evidence set, profile, result, outcome and reason. The native Keccak-256 is preserved inside the result. Three public standard-policy claims yield `VERIFIED`. Five yield `UNVERIFIABLE` with insufficient current support.

The v0.1.4 profile and historical receipts retain their original identities. The experimental profile has no production registration or execution authority.
