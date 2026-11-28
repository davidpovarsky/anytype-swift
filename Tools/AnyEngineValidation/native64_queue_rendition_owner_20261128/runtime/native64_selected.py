#!/usr/bin/env python3
"""Source-only boot/lifecycle and broker extension for the N-owned qualifier.

There is no entry point, source installer, cache-release path or process owner.
Only a separately reviewed N controller may call these functions, after its
actual E Native117/Swift23 receipts and explicit Root cache/runtime grant.
The historical boot/broker derivation retains N24 attempt1 c83aa7aa. The
current N owner separately admits recovered attempt2 06c1 and its be5d successor.
The complete rendition union and its explicit test-only cleanup are source
inputs; the separate C16 cohort is not selected or qualified by these functions.

Three boot commands retain their17 parents/16 children; a fourth SDK command
selects five broker parents/two children. Separate24/33/7 evidence must join.
The four affected embedded and three affected broker parents run once; no
untouched migration, Files, ACL or networking cohort is selected. Linux Go
wrappers/core do not qualify generated gomobile or Apple bindings or an app.
"""
import json
from pathlib import Path, PurePosixPath

PROTOCOL = 'pinkha-embedded-boot-lifecycle-extension-v1'
MIB = 1024**2
SDK_PREFIX = '.runtime-artifacts/sdk-source/'
OFFLINE_PATH = '/mnt/development/projects/worktrees/anytype-w1-functional-migration-20261127/Tools/AnyEngineValidation/native_source_preservation/linux_outbound_denial.py'
OFFLINE_SHA = '6eaca8b9602f9c1c7fce4b8a176759ad1a10577c0ee74eddb3264992976e86b1'
LIFECYCLE_SOURCE_COMMIT = '584d8eb7423e61823aa67c173312b742d540a27f'
N24_SOURCE_COMMIT = '94fd763d459210b496557894628333d466abae73'
PRESERVED_DONOR_SHA = 'c83aa7aaeeee3c40f488b93573c162f253cae8f18856594187cbd301b0c3acb6'

