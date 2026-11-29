#!/usr/bin/env python3
"""Qualify C16 exact prepared-rendition methods on the admitted source union.

The published N64+queue+C16 union stays immutable. The sole qualification
successor registers the first ledger test database close before assertions.
The sixteen C parents and101 named children require exactly117 run/pass events;
the unrelated N64 and accepted queue10 methods are not replayed.

All source/provenance, tool, E Native97+retained20 -> Swift23, explicit Root cache
release, resource/deadline and f9de process-ownership gates remain mandatory.
Current Native11/Swift4 require both original successful jobs and qualified
terminal records; the original provisional primaries are never rewritten.
Only the real native peer group receives a separate reviewed loopback-only
namespace; every other test command retains the original OS outbound denial.
This controller is a separate source candidate, not a native activation grant.
"""
import argparse
from collections import Counter
import hashlib
import ipaddress
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import signal
import stat
import sys
import time
import types

sys.dont_write_bytecode = True
MIB, GIB = 1024**2, 1024**3
HERE = Path(__file__).absolute().parent
PREPARATION = Path('/mnt/development/projects/evidence/pinkha-c-native-rendition16-preparation-20261128-attempt1')
DONOR = Path('/mnt/development/projects/evidence/pinkha-n-native64-queue-preparation-20261128-attempt2')
PARENT = Path('/mnt/development/projects/evidence/pinkha-w1-fresh-files-open-20261127')
OUTPUT = Path('/mnt/development/projects/evidence/pinkha-w1-fresh-files-open-20261127/native-rendition16-attempt1')
BASE = Path('/mnt/development/projects/evidence/pinkha-w1-fresh-files-open-20261127/attempt7/source')
CACHE = Path('/mnt/development/projects/caches/pinkha-w1-t2-go-cache-20261127')
PLAN_SHA = 'f56325e7d2cfba0f2e9ee44f3148c6bdfd58a7ce09dcbaf10053e46dde55c323'
DONOR_PLAN_SHA = '257c8fe3959d01cccab845f3f9e0c708bf9b1535b64df1b8757c84b7d2513627'
C16_CONTROLS = json.loads("{\"protocol\":\"pinkha-c-native-rendition16-qualified-native11-plan-v3\",\"status\":\"SOURCE_ONLY_NOT_RUN\",\"preparation\":\"/mnt/development/projects/evidence/pinkha-c-native-rendition16-preparation-20261128-attempt1\",\"output\":\"/mnt/development/projects/evidence/pinkha-w1-fresh-files-open-20261127/native-rendition16-attempt1\",\"sourceOwner\":\"C / migration\",\"runtimeReleaseOwner\":\"Root after actual E prerequisites, fresh capacity and explicit cache ownership grant\",\"donor\":{\"sourceCommit\":\"c5a05c8c92d3d41808d95f5c716df938c760339e\",\"evidenceCommit\":\"6f05d004c4826b07c3ee4d5468526d01d89cad35\",\"preparation\":\"/mnt/development/projects/evidence/pinkha-n-native64-queue-preparation-20261128-attempt2\",\"main\":{\"gitBlob\":\"be5dffe09558353c0cbdc8bf350d32d789d8686e\",\"bytes\":53466,\"sha256\":\"886ce148ac5ad24267b234edca38cd4c8e3feb26e4eb0f51886b2ff6750e5f76\"},\"plan\":{\"gitBlob\":\"97286f164f47179f1471d063494bdd10b34e91c3\",\"bytes\":18276,\"sha256\":\"257c8fe3959d01cccab845f3f9e0c708bf9b1535b64df1b8757c84b7d2513627\"},\"selectionUnchangedButNotExecuted\":true},\"unionAdmission\":{\"file\":\"rendition_union_inputs.py\",\"gitBlob\":\"382be147ec5fcbd2550dd1ac7d982dcedd73b24e\",\"bytes\":34788,\"sha256\":\"d164e16467bc6d5a54a44a1576bf73f5f080a35a56bf6e4426969bf1fa77844f\",\"mode\":384},\"qualificationCorrection\":{\"file\":\"native_rendition16_qualification.py\",\"gitBlob\":\"8f7c69271e7ec05e9a14390d6a596669b33a6c9d\",\"bytes\":10578,\"sha256\":\"d824e13d9a264db99dce2670b09f251ca05dffff19c7e1f1388c4bb070b7c2e0\",\"mode\":384},\"selection\":{\"path\":\"METHOD_SELECTION.json\",\"gitBlob\":\"9641d369783b7a5189ba692c41e02f9dc6de16e7\",\"bytes\":21609,\"sha256\":\"89470b880535d80cecbf637abd9e302ec053e17a864b1b88929b3ddbe284b867\"},\"groups\":{\"private-ledger\":{\"cwd\":\"sdk\",\"packages\":{\"github.com/anyproto/any-sync-sdk/internal/migrationintent\":[\"TestPreparedRenditionLedgerLostAckRestartKeepsFirstKeyAndEnvelope\",\"TestPreparedRenditionLedgerRejectsForeignOriginalAndSamePlanDrift\",\"TestPreparedRenditionLedgerTagClaimIsLocalAndImmutable\",\"TestPreparedRenditionLedgerEveryRetryRequiresDurabilityBarrier\"]},\"runRegex\":\"^(TestPreparedRenditionLedgerEveryRetryRequiresDurabilityBarrier|TestPreparedRenditionLedgerLostAckRestartKeepsFirstKeyAndEnvelope|TestPreparedRenditionLedgerRejectsForeignOriginalAndSamePlanDrift|TestPreparedRenditionLedgerTagClaimIsLocalAndImmutable)$\",\"testTimeout\":\"120s\",\"commandSeconds\":150,\"networkPolicy\":\"original-deny-outbound\",\"parents\":4,\"children\":15,\"events\":19},\"signed-native-guard\":{\"cwd\":\"sdk\",\"packages\":{\"github.com/anyproto/any-sync-sdk/internal/commitguard\":[\"TestPreparedRenditionGuardInlineAndFullDurableStorage\",\"TestPreparedRenditionGuardRejectsMetadataAndTokenConfusion\",\"TestPreparedRenditionGuardCurrentACLAndCancellationAtStorage\",\"TestPreparedRenditionGuardLostAckKnownHistoryStillRequiresWriter\"]},\"runRegex\":\"^(TestPreparedRenditionGuardCurrentACLAndCancellationAtStorage|TestPreparedRenditionGuardInlineAndFullDurableStorage|TestPreparedRenditionGuardLostAckKnownHistoryStillRequiresWriter|TestPreparedRenditionGuardRejectsMetadataAndTokenConfusion)$\",\"testTimeout\":\"150s\",\"commandSeconds\":180,\"networkPolicy\":\"original-deny-outbound\",\"parents\":4,\"children\":24,\"events\":28},\"real-native-and-peer\":{\"cwd\":\"any\",\"packages\":{\"github.com/anyproto/any/internal/pinkha/migrationnative\":[\"TestPreparedRenditionNativeSamePlanRestartAndExactVariantReadback\",\"TestPreparedRenditionNativeOriginalBindingBodyAndPendingOwnerRefusals\",\"TestPreparedRenditionNativeTagReservationAndObservedAmbiguity\",\"TestPreparedRenditionNativePeerIntroducedDuplicateRefusesCompletion\"]},\"runRegex\":\"^(TestPreparedRenditionNativeOriginalBindingBodyAndPendingOwnerRefusals|TestPreparedRenditionNativePeerIntroducedDuplicateRefusesCompletion|TestPreparedRenditionNativeSamePlanRestartAndExactVariantReadback|TestPreparedRenditionNativeTagReservationAndObservedAmbiguity)$\",\"testTimeout\":\"420s\",\"commandSeconds\":450,\"networkPolicy\":\"new-loopback-only-namespace\",\"parents\":4,\"children\":10,\"events\":14},\"bound-http\":{\"cwd\":\"any\",\"packages\":{\"github.com/anyproto/any/internal/server\":[\"TestPreparedRenditionHTTPStrictMetadataBeforeAnyBodyRead\",\"TestPreparedRenditionHTTPNativeReceiptAndAmbiguity\",\"TestPreparedRenditionHTTPExpectedBindingRoutesRejectBeforeBody\",\"TestPreparedRenditionHTTPCancellationPrecedesContentAndAmbiguity\"]},\"runRegex\":\"^(TestPreparedRenditionHTTPCancellationPrecedesContentAndAmbiguity|TestPreparedRenditionHTTPExpectedBindingRoutesRejectBeforeBody|TestPreparedRenditionHTTPNativeReceiptAndAmbiguity|TestPreparedRenditionHTTPStrictMetadataBeforeAnyBodyRead)$\",\"testTimeout\":\"180s\",\"commandSeconds\":210,\"networkPolicy\":\"original-deny-outbound\",\"parents\":4,\"children\":52,\"events\":56}},\"ownedCommands\":7,\"oneNativeProductBuild\":true,\"unchangedDonorResources\":{\"rootFloorBytes\":2147483648,\"developmentFloorBytes\":536870912,\"rootAdmissionReserveBytes\":33554432,\"developmentAdmissionReserveBytes\":1207959552,\"ownedOutputCapBytes\":671088640,\"observedSharedCacheGrowthCapBytes\":536870912,\"mainSeconds\":900,\"finalSeconds\":90,\"outerSeconds\":1050,\"goMemoryLimit\":\"1GiB\",\"goWorkers\":2,\"memoryAdmissionBytes\":3221225472,\"allocationCensusMinimumIntervalSeconds\":1,\"originalLogsCapBytes\":16777216,\"estimateOnlyNotMeasuredNewPeak\":true,\"estimateBasis\":\"Numeric limits are unchanged from current N24 attempt2. The combined64 plus accepted queue source/product peak on the separately released exact E cache is unmeasured. The original limits stop the run; no cache-hit or capacity sufficiency is assumed.\"},\"ECache\":{\"path\":\"/mnt/development/projects/caches/pinkha-w1-t2-go-cache-20261127\",\"physicalNotAlias\":true,\"archivedNCacheUsedOrRestored\":false,\"requiresRootExplicitOwnershipRelease\":true,\"requiresActualNative117ThenSwift23\":true,\"nativeReceiptPath\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/runtime-attempt11/receipt.json\",\"swiftReceiptPath\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/swift-attempt4/receipt.json\",\"nativeSource\":{\"path\":\"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/qualify_native117_native11.py\",\"gitBlob\":\"e08629dae72da48b189d1572708ee03227af1587\",\"bytes\":199348,\"sha256\":\"4744b8f607794b414a10b6f77475fc8ac7b9dddd07ba197a5cc8cf9689c5bad2\"},\"swiftSource\":{\"path\":\"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/qualify_swift23_native11.py\",\"gitBlob\":\"253bbb53b3f9207097919d8d15dc326f906a44f0\",\"bytes\":133081,\"sha256\":\"a1391ece2d1dbecbdc09f98a9dd4517a15edb074a3150aff6f1cfce5f12644d9\"},\"futureActualReceiptSHA256MustBeSuppliedByCaller\":true,\"newPhysicalMetadataAndAllocationBaselineRequired\":true,\"sourcePreparationState\":\"FROZEN_NATIVE11_ORDINARY_COPY_AND_SWIFT4_ORIGINAL_JOB_QUALIFIERS_NO_RUNTIME_OR_CACHE_RELEASE\",\"historicalNative7FailurePreserved\":\"9d0be45f5088d76f7c959d38eb9b69e4e6318453e86eabf1d26fc973def7c41e\",\"newNativeEvents\":97,\"retainedNativeEvents\":20,\"actualNativeTotalRequired\":117,\"actualSwiftMethodsRequired\":23,\"physicalOwner\":[2064,168240,16832,0,0],\"historicalMetadataCachePath\":\"/mnt/development/projects/evidence/page154-final-validation-20261125/heart-cutover-native-store/attempt1/cache\",\"buildCacheOrigin\":{\"schema\":\"pinkha-e-explicit-shared-go-cache-origin-v1\",\"path\":\"/mnt/development/projects/caches/pinkha-w1-t2-go-cache-20261127\",\"physicalOwner\":[2064,168240,16832,0,0],\"previousConfiguredPath\":\"/mnt/development/projects/evidence/page154-final-validation-20261125/heart-cutover-native-store/attempt1/cache\",\"priorMetadataCachePath\":\"/mnt/development/projects/evidence/page154-final-validation-20261125/heart-cutover-native-store/attempt1/cache\",\"previousPathAbsenceObservation\":{\"gitBlob\":\"15ab179afda32ee058c3d73475555522dc2a6396\",\"bytes\":21504,\"sha256\":\"f1f910b691ad15fd844fa8b76962aa3c9f1d87c8e5af121d33e61c7cac5bae58\"},\"previousCachePathCreatedByThisController\":false,\"oldCacheRelocationClaim\":false,\"sharedMutableCache\":true,\"freshAllocationBaselineRequired\":true,\"wholeCacheContentQualification\":false,\"cacheHitAssumed\":false},\"nativeTerminalPath\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/runtime-attempt11/terminal-candidate.json\",\"nativeOriginalJobPath\":\"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/native11-original-job.json\",\"plainCacheOriginPath\":\"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/cache-origin-admission.json\",\"swiftTerminalPath\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/swift-attempt4/terminal-candidate.json\",\"swiftOriginalJobPath\":\"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/swift4-original-job.json\",\"nativeCacheView\":\"/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt11-20261127/cache-view\",\"nativeOriginLibrarySource\":{\"path\":\"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/plain_cache_origin_transition.py\",\"bytes\":58310,\"sha256\":\"d708b3bfadaf7e301805dc909aab93e13d8cae6025f7f69f46c9bf6a04d68294\",\"gitBlob\":\"02bf55dfaac52466c5e3585c984d7ec4353862a2\"},\"nativeDispatcherSource\":{\"gitBlob\":\"ba137dd48c63774020e3b14b2e20fff2e6430407\",\"bytes\":28461,\"sha256\":\"ba0cb3111677ff7d723719fede05ce73247138a1eb6681c4a1f7f46c5a8bcd57\"},\"nativeQualifierSource\":{\"path\":\"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/native11_qualified_readonly.py\",\"gitBlob\":\"ee544dd90d23d1c40f4d38ca4ecd55d7fa0004f8\",\"bytes\":127122,\"sha256\":\"644624d301cb6ccc1eebf96b402d563ffdfe9298b7e2ad5dad26b1c207574d08\"},\"swiftQualifierSource\":{\"path\":\"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/swift4_qualified_readonly.py\",\"bytes\":22655,\"sha256\":\"d14c89a0ab4a5822b2718787a184947244a117fa26d9af901a3e354ff7e8d660\",\"gitBlob\":\"3205f6b7122156cb81b280ecac18104e1c4e9629\"},\"originalQualifiedJobsRequired\":true,\"originalProvisionalPrimariesMustRemainUntouched\":true,\"readonlyControlCount\":108,\"nativeCacheRole\":\"Recorded private overlay over independently qualified failed-Native10 ordinary ROOT-filesystem copy, read-only original T2 and three previously qualified ordinary-copy lowers; no transfer of that overlay to the consumer.\",\"consumerCacheRole\":\"Only the unchanged physical T2 root, after explicit Root ownership release and a fresh consumer identity/allocation baseline. No copied lower or Native11 overlay is implicitly admitted.\",\"nativeFailedLowerLibrarySource\":{\"path\":\"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/failed_native10_plain_lower.py\",\"gitBlob\":\"b3d816109a8fa756146eab91c021591069416af6\",\"bytes\":80106,\"sha256\":\"03227fbc43d307ba13f99ce5aa5162373a5130a35dbdf579f33c2581c0bb8461\"},\"nativeFailedLowerReceiptPath\":\"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/failed-native10-plain-lower-admission.json\",\"nativeFailedLowerManifestPath\":\"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/failed-native10-plain-lower-manifest.json\",\"nativeFailedLowerRoot\":\"/var/lib/pinkha-e-failed-native10-plain-copy-20261129-attempt1\",\"nativeFailedLowerOriginalRoot\":\"/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt10-20261127/cache-upper\",\"nativeFailedLowerOriginalOwner\":[2064,185102,16832,0,0],\"nativeFailedLowerSourceCensus\":{\"bytes\":1425074,\"sha256\":\"cca349f6349dafa6be46b23eb0d66262976ece94177ae0aeb3ae9119954c6e2a\"},\"nativeCurrentControlCount\":104,\"swiftCurrentControlCount\":4},\"loopbackPolicy\":{\"file\":\"native_loopback_only.py\",\"gitBlob\":\"e53c119f0438c5d39cddd3fbf5fdf93b25b1050f\",\"bytes\":34205,\"sha256\":\"7a856daff7923e7f1b2e39610620b1a6f1e2d7c44e95c6df83ec82fdbbebabd1\",\"mode\":384,\"contract\":{\"gitBlob\":\"3058aac4239a1b75bb943a494e597c49276547e2\",\"bytes\":39065,\"sha256\":\"85011ec764089e8c5036a2282c2de860743441ee844b61f63412c2e4b2174711\"}},\"publicFixture\":{\"sourcePath\":\"internal/pinkha/migrationnative/testdata/local.yml\",\"runtimePath\":\"staging.yml\",\"bytes\":1137,\"sha256\":\"a3fe3c21144c2c82afa03b58014752c6bca6e5a9f3e69a1bc1b2b38415434756\",\"mode\":384,\"purpose\":\"One exact public configuration copy required by the unchanged HTTP helper; no account or retained staging network.\"},\"sourceMaps\":{\"production\":{\"gitBlob\":\"ab06110ff9c47ee68a451f68d21f1e42f18dc2b7\",\"bytes\":374407,\"sha256\":\"bd57710a631eaa201572b408f2e378f4c3136a104c7906b2a33ad008a3d06805\",\"sourceFiles\":1656,\"asset\":\"maps/NATIVE_PRODUCTION_SOURCE_MAP.json\",\"assetRoot\":\"union\"},\"qualification\":{\"path\":\"maps/native-qualification-source.json\",\"gitBlob\":\"46799bd8d8b9720141483547cb613dc45cc75dc9\",\"bytes\":377878,\"sha256\":\"6e15091ff57b069006aaf983ff71d4518ccdc9fc798208e075ad888cbfda9f29\"},\"sdkProduction\":{\"gitBlob\":\"89a9e84818b85dd3606f8fd84ef88a1cb27ce0a9\",\"bytes\":149267,\"sha256\":\"8896376521f890f91caee0698942bf0d343e8cfa4d84fe8e00c829cd8171d39d\",\"sourceFiles\":761,\"asset\":\"maps/SDK_PRODUCTION_SOURCE_MAP.json\",\"assetRoot\":\"union\"},\"sdkQualification\":{\"path\":\"maps/sdk-qualification-source.json\",\"gitBlob\":\"2a38268123de0d212d1dc0617400cf9b44143d49\",\"bytes\":150411,\"sha256\":\"bc4781e842fa18669fbcde2e09b59debeb2ff77d2b019ee2e22e8adac15b0307\"}},\"sourceCounts\":{\"production\":1656,\"qualification\":1670,\"sdkProduction\":761,\"sdkQualification\":766,\"extraRuntimeConfiguration\":1,\"physicalRuntimeSourceFiles\":1671},\"fixturePolicy\":{\"temporary\":\"output/temporary\",\"TMPDIR\":\"output/fixtures\",\"freshOnly\":true,\"originalOrRetainedAccountInputs\":0,\"controllerReadsPrivateFixturePayloads\":false,\"successfulTempDirCleanupRequired\":true,\"failedOutputRetained\":true,\"oldN64FixtureFourDirectoryCensusNotReused\":true,\"requiredEnvironmentMarker\":\"PINKHA_FRESH_FILES_FIXTURE_ROOT=/mnt/development/projects/evidence/pinkha-w1-fresh-files-open-20261127/native-rendition16-attempt1/fixtures\",\"environmentMarkerDoesNotAuthorizeRetainedInputs\":true},\"sourceSelectionScope\":{\"parents\":16,\"children\":101,\"runPassEvents\":117,\"queue10Reexecuted\":0,\"native64MethodsExecuted\":0,\"originalC13Runtime18Reexecuted\":0,\"noSkip\":true,\"noMissingOrExtraEvents\":true,\"allOwnedGroupsNormalAbsent\":true},\"preparationOnly\":true,\"physicalInstallation\":null,\"compilerTestsNative\":null,\"loopbackDriverBinding\":{\"sourceReceipt\":{\"path\":\"/mnt/development/projects/evidence/pinkha-w1-fresh-files-open-20261127/attempt7/result.json\",\"bytes\":19865,\"sha256\":\"f832753c0d365e984ed7f53ad6f4e3b20b125562b1871e0d7c5d5c54794fdfe2\"},\"field\":\"goToolchain.driver\",\"parentFreshReadBeforeCommands\":true,\"wrapperFreshReadBeforeExec\":true,\"tupleMandatory\":true,\"unseenHardcodedDigest\":false},\"executionPrerequisites\":[\"Exact adopted source/controller and installer review plus physical readback.\",\"Successful separately qualified ordinary ROOT-filesystem copy admission, exact manifest and all ten current provenance controls, with original failed Native10 source and observed source-xattr census preserved; copied destination owner must come from that actual qualification.\",\"Actual Native11 original succeeded/zero/nontruncated job, provisional primary, terminal candidate and exact final qualified stdout under the fixed source/dispatcher; all117 original obligations and source/custody checks remain mandatory.\",\"Actual Swift4 original succeeded/zero/nontruncated job, provisional primary, terminal candidate and unique final qualified stdout under the fixed controller, binding the exact Native11 qualification and all23 original methods/source checks.\",\"Root's explicit exclusive cache ownership release; no receipt status implies ownership.\",\"The explicit physical T2 cache owner must match E's actual final five-field owner, then receive N's own fresh identity/allocation baseline.\",\"Original fresh N root/development/memory admission and live output/cache/time/process gates.\",\"Separate exact Root dispatch grant; source adoption and this plan do not dispatch.\",\"Exact C16 union/correction/network/main source review and physical source admission.\",\"Separate reviewed loopback namespace must be admitted with the exact parent-bound driver tuple; no host-network fallback.\",\"All16 parents and101 named children must pass exactly; no skip, missing/extra outcome or retained-test replay.\"],\"currentAcceptance\":{\"sourceOnly\":true,\"installed\":false,\"parsed\":false,\"compiled\":false,\"testsRun\":false,\"nativeRun\":false,\"native97AndSwift23PrerequisiteSatisfied\":false,\"cacheRelease\":false,\"networkPolicy\":\"SOURCE_ONLY_NOT_PARSED_INSTALLED_OR_EXECUTED\",\"latestNative9\":\"FAILED_SHARED_CACHE_GROWTH_BEFORE_TESTS_NO_C16_RELEASE\",\"native10AndSwift3PrerequisiteSatisfied\":false,\"native11AndSwift4PrerequisiteSatisfied\":false,\"ordinaryCopyAdmissionSatisfied\":false,\"retainedNative10Failure\":\"FAILED_ORIGINAL_800MIB_OWNED_BUILD_CAP_NO_C16_RELEASE\",\"retainedCopyInstallerFailure\":\"CAPACITY_REFUSAL_BEFORE_FIRST_WRITE_NO_COPIED_LOWER_OWNER\"},\"loopbackReceipt\":{\"schema\":\"pinkha-c16-native-loopback-policy-v1\",\"status\":\"POLICY_ARMED_BEFORE_EXEC_NOT_RUNTIME_ACCEPTANCE\",\"maximumBytes\":32768,\"filename\":\"native-loopback-policy.json\",\"execCountAtReceipt\":0,\"syscallRuleCount\":109,\"syscallRulesSHA256\":\"fd40bf0af597b39519f87243ca03767475e873e608354bb8058bd67a65c8b4a3\",\"positiveControls\":[{\"family\":2,\"tcpRoundTrip\":true,\"udpReceived\":true},{\"family\":10,\"tcpRoundTrip\":true,\"udpReceived\":true}],\"negativeControls\":[{\"control\":\"non-loopback-tcp-2\",\"errno\":101,\"passed\":true},{\"control\":\"non-loopback-udp-2\",\"errno\":101,\"passed\":true},{\"control\":\"non-loopback-tcp-10\",\"errno\":101,\"passed\":true},{\"control\":\"non-loopback-udp-10\",\"errno\":101,\"passed\":true},{\"control\":\"socket-unix\",\"errno\":1,\"passed\":true},{\"control\":\"socket-packet\",\"errno\":1,\"passed\":true},{\"control\":\"socket-vsock\",\"errno\":1,\"passed\":true},{\"control\":\"socket-raw-ipv4\",\"errno\":1,\"passed\":true},{\"control\":\"socketpair-invalid-result-pointer\",\"errno\":1,\"passed\":true},{\"control\":\"setns-invalid-fd\",\"errno\":1,\"passed\":true},{\"control\":\"unshare-zero\",\"errno\":1,\"passed\":true},{\"control\":\"clone3-invalid-arguments\",\"errno\":38,\"passed\":true},{\"control\":\"io_uring_setup-invalid-arguments\",\"errno\":1,\"passed\":true},{\"control\":\"pidfd_getfd-invalid-arguments\",\"errno\":1,\"passed\":true}],\"namespaceNames\":[\"net\",\"user\",\"mnt\",\"pid\",\"ipc\",\"uts\",\"cgroup\"],\"securebits\":239,\"deniedSyscalls\":[\"setns\",\"unshare\",\"mount\",\"umount2\",\"move_mount\",\"open_tree\",\"fsopen\",\"fsconfig\",\"fsmount\",\"fspick\",\"mount_setattr\",\"ptrace\",\"process_vm_readv\",\"process_vm_writev\",\"pidfd_getfd\",\"open_by_handle_at\",\"bpf\",\"io_uring_setup\",\"io_uring_enter\",\"io_uring_register\",\"capset\",\"setsid\",\"setpgid\",\"socketpair\"],\"namespaceCloneBitsDenied\":[128,131072,33554432,67108864,134217728,268435456,536870912,1073741824],\"parentNamespaceAndFilterObservation\":true,\"sameF9GroupRequired\":true,\"armedReceiptAloneIsAcceptance\":false},\"childEnvironmentScope\":{\"removeInheritedLoaderVariables\":[\"LD_*\",\"DYLD_*\"],\"removeInheritedProxyVariables\":\"case-insensitive *_proxy\",\"source\":\"Exact new loopback policy requirement; no new route, credential, download or account permission.\"},\"qualificationKnownStatus\":\"This additive source successor is unparsed/uninstalled/unrun. It requires the separately qualified ordinary copy, actual original Native11 and Swift4 successful jobs and exact terminal qualification. Historical Native9 cache-growth and Native10 owned-build failures remain failures; the ordinary-copy installer capacity refusal created no source or copied lower. No source artifact, provisional primary or terminal candidate alone releases a cache or accepts a runtime.\",\"historicalECache\":{\"path\":\"/mnt/development/projects/caches/pinkha-w1-t2-go-cache-20261127\",\"physicalNotAlias\":true,\"archivedNCacheUsedOrRestored\":false,\"requiresRootExplicitOwnershipRelease\":true,\"requiresActualNative117ThenSwift23\":true,\"nativeReceiptPath\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/runtime-attempt9/receipt.json\",\"swiftReceiptPath\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/swift-attempt2/receipt.json\",\"nativeSource\":{\"path\":\"/mnt/development/projects/evidence/pinkha-e-native97-t2cache-preparation-20261128-attempt1/qualify_native97.py\",\"bytes\":184363,\"sha256\":\"f4e0c02dbba932e6e1f48eb64318546ab6dcf47c590b7f2cf04b96ee1a938cc3\"},\"swiftSource\":{\"path\":\"/mnt/development/projects/evidence/pinkha-e-swift23-native97-t2cache-preparation-20261128-attempt1/qualify_swift23.py\",\"bytes\":108780,\"sha256\":\"6e3a2d2c55cf3476c594401e2591a5ed0022e6c523d72e73da1fe644eab22d31\"},\"futureActualReceiptSHA256MustBeSuppliedByCaller\":true,\"newPhysicalMetadataAndAllocationBaselineRequired\":true,\"sourcePreparationState\":\"E97_PLUS_RETAINED20_AND_SWIFT23_T2_CACHE_SUCCESSORS_NOT_RUN_NO_CACHE_RELEASE\",\"historicalNative7FailurePreserved\":\"9d0be45f5088d76f7c959d38eb9b69e4e6318453e86eabf1d26fc973def7c41e\",\"newNativeEvents\":97,\"retainedNativeEvents\":20,\"actualNativeTotalRequired\":117,\"actualSwiftMethodsRequired\":23,\"physicalOwner\":[2064,168240,16832,0,0],\"historicalMetadataCachePath\":\"/mnt/development/projects/evidence/page154-final-validation-20261125/heart-cutover-native-store/attempt1/cache\",\"buildCacheOrigin\":{\"schema\":\"pinkha-e-explicit-shared-go-cache-origin-v1\",\"path\":\"/mnt/development/projects/caches/pinkha-w1-t2-go-cache-20261127\",\"physicalOwner\":[2064,168240,16832,0,0],\"previousConfiguredPath\":\"/mnt/development/projects/evidence/page154-final-validation-20261125/heart-cutover-native-store/attempt1/cache\",\"priorMetadataCachePath\":\"/mnt/development/projects/evidence/page154-final-validation-20261125/heart-cutover-native-store/attempt1/cache\",\"previousPathAbsenceObservation\":{\"gitBlob\":\"15ab179afda32ee058c3d73475555522dc2a6396\",\"bytes\":21504,\"sha256\":\"f1f910b691ad15fd844fa8b76962aa3c9f1d87c8e5af121d33e61c7cac5bae58\"},\"previousCachePathCreatedByThisController\":false,\"oldCacheRelocationClaim\":false,\"sharedMutableCache\":true,\"freshAllocationBaselineRequired\":true,\"wholeCacheContentQualification\":false,\"cacheHitAssumed\":false}},\"preservedC16Plan\":{\"file\":\"QUALIFICATION_PLAN.json\",\"gitBlob\":\"55a0f0df947b63fc9ed95198d5b100fe2328920d\",\"bytes\":17853,\"sha256\":\"77e3a2c5c47d924e05baef6fee9269ca4f6f07be13185f783e648f3db5675ddd\",\"mode\":384},\"qualifiedReleaseAdmission\":{\"file\":\"native11_swift4_release.py\",\"gitBlob\":\"0bf7b2b14ee4a2816a08d79848511602793a328f\",\"bytes\":29068,\"sha256\":\"c57d37febde29593f0bf0c6e2d262c8309fa71cfcb7c286b3c971e9c32ad5855\",\"mode\":384},\"qualifiedReleasePolicy\":{\"sameSharedHelperAsNative64\":true,\"originalProvisionalPrimariesUntouched\":true,\"independentActualPinsRequired\":true,\"originalNativeJobTimeoutSeconds\":3160,\"originalSwiftJobTimeoutSeconds\":1350,\"readonlyControlMetadataCount\":108,\"allElevenFieldsAndWholeHashesFinal\":true,\"separateRootOwnershipGrantRequired\":true,\"noProducerImportOrOwnerConstructionInQualifiers\":true,\"sourceOnlySuccessorOf\":{\"gitBlob\":\"79627be46f5ed27685c395a80b24e18790a92521\",\"bytes\":113157,\"sha256\":\"87a603d76c758fbbaff0f73dbeae3802d3ed1af037cd6ad710d7bbdd90bf66d6\"},\"newMainFilename\":\"qualify_rendition16_native11.py\",\"newPlanFilename\":\"QUALIFICATION_NATIVE11_PLAN.json\",\"originalOutputAndNetworkNamespaceUnchanged\":true,\"oldPlanAndSourceCarrierPreserved\":true,\"oldNative64AndQueueSelectionsNotReplayed\":true,\"nativeCurrentControlCount\":104,\"swiftCurrentControlCount\":4,\"ordinaryCopyPinsIndependentlySupplied\":true,\"originalFailedNative10NotAccepted\":true},\"preservedNative10SourceCheckpoint\":{\"main\":{\"file\":\"qualify_rendition16_native10.py\",\"gitBlob\":\"79627be46f5ed27685c395a80b24e18790a92521\",\"bytes\":113157,\"sha256\":\"87a603d76c758fbbaff0f73dbeae3802d3ed1af037cd6ad710d7bbdd90bf66d6\"},\"plan\":{\"file\":\"QUALIFICATION_NATIVE10_PLAN.json\",\"gitBlob\":\"dd6366ec48edbc8e25920d7fa8cdd30959fcde85\",\"bytes\":25306,\"sha256\":\"9a88a31ef8adbb6702b2bcdef6220dd16c330d2b0bfeab18ffdb78a8f39df27c\"},\"sharedRelease\":{\"file\":\"native10_swift3_release.py\",\"gitBlob\":\"bb7d77f822147200874d573757562ad1247e2efc\",\"bytes\":25851,\"sha256\":\"ae4098ff89f1753fe4fe3473b493db1de932b6bfbbdb09a16e1f0b2476c24317\"},\"role\":\"Preserved exact unrun predecessor in the source carrier and complete literal inverse, not current release admission.\",\"originalProvisionalPrimariesUnchanged\":true}}")
OWNER_CONTROLS = json.loads("{\"latestN24\":{\"preparation\":\"/mnt/development/projects/evidence/pinkha-n-bound-http-native24-preparation-20261128-attempt2\",\"controller\":{\"file\":\"preserved/latest-native24-controller.py\",\"bytes\":42012,\"sha256\":\"06c1e5e1c6107c333f1dfed7ccc633ba42aba4953b8d856161a78865ee07f2ef\",\"mode\":384,\"gitBlob\":\"e32b1c3cb1a4f1f67a4cc4cc2e0e34a9077020eb\"},\"plan\":{\"file\":\"N24_SOURCE_PLAN.json\",\"bytes\":14424,\"sha256\":\"22d2218dd632b471f1076b31823b25cefcdeaa07b269b433b6898992084eeb25\",\"mode\":384,\"gitBlob\":\"1cb4be7f60a3a50ef447eb09d5c698b2fb23d980\"},\"inputs\":{\"file\":\"native24_inputs.py\",\"bytes\":29199,\"sha256\":\"10b1fd36cc0eb12a541e581a2a5824119e3ed56622a243b9a314065f3d8c0221\",\"mode\":384,\"gitBlob\":\"a7f029a30a71699554c1fdc83e0e66f8c10c8b2b\"},\"pureSchemaPass\":{\"file\":\"preserved/latest-public-source-schema-pass.json\",\"bytes\":10574,\"sha256\":\"da8ded3c7c626d78412b9e2e755bee4eef26f28ad55507f49b397b3431d24762\",\"mode\":384,\"gitBlob\":\"05f8eb5cf79815426cee6749d71adaf0c8e9e5ad\"},\"priorSchemaFailure\":{\"file\":\"preserved/latest-predecessor-schema-failure.json\",\"bytes\":4548,\"sha256\":\"f10ff3b2f15a6328935ffab120f1aec77f65b1e87325fe47514d7f53f4cf4b9c\",\"mode\":384,\"gitBlob\":\"4c6602f75d23edbb810ffdd1cb9bfdebf39bca96\"}},\"selectedModule\":{\"file\":\"native64_selected.py\",\"bytes\":61551,\"sha256\":\"f1d8aca33fa94477e96bf8e4f8773daa8b93a9752cd9658ca8ab6d93f086bf59\",\"mode\":384,\"gitBlob\":\"75fb81270ea1b1b8ed3351d92705abf37a128f95\"},\"queueAdmission\":{\"file\":\"accepted_queue_inputs.py\",\"bytes\":23274,\"sha256\":\"df80c40bc6265b99719505cb80454fc1d17a139a433415aee619a00e7ac15f4e\",\"mode\":384,\"gitBlob\":\"f0f5b2e7ec9f631846813453354992fcda3b2a0d\"},\"releaseAdmission\":{\"file\":\"native64_release.py\",\"bytes\":13574,\"sha256\":\"e87d4efa98bb2a5dd2c139e71ecaa12bc743d5c011e9a0d9de46995d6f7db9f7\",\"mode\":384,\"gitBlob\":\"cbf0cb0d2ab6ef2bd50d92eec031dd24a6ad0d42\"},\"preservedEProposal\":{\"sourceCommit\":\"6505b207db326987a9b2c40bbde415fdf7a79bf8\",\"plan\":{\"file\":\"embedded-boot-lifecycle/EXTENSION_PLAN.json\",\"bytes\":22812,\"sha256\":\"39fadf98c561b8ed6c1fb2919e5414c11410d17a79f2c2d34bfb280a1a06e616\",\"mode\":384,\"gitBlob\":\"e9a356ddac28bad459e8955b67c260d20664e1cb\"},\"module\":{\"file\":\"preserved/embedded_boot_lifecycle_broker.py\",\"bytes\":59090,\"sha256\":\"fa34191fa1dccfdeea8e6cd3b81370dd994c37d57ff84b79cc4f71aff323a3e7\",\"mode\":384,\"gitBlob\":\"75776a4daa118407342b328eb6fcfd8b84ebdc2b\"},\"referenceGraft\":{\"file\":\"preserved/REFERENCE_GRAFT.json\",\"bytes\":13903,\"sha256\":\"44f92549a112c828756808a29e1dc9d09128013c5f38fac221a65458ae023d38\",\"gitBlob\":\"3807069afe88da4b6d3a56a375feb633c57016ee\",\"mode\":384},\"originallyUsedOlderDonor\":true,\"currentAdoptionUsesLatestRecoveredDonor\":true}}")
INPUT_HELPER_SHA = '10b1fd36cc0eb12a541e581a2a5824119e3ed56622a243b9a314065f3d8c0221'
INPUT_HELPER_BYTES = 29199
OWNED = Path('/mnt/development/projects/evidence/pinkha-n-runtime-state-publication-controls-20261127-attempt1/owned_swift_commands.py')
OWNED_SHA = 'f9de18c0fdc879ff916ba34e9afa0da9d6b91444eebfa1e5a8d6a50d3523ca56'
OWNED_PROOF = Path('/mnt/development/projects/evidence/pinkha-e-engine-retained-root-relocation-20261127/swift-lifecycle-controls1/result.json')
OWNED_PROOF_SHA = '040ffa3fcf93094369e24928732aeba9eb10fdb673db76ab7540a887748aa27d'
OFFLINE = Path('/mnt/development/projects/worktrees/anytype-w1-functional-migration-20261127/Tools/AnyEngineValidation/native_source_preservation/linux_outbound_denial.py')
OFFLINE_SHA = '6eaca8b9602f9c1c7fce4b8a176759ad1a10577c0ee74eddb3264992976e86b1'
OFFLINE_PROOF = Path('/var/lib/pinkha-w1-functional-migration-20261127/canonical-definition-native-attempt3/result.json')
OFFLINE_PROOF_SHA = 'afef209a66b65edf14dd2acff2d53b073e2bb37d1937928592af3f9378d0f3ab'
SECCOMP = Path('/usr/lib/aarch64-linux-gnu/libseccomp.so.2.5.5')
SECCOMP_SHA = '3d128123b494ca9e88f3c237b0912397145af1754e86ea99f460af6857441f19'
SDK_PREFIX = '.runtime-artifacts/sdk-source/'
ROOT_FLOOR, DEV_FLOOR = 2*GIB, 512*MIB
OUTPUT_CAP, CACHE_CAP, LOG_CAP = 640*MIB, 512*MIB, 16*MIB
MAIN_SECONDS, FINAL_SECONDS = 900, 90
N24_GROUPS = json.loads("{\"server-units\":{\"github.com/anyproto/any/internal/server\":[\"TestBoundEngineGateRejectsABAAndDrainsOriginalGeneration\",\"TestBoundEngineAdmissionPreservesOriginalOutcomeAfterRetirement\",\"TestBoundEngineHeadersFailBeforeDispatchAndBindingIsExplicit\",\"TestBoundEngineRequestAvoidsAuthMutexAndUsesCapturedCancellation\",\"TestACLConsumedRecordErrorsKeepTypedContract\"]},\"fresh-sdk\":{\"github.com/anyproto/any-sync-sdk\":[\"TestCurrentReaderLocalSettingsAndBuiltinStopAtSignedRemoval\"]},\"fresh-http\":{\"github.com/anyproto/any/internal/server\":[\"TestBoundHTTPFreshOwnerSettingsAndDeclaredLocalBuiltin\",\"TestBoundHTTPTechSpaceRefusalUsesCapturedSDK\",\"TestBoundHTTPDrainTimeoutKeepsCapturedSDKUntilHolderLeaves\"]}}")
N24_SUBCASES = json.loads("{\"TestBoundEngineAdmissionPreservesOriginalOutcomeAfterRetirement\":[\"No_Content\",\"Conflict\"],\"TestBoundEngineHeadersFailBeforeDispatchAndBindingIsExplicit\":[\"missing\",\"duplicate-account\",\"duplicate-run\",\"combined-run\",\"upper-run\",\"foreign-account\",\"stale-run\"],\"TestACLConsumedRecordErrorsKeepTypedContract\":[\"missing_request\",\"consumed_request_wrapped\",\"missing_record\",\"consumed_record_wrapped\",\"cancelled_or_deadline\",\"untyped_lookalike\"]}")

