# Returned Home object validation

## Result and scope

This source candidate checks the original createObject return before issuing the
second original setHomepage write. Its parent is
6d0e25e0cb187f8b7f2cca46aa4d48d95dcf63b5. Only the original
HomepagePickerService implementation, protocol comments, three new service/App
regression methods and this source handoff/register appendix change.

The original ObjectActionsService calls response.details.toDetails(). That
conversion checks a valid object ID but does not bind the returned Space to the
request. Previously the service immediately called setHomepage with that ID. The
ViewModel checked the returned Space only after the service had completed this
second write. This is a source-demonstrated ordering gap; no native malformed
response or production incident is claimed. Missing IDs are already rejected by
the real protobuf converter, while ObjectActionsServiceProtocol can return an
ObjectDetails created through its public initializer. Both boundaries remain
unchanged. An empty ID is also the original raw empty Home value.

The new check requires a nonempty object ID and request Space, and byte-exact
UTF8 equality of returned and requested Space identifiers. It runs before the
original setHomepage call. Rejection retains the original ObjectDetails and
request Space in the existing HomepageCreationFailure; the existing consumer
publishes its unexpectedResult notice, retains uncertainty and rejects a repeated
creation/Widgets write. It does not publish a successful Home result or navigate.

## Preserved behavior

All valid three-choice creation calls, arguments and native order are unchanged.
A failed create still propagates its original error without inventing an object.
A failed or cancelled setHomepage still retains its original error and complete
ObjectDetails. Direct Widgets selection is unchanged. There is no new native
producer, authority, permission rule, request journal, retry, rollback, storage,
network transport or cross-session recovery contract. App HEAD and the Mac
source/build lane were not changed by this worker.

## Validation and required acceptance

All five existing service test method bodies and the entire original two Home
lifecycle fixture files are byte-identical. The three new original App methods
cover four invalid-return cases plus the actual original service-to-ViewModel
path: missing ID, missing Space, foreign Space, canonical-equivalent but
byte-distinct Space, and retained failure without Home completion/retry. The last
case drives the real ViewModel with the real service and the existing protocol
fixture, rather than a replacement predicate implementation.

Source conservation and git diff --check pass. The unchanged 165 Package files
and all 363 current PinkhaKit paths retain their parent bytes. Swift compilation,
App/native/mounted UI/RTL/device tests have not run. The genuine App suite is now
HomepagePickerServiceOutcomeTests 8 + HomepageCreateOperationLifetimeTests 36 +
HomeWidgetsHomepagePresentationLifetimeTests 44 = 88 methods. Root must run
these on the exact accepted App candidate using the original App producer and
validator; prior source review and PDF/native component receipts do not qualify
this change. The current 6d source remains separate until normal integration.