ASSET_ROWS = json.loads("{\"selection.json\":{\"bytes\":6893,\"sha256\":\"dde922871f07cb3f124d53999ee950fd9f1d04ed5784bf28c2fe90c1b6b9c8c0\",\"mode\":384},\"composition.json\":{\"bytes\":9025,\"sha256\":\"7822a8c641331259b23f2569adaddb34095ec4b86b0f44fd11bd1932ed571e1f\",\"mode\":384},\"native-production-source.json\":{\"bytes\":372320,\"sha256\":\"5206276e3071eeac65784c08a6981b5300eb9017b084c0052db0b2afe46dc74e\",\"mode\":384},\"native-qualification-source.json\":{\"bytes\":374143,\"sha256\":\"8c263f483b327c76d511b6b5786654f64743df9a300741f0ef8760f25b216c3c\",\"mode\":384},\"payloads/boot-binding/internal/embedded/embedded.go\":{\"bytes\":15885,\"sha256\":\"3b734dd4b3d05c51c4afec4e914d3c637d41e34c9545fd7749bc1aba8b09ae82\",\"mode\":384},\"payloads/boot-binding/internal/embedded/network_binding.go\":{\"bytes\":2162,\"sha256\":\"df3e4bdd15dfedbda827cf53f6b65c1179a6b63a3c74617302b8ae91432992a6\",\"mode\":384},\"payloads/boot-binding/internal/embedded/network_binding_test.go\":{\"bytes\":6426,\"sha256\":\"9346d49093706e152fd0da02b571fd037974c9ecbbc41871c2193df50c425740\",\"mode\":384},\"payloads/boot-binding/mobile/android/network_binding.go\":{\"bytes\":1137,\"sha256\":\"6850eb04ff0ae46c7a14da7495047d1f58aa399964d8baf97aa74ec4ef7c3e21\",\"mode\":384},\"payloads/boot-binding/mobile/android/network_binding_test.go\":{\"bytes\":1106,\"sha256\":\"3eee3e3661d30c483f5952036ab9737e81186da8862d4a7eb896b5ce564117e5\",\"mode\":384},\"payloads/boot-binding/mobile/ios/anylib_binding.go\":{\"bytes\":1966,\"sha256\":\"9ec543d57dfd550aedff75c561f55e1297d37d4d43f8a177a6e12e53d3442ec5\",\"mode\":384},\"payloads/boot-binding/mobile/ios/anylib_binding_test.go\":{\"bytes\":1007,\"sha256\":\"ce1c00f8bcd2746c6d5f13775004fa9352a6340c7d3e69880d7a00924a301b21\",\"mode\":384},\"payloads/embedded-lifecycle/internal/embedded/embedded.go\":{\"bytes\":16440,\"sha256\":\"7e04af3c356e2b7596540e69b54b7b1e390d00610e2cf2202e8356b1e17a9154\",\"mode\":384},\"payloads/embedded-lifecycle/internal/embedded/lifecycle_reservation_test.go\":{\"bytes\":19960,\"sha256\":\"e92092ec1469323c9a0631dfd01cbad1973a6f1a54ab0deabb9c4ed8768ad026\",\"mode\":384}}")
PHASES = json.loads("[{\"label\":\"embedded-boot-lifecycle\",\"package\":\"github.com/anyproto/any/internal/embedded\",\"parents\":[\"TestLifecycleReservationCoversPendingLegacyAndBoundStarts\",\"TestLifecycleCancelledPendingStartCannotSkipPreviousDrain\",\"TestLifecycleGracefulStopFencesNextGeneration\",\"TestLifecycleGracefulStopWaitsAfterStopNow\",\"TestLifecycleLateReadyCannotRepublishStoppedGeneration\",\"TestLifecycleFailedStartReleasesReservation\",\"TestConcurrentLegacyAndBoundStartsShareOneManagedRuntime\",\"TestBoundNetworkOfficialUsesNativeParserAndPreservesDefaults\",\"TestBoundNetworkCustomPreservesExactIdentityAndConfiguration\",\"TestBoundNetworkRejectsUnrepresentableIdentityBeforeFilesystem\",\"TestBoundStartCapturesExactBootAndCannotBorrowRunningIdentity\",\"TestStartAddressStop\",\"TestDoubleStartIsAlreadyRunning\",\"TestBadDataDirIsBadDirError\",\"TestStartStopRestartNoLeak\"],\"tags\":[],\"testTimeout\":\"120s\",\"commandSeconds\":240,\"expectedEvents\":31},{\"label\":\"android-bound-core\",\"package\":\"github.com/anyproto/any/mobile/android\",\"parents\":[\"TestBoundMobileResultCarriesExactIdentityAndClearsFailure\"],\"tags\":[\"gomobile\"],\"testTimeout\":\"60s\",\"commandSeconds\":180,\"expectedEvents\":1},{\"label\":\"ios-bound-core\",\"package\":\"github.com/anyproto/any/mobile/ios\",\"parents\":[\"TestBoundCArchiveCoreCarriesExactIdentityAndClearsFailure\"],\"tags\":[],\"testTimeout\":\"60s\",\"commandSeconds\":180,\"expectedEvents\":1}]")
SUBCASES = json.loads("{\"TestLifecycleReservationCoversPendingLegacyAndBoundStarts\":[\"legacy-core\",\"bound-core\"],\"TestLifecycleFailedStartReleasesReservation\":[\"empty-directory\",\"invalid-mode\",\"bound-network\",\"runner-failure\"],\"TestBoundNetworkRejectsUnrepresentableIdentityBeforeFilesystem\":[\"missing\",\"malformed\",\"duplicate\",\"empty\",\"space\",\"tab\",\"nul\",\"del\",\"long_ascii\",\"long_utf8\"]}")
EXPECTED_SELECTION = json.loads("{\"admission\":\"The qualification owner must bind the exact full physical source, toolchain, selected runner identifiers, resources, deadlines, child custody and final source witness before execution. This file authorizes no execution and relaxes no resource gate.\",\"affectedExistingParents\":[\"TestStartAddressStop\",\"TestDoubleStartIsAlreadyRunning\",\"TestBadDataDirIsBadDirError\",\"TestStartStopRestartNoLeak\"],\"affectedExistingSource\":{\"bytes\":10883,\"sha256\":\"44270ad3062652ef091a0808eb1d247202e7b55dc4c935099293e7dfe9796b32\",\"sourceRelativePath\":\"internal/embedded/embedded_test.go\"},\"apple\":\"NOT_RUN\",\"bootParentsByPackage\":{\"internal/embedded\":[\"TestBoundNetworkOfficialUsesNativeParserAndPreservesDefaults\",\"TestBoundNetworkCustomPreservesExactIdentityAndConfiguration\",\"TestBoundNetworkRejectsUnrepresentableIdentityBeforeFilesystem\",\"TestBoundStartCapturesExactBootAndCannotBorrowRunningIdentity\"],\"mobile/android\":[\"TestBoundMobileResultCarriesExactIdentityAndClearsFailure\"],\"mobile/ios\":[\"TestBoundCArchiveCoreCarriesExactIdentityAndClearsFailure\"]},\"bootSourceCommit\":\"f372f5e243427822df27bf8bd2ba51bf8206c644\",\"combinedWithExactN24\":{\"childEvents\":31,\"executedEvents\":0,\"notAnExecutionPlan\":true,\"parentEvents\":26,\"selectionPath\":\"Tools/AnyEngineValidation/native_bound_http_source_20261128/test-selection.json\",\"selectionSHA256\":\"87d1ca5bf68563f50d7557b350ffd15e0ffcd496db62d67ac3eba07111fb0590\",\"sourceCommit\":\"94fd763d459210b496557894628333d466abae73\",\"totalEvents\":57},\"compilation\":\"NOT_RUN\",\"exactParentMethods\":[\"TestLifecycleReservationCoversPendingLegacyAndBoundStarts\",\"TestLifecycleCancelledPendingStartCannotSkipPreviousDrain\",\"TestLifecycleGracefulStopFencesNextGeneration\",\"TestLifecycleGracefulStopWaitsAfterStopNow\",\"TestLifecycleLateReadyCannotRepublishStoppedGeneration\",\"TestLifecycleFailedStartReleasesReservation\",\"TestConcurrentLegacyAndBoundStartsShareOneManagedRuntime\",\"TestBoundNetworkOfficialUsesNativeParserAndPreservesDefaults\",\"TestBoundNetworkCustomPreservesExactIdentityAndConfiguration\",\"TestBoundNetworkRejectsUnrepresentableIdentityBeforeFilesystem\",\"TestBoundStartCapturesExactBootAndCannotBorrowRunningIdentity\",\"TestBoundMobileResultCarriesExactIdentityAndClearsFailure\",\"TestBoundCArchiveCoreCarriesExactIdentityAndClearsFailure\",\"TestStartAddressStop\",\"TestDoubleStartIsAlreadyRunning\",\"TestBadDataDirIsBadDirError\",\"TestStartStopRestartNoLeak\"],\"expectedChildEvents\":16,\"expectedChildren\":[\"TestLifecycleReservationCoversPendingLegacyAndBoundStarts/legacy-core\",\"TestLifecycleReservationCoversPendingLegacyAndBoundStarts/bound-core\",\"TestLifecycleFailedStartReleasesReservation/empty-directory\",\"TestLifecycleFailedStartReleasesReservation/invalid-mode\",\"TestLifecycleFailedStartReleasesReservation/bound-network\",\"TestLifecycleFailedStartReleasesReservation/runner-failure\",\"TestBoundNetworkRejectsUnrepresentableIdentityBeforeFilesystem/missing\",\"TestBoundNetworkRejectsUnrepresentableIdentityBeforeFilesystem/malformed\",\"TestBoundNetworkRejectsUnrepresentableIdentityBeforeFilesystem/duplicate\",\"TestBoundNetworkRejectsUnrepresentableIdentityBeforeFilesystem/empty\",\"TestBoundNetworkRejectsUnrepresentableIdentityBeforeFilesystem/space\",\"TestBoundNetworkRejectsUnrepresentableIdentityBeforeFilesystem/tab\",\"TestBoundNetworkRejectsUnrepresentableIdentityBeforeFilesystem/nul\",\"TestBoundNetworkRejectsUnrepresentableIdentityBeforeFilesystem/del\",\"TestBoundNetworkRejectsUnrepresentableIdentityBeforeFilesystem/long_ascii\",\"TestBoundNetworkRejectsUnrepresentableIdentityBeforeFilesystem/long_utf8\"],\"expectedParentEvents\":17,\"expectedTotalRunAndPassEvents\":33,\"generatedABI\":\"NOT_PRODUCED\",\"newLifecycle\":{\"explicitChildren\":[\"TestLifecycleReservationCoversPendingLegacyAndBoundStarts/legacy-core\",\"TestLifecycleReservationCoversPendingLegacyAndBoundStarts/bound-core\",\"TestLifecycleFailedStartReleasesReservation/empty-directory\",\"TestLifecycleFailedStartReleasesReservation/invalid-mode\",\"TestLifecycleFailedStartReleasesReservation/bound-network\",\"TestLifecycleFailedStartReleasesReservation/runner-failure\"],\"parents\":[\"TestLifecycleReservationCoversPendingLegacyAndBoundStarts\",\"TestLifecycleCancelledPendingStartCannotSkipPreviousDrain\",\"TestLifecycleGracefulStopFencesNextGeneration\",\"TestLifecycleGracefulStopWaitsAfterStopNow\",\"TestLifecycleLateReadyCannotRepublishStoppedGeneration\",\"TestLifecycleFailedStartReleasesReservation\",\"TestConcurrentLegacyAndBoundStartsShareOneManagedRuntime\"],\"privateControlledRunnerParentCount\":6,\"realExportManagedAccountFreeParentCount\":1},\"noUntouchedMigrationNetworkOrFilesReplay\":true,\"originalStartAddressStopDeduplicatedAcrossBootAndLifecycle\":true,\"packages\":[{\"parents\":[\"TestLifecycleReservationCoversPendingLegacyAndBoundStarts\",\"TestLifecycleCancelledPendingStartCannotSkipPreviousDrain\",\"TestLifecycleGracefulStopFencesNextGeneration\",\"TestLifecycleGracefulStopWaitsAfterStopNow\",\"TestLifecycleLateReadyCannotRepublishStoppedGeneration\",\"TestLifecycleFailedStartReleasesReservation\",\"TestConcurrentLegacyAndBoundStartsShareOneManagedRuntime\",\"TestBoundNetworkOfficialUsesNativeParserAndPreservesDefaults\",\"TestBoundNetworkCustomPreservesExactIdentityAndConfiguration\",\"TestBoundNetworkRejectsUnrepresentableIdentityBeforeFilesystem\",\"TestBoundStartCapturesExactBootAndCannotBorrowRunningIdentity\",\"TestStartAddressStop\",\"TestDoubleStartIsAlreadyRunning\",\"TestBadDataDirIsBadDirError\",\"TestStartStopRestartNoLeak\"],\"path\":\"./internal/embedded\",\"tags\":[]},{\"parents\":[\"TestBoundMobileResultCarriesExactIdentityAndClearsFailure\"],\"path\":\"./mobile/android\",\"tags\":[\"gomobile\"]},{\"limitation\":\"Linux core/shim test does not qualify generated Apple C ABI or a framework.\",\"parents\":[\"TestBoundCArchiveCoreCarriesExactIdentityAndClearsFailure\"],\"path\":\"./mobile/ios\",\"requiresCGO\":true,\"tags\":[]}],\"protocol\":\"pinkha-embedded-lifecycle-and-boot-source-selection-v1\",\"sourceOnly\":true,\"status\":\"NOT_RUN\",\"swiftAffectedMethod\":\"AnyEmbeddedRuntimeTests.testRealManagedRuntimeLifecycleAndControlBoundary\",\"swiftTestsRun\":0}")
EXPECTED_ACTIONS = json.loads("[{\"action\":\"replace\",\"after\":{\"bytes\":15885,\"nativeMode\":384,\"sha256\":\"3b734dd4b3d05c51c4afec4e914d3c637d41e34c9545fd7749bc1aba8b09ae82\"},\"before\":{\"bytes\":15460,\"nativeMode\":384,\"sha256\":\"a1b52dda8a4232d544242f27bf13bc8a6f4b4832be5d90be2baf0ffa222c2088\"},\"carrierCommit\":\"f372f5e243427822df27bf8bd2ba51bf8206c644\",\"carrierPath\":\"Tools/AnyEngineValidation/native_boot_network_binding_20261128/overlay/any/internal/embedded/embedded.go\",\"kind\":\"production\",\"sourceRelativePath\":\"internal/embedded/embedded.go\",\"stage\":\"boot-binding\"},{\"action\":\"add\",\"after\":{\"bytes\":2162,\"nativeMode\":420,\"sha256\":\"df3e4bdd15dfedbda827cf53f6b65c1179a6b63a3c74617302b8ae91432992a6\"},\"before\":null,\"carrierCommit\":\"f372f5e243427822df27bf8bd2ba51bf8206c644\",\"carrierPath\":\"Tools/AnyEngineValidation/native_boot_network_binding_20261128/overlay/any/internal/embedded/network_binding.go\",\"kind\":\"production\",\"sourceRelativePath\":\"internal/embedded/network_binding.go\",\"stage\":\"boot-binding\"},{\"action\":\"add\",\"after\":{\"bytes\":6426,\"nativeMode\":420,\"sha256\":\"9346d49093706e152fd0da02b571fd037974c9ecbbc41871c2193df50c425740\"},\"before\":null,\"carrierCommit\":\"f372f5e243427822df27bf8bd2ba51bf8206c644\",\"carrierPath\":\"Tools/AnyEngineValidation/native_boot_network_binding_20261128/overlay/any/internal/embedded/network_binding_test.go\",\"kind\":\"test\",\"sourceRelativePath\":\"internal/embedded/network_binding_test.go\",\"stage\":\"boot-binding\"},{\"action\":\"add\",\"after\":{\"bytes\":1137,\"nativeMode\":420,\"sha256\":\"6850eb04ff0ae46c7a14da7495047d1f58aa399964d8baf97aa74ec4ef7c3e21\"},\"before\":null,\"carrierCommit\":\"f372f5e243427822df27bf8bd2ba51bf8206c644\",\"carrierPath\":\"Tools/AnyEngineValidation/native_boot_network_binding_20261128/overlay/any/mobile/android/network_binding.go\",\"kind\":\"production\",\"sourceRelativePath\":\"mobile/android/network_binding.go\",\"stage\":\"boot-binding\"},{\"action\":\"add\",\"after\":{\"bytes\":1106,\"nativeMode\":420,\"sha256\":\"3eee3e3661d30c483f5952036ab9737e81186da8862d4a7eb896b5ce564117e5\"},\"before\":null,\"carrierCommit\":\"f372f5e243427822df27bf8bd2ba51bf8206c644\",\"carrierPath\":\"Tools/AnyEngineValidation/native_boot_network_binding_20261128/overlay/any/mobile/android/network_binding_test.go\",\"kind\":\"test\",\"sourceRelativePath\":\"mobile/android/network_binding_test.go\",\"stage\":\"boot-binding\"},{\"action\":\"add\",\"after\":{\"bytes\":1966,\"nativeMode\":420,\"sha256\":\"9ec543d57dfd550aedff75c561f55e1297d37d4d43f8a177a6e12e53d3442ec5\"},\"before\":null,\"carrierCommit\":\"f372f5e243427822df27bf8bd2ba51bf8206c644\",\"carrierPath\":\"Tools/AnyEngineValidation/native_boot_network_binding_20261128/overlay/any/mobile/ios/anylib_binding.go\",\"kind\":\"production\",\"sourceRelativePath\":\"mobile/ios/anylib_binding.go\",\"stage\":\"boot-binding\"},{\"action\":\"add\",\"after\":{\"bytes\":1007,\"nativeMode\":420,\"sha256\":\"ce1c00f8bcd2746c6d5f13775004fa9352a6340c7d3e69880d7a00924a301b21\"},\"before\":null,\"carrierCommit\":\"f372f5e243427822df27bf8bd2ba51bf8206c644\",\"carrierPath\":\"Tools/AnyEngineValidation/native_boot_network_binding_20261128/overlay/any/mobile/ios/anylib_binding_test.go\",\"kind\":\"test\",\"sourceRelativePath\":\"mobile/ios/anylib_binding_test.go\",\"stage\":\"boot-binding\"},{\"action\":\"replace\",\"after\":{\"bytes\":16440,\"nativeMode\":384,\"sha256\":\"7e04af3c356e2b7596540e69b54b7b1e390d00610e2cf2202e8356b1e17a9154\"},\"before\":{\"bytes\":15885,\"nativeMode\":384,\"sha256\":\"3b734dd4b3d05c51c4afec4e914d3c637d41e34c9545fd7749bc1aba8b09ae82\"},\"carrierCommit\":\"THIS_COMMIT\",\"carrierPath\":\"Tools/AnyEngineValidation/native_embedded_lifecycle_20261128/overlay/any/internal/embedded/embedded.go\",\"kind\":\"production\",\"sourceRelativePath\":\"internal/embedded/embedded.go\",\"stage\":\"embedded-lifecycle\"},{\"action\":\"add\",\"after\":{\"bytes\":19960,\"nativeMode\":420,\"sha256\":\"e92092ec1469323c9a0631dfd01cbad1973a6f1a54ab0deabb9c4ed8768ad026\"},\"before\":null,\"carrierCommit\":\"THIS_COMMIT\",\"carrierPath\":\"Tools/AnyEngineValidation/native_embedded_lifecycle_20261128/overlay/any/internal/embedded/lifecycle_reservation_test.go\",\"kind\":\"test\",\"sourceRelativePath\":\"internal/embedded/lifecycle_reservation_test.go\",\"stage\":\"embedded-lifecycle\"}]")
N24_MAP_PINS = json.loads("{\"production\":{\"bytes\":371724,\"sha256\":\"f5cee416ebf393079a3eedc7cf9890df64548628a90291803201ed0c6fdef645\"},\"qualification\":{\"bytes\":372692,\"sha256\":\"b757e6f81d7fadd76abfb0f6e96974896eee59c7dc62a6b984c021003bce7e47\"},\"sdkProduction\":{\"bytes\":148000,\"sha256\":\"4a756afeda551334ae012fd9256c0f7bec83321ab83bd5595b7ee99c90ef8f40\"}}")


