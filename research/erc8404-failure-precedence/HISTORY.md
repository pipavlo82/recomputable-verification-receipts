# Preserved history and publication boundary

The immutable private archive has SHA-256 cc0e6f64d5a5ea82b8d15e487d7a22ee057f38e5234ad14170b2715e3e58eb15. It is not distributed here.

Initial failures were harness defects, never counted as implementation findings or mutation kills:
- RC2 Python was initially called with seven arguments instead of six: 16 runtime errors.
- The first RC2 TypeScript harness used a nonexistent dependencies property: two runtime errors. Final probe uses dependencyEntries.
- The first external-profile reason probe used an out-of-namespace reason; final probes select an allowed contradictory reason.
- First clean replay omitted rust_probe.rs; packaging was corrected in a new replay directory.

Original source, original reports, all failed runs and the private ZIP remain unchanged. This is a newly curated publication, not a replacement of historical evidence. Public observations are exported final research results. No private author source, runner, notes, attachment or private archive is included.

Publication CI attempt [46993977203](https://github.com/pipavlo82/recomputable-verification-receipts/actions/runs/46993977203), commit 331bb2aa55bd175f76e2d4c448a6013bc596c7c8, stopped during setup: Python 3.12.10 was unavailable for ubuntu-latest (Ubuntu 26.04). No research tests ran there. The workflow now explicitly uses Ubuntu 24.04 with the same Python version; test inputs and implementation were not changed.
