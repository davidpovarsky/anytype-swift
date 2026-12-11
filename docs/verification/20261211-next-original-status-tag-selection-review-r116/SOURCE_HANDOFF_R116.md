# Original Status/Tags selected-value review — R116

## User workflow

The original property picker can now show the complete selection independently of the paginated or filtered option catalogue. The Selected view starts from the original selected option IDs, in their original order, and filters only that local projection. A name lookup adds labels; it does not establish membership. Missing, partial, duplicate or ambiguous lookup results remain explicit rows with their original ID. An empty ID remains visible and cannot be removed through the new row action.

Editable rows provide an explicit Remove from field action through the original removeRelationOptionFromSelectedIfNeeded operation. The option itself is not deleted. The existing catalogue selection, create, edit, duplicate, global delete and Clear operations retain their original implementations. Read-only configuration permits review without mutation.

## Actual callbacks and lifetime

The View captures one selection-review snapshot and its action adapter for each render. The snapshot includes the original reader, parent, complete selected membership, query, mode and metadata revision. The adapter checks that exact witness before admitting a row action. It also retains the render's original mutation availability, so a callback created while disabled cannot acquire permission after a pending operation or child presentation finishes. Row removal is consumed once before the original mutation begins.

The selected-ID label read is separate from catalogue search. It uses the original ID-based SearchService API and keeps membership authoritative in the original selected-options publisher. Membership changes, including A-to-B-to-A changes, retire the old read. Cancellation and same-request replacement cannot release or overwrite another read. A local query change does not start a new label lookup.

The original retained workflow continues to own writes. API return, replacement model, child dismissal, late completion and unconfirmed optimistic failure use the existing lifetime and uncertainty barriers. The change does not add a durable acknowledgement, rollback, retry of an uncertain write or an authoritative recovery claim. The original configuration remains a snapshot.

## Original presentation

Known labels reuse the existing Status or Tags row renderer. The original search binding and IME handling are retained. The small new copy follows the existing locale and right-to-left mechanisms. The actual rendered catalogue actions also retain their complete snapshot, including the catalogue used to interpret delete offsets.

## Source and fixture boundary

The only changed production files are SelectPropertyListViewModel.swift and SelectPropertyListView.swift in the original Select property-details directory. Two new AnytypeTests files exercise the real view-model action adapter and retained workflow: SelectPropertySelectionReviewTests.swift and SelectPropertySelectionReviewLifetimeTests.swift.

The source delivery contains 38 new App methods: 20 selection-review methods and 18 lifetime methods. All 79 existing Status/Tags fixture methods and 33 protected full source/fixture bodies are preserved exactly. Of 29 existing production function declarations, 26 remain byte-exact; only the existing disappearance, selected-options subscription and rendered option-row adapters receive the explicit local integration hooks. The original mutation implementation remains byte-exact.

The new cases cover complete and hidden membership, incomplete or ambiguous metadata, local query and mode changes, stale rendered callbacks, disabled-render admission, exact delete-offset identity, partial reads, cancellation, ABA, replacement before write success or failure, shared uncertainty, read-only configuration and real child-dismissal boundaries. Fixture lifecycle events are supplied to the original adapters; they are not a mounted SwiftUI timing result.

## Immutable parent and register

The publication parent is 7e721162456b89bf057a46d27f1ad1b1d3eaea97, tree 84d4d5c652f944e1b5f95bbb652b5de4b84a28b0. Its complete 257,067-byte exception register is retained, followed once by this change's 3,255-byte appendix. The current R107 source and documentation remain unchanged.

The companion manifest records every exact source/register body. The method inventory records all 38 new and 79 preserved declarations. The conservation record identifies all five whole forward/inverse chains and the current-parent joins. The complete original frozen source proof has SHA-256 d82393585031258a7b57535fc25038a6b66dfffc962535ab633fca8f24b0475d. The documentation-only register correction has SHA-256 1913509abbb14a86864f7e296a3afa567b9ad571232f32e0578467785faa3b83; all four reviewed Swift bodies remain identical.

## Acceptance boundary

All new App38 and preserved App79 methods are NOT_RUN. No Swift compiler, full App test plan, native RPC, device, SDK, mounted UI, keyboard or RTL runtime acceptance was performed. Static byte conservation and source review do not assert those runtime results. The full original App acceptance plan is unchanged.

The acceptance baseline is the original Source529 / Native886 at 7e721162456b89bf057a46d27f1ad1b1d3eaea97, with 1,313 App methods before this change. R116 adds 38 App methods; their combined arithmetic is 1,351, without creating or replacing a complete App test plan. The recorded R122 Source attempt returned NO_DISPATCH and does not establish a source freeze or Native acceptance. Independent R124 review cleared the four frozen Swift bodies; its only requested correction was this current-state documentation.