BROKER_PROTOCOL = 'pinkha-embedded-boot-lifecycle-broker-extension-v1'
BROKER_SOURCE_COMMIT = 'dae5c971f61eda51e497df21a974b1c7fad29184'
BROKER_COMPOSITION_COMMIT = '412d8e77e54ddd4c8f138643d4d4bab18c684aec'
BOOT_EXTENSION_SOURCE_COMMIT = '5f86ea97cd4a9aee102163a5d7ff59b796e4c381'
BROKER_ASSET_ROWS = json.loads("{\"broker64/native-production-source.json\":{\"bytes\":372320,\"sha256\":\"437ded56616ae2c342076aaad30e8bf56c0a6d5e2033a9146de1676985027c66\",\"mode\":384},\"broker64/native-qualification-source.json\":{\"bytes\":374439,\"sha256\":\"0b581b558f1750e62aeb3eb5aa1370fcced7aff03d2613085406ca7a05db4d14\",\"mode\":384},\"broker64/sdk-production-source.json\":{\"bytes\":148000,\"sha256\":\"95f841431592083020a4ec0d3283f475e4cdb0b45dbe8c3b3ad44b24be75f096\",\"mode\":384},\"broker64/sdk-qualification-source.json\":{\"bytes\":148458,\"sha256\":\"0f9600abbc7bc4ebab349e4e49704471f0f6f5bafc5cf34c2350dee4006fa5de\",\"mode\":384},\"broker64/ordered-overlay-manifest.json\":{\"bytes\":38292,\"sha256\":\"7a843d4b8a0b8d7f75588e1cbe803825f0136e9a31d34fe81ff7a8ea676b6a84\",\"mode\":384},\"broker64/test-selection64.json\":{\"bytes\":24225,\"sha256\":\"e58943629c5c6524e9b4ebe1a0b418842b1a87a4b8d9ebc81dfecafc7aaa1c07\",\"mode\":384},\"broker64/n24-selection.json\":{\"bytes\":3820,\"sha256\":\"87d1ca5bf68563f50d7557b350ffd15e0ffcd496db62d67ac3eba07111fb0590\",\"mode\":384},\"broker64/broker-selection.json\":{\"bytes\":1417,\"sha256\":\"e29ebd0347405792b6c6b560e0aec4a24fb8d7e7e597f7e997fc1f8ae71129f8\",\"mode\":384},\"payloads/quota-broker-cancellation/.runtime-artifacts/sdk-source/internal/files/broker/broker.go\":{\"bytes\":12218,\"sha256\":\"fe698597e58d3cd2aa4ce99bf00f59cbf101ce81c4b00f77d3539d483fc9ea9d\",\"mode\":384},\"payloads/quota-broker-cancellation/.runtime-artifacts/sdk-source/internal/files/broker/pinkha_quota_deadline_test.go\":{\"bytes\":3804,\"sha256\":\"3545314693fea848a66e55c3fb22b76981a6d30fe859b52f718a8288e4077100\",\"mode\":384},\"before/quota-broker-cancellation/.runtime-artifacts/sdk-source/internal/files/broker/broker.go\":{\"bytes\":12108,\"sha256\":\"25de187fc12f7e8a9e1aa89c420a47e2bbc9aac021740e0257f79c63245e4f34\",\"mode\":384}}")
BROKER_PHASE = json.loads("{\"label\":\"broker-cancellation\",\"package\":\"github.com/anyproto/any-sync-sdk/internal/files/broker\",\"cwd\":\"sdk\",\"parents\":[\"TestPinkhaQuotaHedgePreCancelledSkipsFleet\",\"TestPinkhaQuotaHedgeEndsBeforeBlockedPeerReturns\",\"TestHedgeQuota\",\"TestHedgeQuota_Cancelled\",\"TestQuotaFrom_RemembersUsablePeer\"],\"tags\":[],\"testTimeout\":\"90s\",\"commandSeconds\":180,\"expectedEvents\":7}")
BROKER_SUBCASES = json.loads("{\"TestPinkhaQuotaHedgeEndsBeforeBlockedPeerReturns\":[\"cancel\",\"deadline\"]}")
EXPECTED_BROKER_SELECTION = json.loads("{\"protocol\":\"PINKHA_QUOTA_BROKER_CANCELLATION_SELECTION_V2\",\"status\":\"NOT_RUN\",\"package\":\"./internal/files/broker\",\"goRunPattern\":\"^(TestPinkhaQuotaHedgePreCancelledSkipsFleet|TestPinkhaQuotaHedgeEndsBeforeBlockedPeerReturns|TestHedgeQuota|TestHedgeQuota_Cancelled|TestQuotaFrom_RemembersUsablePeer)$\",\"newParents\":[\"TestPinkhaQuotaHedgePreCancelledSkipsFleet\",\"TestPinkhaQuotaHedgeEndsBeforeBlockedPeerReturns\"],\"affectedOriginalParents\":[\"TestHedgeQuota\",\"TestHedgeQuota_Cancelled\",\"TestQuotaFrom_RemembersUsablePeer\"],\"parents\":[\"TestPinkhaQuotaHedgePreCancelledSkipsFleet\",\"TestPinkhaQuotaHedgeEndsBeforeBlockedPeerReturns\",\"TestHedgeQuota\",\"TestHedgeQuota_Cancelled\",\"TestQuotaFrom_RemembersUsablePeer\"],\"children\":[\"TestPinkhaQuotaHedgeEndsBeforeBlockedPeerReturns/cancel\",\"TestPinkhaQuotaHedgeEndsBeforeBlockedPeerReturns/deadline\"],\"totalEvents\":7,\"newEvents\":4,\"affectedOriginalEvents\":3,\"expectedParentEvents\":5,\"expectedChildEvents\":2,\"expectedTotalEvents\":7,\"affectedOriginalSelectionReason\":\"hedgeQuota callee changed; original method bodies retained\",\"unselectedOriginalParents\":[\"TestPeerFirst\",\"TestSpaceQuotaOf\"],\"priorN24EventsNotReplayedOrRecounted\":24,\"fixtureAccounts\":0,\"networkUse\":0,\"arbitraryCallbackForcedTermination\":false}")
EXPECTED_BROKER_ACTIONS = json.loads("[{\"action\":\"replace\",\"after\":{\"availablePathInThisCarrier\":\"Tools/AnyEngineValidation/native_quota_broker_cancellation_20261128/overlay/any/.runtime-artifacts/sdk-source/internal/files/broker/broker.go\",\"bytes\":12218,\"gitBlob\":\"49c06cd901fc33faca11fa2483c925dfc4898572\",\"nativeMode\":384,\"sha256\":\"fe698597e58d3cd2aa4ce99bf00f59cbf101ce81c4b00f77d3539d483fc9ea9d\",\"wholeBodyMatches\":true},\"before\":{\"bytes\":12108,\"nativeMode\":384,\"sha256\":\"25de187fc12f7e8a9e1aa89c420a47e2bbc9aac021740e0257f79c63245e4f34\"},\"beforeImage\":{\"availablePathInThisCarrier\":\"Tools/AnyEngineValidation/native_quota_broker_cancellation_20261128/originals/any/.runtime-artifacts/sdk-source/internal/files/broker/broker.go\",\"bytes\":12108,\"gitBlob\":\"5b83d54c9abd93132636e4b864c302a7279ab6e2\",\"nativeMode\":384,\"originCommit\":\"dae5c971f61eda51e497df21a974b1c7fad29184\",\"originPath\":\"Tools/AnyEngineValidation/native_quota_broker_cancellation_20261128/originals/any/.runtime-artifacts/sdk-source/internal/files/broker/broker.go\",\"sha256\":\"25de187fc12f7e8a9e1aa89c420a47e2bbc9aac021740e0257f79c63245e4f34\",\"wholeBodyMatches\":true},\"carrierCommit\":\"dae5c971f61eda51e497df21a974b1c7fad29184\",\"carrierPath\":\"Tools/AnyEngineValidation/native_quota_broker_cancellation_20261128/overlay/any/.runtime-artifacts/sdk-source/internal/files/broker/broker.go\",\"kind\":\"production\",\"ordinal\":30,\"sourceRelativePath\":\".runtime-artifacts/sdk-source/internal/files/broker/broker.go\",\"stage\":\"quota-broker-cancellation\"},{\"action\":\"add\",\"after\":{\"availablePathInThisCarrier\":\"Tools/AnyEngineValidation/native_quota_broker_cancellation_20261128/overlay/any/.runtime-artifacts/sdk-source/internal/files/broker/pinkha_quota_deadline_test.go\",\"bytes\":3804,\"gitBlob\":\"05a3d9ae46f8b48c3ff1bc474661f485dbe1984e\",\"nativeMode\":384,\"sha256\":\"3545314693fea848a66e55c3fb22b76981a6d30fe859b52f718a8288e4077100\",\"wholeBodyMatches\":true},\"before\":null,\"beforeImage\":null,\"carrierCommit\":\"dae5c971f61eda51e497df21a974b1c7fad29184\",\"carrierPath\":\"Tools/AnyEngineValidation/native_quota_broker_cancellation_20261128/overlay/any/.runtime-artifacts/sdk-source/internal/files/broker/pinkha_quota_deadline_test.go\",\"kind\":\"test\",\"ordinal\":31,\"sourceRelativePath\":\".runtime-artifacts/sdk-source/internal/files/broker/pinkha_quota_deadline_test.go\",\"stage\":\"quota-broker-cancellation\"}]")

