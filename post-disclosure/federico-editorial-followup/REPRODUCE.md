# Reproduce the Federico editorial follow-up

Use Bash, Python 3.12.10 and Bun 1.3.14. Run from this follow-up package. The checkout and output directories below are temporary.

```bash
set -eu
sha256sum --strict -c SHA256SUMS
review=$(pwd)
tmp=$(mktemp -d)
head=7f683c2639d3d2a56a1fe6b9cbac0364c125a6b2
original=research/erc8404-consolidated-normative-review
combined=post-disclosure/federico-precedence-review
git -c core.autocrlf=false clone https://github.com/pipavlo82/recomputable-verification-receipts.git "$tmp/rvr"
git -C "$tmp/rvr" switch --detach "$head"
(
  cd "$tmp/rvr/$original"
  sha256sum --strict -c SHA256SUMS
  python -B controls/verify_examples.py
  python -B controls/replay.py "$tmp/original-results.json"
  cmp controls/RESULTS.json "$tmp/original-results.json"
)
```

The supported consolidated replay command is `python -B controls/replay.py <output.json>`. The script imports its sibling `controls/fixtures.py` using the script directory on `sys.path`. Python isolated mode `-I` removes that path and is unsupported for this replay.

```bash
(
  cd "$tmp/rvr/$original"
  set +e
  python -I -B controls/replay.py "$tmp/isolated-original.json" >"$tmp/isolated-original.stdout" 2>"$tmp/isolated-original.stderr"
  code=$?
  set -e
  test "$code" -eq 1
  grep -F "ModuleNotFoundError: No module named 'fixtures'" "$tmp/isolated-original.stderr"
  test ! -e "$tmp/isolated-original.json"
)
```

The earlier combined-failure replay also uses `python -B`. Its isolated-mode probe fails one import earlier on the sibling module `oracle`. The public first- and second-reading evidence retain their own entry-point instructions.

```bash
(
  cd "$tmp/rvr/$combined"
  sha256sum --strict -c SHA256SUMS
  python -B controls/replay.py --out "$tmp/combined-results"
  for f in VECTORS.json COMBINED_FAILURE_MATRIX.json MUTATION_RESULTS.json; do
    cmp "$f" "$tmp/combined-results/$f"
  done
)
git -C "$tmp/rvr" diff --exit-code
```

Expect 43/43 controls for each arm and runtime, with byte-identical vectors, report matrix and physical mutation record. The experimental survivor and the diagnostic-only mutation detection remain recorded as before.

## Verify the revised text in a disposable copy

This checks the two newly proposed text files. The historic manifest applies to the frozen checkout above. It is not a manifest for the overlay below.

```bash
cp -R "$tmp/rvr/$original" "$tmp/revised"
cp ERC8404_CANDIDATE_V2.md "$tmp/revised/ERC8404_CANDIDATE.md"
cp REPRODUCE_CONSOLIDATED_V2.md "$tmp/revised/REPRODUCE.md"
(
  cd "$tmp/revised"
  python -B controls/verify_examples.py
  python -B controls/replay.py "$tmp/revised-results.json"
  cmp controls/RESULTS.json "$tmp/revised-results.json"
)
cmp "$tmp/original-results.json" "$tmp/revised-results.json"
```

`EDITORIAL_FOLLOWUP.diff` compares the two revised documents with their exact copies at the reviewed HEAD. For an application check use a separate copy of the checkout. `PROPOSED_ERC8404_V2.diff` is the full candidate patch against the official ERC file at Ethereum ERCs commit `d2a890e9f118f2faf784d842fb9b8cc0c9645836`. Use a separate checkout at that commit:

```bash
git -c core.autocrlf=false clone --filter=blob:none --single-branch --branch master https://github.com/ethereum/ERCs.git "$tmp/ercs"
git -C "$tmp/ercs" config core.autocrlf false
git -C "$tmp/ercs" switch --detach d2a890e9f118f2faf784d842fb9b8cc0c9645836
(cd "$tmp/ercs" && printf '%s  ERCS/erc-8404.md\n' 2a3937f28fe36ec3962183608ae7af85e03fbaeb9e011d35603a4d67780b075d | sha256sum --strict -c)
git -C "$tmp/ercs" apply --check --whitespace=error "$review/PROPOSED_ERC8404_V2.diff"
git -C "$tmp/ercs" apply --whitespace=error "$review/PROPOSED_ERC8404_V2.diff"
git -C "$tmp/ercs" diff --check
cmp "$review/ERC8404_CANDIDATE_V2.md" "$tmp/ercs/ERCS/erc-8404.md"
```

The two variants of candidate text, the two guide versions and their patches have exact identities in `REVISION_PINS.json`. `REPRODUCTION_RESULTS.json` records the actual process results, expected isolated-mode failures, output comparisons and any differences.
