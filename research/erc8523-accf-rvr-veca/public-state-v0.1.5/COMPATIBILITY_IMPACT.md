# Compatibility impact

| Surface | Impact |
| --- | --- |
| Solidity policy ABI | v0.1.5 adds `minDuration` to each WindowLimit. Consumers need the new tuple and encoder. The unchanged v0.1.5 regression cannot compile on the v0.1.4 ABI. |
| ERC-165 | v0.1.5 statement interface `0x2702b483` is a version boundary. Discover and validate against the deployed version and pinned registry. |
| Flags and receipt interpretation | A failed observation window produces `WINDOW` bit 13 rather than the v0.1.4 window behavior. Decoders need the correct version even when the outer evaluate ABI still decodes. A changed flag, statement ID or policy identity changes the native receipt preimage. |
| Multiple limits | v0.1.5 admits duration-only limits. Zero maximum age is absent and cannot erase or replace a nonzero bound selected by another rule. A registration with both absent fails. Existing v0.1.4 tests of overlapping nonzero bounds retain their meaning. |
| Latest selection | Validity, revocation, and the duration rule filter the selected latest statement. A qualifying predecessor cannot fill that assessor's open requirement. A different accepted assessor may supply evidence when policy mixing permits. Latest-qualifying fallback would change the receipt and result in the documented counterexample. A consumer introducing it needs a separately specified identity. |
| Policy replay and migration | A permutation can preserve an evaluation's projected facts while changing the registered policy identity and the native receipt. No recorded policy/receipt is reassigned. |
| RVR and authorization | The new experimental profile has a distinct canonical digest and a different claim/read-set contract. Direct selection is unsupported in the unchanged VECA control. The existing consumer can verify bytes as generic evidence and still withhold authorization. |

The research approves the observed v0.1.5 semantics in scope. It leaves full deployment bytecode re-derivation, consensus finality and production authorization outside that scope.
