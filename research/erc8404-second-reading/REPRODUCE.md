# Reproduce the public research

From a clean checkout with LF source files, run on Python 3.12.

    python -I -B research/erc8404-second-reading/verify_public.py
    python -I -B -O research/erc8404-second-reading/verify_public.py

The verifier checks the exact public inventory, 45 saved canonical reports, 63 recorded reader observations, the retained mutation verdicts, the standalone Draft-07 follow-up, and the pinned unavailable-result bytes. It executes 21 reduced controls, the separate Draft-07 control, and five native Python witnesses against the published-v0 adapter in this checkout. Canonical report hashes are checked over UTF-8 bytes with no trailing newline.

The private-local campaigns had their own original manifests and raw captures. Public verification reserializes the derived report objects and checks their stored hashes. It uses a separately written reduced model for the abstract control facts and the existing public native adapter for the step-order witnesses. The public run needs neither original archive nor author scripts.
