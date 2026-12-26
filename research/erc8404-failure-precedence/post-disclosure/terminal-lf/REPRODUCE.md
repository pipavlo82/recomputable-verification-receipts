# Reproduce terminal LF validation

Use Python 3.12.10 and Bun 1.3.14 on PATH. Run from this directory in the PR worktree. The same three source archives also ship under inputs/rvr/source-archives in the separate review ZIP.

```sh
python -I -B replay.py --archives ../../source-archives --out actual-vectors.json
python -c "from pathlib import Path as P; import sys; sys.exit(P('actual-vectors.json').read_bytes()!=P('vector-results.json').read_bytes())"
```

For the external implementation, provide the four authorized original files locally. Replace each placeholder with its local path. Use an output directory outside the repository for private logs. The spec path below is relative to this addendum in the PR worktree.

```sh
python -I -B external_replay.py --old OLD_CANON --fixed FIXED_CANON --old-runner OLD_RUNNER --new-runner NEW_RUNNER --spec ../../normative/erc-8404.md --out actual-external.json --private-logs PRIVATE_LOG_DIR
python -c "from pathlib import Path as P; import sys; sys.exit(P('actual-external.json').read_bytes()!=P('external-results.json').read_bytes())"
```

The harness hashes all supplied files before and after running. For each run it copies only the pinned pair and spec into a fresh temporary directory and uses an isolated Python process. See EXTERNAL_FIX_VALIDATION.md for the preserved failing control and the fixed outcomes. Third parties without the four originals can reproduce the public Python and TypeScript vectors and inspect the recorded external results. Archive inventory verification alone cannot rerun the external implementation.
