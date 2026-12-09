# Original Quick Capture confirmation lifetime

## Change and source basis

The native Quick Capture space-conflict dialog previously retained only the
target SpaceView. Each button then started an asynchronous task, and the
coordinator selected its current document when that task entered. The destination
lookup could suspend again before source deletion and editor replacement. A
retained confirmation or a replaced/dismissed coordinator could therefore apply
an earlier action to a later local draft context.

This change is based on the complete original sources at
53496cef8035465f2a4f356e70eb814acf97e6df. It changes only the original coordinator
view and view model, adds one App-host component fixture, and records this source
handoff. The original service, draft/storage types, native providers, editor,
producer contracts, and all six existing Quick Capture fixture bodies remain
unchanged.

The product source commit is [881e13ddb303e6c9cc508cb83554875c2440e7a1](https://github.com/davidpovarsky/anytype-swift/commit/881e13ddb303e6c9cc508cb83554875c2440e7a1).
It contains exactly the two original production files and the new fixture. The
validation documentation is published in a subsequent evidence commit.

## Behavior

The original dialog now presents an immutable confirmation containing the target,
source object/space byte identities, original document instance and coordinator
generation. Its buttons call synchronous admission methods. Admission checks the
current review and source, consumes that review and sets the processing state
before creating the asynchronous task. Repeating the action cannot admit the
same review again.

The coordinator checks the captured source after destination cleanup and after
the original destination lookup, before calling the existing clearDraft method.
Opening a newer draft retires the review and cancels an owned conflict operation.
Dismissal retires the generation before awaiting that operation and retains the
original decision about empty-draft cleanup. A late destination result cannot
clear the replaced source or publish over a newer editor.

The old asynchronous SpaceView entry points are preserved for existing callers
and the original lifecycle fixture. They capture their source at method entry,
then use the same admission and await checks. A target-only legacy call cannot
describe which draft a caller saw before invoking that method; the UI uses the
new reviewed-confirmation overloads for that earlier interval.

The existing service already captures explicit identifiers at entry, checks
cancellation around reads and before native mutation, and respects a positive
native deletion acknowledgement. This consumer change preserves that contract.
If clearDraft returns success after cancellation and the coordinator still owns
the same source, it opens the already resolved target. If the coordinator has
been dismissed or replaced, that old owner receives no editor publication.
Cancellation is never reported as evidence that an acknowledged deletion did
not happen.

The local witness is not a content revision, account generation, conditional
delete or distributed transaction. It does not make the native service atomic,
prevent a concurrent remote edit, or change the original storage guarantees.

## SwiftUI presentation handling

The presenting value captures the complete review. The button handles it
synchronously, without an extra unstructured UI task. Explicit Cancel is
review-specific, so an old cancel closure cannot retire a newer confirmation.

SwiftUI also sets the presentation binding to false when a dialog action is
selected. That binding therefore hides the presentation without independently
revoking its action. Explicit Cancel, a new draft operation and coordinator
dismissal retire the review. The implementation does not claim that the bare
binding distinguishes a popover outside-tap from action dismissal. Actual iPad
popover and iPhone action ordering remain part of App/device acceptance.

Apple's original API documents action-driven dismissal and the presenting-data
capture:
https://developer.apple.com/documentation/swiftui/view/confirmationdialog%28_%3Aispresented%3Atitlevisibility%3Apresenting%3Aactions%3Amessage%3A%29

## Source checks and runtime qualification

The accompanying JSON records exact original/candidate hashes, reversible
two-file edits, all six retained original fixture hashes and the new 24-case
fixture inventory. The checks use source bytes and Git metadata. They are not
Swift compilation or execution.

The new fixture instantiates the original QuickCaptureCoordinatorViewModel,
uses the existing QuickCaptureServiceProtocol and OpenedDocumentsProviderProtocol
boundaries, and uses the repository's original MockBaseDocument. Controlled
continuations supply late success/failure or cancellation ordering; they do not
stand in for a native-engine integration test.

The cases cover successful keep/discard, exact identifiers and request order,
once-only admission, retained/explicit cancellation, SwiftUI presentation
ordering, same-instance ABA reopening, dismissal, byte identity changes, draft
replacement across awaits, pre-cancellation, failed target/clear, positive
acknowledgements, late content/move-conflict prompts, and preserved legacy calls.

Every controlled continuation is resumed before fixture teardown waits for its
tracked original tasks. Factory registrations and its shared cache are restored
only after those tasks drain. Waits have a five-second failure bound. The fixture
requires the original App host, with exclusive ownership of its Factory test
window. No alternative executable, service implementation or copied coordinator
is used as the system under test.

The new witness cases require the new consumer API, so this whole new fixture is
not claimed to compile on the old baseline. The original six fixtures remain the
unchanged regression set. Native compilation and execution of both the existing
regression set and the new candidate cases are still required.

All of the following are NOT_RUN for this source handoff:

- Swift parsing, type checking and original App build.
- The new 24 cases and the existing six-fixture regression set on this head.
- Real native RPC, CSQLite, storage preservation, offline/synchronization.
- iPhone and iPad sheet/dialog/editor interaction, including outside-tap,
  keyboard, Undo/Redo, retained actions and account changes.
- Product acceptance and TestFlight distribution.

## Original test target placement correction

The initial product commit placed the new fixture beside the six original
Quick Capture files under AnyTypeTests/Services. Complete current project
metadata established that the original App test target synchronizes the
case-distinct AnytypeTests root. The original plan selects that target.

The normal successor
[04937f6582c1fdeda0130587a0cd58cbfd5f8496](https://github.com/davidpovarsky/anytype-swift/commit/04937f6582c1fdeda0130587a0cd58cbfd5f8496)
therefore moves only the new fixture to
AnytypeTests/Services/QuickCaptureSpaceConflictConfirmationTests.swift.
Its complete blob 67458350c413f754e9752e949a30329640bd67ac and all 24 case bodies
are unchanged. The two production files, all six original fixture paths/bodies,
project, scheme and test plan are unchanged.

This resolves the new fixture's source-path mismatch with the existing
synchronized group on case-sensitive checkouts. It is source membership evidence,
not an Xcode build or test-discovery result. The two historical test roots and
the existing fixtures' host behavior remain original; no broad directory rename
was performed. The initial source-review-r1.json is retained as the historical
881e13 source snapshot. test-membership-and-placement-r2.json records this
successor and the complete metadata findings.

Factory is already an explicit original test-target dependency and Frameworks
entry. The original App Sources group includes ServicesDI.swift, whose
unconditional @_exported import Factory exposes Container to the existing
@testable import Anytype fixture pattern. No speculative import change was
made, and App compilation remains NOT_RUN.

## Remaining original asynchronous boundaries

onDismiss retires the review/generation before it awaits the owned conflict
task. That await includes an already admitted original service/RPC call.
Cancellation signals the task; the consumer cannot force native cancellation,
undo an acknowledged deletion or bound an RPC whose original completion has
not returned. The original parent may consequently wait for that cleanup before
opening another capture sheet. This is a lifetime drain, not an atomic service
transaction or a claimed cancellation guarantee.

The separate original send action, Boolean clear-draft dialog/clear action and
content/sync subscriptions have further asynchronous publication and identity
boundaries. They remain unchanged by this space-conflict fix and require
separately scoped review and native acceptance. No ordinary device reproduction
of those remaining boundaries is claimed.

Parent IDEA08 and overall product acceptance remain open.
