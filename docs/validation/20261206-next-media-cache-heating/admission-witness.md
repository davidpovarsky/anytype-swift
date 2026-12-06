# Read-only admission witness

The fourteen method bodies are identical in baseline and candidate. A replacement Task's creation, a yield, or an unrelated actor barrier does not prove that specific update has entered the service. The fixture therefore does not use those as an admission fence.

The test-only extension method mediaFixtureAdmission runs on the real MediaCacheHeatingService actor. It uses Mirror only to observe stored-property shape and admission state. It returns a Sendable value and never mutates or resumes a continuation.

Known baseline shape: fileService and scheduledDownloads.
Known candidate shape: those two plus desiredDownloads, updateRevision, reconciliationInProgress and reconciliationWaiters.

Missing, duplicate, unexpected or mistyped fields throw. Scheduled IDs are not used to generate expected results. The candidate admission fence requires the test's current desired IDs, a held permit and a queued waiter, or actual caller completion. Test cases admit one uniquely identified desired update at a time before advancing to the next. The baseline fence requires the actual matching original protocol entry or actual caller completion.

All acceptance assertions examine genuine protocol entry/return events, completed caller Tasks, final configured protocol effects, cancellation context and finite call counts. The independent-instance control permits two actual operations in flight, so the fixture is not globally serializing the original dependency.

The actor witness is present only in the test file. No production observation method, fake model, reconstructed callback or backend request token is added. Native compile/runtime remains NOT_RUN; both source layouts and the helper require independent review before native allocation.
