# Original Heart row-header host source

This source adds an explicit original-editor route for the separately defined
Heart R4 row-header command. It is based on coherent source
`15a7bf4754c2c88ffb17dfed2f403af50516c9d4`, whose parents preserve the b849 SDK
and d577 original editor. It does not activate an artifact or a public writer.

`PinkhaHeartTableNative.availability` currently returns
`missingQualifiedGeneratedBinding`. Its private generated call is nil.
`buildOriginalHeartTableStateModel` therefore refuses before opening a protected
outbox, obtaining the seed, creating a session, or invoking native code. A later
artifact integration must supply the genuine generated Lib API and exact
qualified profile in a separately reviewed change. No handwritten C symbol,
runtime flag, ANY selected owner, or read capability activates this route.

## One original document and owner

The explicit assembly accepts the actual already-opened handling-mode
`BaseDocument`. It reuses the existing editor controller, table renderer,
services, menu and `EditorDocumentWriteOwner`. It does not ask the global
document provider for another document. The default assembly and nil service
paths retain their original behavior.

The real document has a passive generation. It becomes available only after the
original successful open installs its view, and retires before close or loss of
the existing editing permissions. Account, document and session captures join
the original owner. A `PinkhaNativeReadLease` contributes retirement of the
actual opened native Space; it is not writer authority.

The attached session obtains the original mnemonic through `SeedService`, then
uses the original masked `WalletCreateSession` call. Only an exact current
account, Full scope and unassociated grant is eligible. Its owned creation task
is retained before suspension and is never cancelled after dispatch. Caller
cancellation closes admission and requests cleanup; it does not discard a
late native result. The grant is assigned before the outer owner's postflight.

The original source contract matters here: application `CreateSession` returns
nil result on every error; the Full mnemonic branch returns the token only with
nil error. Original `StartSession` installs the token immediately before its
successful return. The middleware copies token fields only from a non-nil
result, and nil error maps to the generated response's null error. Consequently
the original `Invocation` error-first check cannot discard a token-plus-error
response on that pinned route. The uncancelled owned creation task also prevents
its internal cancellation wrapper from discarding the successful response.
Future artifact qualification must retain this original contract; source
analysis is not proof of arbitrary linked native bytes.

Retirement waits for creation, original owner/native children and actual
lifetime admissions to finish, then closes only the owned token through the
original masked `WalletCloseSession`. A failed close retains the same session
and token. `BaseDocument` strongly retains the coordinator through that failure,
and the original owner retains the document. Ordinary view disposal cannot
discard this recovery state. Explicit close may retry the same cleanup; it
cannot reopen the previous generation or create a replacement owner.

## Row command and retained request

The added row-menu item appears only with the explicit attachment and an exact
single original row selection. It derives the actual `rowId` and header state
from `ComputedTable`; computed cell identifiers never stand in for a row.
Bounds, row consistency and original table membership are checked again before
use. The action does not call `fillSelectedRows`, add cells, normalize topology
or split a multi-row selection into separate writes.

The two experimental labels, `Make header row` and `Remove header row`, remain
English. The exact original row-menu enum and Loc catalogs have no suitable
existing header-row title to reuse. Hebrew translation and actual RTL/menu
acceptance remain required; this source does not claim either qualification.

The UI reserves the existing owner's scheduled mutation synchronously before
creating its Task. Capture creates one original 64-hex operation ID and retains
the exact immutable capture input. The later Apply uses the exact native
`retainedRequest` bytes from the capture result. The host does not reconstruct
the request from its view model. Native Full-session/current-owner/CAS and
signed-record checks remain the authority for the operation.

Capture and Apply remain distinct durable attempts. A complete Apply response
reservation must succeed before the original queue can enter native Apply.
Predictable capacity refusal leaves the existing capture intact. There is no
automatic Apply replay after cancellation, response loss, a failed retention,
status, or restoration.

## Same protected storage and finite capacity

`AnyStructuralIntentJournal` and `AnyHeartTableIntentOutbox` share one internal
protected chain core. The original ANY scope bytes, API and record encoding
remain unchanged. Heart uses an explicit separate scope/family in that same
protected implementation; it does not impersonate `AnyTorahWorkspace`, create
a second backend, or add an independent native store.

