# ERC-8281 × ERC-8404 RVR compatibility review — 2026-12-02

Verdict: VERIFIED for the narrow committed-receipt-snapshot replay; full raw-envelope interchangeability NOT ESTABLISHED. Production HOLD. No repository change.

## Source pins
- ERC-8281 merged commit: 0986f3adf0f888f07df8d5be05e8a44c5bc38558
- RVR main: 9dd36e882dd372f264b77b179130948aa5adcbde
- Historical profile upstream: 552350e0fb59d5a929f8470b6db6141ec9d244b8
- Historical profile digest: cb7cc9ab4e544a56c0272a260990152f4af4060f2977a8550ecc3e6f14e5de6a
- Historical package digest: dadc31725fa9f5a5cfb3e20c6849b4043e78d29b30bd7a016aca9184cb8588ba
- Windows, Python 3.12.10, Node 22.15.0

## Results
- Merged upstream reference verifier: 33/33 offline fixtures, repeated.
- Historical RVR gate PASS, 3/3 hash cases, 12/12 semantic failures; focused unittest PASS. Normal and -O gate output byte-identical.
- Differential harness executed all 33 fixtures in two lanes, repeated under -O. Exact raw lane rejects all six positive fixture envelopes because the historical profile requires block_hash. Explicit snapshot projection lane supplements omitted block_hash from the matching fixture receipt, never overwriting a supplied block_hash. Six VERIFIED/REPRODUCED, fourteen REFUTED/REPRODUCED, twelve gate rejections, one constants match, zero execution errors. This is not unmodified raw-envelope conformance; cases 27 and 31 were refused at the missing-block_hash gate, not their respective original upstream rejection reasons. Separate uppercase tx-hash and missing committed-snapshot controls exercise those related boundaries. Raw missing RPC receipt is not equivalent to missing committed snapshot. Missing raw status is not synthesized; gate rejects missing status.
- Live public example on Base Sepolia (84532): transaction 0xf2e1f6c085768b4e3d60463717d52bb2a338803a74a4cfd48aea5738d2595ddd; block 41658348; contract 0x0963Fd33DF80c94360F2DC22e5c09517AeE7ED5c; log position 0; block hash 0x33c95ee00e6ecc1c0a1110e11a9027d6a7368469f3d411ec7b4c345c1115706d. Public observation from Damon repository, blob 62d7ad73eb45016b97ac3f45b9ae633fa1807885, SHA256 14cca453684a18c1ef3e1c0b9a7744cfa06942660719bba373ef5fc36208bf73. RPC sepolia.base.org returns matching receipt; two alternate endpoints did not satisfy required assertions; no RPC quorum or independent consensus authentication established. The RVR envelope was reconstructed from public example and fetched receipt; not claimed to be an original ERC envelope. RVR VERIFIED/REPRODUCED, resultDigest a8e7d88b68f089d46da9974fedb4dce6db4812495166ee2933fbba7b9de8f279. The live observation is public, no new transaction submitted. No finality or caller authorization proof.
- 11/11 focused live-snapshot controls normal and -O, byte-identical logs. These are input controls, not physical code mutations.
- Historical profile and checkout remain unchanged. No push/merge/deploy or post.

## Reproduction
Recreate rvr/ at pinned commit in a fresh directory. Use the exact upstream files included here. From evidence directory: run node run_vectors.mjs from upstream/; from rvr/ run python profiles/erc8281-committed-receipt-snapshot-v0/adapter.py --check, repeat with -O, and python -m unittest profiles/erc8281-committed-receipt-snapshot-v0/test_profile.py. From evidence directory run python differential.py and python -O differential.py; python live.py (network dependent), python live-controls.py and python -O live-controls.py (offline saved snapshot). The two differential lanes deliberately distinguish raw inputs from block-hash-enriched snapshot projections. Logs and evidence are included. No external independent review claimed.

