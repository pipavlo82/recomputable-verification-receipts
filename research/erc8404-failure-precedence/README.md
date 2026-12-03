# ERC-8404 failure precedence research

Related to [issue #14](https://github.com/pipavlo82/recomputable-verification-receipts/issues/14). This is an isolated, AI-assisted research package. **Production HOLD.** No existing profile identity or implementation is changed; no security certification is claimed.

- [English report](FINAL_REPORT_EN.md)
- [Findings matrix](FINDINGS_MATRIX.json): C1–C3, T1–T6, R1–R6 and additional findings
- [Precedence matrix](PRECEDENCE_MATRIX.json): actual outcomes, not scores
- [BOM and newline minimal counterexamples](BOM_NEWLINE.md)
- [Reproduction commands and limits](REPRODUCE.md)
- [Historical failed attempts](HISTORY.md)
- [Public evidence ZIP](public-evidence.zip) and [SHA-256](public-evidence.zip.sha256)
- [License/privacy scope](LICENSE_SCOPE.md)

The independent inputs are in inputs/ and edge_inputs.json. The candidate is harness/candidate.py; physical mutated files are in candidate-mutants/. Public-source snapshots are in source-archives/. Their exact identities are frozen RC2 f4476754c92e0bea549474722108ec60ded1385a, published-v0 9dd36e882dd372f264b77b179130948aa5adcbde and PR11 b46c9b8d08f65fb8884074a793ac4f7ae59f9fa3.

| Scope | Observation |
| --- | --- |
| Normative precedence | Published/PR11 generic Python and TypeScript: 5/16 counterexamples; RC2: 6/16 |
| External public profiles | Judge: 16/16; other three: 4 mismatches, 2 nonapplicable cells each |
| Candidate | 16/16; three physical mutants detected, no crash counted as kill |
| BOM | Interoperability differential; specification defect not established |
| External canonicalizer newline | Locally reproduced with withheld authorized file; not run by public CI |
| Original external 45/45 and 13/13 | Private-local observations only; private source and runner not published |

A green research CI proves the committed observations reproduce, including historical disagreements. It does not certify the baselines or authorize the candidate for production. The candidate conclusion is **ITERATE**.
