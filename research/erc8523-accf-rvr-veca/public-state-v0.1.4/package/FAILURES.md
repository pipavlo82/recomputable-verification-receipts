# Failure ledger

The files below preserve observations from acquisition and harness development. The final offline verifier evaluates the final witness and also expects the recorded counterexamples to be detected.

| Observation | Recorded evidence and disposition |
|---|---|
| Versioned deployment path missing at pinned main | Both 404s and the actual Git blob IDs are recorded in `data/source/pins.json`. |
| Public endpoints rejected archive requests | `data/proof-probes.json`, `data/proof-collection.json` and raw JSON-RPC cache. Results include historical proof window, invalid parameter, connectivity, unavailable plan and rate-limit responses. Initial collection retained only three complete accounts. Later successful responses are in `data/witness/`. Two failure records omit provider-internal routing strings; their original-file hashes are in `data/redactions.json`. |
| py-evm tried to look up the beacon-roots system contract during post-state initialization | `data/evm-first-attempt.json` records four gaps. The read-only post-state message harness skips genesis/system deployment initialization. Any runtime access to a system contract still requires a witness. |
| Initial storage guard used the wrong keyword parameter | `data/evm-second-attempt.json` records four TypeErrors. Guard signatures were corrected. |
| Beacon reader expected an execution_payload in a Gloas beacon body | `data/beacon-first-attempt.json` records both errors. The actual bid's block hash is bound to the RLP header. |
| First selector audit omitted the ASF binding ABI | The diagnostic was `KeyError: 'suspend'`. The ASF ABI was added from the historical build and all calldata selectors replayed. |
| First extraction replay on Windows stopped at the VECA positive control | The Node preload option consumed backslashes in the absolute path to the offline network guard. A standalone Node process reproduced MODULE_NOT_FOUND. A forward-slash pathname loaded the same guard successfully. The healthy signed control is required in every complete replay. |
| First gate event query lost both refusals | The diagnostic was `ValueError: gate sequence`. Looking up only by the indexed interaction ID returned Offered, Accepted, Delivered, Receipted. The Refused event has three other indexed fields. The corrected query checks those fields and the signed accept argument. |

`data/controls.json` retains healthy, altered and restored results. The retired child's UNVERIFIABLE completeness result is part of the healthy baseline. No production or consensus-light-client verdict follows from this exercise.
