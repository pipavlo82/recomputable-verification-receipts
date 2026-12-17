# Federico precedence review follow-up

Additive evidence for Draft PR #17 and [Federico's independent review (@babyblueviper1)](https://github.com/pipavlo82/recomputable-verification-receipts/pull/17#issuecomment-7395653288) of `004601e9f493d0b62f224872573e7276c0ded95c`. ERC-8404 remains Draft. Production HOLD.

The [decision](ERC8404_PRECEDENCE_DECISION.md) recommends retaining availability-first precedence. An independent digest comparison can be useful as an optional local diagnostic. Making it decisive changes the normative first failure on combined inputs.

| Compared with reviewed order | Changed canonical reports | Changed statuses |
| --- | ---: | ---: |
| Early gate in Step 1 | 17 | 12 |
| Early gate in Step 2 | 12 | 10 |
| Optional local diagnostics | 0 | 0 |

The reviewed, both early-gate, and diagnostic-only arms each match 43/43 controls in Python normal, repeat, and `-O`, and TypeScript normal and repeat. Ten physical Python variants were detected by canonical output, one by the separate diagnostic, and one survived. The [mutation record](MUTATION_RESULTS.json) retains the survivor and all source edits. Physical TypeScript mutation testing is NOT_RUN.

[Reproduce the follow-up](REPRODUCE.md) · [Complete result matrix](COMBINED_FAILURE_MATRIX.json) · [43 wire controls](VECTORS.json).

[Evidence ZIP](ERC8404_PRECEDENCE_DECISION_20261203.zip) is the original verified archive, SHA-256 `427202e47f7f992b784e20de5547f8dedc459172c66ac5b3f9fb46114cf47de4`. Its interior manifest is unchanged. It contains the unsent reply draft among the original evidence files. This publication directory contains the requested replay material and a separate [manifest](SHA256SUMS) that covers the ZIP and the files exposed alongside it.

The normative candidate and proposed diff at the reviewed head are byte-identical in this follow-up. The existing PR workflows run on the new head. The new precedence replay is run separately from a clean clone using the commands above.
