# FINAL02 — captured import values in the original Properties Sheet

## Product delta

The existing imported-document mount now supplies a read provider through the
SwiftUI environment to the existing `AnyNativePropertiesView`. The sheet keeps
its current native fields, native Type picker, visibility customization, source,
topic and word actions, and writable-value operations. An additional read-only
section labels the four historical author/time roles as **Original imported
values**, with Hebrew and English text. It distinguishes an absent captured
field, explicit null, false, zero, empty text and empty structured values.

Every production read calls the existing mount's `withDocument`, obtains that
document's exact `sourceObjectID` and `sourceFactsDirectory`, and invokes
`AnyNativeImportedSourceFactsStore.read(..., lease:)`. The original owner checks
the current account, Space, native run, membership, original mapping and document
before and after the callback; the store checks native source-fact records and
signed immutable creation. The UI adds its own mounted-editor identity checks
before and after awaiting that operation. A closed/replaced sheet or superseded
read cannot publish late data or errors. A failed refresh clears the previous
historical display rather than presenting it as a successful current read.

No native producer, persistence store, source join, derived property write,
document Type or original editor was replaced. The new section has no editing
control and does not restamp historical author/time values into current native
metadata.

## Existing persistence and cold-open route retained

Exact baseline `dfed8b31e11e0358d8199032fb2fc2fc14a541ac` already contains:

- `Anytype/Sources/Pinkha/Migration/PinkhaMigrationSelectionStore.swift`
  (`968adf75b9ad772b46ac1bc62e23af484a3b09b5`): encoded preservation,
  content and ordinary references, original journal/archive locators, hashes and
  private filesystem durability barriers.
- `PinkhaMigrationRunOwner.swift`
  (`4aace27a9f65e80c63e8c64b1d1ea319142249af`): retention inside the
  actual destination body before the producer's delivery fence.
- `PinkhaImportedDocumentsPresentation.swift`
  (`6c5c3f2e6267e0b8f3b406905d07ff4b8ed346dc`): saved selection,
  exact imported document listing, cold mount, replacement and drain.
- `Modules/PinkhaAnyUI/Sources/PinkhaAnyUI/AnyNativeImportedDocumentMount.swift`
  (original `2790e7d65b275ee55db2cb2f1cf685480d88a4e7`): original
  `owner.openContent`, `withDocument`, native editor policy, original editor
  mount and owned cleanup.

These are preserved; a second locator store would duplicate existing product
work. A historical `readCompletedCheckpoint` is never promoted to native
admission. Source facts remain historical captured values, even though access
to them is checked under current native authority.

## Scope and ownership

This delta edits only the existing imported mount and Properties View, adds one
downstream read/presentation file and one focused test file. It does not edit
FINAL03's `AnyNativeDocumentView`, `AnyDocumentPresentation`,
`AnyLibraryPresentation` or shared `TorahEditorSession`.

The ordinary Library's direct document route does not yet supply this imported
mount context. That route remains an explicit integration gap pending the
original C14/session owner accessor; this delta does not infer imported identity
from a title, catalog carrier, xKey or an arbitrary path. The already-present
saved-import browser is the concrete production entry for this section.

## Ordinary Properties read seam and cancellation

A public `AnyNativeImportedPropertiesResolver` environment value now supports
the existing ordinary Library editor without replacing its navigation or cached
presentation. The resolver is absent by default. Its caller must supply the
current original persistence/context admission; it is not an authority grant.
It receives the real current editor's object, workspace, client and native
session. The UI rechecks the exact mounted editor and returned facts'
workspace/generation around that read.

The resolver ID belongs to the live presentation owner and must remain stable
across body renders. The sheet task additionally keys the mounted editor and
Properties presentation identities. Closed/reopened child requests cannot
reuse an earlier provider closure. An original imported mount's provider takes
precedence when it is present.

The presentation retains each actual read Task. Deactivation synchronously
cancels all retained work; each outstanding load joins its read before ending.
This includes reads started from Retry, which are not SwiftUI task children.
The original context consumer is responsible for awaiting `closeAndDrain`
before it returns or throws. A successful nil result hides the section for an
ordinary document with no completed import. A thrown admission/read failure
remains an explicit error and is never changed into that nil result.

The App's Scene adapter is a separate dependent leaf: FINAL01 owns the additive
exact destination selector in the existing `PinkhaMigrationSelectionStore`.
No ordinary Library connection is claimed from this resolver seam alone.

## Focused verification

New suite:
`PinkhaAnyUITests/AnyNativeImportedPropertiesPresentationTests`.

| Method | Cases | Boundary |
| --- | ---: | --- |
| retiredReadCannotPublish | 2 | Close/reopen while a read is pending |
| supersededReadCannotReplaceLatest | 2 | Older success/error after current completion |
| revokedReadCannotPublishCapturedValues | 1 | Original owner unavailable after await |
| closedSourceDoesNotRead | 1 | No read when owner already closed |
| preservesOriginalValueStates | 1 | Value presence/scalars and Hebrew/English display |
| absentImportIsNotAReadFailure | 1 | Captured values, no matching import, denied read |
| retirementCancelsTheOwnedRead | 1 | Cancellation reaches the actual retained read Task |

These seven methods/nine cases exercise the actual UI presentation model's
publication boundary and value rendering. Suspended inputs are explicit
component test controls, not a replacement for the original native source-facts
store or C14 acceptance. Existing native source/admission tests are not rewritten.

At publication: Swift typecheck, component execution, full App build, current
native migration/import/cold reopen, sheet rendering and physical iPad acceptance
are **NOT_RUN** for this delta. FINAL02 root owns the shared original App/UIKit
cohort and must retain actual results before changing that status. Original
UseDestinationArtifacts rejection and all previous failed receipts remain intact.

The first attempted original PinkhaAnyUI package resolution timed out after its
existing 600-second wrapper before executing any test. Its raw failure remains
with FINAL02 Native QA. No Host/SDK substitute was used; the seven methods/nine
cases above are still NOT_RUN on this forward leaf.