GROUPS = json.loads("{\"private-ledger\":{\"github.com/anyproto/any-sync-sdk/internal/migrationintent\":[\"TestPreparedRenditionLedgerLostAckRestartKeepsFirstKeyAndEnvelope\",\"TestPreparedRenditionLedgerRejectsForeignOriginalAndSamePlanDrift\",\"TestPreparedRenditionLedgerTagClaimIsLocalAndImmutable\",\"TestPreparedRenditionLedgerEveryRetryRequiresDurabilityBarrier\"]},\"signed-native-guard\":{\"github.com/anyproto/any-sync-sdk/internal/commitguard\":[\"TestPreparedRenditionGuardInlineAndFullDurableStorage\",\"TestPreparedRenditionGuardRejectsMetadataAndTokenConfusion\",\"TestPreparedRenditionGuardCurrentACLAndCancellationAtStorage\",\"TestPreparedRenditionGuardLostAckKnownHistoryStillRequiresWriter\"]},\"real-native-and-peer\":{\"github.com/anyproto/any/internal/pinkha/migrationnative\":[\"TestPreparedRenditionNativeSamePlanRestartAndExactVariantReadback\",\"TestPreparedRenditionNativeOriginalBindingBodyAndPendingOwnerRefusals\",\"TestPreparedRenditionNativeTagReservationAndObservedAmbiguity\",\"TestPreparedRenditionNativePeerIntroducedDuplicateRefusesCompletion\"]},\"bound-http\":{\"github.com/anyproto/any/internal/server\":[\"TestPreparedRenditionHTTPStrictMetadataBeforeAnyBodyRead\",\"TestPreparedRenditionHTTPNativeReceiptAndAmbiguity\",\"TestPreparedRenditionHTTPExpectedBindingRoutesRejectBeforeBody\",\"TestPreparedRenditionHTTPCancellationPrecedesContentAndAmbiguity\"]}}")
SUBCASES = json.loads("{\"TestPreparedRenditionLedgerLostAckRestartKeepsFirstKeyAndEnvelope\":[\"bytes-0\",\"bytes-4095\",\"bytes-4096\"],\"TestPreparedRenditionLedgerRejectsForeignOriginalAndSamePlanDrift\":[\"account\",\"space\",\"store\",\"plan\",\"plan-hash\",\"owner\",\"file\",\"source\",\"source-digest\",\"fingerprint\",\"self-intent\",\"rendition-parent\"],\"TestPreparedRenditionGuardInlineAndFullDurableStorage\":[\"inline-exif\",\"full-large\"],\"TestPreparedRenditionGuardRejectsMetadataAndTokenConfusion\":[\"wrong-variant\",\"wrong-original\",\"missing-ancestry\",\"wrong-name\",\"wrong-mime\",\"wrong-hash\",\"wrong-bytes\",\"mixed-tier\",\"not-sealed\",\"extra-cleartext\",\"wrong-owner\",\"wrong-size\",\"wrong-dataset\",\"encrypted\",\"changed-reserved-payload\",\"ordinary-token\",\"original-inline-token\",\"missing-deferred\"],\"TestPreparedRenditionGuardCurrentACLAndCancellationAtStorage\":[\"head-advance\",\"rekey\",\"revoked-writer\",\"cancelled\"],\"TestPreparedRenditionNativeOriginalBindingBodyAndPendingOwnerRefusals\":[\"fingerprint\",\"source-digest\",\"source-key\",\"file-id\",\"owner\",\"plan\",\"plan-hash\",\"store\",\"rendition-as-original\",\"original-tag\"],\"TestPreparedRenditionHTTPStrictMetadataBeforeAnyBodyRead\":[\"missing-original\",\"null-original\",\"unknown-signed-bytes\",\"unknown-content-root\",\"missing-name\",\"null-size\",\"negative-size\",\"too-large\",\"empty-variant\",\"original-tag\",\"control-tag\",\"long-tag\",\"foreign-owner-shape\",\"long-UTF8-name\",\"hash-uppercase\",\"source-kind\",\"missing-original-intent\",\"null-original-fingerprint\",\"bad-original-intent\",\"bad-original-source\",\"unknown-original\",\"duplicate-header\",\"noncanonical-header\",\"body-length\",\"content-type\",\"spec-digest\"],\"TestPreparedRenditionHTTPExpectedBindingRoutesRejectBeforeBody\":[\"GET/v1/spaces/unresolved/pinkha/migration/rendition/capabilities/missing\",\"GET/v1/spaces/unresolved/pinkha/migration/rendition/capabilities/duplicate-account\",\"GET/v1/spaces/unresolved/pinkha/migration/rendition/capabilities/duplicate-run\",\"GET/v1/spaces/unresolved/pinkha/migration/rendition/capabilities/foreign-account\",\"GET/v1/spaces/unresolved/pinkha/migration/rendition/capabilities/stale-run\",\"PUT/v1/spaces/unresolved/pinkha/migration/intents/intent/rendition/prepare/missing\",\"PUT/v1/spaces/unresolved/pinkha/migration/intents/intent/rendition/prepare/duplicate-account\",\"PUT/v1/spaces/unresolved/pinkha/migration/intents/intent/rendition/prepare/duplicate-run\",\"PUT/v1/spaces/unresolved/pinkha/migration/intents/intent/rendition/prepare/foreign-account\",\"PUT/v1/spaces/unresolved/pinkha/migration/intents/intent/rendition/prepare/stale-run\",\"GET/v1/spaces/unresolved/pinkha/migration/intents/intent/rendition/missing\",\"GET/v1/spaces/unresolved/pinkha/migration/intents/intent/rendition/duplicate-account\",\"GET/v1/spaces/unresolved/pinkha/migration/intents/intent/rendition/duplicate-run\",\"GET/v1/spaces/unresolved/pinkha/migration/intents/intent/rendition/foreign-account\",\"GET/v1/spaces/unresolved/pinkha/migration/intents/intent/rendition/stale-run\",\"POST/v1/spaces/unresolved/pinkha/migration/intents/intent/rendition/commit/missing\",\"POST/v1/spaces/unresolved/pinkha/migration/intents/intent/rendition/commit/duplicate-account\",\"POST/v1/spaces/unresolved/pinkha/migration/intents/intent/rendition/commit/duplicate-run\",\"POST/v1/spaces/unresolved/pinkha/migration/intents/intent/rendition/commit/foreign-account\",\"POST/v1/spaces/unresolved/pinkha/migration/intents/intent/rendition/commit/stale-run\"],\"TestPreparedRenditionHTTPCancellationPrecedesContentAndAmbiguity\":[\"content/live\",\"content/cancelled\",\"content/deadline\",\"ambiguous/live\",\"ambiguous/cancelled\",\"ambiguous/deadline\"]}")


