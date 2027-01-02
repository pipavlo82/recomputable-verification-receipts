# Reproduce the ERC-8404 precedence decision

Use Python 3.12.10, Bun 1.3.14 and LF source files. Commands use Bash and start at the root of the extracted evidence ZIP. All case evaluation and mutation testing run offline. The only implementation snapshots in the package are the three public reviewed files from RVR #17.

```bash
set -eu
sha256sum -c SHA256SUMS
scratch=$(mktemp -d)
python -B controls/replay.py --out "$scratch"
for file in VECTORS.json COMBINED_FAILURE_MATRIX.json MUTATION_RESULTS.json; do
  cmp "$file" "$scratch/$file"
done
```

Use `python -B` for the follow-up and original #17 replay. Python isolated mode `-I` removes the script directory from the module search path, breaking script-local imports. Federico reported this on the original replay, where the reproduced failure is `No module named 'fixtures'`. The historical second-reading public replay is a different entry point and retains its own instructions.

The run should print 43 matches in each of five runtime modes for each of the four policy arms. `COMBINED_FAILURE_MATRIX.json` contains the full independently specified report/result bytes, outcomes, evaluation flags, traces and observed replay hashes. The exact input bytes are in `VECTORS.json`. The expected outcome and traces were specified separately from the subjects in `controls/oracle.py`. The replay validates each output envelope, checks all bytes and traces, and compares normalized output hashes across the runtimes.

Expect 12 new physical Python variants repeated in normal, repeat and `-O` modes. Ten variants change canonical reports or result bytes, one is detected only by the detached local diagnostic, and one survives. The survival is the redundant late digest comparison in the experimental early-Step-2 arm, on an immutable in-memory input. All expected differences and the exact source replacements are retained in `MUTATION_RESULTS.json`. An abnormal process, invalid envelope or trace-only deviation does not count as a kill. TypeScript physical mutations were not run.

## Verify the reviewed sources from GitHub

```bash
git -c core.autocrlf=false clone https://github.com/pipavlo82/recomputable-verification-receipts.git "$scratch/rvr"
pin=004601e9f493d0b62f224872573e7276c0ded95c
prefix=research/erc8404-consolidated-normative-review
for file in reference.py reference.ts fixtures.py; do
  git -C "$scratch/rvr" show "$pin:$prefix/controls/$file" > "$scratch/$file"
  cmp "controls/reviewed/$file" "$scratch/$file"
done
```

The prior evidence ZIP SHA-256 remains `582a53c0e98145a8c3cc4ff7875073e26d64381dad83daf9b1facee037ea46e2`. This follow-up rechecked its 19 member hashes and used its three identical public subject/fixture files. It does not require the private reader inputs, older mutation package, or pinned adapters. No earlier evidence member is modified by the replay.
