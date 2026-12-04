# Live Sefaria Linker public-fixture observation

One POST and one GET were sent using the exact fixed-origin production request shape and a public Bible reference, `See Genesis 1:1.`. No private draft, document title, account identity or original document context was sent. The POST was not retried.

The service returned HTTP 202, followed by HTTP 200 / SUCCESS, with canonical `Genesis 1:1`, Hebrew reference and exact start/end offsets. The raw response bytes and checksums are retained alongside the timed receipt.

This directly observes the external API contract. It is not a run through the native application or the Swift URLSession transport, not a user-consent UI test, and not a native acceptance PASS. Existing selected-excerpt consent, byte identity, cancellation and confirmation tests retain their separate recorded scopes.