def require(value, message):
    if not value:
        raise RuntimeError(message)


def identity(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def physical(path, directory=False):
    require(path.is_absolute() and path.resolve() == path and not path.is_symlink(), 'physical canonical path required')
    info = path.lstat()
    require(stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode), 'regular physical input kind')
    return info


def stat_identity(info):
    return tuple(getattr(info, name) for name in
                 ('st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_uid', 'st_gid',
                  'st_size', 'st_blocks', 'st_atime_ns', 'st_mtime_ns', 'st_ctime_ns'))


def qualified_metadata(info):
    return {'device': info.st_dev, 'inode': info.st_ino, 'mode': info.st_mode,
            'uid': info.st_uid, 'gid': info.st_gid, 'nlink': info.st_nlink,
            'size': info.st_size, 'blocks': info.st_blocks, 'atimeNS': info.st_atime_ns,
            'mtimeNS': info.st_mtime_ns, 'ctimeNS': info.st_ctime_ns}


def frozen(path, maximum=4*MIB):
    before = physical(path)
    require(before.st_nlink == 1 and 0 <= before.st_size <= maximum, 'bounded single-link immutable input')
    original = stat_identity(before)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as stream:
        require(stat_identity(os.fstat(stream.fileno())) == original, 'immutable descriptor full identity')
        raw = stream.read(before.st_size+1)
        require(stat_identity(os.fstat(stream.fileno())) == original, 'immutable descriptor changed')
    require(stat_identity(path.lstat()) == original and len(raw) == before.st_size,
            'immutable pathname, nanosecond metadata, or bytes changed')
    return raw


