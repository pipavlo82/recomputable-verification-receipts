# ERC-8404 wording candidate

Research proposal against Draft at 9952d15e9791afe661e6e6d2510009d00e14035f.

## Dependency resolution and recomputation steps 1–3

> Use the generic manifest schema selected by the verifier's trusted bootstrap configuration. Check that the supplied profile's bootstrap declaration agrees with that selection. An unauthenticated declaration does not establish the verifier's bootstrap identity.
>
> After receipt shape validation, if the required profile bytes are unavailable, return CANNOT_RECOMPUTE with evaluationPerformed false. Validate a supplied profile's generic envelope at step 1 using the trusted bootstrap schema. Check the canonical profile identity at step 2.
>
If a package copy of the bootstrap schema is a required dependency, apply the existing step-3 rule to those package bytes. The trusted selection used for step 1 and the acquired dependency copy are distinct roles even if they refer to the same content.

This proposal assumes an authenticated bootstrap is already available to the verifier for admission. A deployment using a single transport copy for both roles needs an independently configured identity and an explicit failure contract for inability to acquire the authenticated bootstrap. Settle that contract before adopting these steps.

## Recomputation step 4

> After the availability checks, validate the original canonical result shape, then recompute its digest and compare the digest and its projections with the receipt. Reject the original at the gate if any of these checks fails. Continue to candidate comparison only after original-result admission succeeds.

## Test Cases and rationale

Add one combined witness with a valid envelope and profile identity, an unavailable required step-3 input and a contradictory original result projection. Its ordered result is CANNOT_RECOMPUTE with evaluationPerformed false. Include a paired resolvable input that reaches the original-result gate. The earlier report leaves later checks unresolved.

Use a short informational cross-reference from the number rule to raw-byte schema dependencies. Leave exact capability-to-reason mappings in the opted-in report contract. Put the full UNAVAILABLE example beside its named SHA256_EQUALS profile. BOM policy is a separate question for review.
