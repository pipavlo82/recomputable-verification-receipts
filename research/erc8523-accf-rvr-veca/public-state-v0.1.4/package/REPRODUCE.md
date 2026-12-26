# Reproduce the public Sepolia v0.1.4 follow-up

Use CPython 3.12 and Node.js 22. The recorded run used Python 3.12.10 and Node 22.15.0. Python dependencies must be installed before the offline replay. Node is used by the archived VECA signature checker. The two Node packages are already inside the historical ZIP and are checked against its npm lock.

1. Compare the ZIP's SHA-256 to the value provided separately. On Linux or macOS use `sha256sum` or `shasum -a 256`. On Windows use `Get-FileHash -Algorithm SHA256`.
2. Extract the ZIP into an empty directory. From its root, run the commands below. The replay checks every entry of `SHA256SUMS`, verifies the historical profile, makes a temporary copy and issues no RPC requests. Python socket access and Node outbound connections are blocked for the replay process. For OS-level isolation you may also disable the network after installing dependencies.
3. A successful run exits 0 and says that nine regenerated result files match byte for byte. A manifest mismatch, missing proof, unknown code preimage, unexpected negative-control outcome or byte mismatch must stop the verification.

~~~sh
python3.12 -m venv ../accf-review-env
../accf-review-env/bin/python -m pip install -r requirements.txt
../accf-review-env/bin/python -m pip check
../accf-review-env/bin/python replay_offline.py
~~~

On Windows, use `py -3.12 -m venv ../accf-review-env` and `../accf-review-env/Scripts/python.exe` for the last three commands. Keep the virtual environment outside the extracted archive because the manifest checks the exact file set. The optimized interpreter can also be used with `python -O replay_offline.py`.

## Reading the evidence

- `data/source/` holds Gary's post, the pinned deployment inputs, source and profile identities, reference ABIs, and the original historical evidence ZIP.
- `data/rpc/` contains the captured requests, responses and errors. `data/beacon/` and `data/header-trust.json` document the separate consensus observations.
- `data/target-header.json` and `headers.py` define the caller's block pin. Supply an independently trusted header to compare this pin if your policy requires separate consensus verification.
- `data/witness/` contains the actual account and slot proofs and runtime preimages. `proofs.py` verifies the RLP leaves. `evm.py` executes with explicit coverage checks in a fresh state.
- `data/exports/`, `data/differential.json` and `data/authenticated-getters.json` separate captured getter bytes, native Solidity output, independent Python results and offline authenticated reconstruction.
- `data/worked.json`, `data/transaction-audit.json` and `data/deployment-audit.json` retain metadata, receipt/transaction trie results, typed selectors, the interaction outcomes, 16 account identities and all code hashes.
- `data/controls.json`, `data/mutants/` and `data/adjacent.json` contain materialized counterexamples and the authentic earlier-block proof. `data/veca.json` contains the five consumer decisions.
- `FAILURES.md` gives the history of failed attempts. `FOLLOW_UP_REPORT_EN.md` describes the interpretation and limits.

The online acquisition scripts are provided for inspection. `sources.py` records the original investigator's paths and requires a GitHub CLI checkout environment. It is not invoked by offline replay. No account, signing key, node credential, hosted signer, blockchain transaction or deployment is needed.