def relative(name):
    path = PurePosixPath(name)
    require(name and not path.is_absolute() and str(path) == name and '..' not in path.parts and '\\' not in name,
            'closed source-relative path')
    return path


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def exclusive(path, raw, mode=0o600):
    physical(path.parent, True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, mode)
    with os.fdopen(fd, 'wb') as stream:
        stream.write(raw)
        stream.flush()
        os.fchmod(stream.fileno(), mode)
        os.fsync(stream.fileno())
    sync_directory(path.parent)
    require(frozen(path, max(1, len(raw))) == raw, 'exclusive complete byte readback')


def source_inventory(root, checkpoint):
    physical(root, True)
    files, modes, pending = {}, {}, [root]
    count = 0
    while pending:
        checkpoint()
        directory = pending.pop()
        fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC)
        try:
            with os.scandir(fd) as rows:
                names = []
                for row in rows:
                    checkpoint()
                    require(count+len(names) < 10000, 'bounded source discovery')
                    names.append(row.name)
                names.sort()
        finally:
            os.close(fd)
        for name in names:
            checkpoint()
            member = directory/name
            info = member.lstat()
            count += 1
            require(count <= 10000 and not stat.S_ISLNK(info.st_mode), 'bounded source without aliases')
            if stat.S_ISDIR(info.st_mode):
                pending.append(member)
            else:
                require(stat.S_ISREG(info.st_mode), 'regular source member')
                key = member.relative_to(root).as_posix()
                files[key] = identity(frozen(member, 32*MIB))
                modes[key] = stat.S_IMODE(info.st_mode)
    return {'files': files, 'modes': modes}


def allocation(root, mutable=False):
    physical(root, True)
    count, total, seen, pending = 0, 0, set(), [root]
    began = time.monotonic()
    while pending:
        directory = pending.pop()
        try:
            fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC)
        except FileNotFoundError:
            if mutable:
                continue
            raise
        try:
            count += 1
            require(count <= 100000 and time.monotonic()-began <= 8, 'finite allocation census')
            with os.scandir(fd) as rows:
                names = []
                for row in rows:
                    count += 1
                    require(count <= 100000 and time.monotonic()-began <= 8,
                            'finite allocation discovery')
                    names.append(row.name)
        finally:
            os.close(fd)
        for name in [None]+names:
            member = directory if name is None else directory/name
            try:
                info = member.lstat()
            except FileNotFoundError:
                if mutable:
                    continue
                raise
            require(stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode), 'no output/cache special files or aliases')
            key = (info.st_dev, info.st_ino)
            if key not in seen:
                total += max(info.st_size, info.st_blocks*512) if stat.S_ISREG(info.st_mode) else info.st_blocks*512
                seen.add(key)
            if name is not None and stat.S_ISDIR(info.st_mode):
                pending.append(member)
            if name == 'original.log':
                require(info.st_size <= LOG_CAP, 'bounded original command log')
            require(time.monotonic()-began <= 8, 'finite allocation census')
    return total


def normal(row):
    return row.get('exitCode') == 0 and row.get('processGroupAbsent') is True and not row.get('forcedCleanup') and \
        row.get('cleanupErrors') == [] and row.get('signals') == []


def parse_events(raw, packages, subcases=SUBCASES):
    require(len(raw) <= LOG_CAP, 'bounded Go event stream')
    expected = Counter()
    for package, methods in packages.items():
        for method in methods:
            expected[(package, method)] += 1
            for child in subcases.get(method, ()):
                expected[(package, method+'/'+child)] += 1
    starts, passes, package_passes = Counter(), Counter(), Counter()
    for line in raw.splitlines():
        require(len(line) <= 2*MIB, 'bounded Go event line')
        if not line:
            continue
        event = json.loads(line)
        require(isinstance(event, dict) and event.get('Package') in packages, 'every event belongs to a selected package')
        action, name = event.get('Action'), event.get('Test')
        require(action not in ('skip', 'fail'), 'no skipped or failed method/package')
        if name is not None:
            key = (event['Package'], name)
            require(key in expected, 'no old or undeclared test/subcase')
            if action == 'run':
                starts[key] += 1
            if action == 'pass':
                passes[key] += 1
        elif action == 'pass':
            package_passes[event['Package']] += 1
    require(starts == passes == expected and package_passes == Counter({p: 1 for p in packages}),
            'one exact run/pass per new method/subcase and package')
    return {'runs': sum(starts.values()), 'passes': sum(passes.values()), 'skips': 0, 'failures': 0,
            'methods': [{'package': p, 'name': n} for p, n in sorted(expected)],
            'packages': sorted(package_passes)}



