# Continue the original question working set after a confirmed removal

The original question reader always dismissed its sheet after an acknowledged removal. When that reader belonged to a QuestionStudy session, dismissal retired the complete captured set. This change keeps that Study presentation open and starts its existing authorized reload.

## Behavior

The original removal request, confirmation, full-payload check and Workspace write remain unchanged. Only an actual successful PinkhaResearchQuestionRemoval.perform result reaches the optional Study callback. Standalone readers retain the same dismissal.

The callback carries the current Entry and card identity. The Core state refuses a different, stale, missing, hidden, selecting, refreshing or retired card, then changes the inner card identity before starting the original refresh. It leaves the outer presentation, captured UUIDs/order/index and last accepted text in place. A fresh original read determines whether the row is absent or contains a recreated payload. No row is optimistically removed, and the working set does not jump to another question.

The existing session owns the reload Task. Its original current-request, cancellation and scope checks remain intact. Closing the visible refresh retires it; late success or failure cannot reopen the working set. A failed reread retains context with an explicit refresh requirement and blocked stale actions.

## Source and ownership

Parent a2ce0fb3a2a5c598f88dfc266b678e3ad51da530 retains the earlier direct UUID navigation. The exact source delta is one Core insertion, four original StudyView insertion/binding operations and one successful-removal branch in the original Review. The complete inverse reconstructs every parent byte. Existing refresh, editor handoff, index selection, source navigation and retirement bodies are unchanged.

Task1221289090548837 is the explicit IDEA03 child. Same-owner continuity is positive in original task1221276193144984 and the original public delivery, together with fresh Asana/Git/heartbeat and the bounded three-host exact-path audit. The audit observed no dirty or unknown materialized exact-scope rows; bounded discovery and other owners remain held. Full private audit records stay on GCP; the public summary contains only own scope and hash references.

## Meaningful fixture coverage

Ten new tests use the original Study, Input, full PinkhaOpenQuestion and confirmed-removal types:

1. Actual acknowledgement keeps the visible set until fresh data determines absence, retaining the complete text and resolution.
2. A recreated UUID accepts its actual new payload without optimistic absence or automatic advancement.
3. Different entries, raw Unicode payloads, snapshots, card identities and missing rows are rejected.
4. Duplicate acknowledgements and old card callbacks cannot start another refresh.
5. Closing either the binding or the actual presentation rejects late success and failure.
6. Failed rereads retain context and require explicit refresh before navigation or editing.
7. Invalid hidden entries, duplicate captured IDs, scopes and stale snapshots cannot partially publish results.
8. Unconfirmed, failed and pre-dispatch-cancelled removals do not continue.
9. Cancellation after the original acknowledgement retains its successful outcome and continues once.
10. Successive removals in a512-question captured set preserve full payloads, UUID order and original direct navigation.

The two existing Study fixtures contain20 methods; the new fixture adds10, for30 in this exact component. Existing Removal and QuestionSources fixtures are preserved separately. This is not a whole-package test-count claim.

## Validation status

Whole source forward/reverse checks, Git object identities and complete old fixture bytes are verified. Swift compilation, the30 original component methods, App typecheck, mounted UI, RTL, device behavior and performance measurements are NOT_RUN. No native write, build or test run is claimed. The operation closures in the Core tests model acknowledgements at the existing production API; they do not establish native persistence acceptance.
