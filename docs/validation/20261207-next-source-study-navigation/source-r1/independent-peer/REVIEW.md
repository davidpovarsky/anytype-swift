# SourceStudy direct capture navigation — independent source review

No blocking source defect identified in the scoped direct-capture navigation change at 8ef1576. Source review only; Core20, App grammar/typecheck/mounted UI/device remain NOT_RUN.

Product: `8ef1576b11aa84efb7a17560bbfaa418d6c94ea1`
Reviewer: `agent-8af61d3d52e94198b2d2a0e250635bbb`

## Identity and preservation

The original TopicDocuments.Input rejects duplicate capture UUIDs before the new dictionary is constructed. savedIndices maps original UUID to saved-only position once; the immutable full-group input keeps link-only rows, repeated references, editions and complete original payloads. Positions never replace identity.

## Synchronous authority retirement

beginIndex checks the current card then changes generation and removes presentation before UI work or cancellation. select and returnFromIndex consume the index through request before any awaited read. Wrong/foreign/link-only identities preserve only the current index and never create text authority. request/discard clear index state; canRetry excludes an open index.

## Original authorization and reader

The App validates the original native owner/group/snapshot synchronously before show/select/return; selection calls unchanged read(), which revalidates before and after original native repository read and compares the complete group. Original CollectedSourceReviewView performs its selected read and complete-group reread before the unchanged synchronous once-only reader handoff. No provider/store/editor/reader path is replaced.

## Old callbacks and cancellation

Old card disappear uses presentation-specific retire and cannot close an active index/new request. Old reader validate/failure callbacks require their captured presentation; old load defer cannot clear a later loadRequestID. Access notification/disappearance/full close still retire all state before cancel. New fixture tasks are released and joined before assertions after suspension.

## Large groups and native UI source

New native List has one stable-UUID Button per original member, disabled for link-only rows. saved lookup is O(1) by source inspection; no repeated full-group scan is inserted per row. Original snapshot body guard is O(1) except bounded scope strings. Complete payload comparisons remain on explicit reads/actions. This is algorithm review, not a timing or mounted UI measurement.

## Meaningful fixture source

Ten new genuine-production-state methods cover full encoded captures/reopen/order/duplicates/editions/link-only/empty/legacy, distant/last selection, one-use/stale index/card/reader tokens, return with fresh read, exact UTF8 scope and payload/generation changes, failure/retry/cancellation/access, three planned released-and-joined tasks in two methods, and 4096 original members. Ten old methods are byte-identical and retain broader original payload/reader/move/error checks.

## Runtime gates remain open

- Run the 20 exact original-package Core methods on an authorized Mac; no Swift has been executed by this peer.
- App grammar and full App typecheck remain necessary; source inspection does not validate imports, target membership or SwiftUI generic resolution.
- Mount the actual native Study and saved-excerpt views; verify original owner/access invalidation while index is open, while selection/return is suspended, and while original reader handoff is pending.
- On iPad/iPhone verify initial origin scroll, large List behavior, Dynamic Type, keyboard/VoiceOver, Hebrew/RTL and toolbar close/return across presentation transitions.
- Runtime performance, native repository IO/save/device acceptance and all wider IDEA01/06 product gates remain open; no timing or end-to-end claim is made.

## Preparation diagnostics

- First own handoff checker accessed missing expected uid metadata; failed before output writes. Corrected by independently asserting observed uid501 while preserving original expected fields.
- First peer source-intake transport put364610 characters in one OS argument and failed before sudo/script start with E2BIG. Exact JSON split into16 bounded arguments; successful intake verified all full Git blobs. No Mac/source/native behavior changed.
- Final peer checker counted13 func declarations but there are12 plus one initializer. Prewrite count assertion caught this; fixed by verifying12 exact full functions and the exact initializer separately. Product and test source unchanged.
