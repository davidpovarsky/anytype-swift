# Direct selection of saved captures

The existing saved-source study can now open a retained capture directly from a native index. The index keeps the original collected order, including repeated references, different editions and links without retained text. Capture UUIDs identify rows and selections. The displayed saved position is only an ordinal.

The immutable Study builds its UUID-to-saved-position dictionary once. The App uses a native List with one row per original UUID and no additional row identity modifiers. Labels and lookups use only the current row. Link-only rows remain visible and disabled, and the list initially scrolls to the capture from which it was opened. Hebrew and English labels use the existing locale, native layout direction and Dynamic Type.

## Authority and reads

Opening the index retires the current card and its callbacks synchronously and creates a new selector generation. The retained input and origin UUID remain in the same session. Selection consumes the selector before the original workspace Model performs its authorized full-group reread. Returning to the origin takes the same read route and creates a new card only after it succeeds. It never restores the old card.

The original snapshot, native-owner, permission and full-group checks remain responsible for read authority. Changed generation, scope, membership, order, capture payload or access cannot publish a selection. Old card, selector and request callbacks cannot affect a replacement. A transient read failure retains the intended target for the original Retry path. Cancellation or access retirement clears the Study. One-use behavior applies to the mutable State retained by the existing App session; it is not a process-wide registry of copied values.

The saved-text renderer and reader handoff are unchanged. Legacy captured text remains viewable through the original renderer, and the original missing-edition reader restriction remains in force.

## Exact source scope

- Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchSourceStudy.swift
- Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchSourceStudyView.swift
- Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSourceStudyNavigationTests.swift

The original ten SourceStudy tests remain byte-identical. WorkspaceModel, WorkspaceView, CollectedSourceReviewView, providers, storage, editor and document protocols are unchanged. The new fixture is under the original Package.swift testTarget path Tests/PinkhaKitTests; no manifest or Xcode registration change is included.

## Verification and open gates

The complete two-file forward and reverse source reconstruction passed on GCP. The new ten tests use genuine original captures, inputs and the production Study state. They cover direct selection, exact UUID identity, duplicate references, editions, link-only rows, full-group drift, origin return, retry and access retirement, stale callbacks and 4,096 original captures. Two asynchronous methods create three real Tasks in total; each held continuation is released and each Task.value is awaited before the final assertions.

Compiler, the new ten Core methods, the unchanged ten Core methods, App typechecking, mounted App behavior, keyboard/VoiceOver/RTL and device acceptance are NOT_RUN. Source review and publication do not close those gates. Later validation must use the complete original PinkhaKit package and pinned TorahInspectorKit dependency.

## Provenance

Base: 83eac610282470663ef9ae493070ee4576f07d49. Branch: codex/chatgpt-wave15-next-source-study-navigation-20261207. Task: 1221261915565113 under the original SourceStudy task 1221205778055067. Root allocation a07de6d07d81d75cc0b6d1823824abdb80bdd0c0ae2b26ca06dc0b5503b2566a covers these three source paths and this documentation prefix.

The complete ownership union preserves all unknown, missing, bare and errored original roots as held. No Mac action, native run, cache mutation, cleanup or shared-ref change is part of this source delivery.
