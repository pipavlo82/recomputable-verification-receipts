# ERC-8404 V4 normative decisions

The obligation IDs link these decisions to `OBLIGATION_COVERAGE.json`. `ADOPTED_IN_CANDIDATE` describes this local draft. `OPEN_DECISION` identifies work that needs further evidence or an owner decision. A passing model case has the scope stated under **Proven**.

| ID | Candidate location | Change classification | Decision |
| --- | --- | --- | --- |
| OR1 | Recomputation 1, 4c–4d | NORMATIVE_CLARIFICATION | ADOPTED_IN_CANDIDATE. Check independently decidable receipt rules and distinguish supplied representations from absence. |
| OR2–OR3 | Recomputation 4d, 5–10 and Security Considerations | SEMANTIC_CHANGE | ADOPTED_IN_CANDIDATE. Evaluate when canonical inputs suffice. Require all witness checks on equality. Carry scoped divergence on inequality. |
| OR4 | Recomputation 3, 4d and 9 | NORMATIVE_CLARIFICATION | ADOPTED_IN_CANDIDATE. Preserve actual-representation and delivery obligations. |
| BT1–BT2 | Dependency resolution and recomputation 1–3 | SEMANTIC_CHANGE | ADOPTED_IN_CANDIDATE. Require independent bootstrap bytes and pin. |
| DS1 | Recomputation 3 and 5 | NORMATIVE_CLARIFICATION | ADOPTED_IN_CANDIDATE. Defer the whole descriptor sequence. |
| SC1 | Recomputation 4a–4c | NORMATIVE_CLARIFICATION | ADOPTED_IN_CANDIDATE. Gather authenticated ingress failures before deciding unsupported dialect. Base profile capability still precedes schema ingress. |
| SC2 | Recomputation 4b | SEMANTIC_CHANGE | ADOPTED_IN_CANDIDATE. Require authenticated dialect authority and decide missing or contradictory declarations before dialect support. |
| RR1 | Recomputation 3 and 4c and Security Considerations | NORMATIVE_CLARIFICATION | ADOPTED_IN_CANDIDATE. The generic required list fixes step-3 work. |
| IN1 | Canonical byte contract and recomputation 3–4 | SEMANTIC_CHANGE | ADOPTED_IN_CANDIDATE. Require strict UTF-8 ingress for authenticated JSON-format dependencies. Hash exact bytes first. |
| NUM1 | Canonical byte contract and recomputation 4b–4c | NORMATIVE_CLARIFICATION | ADOPTED_IN_CANDIDATE. Use exact dialect numeric semantics. A missing required exact capability yields `CANNOT_RECOMPUTE`. |
| RP1 | Independent status axes and recomputation 9–10 | SEMANTIC_CHANGE | ADOPTED_IN_CANDIDATE. Expose original validation scope and keep admission distinct from recomputation status. |
| RP2 | Recomputation 7–9 and report paragraph | SEMANTIC_CHANGE | ADOPTED_IN_CANDIDATE. Track actual invocation, including a post-evaluation rejection. Evaluation failure produces no recomputation status. |
| RP3 | Report paragraph | NORMATIVE_CLARIFICATION | ADOPTED_IN_CANDIDATE. Selected report contract controls same-stage, same-disposition diagnostics, with profile fallback. |
| CAN1 | Profile-scoped unavailable result | EDITORIAL | ADOPTED_IN_CANDIDATE. State explicitly that the unchanged 290-byte example excludes terminal LF. |
| AUTH | Security Considerations | NORMATIVE_CLARIFICATION | ADOPTED_IN_CANDIDATE. Keep recomputation and diagnostics outside execution authorization. |
| CONF | Conformance requirements | SEMANTIC_CHANGE | ADOPTED_IN_CANDIDATE. Require three absent-original controls when the profile permits reconstruction. |
| OPEN-1 | Recomputation 4a–4c integration | SEMANTIC_CHANGE if standardized | OPEN_DECISION. A portable schema-role binding format and supported resource-graph scope. |
| OPEN-2 | Reporting and migration integration | SEMANTIC_CHANGE if standardized | OPEN_DECISION. Machine-readable discovery of V4 procedure support and unavailable-original report semantics across implementations. |

## Original result and representation (OR1–OR4)

