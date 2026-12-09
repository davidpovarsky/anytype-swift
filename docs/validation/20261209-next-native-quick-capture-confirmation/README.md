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

The Git repository contains both AnyTypeTests and AnytypeTests paths. This new
fixture follows the original six Quick Capture files under AnyTypeTests/Services.
The existing App project and casing configuration are untouched; original host
membership must be verified when the separately owned Apple test window opens.
Parent IDEA08 and overall product acceptance remain open.
