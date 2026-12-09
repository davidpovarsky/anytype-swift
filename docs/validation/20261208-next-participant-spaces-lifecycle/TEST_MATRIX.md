# Original ParticipantSpaces lifecycle fixtures

All fifteen methods are source-only, NOT_RUN in the original Anytype App target.

| Method | Genuine boundary |
|---|---|
| `testInitialSnapshotPublisherAndUnknownSharingLimitRemainEmpty` | Original empty snapshot/publisher and unknown profile limit; no subscriptions. |
| `testOriginalJoinPreservesSpaceOrderAndFirstMatchingParticipant` | Original space order and first matching participant across duplicates. |
| `testMissingParticipantKeepsOriginalSpaceAndPermissionCalculation` | Missing participants retain the original space and permission calculation. |
| `testLocalModeUsesOriginalPermissionRules` | Local-only permissions remain the original SpacePermissions result. |
| `testOriginalSpaceLookupAndFilteredPublisherUseJoinedValues` | Original lookup and per-space publisher return the joined original model. |
| `testStopRetiresPublishedSnapshotBeforeReturning` | Stop clears the owned published snapshot before returning. |
| `testStopClearsSharingCountWithoutReplacingOriginalProfileLimit` | Stop clears the owned shared-space count while preserving the profile limit. |
| `testRepeatedStartCannotLeaveAnEarlierConsumerPublishingAfterStop` | Repeated start cannot overwrite a retained task and leave its first consumer publishing after stop. |
| `testRestartReceivesFreshOriginalProviderValues` | A new generation receives original provider snapshots after a completed stop. |
| `testNextStartWithoutParticipantEmissionKeepsPreviousSnapshotRetired` | A generation with no participant value does not retain the previous consumer snapshot. |
| `testRetiredUpstreamCannotOverwriteReplacementSnapshot` | A retained prior upstream continuation cannot overwrite the replacement snapshot. |
| `testCancelledStartBeforeEntryDoesNotObserveOriginalProviders` | An already-cancelled task does not observe providers when entering start. |
| `testRepeatedStopDoesNotStartOrStopOriginalProviderServices` | Repeated stops are inert and do not mutate provider service lifecycles. |
| `testExistingActiveJoiningAndLoadingPublisherSemanticsArePreserved` | Original active, joining and loading filter distinctions remain exact. |
| `testWaitingConsumerDoesNotRetainStorageAndCancelsOnDeinit` | A consumer waiting for its first value keeps weak storage ownership; deinit cancels it. |

The fixture controls original provider protocols and their real publisher/async-stream boundaries. It does not duplicate the production generation state machine. Gates are released explicitly; sources finish on every test exit. A finite timeout is a failure, never a pass or a substitute for an event. Negative observations use a bounded two-second window after an actual retained upstream yield and do not prove every possible schedule. Original Login/provider ordering remains a source contract, not a newly simulated account or middleware service.
