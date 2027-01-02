# URI query resolution and URN equivalence

## Query resolution

With the authenticated base `https://example.invalid/a?old=1`, a reference `?mode=read` has an empty reference path and a defined query. The resulting lookup key is `https://example.invalid/a?mode=read`. An empty reference inherits the base query, while `?` explicitly replaces it with an empty query. A relative nonempty path and an absolute reference use the query components specified by the resolution algorithm. The normative artifact includes all of these distinctions. [RFC 3986 `5.2.2](https://www.rfc-editor.org/rfc/rfc3986.html#section-5.2.2).

The public authenticated graph supplies the target under the new key. It checks the successful result, missing query-target behavior and the application of the target's constraints. Additional cases cover query ordering, duplicate fields, plus, and percent-escaped delimiters. In this profile those are URI data rather than instructions for form decoding. URI processing never authorizes retrieval or incorporates uncommitted resources.

## URN assigned names

The candidate applies default URN equivalence by lowering the scheme and namespace identifier and normalizing the hexadecimal case of percent escapes in the namespace-specific string (NSS). The NSS keeps its literal case and its escaped octets. `urn:rvr:Token:%7e` and `URN:RVR:Token:%7E` denote the same comparison key. The literal tilde in `urn:rvr:Token:~` yields a different key. Profile-specific namespace equivalences require an authenticated namespace rule. [RFC 8141 `3.1](https://www.rfc-editor.org/rfc/rfc8141.html#section-3.1).

The bounded lab handles bare URN assigned names offline. URN resolution components or other URI schemes outside its supported scope can yield the required-capability hold. The named-resource key and fragment selection are separate operations. The decoded dialect identifier remains subject to exact token matching under its own committed binding.
