# Independent original CrossSpaceTypes source peer

**Verdict: SOURCE_CLEAR_PENDING_ORIGINAL_APP15_ACCEPTANCE.** No actionable source defect or producer correction is requested.

The reviewed consumer is fixed at `291b06f53a19b0aa42ad704089c3336c49d811ba`; the current source leaf is `730084b381bc0b2a5692ac1016f5adf400b02ecd`. Engine retains ownership of both the original consumer and its fixture. This review writes only its own GCP evidence directory.

## What was verified

The independent read fetched forty complete fixed Git bodies, totaling 550,411 bytes, including the unchanged current-leaf source and fixture. Complete bytes, SHA-256 and Git blob identities matched the retained GCP originals. All twenty-three protected original contracts matched. The complete original-to-baseline two-operation chain and baseline-to-candidate four-operation chain were replayed forwards and backwards. Four separate one-commit comparisons confirmed the exact source and documentation scopes.

The complete original Login, query builder, provider, subscription storage, RPC-facing toggler and stream contracts were read. The original UnifiedSearch Types observer and type-index mapping were reviewed in their complete bodies. Stop retires the generation and empties the consumer replay before its first suspension, then cancels and drains a pending registration before unsubscribe. A replacement waits for cleanup. A cleanup UUID prevents a late waiter from clearing newer state.

The failed-stop barrier is necessary: the original storage retains its cached query when unsubscribe throws, and its same-query fast path can replay that state. Only an explicit successful stop retry clears the barrier. Ordinary registration failure still permits an explicit retry. Default construction, all thirteen query properties, complete ObjectDetails/order and the original 300 ms stream behavior remain intact.

## Fixture and acceptance limits

The identical baseline/candidate fixture contains fifteen real XCTest methods. It uses the actual consumer, SubscriptionStorage, ObjectDetailsStorage and original event dispatch. The test seam supplies a unique original query identifier and the real storage; only the RPC-facing behavior is held or failed. Late-event tests prove the original storage actually processed the event. Finite task release, cancellation and joins are retained.

All fifteen App methods, Swift compilation, actual test discovery, Native, mounted UI and device behavior are **NOT_RUN**. The Xcode synchronized test-folder membership was checked statically only. Two 50 ms inverted fixture observations do not prove every possible interleaving or performance.

Clearing replay cannot retract an already delivered or downstream-throttled value. Consumer generations cannot identify the account of an unlabeled event delivered through a newly installed callback. Cancellation is cooperative; the original stop/account drain remains necessary. No cross-account atomicity is claimed.

## Retained reviewer correction

The first independent checker stopped on a reviewer-only substring-count assumption: `SubscriptionStorage(subId:` also appeared within the factory declaration name. Its original checker and complete failed execution remain retained. The single literal correction counts the actual `let storage = SubscriptionStorage(subId:` call. The corrected checker completed all ninety source assertions with exit zero. No producer source, fixture or guard was modified, and no Swift test was executed.

Only the seven files listed in `DELIVERY_R1.json` are approved for unchanged normal publication. Full authority, fleet/heartbeat and raw Git response packets remain private. This review does not release resources or transfer source ownership.