**Proven.** Supplied empty bytes and malformed JSON fail ingress. Supplied JSON `null` reaches the object contract and fails shape. A well-formed supplied result with a wrong canonical digest fails before its projections. An out-of-namespace receipt reason fails with or without original bytes if earlier stages complete. Absent bytes can lead to a validated canonical witness when the result digest matches, including checks of both projections even when a different identity already differs. The digest-mismatch path establishes candidate divergence and preserves original-check scope. The synthetic raw-pin and delivery-evidence controls distinguish a matched witnessed JSON value from a required representation or a separate delivery record. Delivery validation in the lab uses a synthetic pinned evidence byte string.

**Unproven.** Issuer possession, actual delivery, parseability of unseen bytes, SHA-256 security by experiment, and compatibility of profiles that require original representations or constrain a delivery protocol.

**Residual risk.** A consumer could treat `DIVERGED` as admission of the original or treat `REPRODUCED` as validation of an unseen file. A different candidate digest cannot resolve original shape or projection. A disclosed malformed file can surface a gate rejection that remains unobservable when the same file is withheld. Omitting a required original representation or delivery evidence leaves a scoped `CANNOT_RECOMPUTE`.

**Remaining ambiguity.** Which existing consumers need actual-delivery guarantees and how profile-specific delivery evidence is exchanged. The ERC-level path admits a canonical witness only where all otherwise-required checks can be performed. The retained local comparison diagnostic has no precedence effect.

**Next gate.** Review how independent readers classify the same opening, different-shaped committed result, supplied malformed result, and matched-digest contradictory projection. Confirm the absent-input policy and how each adopting profile supplies its representation and delivery requirements.

## Bootstrap trust (BT1–BT2)

**Proven.** An independently authenticated cache and resolver can reach the same late gate. A package-only copy cannot bootstrap the V4 model even when its bytes match. Wrong required copies, self-pinning, invalid generic envelopes and wrong selected profile digests stop at the documented boundaries. In the sealed V3 comparison the same pin and package can hold or gate according to where the trusted schema bytes are found. The early-pin alternative changes precedence without resolving that source difference.

**Unproven.** Security of actual trust distribution, equivalence of arbitrary configuration resolvers, cache freshness, or isolation of a deployed package resolver from bootstrap.

**Residual risk.** With no independent trusted bytes or usable bootstrap capability, V4 stops sooner and can leave a malformed envelope or later contradiction unresolved. Package-only cold verifiers need an independent authenticated schema snapshot. A compromised configuration authority can undermine the trust root.

**Remaining ambiguity.** Timeouts, trust rotation and authenticated transport are operational policy. Profiles may require a separately pinned package copy. That availability affects step 3. Other admitted configuration capabilities may affect later stages.

**Next gate.** Explicit review of the availability trade-off, then independent cache/resolver and missing-source tests with the exact approved schema and trust policy.

## Descriptor and profile boundaries (DS1, RR1)

**Proven.** All six tested permutations of withheld `PRESENT`, `LOST` and `UNAVAILABLE` defer the entire sequence and can reach the closure gate. Empty, null and numeric locators and unusable statuses behave consistently. Missing dependency and bad pin beat descriptor examination. An absent dependency masks a tested profile constraint. Restoring it reaches the constraint gate.

**Unproven.** General descriptor-resource discovery and all profile-specific locator semantics. The lab models a locator with a nonempty identifier and a supported status.

**Residual risk.** Deferral can expose an intervening schema defect before descriptor validation. Early availability can conceal a later projection or constraint failure. Neither early disposition settles the later check.

**Remaining ambiguity.** Profile-specific locator validity beyond generic usability, and which diagnostic reason to retain within a stage. Profile constraints have no authority to revise step-3 work.

**Next gate.** Replay combinations against independent descriptor implementations and verify unchanged closure/flag states under permutations.

## Schema precedence and authority (SC1–SC2)

**Proven.** A malformed authenticated document gates in either order when another declares an unsupported dialect. Missing or contradictory declarations beat unsupported dialect support. An authenticated role binding can supply a missing declaration. A malformed explicit declaration cannot fall back to the binding. A host default or invalid pin cannot establish the dialect. Missing profile capability remains earlier.

**Unproven.** Coverage of every dialect, external resource, embedded schema, reference cycle, or resource alias. The reduced models exercise a pinned per-role declaration and one supported dialect.

**Residual risk.** An adopted profile could omit a dialected resource from its authenticated set. Unsupported capabilities can leave later validation unresolved. Already pinned dependencies with no authoritative dialect can begin failing under V4.

