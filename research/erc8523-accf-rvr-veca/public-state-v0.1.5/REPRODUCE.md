# Reproduce ACCF v0.1.5 evidence

## Sealed offline replay

Extract the ZIP to a clean directory. Install the pinned Python dependencies before disconnecting, or provide a local wheelhouse. The recorded local environment was Python 3.12.10. All generated research JSON uses LF.

```sh
sha256sum -c SHA256SUMS
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -B verify_evidence.py
python -B -O verify_evidence.py
sha256sum -c SHA256SUMS
```

The offline entry point compares exact recomputed files against the capture. It reads the sealed public RPC cache, reconstructs both tries in the 31 transaction-bearing blocks, checks headers and CREATE identities, re-executes eight native EVM calls, reconstructs their Python evaluator inputs, evaluates the 33 local records and invalid registration, and regenerates eight canonical RVR bundles byte for byte. No RPC credentials are required. The caller anchor is the header hash in `sepolia/headers.py`. A successful run verifies it only within the execution-layer trust model stated in the report.

`WINDOW_LIMIT_MATRIX.json`, `LATEST_STATEMENT_MATRIX.json`, and `lab/ADDITIONAL_MATRIX.json` contain the asserted expected facts, full ABI hashes and consulted traces. The raw byte captures are under `lab/captures`. `sepolia/data/differential.json` records the full native and Python ABI bytes and all receipt hashes at the public block. The two additional diagnostic layers are `identity-audit.json` and `authenticated-getters.json`.

## Fresh native controls and old selector

Use Linux or WSL with LF checkout. The research used Foundry 1.7.1 and Solc 0.8.28 from the upstream config. The repository setup pins forge-std to `77041d2ce690e692d6e03cc812b57d1ddaa4d505`.

```sh
git -c core.autocrlf=false clone https://github.com/garyyang-finchip/ai-cell-completeness.git accf-reference
cd accf-reference
git checkout --detach d602c066d6be796944bbb1d259c7ac3d474ffffc
bash scripts/setup.sh
forge test --fuzz-seed 0x8523
cp /path/to/evidence/lab/ExternalV015.t.sol test/ExternalV015.t.sol
forge test --match-contract ExternalV015 -vv
```

Compare the new `deployments/v015-*.json` with `lab/captures`. Their exact original result bytes are available through `python -B lab/replay.py`. For the historical selector experiment use a second checkout at the same v0.1.5 commit and apply `lab/mutations/old-zero-selector/mutation.diff`. Run the upstream full suite there with the same fuzz seed, before adding the independent test contract. Expect one named assertion failure. The exact v0.1.4 comparison uses fresh checkout `7fbbf3b8c3dc5a8de098a656ca6474ca9b9115d4`. Run the legacy named window tests and then try adding the v0.1.5 named test verbatim. Expect an ABI compile rejection for the latter, captured in `lab/run-logs`.

For the full physical lab campaign apply each of the 11 patches in a distinct disposable checkout. Run `forge test --match-contract ExternalV015 -vv` and compare the `oracle` hex strings from the 33 native captures and the invalid policy selector. The provided Windows/WSL driver automates this with `python -B lab/mutate.py <prepared-reference> <fresh-work-directory> --forge <Linux-forge-path>`. Accept only completed runs with captured output deltas. A compile failure, crash or missing capture is recorded separately. The archived mutation diffs, logs, cases and survivor are in `lab/mutations` and `MUTATION_RESULTS.json`.

## VECA consumer control

Run `python -B profile/authorization.py <unchanged-VECA-fixture-root>` against the existing VECA research runtime, with its existing locked Node.js crypto dependency installed. The observed runtime used Node 22.15.0 and the historical control borrowed from VECA `29155372c6a16f23d1bc2091f2f3671c51e0da4c`. It checks the fixture source hashes and requires no edits to VECA. `profile/authorization-results.json` includes the eight checks. This optional re-execution uses the historical VECA input installation, which is intentionally omitted from the ZIP.

## Retained negative runs

The old-selector failure, v0.1.4 ABI compile failure, initial partial archive RPC proof collection, RPC endpoint errors, and deliberately surviving Solidity mutant are retained. The first shell attempts used CRLF Windows checkouts and failed in Bash before the tests ran. Reruns used LF checkouts. An initial lab fixture read block time directly in a multi-warp Solidity test. The revised fixture reads the Foundry cheatcode timestamp when calculating observation and expiry inputs and independently asserts the two adjacent expiry results. Transport failures, compilation failures and fixture setup errors do not count as mutation kills.
