# ERC-8404 ordered recomputation for SHA256_EQUALS

This draft implements the ordered procedure in [ERC-8404 at 1325d22d](https://github.com/ethereum/ERCs/blob/1325d22d77de61030c2a4b7fe26a7b74c286486a/ERCS/erc-8404.md#L402-L468).
The adapters run offline. They keep the six receipt fields and use a distinct verification profile. The published v0 implementation and its receipts keep their original semantics.

| Binding | Value |
| --- | --- |
| Procedure revision | `1325d22d77de61030c2a4b7fe26a7b74c286486a` |
| SHA-256 of ERCS/erc-8404.md | `a6f18d2dbbb54d6f6e66d3c4d4d28e820c35459e6b47edf8d9c0eee70322ce1f` |
| Profile | `rvr-sha256-equals-erc8404-1325d22d-1` |
| New canonical profile digest | `5851d0dc41a18c5d6c570f79b5f95bdcfc7632883d65378a38fbac81a529fea1` |
| Historical profile digest | `51f79442e96339ca45e9e6cc0c8232833efbee20e7480df00987dbc97da72948` |
| Report name and version | `rvr.ordered.observation` version `1` |
| Report definition SHA-256 | `4ab71003386571e9cdc5b1cdf2e9010f7fc63b5f6df68c4e6478643e3a5be05d` |

## Run locally

Use the directory containing this README. The gate was tested with Python 3.12.10 and Bun 1.3.14. Both implementations use their standard libraries. No install, web access, private inputs or external services are needed.

```sh
python -I -B -S check.py
python -I -B -S adapter.py --check
bun adapter.ts --check
```

The first command runs both implementations. The other two commands run three smoke checks each. From the repository root, `python -m unittest discover -s tests -p "test_*.py"` also runs the two-runtime gate through the normal repository test suite.

To check the historical profile and the full pinned ERC text as well, use the following commands from this directory. The download is optional. The gate verifies its SHA-256 before reading the examples. You can instead pass a local copy of the same file.

```sh
curl -fLsS https://raw.githubusercontent.com/ethereum/ERCs/1325d22d77de61030c2a4b7fe26a7b74c286486a/ERCS/erc-8404.md -o erc-8404-1325d22d.md
python -I -B -S check.py --legacy --reference erc-8404-1325d22d.md
```

Use `--records path.json` to create a machine-readable record at a new path. The command refuses to overwrite an existing file. The historical checks authenticate the pinned files in the sibling v0 directory and its original specification before execution.

The fixture expectations are public. For an independent derivation, pin the revision and commit your own predictions before inspecting the expected reports. Please record whether you had already seen those expectations.

## Issue and check an example

```sh
python -I -B -S adapter.py --package package --issue examples/alpha.candidate.json
bun adapter.ts --verify examples/alpha.json --package package
python -I -B -S adapter.py --verify examples/missing.json --package package
bun adapter.ts --package package --verify examples/late.json
```

Both adapters implement both operations. Pass `-` for a byte stream on standard input. Successful commands write the exact canonical JSON bytes without a final LF. Preserve bytes in transit. An exit code of zero on `--verify` means the run produced an observation. Inspect the tagged arm to determine the decision. Incomplete framing or a failed runner has no completed observation. An issuance failure produces no receipt.

The `--issue` input is a candidate only. The output wraps a fresh six-field receipt, the candidate and base64 of the exact result. It is directly usable as `--verify` input in either language. It does not sign or authorize anything. Existing receipts must stay under their committed profile. The CLI has no switch for caller-selected trust pins, policy overrides or injected evaluator results.

For verification, the object contains `receipt` or `receiptBase64`, a `candidate` and optionally `originalBase64` and `deliveryBase64`. To test invalid receipt JSON send its original octets via `receiptBase64`. Missing original bytes, an empty sequence, malformed JSON and the four bytes spelling `null` are distinct. The outer JSON framing must itself be valid. Candidate payloads use an array of `{id, base64}` entries or a unique-key `payloadsBase64` map. Use the array for multiplicity controls.

## Verify the result

| Example | First terminal decision | Meaning |
| --- | --- | --- |
| `alpha.json` | Step 10, REPRODUCED | Supplied result validated. Four identities match. |
| `missing.json` | Step 3, CANNOT_RECOMPUTE | Missing payload wins. Evaluation did not run. |
| `late.json` | Step 9, GATE_REJECTED | With bytes restored, the candidate reproduced the committed digest but contradicted a receipt projection. Evaluation ran. No result is attached. |

`observation` contains the invocation flag, validation scope and exactly one arm. A report associates exact candidate bytes only with REPRODUCED and DIVERGED. UNVERIFIABLE is a possible semantic outcome. A local EVALUATION_FAILED has no semantic outcome. A scope label cannot prove that a sender possessed or delivered any bytes.

For report comparison, `comparison.py` and `comparison.ts` expose `compare(left, right, leftBasis, rightBasis)`. All arguments are original byte sequences. The caller authenticates each basis separately. A basis binds `contextDigest`, `contract`, `version`, `definitionSha256` and `options`. The only option is `wire`, with `canonical` as the default and `json` permitting alternate JSON whitespace and spellings. The comparator rejects invalid or unequal bases before touching reports. It validates the fields and compares the original report bytes. It never authenticates the caller or executes an application action.

## Coverage and limits

The decision suite contains 185 named tests and 720 combinations, covering 886 distinct input packages across 905 executions per implementation. The suite checks the nine combined failures, the three original availability reports, all sixteen paired-control decisions, the three UNAVAILABLE cases, and additional gate, evaluation, policy, comparison and serialization cases. See [the exact examples](https://github.com/ethereum/ERCs/blob/1325d22d77de61030c2a4b7fe26a7b74c286486a/ERCS/erc-8404.md#L708-L765). Each example is instantiated as concrete input. The test driver maps the richer observations back to the illustrative fields. It also checks exact independent expected bytes, the actual invocation counter, dependency reads and cross-runtime issuance.

The [hidden-state control](https://github.com/ethereum/ERCs/blob/1325d22d77de61030c2a4b7fe26a7b74c286486a/ERCS/erc-8404.md#L486) reuses the value from v0. All three requests keep the receipt, supplied original result and evidence bytes fixed.

| Case | Change from `base` | Decision | Evaluator calls |
| --- | --- | --- | --- |
| `base` | None. The payload is `alpha`. | `REPRODUCED`, `VERIFIED` | 1 |
| `hidden` | Supply SHA-256 of `beta` as an uncommitted `expectedDigestOverride` in `candidate.context`. | Step 5, `GATE_REJECTED`, `CLOSURE_INVALID` | 0 |
| `hidden-declared` | Change only `candidate.claim.expectedDigest` to that same value. | `DIVERGED`, `REFUTED`, `rvr.v0.digest_mismatch` | 1 |

The last row demonstrates why that value matters. Both evaluations observe SHA-256 of `alpha`. Both adapters reject the extra `context` field before evaluation. The original generic context case remains as `hidden-unbound`. These controls exercise the test harness and leave the pinned profile package unchanged.

- The profile adopts the v0 data shapes and the stable reason labels for this proposition. Its own committed specification, schema roots, procedure and identity are distinct.
- The only installed profile is the one above. The adapters pin the generic bootstrap schema independently of the supplied package. Required files are read relative to an explicit root, cached and authenticated before interpretation. Use an immutable local package during a run.
- The local validator covers the authenticated closed subset of JSON Schema 2020-12 with local definitions, static roots and no aliases. The registry checks all applicable resources. This is a bounded implementation. It does not implement arbitrary network resolution, additional schema vocabularies, remote profiles or wallet policy.
- Delivery, snapshots and alternative schema capabilities use separate synthetic, explicitly admitted test profiles in `tests/`. Only the test driver supplies those pins. The delivery fixture is an authenticated test assertion with a fixed digest and predefined statement. It establishes no real-world delivery. No test option is consumed by the normal CLI.
- Python and TypeScript implement separate decision paths with shared fixtures and expectations. Agreement is local interoperability evidence. External replication by another author remains outstanding.

Use [the historical adapters](../rvr-v0/README.md) for historical data. Keep external Lean replay profiles and other profiles under their own commitments. Changing a committed procedure requires a separate profile digest.
