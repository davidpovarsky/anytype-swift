# Original outline chapter focus

Task: 1221335966851575, under the original Sidebar task 1220172423938123.

Base: 371e34edfcc7fb66072a44a0444850750700f5f2, tree 084301062bd97251682b6dfa0f1abe4c8a35b09e. The source is a normal isolated continuation of the original Research Sidebar consumer under Root grant 7b5f5aae1ccb7e7afd0bd6224587c67a896bad3083ce06326910595b008d353d. Root's shared candidate and its frozen Native400/source406 inputs are not changed by this branch.

## User behavior

A heading row now has a chapter-focus button. Focus shows that heading and its current original descendants, with indentation relative to the focused heading. Ancestor breadcrumbs let the reader choose a containing chapter; the up action moves to the actual current parent, and the full-outline action returns to the retained document view.

The search field explicitly states whether it filters the focused chapter or the whole document. It uses the existing title matcher and ancestor behavior. Matching counts refer to the displayed scope. Filtering does not change native chapter folds, document content or editor visibility.

Focus has its own temporary query, collapse set and scroll anchor. The ordinary full-outline query, collapse preferences and scroll anchor are retained for return. Starting another focus initializes its disclosure state from the retained full-outline preferences and expands the chosen root. This is transient view state, not a persisted document feature.

Current native outline updates rebuild breadcrumbs after a rename or move. Deleting a focused heading or changing it to ordinary text retires focus and shows an explicit return-to-document-outline notice. Native IDs and titles retain their original UTF-8 spelling. A Unicode-only raw ID or title change cannot silently reuse an earlier presentation through Swift's canonically equivalent String equality.

Callbacks carry the presentation they were rendered for. Late query, scroll, disclosure, focus, up, return and row-selection actions cannot change a replacement focus. Changing facets or leaving the view retires those callbacks. The original owner/current-document/open checks remain authoritative.

## Original machinery preserved

The full original PinkhaDocumentOutline and PinkhaDocumentOutlineFilter files are unchanged. Projection uses their validated original rows, depth, IDs, title matching and disclosure behavior. It does not create a document tree, provider, native navigation host, index or second document subscription.

The existing native navigate method is byte-identical. A displayed-row selection still uses its original visibility check, saved last-visited location and native editor jump. Existing heading style, move, insertion, hierarchy, destination, native chapter, link, source and document-search actions remain in the original Sidebar.

Keyboard row and rotor controls keep the existing original item IDs and labels, now limited to the current displayed row subset. New scope/breadcrumb controls use the existing Hebrew/English helper, host AnytypeText typography, semantic colors and the original 44-point control convention. Mounted accessibility, RTL and narrow-window behavior require actual App validation.

## Four-file scope

| File | Purpose |
| --- | --- |
| Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaAuthoringSidebar.swift | Original model and view integration |
| Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Navigation/PinkhaDocumentOutlineFocus.swift | Transient original-outline branch presentation |
| Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaDocumentOutlineFocusTests.swift | 13 genuine Core methods |
| AnytypeTests/Pinkha/Authoring/PinkhaDocumentOutlineFocusTests.swift | 11 genuine original Sidebar/model methods |

The App fixture uses the real InfoContainer, BlockInformation, original Sidebar model and original coalesced document stream. Its document test double implements the existing BaseDocumentProtocol; it does not invent a native Context, editor writer, provider or permission authority.

The fixtures cover skipped levels and original ordering, ancestor navigation, branch disclosure, full-view restoration, original scoped title matching, raw UTF-8 identity, malformed/duplicate original inputs, stale callbacks, deletion/demotion, current rename/reparent, original navigation refusal, actual closed-document updates and large iterative membership. The large fixture makes no timing or speed claim.

## Source verification and acceptance

The actual Python source-conservation check exited 0 on its first execution. It verified all 26 complete forward and reverse Sidebar edits. Of 66 original function/initializer bodies, 62 remain byte-identical; the four scoped changes are rebuildOutlineFilter, invalidate, rebuild and restoreOutlineScroll. The whole-file inverse also accounts for the view/property edits. All other producer source and all original fixtures are preserved.

This is a source result. All 13 Core and 11 App methods are NOT_RUN. Swift syntax/type checking, Native, mounted SwiftUI, keyboard/VoiceOver interaction, RTL, device and performance measurement are NOT_RUN. No source check is presented as compiled or product acceptance. The task remains open.

## Review packet

- SOURCE_MANIFEST.json contains the four complete current bodies and their exact hashes.
- whole-original-outline-focus-inverse-r1.json contains every complete Sidebar edit and the exact new-body descriptors.
- complete-original-source-conservation-r1.json records the full protected function hashes and original contract bodies.
- genuine-original-core-and-app-fixture-inventory-r1.json lists all 24 genuine new method names and their original targets.
- source-review-entry-r1.json binds the original grant, claim, preimages, complete current files and contracts.
- check-original-source-conservation-r1.py and source-check-actual-r1.json preserve the actual source-only checker and result.

Original raw Asana, canonical heartbeat and server-ownership response packets remain private. This public packet contains only the owned source, source checks and exact references to retained originals. No private foreign lease body or encoded raw ownership packet is included.
