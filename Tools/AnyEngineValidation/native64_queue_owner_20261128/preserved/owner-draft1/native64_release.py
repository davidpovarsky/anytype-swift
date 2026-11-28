#!/usr/bin/env python3
"""Exact E97+retained20 -> Linux Swift23 release prerequisite for the N owner.

Import-only and no cache access. The caller supplies bounded immutable reads.
Future receipt hashes and Root's explicit ownership release must be supplied by
the actual caller after both qualifications close. Source plans or old failed
receipts never satisfy this boundary. N takes its own fresh physical cache
identity/allocation baseline only after this helper returns.
"""
import json
from pathlib import Path
import re

MIB = 1024**2
EXPECTED = json.loads("{\"path\":\"/mnt/development/projects/evidence/page154-final-validation-20261125/heart-cutover-native-store/attempt1/cache\",\"physicalNotAlias\":true,\"archivedNCacheUsedOrRestored\":false,\"requiresRootExplicitOwnershipRelease\":true,\"requiresActualNative117ThenSwift23\":true,\"nativeReceiptPath\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/runtime-attempt8/receipt.json\",\"swiftReceiptPath\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/swift-attempt1/receipt.json\",\"nativeSource\":{\"path\":\"/mnt/development/projects/evidence/pinkha-e-native97-continuation-preparation-20261128-attempt1/qualify_native97.py\",\"bytes\":182019,\"sha256\":\"deb9a931e5dc8548d01faa599e0e7094ccf47492cea463efc6fc191bf208de78\"},\"swiftSource\":{\"path\":\"/mnt/development/projects/evidence/pinkha-e-swift23-native97-preparation-20261128-attempt1/qualify_swift23.py\",\"bytes\":107878,\"sha256\":\"37c35db62539362c5043d89afbcbdd473b2c231570a80aa4c8ba5b144ca4df8a\"},\"futureActualReceiptSHA256MustBeSuppliedByCaller\":true,\"newPhysicalMetadataAndAllocationBaselineRequired\":true,\"sourcePreparationState\":\"E97_PLUS_RETAINED20_AND_SWIFT23_NOT_RUN_NO_CACHE_RELEASE\",\"historicalNative7FailurePreserved\":\"9d0be45f5088d76f7c959d38eb9b69e4e6318453e86eabf1d26fc973def7c41e\",\"newNativeEvents\":97,\"retainedNativeEvents\":20,\"actualNativeTotalRequired\":117,\"actualSwiftMethodsRequired\":23}")
SWIFT_METHODS = json.loads("[\"PinkhaHeartNativeRunClientTests.testAtomicSelectionInstallsOnlyTheOriginalOwnedSpaceBinding\",\"PinkhaHeartNativeRunClientTests.testBoundWriteRetainsExactReceiptAfterRetirementOrCallerCancellation\",\"PinkhaHeartNativeRunClientTests.testCancelledBeforeHandoffMakesNoNativeActivationCall\",\"PinkhaHeartNativeRunClientTests.testCaptureFailureRetainsAcknowledgementCodeWithoutPrivateAccountInfo\",\"PinkhaHeartNativeRunClientTests.testDelayedRuntimePreflightCannotMintAReplacementActivationGeneration\",\"PinkhaHeartNativeRunClientTests.testFrozenFactoryRefusesAnotherStillCurrentSpaceLeaseBeforeDispatch\",\"PinkhaHeartNativeRunClientTests.testLateActivationReplyCannotInstallIntoAReplacementOwner\",\"PinkhaHeartNativeRunClientTests.testMalformedActivationCannotPublishAnAccountOrBinding\",\"PinkhaHeartNativeRunClientTests.testMalformedOrForeignBoundResponseRemainsUncertainAfterDispatch\",\"PinkhaHeartNativeRunClientTests.testOriginalAccountErrorNeverInstallsAnActivationBinding\",\"PinkhaHeartNativeRunClientTests.testOriginalCallerCancellationAfterActivationWithholdsTheBinding\",\"PinkhaHeartNativeRunClientTests.testOriginalUnboundSelectionCannotManufactureBoundFactories\",\"PinkhaHeartNativeRunClientTests.testOverlappingActivationRepliesCannotEstablishEitherBinding\",\"PinkhaHeartNativeRunClientTests.testRequestIdentityMatchesNativeFramingVector\",\"PinkhaHeartNativeRunInteropTests.testActualNativeFramesBindSwiftActivationAndExactCommittedRetry\",\"PinkhaHeartSpaceIndexClientTests.testCallerCancellationDuringReadWithholdsEntireSnapshot\",\"PinkhaHeartSpaceIndexClientTests.testCompleteAndIncompleteSnapshotsRemainDistinct\",\"PinkhaHeartSpaceIndexClientTests.testContradictoryUnknownAndForeignNativeRepliesFailClosed\",\"PinkhaHeartSpaceIndexClientTests.testInvalidScopeAndRuntimeRefuseBeforeDispatch\",\"PinkhaHeartSpaceIndexClientTests.testMalformedOversizedAndTransportRepliesNeverPublishSnapshot\",\"PinkhaHeartSpaceIndexClientTests.testNativeErrorRetainsOnlyKnownCodesAndNoPrivateDescription\",\"PinkhaHeartSpaceIndexClientTests.testRetirementDuringRuntimeOrReadWithholdsEntireSnapshot\",\"PinkhaHeartSpaceIndexClientTests.testStableCompleteGenerationRequiresOriginalCurrentLease\"]")
NATIVE_PASS = 'PASS_ACTUAL_NATIVE117_POSITIVE_EMPTY_KV_FULLSPACE_ACCOUNT_RUN_CLIPBOARD_NOT_SWIFT_OR_APPLE'
SWIFT_PASS = 'PASS_TWENTYTHREE_ACTUAL_FINAL_SWIFT_OWNER_PROTOCOL_AND_NATIVE_FRAME_METHODS_NOT_APPLE'


