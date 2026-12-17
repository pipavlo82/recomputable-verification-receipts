# Normative test cases for ERC-8404

The following proposed examples can be inserted into ERC-8404. All canonical byte strings exclude any terminal line feed.

### Verification Profile identity and complete receipt

The [published-v0 Verification Profile manifest](https://github.com/pipavlo82/recomputable-verification-receipts/blob/9dd36e882dd372f264b77b179130948aa5adcbde/conformance/rvr-v0/verification-profile.json) produces 3751 canonical UTF-8 bytes. Their SHA-256, used as `verificationProfileDigest`, is `51f79442e96339ca45e9e6cc0c8232833efbee20e7480df00987dbc97da72948`. This example uses the `verificationCases.reproduced` inputs in the [same snapshot](https://github.com/pipavlo82/recomputable-verification-receipts/blob/9dd36e882dd372f264b77b179130948aa5adcbde/conformance/rvr-v0/vectors.json), with evidence payload `alpha`.

The complete canonical six-member receipt is:

```json
{"claimDigest":"f78fe1440441acfecc29e43d807e3a3d4751fab83bb9df56cfbcfa787dcc7ebf","evidenceSetDigest":"595eb30c62c3a51abf017be75389eca0d3851b8cbe04ffc5535eb216127658db","outcome":"VERIFIED","reasonCode":"rvr.v0.digest_match","resultDigest":"d666e5fd313adff2c87c80b6789c217dd127d47d1b0902cc79107b82de9ddb46","verificationProfileDigest":"51f79442e96339ca45e9e6cc0c8232833efbee20e7480df00987dbc97da72948"}
```

The receipt text is 402 bytes and its SHA-256 is `3c44b5cd080a6f548507ecb8fc4548b6b8c8acfdbb1e26ce1fb94b51c5250a8f`. This checksum identifies the example bytes only.

### Quantity and digest field admission

The JSON samples show entire values. Escapes inside the quotes represent decoded string characters. The examples check field format. An admitted byte length or digest must still match its payload.

| JSON value | Field | Field format |
| --- | --- | --- |
| `"0"`, `"3"`, `"10"` | `byteLength` | Accept |
| `3`, `"03"`, `"+3"`, `" 3"` | `byteLength` | Reject |
| `"3\n"`, `"3\u000a"` | `byteLength` | Reject |
| `"3\r"`, `"3\r\n"`, `"3\u2028"`, `"3\u2029"` | `byteLength` | Reject |
| `"8ed3f6ad685b959ead7022518e1af76cd816f8e8ec7ccdda1ed4018e8f2223f8\n"` | `digest` | Reject |

A line feed after the closing JSON quote is JSON framing whitespace. It is outside the decoded string and is not emitted in canonical bytes.

### Original-result availability example

Assume earlier checks succeeded and the original canonical result bytes are unavailable. Evaluation does not run. This is one complete report under the illustrative local contract:

```json
{"evaluationPerformed":false,"reason":"ORIGINAL_RESULT_UNAVAILABLE","status":"CANNOT_RECOMPUTE"}
```

If the earlier checks instead fail because a required dependency or committed-present payload is unavailable, step 3 determines the disposition. If the supplied original bytes are the JSON text `null`, an object-shaped canonical-result contract rejects the original at step 4.

## Canonical byte pins

| Preimage | Length in bytes | SHA-256 |
| --- | ---: | --- |
| `canonicalResult` | 330 | `d666e5fd313adff2c87c80b6789c217dd127d47d1b0902cc79107b82de9ddb46` |
| `claim` | 178 | `f78fe1440441acfecc29e43d807e3a3d4751fab83bb9df56cfbcfa787dcc7ebf` |
| `evidenceSet` | 212 | `595eb30c62c3a51abf017be75389eca0d3851b8cbe04ffc5535eb216127658db` |
| `receipt` | 402 | `3c44b5cd080a6f548507ecb8fc4548b6b8c8acfdbb1e26ce1fb94b51c5250a8f` |
| `verificationProfile` | 3751 | `51f79442e96339ca45e9e6cc0c8232833efbee20e7480df00987dbc97da72948` |

`NORMATIVE_EXAMPLE_BYTES.json` carries complete hex preimages for all five entries. The profile preimage includes its complete public manifest. Separate Python and TypeScript implementations confirmed every byte and SHA-256.
