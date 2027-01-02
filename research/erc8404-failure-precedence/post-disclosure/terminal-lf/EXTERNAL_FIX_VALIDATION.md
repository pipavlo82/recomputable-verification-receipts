# External canonicalizer fix validation

**Confirmed for the supplied revision.** On the same pinned ERC text and the same revised runner, the archived CryptoGeekPT canonicalizer passed 46 of 48 cases. The corrected canonicalizer passed all 48. The two rows that changed concern a decoded line feed at the end of a PRESENT member's byteLength or digest. Both rejected values are valid JSON strings. Their contents violate the member format.

## Evidence

Post-disclosure validation by Pavlo with Codex assistance, 2026-12-03. All observations below were executed locally with Python 3.12.10. The input hashes identify the bytes used. They do not authenticate the sender. CryptoGeekPT supplied the external implementation and runner. The additional public vectors and comparison harness were independently written for this follow-up.

| Canonicalizer and runner | Normal | Fresh repeat | Python -O | Process exit on each run |
|---|---:|---:|---:|---:|
| Archived implementation, original runner | 45/45 | 45/45 | 45/45 | 0 |
| Archived implementation, revised runner | 46/48 | 46/48 | 46/48 | 0 |
| Corrected implementation, revised runner | 48/48 | 48/48 | 48/48 | 0 |

The revised runner added one valid member and two negatives. The first 45 result rows were identical across all nine executions. The archived implementation accepted both malformed field values. The corrected implementation rejected them with `BYTE_LENGTH` and `MEMBER_DIGEST`, respectively, while accepting the valid control. The two field checks now require the strict end of the decoded string. Previously the Python end anchor also matched immediately before a final LF.

The revised runner returned exit 0 even when it printed two FAIL lines. The comparison harness requires the expected per-case results, counts, reason strings, empty stderr, repeatable output and process status. Only the archived control is expected to produce these two failures. Standard output digests in external-results.json use LF normalization. Raw private transcripts are retained separately.

| Input | SHA-256 |
|---|---|
| Archived external canonicalizer | `8d1943950a436120e3a713bbe326db2450ab4fdcc884bcac6ef40bceee089971` |
| Corrected external canonicalizer | `62ab4ca8b9556eddb89fa56928431d1412904b7f422c131e405696d01737a08f` |
| Original external runner | `7a5624b85c109b9021a181e53b8666f2f03eb79e7990eb84d28dc8d7356b5255` |
| Revised external runner | `542c5ef13f236ab0f51f3ad64d935c67b57a5b4dd1711849f8e5465d8d5e21dd` |
| ERC text at ethereum/ERCs commit 9952d15e9791afe661e6e6d2510009d00e14035f | `2a3937f28fe36ec3962183608ae7af85e03fbaeb9e011d35603a4d67780b075d` |

## Independent RVR adapter controls

The public fixture uses the UTF-8 payload *hello world* (11 bytes) and includes complete claims, descriptors and payloads. The two controls differ only by an LF after the JSON document. Each produced the same six-field VERIFIED receipt within a snapshot. Four negative wire inputs encode a terminal LF in either byteLength or digest, using both JSON spellings, `\n` and `\u000a`. All failed at evidence-set schema admission with `rvr.gate.schema_invalid`. No receipt was produced for any negative.

| Frozen RVR snapshot | Commit | Profile digest | Python normal / repeat / -O | TypeScript/Bun normal / repeat |
|---|---|---|---|---|
| RC2 | f4476754c92e0bea549474722108ec60ded1385a | ac16ba13abe00d8b7fac14bf5c35ee3175de3dbd7d70a296be27a094a99ef29c | 6/6 each | 6/6 each |
| Published v0 | 9dd36e882dd372f264b77b179130948aa5adcbde | 51f79442e96339ca45e9e6cc0c8232833efbee20e7480df00987dbc97da72948 | 6/6 each | 6/6 each |
| PR #11 snapshot | b46c9b8d08f65fb8884074a793ac4f7ae59f9fa3 | 51f79442e96339ca45e9e6cc0c8232833efbee20e7480df00987dbc97da72948 | 6/6 each | 6/6 each |

Six distinct wire inputs yielded 90 executions. Positive receipts were compared field for field between Python and TypeScript within each snapshot. Adapter functions were called from disposable extracted copies. The TypeScript probe adds only test exports to a copy of the source. Snapshot ZIP hashes are checked before extraction. The vectors describe observed admission behavior for this specific field boundary. The historical PR #15 failure-precedence findings, frozen profile identities and original evidence retain their prior scope.

See [reproduction instructions](REPRODUCE.md), [external run records](external-results.json), [public vectors](vectors.json) and [adapter results](vector-results.json).