**Remaining ambiguity.** Portable manifest-to-role binding and nested resource-graph representation are OPEN-1. The candidate uses the existing pinned verification specification to authenticate profile-specific bindings.

**Next gate.** Obtain at least two implementations of the same profile binding, including embedded and referenced-resource order cases, before standardizing any shared wire representation.

## JSON dependency ingress and numbers (IN1, NUM1)

**Proven.** Wrongly pinned altered data stops before parsing. When independently repinned, the tested BOM, UTF-16, invalid UTF-8, duplicate decoded keys and surrogate cases fail ingress. The sealed duplicate `minLength` 100 then 1 witness yields strict schema gate, first-wins constraint failure and last-wins acceptance. V4 restores strict rejection. Exact evaluation recognizes `1`, `1.0` and `10e-1` as integral under the tested dialect and rejects `13.0000000000000001` as fractional. The physical binary64 change alters output in both subjects.

**Unproven.** Production parser equivalence, arbitrary-precision resource limits, coverage of all numeric keywords, and cross-dialect numeric behavior. The old reduced Python and TypeScript defects establish a differential in those subjects only.

**Residual risk.** Limits on exponents, sizes and depth can make an implementation incapable of a valid exact evaluation. Missing capability must remain visible. The permitted schema numeric domain follows its selected dialect. Identity-bearing JSON retains its separate restriction.

**Remaining ambiguity.** Profile-specific resource envelopes and cross-runtime error conventions for resource exhaustion are open operational issues.

**Next gate.** Extend differential tests to `multipleOf`, bounds, required reference handling and declared capacity limits before production adoption.

## Reports (RP1–RP3)

**Proven.** Pre-evaluation gates and holds use a false invocation flag. A late matching-witness rejection uses true and carries a separate gate disposition with no candidate verification outcome. A malformed evaluator result reports a local failure without a recomputation status. Opt-in changes a same-stage detail and leaves procedure precedence unchanged. A competing earlier profile-identity gate still wins.

**Unproven.** Interoperability with report envelopes conflating status and admission, all consumer workflows, and a portable mapping for failed evaluation. `EVALUATION_FAILED` in the lab is illustrative.

**Residual risk.** Consumers using the older assumption that every gate precedes invocation can misread a V4 report. A candidate diagnostic outcome can be mistaken for an original receipt outcome unless displayed with its scope.

**Remaining ambiguity.** Report schema version signaling and portable local failure serialization are OPEN-2. The candidate leaves the detailed reason names to opted-in contracts and profiles.

**Next gate.** Review parser migrations and show that selecting a local report schema cannot alter precedence, canonical result bytes, or execution authority.

## Example, authorization and conformance (CAN1, AUTH, CONF)

**Proven.** The documented `UNAVAILABLE` example is 290 canonical bytes with digest `7783903eeffeb867b67412894a54dddc8cec6979ef7ecf95d228f7abec2e3dd1`, and adding LF changes the exact raw hash. The example reports and three absent-original conformance controls match the hand oracle. Candidate reports carry reproducibility only. The test subjects have no execution or authorization workflow.

**Unproven.** Correct use by a real authorization consumer or conformance of any deployed verifier.

**Residual risk.** A consumer may promote reproducibility or its candidate outcome into a gate allow. Framing LF can enter an incorrectly extracted commitment.

**Remaining ambiguity.** Consumer authorization policy remains outside the ERC. The printed byte example remains scoped to one profile.

**Next gate.** Independent publication review of byte extraction and check downstream consumers enforce their separate authorization controls.

## Open decisions

**OPEN-1.** The pinned profile binding approach was exercised for roots with explicit, missing and contradictory declarations. A universal role-binding format or resource-graph selection rule remains unproven. The residual risk is cross-profile interpretation of inherited dialect and resources. The next gate is a dual-implementation test of an agreed profile-defined representation, covering embedded resources, aliases and references. The candidate defines the authority and order without selecting a universal representation.

**OPEN-2.** The local report illustrates all necessary scope and status distinctions. Cross-implementation discovery of V4 procedure support, historical report version migration and evaluator-failure wire encoding remain unresolved. The residual risk is auto-routing historical receipts into new semantics or confusing a late gate with `REPRODUCED`. The next gate is an explicit V4 rollout decision plus independent consumer tests. The candidate leaves generic manifest fields, receipt fields and registered historical identities unchanged.