def require(value, message):
    if not value:
        raise RuntimeError(message)


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False)+'\n').encode('utf-8')


def closed_relative(name):
    require(isinstance(name, str) and bool(name), 'public relative path string')
    path = PurePosixPath(name)
    require(bool(path.parts) and not path.is_absolute() and
            str(path) == name and '..' not in path.parts and '\\' not in name,
            'closed public extension path')
    return path


def projected_sdk(source_map):
    return {
        'files': {name[len(SDK_PREFIX):]: row for name, row in source_map['files'].items()
                  if name.startswith(SDK_PREFIX)},
        'modes': {name[len(SDK_PREFIX):]: mode for name, mode in source_map['modes'].items()
                  if name.startswith(SDK_PREFIX)}
    }


def validate_map(source_map, count):
    require(set(source_map) == {'files', 'modes'} and
            len(source_map['files']) == len(source_map['modes']) == count and
            set(source_map['files']) == set(source_map['modes']),
            'complete exact source and mode membership')
    for name, row in source_map['files'].items():
        closed_relative(name)
        require(set(row) == {'bytes', 'sha256'} and type(row['bytes']) is int and
                0 <= row['bytes'] <= 32*MIB and isinstance(row['sha256'], str) and
                len(row['sha256']) == 64 and
                all(c in '0123456789abcdef' for c in row['sha256']) and
                type(source_map['modes'][name]) is int and
                0 <= source_map['modes'][name] <= 0o777,
                'bounded exact source identity and original mode')


def apply_actions(source_map, actions, include_tests, inverse=False):
    result = {'files': dict(source_map['files']), 'modes': dict(source_map['modes'])}
    sequence = reversed(actions) if inverse else actions
    for row in sequence:
        if row['kind'] == 'test' and not include_tests:
            continue
        name = row['sourceRelativePath']
        closed_relative(name)
        require(row['kind'] in ('production', 'test') and
                (name.endswith('_test.go') == (row['kind'] == 'test')),
                'explicit production versus test overlay')
        wanted = row['after'] if inverse else row['before']
        if wanted is None:
            require(row['action'] == 'add' and name not in result['files'] and
                    name not in result['modes'], 'addition requires genuine absence')
        else:
            require(result['files'].get(name) == {k: wanted[k] for k in ('bytes', 'sha256')} and
                    result['modes'].get(name) == wanted['nativeMode'],
                    'full ordered source preimage or postimage')
        replacement = row['before'] if inverse else row['after']
        if replacement is None:
            require(inverse and row['action'] == 'add', 'inverse removes only an exact addition')
            del result['files'][name]
            del result['modes'][name]
        else:
            result['files'][name] = {k: replacement[k] for k in ('bytes', 'sha256')}
            result['modes'][name] = replacement['nativeMode']
    return result


