# Independent replay

Use an extracted copy of this evidence archive. All examples below run from its root. Put generated results in a sibling directory. The small files in `profile/` contain the experimental profile, the independent Python procedure and both schemas. `PROFILE_SHA256` contains the RVR canonical profile identity. `SHA256SUMS` uses ordinary file-byte hashes.

## 1. Verify the shipment

Use Python 3.12 with SHA-256 available in its standard library.

```sh
python -B verify_hashes.py
```

Install the test dependencies in an environment of your choice. Exact top-level versions are in `requirements.txt`. The tested versions were Python 3.12.10 and Node 22.15.0. Package installation can require a network. The recorded replay itself works offline. The VECA harness unpacks the two bundled Node archives after checking their upstream SHA-512 pins.

```sh
python -m venv ../accf-review-venv
. ../accf-review-venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows, use the new environment's `Scripts/python.exe` in place of `python`.

## 2. Verify one previously issued receipt

Supply your expected selection and profile identity separately. The examples ship the curator's selections for all 29 states. The CLI checks the recorded canonical result and evidence descriptor, validates the exact allocation and bytes and calculates the claim again. The Solidity oracle field in the capture is unused by this command.

```sh
python -B verify_receipt.py results/complete-bundle.json fixtures/lab-complete.json caller-selections.json complete 16577c534edaba05fc7f8685c98b6d967e989b2f25f14423f48d80088d56f1b2 --allocation allocations/allocation-complete.json
```

Expected output is `REPRODUCED`, exit 0. Use `negative-open` or `snapshot` in the three filenames and case argument to replay a REFUTED or UNVERIFIABLE receipt. The CLI returns 1 for GATE_REJECTED, 2 for CANNOT_RECOMPUTE and 3 for DIVERGED. The external profile's verification outcome is a separate field in the receipt.

## 3. Run the offline review

```sh
python -B independent_review.py ../gary-accf-replay
```

This runs the 29-way differential check, the engine/package controls and the source audit in normal, repeat and optimized Python modes. It also runs the native VECA controls, the physical mutation campaign and the unchanged generic RVR Python conformance gate. It compares regenerated result files with the stored bytes. Inspect `../gary-accf-replay/review.json`, stdout and stderr. For a shorter first pass append `--skip-mutations`.

```sh
python -B replay.py --case native-three
python -B controls.py
python -B package_controls.py
python -B audit_sources.py
python -B veca_controls.py ../gary-veca-runtime --out ../gary-veca.json
python -B mutations.py --out ../gary-mutations.json
```

`observations/mutations-initial.json` preserves the first campaign. The final campaign has 21 physical mutations. `--initial` selects the first-round witness choices in the current harness.

## 4. Regenerate the evidence on Linux and restore contract state

Use Foundry 1.7.1 (commit `4072e48705af9d93e3c0f6e29e93b5e9a40caed8`) with Solc `0.8.28+commit.7893614a` installed in Foundry's compiler cache. The local runner used the Linux binaries identified in `observations/compiler-forge-hashes.out`. Forge Std v1.9.7, revision `77041d2ce690e692d6e03cc812b57d1ddaa4d505`, is bundled. Both scripts take a new, currently absent destination directory. Set a separate log directory so the evidence tree stays byte-identical.

```sh
export ACCF_LOG_DIR="$PWD/../gary-forge-logs"
python -B clean_solidity.py ../gary-fresh-accf --forge forge
python -B state_replay.py ../gary-fresh-state --forge forge
```

The first command extracts exact Git blobs, runs the unmodified 137-test suite, adds the laboratory export harness, regenerates the 29 captures and checks both their exact bytes and normalized allocations. The second starts from a different fresh tree and runs the state-restore test without the exporting contract's setup. It loads account code and storage from each supplied allocation, sets chain ID, block and time, reads the registry and compares the whole return. A separate substitution test must see a different return. Both use Foundry's in-process EVM. Under Windows the scripts can use WSL Ubuntu with a Linux Forge path supplied via `--forge`.

The independent Node reference tests use the artifacts produced by the Solidity build. In the disposable `../gary-fresh-accf/tools` directory run:

```sh
npm ci --ignore-scripts
node accf.mjs check
node accf.mjs examples
node accf.mjs vectors
node accf.mjs check
```

## 5. Read the evidence

- `REPORT_EN.md` states the findings and trust assumptions.
- `pins.json` and `upstream/*-files.json` identify the sources, filing blobs and toolchain. The project licences travel in the corresponding source archives.
- `results/differential.json` contains expected classifications, native receipt hashes, flag/open masks and byte agreement. Three accompanying bundles carry complete RVR result projections.
- `results/controls.json`, `results/package-controls.json`, `results/veca.json` and `results/mutations.json` give the individual observed outcomes.
- `observations/` contains commands, return codes, stdout/stderr, the original survivor and public historical RPC exchanges. `results/source-audit.json` distinguishes a successful match from an unavailable provider response.
- `upstream/forum-10.json` contains Gary's full answer. The acquisition and fixture-provisioning scripts are included for inspection. The offline replay consumes the sealed pins, selections and expected outputs directly.

Verify the externally supplied hash of the ZIP independently of its internal manifest. A matching shipment conserves the evidence and its assumptions. It cannot authenticate public chain state or grant permission to act.