def main():
    require(not sys.flags.optimize, 'qualification requires assertions enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--self-sha256', required=True)
    parser.add_argument('--e-native-receipt-sha256', required=True)
    parser.add_argument('--e-swift-receipt-sha256', required=True)
    parser.add_argument('--e-native-receipt-bytes', type=int, required=True)
    parser.add_argument('--e-native-terminal-sha256', required=True)
    parser.add_argument('--e-native-terminal-bytes', type=int, required=True)
    parser.add_argument('--e-native-job-sha256', required=True)
    parser.add_argument('--e-native-job-bytes', type=int, required=True)
    parser.add_argument('--e-native-job-id', required=True)
    parser.add_argument('--plain-cache-origin-sha256', required=True)
    parser.add_argument('--plain-cache-origin-bytes', type=int, required=True)
    parser.add_argument('--failed-native10-lower-receipt-sha256', required=True)
    parser.add_argument('--failed-native10-lower-receipt-bytes', type=int, required=True)
    parser.add_argument('--failed-native10-lower-manifest-sha256', required=True)
    parser.add_argument('--failed-native10-lower-manifest-bytes', type=int, required=True)
    parser.add_argument('--e-swift-receipt-bytes', type=int, required=True)
    parser.add_argument('--e-swift-terminal-sha256', required=True)
    parser.add_argument('--e-swift-terminal-bytes', type=int, required=True)
    parser.add_argument('--e-swift-job-sha256', required=True)
    parser.add_argument('--e-swift-job-bytes', type=int, required=True)
    parser.add_argument('--e-swift-job-id', required=True)
    parser.add_argument('--root-cache-release-confirmed', action='store_true', required=True)
    parser.add_argument('--embedded-extension-plan-sha256', required=True)
    args = parser.parse_args()
    for value in (args.self_sha256, args.e_native_receipt_sha256, args.e_swift_receipt_sha256,
                  args.embedded_extension_plan_sha256, args.e_native_terminal_sha256,
                  args.e_native_job_sha256, args.plain_cache_origin_sha256,
                  args.e_swift_terminal_sha256, args.e_swift_job_sha256,
                  args.failed_native10_lower_receipt_sha256, args.failed_native10_lower_manifest_sha256):
        require(re.fullmatch(r'[0-9a-f]{64}', value), 'exact caller-supplied SHA256 required')
    for value, maximum in ((args.e_native_receipt_bytes, 8*MIB),
                           (args.e_native_terminal_bytes, 65536), (args.e_native_job_bytes, 262144),
                           (args.plain_cache_origin_bytes, 32768), (args.e_swift_receipt_bytes, 8*MIB),
                           (args.e_swift_terminal_bytes, 65536), (args.e_swift_job_bytes, 262144),
                           (args.failed_native10_lower_receipt_bytes, 32768),
                           (args.failed_native10_lower_manifest_bytes, 4*MIB)):
        require(type(value) is int and 0 < value <= maximum, 'bounded exact original artifact size')
    for job_id in (args.e_native_job_id, args.e_swift_job_id):
        require(type(job_id) is str and re.fullmatch(r'[A-Za-z0-9_-]{1,128}', job_id),
                'independently supplied actual original job identifier')
    require(os.geteuid() == 0 and os.uname().nodename == 'torah-social', 'authorized Oracle host')
    require(HERE == PREPARATION and OUTPUT.parent == PARENT and OUTPUT.name == 'native-rendition16-attempt1',
            'fixed exclusive preparation and existing fresh-fixture namespace')
    physical(PREPARATION, True)
    physical(DONOR, True)
    physical(PARENT, True)
    own = Path(__file__).absolute()
    own_raw = frozen(own)
    require(own.name == 'qualify_rendition16_native11.py' and
            identity(own_raw)['sha256'] == args.self_sha256, 'actual additive controller before any mutation')
    output = OUTPUT
    began, final_deadline, last_census = time.monotonic(), None, 0.0
    owned_output, serial, cache_before, cache_anchor = False, 0, None, None
    base_before = source_before = None
    qualified_control_metadata = {}
    source, temporary, fixtures = output/'source', output/'temporary', output/'fixtures'
    admitted = {str(own): {'identity': identity(own_raw), 'maximum': 4*MIB,
                           'mode': stat.S_IMODE(physical(own).st_mode)}}
    result = {
        'protocol': 'pinkha-c-native-rendition16-qualification-v1', 'status': 'RUNNING',
        'controller': identity(own_raw), 'processes': [], 'errors': [], 'completionErrors': [], 'mutations': [],
        'retainedC13Runtime18TestMethodsReexecuted': 0, 'retainedPrivateAccountInputs': 0, 'privateRecordExports': 0,
        'C313SourceWrites': 0, 'C3CacheWrites': 0, 'nativeCLIAccountProcesses': 0, 'nativeProductBuilds': 0,
        'newRequiredEvents': {'parents': 16, 'children': 101, 'runPassEvents': 117},
        'native64MethodsExecuted': 0, 'acceptedQueueMethodsReexecuted': 0,
        'freshHTTPProofScope': 'IN_PROCESS_ORIGINAL_HANDLERS_WITH_FRESH_SDK_UNDER_OS_NETWORK_DENIAL',
        'liveCLIHTTPProof': 'NOT_RUN_BY_THIS_CONTROLLER',
        'realNativePeerScope': 'TWO_DISPOSABLE_SDK_DEVICE_STORES_UNDER_SEPARATE_LOOPBACK_NAMESPACE',
        'ImageTypeOrRenditionRendererAccepted': False, 'AppleAcceptance': False,
        'cloudQuotaActivationOrAccessCodeCalls': 0, 'newCloudUploads': 0,
        'RootCacheReleaseAcknowledgedByCaller': args.root_cache_release_confirmed,
        'archivedNGoCacheUsedOrRestored': False, 'rootOwnershipGrantIsNotInferredFromReceiptStatus': True,
        'resourcePolicy': {'rootFloorBytes': ROOT_FLOOR, 'developmentFloorBytes': DEV_FLOOR,
            'rootAdmissionReserveBytes': 32*MIB, 'developmentAdmissionReserveBytes': OUTPUT_CAP+CACHE_CAP,
            'ownedOutputCapBytes': OUTPUT_CAP, 'observedSharedCacheGrowthCapBytes': CACHE_CAP,
            'controlledOutputsOnDevelopmentOnly': True, 'globalRootWritesMeasured': False,
            'allocationIsEstimateNotMeasuredNewPeak': True, 'controllerSeconds': MAIN_SECONDS,
            'finalVerificationSeconds': FINAL_SECONDS, 'requiredOuterSeconds': 1050,
            'goWorkers': 2, 'goMemoryLimit': '1GiB', 'memoryAdmissionBytes': 3*GIB,
            'allocationCensusMinimumIntervalSeconds': 1,
            'estimateBasis': 'Unchanged original N64 donor numeric limits. New C16 source/test/product peak is unmeasured; original floors, caps and deadlines stop the run without a cache-hit or capacity assumption.'}}

    def save_json(path, value):
        nonlocal serial
        require(owned_output and path.is_relative_to(output), 'owned evidence only')
        raw = (json.dumps(value, sort_keys=True, indent=2)+'\n').encode()
        require(len(raw) <= 8*MIB, 'bounded receipt content')
        serial += 1
        stage = path.with_name(path.name+'.pending-'+str(serial))
        exclusive(stage, raw)
        os.replace(stage, path)
        sync_directory(path.parent)

    def save():
        require(owned_output, 'never write an unowned output')
        result['seconds'] = time.monotonic()-began
        save_json(output/'result.json', result)

    def checkpoint(admission=False):
        require(time.monotonic() < (final_deadline if final_deadline is not None else began+MAIN_SECONDS),
                'finite qualification/final audit')
        if owned_output:
            require(not (output/'abort').exists(), 'owned abort requested')
        free = {'root': shutil.disk_usage('/').free, 'development': shutil.disk_usage('/mnt/development').free}
        for name, floor, reserve in [('root', ROOT_FLOOR, 32*MIB),
                                     ('development', DEV_FLOOR, OUTPUT_CAP+CACHE_CAP)]:
            result.setdefault('minimumFreeBytes', {})[name] = min(
                free[name], result.get('minimumFreeBytes', {}).get(name, free[name]))
            require(free[name] >= floor+(reserve if admission else 0), name+' unchanged reserve/floor')
        return free

    def cache_identity():
        info = physical(CACHE, True)
        return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid)

    def guard(admission=False, force=False):
        nonlocal last_census
        free = checkpoint(admission)
        if force or admission or time.monotonic()-last_census >= 1:
            used = allocation(output, mutable=True) if owned_output else 0
            result['peakOwnedOutputBytes'] = max(used, result.get('peakOwnedOutputBytes', 0))
            require(used <= OUTPUT_CAP, 'all owned source/test/fixture/temp/product/evidence allocation')
            if cache_before is not None:
                require(cache_identity() == cache_anchor, 'same admitted physical E cache root, no alias substitution')
                now_allocated = allocation(CACHE, mutable=True)
                growth = max(0, now_allocated-cache_before)
                result['cacheAllocationObservedAfter'] = now_allocated
                result['peakObservedCacheGrowthBytes'] = max(growth, result.get('peakObservedCacheGrowthBytes', 0))
                require(growth <= CACHE_CAP, 'measured shared-cache growth cap')
            last_census = time.monotonic()
        checkpoint()
        return free

    def observe():
        try:
            guard()
            return None
        except BaseException as error:
            return type(error).__name__+': '+str(error)

    def pin(path, sha, maximum=4*MIB, mode=None):
        checkpoint()
        raw = frozen(path, maximum)
        require(identity(raw)['sha256'] == sha, 'exact frozen public input/product hash')
        admitted[str(path)] = {'identity': identity(raw), 'maximum': maximum,
                               'mode': stat.S_IMODE(physical(path).st_mode)}
        if mode is not None:
            require(admitted[str(path)]['mode'] == mode, 'pinned original input/executable mode')
        return raw

    def mkdir_owned(directory):
        require(owned_output and directory.is_relative_to(output), 'directory belongs to this output')
        current = output
        for part in directory.relative_to(output).parts:
            current = current/part
            if not os.path.lexists(current):
                current.mkdir(mode=0o700)
                os.chmod(current, 0o700)
                sync_directory(current)
                sync_directory(current.parent)
            info = physical(current, True)
            require(stat.S_IMODE(info.st_mode) == 0o700 and info.st_uid == os.geteuid(),
                    'owned directory physical and strict0700')

    def command(label, argv, cwd, environment, seconds):
        guard(force=True)
        remaining = began+MAIN_SECONDS-time.monotonic()
        require(remaining > 0, 'positive finite command budget')
        def persist(path, value):
            require(path.parent == output/label and path.name in ('started.json', 'result.json'),
                    'owned command journal')
            save_json(path, value)
            save()
        log, row = owned.run(output/label, argv, cwd, environment, min(seconds, remaining), observe, persist,
            lambda path: identity(frozen(path, LOG_CAP))['sha256'], result['processes'])
        require(normal(row), 'normal exit and latched positive owned-group absence')
        guard(force=True)
        save()
        return log, row

    def validate_inputs():
        require(not qualified_control_metadata or
                (len(qualified_control_metadata) == 108 and set(qualified_control_metadata).issubset(admitted)),
                'complete retained qualified-control membership before final audit')
        for name, wanted in admitted.items():
            checkpoint()
            member = Path(name)
            require(identity(frozen(member, wanted['maximum'])) == wanted['identity'], 'admitted bytes changed')
            require(stat.S_IMODE(physical(member).st_mode) == wanted['mode'], 'admitted original mode changed')
            if name in qualified_control_metadata:
                require(qualified_metadata(physical(member)) == qualified_control_metadata[name],
                        'all eleven original qualified-control metadata fields unchanged')
        result['qualifiedOriginalControlsWholeBytesAndMetadataUnchanged'] = len(qualified_control_metadata) == 108
        return True

    def fixture_directories():
        # Tests alone own and read their fresh TempDir contents. The controller
        # observes bounded directory metadata and never opens fixture payloads.
        physical(fixtures, True)
        fd = os.open(fixtures, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC)
        try:
            with os.scandir(fd) as rows:
                names = []
                for row in rows:
                    checkpoint()
                    require(len(names) < 64, 'finite immediate disposable test fixture directories')
                    names.append(row.name)
                names.sort()
        finally:
            os.close(fd)
        require(len(names) <= 64, 'finite immediate disposable test fixture directories')
        for name in names:
            info = physical(fixtures/name, True)
            require(stat.S_IMODE(info.st_mode) == 0o700 and info.st_uid == os.geteuid(),
                    'fresh owned private test directory; controller does not read payloads')
        return names


    def terminal_resources(reserve_bytes=0):
        # This is a fresh observation, not a filesystem quota or atomic host-space lease.
        # It deliberately leaves the receipt object unchanged after it is encoded.
        require(owned_output and type(reserve_bytes) is int and 0 <= reserve_bytes <= OUTPUT_CAP,
                'owned bounded terminal reservation')
        require(time.monotonic() < (final_deadline if final_deadline is not None else began+MAIN_SECONDS),
                'finite terminal persistence')
        require(not (output/'abort').exists(), 'owned abort requested')
        output_info = physical(output, True)
        require(output_info.st_uid == os.geteuid() and stat.S_IMODE(output_info.st_mode) == 0o700,
                'same private owned terminal namespace')
        used = allocation(output, mutable=True)
        require(used+reserve_bytes <= OUTPUT_CAP, 'terminal staging and replacement fit output cap')
        resources = {'ownedOutputBytes': used, 'reservedAdditionalBytes': reserve_bytes,
                     'ownedOutputCapBytes': OUTPUT_CAP}
        if cache_before is not None:
            require(cache_identity() == cache_anchor, 'same released cache during terminal persistence')
            now_allocated = allocation(CACHE, mutable=True)
            growth = max(0, now_allocated-cache_before)
            require(growth <= CACHE_CAP, 'terminal shared-cache growth cap')
            resources.update(cacheAllocationBytes=now_allocated, cacheGrowthBytes=growth,
                             cacheGrowthCapBytes=CACHE_CAP)
        free = {'root': shutil.disk_usage('/').free,
                'development': shutil.disk_usage('/mnt/development').free}
        require(free['root'] >= ROOT_FLOOR and free['development'] >= DEV_FLOOR+reserve_bytes,
                'terminal unchanged root/development floors with receipt reservation')
        require(time.monotonic() < (final_deadline if final_deadline is not None else began+MAIN_SECONDS),
                'finite terminal resource observation')
        require(not (output/'abort').exists(), 'owned abort requested')
        resources['freeBytes'] = free
        return resources

    def persist_terminal(value):
        nonlocal serial
        require(owned_output, 'terminal persistence never writes unowned output')
        raw = (json.dumps(value, sort_keys=True, indent=2)+'\n').encode()
        require(len(raw) <= 8*MIB, 'bounded terminal receipt content')
        geometry = os.statvfs(output)
        block = max(512, geometry.f_bsize, geometry.f_frsize)
        require(type(block) is int and block > 0, 'actual output filesystem allocation unit')
        rounded = ((len(raw)+block-1)//block)*block
        # Existing receipt blocks are already counted. This extra conservative
        # budget covers encoded staging/replacement plus two directory units.
        reserve = 2*rounded+2*block
        before_write = terminal_resources(reserve)
        serial += 1
        path = output/'result.json'
        stage = path.with_name(path.name+'.pending-'+str(serial))
        exclusive(stage, raw)
        os.replace(stage, path)
        sync_directory(output)
        retained = frozen(path, 8*MIB)
        require(retained == raw and json.loads(retained) == value,
                'complete terminal receipt exact readback')
        after_readback = terminal_resources()
        return retained, {'beforeWrite': before_write, 'afterReadback': after_readback,
                          'encodedReceiptBytes': len(raw), 'allocationUnitBytes': block,
                          'reservationIsFilesystemQuota': False,
                          'qualifiedAfterCompleteReadback': True}

    def terminal_failure(error, phase):
        # One small failure-retention attempt under the same budget/deadline.
        # If that cannot fit or persist, stdout is the terminal failure record;
        # any earlier RUNNING/PASS file and partial stage remain unqualified.
        failure = {
            'protocol': 'pinkha-c-native-rendition16-terminal-failure-v1',
            'status': 'FAIL_NATIVE_RENDITION16_QUALIFICATION_PRESERVED',
            'phase': phase, 'controllerSHA256': args.self_sha256,
            'outputOwned': owned_output, 'output': str(output),
            'retainedCandidateReceiptQualified': False,
            'runtimeAcceptance': False,
            'error': {'type': type(error).__name__, 'message': str(error)[:1024]},
            'priorErrors': len(result['errors']),
            'priorCompletionErrors': len(result['completionErrors']),
            'allOwnedGroupsPositivelyAbsent': result.get('allOwnedGroupsPositivelyAbsent', False),
            'ownedGroupsStarted': result.get('ownedGroupsStarted', 0)}
        require(len(json.dumps(failure, sort_keys=True).encode()) <= 32768,
                'bounded terminal failure summary')
        summary = {'retention': 'STDOUT_TERMINAL_FAILURE', 'result': failure}
        if owned_output:
            try:
                failure_raw, resource_check = persist_terminal(failure)
                summary['failureReceipt'] = {'path': str(output/'result.json'), **identity(failure_raw)}
                summary['failureReceiptResourceCheck'] = resource_check
            except BaseException as secondary:
                summary['failureRetentionError'] = {
                    'type': type(secondary).__name__, 'message': str(secondary)[:1024]}
        require(len(json.dumps(summary, sort_keys=True).encode()) <= 65536,
                'bounded terminal failure output')
        print(json.dumps(summary, sort_keys=True), flush=True)
        return 1

    def policy_input_identity(path):
        info = physical(path)
        return [getattr(info, name) for name in
                ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink',
                 'st_size', 'st_mtime_ns', 'st_ctime_ns')]

    def policy_parent_state():
        # Only this controller's own current namespace/filter metadata is read.
        fd = os.open('/proc/self/status', os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            raw = b''
            while True:
                part = os.read(fd, min(4096, 32769-len(raw)))
                if not part:
                    break
                raw += part
                require(len(raw) <= 32768, 'bounded own process status')
        finally:
            os.close(fd)
        fields = dict(line.split(':', 1) for line in raw.decode('ascii').splitlines() if ':' in line)
        filters = fields['Seccomp_filters'].strip()
        require(re.fullmatch(r'[0-9]{1,6}', filters), 'current inherited filter count')
        namespaces = {}
        for name in run_plan['loopbackReceipt']['namespaceNames']:
            info = os.stat('/proc/self/ns/'+name)
            namespaces[name] = [info.st_dev, info.st_ino]
        output_info = physical(output, True)
        return {'namespaces': namespaces, 'seccompFilters': int(filters),
                'driverIdentity': policy_input_identity(Path(driver)),
                'libraryIdentity': policy_input_identity(SECCOMP),
                'outputIdentity': [getattr(output_info, name) for name in
                    ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid')]}

    def policy_topology(network):
        require(set(network) == {'interfaces', 'flags', 'ipv4RoutesRaw', 'ipv6RoutesRaw',
                                 'ipv6Addresses', 'stableTopology'} and
                network['interfaces'] == [[1, 'lo']] and type(network['flags']) is int and
                network['flags'] & 9 == 9, 'exact only-loopback policy topology shape')
        for key in ('ipv4RoutesRaw', 'ipv6RoutesRaw', 'ipv6Addresses'):
            require(type(network[key]) is str and len(network[key].encode('ascii')) <= 32768,
                    'bounded raw policy route metadata')
        v4, v6 = [], []
        for line in network['ipv4RoutesRaw'].splitlines()[1:]:
            fields = line.split()
            require(len(fields) == 11 and fields[0] == 'lo' and int(fields[2], 16) == 0,
                    'no IPv4 external interface or gateway')
            destination = ipaddress.IPv4Address(int(fields[1], 16).to_bytes(4, 'little'))
            mask = ipaddress.IPv4Address(int(fields[7], 16).to_bytes(4, 'little'))
            route = ipaddress.IPv4Network((str(destination), str(mask)), strict=False)
            require(route.subnet_of(ipaddress.IPv4Network('127.0.0.0/8')),
                    'no routable non-loopback IPv4 prefix')
            v4.append([fields[i] for i in (0, 1, 2, 3, 6, 7, 8, 9, 10)])
        for line in network['ipv6RoutesRaw'].splitlines():
            fields = line.split()
            require(len(fields) == 10 and fields[9] == 'lo' and
                    int(fields[2], 16) == int(fields[3], 16) == int(fields[4], 16) == 0,
                    'no IPv6 external interface, source route or gateway')
            destination, prefix, flags = int(fields[0], 16), int(fields[1], 16), int(fields[8], 16)
            require((destination == 1 and prefix == 128) or
                    (destination == 0 and prefix == 0 and flags & 0x200),
                    'only IPv6 loopback or kernel unreachable sentinel')
            v6.append([fields[i] for i in (0, 1, 2, 3, 4, 5, 8, 9)])
        addresses = network['ipv6Addresses'].splitlines()
        for line in addresses:
            fields = line.split()
            require(len(fields) == 6 and int(fields[0], 16) == 1 and
                    int(fields[2], 16) == 128 and fields[5] == 'lo',
                    'only the loopback IPv6 address')
        stable = {'ipv4': sorted(v4), 'ipv6': sorted(v6), 'ipv6Addresses': sorted(addresses)}
        require(network['stableTopology'] == stable, 'exact raw-to-stable topology derivation')
        return stable

    def qualify_loopback(row, caller, native_argv, native_environment):
        # A policy receipt is pre-exec evidence only. The f9 command must already
        # have exited normally with its whole owned group positively absent.
        require(normal(row), 'normal actual native command precedes policy/result admission')
        expected = run_plan['loopbackReceipt']
        receipt_path = output/expected['filename']
        info = physical(receipt_path)
        require(info.st_uid == os.geteuid() and info.st_nlink == 1 and
                stat.S_IMODE(info.st_mode) == 0o600, 'owned immutable policy receipt file')
        raw = frozen(receipt_path, expected['maximumBytes'])
        def closed_object(pairs):
            value = {}
            for key, item in pairs:
                require(key not in value, 'duplicate policy JSON member')
                value[key] = item
            return value
        observed = json.loads(raw, object_pairs_hook=closed_object)
        require(observed['schema'] == expected['schema'] and
                observed['status'] == expected['status'] and
                type(observed['execCountAtReceipt']) is int and observed['execCountAtReceipt'] == 0 and
                type(observed['pid']) is int and observed['pid'] == observed['pgid'] ==
                    observed['sid'] == row['pid'] == row['pgid'],
                'same f9 child identity and pre-exec-only policy receipt')
        required_driver = {key: known_go['driver'][key] for key in ('path', 'bytes', 'sha256')}
        driver_row = observed['driverFromRequiredParentPin']
        require({key: driver_row[key] for key in required_driver} == required_driver and
                driver_row['identity'] == caller['driverIdentity'] ==
                    policy_input_identity(Path(driver)) and
                observed['argv'] == native_argv and native_argv[0] == required_driver['path'],
                'parent Runtime18 driver, fresh descriptor and actual argv agree')
        library = observed['policyLibrary']
        require(library['path'] == str(SECCOMP) and library['sha256'] == SECCOMP_SHA and
                library['bytes'] == physical(SECCOMP).st_size and
                library['identity'] == caller['libraryIdentity'] == policy_input_identity(SECCOMP),
                'same exact already-pinned policy library')
        require(observed['receiptParentIdentity'] == caller['outputIdentity'] and
                caller['outputIdentity'] == [getattr(physical(output, True), name) for name in
                    ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid')],
                'retained receipt belongs to this unchanged owned output')
        namespaces, before, after = expected['namespaceNames'], observed['beforeNamespaces'], observed['afterNamespaces']
        require(set(before) == set(after) == set(namespaces) and before == caller['namespaces'] and
                all(type(ids) is list and len(ids) == 2 and all(type(item) is int for item in ids)
                    for ids in list(before.values())+list(after.values())) and
                before['net'] != after['net'] and
                all(before[name] == after[name] for name in namespaces if name != 'net') and
                observed['onlyNetworkNamespaceChanged'] is True,
                'only a fresh child network namespace differs from the actual caller')
        restricted = observed['restrictedStatus']
        require(all(type(restricted[name]) is str and
                    re.fullmatch(r'[0-9a-f]{1,16}', restricted[name]) and int(restricted[name], 16) == 0
                    for name in ('CapInh', 'CapPrm', 'CapEff', 'CapBnd', 'CapAmb')) and
                restricted['NoNewPrivs'] == '1' and restricted['Seccomp'] == '2' and
                int(restricted['Seccomp_filters']) == caller['seccompFilters']+1 and
                observed['securebits'] == expected['securebits'] and
                0 < len(observed['capabilityNumbersDropped']) <= 64 and
                observed['capabilityNumbersDropped'] == list(range(len(observed['capabilityNumbersDropped']))),
                'all capabilities absent and exactly one new inherited filter')
        require(observed['syscallRuleCount'] == expected['syscallRuleCount'] and
                observed['syscallRulesSHA256'] == expected['syscallRulesSHA256'] and
                observed['deniedSyscalls'] == expected['deniedSyscalls'] and
                observed['namespaceCloneBitsDenied'] == expected['namespaceCloneBitsDenied'],
                'whole fixed syscall/namespace escape policy')
        positive, negative = observed['positiveLoopbackControls'], observed['negativeControls']
        require(positive == expected['positiveControls'] and
                all(set(item) == {'family', 'tcpRoundTrip', 'udpReceived'} and
                    type(item['family']) is int and item['tcpRoundTrip'] is True and
                    item['udpReceived'] is True for item in positive) and
                negative == expected['negativeControls'] and
                all(set(item) == {'control', 'errno', 'passed'} and
                    type(item['errno']) is int and item['passed'] is True for item in negative),
                'both real loopback positives and all fourteen exact negative controls')
        first, last = observed['networkBeforeControls'], observed['networkAfterControls']
        require(policy_topology(first) == policy_topology(last) and
                first['interfaces'] == last['interfaces'] and first['flags'] == last['flags'],
                'no route/topology change across positive and negative controls')
        fds = observed['inheritedDescriptors']
        require(fds['noInheritedNetworkOrNamespaceDescriptors'] is True and
                fds['observedDescriptorCount'] == fds['closedAboveStderr']+3 and
                3 <= fds['observedDescriptorCount'] <= 64 and
                [item['fd'] for item in fds['remaining']] == [0, 1, 2] and
                fds['remaining'][0]['target'] == '/dev/null' and
                stat.S_ISCHR(fds['remaining'][0]['mode']) and
                all(item['target'] == str(output/'real-native-and-peer'/'original.log') and
                    stat.S_ISREG(item['mode']) for item in fds['remaining'][1:]),
                'exact f9 standard descriptors and no inherited namespace/network handle')
        required_environment = {key: native_environment[key] for key in (
            'GOTOOLCHAIN', 'GOPROXY', 'GOSUMDB', 'GOWORK', 'GOFLAGS', 'GOCACHE', 'GOMODCACHE',
            'TMPDIR', 'GOTMPDIR', 'CGO_ENABLED', 'GOMAXPROCS', 'GOMEMLIMIT', 'PINKHA_FRESH_FILES_FIXTURE_ROOT')}
        require(observed['environment'] == required_environment and
                type(observed['setupSecondsBeforeReceipt']) in (int, float) and
                0 <= observed['setupSecondsBeforeReceipt'] < 10,
                'same closed disposable-fixture environment and finite policy setup')
        pin(receipt_path, identity(raw)['sha256'], expected['maximumBytes'], mode=0o600)
        result['nativeLoopbackPolicy'] = {
            'path': str(receipt_path), **identity(raw),
            'status': 'PRE_EXEC_POLICY_JOINED_AFTER_NORMAL_NATIVE_GROUP',
            'runtimeAcceptanceFromArmedReceiptAlone': False,
            'driver': required_driver, 'argv': native_argv,
            'callerNamespaces': caller['namespaces'], 'callerFilterCount': caller['seccompFilters'],
            'negativeControls': len(negative), 'positiveFamilies': len(positive),
            'syscallRulesSHA256': observed['syscallRulesSHA256'],
            'sameOwnedChildAndCompleteGroupAbsent': True}

    def interrupted(number, _frame):
        raise RuntimeError('C16 qualification interrupted by signal '+str(number))
    for number in (signal.SIGTERM, signal.SIGINT):
        signal.signal(number, interrupted)
    signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGTERM, signal.SIGINT})

    try:
        result['initialFreeBytes'] = guard(admission=True, force=True)
        require(not os.path.lexists(output), 'exclusive new attempt, preserve all previous results')
        os.umask(0o077)
        previous_mask = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGTERM, signal.SIGINT})
        try:
            output.mkdir(mode=0o700)
            owned_output = True
            os.chmod(output, 0o700)
            sync_directory(output)
            sync_directory(PARENT)
            exclusive(output/'result.json', b'{}\n')
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous_mask)
        require(physical(output, True).st_dev == physical(Path('/mnt/development'), True).st_dev and
                stat.S_IMODE(physical(output, True).st_mode) == 0o700, 'new exclusive0700 development output')
        save()
        memory = int(next(line.split()[1] for line in Path('/proc/meminfo').read_text().splitlines()
                          if line.startswith('MemAvailable:')))*1024
        require(memory >= 3*GIB, 'unchanged3GiB memory admission')
        result['memAvailableBefore'] = memory
        run_plan_raw = pin(HERE/'QUALIFICATION_NATIVE11_PLAN.json', PLAN_SHA, 256*1024, mode=0o600)
        run_plan = json.loads(run_plan_raw)
        require(C16_CONTROLS is not None and run_plan == C16_CONTROLS and
                run_plan['protocol'] == 'pinkha-c-native-rendition16-qualified-native11-plan-v3' and
                run_plan['status'] == 'SOURCE_ONLY_NOT_RUN' and
                run_plan['preparation'] == str(HERE) and run_plan['output'] == str(output) and
                run_plan['ownedCommands'] == 7 and run_plan['oneNativeProductBuild'] is True,
                'entire exact separately reviewed C16 execution plan; no grant inferred')
        result['C16QualificationPlan'] = dict(path=str(HERE/'QUALIFICATION_NATIVE11_PLAN.json'), **identity(run_plan_raw))
        preserved_plan_row = run_plan['preservedC16Plan']
        preserved_plan_raw = pin(HERE/preserved_plan_row['file'], preserved_plan_row['sha256'],
                                 preserved_plan_row['bytes'], mode=0o600)
        require(identity(preserved_plan_raw) == {key: preserved_plan_row[key] for key in ('bytes', 'sha256')},
                'entire original C16 plan retained unchanged')
        preserved_plan = json.loads(preserved_plan_raw)
        require(preserved_plan['ECache'] == run_plan['historicalECache'] and
                all(preserved_plan[key] == run_plan[key] for key in
                    ('preparation', 'output', 'donor', 'unionAdmission', 'qualificationCorrection',
                     'selection', 'groups', 'ownedCommands', 'oneNativeProductBuild',
                     'unchangedDonorResources', 'loopbackPolicy', 'publicFixture', 'sourceMaps',
                     'sourceCounts', 'fixturePolicy', 'sourceSelectionScope', 'loopbackDriverBinding',
                     'loopbackReceipt', 'childEnvironmentScope')),
                'original source/maps/16-selection/network/resource boundaries remain exact')
        result['preservedC16QualificationPlan'] = dict(
            path=str(HERE/preserved_plan_row['file']), **identity(preserved_plan_raw))
        owner_plan_raw = pin(DONOR/'QUALIFICATION_PLAN.json', DONOR_PLAN_SHA, 128*1024, mode=0o600)
        owner_plan = json.loads(owner_plan_raw)
        require(owner_plan['protocol'] == 'pinkha-native64-accepted-queue-owner-qualification-plan-v1' and
                owner_plan['status'] == 'SOURCE_ONLY_OWNER_ADOPTED_NOT_RUN' and
                owner_plan['preparation'] == str(DONOR) and
                owner_plan['output'] == '/mnt/development/projects/evidence/pinkha-w1-fresh-files-open-20261127/native64-queue-attempt2' and
                owner_plan['ownedCommands'] == 10 and owner_plan['oneNativeProductBuild'] is True and
                owner_plan['selection']['events'] == 64 and owner_plan['selection']['unchanged'] is True and
                owner_plan['retainedQueue']['actualPasses'] == 10 and
                owner_plan['retainedQueue']['reexecutedMethods'] == 0 and
                owner_plan['retainedQueue']['new64EventCountIncludesQueue'] is False and
                all(owner_plan[key] == value for key, value in OWNER_CONTROLS.items()) and
                owner_plan['resources'] == run_plan['unchangedDonorResources'] and
                owner_plan['ECache'] == run_plan['historicalECache'],
                'exact immutable lifecycle/source/release donor, with its N64 methods unexecuted')
        result['ownerAdoptionPlan'] = dict(path=str(DONOR/'QUALIFICATION_PLAN.json'), **identity(owner_plan_raw))
        n24_row = OWNER_CONTROLS['latestN24']['plan']
        n24_raw = pin(DONOR/n24_row['file'], n24_row['sha256'], n24_row['bytes'], mode=0o600)
        require(identity(n24_raw) == {key: n24_row[key] for key in ('bytes', 'sha256')},
                'entire actual latest N24 plan preserved as the original scoped subplan')
        plan = json.loads(n24_raw)
        require(plan['protocol'] == 'pinkha-native-bound-http-acl24-qualification-plan-v1' and
                plan['status'] == 'SOURCE_ONLY_NOT_RUN' and
                plan['preparation'] == '/mnt/development/projects/evidence/pinkha-n-bound-http-native24-preparation-20261128-attempt2' and
                plan['output'] == '/mnt/development/projects/evidence/pinkha-w1-fresh-files-open-20261127/attempt8' and
                plan['ownedCommands'] == 6 and
                plan['oneNativeProductBuild'] is True and plan['priorMethodsRerun'] == 0 and
                plan['retainedPrivateAccountInputs'] == 0 and plan['exactRunPassEvents'] == 24 and
                plan['newParents'] == 9 and plan['newSubcases'] == 15 and
                plan['retainedUnrunOriginalObligations'] == 17 and plan['addedUnrunACLObligations'] == 7 and
                plan['subcases'] == N24_SUBCASES and set(plan['groups']) == set(N24_GROUPS),
                'closed source-only24-event/six-command plan')
        for label, groups in N24_GROUPS.items():
            require(plan['groups'][label]['packages'] == groups, 'exact package and new method selection')
        require(owner_plan['ECache']['path'] == str(CACHE) and
                owner_plan['ECache']['archivedNCacheUsedOrRestored'] is False and
                owner_plan['ECache']['requiresRootExplicitOwnershipRelease'] is True and
                args.root_cache_release_confirmed is True, 'separate caller-confirmed Root cache ownership grant')
        helper_raw = pin(DONOR/'native24_inputs.py', INPUT_HELPER_SHA)
        require(len(helper_raw) == INPUT_HELPER_BYTES, 'complete exact source/receipt admission helper')
        inputs = types.ModuleType('native24_inputs')
        exec(compile(helper_raw, str(DONOR/'native24_inputs.py'), 'exec'), inputs.__dict__)

        # This admission is deliberately before cache access, source copying,
        # any compiler or any fresh identity. A FAIL receipt never releases it.
        historical_release_row = OWNER_CONTROLS['releaseAdmission']
        historical_release_raw = pin(DONOR/historical_release_row['file'], historical_release_row['sha256'],
                                     historical_release_row['bytes'], mode=0o600)
        require(identity(historical_release_raw) ==
                    {key: historical_release_row[key] for key in ('bytes', 'sha256')},
                'exact prior release helper retained as history, not invoked for current release')
        result['historicalReleaseAdmission'] = dict(
            path=str(DONOR/historical_release_row['file']), **identity(historical_release_raw))
        release_row = run_plan['qualifiedReleaseAdmission']
        release_raw = pin(HERE/release_row['file'], release_row['sha256'], release_row['bytes'], mode=0o600)
        require(identity(release_raw) == {key: release_row[key] for key in ('bytes', 'sha256')} and
                hashlib.sha1(b'blob '+str(len(release_raw)).encode('ascii')+b'\0'+release_raw).hexdigest() ==
                    release_row['gitBlob'],
                'whole shared Native11/Swift4 original-job release helper')
        release = types.ModuleType('native11_swift4_release')
        release.__file__ = str(HERE/release_row['file'])
        exec(compile(release_raw, release.__file__, 'exec', dont_inherit=True), release.__dict__)
        require(release.EXPECTED == run_plan['ECache'] and
                run_plan['qualifiedReleasePolicy']['readonlyControlMetadataCount'] == 108 and
                run_plan['ECache']['path'] == str(CACHE) and
                run_plan['ECache']['physicalOwner'] == owner_plan['ECache']['physicalOwner'] and
                run_plan['ECache']['archivedNCacheUsedOrRestored'] is False and
                run_plan['ECache']['requiresRootExplicitOwnershipRelease'] is True,
                'exact current policy retains the original physical cache and separate Root grant')
        current_policy = run_plan['ECache']
        qualified_inputs = {
            'native': {
                'primary': {'path': current_policy['nativeReceiptPath'],
                    'bytes': args.e_native_receipt_bytes, 'sha256': args.e_native_receipt_sha256},
                'terminal': {'path': current_policy['nativeTerminalPath'],
                    'bytes': args.e_native_terminal_bytes, 'sha256': args.e_native_terminal_sha256},
                'originalJob': {'path': current_policy['nativeOriginalJobPath'],
                    'bytes': args.e_native_job_bytes, 'sha256': args.e_native_job_sha256},
                'origin': {'path': current_policy['plainCacheOriginPath'],
                    'bytes': args.plain_cache_origin_bytes, 'sha256': args.plain_cache_origin_sha256},
                'failedLowerReceipt': {'path': current_policy['nativeFailedLowerReceiptPath'],
                    'bytes': args.failed_native10_lower_receipt_bytes,
                    'sha256': args.failed_native10_lower_receipt_sha256},
                'failedLowerManifest': {'path': current_policy['nativeFailedLowerManifestPath'],
                    'bytes': args.failed_native10_lower_manifest_bytes,
                    'sha256': args.failed_native10_lower_manifest_sha256},
                'expectedJob': {'id': args.e_native_job_id, 'timeoutSeconds': 3160,
                    'dispatcherSource': current_policy['nativeDispatcherSource'],
                    'sourceControls': {'main': current_policy['nativeSource'],
                                       'originLibrary': current_policy['nativeOriginLibrarySource'],
                                       'failedLowerLibrary': current_policy['nativeFailedLowerLibrarySource']}}},
            'swift': {
                'primary': {'path': current_policy['swiftReceiptPath'],
                    'bytes': args.e_swift_receipt_bytes, 'sha256': args.e_swift_receipt_sha256},
                'terminal': {'path': current_policy['swiftTerminalPath'],
                    'bytes': args.e_swift_terminal_bytes, 'sha256': args.e_swift_terminal_sha256},
                'originalJob': {'path': current_policy['swiftOriginalJobPath'],
                    'bytes': args.e_swift_job_bytes, 'sha256': args.e_swift_job_sha256},
                'expectedJob': {'id': args.e_swift_job_id, 'timeoutSeconds': 1350,
                               'controllerSource': current_policy['swiftSource']}}}
        def readonly_checkpoint():
            checkpoint()
        qualified_control_metadata = release.admit(
            current_policy, args.e_native_receipt_sha256, args.e_swift_receipt_sha256,
            args.root_cache_release_confirmed, pin, require, normal, identity, result,
            qualified_inputs=qualified_inputs, checkpoint=readonly_checkpoint)
        require(type(qualified_control_metadata) is dict and len(qualified_control_metadata) == 108 and
                set(qualified_control_metadata).issubset(admitted),
                'all104 native and4 Swift qualified controls retained for final immutable audit')
        for name, wanted_metadata in qualified_control_metadata.items():
            checkpoint()
            require(qualified_metadata(physical(Path(name))) == wanted_metadata,
                    'each qualified original control begins with its exact eleven-field metadata')
        result['qualifiedOriginalControlCount'] = len(qualified_control_metadata)
        result['qualifiedReleaseAdmission'] = dict(
            path=str(HERE/release_row['file']), **identity(release_raw))
        released = physical(CACHE, True)
        cache_anchor = cache_identity()
        require(list(cache_anchor) == owner_plan['ECache']['physicalOwner'],
                'fresh N cache baseline matches the exact qualified E T2 owner')
        cache_before = allocation(CACHE, mutable=True)
        result['cacheAllocationBefore'] = cache_before
        result['cachePhysicalMetadataBefore'] = {
            name: getattr(released, name) for name in ('st_dev', 'st_ino', 'st_mode', 'st_nlink',
                'st_uid', 'st_gid', 'st_size', 'st_blocks', 'st_atime_ns', 'st_mtime_ns', 'st_ctime_ns')}
        result['cacheRootStableIdentity'] = list(cache_anchor)
        result['cacheBaselineProvenance'] = 'NEW_N_OBSERVATION_AFTER_ACTUAL_E_NATIVE_SWIFT_AND_ROOT_RELEASE'
        guard(admission=True, force=True)

        admitted_source = inputs.admit_sources(plan, pin, require, normal, identity,
                                                source_inventory, checkpoint, parse_events, result)
        extension_root = DONOR/'embedded-boot-lifecycle'
        proposal = OWNER_CONTROLS['preservedEProposal']
        require(args.embedded_extension_plan_sha256 == proposal['plan']['sha256'],
                'caller names the exact preserved64 extension plan')
        extension_plan_raw = pin(extension_root/'EXTENSION_PLAN.json',
                                 args.embedded_extension_plan_sha256, 128*1024, mode=0o600)
        extension_plan = json.loads(extension_plan_raw)
        require(identity(extension_plan_raw) == {key: proposal['plan'][key] for key in ('bytes', 'sha256')} and
                extension_plan['protocol'] == 'pinkha-embedded-boot-lifecycle-broker-extension-plan-v1' and
                extension_plan['status'] == 'SOURCE_ONLY_REQUIRES_N_OWNER_ADOPTION_AND_REVIEW' and
                extension_plan['module'] == {'file': 'embedded_boot_lifecycle_broker.py', 'bytes': 59090,
                    'sha256': 'fa34191fa1dccfdeea8e6cd3b81370dd994c37d57ff84b79cc4f71aff323a3e7', 'mode': 0o600} and
                extension_plan['scope']['extensionEvents'] == 33 and
                extension_plan['scope']['brokerEvents'] == 7 and extension_plan['scope']['combinedEvents'] == 64 and
                extension_plan['scope']['combinedOwnedCommands'] == 10,
                'preserved exact64 proposal remains historical source evidence')
        for retained in (OWNER_CONTROLS['latestN24']['controller'], OWNER_CONTROLS['latestN24']['pureSchemaPass'],
                         OWNER_CONTROLS['latestN24']['priorSchemaFailure'], proposal['module']):
            retained_raw = pin(DONOR/retained['file'], retained['sha256'], retained['bytes'], mode=0o600)
            require(identity(retained_raw) == {key: retained[key] for key in ('bytes', 'sha256')},
                    'whole current predecessor and preserved source-only history')
        selected_row = OWNER_CONTROLS['selectedModule']
        extension_raw = pin(DONOR/selected_row['file'], selected_row['sha256'], selected_row['bytes'], mode=0o600)
        require(identity(extension_raw) == {key: selected_row[key] for key in ('bytes', 'sha256')},
                'complete exact N-adopted import-only64 source module')
        extension = types.ModuleType('native64_selected')
        exec(compile(extension_raw, str(DONOR/selected_row['file']), 'exec'), extension.__dict__)
        admitted_source = extension.admit_composition(admitted_source, extension_root, pin, identity, result)
        queue_row = OWNER_CONTROLS['queueAdmission']
        queue_raw = pin(DONOR/queue_row['file'], queue_row['sha256'], queue_row['bytes'], mode=0o600)
        require(identity(queue_raw) == {key: queue_row[key] for key in ('bytes', 'sha256')},
                'complete exact retained-queue proof and two-action composition module')
        queue_inputs = types.ModuleType('accepted_queue_inputs')
        exec(compile(queue_raw, str(DONOR/queue_row['file']), 'exec'), queue_inputs.__dict__)
        admitted_source = queue_inputs.admit_composition(admitted_source, DONOR/'queue', pin, identity, result)
        result['embeddedExtensionPlan'] = dict(path=str(extension_root/'EXTENSION_PLAN.json'),
                                               **identity(extension_plan_raw))
        result['embeddedExtensionModule'] = dict(path=str(DONOR/selected_row['file']), **identity(extension_raw))
        result['queueAdmissionModule'] = dict(path=str(DONOR/queue_row['file']), **identity(queue_raw))
        result['latestN24SourceAdmissionPreserved'] = True
        for key, module_name, asset_directory in (
                ('unionAdmission', 'native_rendition_union_inputs', 'union'),
                ('qualificationCorrection', 'native_rendition16_qualification', '.')):
            row = run_plan[key]
            module_raw = pin(HERE/row['file'], row['sha256'], row['bytes'], mode=0o600)
            require(identity(module_raw) == {name: row[name] for name in ('bytes', 'sha256')},
                    'exact reviewed pure composition/admission module')
            module = types.ModuleType(module_name)
            exec(compile(module_raw, str(HERE/row['file']), 'exec'), module.__dict__)
            admit = module.admit_composition if key == 'unionAdmission' else module.admit
            admitted_source = admit(admitted_source, HERE/asset_directory, pin, identity, result)
            result[key+'Module'] = dict(path=str(HERE/row['file']), **identity(module_raw))
        selected = admitted_source['renditionSelection']
        require(selected['parents'] == 16 and selected['children'] == 101 and
                selected['runPassEvents'] == 117 and
                {g['kind']: {g['packageImport']: g['selectedTopLevelMethods']}
                    for g in selected['groups']} == GROUPS and selected['subcases'] == SUBCASES,
                'four exact new C packages and all117 disjoint parent/child events')
        prior = admitted_source['prior']
        base_before = admitted_source['baseBefore']
        base_metadata = admitted_source['baseModule']
        manifest = admitted_source['manifest']
        candidate = admitted_source['candidate']
        production = admitted_source['production']
        overlay = admitted_source['overlay']
        expected, expected_modes = candidate['files'], candidate['modes']
        mkdir_owned(source)
        result['mutations'].append({'operation': 'compose-new-1670-public-source-with-qualified-ledger-close-correction', 'state': 'dispatching'})
        save()
        for name, wanted in sorted(expected.items()):
            checkpoint()
            raw = overlay[name] if name in overlay else frozen(BASE/relative(name), 32*MIB)
            require(identity(raw) == wanted, 'complete current qualification source bytes')
            destination = source/relative(name)
            mkdir_owned(destination.parent)
            exclusive(destination, raw, expected_modes[name])
        source_before = source_inventory(source, checkpoint)
        require(source_before == candidate, 'complete isolated1670 source bytes/modes readback')
        save_json(output/'compiled-source-inputs.json', source_before)
        fixture_row = run_plan['publicFixture']
        require(fixture_row['sourcePath'] == 'internal/pinkha/migrationnative/testdata/local.yml' and
                fixture_row['runtimePath'] == 'staging.yml' and
                fixture_row['bytes'] == 1137 and
                fixture_row['sha256'] == 'a3fe3c21144c2c82afa03b58014752c6bca6e5a9f3e69a1bc1b2b38415434756' and
                'staging.yml' not in candidate['files'],
                'one explicit original public runtime configuration, never a retained account/network')
        fixture_raw = frozen(source/fixture_row['sourcePath'], fixture_row['bytes'])
        require(identity(fixture_raw) == {key: fixture_row[key] for key in ('bytes', 'sha256')},
                'exact unchanged original public local nodeconf')
        exclusive(source/'staging.yml', fixture_raw, 0o600)
        source_before = {'files': dict(candidate['files']), 'modes': dict(candidate['modes'])}
        source_before['files']['staging.yml'] = identity(fixture_raw)
        source_before['modes']['staging.yml'] = 0o600
        require(source_inventory(source, checkpoint) == source_before and
                len(source_before['files']) == 1671, 'all1670 source inputs plus one explicit runtime file')
        save_json(output/'physical-runtime-source-inputs.json', source_before)
        result['publicRuntimeConfiguration'] = dict(path=str(source/'staging.yml'),
            sourcePath=fixture_row['sourcePath'], **identity(fixture_raw))
        result['physicalRuntimeSourceFiles'] = 1671
        result['runtimeConfigurationFiles'] = 1
        save_json(output/'production-source-map.json', production)
        save_json(output/'sdk-production-source-map.json', {
            'files': {n[len(SDK_PREFIX):]: r for n, r in production['files'].items() if n.startswith(SDK_PREFIX)},
            'modes': {n[len(SDK_PREFIX):]: r for n, r in production['modes'].items() if n.startswith(SDK_PREFIX)}})
        save_json(output/'source-manifest.json', manifest)
        result['compiledSourceInputSHA256'] = identity(frozen(output/'compiled-source-inputs.json'))['sha256']
        result['sourceManifestSHA256'] = identity(frozen(output/'source-manifest.json'))['sha256']
        result['physicalRuntimeSourceMapSHA256'] = identity(frozen(output/'physical-runtime-source-inputs.json'))['sha256']
        result['productionSourceMapSHA256'] = identity(frozen(output/'production-source-map.json'))['sha256']
        result['sdkProductionSourceMapSHA256'] = identity(frozen(output/'sdk-production-source-map.json'))['sha256']
        for filename in ('compiled-source-inputs.json', 'physical-runtime-source-inputs.json',
                         'source-manifest.json', 'production-source-map.json', 'sdk-production-source-map.json'):
            raw = frozen(output/filename)
            pin(output/filename, identity(raw)['sha256'])
        result['formattedSourceManifestSHA256'] = plan['formatted']['manifest']['sha256']
        result['sourceRoot'] = str(source)
        result['sourceFiles'], result['sdkSourceFiles'] = 1670, 766
        result['productionFiles'], result['sdkProductionFiles'] = 1656, 761
        result['sourceComposition'] = {'base': 1638, 'publishedUnionProduction': 1656,
            'publishedUnionQualification': 1670, 'sdkProduction': 761, 'sdkQualification': 766,
            'qualificationOnlyCorrectedPaths': 1, 'runtimePublicConfigurationFiles': 1,
            'native64MethodsExecuted': 0, 'retainedQueueMethodsReexecuted': 0,
            'oldC13OrRuntime18MethodsReexecuted': 0}
        original_n24_manifest = admitted_source['originalN24Manifest']
        result['wireContract'] = original_n24_manifest['wire']
        result['localBuiltin'] = original_n24_manifest['localBuiltin']
        result['typedACLConsumedRecordContract'] = original_n24_manifest['aclConsumedRecordContract']
        result['mutations'][-1]['state'] = 'completed'

        helper = pin(OWNED, OWNED_SHA)
        require(len(helper) == plan['ownershipHelper']['bytes'] and
                plan['ownershipHelper']['path'] == str(OWNED), 'same actual-qualified process owner')
        lifecycle = json.loads(pin(OWNED_PROOF, OWNED_PROOF_SHA))
        require(lifecycle['status'] == 'PASS_FIVE_ACTUAL_OWNED_PROCESS_LIFECYCLE_CONTROLS' and
                lifecycle['helperSHA256'] == OWNED_SHA and len(lifecycle['methods']) == 5 and
                all(row['status'] == 'PASS' for row in lifecycle['methods']) and
                lifecycle['allOwnedGroupsPositivelyAbsent'] is True, 'actual unchanged owner-helper lifecycle proof')
        owned = types.ModuleType('native24_owned_commands')
        exec(compile(helper, str(OWNED), 'exec'), owned.__dict__)
        pin(OFFLINE, OFFLINE_SHA, 65536)
        pin(SECCOMP, SECCOMP_SHA)
        policy = json.loads(pin(OFFLINE_PROOF, OFFLINE_PROOF_SHA))
        require(policy['offlinePolicy']['helperSHA256'] == OFFLINE_SHA and
                policy['offlinePolicy']['baselineTCPReachable'] is True and
                policy['offlinePolicy']['baselineUDPReceived'] is True and
                policy['offlinePolicy']['controls']['librarySHA256'] == SECCOMP_SHA and
                policy['offlinePolicy']['controls']['tcpErrno'] == policy['offlinePolicy']['controls']['udpErrno'] == 1 and
                all(policy['offlinePolicy']['controls'][name] is True for name in
                    ('tcpDenied', 'udpDenied', 'noNewPrivileges', 'seccompFilterActive')),
                'actual original OS-denial positive baselines and control schema')
        for directory in (temporary, fixtures):
            mkdir_owned(directory)
        require(stat.S_IMODE(physical(fixtures, True).st_mode) == 0o700,
                'unchanged private fresh-fixture root guard')
        environment = {key: value for key, value in os.environ.items()
                       if not key.startswith(('GO', 'CGO_', 'ANY_', 'PINKHA_', 'PYTHON', 'LD_', 'DYLD_'))
                       and not key.lower().endswith('_proxy')}
        environment.update(GOTOOLCHAIN='local', GOMAXPROCS='2', GOMEMLIMIT='1GiB', GOCACHE=str(CACHE),
            GOMODCACHE='/root/go/pkg/mod', GOTMPDIR=str(temporary), TMPDIR=str(fixtures), CGO_ENABLED='1',
            GOWORK='off', GOFLAGS='-mod=readonly', GOPROXY='off', GOSUMDB='off', PYTHONDONTWRITEBYTECODE='1',
            PINKHA_FRESH_FILES_FIXTURE_ROOT=str(fixtures))
        known_go = prior['goToolchain']
        for tool in [known_go['driver'], *known_go['tools'].values()]:
            require(identity(pin(Path(tool['path']), tool['sha256'], 128*MIB)) ==
                    {key: tool[key] for key in ('bytes', 'sha256')}, 'exact Go driver/compiler/linker')
        native_tools = prior['currentNativeCompilerObservation']
        require(set(native_tools['explicitEnvironment']) == {'CC', 'CXX', 'AR'} and
                set(native_tools['tools']) == {'CC', 'CXX', 'AR'}, 'actual Runtime18 native compiler observation')
        for name, tool in native_tools['tools'].items():
            require(native_tools['explicitEnvironment'][name] == tool['path'], 'physical pinned native compiler')
            require(identity(pin(Path(tool['path']), tool['sha256'], 8*MIB, tool['mode'])) ==
                    {key: tool[key] for key in ('bytes', 'sha256')}, 'exact native compiler binary and mode')
        environment.update(native_tools['explicitEnvironment'])
        environment['PATH'] = native_tools['PATH']
        python = Path(sys.executable).resolve(strict=True)
        python_raw = frozen(python, 32*MIB)
        pin(python, identity(python_raw)['sha256'], 32*MIB, stat.S_IMODE(physical(python).st_mode))
        result['OSExecPython'] = {'path': str(python), **identity(python_raw)}
        result['OSPolicy'] = {'helperSHA256': OFFLINE_SHA, 'librarySHA256': SECCOMP_SHA,
            'actualOriginalControlReceiptSHA256': OFFLINE_PROOF_SHA,
            'appliedBeforeEveryNonPeerGroup': True, 'realNativeGroupPolicy': 'SEPARATE_REVIEWED_LOOPBACK_ONLY_NAMESPACE',
            'allTestGroupsRequirePolicyAdmission': True}
        driver = known_go['driver']['path']
        fields = ['GOVERSION', 'GOROOT', 'GOTOOLDIR', 'GOHOSTOS', 'GOHOSTARCH', 'GOOS', 'GOARCH',
                  'CGO_ENABLED', 'GOMODCACHE', 'GOCACHE', 'CC', 'CXX', 'AR']
        metadata_log, _ = command('toolchain', [driver, 'env', '-json', *fields], source, environment, 15)
        metadata = json.loads(frozen(metadata_log, 65536))
        require({key: metadata[key] for key in known_go['metadata']} == known_go['metadata'] and
                all(metadata[key] == environment[key] for key in
                    ('CGO_ENABLED', 'GOMODCACHE', 'GOCACHE', 'CC', 'CXX', 'AR')),
                'actual compiler metadata equals exact admitted tools and separately released cache')
        result['goToolchain'] = dict(known_go, actualEnvironment=metadata)
        result['currentNativeCompilerObservation'] = {'tools': native_tools['tools'], 'metadata': metadata,
            'explicitEnvironment': native_tools['explicitEnvironment'], 'PATH': environment['PATH']}
        result['environment'] = {key: environment[key] for key in ('GOTOOLCHAIN', 'GOMAXPROCS', 'GOMEMLIMIT',
            'GOCACHE', 'GOMODCACHE', 'GOTMPDIR', 'TMPDIR', 'CGO_ENABLED', 'GOWORK', 'GOFLAGS', 'GOPROXY',
            'GOSUMDB', 'CC', 'CXX', 'AR', 'PATH', 'PINKHA_FRESH_FILES_FIXTURE_ROOT')}
        result['operationalCacheDifferenceFromRuntime18'] = {
            'historical': prior['environment']['GOCACHE'], 'currentPhysical': str(CACHE),
            'originalModuleAndCompilerInputsUnchanged': True, 'historicalCacheContentsNotAssumed': True}
        # The loopback policy remains a separate reviewed prerequisite. A
        # missing/unqualified namespace helper never falls back to host network.
        network_row = run_plan['loopbackPolicy']
        network_raw = pin(HERE/network_row['file'], network_row['sha256'],
                          network_row['bytes'], mode=0o600)
        require(identity(network_raw) == {key: network_row[key] for key in ('bytes', 'sha256')},
                'exact separately reviewed loopback-only policy source')
        result['loopbackPolicySource'] = dict(path=str(HERE/network_row['file']), **identity(network_raw))
        for label, packages in GROUPS.items():
            require(source_inventory(source, checkpoint) == source_before,
                    'unchanged full source and runtime configuration before each C selection')
            spec = run_plan['groups'][label]
            cwd = source/SDK_PREFIX if spec['cwd'] == 'sdk' else source
            methods = sorted(method for methods_in_package in packages.values() for method in methods_in_package)
            require(spec['packages'] == packages and spec['runRegex'] == '^('+'|'.join(methods)+')$',
                    'closed exact per-command package/method selector')
            native_argv = [driver, 'test', '-json', '-count=1', '-p', '2', '-parallel=1',
                           '-timeout='+spec['testTimeout'], '-run', spec['runRegex'], *packages]
            caller = None
            if label == 'real-native-and-peer':
                require(spec['networkPolicy'] == 'new-loopback-only-namespace' and
                        cwd == source and spec['testTimeout'] == '420s' and spec['commandSeconds'] == 450,
                        'only the exact real peer cohort gets the reviewed loopback namespace')
                caller = policy_parent_state()
                require(not os.path.lexists(output/run_plan['loopbackReceipt']['filename']),
                        'one fresh immutable policy receipt, never inherited success')
                prefix = [str(python), '-I', '-B', str(HERE/network_row['file']),
                          '--driver-bytes', str(known_go['driver']['bytes']),
                          '--driver-sha256', known_go['driver']['sha256'],
                          '--receipt', str(output/run_plan['loopbackReceipt']['filename']), '--exec']
            else:
                require(spec['networkPolicy'] == 'original-deny-outbound', 'unchanged non-peer policy')
                prefix = [str(python), '-B', str(OFFLINE), '--exec']
            argv = prefix+native_argv
            log, command_row = command(label, argv, cwd, environment, spec['commandSeconds'])
            if caller is not None:
                qualify_loopback(command_row, caller, native_argv, environment)
            raw = frozen(log, LOG_CAP)
            result.setdefault('rawLogs', {})[label] = {'path': str(log), **identity(raw)}
            result.setdefault('C16Groups', {})[label] = parse_events(raw, packages)
            save()
        require(set(result['C16Groups']) == set(GROUPS) and
                sum(row['runs'] for row in result['C16Groups'].values()) == 117 and
                sum(row['passes'] for row in result['C16Groups'].values()) == 117 and
                [result['C16Groups'][name]['passes'] for name in GROUPS] == [19, 28, 14, 56],
                'all16 C parents and101 exact children; no old N64/queue selection')
        result['remainingDisposableFixtureDirectories'] = fixture_directories()
        require(result['remainingDisposableFixtureDirectories'] == [],
                'normal selected tests closed their TempDir fixtures before product build')
        result['actualMethods'] = {'parents': 16, 'subcases': 101, 'runs': 117, 'passes': 117,
            'skips': 0, 'oldMethodsRerun': 0, 'native64MethodsExecuted': 0,
            'acceptedQueueMethodsReexecuted': 0, 'newRealNativeParents': 4, 'newHTTPParents': 4}
        result['controllerReadFreshPrivatePayloads'] = False
        binary = output/'any'
        result['mutations'].append({'operation': 'build-one-coherent-native-product', 'state': 'dispatching'})
        save()
        command('native-build', [driver, 'build', '-p', '2', '-o', str(binary), './cmd/any'],
                source, environment, 240)
        result['nativeProductBuilds'] = 1
        result['mutations'][-1]['state'] = 'completed'
        raw = frozen(binary, 128*MIB)
        mode = stat.S_IMODE(physical(binary).st_mode)
        require(raw.startswith(b'\x7fELF') and mode & 0o111, 'one actual standalone native executable')
        result['nativeBinary'] = {'path': str(binary), 'mode': mode, **identity(raw)}
        pin(binary, identity(raw)['sha256'], 128*MIB, mode)
        module_log, _ = command('native-metadata', [driver, 'version', '-m', str(binary)],
                                source, environment, 15)
        module = frozen(module_log, 65536)
        require(module.splitlines()[1:] == base_metadata.splitlines()[1:] and
                known_go['metadata']['GOVERSION'].encode() in module.splitlines()[0] and
                b'github.com/anyproto/anytype-heart' not in module,
                'same original standalone module and toolchain graph')
        result['binaryModuleMetadata'] = identity(module)
        pin(module_log, identity(module)['sha256'], 65536)
        result['standaloneAnySDKProducerNotEmbeddedHeart'] = True
        result['status'] = 'PASS_NATIVE_RENDITION16_117_EVENTS_ONE_UNION_STANDALONE_PRODUCT_NOT_APPLE'
    except BaseException as error:
        result['status'] = 'FAIL_NATIVE_RENDITION16_QUALIFICATION_PRESERVED'
        result['errors'].append({'type': type(error).__name__, 'message': str(error)})
    finally:
        for number in (signal.SIGTERM, signal.SIGINT):
            signal.signal(number, signal.SIG_IGN)
        # These are only f9de's own latched rows. No old PID is inspected.
        result['allOwnedGroupsPositivelyAbsent'] = bool(result['processes']) and all(
            row.get('processGroupAbsent') is True for row in result['processes'])
        result['ownedGroupsStarted'] = sum('pid' in row for row in result['processes'])
        result['noOwnedGroupEverStarted'] = result['ownedGroupsStarted'] == 0
        final_deadline = min(time.monotonic()+FINAL_SECONDS, began+MAIN_SECONDS+FINAL_SECONDS)
        for label, available, action in [
            ('declaredInputsAndProducts', True, validate_inputs),
            ('originalRuntime18Source', base_before is not None,
                lambda: source_inventory(BASE, checkpoint) == base_before),
            ('compiledSource', source_before is not None,
                lambda: source_inventory(source, checkpoint) == source_before),
            ('releasedECacheRootIdentity', cache_anchor is not None,
                lambda: cache_identity() == cache_anchor),
        ]:
            if not available:
                result.setdefault('finalIntegrity', {})[label] = 'NOT_ADMITTED'
                continue
            try:
                checkpoint()
                require(action(), label+' changed during qualification')
                result.setdefault('finalIntegrity', {})[label] = True
            except BaseException as error:
                result['status'] = 'FAIL_NATIVE_RENDITION16_QUALIFICATION_PRESERVED'
                result['completionErrors'].append({'scope': label, 'type': type(error).__name__, 'message': str(error)})
        try:
            result['finalFreeBytes'] = guard(force=True)
            result['immutableInputManifest'] = {
                name: dict(wanted['identity'], mode=wanted['mode']) for name, wanted in admitted.items()}
            if result['status'].startswith('PASS_'):
                require(len(result['processes']) == 7 and all(normal(row) for row in result['processes']) and
                        result['allOwnedGroupsPositivelyAbsent'] is True and
                        all(value is True for value in result['finalIntegrity'].values()) and
                        len(qualified_control_metadata) == result['qualifiedOriginalControlCount'] == 108 and
                        result['qualifiedOriginalControlsWholeBytesAndMetadataUnchanged'] is True and
                        result['nativeProductBuilds'] == 1 and result['errors'] == result['completionErrors'] == [] and
                        result['actualMethods']['runs'] == result['actualMethods']['passes'] == 117 and
                        result['actualMethods']['parents'] == 16 and result['actualMethods']['subcases'] == 101 and
                        result['retainedQueueComponent']['actualPasses'] == 10 and
                        result['retainedQueueComponent']['reexecutedMethods'] == 0 and
                        result['queueSourceAdmission']['queueMethodsSelectedAgain'] == 0 and
                        result['remainingDisposableFixtureDirectories'] == [] and
                        result['nativeLoopbackPolicy']['status'] == 'PRE_EXEC_POLICY_JOINED_AFTER_NORMAL_NATIVE_GROUP' and
                        result['nativeLoopbackPolicy']['runtimeAcceptanceFromArmedReceiptAlone'] is False and
                        result['nativeLoopbackPolicy']['sameOwnedChildAndCompleteGroupAbsent'] is True,
                        'seven normal owned commands, exact16/101, retained queue10 without replay and full final integrity')
        except BaseException as error:
            result['status'] = 'FAIL_NATIVE_RENDITION16_QUALIFICATION_PRESERVED'
            result['completionErrors'].append({'scope': 'final-resources-and-closure',
                                               'type': type(error).__name__, 'message': str(error)})
        if not owned_output:
            result['status'] = 'FAIL_NATIVE_RENDITION16_QUALIFICATION_PRESERVED'
            return terminal_failure(RuntimeError('no output ownership'), 'before-output-ownership')
    try:
        result['seconds'] = time.monotonic()-began
        raw, terminal_check = persist_terminal(result)
        print(json.dumps({'path': str(output/'result.json'), 'status': result['status'], **identity(raw),
            'allOwnedGroupsPositivelyAbsent': result['allOwnedGroupsPositivelyAbsent'],
            'newRunPassEvents': result.get('actualMethods'),
            'C16Groups': result.get('C16Groups'),
            'retainedQueueComponent': result.get('retainedQueueComponent'), 'errors': result['errors'],
            'completionErrors': result['completionErrors'],
            'postPersistenceResourceCheck': terminal_check,
            'receiptQualifiedAfterPostWriteResourceCheck': True}, sort_keys=True), flush=True)
        return 0 if result['status'].startswith('PASS_') else 1
    except BaseException as error:
        result['status'] = 'FAIL_NATIVE_RENDITION16_QUALIFICATION_PRESERVED'
        result['completionErrors'].append({'scope': 'terminal-persistence-readback-resources',
                                           'type': type(error).__name__, 'message': str(error)})
        return terminal_failure(error, 'terminal-persistence-readback-resources')


if __name__ == '__main__':
    raise SystemExit(main())
