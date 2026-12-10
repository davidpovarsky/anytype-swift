# Original API and lifetime review — R34

## Purpose

The Sources facet now supports a complete chapter review: choose a logical chapter, inspect its grouped sources and occurrences, then select one occurrence in the existing whole-document review. The original explicit Reveal action remains authoritative.

## Original mechanisms reused

| Boundary | Actual original input or action | R34 behavior |
| --- | --- | --- |
| Accepted locations | PinkhaDocumentSourceLocations.Projection and its complete Input | Reads every original record and native block; never filters the input before validation. |
| Chapters | PinkhaDocumentOutline rows and the Sidebar's complete orderedBlockIDs | Validates exact raw block identity and original row order, then groups occurrences by logical ancestors. |
| Source identity | PinkhaDocumentSourceOccurrenceReview.SourceID | Retains raw kind, provider and canonical-key identity. Every complete original occurrence record remains present. |
| Consumer lifetime | Exact Sidebar object, libraryPresentationID and sectionContents.presentationID | Requires both original visit epochs, including coalesced facet departures and returns. These are local freshness witnesses, not native permissions. |
| Rendered context | Actual View session/locations compared to the live Sidebar context | Rejects a retained View value after its original input or session was replaced. |
| Selection | Actual original occurrence focus(nil), then select(rowID) | Prepares a copy, consumes the chapter ticket revision, then assigns the actual original presentation state. |
| Native navigation | Existing takeReveal, revealLocation and native SourceLocations request | Unchanged. Chapter selection neither calls a native route nor grants reveal authority. |
| Targets | Original PinkhaKitTests package target and synchronized AnytypeTests target | New fixtures use their original target locations; no scheme, plan, project or Package changes. |

## Complete witness and grouping

The new Input checks the full original projection input, complete native block order and all outline rows. Raw UTF-8 comparison covers heading IDs, titles and parent IDs; level, depth and child status also participate. The original source Input retains every canonical record, including records not displayed, unknown fields, edition payloads and native text. No hash of a partial list substitutes for those comparisons.

A chapter includes its heading and descendants until the next heading of the same or higher level. The before-first-heading segment is separately available, as is a document without headings. Folded content stays in the original complete order.

A semantic passage can intersect more than one chapter. Each chapter contains the same full original row, and the UI states that original reveal opens the first containing block, which may be in another chapter. A repeated display entry does not create another stored association or a new native target.

An unavailable original location is assigned only to Unassigned location. An old record.blockId cannot establish a current chapter. The UI keeps the unresolved count visible and qualifies zero verified counts. Such rows remain inspectable, while the original Reveal remains unavailable.

## Actual action sequence

The View captures the current chapter snapshot and ticket. Its action obtains the live Sidebar context and requires equality with the actual rendered occurrence context. Presentation admission then checks the captured ticket, the complete current witness and exact section membership.

Transfer copies the real original occurrence presentation, validates its accepted context, clears its source-group filter through the original focus method, and selects the exact original row through the original select method. Only after both succeed does it consume the chapter revision and assign the live occurrence state. The View then scrolls to the original review. Failure does not consume a successful action or overwrite a newer original occurrence state.

There is no suspension, provider read or native callback in this handoff. Original explicit Load/Stop and actual onDisappear retire the chapter presentation along with the existing occurrence state. The new observation epoch changes on explicit retirement; clearing an invalid context does not create an onChange regeneration loop.

## Source verification and fixtures

The whole-file inverse records every changed line region, every new file and the exact register append. All 100 original Sidebar and 19 original Associations lexical func/init declarations are unchanged; computed-property and View-body changes are accounted separately. The original occurrence presentation's full source suffix is exact. The extractor is comment/string-aware lexical analysis, not a Swift compiler or AST claim.

Five retained original fixture files and 96 methods remain unchanged. Twenty new Core methods exercise the actual new projection against original source-location values. Twenty-four new App methods exercise the actual new presentation and the actual original occurrence presentation, including retained callback closures, close/reopen and facet epochs, different live owners, loading/failure, unselected data changes, wrong membership, one-use transfer and cancellation.

NSObject in those App fixtures supplies local identity only. The fixtures do not create a fake provider, native owner, renderer, storage acknowledgement or host callback. Static target membership and complete source conservation are checked; SwiftUI mounting is a separate outstanding gate.

## Limits and required acceptance

All Swift compilation, Core20, App24, the preserved original tests, mounted SwiftUI, native navigation, device layout, RTL and accessibility acceptance remain NOT_RUN. The distinct source peer is pending at publication. Normal Git publication and static source proofs do not satisfy any runtime gate.

The original complete source-location reader still controls data availability and cancellation. The feature adds no durable persistence, no authoritative reload or recovery API, no owner-wide release, and no native allocation.
