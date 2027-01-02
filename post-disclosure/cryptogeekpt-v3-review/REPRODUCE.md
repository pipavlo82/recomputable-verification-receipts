# Reproduce the ERC-8404 CryptoGeekPT follow-up

Use Python 3.12.10, Bun 1.3.14 and Git. Extract the ZIP to an empty directory. The new tests, mutation campaign and patch application run offline. The ordinary Python invocation uses the package directory to load its sibling modules.

```sh
sha256sum -c SHA256SUMS
python -B replay.py
sha256sum -c SHA256SUMS
```

The replay checks all source hashes and regenerates ten artifacts in a temporary directory. Expect 53 field controls and five full canonical byte strings per mode. Expect 41 availability cases for each of four arms in all five modes, and comparisons across 53 supplied-original V2 inputs. The physical campaign runs 32 distinct source variants in both runtime families across their applicable modes, with 28 detected by canonical or field output, two trace-only and two equivalent survivors. The models check the tested report envelopes and input scope. They are reduced execution models.

`TERMINAL_LF_MATRIX.json` records exact JSON wire spellings and distinguishes framing whitespace from characters inside the string. `ORIGINAL_RESULT_AVAILABILITY_MATRIX.json` records complete reports and expected traces, including outcomes under the other arms. `AVAILABILITY_VECTORS.json` contains complete transport values. An omitted `original_hex` member and a sentinel JSON null in that slot model absent raw bytes. The hex string `6e756c6c` transports an actual supplied JSON null. `NORMATIVE_EXAMPLE_BYTES.json` contains full identity preimages. `MUTATION_RESULTS.json` preserves patches, complete canonical changes and diagnostic-only traces.

## Replay historical evidence from exact Git snapshots

Bring clean RVR checkouts of PR #17 at `f68e6ffd18a6f95b88a86eeac47d8bb439e8bd19` and PR #15 at `5dbdb0fd0798a508eb473543d812afa8d9a23a5d`, with `core.autocrlf=false` at checkout. Bring the original consolidated ZIP SHA-256 `582a53c0e98145a8c3cc4ff7875073e26d64381dad83daf9b1facee037ea46e2`. Use the manifest and byte comparisons in the historical verifier.

```sh
python -B history_replay.py /path/to/pr17 /path/to/pr15 \
  /path/to/ERC8404_CONSOLIDATED_REVIEW_20261203.zip \
  ERC8404_CANDIDATE_V3.md /path/to/temporary/results
```

Compare the regenerated `HISTORICAL_REPLAY.json` observations to the sealed record. The verifier checks 19, 14 and 10 historical manifest entries in the three RVR directories and 19, 13 and 9 members inside their ZIPs. It runs the consolidated and combined-failure controls with their original commands, and the 90 historical adapter executions. It preserves both expected `-I` import failures. Error transcript formatting can differ between Python builds, and the verifier additionally checks error text, exit status, missing outputs and byte-identical successful artifacts. The old runner's official-text results are frozen in `frozen/historical-external-results.json`. The latest 48/48 is externally reported.

## Apply V3 from either exact preimage

The replay applies both patches with `git -c core.autocrlf=false apply --check --whitespace=error` and compares each resulting ERC file byte for byte to `ERC8404_CANDIDATE_V3.md`. The expected V2 and upstream frozen text bytes are in `frozen/` and their hashes are recorded in `REVISION_PINS.json`. Work on a disposable copy, with the selected preimage installed as `ERCS/erc-8404.md`.

The separate historical second-reading evidence archive remains in its original location. Only its verified SHA-256 and count appear in the new package.
