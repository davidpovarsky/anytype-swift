# Original ProfileStorage account lifecycle

## Product correction

The current shared83e ProfileStorage keeps the previous Profile when stopSubscription finishes. ServicesDI retains this store as a singleton, and SingleObjectSubscriptionService can return without a first snapshot after catching an underlying subscription error. The next account can therefore retain the previous account's cached profile. The original callback also has no subscription-generation binding.

This change keeps the original ProfileStorageProtocol, SingleObjectSubscriptionServiceProtocol and AccountManagerProtocol. ProfileStorage isolates its session in an actor. A new subscription captures one complete AccountData snapshot and clears the original placeholder. A callback must match the active UUID, the byte-exact current account/technical-space/profile-object identity and the requested object. Stop retires that UUID and clears the cached and published Profile before awaiting the original service. Cancellation at entry prevents registration; cancellation observed after the original start returns retires only that same session.

The synchronous Profile getter and Combine publisher still use AtomicPublishedStorage. The default initializer uses the same Container factories, the singleton registration is unchanged, the original per-instance subId remains, and the request still asks for exactly sharedSpacesLimit. The four original Profile mapping expressions remain. An internal initializer injects the two original protocols for genuine App fixtures.

## Existing ordering and limits

LoginStateService already cancels and drains the actual startup task before calling the original stop sequence. This consumer preserves that contract. It adds no registration queue and does not change the producer's post-await registration. Arbitrary unfenced concurrent stop/start is not qualified. It does not create an atomic cross-service AccountManager transaction: the callback checks the current account synchronously, while the original login/logout fence controls transitions. Cancellation is checked at explicit boundaries and is not claimed to be an atomic publication barrier.

Auth/Login, AccountManager, ServicesDI, SingleObjectSubscriptionService, RPC, SDK, providers, Settings/Profile UI and physical workspaces are unchanged. SettingsViewModel still consumes only its first profile name; no mounted Settings/account-switch journey is qualified by this source change.

## Genuine fixture coverage

The new App fixture uses real AccountData wire-to-model conversion, ObjectDetails, the original asynchronous callback signature and the original Combine publisher. Its driver records requests and retains callbacks; production ProfileStorage performs all acceptance and state changes. Retired callbacks are deliberately delivered after stop/restart.

- `testInitialProfileAndPublisherUseOriginalPlaceholder`
- `testRequestCapturesOneCompleteAccountAndOriginalAdditionalKeys`
- `testCurrentCallbackPreservesAllOriginalProfileFieldsAndPublication`
- `testStopClearsAndRejectsLateCallbackBeforeOriginalServiceReturns`
- `testRetainedCallbackAfterStopCannotRepopulateProfile`
- `testSameAccountRestartRejectsOldGenerationAndAcceptsCurrent`
- `testNextAccountWithoutSnapshotDoesNotRetainPreviousProfile`
- `testLateOldAccountCannotReplaceSuccessfulNextAccount`
- `testWrongObjectDoesNotReplaceCurrentMatchingProfile`
- `testChangedAccountRejectsCallbackAndClearsPriorSnapshot`
- `testChangedTechnicalSpaceRejectsOldTargetEvenWithSameAccountAndObject`
- `testCanonicallyEquivalentAccountIdsRemainDistinctOpaqueIdentities`
- `testCanonicallyEquivalentObjectIdsDoNotSatisfyCapturedTarget`
- `testCancelledStartBeforeEntryDoesNotRegisterOriginalService`
- `testCancelledSuspendedStartDrainsThenStopRejectsRetainedCallback`

Stop and cancellation fixtures use explicit entry/completion expectations and releasable actor gates, without sleep, polling, arbitrary scheduler yields, RPC or a replacement service. The initial author-only fixture is retained before changing two suspended-stop assertions to nonthrowing assertions so a failed assertion cannot skip releasing that gate.

## Verification boundary

GCP source conservation checks verify complete original Git bodies, whole-file forward/reverse changes, preserved protocol/getters/factories/subId/mapping expressions and all15 declared methods. Swift parse/typecheck, App-hosted XCTest, device/simulator, real account-server and mounted UI tests were NOT_RUN. All15 XCTest methods remain NOT_RUN. The fixture uses a candidate-only internal initializer; no baseline run or predicted baseline counts are claimed.

## Ownership

Task1221300368905908; actual agent agent-e5f3e53795564c35a8d9e0db3f7368b4; run chat-3c33b21eeb3f4aae90058dc1f3074308; conversation conv-255b921ab603498188a57fe1ea49dfdb. Base83eac610282470663ef9ae493070ee4576f07d49; isolated normal branch codex/chatgpt-wave15-next-profile-storage-lifecycle-20261208. The unchanged original1691B body is upstream e470937e and SHA2562ae8900dbc17706f9d1ae643b4b09a43a2dbf95aeabcda5a954ab424a1228374.

The exact three-host audit closed all2631 observed groups and all original transports/controller. Dirty exact-scope rows were0; all18 materialized original copies matched. Four broken-Git historical producer scopes remain UNKNOWN and held. No ownership release or physical takeover is inferred. Only ProfileStorage.swift, the new fixture and own documentation are published. Foreign lease payloads, raw ownership packets and runtime wires remain private.
