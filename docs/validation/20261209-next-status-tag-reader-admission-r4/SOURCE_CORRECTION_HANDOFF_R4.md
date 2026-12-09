# Original Status/Tags reader admission correction R4

## Actual source

The isolated source commit is `b8475eb3fe2a9e073e45ebd76b747d24b54305f9`, tree `ca544fd35e24a7300fc11cc65e1f3d347544d537`, with the single normal parent `864f002b5379e6fad75b11856c087f4d4c9f5cc3`. The original R3 source and its historical independent review remain intact. The exact author allocation is Root grant SHA-256 `26367277b941deb0f7b8563b6e4458282f179539127f3e55e9c31eb99bde4ac9`; task `1221359189976854` stays open.

This correction changes only `SelectPropertyListViewModel.swift`, the existing `SelectPropertyListSubscriptionLifetimeTests.swift`, and an appendix to the original provenance register.

## Defect and correction

The independent review identified `STATUS-TAG-READER-ADMISSION-01`: two uncancelled starts for the same readerID could both wait for R0's owner to finish, then independently subscribe. The second overwrote the first stored reader. The existing callback identity fence rejected stale display changes, but did not close the orphaned subscription.

The original ViewModel now claims a unique start identity before the first suspension. It still retires and awaits the genuinely preceding reader owner. After that wait, it installs a subscription only if the same admission, reader/context and uncancelled invocation remain current. A superseded invocation returns; its deferred cleanup cannot clear a newer admission. Actual disappearance invalidates pending starts. The original subscription's cancellation, owner-finish waiting and identity-guarded cleanup remain intact.

A cancelled latest waiter does not revive an older start. Cancellation and a nil reader field are not accepted as owner-drain receipts. Search, configuration and parent fences, retained uncancelled mutation tasks, sticky optimistic uncertainty, original child lifetime and native producer calls are unchanged.

## Genuine regression source

All original 76 methods and assertions remain exact. Three methods are added, for 79 Status App methods overall and 25 methods in the subscription file:

| Added regression | Actual behavior exercised |
| --- | --- |
| Overlapping same-ID replacements | Exactly one surviving subscription, the superseded call returns, current emissions remain usable, queued retired values cannot restore state, and every reader returns on actual disappearance without an orphan-cancelling success shortcut. |
| Cancelled superseded start | Cancellation of the first pending replacement cannot clear the current reader or its readiness. |
| Replaced parent/read identity | Both captured old starts return without subscribing; only a fresh actual identity can subsequently read. |

The fixture drives the real ViewModel and the existing original-protocol selected-model publisher/counters. It enqueues two actual replacement calls, then requires the second to observe a real cancelled R0 subscription while R0's owner still holds its snapshot. A sequential scheduling run fails that qualification. Task priorities only arrange an attempt; they are not evidence that the overlap happened. No production test hook or translated reader model is introduced.

Successful disappearance assertions run before emergency fixture cleanup. The normal overlap case requires all invocations to return without cancelling an otherwise orphaned loser. One regression intentionally cancels the superseded pending start; that specific cancellation is asserted separately.

## Preservation and evidence

The complete changed-body readback and all seven untouched Status bodies plus 26 protected original contracts were read from the immutable source commit: 36 bodies / 532,257 bytes. Twenty-two complete canonical Git tree objects prove exactly the two permitted Swift changes and the register appendix. The original 158 tracked shared source bodies are disjoint from these changes and remain intact.

The complete 156,977-byte preceding register body remains exact; its new appendix is 3,002 bytes. Six recorded byte-position operations reproduce every complete postimage and reverse to every complete preimage. The existing fixture prefix preserves all prior subscription methods and assertions byte-for-byte.

The accompanying documents contain the full reversible operations, all 79 genuine method names, protected original identities, and exact source publication/readback. A normal documentation-only child carries these records; its final immutable tuple is recorded in the author's external delivery.

## Acceptance boundary

This is source implementation and exact source verification. All 79 App methods, Swift compilation, XCTest, mounted UI/RTL, iPhone/iPad, native RPC, persistence and reopened-document acceptance remain **NOT_RUN** here. Independent correction review is a separate owner task.

The earlier original producer-recovery contract gap remains held. This consumer does not infer a durable saved state from optimistic IDs, appearance, search or publisher refresh. The earlier optional standalone settings caller/mounted-dismissal limitation also remains unqualified; this reader correction does not alter it.

Root's active Source432/Core471 execution uses its separate frozen candidate and runtime namespace. No Mac, Swift, Native, original controller, existing checker, producer or shared-candidate mutation was performed by this correction.