| Bound | Source behavior |
| --- | --- |
| Physical record | At most 1 MiB, including JSON/base64 metadata |
| Protected chain | At most 32 MiB and 4096 sequence rows |
| Observations | Existing finite 64-observation limit |
| Original capture input | At most 16 KiB |
| Retained native request/result | Original source bounds; request bytes remain exact |
| Apply carrier reservation | 19,577,516 raw bytes, tied to the reviewed R4 encoder shape |
| Raw chunk | 512 KiB; each physical row includes its own base64 padding/metadata |

The Apply bound is a source-specific upper bound, not a claim that every future
24-MiB native transport is admitted. Splitting this maximum into 38 raw chunks
requires 26,103,404 base64 bytes, including 48 bytes of additional per-chunk
padding. Full metadata/attempt/finalization rows are reserved too. Existing
request size and already-spent audit rows can therefore make an otherwise
valid native capture ineligible for Apply. The host refuses that subset before
dispatch; it neither raises the physical limits nor truncates a result.

Every durable state transition consumes actual capacity. Complete raw replies
are retained before JSON/protobuf interpretation. Partial physical failure
retains the existing prefix and poisons the current outbox instead of rolling
back or repeating native work. If an actual returned packet cannot be written,
the owning coordinator retains its exact memory bytes and error, suppresses
delivery/replay, and remains attached in read-only recovery. This memory state
is not a durable success or a crash-recoverable native receipt.

## Explicit recovery boundaries

`retainedStates()` exposes the same protected operation and uncertainty data.
`status(operationID:)` and `discardUnconsumedCapture(operationID:)` require the
exact retained native request; they do not create or refresh a capture.

`retryNotDispatchedCapture(operationID:)` is an explicit caller operation. It
reads the exact original local capture input and uses
`reserveNotDispatchedCaptureRetry` only when every earlier capture attempt has
the durable `notDispatched` reason. It preserves the original operation ID,
selection bytes, audit rows and spent capacity. A begun, partial or unknown
attempt refuses. This entry ends after the new capture response is retained;
it does not implicitly continue Apply. Status or explicit discard can then use
the returned original request. There is no general Apply-retry method.

If capture began and no complete native input was retained, current status and
discard cannot fabricate that input. The operation remains retained and
read-only. A separate retrieval-for-discard native successor has been proposed;
it is not implemented or activated by this Swift source and does not add new
recovery types here. That future retrieval must never make recovered DATA an
Apply grant or weaken the original token fence.

## Independent event and result handling

The closed carrier decoder checks exact keys/types, duplicate JSON keys,
correlation, action/state combinations, closed errors, canonical base64 and
bounds. Native `WriterResult` and original `pb.ResponseEvent` are decoded
independently. A later result/currentness error cannot erase an independently
eligible fresh successful command event. Status, discard, capture, repeated
Apply, failed command and response-loss recovery never offer a new origin event.

The queued bridge uses the original `prepare`, synchronous queued `begin`,
durable attempt marker, native return, raw retention and `finish` sequence.
Actual completion is settled before the caller resumes. Cancellation after
native begin does not interrupt retention. Missing or failed retention is
reported separately from a native command outcome.

The original constant committed-event binding is captured before the native
interval. If it is absent, or only the ordinary expiring mutation binding is
available, event delivery is withheld while the raw packet remains retained.
The same is true if the original handler is unavailable. No fallback owner or
new event authority is constructed after the command.

An eligible event is decoded by the original generated Swift protobuf decoder.
Its original bytes and model must agree, including unknown fields. Scope,
account/document/session generations and actual controller/model mount identity
are checked before the protected one-use origin-offer marker. Only then is the
original `InvocationSettings.handler.eventHandler` called under the committed
binding. The returned marker means that the handler returned, not that every UI
subscriber delivered, that other sessions received anything, or that a new
native ACK was fabricated.

Passive event context travels through the original EventsBunch actor, model
converter, BaseDocument GCD hop and Combine/UI consumers. Actual lifetime
admissions allow already-admitted synchronous model work to finish and drain;
retirement blocks later admissions. No subscriber executes under a new lock.
The original conversion remains O(document size). Checks between synchronous
publications and before queued completions prevent a subscriber that retires or
replaces the document from receiving subsequent stale effects. Ordinary events
with no Heart context and the pre-existing semantic route keep their original
paths.

## Source validation boundary

The four focused test files contain 24 authored methods, all **NOT_RUN**:
12 Host transport/protected-outbox methods, six original Protobuf queue and
retention methods, and six Anytype passive event/selection/lifetime methods.
They use explicit component DATA and actual production helpers. They do not
construct a native session, fake a signed ACK, claim a loaded-session UI result,
or supply an always-skipped acceptance test.

