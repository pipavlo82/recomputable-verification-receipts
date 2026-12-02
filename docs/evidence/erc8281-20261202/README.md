# ERC-8281 / ERC-8404 compatibility evidence (2026-12-02)

Evidence-only review; no changes to historical RVR profiles or the core. See [REPORT.md](REPORT.md) for findings and limitations. The original evidence archive was verified against all 26 SHA-256 entries and its ZIP CRC. The original report is retained as a record of the pre-publication run.

## Reproduce in a separate scratch directory

Copy this evidence directory (including the upstream subdirectory) to a scratch location, then run:

```sh
git clone https://github.com/pipavlo82/recomputable-verification-receipts.git rvr
git -C rvr checkout --detach 9dd36e882dd372f264b77b179130948aa5adcbde
(cd upstream && node run_vectors.mjs)
(cd rvr && python profiles/erc8281-committed-receipt-snapshot-v0/adapter.py --check)
(cd rvr && python -m unittest profiles/erc8281-committed-receipt-snapshot-v0/test_profile.py)
python differential.py
python -O differential.py
python live-controls.py
python -O live-controls.py
```

Use a POSIX-compatible shell or run each parenthesized command in its indicated directory on Windows. The live scripts use public RPC endpoints and are optional network-dependent acquisition runs. The stored snapshot controls are offline. Do not interpret gate rejections as equivalent upstream reason-code matches. The two fixture cases 27 and 31 are masked by the stricter block_hash admission requirement. The full raw-envelope verifier contract is not established.

Check SHA256SUMS.txt against the 26 original evidence files; path separators in that manifest are Windows-style. The original local archive SHA-256 is 941690ce587e6b97acaaa3f4de45c8cf4920f323d1eafb2d7d21446f2fc5b576. It is not uploaded here; its expanded evidence is provided.

## Attribution
Upstream ERC-8281 specification, verifier and fixtures: Ethereum ERCs at 0986f3adf0f888f07df8d5be05e8a44c5bc38558 (CC0). The public live observation example is from Damon Zwicker's observation-commitment-protocol repository, Git blob 62d7ad73eb45016b97ac3f45b9ae633fa1807885, reproduced with its [MIT license](LICENSE-observation.txt). Live receipt data is from public Base Sepolia RPC. Review scripts and reports are evidence of this run, not a new verification profile.

