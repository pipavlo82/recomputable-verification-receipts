# Reproduce public observations

Use Python 3.12.10, Bun 1.3.14 and Rust/Cargo 1.97.1 on PATH. No Python dependencies. Cargo uses the pinned Cargo.lock; its first build needs network access to obtain crates. Commands from repository root:

```sh
python -B research/erc8404-failure-precedence/reproduce.py research/erc8404-failure-precedence/_work/run1
```

The destination must not exist. The runner checks every MANIFEST.json payload, extracts the three exact public source snapshots, preserves original source bytes, appends probes only to disposable copies, and compares actual structured observations to committed observations. Exception wording is excluded from cross-platform comparisons; statuses, reason codes, evaluation flags, digests and results are compared. Python runs normal, repeat and -O; Bun and Rust run normal and repeat. There is no claim that Python -O applies to other runtimes. Native gates run as well. Three physical mutants must fail semantic controls without crashes; the healthy candidate must pass 16/16.

Results, logs and PUBLIC_REPLAY.json appear under the destination. Known historical mismatches are expected observations, not passing conformance claims. All mutations remain research-only. Production HOLD.

For archive replay, verify public-evidence.zip.sha256, extract public-evidence.zip into an empty directory, then run its reproduce.py with a new output directory. MANIFEST.json covers all public payloads except the manifest, its redundant SHA256SUMS.txt, the containing ZIP and ZIP sidecar (self-reference excluded). ZIP includes manifest and sums. The repository commit separately commits the workflow and ZIP sidecar.

Optional withheld-file probe, only if independently authorized to use that exact external file:

```sh
python -B research/erc8404-failure-precedence/probe_external.py /path/to/rvr_canon.py
```

Without it, the external canonicalizer newline probe and historical 45/45 plus 13/13 campaigns are NOT_EXECUTED by this public runner. Those remain private-local reported reproduction evidence, not public CI claims. No private download is attempted.
