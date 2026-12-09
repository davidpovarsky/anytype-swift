# Explicit edition-name removal in original history

## Source result

The original Editions list now offers **Remove edition name** for a selected named bookmark. A native confirmation identifies the exact name, its naming date and its native revision ID, and states that the native revision remains in history. The operation removes only the selected name through the existing bookmark store. The original history, restore, comparison and naming implementations remain in place.

Product commit: `b3fb21989378ad1cd4522623e665e3649da98388`  
Product tree: `9a05462d6adbfea43b74c77e74e45ba64a26f4f7`  
Fixed parent: `c1376dd0b09a755fdc4112520f5bb5240039587c`

This handoff is **source-only**. The 28 new Core cases and 9 new App cases have not been executed. Swift grammar/typechecking, original package/App tests, mounted confirmation behavior, iPad/iPhone, native ownership/RPC/Undo acceptance, SDK and distribution are **NOT_RUN** for this change.

## Original components and scope

The five Swift paths are:

- `Anytype/Sources/Pinkha/Authoring/RevisionBookmarks/PinkhaNativeRevisionController.swift`
- `Anytype/Sources/Pinkha/Authoring/RevisionBookmarks/PinkhaRevisionHistoryView.swift`
- `Modules/PinkhaKit/Sources/PinkhaKit/Authoring/RevisionBookmarks/PinkhaRevisionNameRemovalPresentation.swift`
- `Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaRevisionNameRemovalPresentationTests.swift`
- `AnytypeTests/Pinkha/Authoring/PinkhaNativeRevisionNameRemovalTests.swift`

The first two extend the delivered original consumer and host. The new Core value is transient consent/outcome state used directly by that controller and View. It has no persistence, history producer, provider or native writer authority.

Fourteen complete forward/inverse edits reconstruct the exact two original preimages. Every existing controller method body and every original View helper body is retained. The only original busy-storage change separates the existing operation flag from this new consumer's own busy lease; existing callers continue to assign their original flag through the same property. New completion cannot release an original operation's busy flag.

The original bookmark store, schema, 256-name capacity, native metadata adapter, Coordinator, EditorDocumentWriteOwner and all six original revision fixture bodies / 47 methods are unchanged. Whole-tree comparison limits the product delta to these five leaves; every other subtree or leaf is inherited from the fixed parent.

## Confirmation, identity and admission

Preparation selects one exact currently displayed bookmark. Its opaque ID, native revision ID, name and date are retained unchanged. Byte-distinct Unicode forms are not silently normalized. Multiple rows that match the store's existing String ID semantics are refused as ambiguous.

The captured scope includes the actual consumer controller identity, presentation identity, original history generation, object/space bytes and a fresh review identity. The controller borrows the actual original owner's `childSourceBinding()`; it never constructs a successful source binding or alternative writer. The original binding carries the producer's source/account generations and parent retirement. The unchanged original editing permission remains necessary.

Confirm synchronously consumes the captured review and claims this operation's busy lease before creating its actual task. A duplicate Confirm or a late native dialog setter cannot admit another removal or cancel the already admitted one. A setter from an older review cannot cancel a newer review.

The native confirmation text and controls follow the current original history host. Hebrew/English labels, semantic controls, accessibility identifiers and existing leading/RTL layout conventions are supplied in source. Their mounted rendering, Dynamic Type, VoiceOver and outside-tap behavior require actual device acceptance; no such behavior is reported as observed here.

## Original storage boundary

The controller validates its frozen scope, exact review, original owner identity, editing permission and actual child binding before the original list call, after that read and immediately before entering the unchanged remove API. The fresh list must still contain the complete reviewed row. Missing or changed rows yield a not-started, refresh-required result; another target is never substituted.

The mutation is exclusively:

```swift
try await bookmarks.remove(id: request.review.bookmark.id)
```

The existing store accepts only an ID. It performs its own asynchronous metadata reread/decode/CAS and uses its existing Swift String ID comparison. The consumer's complete-row/UTF8 witness is checked at entry; it is **not an atomic expected-row argument carried through that producer**. A same-ID change inside the unchanged store interval remains an original contract boundary. The native metadata adapter's existing permissions, root validation, expected-value handling and readback remain intact. No cross-client atomicity claim is added.