def _admit_boot_composition(admitted, asset_root, pin, identity, result):
    """Read only13 fixed public assets through the N owner's immutable reader.

    This never admits or reads the cache, a user account, a fixture, or a prior
    executable. The current N admission must already have completed its real
    release and full Runtime18/N24 source proof. Both N input maps are exact.
    """
    release = result.get('ECacheRelease', {})
    require(result.get('RootCacheReleaseAcknowledgedByCaller') is True and
            release.get('actualNativeEvents') == 117 and
            release.get('actualSwiftMethods') == 23 and
            release.get('allRecordedGroupsNormallyClosed') is True and
            result.get('archivedNGoCacheUsedOrRestored') is False and
            isinstance(result.get('cacheRootStableIdentity'), list) and
            len(result['cacheRootStableIdentity']) == 5 and
            type(result.get('cacheAllocationBefore')) is int,
            'upstream actual E release and separately admitted physical cache are mandatory')
    asset_root = Path(asset_root)
    require(asset_root.is_absolute() and asset_root.resolve() == asset_root and
            asset_root.name == 'embedded-boot-lifecycle', 'fixed physical prepared asset subdirectory')
    public_raw, observed = {}, {}
    for name, row in ASSET_ROWS.items():
        path = asset_root/closed_relative(name)
        raw = pin(path, row['sha256'], max(1, row['bytes']), mode=row['mode'])
        require(identity(raw) == {k: row[k] for k in ('bytes', 'sha256')},
                'complete pinned extension asset')
        public_raw[name] = raw
        observed[name] = dict(path=str(path), **row)
    selection = json.loads(public_raw['selection.json'])
    composition = json.loads(public_raw['composition.json'])
    production = json.loads(public_raw['native-production-source.json'])
    qualification = json.loads(public_raw['native-qualification-source.json'])
    require(selection == EXPECTED_SELECTION and selection['sourceOnly'] is True and
            selection['status'] == selection['compilation'] == 'NOT_RUN' and
            selection['expectedParentEvents'] == 17 and selection['expectedChildEvents'] == 16 and
            selection['expectedTotalRunAndPassEvents'] == 33,
            'exact source-only17-parent/33-event selection')
    require(composition['protocol'] == 'pinkha-n24-boot-lifecycle-composition-v1' and
            composition['status'] == 'PROSPECTIVE_SOURCE_MAPS_NOT_MATERIALIZED_NOT_COMPILED' and
            composition['orderedOverlayActions'] == EXPECTED_ACTIONS and
            composition['actualCompiles'] == composition['actualMaterializations'] ==
            composition['actualTests'] == 0 and composition['modesAreProspective'] is True,
            'exact prospective ordered source composition; no historical compile promotion')
    n_production, n_qualification = admitted['production'], admitted['candidate']
    validate_map(n_production, 1645)
    validate_map(n_qualification, 1649)
    validate_map(production, 1648)
    validate_map(qualification, 1656)
    require(identity(canonical(n_production)) == N24_MAP_PINS['production'] and
            identity(canonical(n_qualification)) == N24_MAP_PINS['qualification'] and
            identity(canonical(projected_sdk(n_production))) == N24_MAP_PINS['sdkProduction'],
            'whole original N24 maps and exact SDK755 projection')
    actions = composition['orderedOverlayActions']
    require(len(actions) == 9 and len({r['sourceRelativePath'] for r in actions}) == 8 and
            apply_actions(n_production, actions, False) == production and
            apply_actions(n_qualification, actions, True) == qualification and
            apply_actions(production, actions, False, inverse=True) == n_production and
            apply_actions(qualification, actions, True, inverse=True) == n_qualification,
            'complete forward and inverse of both source maps')
    require(projected_sdk(production) == projected_sdk(n_production) and
            projected_sdk(qualification) == projected_sdk(n_qualification) and
            len(projected_sdk(production)['files']) == 755 and
            len(projected_sdk(qualification)['files']) == 756,
            'all SDK production and qualification bytes/modes remain exact')
    overlay = dict(admitted['overlay'])
    original_overlay = dict(overlay)
    extension_names = {r['sourceRelativePath'] for r in actions}
    require(not extension_names.intersection(original_overlay),
            'boot/lifecycle paths are disjoint from N24 overlay')
    for row in actions:
        name = 'payloads/'+row['stage']+'/'+row['sourceRelativePath']
        raw = public_raw[name]
        require(identity(raw) == {k: row['after'][k] for k in ('bytes', 'sha256')},
                'each full boot and lifecycle stage body is pinned')
        overlay[row['sourceRelativePath']] = raw
    require({k: v for k, v in overlay.items() if k not in extension_names} == original_overlay and
            len(original_overlay) == 20 and len(overlay) == 28,
            'all20 N24 source payloads retained with only eight explicit additions/replacements')
    for name, raw in overlay.items():
        require(identity(raw) == qualification['files'][name],
                'effective overlay bytes equal complete qualification map')
    proof = {
        'protocol': PROTOCOL, 'assets': observed,
        'lifecycleSourceCommit': LIFECYCLE_SOURCE_COMMIT, 'n24SourceCommit': N24_SOURCE_COMMIT,
        'originalN24Production': N24_MAP_PINS['production'],
        'originalN24Qualification': N24_MAP_PINS['qualification'],
        'productionMap': ASSET_ROWS['native-production-source.json'],
        'qualificationMap': ASSET_ROWS['native-qualification-source.json'],
        'sourceOnlyInputWasNotAnExecution': True, 'completeForwardAndInverse': True,
        'baseFiles': 1638, 'n24ProductionFiles': 1645, 'n24QualificationFiles': 1649,
        'productionFiles': 1648, 'qualificationFiles': 1656,
        'sdkProductionFiles': 755, 'sdkQualificationFiles': 756,
        'newNativeAccountOrNetworkAcceptanceClaim': False,
        'noUntouchedMigrationNetworkOrFilesReplay': True
    }
    original_manifest = admitted['manifest']
    combined_manifest = {
        'protocol': 'pinkha-native-n24-plus-boot-lifecycle-source-manifest-v1',
        'status': 'SOURCE_COMPOSED_REQUIRES_ACTUAL_QUALIFICATION',
        'originalN24Manifest': original_manifest,
        'embeddedBootLifecycle': proof,
        'fullSourceCounts': {'base': 1638, 'production': 1648, 'qualification': 1656,
                             'sdkProduction': 755, 'sdkQualification': 756}
    }
    result['embeddedBootLifecycleSourceAdmission'] = proof
    return dict(admitted, production=production, candidate=qualification, overlay=overlay,
                manifest=combined_manifest, originalN24Manifest=original_manifest)


