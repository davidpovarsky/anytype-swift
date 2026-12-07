# Saved-excerpt occurrence navigation — source candidate

Base: ccd2948038b16edef7224e112a94383348968c9c. Claim: 1221210479402423 under IDEA01.
The Root source grant is bc68a7c171fb00176654a7b8f66820cbf966beb39bc7f4094b44b01fc23c4582.
Allocation: isolated GCP/GitHub source, 64 MiB disk / 256 MiB RAM. No Mac, compiler, native test, provider or device execution has occurred for this candidate.

## Product behavior

The current group's existing saved excerpts can now be searched explicitly. Every nonoverlapping phrase occurrence has its own capture UUID, within-capture ordinal and original UTF-16 range. Original group order, duplicate captures, distinct editions and all link-only members remain intact. Search trims only surrounding query whitespace for matching, uses case/diacritic-insensitive Foundation search with the selected locale, and binds the complete raw query and locale bytes to the accepted result.

Previous and Next select individual occurrences, including several in the same saved capture. A short context highlights the actual original matched text, bounded to 60 preceding, 80 matched and 60 following characters. Ellipses disclose omitted context. The full capture stays in the unchanged saved-excerpt review; no provider position, scroll or editor focus is promised.

At most 4,096 occurrences are displayed. Merely reaching that count does not imply more exist: truncation is reported only after another genuine occurrence is found. Saved-empty excerpts count as saved text; link-only captures are not searched. The existing original edition refusal remains authoritative for a legacy excerpt's reader action.

## Original authority and lifetime

PinkhaResearchTopicDocuments.Input supplies the complete original ordered group witness, including nonmatching and link-only records. The existing WorkspaceModel validates the owner, group and source generation and performs the original authorized native group reread. The new search worker scans only those already retained strings.

Query/locale changes and replacement synchronously discard accepted results and the old selected review before cancelling work. Navigation retires the old card before awaiting the original group reread. Every completion checks its actual request identity and full current input; stale completions and errors cannot replace a newer request.

The unchanged CollectedSourceReviewView supplies its original full selected-capture read, renderer and reader operation. Its existing PresentationHooks add the full group check and consume-once search authority immediately before the original synchronous reader handoff. The new session does not add a provider, repository, source schema, renderer or routing implementation.

The Workspace consumer adds one explicit button and one sheet. Its existing action-retirement paths now also retire the find session. Current presenter identity and all competing original modals are checked at the final handoff. Body checks use the existing cheap owner/snapshot fence; full group encoding is confined to explicit operations.

## Exactly four product paths

- Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchExcerptFind.swift
- Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchExcerptFindTests.swift
- Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchExcerptFindView.swift
- Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceView.swift

All other source paths, including the original Model, ReviewView, SourceStudy, comparison, repository, provider, coordinator and editor/SDK owners, are unchanged. The complete inverse in workspace-consumer-inverse.json restores every byte of the original WorkspaceView.

## Genuine validation proposed, not executed

Ten new XCTest methods exercise real original PinkhaCollectedSource, TorahSourceTransfer, source-context, association, full input and review types. Coverage includes every occurrence, original order/editions, Hebrew diacritics and Unicode UTF-16 ranges, literal/nonoverlapping search, link-only/empty/legacy controls, full record mutations, raw query/locale/scope/generation changes, one-use reader consumption, late errors, actual held Task replacement/cancellation, and the exact 4,096/4,097 boundary.

Both held-Task tests release their actual gate and await the actual test-created Task.value. They are Core lifecycle tests, not actual App/native reader tests. No standalone substitute model or provider is introduced.

The intended later native gate is the whole original PinkhaKit package with these ten methods, plus grammar checks of the two changed App Swift files. No full App typecheck, mounted sheet/keyboard/layout, native read, provider, reader presentation, device or release acceptance is claimed by source review or Core tests. Those project gates remain OPEN.
