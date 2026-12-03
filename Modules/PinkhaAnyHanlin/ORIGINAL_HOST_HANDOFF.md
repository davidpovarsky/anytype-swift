# Original Pinkha host handoff barrier

PRO-02 source follow-up to router `6f7c80cfb00edbd11372c7ac7ccb30a225f028a4`.
The parent owns Native qualification and final assembly; PRO-03 owns release.

The original router, Any host and Heart read/write host now expose
`invalidateAndDrainForHandoff() async throws`. This is a checked terminal barrier
for the same original host. The canonical presentation owner must also finish
the original SDK agent's ordered conversation-store drain and its existing
receipt-state check before admitting a successor for that conversation.

The barrier synchronously revokes the original router, awaits the original
write/Torah cancellation drains, and joins the actual pending native document
read callback. The existing `PinkhaHanlinReadRace` still returns cancellation or
timeout promptly to its original caller. Only the separate handoff waits on its
existing `operationEnded()` signal; there is no second reader or polling loop.

Every reserved invocation must then have original metadata matching its exact
invocation, logical tool and host context. Missing metadata means a pending
native operation. A mismatched receipt or uncertain native effect fails the
barrier. Repeated calls join the same checked task and retain any failed outcome.
No effect is replayed to obtain a receipt. Existing nonthrowing modal close APIs
remain compatible and must not be treated as this checked handoff barrier.

The UI owner keeps the retired presentation when the checked barrier fails.
It must not unregister that outcome as a successful replacement, create a second
writer, clear the original journal or fabricate a durable receipt.

Two additional focused tests use the actual router and original read race: a
native callback held after ordinary cancellation has returned, and the bounded
missing/uncertain/mismatched/settled original-write receipt dispositions. The
write fixture performs no editor mutation and supplies no device evidence.
No tests were executed by this author; the parent runs the first Native cohort.
