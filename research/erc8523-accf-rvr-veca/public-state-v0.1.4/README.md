# ACCF v0.1.4 public-state verification on Sepolia

**Verification scope: authenticated state relative to a pinned block header.**

**Independent light-client finality verification: NOT RUN.**

**Production HOLD.**

The replay checks the three published ACCF worked cases at Sepolia block **12257378**. It rebuilds transaction and receipt tries, verifies the account and storage proofs, checks deployed runtime code against each account’s code hash, and runs the contract calls in an offline EVM. Two consensus API hosts reported finality. The caller supplies the block-header trust anchor.

| Pin | Value |
|---|---|
| Execution block hash | `0x7722120612c41d75d633bdea522d82fc934df60d5968912d80ec93ddf3b6bf0b` |
| State root | `0x37200050f1be82b4af81bb4626eb670b727f58f6ecd62c589fe2c50ac5d76c0d` |
| Historical RVR verification profile SHA-256 | `16577c534edaba05fc7f8685c98b6d967e989b2f25f14423f48d80088d56f1b2` |
| Original public-state evidence ZIP SHA-256 | `6ec6e1602c59a527b72fa3412480a3e5d777d80e78a5dac2def07e8c7ac61e50` |

All 57 listed transactions and receipts verified. For Alpha, Beta, Child and Group, the captured Solidity return, offline EVM return and Python evaluation agreed across all 384 bytes, including the ACCF receipt hash. Alpha, Beta and Group were complete. The retired Child reproduced with completeness outcome `UNVERIFIABLE`. In the VECA control, Alpha’s positive receipt without separate signed authority yielded `authorized=false`.

[English follow-up report](package/FOLLOW_UP_REPORT_EN.md) · [Original evidence ZIP](evidence/ACCF_Sepolia_v0.1.4_Gary_followup.zip) · [ZIP checksum](evidence/ACCF_Sepolia_v0.1.4_Gary_followup.zip.sha256) · [File manifest](package/SHA256SUMS) · [Failure ledger](package/FAILURES.md)

## Reproduce the result

The `package/` directory contains the exact extracted ZIP. Install the listed Python dependencies in an environment outside that directory. With Python 3.12 and Node.js 22 available, run `python -B replay_offline.py` from `package/`. The replay verifies 642 manifested files and compares nine regenerated result files byte for byte. On Windows, a short checkout path accommodates the long names of the captured RPC requests.

[Reproduction instructions](package/REPRODUCE.md) · [Replay script](package/replay_offline.py) · [Dependency and code-hash inventory](package/data/deployment-audit.json) · [Gary Yang’s public review](https://ethereum-magicians.org/t/erc-8523-ai-cell-completeness-framework-accf/30539/15)