def admit_composition(admitted, asset_root, pin, identity, result):
    """Compose only the exact broker successor after the unchanged boot stage.

    The preceding helper retains all original cache/source admission. This
    additional stage reads only11 fixed public controls and full source bodies.
    It makes no cache release, process, account, fixture or installation claim.
    """
    boot = _admit_boot_composition(admitted, asset_root, pin, identity, result)
    asset_root = Path(asset_root)
    public_raw, observed = {}, {}
    for name, row in BROKER_ASSET_ROWS.items():
        path = asset_root/closed_relative(name)
        raw = pin(path, row['sha256'], max(1, row['bytes']), mode=row['mode'])
        require(identity(raw) == {key: row[key] for key in ('bytes', 'sha256')},
                'complete pinned broker composition asset')
        public_raw[name] = raw
        observed[name] = dict(path=str(path), **row)
    production = json.loads(public_raw['broker64/native-production-source.json'])
    qualification = json.loads(public_raw['broker64/native-qualification-source.json'])
    sdk_production = json.loads(public_raw['broker64/sdk-production-source.json'])
    sdk_qualification = json.loads(public_raw['broker64/sdk-qualification-source.json'])
    ordered = json.loads(public_raw['broker64/ordered-overlay-manifest.json'])
    selected = json.loads(public_raw['broker64/test-selection64.json'])
    n24_selection = json.loads(public_raw['broker64/n24-selection.json'])
    broker_selection = json.loads(public_raw['broker64/broker-selection.json'])
    require(ordered['protocol'] == 'pinkha-final64-ordered-source-overlay-v1' and
            ordered['status'] == 'SOURCE_ONLY_PROSPECTIVE' and
            ordered['modesAreProspective'] is True and
            ordered['noActiveSourceOrControllerMutation'] is True and
            ordered['brokerSourceCommit'] == BROKER_SOURCE_COMMIT and
            len(ordered['actions']) == 31 and
            [row['ordinal'] for row in ordered['actions']] == list(range(1, 32)) and
            ordered['actions'][-2:] == EXPECTED_BROKER_ACTIONS,
            'exact31-action source-only manifest and its two broker actions')
    require(broker_selection == EXPECTED_BROKER_SELECTION and
            broker_selection['status'] == 'NOT_RUN' and
            broker_selection['parents'] == BROKER_PHASE['parents'] and
            broker_selection['goRunPattern'] ==
                '^('+'|'.join(BROKER_PHASE['parents'])+')$' and
            broker_selection['expectedTotalEvents'] == 7 and
            broker_selection['fixtureAccounts'] == broker_selection['networkUse'] == 0,
            'five broker parents and two children remain an unexecuted source selection')
    require(n24_selection['protocol'] == 'pinkha-bound-http-acl24-source-selection-v1' and
            n24_selection['status'] == 'NOT_RUN' and
            n24_selection['parents'] == 9 and n24_selection['children'] == 15 and
            n24_selection['expectedRunAndPassEvents'] == 24 and
            n24_selection['actualNewTests'] == 0,
            'complete original N24 source selection retains its attribution')
    validate_map(production, 1648)
    validate_map(qualification, 1657)
    validate_map(sdk_production, 755)
    validate_map(sdk_qualification, 757)
    actions = EXPECTED_BROKER_ACTIONS
    require(apply_actions(boot['production'], actions, False) == production and
            apply_actions(boot['candidate'], actions, True) == qualification and
            apply_actions(production, actions, False, inverse=True) == boot['production'] and
            apply_actions(qualification, actions, True, inverse=True) == boot['candidate'],
            'full broker forward and inverse recover both already-admitted boot maps')
    require(projected_sdk(production) == sdk_production and
            projected_sdk(qualification) == sdk_qualification,
            'complete changed SDK755/757 projections are exact, not historical SDK equivalence')
    before_name = 'before/quota-broker-cancellation/'+actions[0]['sourceRelativePath']
    require(identity(public_raw[before_name]) == {
                key: actions[0]['before'][key] for key in ('bytes', 'sha256')} and
            boot['candidate']['files'][actions[0]['sourceRelativePath']] ==
                {key: actions[0]['before'][key] for key in ('bytes', 'sha256')} and
            boot['candidate']['modes'][actions[0]['sourceRelativePath']] ==
                actions[0]['before']['nativeMode'],
            'complete original broker beforeimage remains bound to admitted source')
    overlay = dict(boot['overlay'])
    boot_overlay = dict(overlay)
    broker_names = {row['sourceRelativePath'] for row in actions}
    require(len(broker_names) == 2 and not broker_names.intersection(overlay),
            'only two broker paths extend the exact28 boot/N24 overlay paths')
    for row in actions:
        name = 'payloads/'+row['stage']+'/'+row['sourceRelativePath']
        raw = public_raw[name]
        require(identity(raw) == {key: row['after'][key] for key in ('bytes', 'sha256')},
                'complete broker production/test source bodies')
        overlay[row['sourceRelativePath']] = raw
    require(len(boot_overlay) == 28 and len(overlay) == 30 and
            {name: raw for name, raw in overlay.items() if name not in broker_names} == boot_overlay,
            'all28 original overlay bodies remain byte-identical')
    for name, raw in overlay.items():
        require(identity(raw) == qualification['files'][name],
                'all30 final overlay bodies equal the complete qualification map')

    expected_events = []
    for group in n24_selection['groups'].values():
        for package, parents in group['packages'].items():
            for parent in parents:
                expected_events.append(dict(suite='N24', package=package, test=parent,
                                            kind='parent', cwd=group['cwd'], tags=[]))
            for child in n24_selection['expectedChildren']:
                if child.split('/')[0] in parents:
                    expected_events.append(dict(suite='N24', package=package, test=child,
                                                kind='child', cwd=group['cwd'], tags=[]))
    for phase in PHASES:
        for parent in phase['parents']:
            expected_events.append(dict(suite='boot-lifecycle33', package=phase['package'],
                                        test=parent, kind='parent', cwd='any', tags=phase['tags']))
            for child in SUBCASES.get(parent, ()):
                expected_events.append(dict(suite='boot-lifecycle33', package=phase['package'],
                    test=parent+'/'+child, kind='child', cwd='any', tags=phase['tags']))
    for parent in BROKER_PHASE['parents']:
        expected_events.append(dict(suite='broker7', package=BROKER_PHASE['package'],
                                    test=parent, kind='parent', cwd='sdk', tags=[]))
        for child in BROKER_SUBCASES.get(parent, ()):
            expected_events.append(dict(suite='broker7', package=BROKER_PHASE['package'],
                test=parent+'/'+child, kind='child', cwd='sdk', tags=[]))
    require(selected['protocol'] == 'pinkha-n24-boot-broker64-source-selection-v1' and
            selected['status'] == 'NOT_RUN' and selected['executionPlan'] is False and
            selected['N24ControllerChanged'] is selected['E33ExtensionChanged'] is False and
            selected['counts'] == {'parents': 31, 'children': 33, 'totalEvents': 64} and
            selected['StartAddressStopOccurrences'] == 1 and
            sorted(selected['events'], key=lambda row: (row['package'], row['test'])) ==
            sorted(expected_events, key=lambda row: (row['package'], row['test'])) and
            len({(row['package'], row['test']) for row in expected_events}) == 64 and
            len({row['test'] for row in expected_events}) == 64 and
            sum(row['kind'] == 'parent' for row in expected_events) == 31 and
            sum(row['kind'] == 'child' for row in expected_events) == 33,
            'one exact disjoint source selection24+33+7 with no old affected duplicate')
    proof = {
        'protocol': BROKER_PROTOCOL, 'assets': observed,
        'sourceCommit': BROKER_SOURCE_COMMIT, 'compositionCommit': BROKER_COMPOSITION_COMMIT,
        'preservedBootExtensionSourceCommit': BOOT_EXTENSION_SOURCE_COMMIT,
        'completeForwardAndInverse': True, 'fullSDKProjections': True,
        'sourceOnlyInputWasNotAnExecution': True,
        'priorBootProductionMap': ASSET_ROWS['native-production-source.json'],
        'priorBootQualificationMap': ASSET_ROWS['native-qualification-source.json'],
        'productionMap': BROKER_ASSET_ROWS['broker64/native-production-source.json'],
        'qualificationMap': BROKER_ASSET_ROWS['broker64/native-qualification-source.json'],
        'sdkProductionMap': BROKER_ASSET_ROWS['broker64/sdk-production-source.json'],
        'sdkQualificationMap': BROKER_ASSET_ROWS['broker64/sdk-qualification-source.json'],
        'productionFiles': 1648, 'qualificationFiles': 1657,
        'sdkProductionFiles': 755, 'sdkQualificationFiles': 757,
        'additionalSourcePaths': sorted(broker_names), 'effectiveOverlayPaths': 30,
        'newNativeAccountOrNetworkAcceptanceClaim': False
    }
    result['brokerSourceAdmission'] = proof
    result['combinedSourceSelection'] = {
        'source': BROKER_ASSET_ROWS['broker64/test-selection64.json'],
        'counts': dict(parents=31, children=33, events=64),
        'events': expected_events, 'sourceOnlyWasNotAnExecution': True
    }
    manifest = {
        'protocol': 'pinkha-native-n24-plus-boot-lifecycle-plus-broker-source-manifest-v1',
        'status': 'SOURCE_COMPOSED_REQUIRES_ACTUAL_QUALIFICATION',
        'originalN24Manifest': boot['originalN24Manifest'],
        'priorBootCompositionManifest': boot['manifest'],
        'brokerCancellation': proof,
        'fullSourceCounts': dict(base=1638, production=1648, qualification=1657,
                                sdkProduction=755, sdkQualification=757)
    }
    return dict(boot, production=production, candidate=qualification, overlay=overlay,
                manifest=manifest)


QUEUE_FINAL_MAPS = json.loads("{\"nativeProduction\":{\"bytes\":372320,\"sha256\":\"c948a53320f45cbfebb942c119256a92d323104bae0ec9578011b39953d1e8d6\",\"files\":1648},\"nativeQualification\":{\"bytes\":374737,\"sha256\":\"4a31ca1a1179347edb5eb45c2b2784b96312c1d44808ba117edbd0b0e32a628e\",\"files\":1658},\"sdkProduction\":{\"bytes\":148000,\"sha256\":\"7cac078bba4b77c7cfff2403ca2f146b662e8c5644644ac68d6efd9bc3995ca9\",\"files\":755},\"sdkQualification\":{\"bytes\":148696,\"sha256\":\"434a3cff65edaeb48944ef5328621a131068f36be73326c825cccfbbed72a9ce\",\"files\":758}}")


def queue_source_maps(result):
    """Require the separately admitted accepted queue source, without replay."""
    proof = result.get('queueSourceAdmission', {})
    require(proof.get('protocol') == 'pinkha-native64-accepted-queue-source-admission-v1' and
            proof.get('completeForwardAndInverse') is True and proof.get('fullSDKProjections') is True and
            proof.get('sourceFiles') == 1658 and proof.get('productionFiles') == 1648 and
            proof.get('sdkSourceFiles') == 758 and proof.get('sdkProductionFiles') == 755 and
            proof.get('unchangedNewSelectedEvents') == 64 and proof.get('queueMethodsSelectedAgain') == 0 and
            proof.get('effectiveOverlayPaths') == 32,
            'explicit accepted queue source composition before any new64 phase')
    for key, field in (('nativeProduction', 'productionMap'), ('nativeQualification', 'qualificationMap'),
                       ('sdkProduction', 'sdkProductionMap'), ('sdkQualification', 'sdkQualificationMap')):
        require(proof[field] == QUEUE_FINAL_MAPS[key], 'exact full queue-adopted source map identity')
    retained = proof['retainedComponent']
    require(retained == result['retainedQueueComponent'] and
            retained['actualPasses'] == 10 and retained['reexecutedMethods'] == 0 and
            retained['originalNegativeExit'] == 1 and retained['provisionalStatusesPreserved'] is True and
            retained['nativeOrCloudAcceptance'] is False,
            'retained queue10 remains separately attributed and never inflates new64')
    return QUEUE_FINAL_MAPS


UNION_FINAL_MAPS = json.loads("{\"nativeProduction\":{\"bytes\":374407,\"sha256\":\"bd57710a631eaa201572b408f2e378f4c3136a104c7906b2a33ad008a3d06805\",\"files\":1656},\"nativeQualification\":{\"bytes\":377878,\"sha256\":\"6e15091ff57b069006aaf983ff71d4518ccdc9fc798208e075ad888cbfda9f29\",\"files\":1670},\"sdkProduction\":{\"bytes\":149267,\"sha256\":\"8896376521f890f91caee0698942bf0d343e8cfa4d84fe8e00c829cd8171d39d\",\"files\":761},\"sdkQualification\":{\"bytes\":150411,\"sha256\":\"bc4781e842fa18669fbcde2e09b59debeb2ff77d2b019ee2e22e8adac15b0307\",\"files\":766}}")
PUBLISHED_UNION_MAPS = json.loads("{\"nativeProduction\":{\"bytes\":374407,\"sha256\":\"bd57710a631eaa201572b408f2e378f4c3136a104c7906b2a33ad008a3d06805\",\"files\":1656},\"nativeQualification\":{\"bytes\":377878,\"sha256\":\"9170a3c1e61d68241aa72019c327751703323d2003da90c1f47e1aa67ebb9ac9\",\"files\":1670},\"sdkProduction\":{\"bytes\":149267,\"sha256\":\"8896376521f890f91caee0698942bf0d343e8cfa4d84fe8e00c829cd8171d39d\",\"files\":761},\"sdkQualification\":{\"bytes\":150411,\"sha256\":\"e82e95ddb4bc66303e5d0be3183dc4ad55bc8d4b1dc654116c164546254aad5c\",\"files\":766}}")


