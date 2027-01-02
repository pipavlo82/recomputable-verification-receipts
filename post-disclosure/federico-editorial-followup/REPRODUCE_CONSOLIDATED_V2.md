# Reproduce the consolidated evidence

Use LF source files, Python 3.12.10 and Bun 1.3.14. The candidate campaign is offline and has no third-party Python or TypeScript package dependencies. The following commands use Bash and start at the evidence root.

```bash
set -eu
sha256sum -c SHA256SUMS
python -B controls/verify_examples.py
scratch=$(mktemp -d)
python -B controls/replay.py "$scratch/replayed-results.json"
cmp controls/RESULTS.json "$scratch/replayed-results.json"
```

Run the consolidated replay with the documented `python -B` command. It imports the sibling module `controls/fixtures.py` using the script directory on `sys.path`. Python isolated mode (`python -I`) removes that import path, so `python -I` is unsupported for this replay and fails with `ModuleNotFoundError: No module named 'fixtures'`. The historical second-reading commands below use a separate entry point.

The replay checks its saved inputs and independently specified expected reports before either subject runs. It compares complete UTF-8 report and canonical-result bytes and the ordered trace. It runs Python normal/repeat/-O and TypeScript normal/repeat. A healthy run gives 53/53 in each mode. The independently written expected-value source is `controls/fixtures.py`. Neither subject constructs expectations. `controls/make_findings.py` regenerates the review matrix.

18 isolated Python source variants are recreated from the exact replacements in `controls/replay.py`. The complete observed differences and source hashes are in `controls/RESULTS.json`. A mutation is KILLED only when its process emits well-formed results and changes a report or canonical-result byte string. Trace-only differences do not count, and crashes or unrelated errors are ERROR. This campaign has no survivors or errors. TypeScript physical mutation testing was not run. The historical 11/12 second-reading result and its separate Draft-07 follow-up are different evidence.

## Apply the local normative diff

```bash
package=$(pwd)
git -c core.autocrlf=false clone --filter=blob:none --single-branch --branch master \
  https://github.com/ethereum/ERCs.git "$scratch/ercs"
git -C "$scratch/ercs" config core.autocrlf false
git -C "$scratch/ercs" switch --detach d2a890e9f118f2faf784d842fb9b8cc0c9645836
sha256sum "$scratch/ercs/ERCS/erc-8404.md"
git -C "$scratch/ercs" apply --check "$package/PROPOSED_ERC8404.diff"
git -C "$scratch/ercs" apply "$package/PROPOSED_ERC8404.diff"
git -C "$scratch/ercs" diff --check
cmp ERC8404_CANDIDATE.md "$scratch/ercs/ERCS/erc-8404.md"
```

The base file digest is `2a3937f28fe36ec3962183608ae7af85e03fbaeb9e011d35603a4d67780b075d`. The only Git difference is `ERCS/erc-8404.md`, with status Draft.

## Replay the published second reading

```bash
git -c core.autocrlf=false clone --branch research/erc8404-second-reading \
  https://github.com/pipavlo82/recomputable-verification-receipts.git "$scratch/rvr"
git -C "$scratch/rvr" switch --detach fb5ca52ee622159a2377f898cd10e2feaad7ebb0
(
  cd "$scratch/rvr"
  python -I -B research/erc8404-second-reading/verify_public.py
  python -I -B research/erc8404-second-reading/verify_public.py
  python -I -B -O research/erc8404-second-reading/verify_public.py
  git diff --exit-code
)
```

The result checks the public report pins, reduced vectors, native witnesses and the separate survivor control. Original reader scripts and archives are outside this public procedure. The CryptoGeekPT implementation/runner are also outside it. The 90 public adapter runs have a separate [PR #15 reproduction guide](https://github.com/pipavlo82/recomputable-verification-receipts/blob/5dbdb0fd0798a508eb473543d812afa8d9a23a5d/research/erc8404-failure-precedence/post-disclosure/terminal-lf/REPRODUCE.md).

## TSUNAGI

Use the repository at `f9db90e4a3f4efc9e39fc738571e975d689441ed` and keep the exact Git blob bytes when exporting the corpus files. On Windows set `core.autocrlf=false` in the clone before checking out or expanding a sparse checkout. From the repository root:

```bash
python -B tools/erc8404/erc8404_corpus.py --check
python -B tools/erc8404/rvr_reader.py --selftest
python -B tools/erc8404/erc8404_counterfactuals.py
```

The corpus SHA-256 is `6eb9fb3e1d0b9411a7a353214096a77cea36c47366cb4aef0a3de582874d8db7`. These commands cover canonicalization and refusal only. The native adapter board rows and their hashes can be inspected on the [published board](https://github.com/ogasurfproject-jpg/horizon-shield/blob/f9db90e4a3f4efc9e39fc738571e975d689441ed/ops/tsunagi/board.json).
