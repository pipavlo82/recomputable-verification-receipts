# ERC-8523 ACCF × RVR × VECA

This experimental ERC-8404 profile checks whether an AI unit was cell-complete under a relying party’s selected ACCF v0.1.4 policy at a captured EVM state. It reproduces the Solidity evaluation, including its native receipt hash. VECA evaluates permission to act separately. **Production HOLD.**

[English report](package/REPORT_EN.md) · [Reproduction instructions](package/REPRODUCE.md) · [Profile specification](package/profile/SPEC.md) · [Machine-readable profile](package/profile/verification-profile.json)

## Replay from a checkout

Run from the repository root with Python 3.12. The first check uses the standard library. The full review uses the Python dependencies listed in the package and Node.js. It writes its output outside the sealed package.

```sh
cd research/erc8523-accf-rvr-veca/package
python -B verify_hashes.py
python -m pip install -r requirements.txt
python -B independent_review.py ../review-output
```

To verify a single stored receipt or restore the captured contracts in a fresh EVM, follow the [step-by-step commands](package/REPRODUCE.md).

## Results and limits

- All 137 upstream Foundry tests passed. Across 29 captured states the independent Python verifier matched the complete Solidity return byte for byte. A fresh EVM reproduced all 29 views from the captured code and storage. The outcomes were 9 VERIFIED, 3 REFUTED and 17 UNVERIFIABLE. [Differential results](package/results/differential.json)
- All five VECA controls matched. A positive completeness receipt alone supplied no execution permission. [VECA results](package/results/veca.json)
- One mutation survived the initial campaign when the witness already had revision zero. The final campaign exercised a changed revision and detected all 21 mutations. [Initial campaign](package/observations/mutations-initial.json) · [Final campaign](package/results/mutations.json)
- Public Sepolia observations concern v0.1.3. The historical account proof was unavailable at the queried block. The v0.1.4 result is scoped to the supplied local states. [Source audit](package/results/source-audit.json)

## Pinned evidence

| Artifact | SHA-256 |
|---|---|
| Canonical verification profile | `16577c534edaba05fc7f8685c98b6d967e989b2f25f14423f48d80088d56f1b2` |
| Original review ZIP | `1244c32c27260fa2dce0483b00eaafa21eef760f7578af1c1dcc389c2fc9da91` |

The `package/` directory contains the exact extracted archive, including tests, observations, 232 manifested files and the manifest itself. The ZIP is also available for reviewers who want to verify the original shipment.

[Download the evidence ZIP](evidence/ACCF_RVR_VECA_GARY_REVIEW_2026-12-02.zip) · [File manifest](package/SHA256SUMS) · [Extracted-archive verification](evidence/FINAL_VERIFICATION.json) · [Source revisions](package/pins.json)

Gary Yang proposed pinning the relying party’s policy, the consulted statements, the timepoint and dynamic reference state when recomputing completeness outside ERC-8523. The package includes his full response and the upstream sources with their original licences. [Discussion](https://ethereum-magicians.org/t/erc-8523-ai-cell-completeness-framework-accf/30539/10)