No Swift typecheck, compiler, native/Apple test, generated-binding integration,
artifact build, profile activation, consumer change or runtime application has
been performed for this source tranche. Genuine loaded Full-session create /
Apply / event / drain / close acceptance remains a later qualification with the
actual artifact and original editor. Source-only tests cannot replace it.
# Explicit recovery of an uncertain original capture

The separate native retrieval source is private `767c9babcdb370fc6cc351fbfe7242b8fec985fe`, tree
`c82462dc9b51e17f95e3ed455083698e8c208689`; its published API-provenance counterpart is
`e96031040ccefdaa9e45ac21c9a0142385be70f3` with that exact tree. This Swift successor is based on
original editor `902153cd41f87b388d598d5f3a6c185857617b4c` / tree
`15ba1824bc3b3b26808c5e37dc677c8ce7d668e8`. Source publication does not qualify a native artifact.

`retrieveUncertainCaptureForDiscard(operationID:)` is an explicit original-owner read using the
stored capture input and the same retained Full session. Its independent seventeen-field carrier
can report available-for-discard, unavailable, or pending. An available response retains the exact
original request with **discard-and-status-only** provenance, including when the same token made
the original capture. It cannot enter `retainedInput`, Apply, native event publication or an ACK.
A later status result cannot promote that provenance. The call ends after retention and reporting;
the user/host must separately request status or discard. Missing native state is not permission to
recapture, renew a token, create another operation, or mark an uncertain operation terminal.

The four original writer actions and their transport decoder remain unchanged. The added native
bridge uses the original prepare/queued begin/finish and cancellation-retention implementation,
with no committed-event binding. `qualifiedCaptureRecoveryCall` is deliberately **nil**, just as
the original writer binding remains nil. No handwritten C/Lib declaration, profile flag or source
capability marker supplies authority. A genuine generated artifact and separately reviewed binding
are required before either operation is available.

## Same protected journal and bounded continuation

No second store/core, namespace or owner is introduced. Old record bytes and APIs retain their
existing interpretation. The additive recoverable-capture reservation forecasts the local capture,
capture response, one lookup response and one bounded discard response under the original core lock
before its first physical row. The future promises are durable and counted on reopen and on every
later append. They transfer to actual attempt/chunk credits; no spent row or byte is recycled.
An older binary that does not recognize the added record kinds refuses that scope without rewriting
it. This source does not claim that an older host can resume newly written recovery records.

The physical limits stay 32 MiB / 4,096 rows / 1 MiB per row, with 512-KiB raw chunks. The native
retrieval response keeps its 8-MiB-plus-4-KiB bound. The exact original discard return path has no
variable identity/model/request/event payload: its four 64-hex correlations and all seven maximum
closed error slots total at most **1,316 compact JSON bytes**. The new discard reservation is 4 KiB,
bound to encoder SHA-256 `a9d8ca5d0fa37671992f665043ecc967b4333cf026d6ebe2eefc496f43f6e3c2`
and the original Page/application/service discard path. It does not change native generic caps.
The smaller path accepts only that discard success/error shape; a larger or malformed packet stays
uncertain, with actual returned bytes retained by the original failure boundary. It is never an ACK.

Including per-chunk base64 padding, 8-KiB chunk metadata and six 64-KiB controls for each dispatch,
one supported new capture → explicit lookup → explicit discard reserves at most **24,114,568 bytes
and 57 operation rows**. Existing allocation/scope rows and other promises must also fit. This is a
capacity guarantee for one admitted continuation, not a native-state, storage-health or unlimited
retry guarantee. An explicit Apply must independently fit its original full reply allowance before
unused recovery promises are released. If it cannot fit, the existing discard continuation remains.
Status preserves the held discard allowance. Repeated losses require fresh explicit admission.

Legacy partial captures receive no fabricated historical reserve. A new lookup and discard forecast
must fit all retained bytes before any interruption/reservation row is written; otherwise their full
physical checkpoint remains unchanged and read-only. Replaced-owner and physical-poison refusals
remain in force. Unavailable/pending lookup results do not invent request bytes or revoke native
authority independently held by the original token.

All 24 earlier authored methods remain byte-exact and NOT_RUN. Ten additional decoder, actual
protected-backend and original-queue component methods are also NOT_RUN. Their synthetic carrier
DATA is not a native Full-session, signature, event-delivery, UIKit, Hebrew/RTL or three-app result.
No Swift compiler, Apple environment, linked artifact/profile or product activation is qualified here.
