# Reproduce the local ERC-8404 V4 candidate

Use Python 3.12.10, Bun 1.3.14, and Git. Extract the ZIP into an empty directory. All V4 controls and patch checks run offline with Python and Bun standard tooling. The Python subjects and replay import sibling modules. Run the documented commands with `-B`. Python `-I` removes the local script path and is unsupported for these commands.

From the package directory:

```sh
python -B verify.py
python -B verify.py --replay
```

The first command verifies exact inventory and every manifest digest. The second rechecks those hashes, applies both patches to their pinned preimages, reruns the five clean controls and 38 physical variants in scratch directories, and compares the regenerated evidence byte for byte. It also checks the new text examples and the pinned 290-byte profile result. Expect 109/109 in each execution mode, 34 output detections, two trace-only differences, two equivalent survivors and zero execution errors. After the replay, the package remains byte-identical.

To inspect separately generated artifacts, use a directory outside the extracted package:

```sh
python -B render_candidate.py ../v4-candidate-check
python -B replay.py --out ../v4-replay-results
```

`vectors.py` defines the fixed wire inputs and independent expected output. The hand-written case assertions determine the expected final stage, disposition, scope, flag and fixed result preimage. `VECTORS.json` contains the full synthetic wire inputs. A missing `originalHex` slot or the slot value JSON `null` means the input transport provided no bytes. `""` represents a supplied zero-byte file. The string `"6e756c6c"` represents supplied JSON `null` bytes. `COMBINED_FAILURE_MATRIX.json` stores the complete canonical report and result hex and trace. The subjects are reduced models using one synthetic profile, role bindings, and limited schema keywords. The report reason fields, trace names and lab evaluation failure are illustrative. `MUTATION_RESULTS.json` includes the actual source replacements, executable classifications and changed observations. Byte-different canonical outputs count as output detections. Trace-only differences, equivalent survivors and process errors have separate classifications.

## Historical evidence

`history/HISTORICAL_REPLAY.json` and `history/HISTORICAL_V3_REPLAY.txt` contain new local observations of the frozen controls. The preserved `pins/INITIAL_ORACLE_TRACE_MISMATCH.json` records the original Toshikatsu follow-up error and unscored tally. To recheck the seven archives and published Git preservation, bring the original local ZIPs and a clean RVR checkout at PR #17 HEAD `c4f0b46784817496f29ce9a6c45f0177a5b50b1c`, with `core.autocrlf=false`. Record into a temporary destination:

```sh
python -B preserve.py /path/to/original/zips /path/to/rvr-checkout ../preservation.json
```

The clean V3 checkout supplies the V2 and V3 public ZIPs in `post-disclosure/`. The other archives are identified by name and SHA-256 in `PRESERVATION.json`. To rerun public V3, use `python -B post-disclosure/cryptogeekpt-v3-review/verify_publication.py` from that checkout. The original V3 bundle documents the separate history replay through V1/V2 plus PR #15. Supply the clean V2 and PR #15 checkouts and the already-pinned V1 consolidated archive to its `history_replay.py`. Expected historical `-I` failures are retained as prior negative observations. The old packages and their manifests are checked read-only. The bundled copies of upstream and V3 text serve as exact patch preimages.
