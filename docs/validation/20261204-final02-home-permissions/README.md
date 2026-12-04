# Original Home permission refresh

The original Home create control used stale edit permission while a native discussion was displayed. `participantSubscription` delivered the canonical updated participant, but `updateState` returned for the discussion before updating `canCreateObject`.

A separate source boundary matters: the existing shared `participantSpaceViewPublisher` uses `compactMap`, so it never emits a missing selected space. The patch observes the same canonical all-participant stream locally, selects the same immutable `accountSpaceId` as an Optional, and retains `removeDuplicates`. It can therefore react to removal without changing the shared storage API. The `@MainActor` loop and a cancellation check keep both state mutations in their original lifetime.

Only `HomeBottomNavigationPanelViewModel.swift` changes. Creation visibility is recomputed from the original `SpacePermissions.canEdit` before either early return. Discussion counts, unread observation, FIFO observer commands, native creation services and navigation remain unchanged. This is a presentation correction and does not replace actual authorization.

Protected baseline586c98, audited official upstreamd857 and currentd2c0f052 have the same original blob `fadd471e4f02e5f418df2a18cd9b5a3082be48fb`. Candidate blob is `c9c97a66726e0c803bbe63bfed3d114ef63a55a6`. Three exact inverse hunks restore the original bytes. Eighteen other function bodies remain identical. An independent source review found no concrete actor/cancellation/type issue in the delta.

`source-map-operation.json` is one guarded additive operation for the existing map; `UPSTREAM_EXCEPTION_APPEND.md` is append-only register text. Preserve all existing map/register history when applying them. The source and evidence branch does not replace those shared files.

No original test/assertion was changed, no new mock or replica test was created, and no resolver, compiler or native job was started. Original mounted Home/discussion permission-transition and selected-space-removal UI remains **NOT_RUN**. The real full App gate is separately blocked by the original Hanlin CSQLite dynamic PIF failure. UI03 quote geometry is still unproven and untouched.