def admit(plan, native_sha, swift_sha, root_release, pin, require, normal, identity, result):
    require(plan == EXPECTED and root_release is True and
            result['RootCacheReleaseAcknowledgedByCaller'] is True,
            'exact current E97/Swift23 schema plus separate explicit Root ownership grant')
    require(all(isinstance(value, str) and re.fullmatch(r'[0-9a-f]{64}', value)
                for value in (native_sha, swift_sha)) and
            native_sha != EXPECTED['historicalNative7FailurePreserved'],
            'actual caller-pinned future receipts; preserved Native7 FAIL cannot release cache')
    for source in (EXPECTED['nativeSource'], EXPECTED['swiftSource']):
        raw = pin(Path(source['path']), source['sha256'], 512*1024)
        require(identity(raw) == {key: source[key] for key in ('bytes', 'sha256')},
                'whole exact E97 and Swift23 controller sources')
    native_raw = pin(Path(EXPECTED['nativeReceiptPath']), native_sha, 8*MIB)
    native = json.loads(native_raw)
    require(native['status'] == NATIVE_PASS and native['errors'] == native['completionErrors'] == [] and
            native['allOwnedGroupsPositivelyAbsent'] is True and
            len(native['commands']) == native['actualNewCommandCount'] == 16 and
            all(normal(row) and row.get('stopReason') is None for row in native['commands']) and
            native['retainedCurrentProducerCommandCount'] == 3 and native['qualifiedCurrentProducerCommandCount'] == 19,
            'sixteen new normally closed E commands plus three separately attributed retained rows')
    retained_rows = [native[key] for key in
                     ('retainedCurrentProducerCommand', 'retainedMetadataCommand', 'retainedAnystorageCommand')]
    require(all(normal(row) and row.get('stopReason') is None for row in retained_rows) and
            native['actualNewTestEventCount'] == 97 and native['retainedPassingTestEventCount'] == 20 and
            native['actualTopLevelMethods'] == 56 and native['actualSubcases'] == 61 and
            native['actualNewTopLevelMethods'] == 46 and native['actualNewSubcases'] == 51 and
            native['retainedTopLevelMethods'] == native['retainedSubcases'] == 10,
            'exact original117 obligations are97 actual new plus20 retained; no replay promotion')
    new_events, retained_events = [], []
    for groups, target in ((native['actualTestEvents'], new_events),
                           (native['retainedTestEvents'], retained_events)):
        for row in groups.values():
            require(row['events']['run'] == row['events']['pass'] and
                    row['skips'] == row['failures'] == 0, 'complete recorded E event set without skips or failures')
            target.extend(row['events']['run'])
    require(len(new_events) == len(set(new_events)) == 97 and
            len(retained_events) == len(set(retained_events)) == 20 and
            not set(new_events).intersection(retained_events) and
            set(native['retainedTestEvents']) == {'unit-torahops', 'unit-anystorage'} and
            sum('/' not in name for name in new_events+retained_events) == 56 and
            sum('/' in name for name in new_events+retained_events) == 61,
            'recorded97/20 exact disjoint parent/child accounting')
    require(all(native[key] is True for key in (
                'historicalBinaryCustodyInputsUnchanged', 'allRecordedInputsUnchanged',
                'completeAdmittedPublicModuleUnchanged', 'completeOriginalProducerSourceUnchanged',
                'completePreviousProducerSourceUnchanged', 'completeClipboardProducerSourceUnchanged',
                'completeNativeSourceUnchanged', 'completeEffectiveOverlaySourceUnchanged',
                'secretLogScanPassed')) and
            EXPECTED['historicalNative7FailurePreserved'] in native['originalFailedAttemptReceiptsPreserved'] and
            native['seventhAttemptSourceCompletion']['originalFailurePromoted'] is False and
            native['seventhAttemptSourceCompletion']['anystorageReplayed'] is False,
            'all mandatory E custody/source audits and historical failure boundary remain true')
    native_source = EXPECTED['nativeSource']
    require(native['immutableInputManifest'][native_source['path']] ==
                {key: native_source[key] for key in ('bytes', 'sha256')} and
            native['environment']['GOCACHE'] == EXPECTED['path'] and
            native['goToolchain']['actualEnvironment']['GOCACHE'] == EXPECTED['path'] and
            native['resourcePolicy']['sharedCacheGrowthCapBytes'] == 64*MIB and
            type(native['sharedCacheAllocatedBefore']) is int and native['sharedCacheAllocatedBefore'] >= 0 and
            type(native['sampledSharedCacheGrowthPeakBytes']) is int and
            0 <= native['sampledSharedCacheGrowthPeakBytes'] <= 64*MIB,
            'actual current E controller and exact physical cache path with its unchanged64MiB growth policy')
    swift_raw = pin(Path(EXPECTED['swiftReceiptPath']), swift_sha, 8*MIB)
    swift = json.loads(swift_raw)
    require(swift['status'] == SWIFT_PASS and swift['errors'] == swift['completionErrors'] == [] and
            swift['allOwnedGroupsPositivelyAbsent'] is True and len(swift['commands']) == 1 and
            all(normal(row) and row.get('stopReason') is None for row in swift['commands']) and
            swift['methods'] == SWIFT_METHODS and swift['skips'] == 0 and
            swift['canonicalNativeQualificationSHA256'] == native_sha and
            swift['actualNativeFrameInterop'] is True and swift['nativeProcesses'] == swift['nativeAccountsOpened'] == 0 and
            swift['appleAcceptance'] is False,
            'one exact Linux Swift23 qualification binds the actual E native receipt, not an Apple proof')
    require(all(swift[key] is True for key in (
                'historicalBinaryCustodyInputsUnchanged', 'allActualDependencyInputsUnchanged',
                'allRecordedInputsUnchanged', 'originalE5SourcePackageUnchanged',
                'newClientSourcePackageUnchanged')),
            'all mandatory Swift custody/dependency/source closure flags')
    swift_source = EXPECTED['swiftSource']
    require(swift['immutableInputManifest'][swift_source['path']] ==
                {key: swift_source[key] for key in ('bytes', 'sha256')},
            'actual exact executing Swift release controller')
    result['ECacheRelease'] = {
        'protocol': 'pinkha-native97-plus-retained20-and-swift23-cache-release-admission-v1',
        'nativeReceipt': dict(path=EXPECTED['nativeReceiptPath'], **identity(native_raw)),
        'swiftReceipt': dict(path=EXPECTED['swiftReceiptPath'], **identity(swift_raw)),
        'nativeController': native_source, 'swiftController': swift_source,
        'actualNewNativeEvents': 97, 'retainedNativeEvents': 20, 'actualNativeEvents': 117,
        'actualSwiftMethods': 23, 'newNativeCommands': 16, 'retainedNativeCommandRows': 3,
        'allRecordedGroupsNormallyClosed': True, 'historicalProcessIDsProbedOrSignaled': False,
        'physicalCache': EXPECTED['path'], 'newNBaselineRequired': True,
        'noReusableDirectoryIdentityClaimedByE': True,
        'rootOwnershipReleaseIsSeparateCallerPrerequisite': True,
        'native7FailurePreserved': EXPECTED['historicalNative7FailurePreserved']}