def union_source_maps(result):
    """Join current union source without adding any C16 or queue test execution."""
    queue_source_maps(result)
    proof = result.get('renditionUnionSourceAdmission', {})
    correction = result.get('renditionQualificationCorrection', {})
    require(proof.get('protocol') == 'pinkha-native64-queue-rendition16-frozen-union-admission-v1' and
            proof.get('sourceCommit') == 'f0be6b439d369055138441d446a29600d13c7e49' and
            proof.get('evidenceCommit') == '53523ab734903fa8c284b697bcebf63b07fe1c84' and
            proof.get('sourceOnlyWasNotAnExecution') is True and
            proof.get('completeUnionDeltaForwardAndInverse') is True and
            proof.get('fullSDKProjections') is True and
            proof.get('productionFiles') == 1656 and proof.get('qualificationFiles') == 1670 and
            proof.get('sdkProductionFiles') == 761 and proof.get('sdkQualificationFiles') == 766 and
            proof.get('effectiveOverlayPaths') == 45 and
            proof.get('newProductionActions') == 11 and proof.get('newQualificationActions') == 15 and
            proof.get('boundEngineTestHelperDeduplicated') is True and
            proof.get('preservedNative64Events') == 64 and proof.get('C16ParentCount') == 16 and
            proof.get('queueMethodsRequestedAgain') == 0 and proof.get('noRuntimeOrCacheRelease') is True,
            'complete published union source, not new C16 or queue acceptance')
    for name, wanted in PUBLISHED_UNION_MAPS.items():
        actual = proof['maps'][name]
        require({key: actual[key] for key in ('bytes', 'sha256')} ==
                    {key: wanted[key] for key in ('bytes', 'sha256')} and
                actual['sourceFiles'] == wanted['files'],
                'exact published predecessor union map '+name)
    require(correction.get('schema') == 'pinkha-c-native16-qualification-correction-admission-v1' and
            correction.get('originalPublishedUnionUnchanged') is True and
            correction.get('changedQualificationPath') ==
                '.runtime-artifacts/sdk-source/internal/migrationintent/rendition_test.go' and
            correction.get('wholeSourceForwardAndInverse') is True and
            correction.get('wholeNativeAndSDKMapInverse') is True and
            correction.get('productionMapUnchanged') is True and
            correction.get('sourceFiles') == 1670 and correction.get('sdkSourceFiles') == 766 and
            correction.get('productionFiles') == 1656 and correction.get('sdkProductionFiles') == 761 and
            correction.get('selectedParents') == 16 and correction.get('selectedChildren') == 101 and
            correction.get('selectedEvents') == 117 and correction.get('newEventsExecutedByAdmission') == 0,
            'separate exact C qualification-only cleanup, with zero new executions')
    for asset, name in (
        ('maps/native-qualification-source.json', 'nativeQualification'),
        ('maps/sdk-qualification-source.json', 'sdkQualification')):
        require({key: correction['assets'][asset][key] for key in ('bytes', 'sha256')} ==
                    {key: UNION_FINAL_MAPS[name][key] for key in ('bytes', 'sha256')},
                'exact separately corrected C qualification map '+name)
    separate = result.get('preparedRenditionQualification', {})
    require(separate == {
        'status': 'NOT_RUN_SEPARATE_C16_QUALIFICATION_REQUIRED',
        'sourceSelectionSHA256': '89470b880535d80cecbf637abd9e302ec053e17a864b1b88929b3ddbe284b867',
        'parents': 16, 'children': 101, 'events': 117,
        'parentsSelectedByThisController': 0, 'eventsExecutedByThisController': 0,
        'new64CountIncludesC16': False, 'runtimeAcceptanceInferredFromCompilation': False},
        'C16 remains a separate unexecuted cohort even when its source compiles')
    return UNION_FINAL_MAPS


def run_selected(source, source_before, driver, python, offline, environment, *,
                 command, source_inventory, checkpoint, frozen, identity,
                 parse_events, normal, result, save):
    """Use only the caller's f9de command owner, deadlines and original budgets."""
    final_maps = union_source_maps(result)
    proof = result.get('embeddedBootLifecycleSourceAdmission', {})
    broker_proof = result.get('brokerSourceAdmission', {})
    require(proof.get('completeForwardAndInverse') is True and
            proof.get('qualificationFiles') == 1656 and
            broker_proof.get('completeForwardAndInverse') is True and
            broker_proof.get('qualificationFiles') == 1657 and
            result.get('RootCacheReleaseAcknowledgedByCaller') is True and
            identity(canonical(source_before)) == {
                key: final_maps['nativeQualification'][key]
                for key in ('bytes', 'sha256')},
            'complete explicit final source and upstream ownership admission')
    require(str(offline) == OFFLINE_PATH and
            result['OSPolicy']['helperSHA256'] == OFFLINE_SHA and
            result['OSPolicy']['appliedBeforeEveryTestCommand'] is True and
            result['OSExecPython']['path'] == str(python) and
            result['goToolchain']['driver']['path'] == str(driver) and
            environment['CGO_ENABLED'] == '1' and environment['GOTOOLCHAIN'] == 'local',
            'same admitted OS denial, Python and physical Go/native toolchain')
    selected_result = {
        'protocol': PROTOCOL, 'status': 'RUNNING_SELECTED_COMPONENTS',
        'sourceSelection': ASSET_ROWS['selection.json'], 'phases': {},
        'fullQualificationMap': final_maps['nativeQualification'],
        'privateControlledRunnerParents': 6, 'realMixedExportManagedParents': 1,
        'affectedExistingStandaloneParents': 4, 'additionalNativeProductBuilds': 0,
        'generatedAppleABIQualified': False, 'gomobileGeneratedBindingQualified': False,
        'newOSDenialProbeEvents': 0, 'inheritedActualOSDenialAndCurrentN24ProofRequired': True
    }
    result['embeddedBootLifecycle'] = selected_result
    for phase in PHASES:
        require(source_inventory(source, checkpoint) == source_before,
                'complete physical1670-source map before each boot selection')
        package = phase['package']
        methods = phase['parents']
        require(len(methods) == len(set(methods)), 'unique exact parent names')
        argv = [str(python), '-B', str(offline), '--exec', str(driver),
                'test', '-json', '-count=1', '-p', '2', '-parallel=1',
                '-timeout='+phase['testTimeout']]
        if phase['tags']:
            argv.append('-tags='+','.join(phase['tags']))
        argv.extend(['-run', '^('+'|'.join(methods)+')$', package])
        before = len(result['processes'])
        log, row = command(phase['label'], argv, source, environment, phase['commandSeconds'])
        require(normal(row) and len(result['processes']) == before+1 and
                result['processes'][-1] == row and row['argv'] == argv and
                row['cwd'] == str(source), 'one exact normally closed current owned command')
        require(Path(log) == Path(source).parent/phase['label']/'original.log',
                'selected log stays in its caller-owned label directory')
        raw = frozen(log, 16*MIB)
        require(row['logSHA256'] == identity(raw)['sha256'],
                'exact selected Go event log bound to the owned command row')
        events = parse_events(raw, {package: methods}, subcases=SUBCASES)
        require(events['runs'] == events['passes'] == phase['expectedEvents'] and
                events['skips'] == events['failures'] == 0,
                'complete exact phase run/pass set')
        selected_result['phases'][phase['label']] = {
            'processIndex': before, 'argv': argv, 'log': dict(path=str(log), **identity(raw)),
            'events': events
        }
        save()
    expected = {(phase['package'], parent) for phase in PHASES for parent in phase['parents']}
    for phase in PHASES:
        for parent in phase['parents']:
            expected.update((phase['package'], parent+'/'+child) for child in SUBCASES.get(parent, ()))
    actual = [(event['package'], event['name']) for phase in selected_result['phases'].values()
              for event in phase['events']['methods']]
    require(len(expected) == len(actual) == len(set(actual)) == 33 and set(actual) == expected,
            'one exact event for17 parents and16 children, with no duplicate legacy selection')
    require(source_inventory(source, checkpoint) == source_before,
            'complete physical source remains unchanged after all three extension commands')
    selected_result.update(status='PASS_SELECTED33_REQUIRES_OUTER_FINALIZATION',
        actualParents=17, actualSubcases=16, actualRuns=33, actualPasses=33, skips=0,
        affectedExistingParentNames=EXPECTED_SELECTION['affectedExistingParents'],
        actualMethods=[{'package': p, 'name': n} for p, n in sorted(actual)],
        oldStartAddressStopSelectedOnce=True, untouchedC13Runtime18MigrationFilesMethodsSelected=0)
    save()
    return selected_result


