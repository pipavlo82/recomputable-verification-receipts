# ACCF v0.1.5 independent research

**APPROVE_SCOPED. Production HOLD.** This package reviews ERC-8523's pinned v0.1.5 reference and the Sepolia replay at block 12257600. It adds the distinct `accf-cell-completeness-experimental-v015-sepolia` profile alongside the historical v0.1.4 evidence.

- Current Foundry suite **139/139**. Restoring the old age selector within the v0.1.5 ABI yields **138/139**. Gary Yang's new ordering regression alone fails.
- The latest accepted statement per assessor and requirement is selected before checking eligibility. A later 30-day statement can leave a requirement Undetermined under a 90-day minimum. This agrees with the examined ERC-8523 Draft and Zealynx's observation.
- The pinned Sepolia replay matched all eight full ABI results and receipt hashes. Verification is relative to the pinned execution header. **Independent consensus finality NOT_ESTABLISHED.**
- **10/11** physical Solidity mutations were detected. The preserved survivor removes a redundant guard on an unsigned duration comparison. It changes gas measurements, outside the output guarantee.
- ACCF completeness and a `VERIFIED` RVR receipt do not grant execution authorization.

[Full report](FINAL_REPORT_EN.md) · [Compatibility](COMPATIBILITY_IMPACT.md) · [Profile](ACCF_V015_PROFILE.md) · [Attribution](ATTRIBUTION.md) · [Window controls](WINDOW_LIMIT_MATRIX.json) · [Latest-statement controls](LATEST_STATEMENT_MATRIX.json) · [Mutation results](MUTATION_RESULTS.json)

The original [evidence archive](ACCF_V015_INDEPENDENT_VERIFICATION_20261203.zip) is byte-identical to the sealed local package. Its SHA-256 is `e024a6913514b765a3f47cb393801e2f847de22101f283a40fb982c2864bd896`. [EVIDENCE_SHA256SUMS](EVIDENCE_SHA256SUMS) lists its 649 manifested payloads. [SHA256SUMS](SHA256SUMS) covers the GitHub distribution files. [REPRODUCE.md](REPRODUCE.md) gives offline, native, and mutation instructions. The single-command archive checker can run after installing the research dependencies.

```sh
sha256sum -c SHA256SUMS
python -m pip install -r requirements.txt
python -B replay_publication.py
```

The historical [v0.1.4 package](../public-state-v0.1.4/) and [Gary Yang's corroboration](../public-state-v0.1.4/AUTHOR_CORROBORATION_20261203.md) retain their existing bytes and identities.
