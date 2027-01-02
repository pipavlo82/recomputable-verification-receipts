# ERC-8404 V5 public conformance corpus

Corpus identifier `erc8404-rvr-v5-public-1`. This is a versioned public input corpus for the local V5 review candidate and future independent nightly adapters. The 331 questions consist of 134 independently specified earlier synthetic graph controls, 38 new URI graph controls, 117 independently specified URI component controls and 42 strict RFC 3986 `5.4 examples. The separate 18 report negatives exercise the semantic contract.

| Artifact | Contract |
| --- | --- |
| `INPUTS.json` | Question array. A question has a unique `name`, a `kind` of `graph` or `uri`, and the subject-shaped `input`. This is the only data a reviewer implementation needs to receive. |
| `EXPECTED.json` | Evaluator-side expectations keyed by question name. These were derived from the checked-in oracles and the RFC examples. |
| `NEGATIVE_REPORTS.json` | Inputs for the report-shape checker. |
| `adapter.py` | Example questions-only bridge to the two lab models. It emits named answers. |
| `score.py` | Standalone scoring over a named answer set, with explicit semantic and named-lab tiers. |
| `PUBLIC_REPLAY.json` | Exact answer ledger for 14 combinations of runtime mode and diagnostic selection. |

The semantic tier compares a graph answer's normalized V5 report and exact canonical result hex, or `null` for absence. A URI answer contains the direct component observation, normalized key, refusal class or resolved reference. The named-lab tier also compares checkpoint and reason using the specified diagnostic selection. An independent adapter can support just the semantic tier. Missing, duplicate and extra case names are treated as inventory errors by the runner. A process failure does not imply a semantic report.

For an independent nightly integration, pin the exact publication commit and the two corpus input/expectation SHA-256 values. Pass only the questions to the implementation. Capture its implementation commit, adapter version, runtime, and declared tier separately. Future TSUNAGI integration can use the input-only and answer-file convention with a dedicated corpus and scorer mapping. The existing canonical-JSON board remains a separate lane. [TSUNAGI adapter conventions](https://github.com/ogasurfproject-jpg/horizon-shield/blob/5236d809b520b8d9c13b5f08102943591db68278/tools/tsunagi/README.md).

```sh
python -B adapter.py INPUTS.json answers.json --language python
python -B score.py EXPECTED.json answers.json --tier semantic
```

The independently specified graph controls are authored by Pavlo Tvardovskyi with Codex assistance, derived from the public frozen V4 seed. The RFC reference pairs are derived from the pinned RFC Editor text. The grader and the example adapters are public local-review tooling. Cross-implementation review remains open. [RFC 3986 `5.4](https://www.rfc-editor.org/rfc/rfc3986.html#section-5.4).
