# Focused navigation in the original saved-source Study

This change lets a user search the original capture index, explicitly choose **Study these matching captures**, and use Previous/Next through the matching saved captures. **Return to all saved captures** keeps the current capture and checks the original full group again. The ordinary collection, comparison, source-question, linked-document and reader routes remain the same original routes.

## User behavior

The index shows the matching source rows, the number with saved text, and the current focus when one is active. Links without saved text remain visible; they cannot become a saved-capture navigation target. Empty searches, no matches and link-only matches do not admit a focused Study.

Starting focus keeps the origin capture when it matches. If it does not match, the explicit action starts the first matching saved capture; the index explains this before admission. Opening a nonmatching capture through the ordinary index after clearing search does not silently replace that capture or erase the focused list. The card identifies that it is outside the focused list and offers an explicit return to the full saved set. Previous/Next are disabled there until the user makes that choice or chooses a matching capture.

Search remains the original BoardProjection matcher, including its original case/diacritic and all-term semantics. Search results are cached per accepted query. Raw query bytes and a local query revision identify each displayed action; changing a query and changing it back does not make an old callback current.

## Original authority is preserved

The focused list contains original capture UUIDs in original order. It changes navigation only. The complete original Input retains every saved capture, link-only member, edition, payload, scope and snapshot identity, including rows hidden by search. Reads still use the original Workspace full-group validation and authorized read. A partial matching subset never becomes a replacement input or authority.

All actual index buttons use the production action factory: row selection, starting focus, returning to all, returning to the origin, clearing search and Close. Each captures the displayed index visit, query revision and complete input before invocation. Its local intent is consumed before the production admission check and callback. A retained action cannot adopt a later index or query. The action result records local callback admission only; it does not acknowledge a native navigation, read or dismissal.

The original State retires the index before the Session begins its existing asynchronous read. Original request/generation checks continue to fence late completions. Return to all re-reads the same capture. Generic failure keeps the focused target available for the original explicit retry; cancellation and access loss retain the original retirement behavior.

Questions and linked documents retain their original handoff identities, actual child onDismiss receipt, parent visibility checks and full ordered-group validation. An authorized return with a new source snapshot generation can preserve the focused navigation only after those original checks pass. Comparison still uses the complete original group, including partners outside focus. The original reader handoff remains one-use through its existing consume operation.

## Source and fixture boundary

Only the two original SourceStudy consumers and two new fixtures are changed:

- Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchSourceStudy.swift
- Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchSourceStudyView.swift
- Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSourceStudyFocusedNavigationTests.swift
- AnytypeTests/PinkhaResearchSourceStudyFocusedNavigationLifetimeTests.swift

The exact source inverse records eight Core edits and eleven App edits. Static conservation verifies 27 protected complete bodies and 212 prior complete fixture methods: 124 Core and 88 App. Of 137 original production function bodies in the two writable files, 127 are unchanged; the ten intentional changes are enumerated in the conservation report and reversed exactly by the source inverse.

The new fixtures contain 32 Core and 32 App methods. They exercise original Core state transitions, the production index-action factory consumed by the View, and the original Questions/Documents controllers with controlled asynchronous reads. They cover original matching, hidden/full-input preservation, raw query revisions, A→B→A stale callbacks, one-use admission, outside-focus state, late completion, actual dismissal/visibility ordering and focus-preserving return. Their controlled boundaries do not manufacture a concrete Workspace owner or native acknowledgement.

## Acceptance status

The four source bodies are frozen for distinct source review. The publication readback records the exact eventual commit, parent, blobs and canonical tree vectors. Source review and byte conservation are separate from runtime acceptance.

Swift compilation, all new and prior Core/App tests, mounted SwiftUI behavior, Native and device acceptance are **NOT_RUN**. No runtime result is implied by the fixture inventory or source publication.
