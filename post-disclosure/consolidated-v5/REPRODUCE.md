# Reproduce the public ERC-8404 V5 candidate

Use a fresh checkout at the exact publication commit from Draft PR #17. Python 3.12.10 and Bun 1.3.14 are the hosted CI pins. The replay requires Git, Python and Bun. Neither the models nor the corpus scorer require network access or reviewer inputs.

From the repository root run:

```sh
python -B post-disclosure/consolidated-v5/verify_publication.py
```

This verifies both distribution manifests, the combined ZIP and its adjacent SHA-256 pin, the exact V5 text, and application of the additive V4-to-V5 delta against the pinned V4 candidate. It replays 331 public cases across the seven supported modes, each with opt-in both off and on. The generated ledger must match `PUBLIC_REPLAY.json` byte for byte. The separate report-shape oracle rejects 18 invalid observation records.

To run just the public replay from the combined ZIP, extract it to an empty directory and run the following command from the extraction root:

```sh
python -B conformance/erc-8404-v5/replay.py
```

To regenerate the questions and independent answer files, obtain the exact RFC Editor plain text with SHA-256 `3102dae4b68cebe40337730312fcb612297b8928547267e8b3d1ee6002b2d683`. Use the repository's frozen public V4 ZIP with SHA-256 `5cab5ffa293e54374af05751755875156ac93b6b6bf8059b05c1197fb30f8538`. Write the regenerated corpus to a new directory and compare its three JSON files with the checked-in files. [RFC 3986 plain text](https://www.rfc-editor.org/rfc/rfc3986.txt).

```sh
python -B conformance/erc-8404-v5/build_corpus.py \
  --v4 post-disclosure/consolidated-v4/ERC8404_V4_LOCAL_20261204.zip \
  --rfc /path/to/rfc3986.txt --out /path/to/regenerated-corpus
```

For future independent execution, use the questions-only interface and invoke the scorer separately. [Corpus and adapter contract](../../conformance/erc-8404-v5/CORPUS.md).
