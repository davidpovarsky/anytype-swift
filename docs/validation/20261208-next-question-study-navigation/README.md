# Direct navigation in the original QuestionStudy working set

The original study session offers previous/next navigation. This change lets a reader choose any question from the same captured filtered group without repeatedly moving through every earlier question.

The Core keeps an immutable UUID-to-position lookup. Question text, resolution, kind, state, anchors and original order remain attached to their canonical UUID; equal labels are never merged. Refresh continues to preserve captured membership and keeps deleted questions explicitly unavailable with their last accepted text.

Opening the index retires the old card's callback identity while keeping the original outer review presentation. A ticket is consumed synchronously before the original WorkspaceModel authorized read. That unchanged reader validates the complete captured payload before and after its native read. Direct selection validates every captured question, including rows outside the viewport. Returning to the origin uses the same read; an unavailable snapshot returns to the retained original card with an explicit refresh requirement. Old tickets, cancelled reads and late task completions cannot retire or clear a replacement request.

The App uses a native lazy List in place of the inner review card, with stable UUID row identity, original positions, current-question marking, missing states and Hebrew/RTL labels. Existing previous/next/open/edit, real sheet dismissal, editor admission, linked-source navigation and removal routes remain in the original implementation. The Workspace model/view, repositories, canonical indexes and providers are unchanged.

## Source verification

The complete three-file text change is reversible to the exact qualified83e originals. The original ten Core tests are byte-exact. Ten new tests cover direct middle/last selection, equal labels and exact Unicode payloads, foreign/duplicate/stale tickets, hidden-payload changes, unknown UUIDs, return to origin, interactive dismissal, deleted/restored rows, the original editor route and all8,192 positions of a large captured group.

These are source fixtures, not executed results. Native Core20, App grammar/typecheck, mounted behavior, RTL/device checks and performance measurements remain NOT_RUN. Validation must use the original whole PinkhaKit package and genuine App target when allocated.

## Ownership and evidence

Task1221276193144984 is the explicit new IDEA03 child. The original public QuestionStudy delivery identifies this30674/b757 owner. The bounded three-host read found no dirty exact-scope paths; original children and transports closed. Missing roots, command errors, bounded discovery and the unrecognized historical Asana ID are retained as limitations, not owner releases. Detailed raw ownership/admission data stays in private evidence; public documents reference exact hashes.