No native revision deletion, checkpoint rewrite, schema migration, automatic bookmark eviction or capacity increase is introduced. Other original metadata writers remain governed by their existing owner and producer contracts.

## Outcomes and refresh

A normal return from the original remove call is that call's acknowledgement. The consumer records it before checking any later read/cancellation boundary. Later cancellation cannot turn that observed normal return into a failed mutation.

If the original call was never entered, failure is recorded as **not started**. If it was entered and throws, the result is **unconfirmed**; the metadata may already have changed. This includes an original owner `completedWithoutOwnership` throw. The consumer neither claims rollback nor automatically retries removal.

After acknowledgement, the controller independently reads the original bookmark list. It publishes that list only if the frozen source, review and original binding remain current. A failed or cancelled read preserves the acknowledged outcome and displays an explicit refresh-required state.

The retry control only lists names. It cannot create a new removal request or dispatch another mutation. If a current read finds the name present again, the UI reports that current presence without reversing the earlier per-call acknowledgement or removing it automatically. A further removal requires a new explicit choice and confirmation.

While a post-operation list remains unverified, the existing naming/restore/general-refresh buttons are disabled through this consumer's View hooks. The dedicated read-only list refresh remains available when the operation is no longer busy. These are local consumer controls, not a global lock over other original metadata writers.

## Lifetime and original operations

The controller retains every actual task admitted by this new consumer, keyed by its operation identity. Departure, replacement or original history-generation change retires only this review's publication authority and requests cancellation only of this consumer's tasks. Handles and the owned busy lease remain retained until the actual task reaches its finalizer. Cancellation is cooperative; it is not proof that an original call or RPC did not finish.

A late completion cannot settle a replacement presentation or another review. A normal original return after UI retirement is not converted into a failure; the retired UI simply does not receive a result. A separate own busy lease prevents these finalizers from clearing an existing naming/restore/comparison operation's flag. No existing task or producer lease is cancelled or released by this consumer.

## Source fixtures and membership

The new Core fixture contains 28 methods / 253 assertion-call declarations. It exercises exact bookmark/source identity, ambiguous/canonical Unicode IDs, one-time confirmation, stale setters, cancellation after acknowledgement, pre-entry versus entered failure, read-only retries, retired completions and actual unchanged-store behavior.

The store cases exercise the original 256-name limit, explicit removal at full capacity, exact preservation/order of all remaining entries, a subsequent save with the limit unchanged, two names referencing the same native revision, reopening, unknown/missing metadata, an intervening CAS change and a protocol write followed by an error. Their small metadata fixture implements only the existing metadata protocol; it does not claim native persistence, account authority, Undo or distributed synchronization acceptance.

The App fixture contains 9 methods / 74 assertion-call declarations. It uses the actual original controller, owner and canonical MockBaseDocument to verify refusal without a qualified original source binding, retained editing permission, retired ownership, byte-changed document/space identity, stale presentation identities, standalone Core reviews, original busy ownership and task cancellation. It does not synthesize successful native authority or replace global services.

The App fixture lives under canonical lower-case `AnytypeTests`. Full fixed-ref project metadata shows the synchronized AnytypeTests root is attached to the original App test target; the new path is not a membership exception. The original test plan includes that whole target without selected/skipped-case filters. The package's unchanged Swift 6 source and test targets cover the new Core files. Project, scheme and test-plan files are unchanged. Membership is source-qualified only, not a compiled-target or test-run result.

## Pending actual acceptance

The next acceptance must use the original owner/host and a separately coordinated Apple allocation. It should compile and execute the new cases alongside the preserved original suite, then exercise explicit Cancel/Confirm, repeat callbacks, source/account/history changes during each await, real metadata ACK/error/readback, cancellation that ignores an in-flight native call, departure/reopen and the original naming/restore/compare flows. Mounted iPad/iPhone confirmation, keyboard/navigation, Hebrew/RTL, long names, Dynamic Type and VoiceOver remain to be observed.

The preserved producer's ID-only reread/CAS interval must remain visible in acceptance reporting. This source delivery does not claim to have changed that producer contract.

`SOURCE_PROOF.json` contains full exact edits, body hashes, original preservation and tree qualification. `FIXTURE_INVENTORY.json` names every new and retained fixture method and records NOT_RUN explicitly.
