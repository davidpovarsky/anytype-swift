# Original chapter-scoped document search — R35

## Result

This continuation adds chapter selection and result navigation to the existing document Search pane. It uses the existing native document search and reveal route. Users can start from an Outline heading or the current Section Contents selection, inspect the returned excerpts belonging to that logical chapter, select a result, and move to the previous or next result. Switching back to the whole document is explicit.

The immutable product commit is a497e5cbf9ca4309fcecb247e71fdc308d91605a, tree 5424d458297b49bb04880e0da6bcc3be3a615773, with the sole parent 99558ad19e74c3d9bea182e9617891ec6f9b8cba. The four Swift bodies total 212,155 bytes. The provenance register retains its complete 214,005-byte parent prefix and appends 2,415 bytes.

## Original boundaries

The original Section Contents projection defines chapter membership. Its logical interval includes the selected heading and its descendants until the next heading at the same or a shallower level. Collapsed Outline rows do not change that interval. The new Core value caches the raw UTF-8 block identifiers once for each accepted complete section input; it does not rebuild the hierarchy for every result row.

PinkhaNativeDocumentSearch remains the only native search implementation. The existing Context and native owner validate the actual account, Space, object and window. The original SearchState validates the returned excerpts and UTF-16 highlight ranges. The new Core value filters those accepted Match values without changing their IDs, text, ordering, ranges, or repeated-excerpt identity. The original Sidebar native result-navigation method is byte-exact.

The renderer, providers, native engine, Host, Section Contents implementation, Source Locations, Source Occurrences, R34 source-review workflow, and all original fixture bodies remain unchanged. The current donor includes the accepted R34 Clear-action correction.

## Admission and lifetime

Every actual chapter, scope, submit, clear, or result Button uses the production rendered-action factory. It holds a weak reference to the exact Sidebar model and captures that model's current document visit and search presentation. Invocation checks those captured values before admitting any operation. A retained callback from an earlier document, pane, presentation, query, or selected chapter cannot acquire the replacement visit.

Search submission requires the visible document Search pane, a current opened document and scope, an available selected chapter, and the original native search support and Context. The original request and the new display-filter ticket are captured together. On return, the production caller validates the original Context, current document traversal, captured request, visit, and ticket before finishing SearchState and accepting the filtered result set.

The Core ticket is a transient display guard. It is not a native account token or evidence that a request has completed. SearchState clears its active request when it finishes; the actual production caller supplies that provenance by completing the original request and the matching display ticket in one validated path.

The Sidebar compares the current original native traversal with the retained complete traversal before an action and after an asynchronous search. This includes ordered block identities, children, full native block data and raw text. An edit that has not yet reached the coalesced UI subscription therefore retires the old result action. The subsequent original model observation refreshes the complete input, including when the visible headings appear unchanged.

Closing or leaving the document retires the visit synchronously. Acceptance does not revive a retired visit. Choosing a removed or demoted chapter leaves the scope unavailable until the user makes an explicit valid choice; it does not silently expand the search to the whole document.

## Search limitations visible to the user

The original native search uses the saved search index. It can lag recent edits and return only a subset of relevant excerpts. This feature filters the returned, accepted excerpts by the current logical chapter; it does not establish an exhaustive chapter search or a complete match count. Empty accepted results are distinct from a result set that has not been accepted.

The existing unsupported-engine behavior remains intact. The feature does not invent offsets, parse approximate source locations, bypass native ownership, synthesize reveal targets, or create a second index. Outline focus and its query remain independent of the document-search scope.

## Genuine fixtures and verification

The new Core fixture contains 22 methods. It covers original logical intervals, full returned match preservation, raw UTF-8 identity, range validation, empty and unavailable states, request replacement, direct and adjacent selection, explicit scope changes, reset, membership indexing, and a suspended completion retired by a refreshed input.

The new App fixture contains 23 methods. It drives the actual Sidebar model and production rendered-action factory, original native block information and traversal, and the real coalesced observation path. Its document fixture deliberately does not impersonate a supported native BaseDocument. It exercises retained callbacks before admission, actual model replacement and visibility, edits before observation delivery, coalesced same-heading refreshes, raw identity changes, weak-model lifetime, original scope independence, and fail-closed unsupported or missing-context paths.

All 149 retained original fixture methods are unchanged. The whole Sidebar inverse contains four exact edit chains with 16, 18, 6, and 1 operations. Static checks proved the five changed product leaves, original target membership, all 25 protected current source/configuration identities, and the append-only register. Actual immutable publication readback matched all five complete bodies and 18 current canonical tree GETs; 18 base vectors were reused with explicit custody.

These are source and publication checks. The 22 Core methods, 23 App methods, retained original methods, Swift compilation, mounted UI, native search, and native reveal have not been run for this continuation. Independent semantic review and original runtime acceptance remain separate requirements.

## Evidence

- FROZEN_ORIGINAL_SECTION_SEARCH_SOURCE_REVIEW_ENTRY_R35.json: exact prepublication source freeze, original contracts, ownership scope, known limits and method inventory.
- WHOLE_ORIGINAL_SIDEBAR_FORWARD_INVERSE_R35.json: all four complete inverse chains.
- GENUINE_ORIGINAL_SECTION_SEARCH_FIXTURE_INVENTORY_R35.json: genuine method names and distinct assertion/helper counts.
- COMPLETE_CURRENT_ORIGINAL_SOURCE_CONSERVATION_R35.json: current parent identities, five-leaf overlay, target membership and preservation.
- ORIGINAL_SECTION_SEARCH_REGISTER_APPEND_R35.json: complete original register prefix and exact own appendix.
- COMPLETE_IMMUTABLE_SECTION_SEARCH_PRODUCT_READBACK_R35.json: actual product commit, bodies, canonical trees and full private custody descriptors.

The frozen prepublication entry keeps its original unpublished-state fields as historical facts. The immutable publication readback supplies the subsequent actual Git identity. No raw Asana, heartbeat, authority, or external resource-owner packet is included in this documentation set.