def run_broker_selected(source, source_before, driver, python, offline, environment, *,
                        command, source_inventory, checkpoint, frozen, identity,
                        parse_events, normal, result, save):
    """Run the one explicitly added SDK phase through the same N-owned callback."""
    final_maps = union_source_maps(result)
    proof = result.get('brokerSourceAdmission', {})
    require(proof.get('completeForwardAndInverse') is True and
            proof.get('fullSDKProjections') is True and proof.get('qualificationFiles') == 1657 and
            result.get('RootCacheReleaseAcknowledgedByCaller') is True and
            result['embeddedBootLifecycle']['status'] == 'PASS_SELECTED33_REQUIRES_OUTER_FINALIZATION' and
            identity(canonical(source_before)) == {
                key: final_maps['nativeQualification'][key]
                for key in ('bytes', 'sha256')},
            'exact final source and separately completed boot33 phase evidence')
    require(str(offline) == OFFLINE_PATH and
            result['OSPolicy']['helperSHA256'] == OFFLINE_SHA and
            result['OSPolicy']['appliedBeforeEveryTestCommand'] is True and
            result['OSExecPython']['path'] == str(python) and
            result['goToolchain']['driver']['path'] == str(driver) and
            environment['CGO_ENABLED'] == '1' and environment['GOTOOLCHAIN'] == 'local' and
            environment['GOWORK'] == 'off' and environment['GOFLAGS'] == '-mod=readonly' and
            environment['GOPROXY'] == environment['GOSUMDB'] == 'off',
            'same admitted OS denial, physical toolchain and offline read-only module environment')
    source = Path(source)
    sdk = source/SDK_PREFIX
    require(sdk.is_absolute() and sdk.resolve(strict=True) == sdk and
            identity(canonical(projected_sdk(source_before))) == {
                key: final_maps['sdkQualification'][key]
                for key in ('bytes', 'sha256')},
            'exact physical SDK cwd and complete final SDK766 source projection')
    phase = BROKER_PHASE
    before = len(result['processes'])
    require(before == 7, 'one broker command follows the exact N24 and three boot commands')
    selected_result = {
        'protocol': BROKER_PROTOCOL, 'status': 'RUNNING_SELECTED_BROKER_COMPONENTS',
        'sourceSelection': BROKER_ASSET_ROWS['broker64/broker-selection.json'],
        'newParentNames': EXPECTED_BROKER_SELECTION['newParents'],
        'affectedOriginalParentNames': EXPECTED_BROKER_SELECTION['affectedOriginalParents'],
        'newEvents': 4, 'affectedOriginalEvents': 3,
        'additionalNativeProductBuilds': 0, 'fixtureAccounts': 0,
        'arbitraryPeerCallbackForcedTerminationClaimed': False
    }
    result['brokerCancellation'] = selected_result
    save()
    require(source_inventory(source, checkpoint) == source_before,
            'complete final1670-source map before broker selection')
    methods = phase['parents']
    require(len(methods) == len(set(methods)) == 5, 'five exact broker parent names')
    argv = [str(python), '-B', str(offline), '--exec', str(driver),
            'test', '-json', '-count=1', '-p', '2', '-parallel=1',
            '-timeout='+phase['testTimeout'], '-run', '^('+'|'.join(methods)+')$', phase['package']]
    log, row = command(phase['label'], argv, sdk, environment, phase['commandSeconds'])
    require(normal(row) and len(result['processes']) == before+1 and
            result['processes'][-1] == row and row['argv'] == argv and row['cwd'] == str(sdk),
            'one exact normally closed broker command in physical SDK cwd')
    require(Path(log) == source.parent/phase['label']/'original.log',
            'broker log remains in the caller-owned label directory')
    raw = frozen(log, 16*MIB)
    require(row['logSHA256'] == identity(raw)['sha256'],
            'broker event stream bound to the actual owned command row')
    events = parse_events(raw, {phase['package']: methods}, subcases=BROKER_SUBCASES)
    expected = {(phase['package'], parent) for parent in methods}
    for parent in methods:
        expected.update((phase['package'], parent+'/'+child)
                        for child in BROKER_SUBCASES.get(parent, ()))
    actual = [(event['package'], event['name']) for event in events['methods']]
    require(events['runs'] == events['passes'] == len(actual) == len(set(actual)) == 7 and
            events['skips'] == events['failures'] == 0 and set(actual) == expected,
            'exact five-parent/two-child broker run/pass set with no skips or extras')
    require(source_inventory(source, checkpoint) == source_before,
            'complete final source remains unchanged after broker selection')
    selected_result.update(status='PASS_SELECTED7_REQUIRES_OUTER_FINALIZATION',
        processIndex=before, argv=argv, cwd=str(sdk),
        log=dict(path=str(log), **identity(raw)), events=events,
        actualParents=5, actualSubcases=2, actualRuns=7, actualPasses=7, skips=0,
        actualMethods=[{'package': package, 'name': name} for package, name in sorted(actual)])
    save()
    return selected_result


def finalize_combined(result, normal):
    """Join separate24/33/7 evidence after the N owner's one build/module check."""
    final_maps = union_source_maps(result)
    extension = result['embeddedBootLifecycle']
    broker = result['brokerCancellation']
    original = result['actualMethods']
    require(extension['status'] == 'PASS_SELECTED33_REQUIRES_OUTER_FINALIZATION' and
            extension['actualRuns'] == extension['actualPasses'] == 33 and
            extension['actualParents'] == 17 and extension['actualSubcases'] == 16 and
            extension['skips'] == 0 and
            original['parents'] == 9 and original['subcases'] == 15 and
            original['runs'] == original['passes'] == 24 and original['skips'] == 0 and
            broker['status'] == 'PASS_SELECTED7_REQUIRES_OUTER_FINALIZATION' and
            broker['actualRuns'] == broker['actualPasses'] == 7 and
            broker['actualParents'] == 5 and broker['actualSubcases'] == 2 and broker['skips'] == 0 and
            broker['newEvents'] == 4 and broker['affectedOriginalEvents'] == 3,
            'separate complete N24, boot33 and broker7 evidence')
    original_events = []
    for label in ('server-units', 'fresh-sdk', 'fresh-http'):
        original_events.extend((row['package'], row['name']) for row in result[label]['methods'])
    boot_events = [(row['package'], row['name']) for row in extension['actualMethods']]
    broker_events = [(row['package'], row['name']) for row in broker['actualMethods']]
    all_events = original_events+boot_events+broker_events
    source_events = [(row['package'], row['test'])
                     for row in result['combinedSourceSelection']['events']]
    require(len(original_events) == len(set(original_events)) == 24 and
            len(boot_events) == len(set(boot_events)) == 33 and
            len(broker_events) == len(set(broker_events)) == 7 and
            len(all_events) == len(set(all_events)) == len(source_events) == len(set(source_events)) == 64 and
            set(all_events) == set(source_events),
            'exact disjoint64-event set equals the caller-pinned final source selection')
    require(len(result['processes']) == 10 and all(normal(row) for row in result['processes']) and
            result['nativeProductBuilds'] == 1 and result['sourceFiles'] == 1670 and
            result['productionFiles'] == 1656 and
            result['sdkSourceFiles'] == 766 and result['sdkProductionFiles'] == 761 and
            result['compiledSourceInputSHA256'] == final_maps['nativeQualification']['sha256'] and
            result['productionSourceMapSHA256'] == final_maps['nativeProduction']['sha256'] and
            result['sdkProductionSourceMapSHA256'] == final_maps['sdkProduction']['sha256'],
            'ten normal owned commands and one coherent complete-source product')
    require(set(extension['phases']) == {phase['label'] for phase in PHASES} and
            [extension['phases'][phase['label']]['processIndex'] for phase in PHASES] == [4, 5, 6] and
            broker['processIndex'] == 7,
            'three boot commands then one broker command precede the sole native build')
    for phase in PHASES:
        evidence = extension['phases'][phase['label']]
        row = result['processes'][evidence['processIndex']]
        require(row['argv'] == evidence['argv'] and row['cwd'] == result['sourceRoot'] and
                row['logSHA256'] == evidence['log']['sha256'],
                'each boot phase remains joined to its exact owned command and raw log')
    broker_row = result['processes'][7]
    require(broker_row['argv'] == broker['argv'] and
            broker_row['cwd'] == broker['cwd'] == str(Path(result['sourceRoot'])/SDK_PREFIX) and
            broker_row['logSHA256'] == broker['log']['sha256'],
            'broker phase remains joined to exact SDK cwd, command and raw log')
    driver = result['goToolchain']['driver']['path']
    binary = result['nativeBinary']['path']
    require(result['processes'][8]['argv'] == [driver, 'build', '-p', '2', '-o', binary, './cmd/any'] and
            result['processes'][9]['argv'] == [driver, 'version', '-m', binary] and
            result['processes'][8]['cwd'] == result['processes'][9]['cwd'] == result['sourceRoot'],
            'one original native build and exact module observation remain last')
    for index, label in enumerate(('server-units', 'fresh-sdk', 'fresh-http'), 1):
        require(result['processes'][index]['logSHA256'] == result['rawLogs'][label]['sha256'],
                'all original N24 parsed event streams remain joined to their owned rows')
    aggregate = {
        'parents': 31, 'subcases': 33, 'runs': 64, 'passes': 64, 'skips': 0,
        'n24Events': 24, 'embeddedBootLifecycleEvents': 33, 'brokerCancellationEvents': 7,
        'affectedExistingEmbeddedParents': 4, 'affectedExistingBrokerParents': 3,
        'newBrokerEvents': 4,
        'untouchedC13Runtime18MigrationFilesMethodsSelected': 0,
        'methods': [{'package': package, 'name': name} for package, name in sorted(all_events)],
        'nativeCLIAccountProof': False, 'generatedAppleABIQualified': False,
        'arbitraryPeerCallbackForcedTerminationClaimed': False
    }
    result['combinedActualMethods'] = aggregate
    return aggregate
