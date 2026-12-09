# Cross-space participant account lifecycle

The original singleton participant consumer retained its last replay value after `stopSubscription()` returned. A later account's failed registration could therefore leave a newly mounted unified-search consumer with the previous participants. The original Login actor already drains startup and stop; this change does not rely on an alleged overlapping Login call or claim an observed UI incident. The original `FeatureFlags.unifiedSearch` condition remains.

## Original component and behavior

The change is confined to `CrossSpaceParticipantsStorage.swift` and one new original App XCTest fixture. It uses the existing `SubscriptionStorage`, builder, provider and participant conversion. No Auth, Login, RPC, SDK, event dispatcher, aggregator or provider implementation is replaced.

The consumer invalidates its callback generation and sends an empty participant snapshot **before awaiting stop**. It retains an in-flight registration and drains that operation before asking the original storage to unsubscribe. A start that arrives during stop waits for the same retained cleanup. A failed unsubscribe keeps a barrier: an explicit successful stop retry is required before the cached original query may be used again. Several cleanup waiters use the cleanup's identity, so a late waiter cannot clear a replacement generation.

The owning start caller propagates cancellation to its retained registration. If that cancelled RPC returns a successful result, its callback cannot publish, and another start remains blocked until stop acknowledges. Ordinary failed registration remains eligible for an explicit new start. There is no automatic retry loop and no new production timeout.

The public protocol, default factory order, provider lifetime, original vault-wide query and subscription ID, participant conversion/order, and complete sequence pipeline (`subscribe([])`, 300 ms throttle with latest delivery, duplicate removal and type erasure) remain. The baseline introduces only an internal dependency-injection initializer; both baseline and candidate have the identical complete fixture. The production default still invokes the original two factories and creates its storage exactly once.

## Fixed source

- Shared original: [83eac610](https://github.com/davidpovarsky/anytype-swift/commit/83eac610282470663ef9ae493070ee4576f07d49).
- Original consumer: 1,897 bytes; SHA256 `91581305326c7752f6bf69b14834657bc195d7933e2db363a0fd8914f1c9356a`; Git blob `f78bc772c7866d8e7e981fafbe9e527a2e36e196`.
- DI-only baseline: [0714a6456f7792d1e6ef965b51a0f18821e9bc6f](https://github.com/davidpovarsky/anytype-swift/commit/0714a6456f7792d1e6ef965b51a0f18821e9bc6f).
- Candidate: [6ad2382278c20043c5700f9a4acabf78f7c68215](https://github.com/davidpovarsky/anytype-swift/commit/6ad2382278c20043c5700f9a4acabf78f7c68215).
- Fresh upstream develop `7f4faf14b1d14274564a182c223d408527ce028f` contains the identical complete original consumer.

The two whole-file chains contain three DI operations and two lifecycle operations. Their complete forward and reverse application reconstructs the original files. Twenty-four complete original contracts are retained and hashed separately, including the complete Login and unified-search consumers. The original App target membership is checked statically; this is not a test-discovery or typecheck result.

## Fifteen genuine App fixtures

All cases instantiate the original consumer, real `SubscriptionStorage`, `ObjectDetailsStorage`, `Participant` and `ObjectDetails`. The event cases send actual `EventsBunch` messages through the original dispatcher. Only the existing provider/builder protocols and RPC-facing toggler are controlled. The test builder changes only its identifier to avoid sharing one global test subscription; it copies every other field from the real vault-wide builder.

| Case | Boundary asserted |
| --- | --- |
| Original builder and provider | One storage creation and one unchanged vault-wide query |
| Initial sequence | Empty initial replay, without subscribing |
| Complete participant values | Value conversion and original record order |
| Late subscriber | Replay of the current active generation |
| Stop and new subscriber | Previous replay is empty after completed stop |
| Mounted subscriber | Stop sends the empty snapshot through the unchanged pipeline |
| Failed next account | Previous account cannot survive a failed new registration |
| Same-query restart | Fresh values with a reused participant ID replace old account values |
| Failed registration retry | Explicit retry succeeds without an automatic loop |
| Event after stop | Real storage processes the event but its retired callback cannot refill replay |
| Suspended unsubscribe | Callback authority is retired before the unsubscribe RPC completes |
| Suspended registration | Stop retains and drains registration before unsubscribe |
| Replacement during stop | New registration waits for cleanup and survives late cleanup waiters |
| Failed unsubscribe | Start stays blocked until an explicit stop retry succeeds |
| Cancelled registration | A cancellation-insensitive RPC result cannot publish or bypass stop |

The fixture retains and joins every task it creates. Assertions wait at most two seconds; controlled held RPCs have a five-second deadline and are released and joined during teardown. Two inverted observations last 50 ms. These are finite observations, not proof of every possible scheduling order. The rest of those cases also assert the original RPC ordering, call counts, final replay and maximum simultaneously active RPCs. No private production state is called from a test.

A retired callback is distinguishable by the consumer generation. An unlabeled SDK event that arrives after a new original storage callback has been installed is still governed by the original provider/event contract; this consumer cannot identify an event's account from a missing account label. Clearing the stream also cannot retract a value already delivered to a downstream consumer, and the preserved 300 ms throttle is not an instantaneous UI clearing guarantee.

## Verification and remaining acceptance

Actual GCP verification: complete source/inverse checks passed, all five operations replayed both ways, original protocol/getter/default factory expressions conserved, identical fifteen-method fixture, and all 24 original contracts byte-checked. The initial check selected the protocol requirement instead of the actor getter. Its failure and the single source-checker correction are retained; no product or fixture changed.

**Swift typecheck, App tests, Native execution and mounted account lifecycle acceptance are NOT_RUN.** No baseline pass/fail count is predicted. This source packet does not establish complete App, privacy, SDK or device acceptance. The task remains open for the original App route.

## Ownership and resource scope

Task [1221305610297138](https://app.asana.com/0/1219604672449660/1221305610297138), original Engine `agent-e5f3e53795564c35a8d9e0db3f7368b4`, run `chat-3c33b21eeb3f4aae90058dc1f3074308`.

The one original three-host ownership read `job_f85455614701` exited 0 in 65.44 seconds. All 2,600 observed command groups and the GCP controller/three transports closed. Every one of the 18 materialized originals matched the shared source; no exact dirty source or pre-existing fixture was observed. Four materialized copies with broken Git, all missing/bare/unknown registrations, and bounded discovery limits remain held. This author owns only a new isolated branch from the current shared source; no foreign workspace is edited and no owner release is inferred.

The complete raw worktree, policy and authority packets remain private. Safe exact-scope qualification SHA256 `3a213eec271913a6fbdc0e2f4add02c2a323f6d660d8e4544e42d7edc14bd34b`; GCP closure `ea95418240ab2aee2a9fd61c65cacd658adfa24dc16e5ec2ea2338e0a4fb269d`. Remote reader self-absence was not independently observed. The reader did not collect a fresh managed-lease inventory or Mac disk/memory telemetry.

Current authority `3a7e0cc00d515a39fff3a116dd54394b3f1f6b44db607bdcf36e3d2c710f3781` retains source 64 MiB disk / 256 MiB RAM and Native 0. No new Mac query, build or source stage is authorized by this packet.
