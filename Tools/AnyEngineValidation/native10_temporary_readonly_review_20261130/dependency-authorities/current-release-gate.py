#!/usr/bin/env python3
"""Shared Native117 -> Linux Swift23 prerequisite for the N64 and C16 owners.

Import-only and no cache access. Both independently pinned original successful
jobs must qualify their provisional primaries and terminal records through the
exact readonly adapters. All original117/23 predicates remain below. The raw
native and swift dictionaries are never rewritten. The caller must separately
hold Root's explicit cache ownership release and take its own fresh physical
T2 identity/allocation baseline only after this helper returns. No old failed
receipt, private overlay, plain-copy origin or source plan transfers ownership.
"""
import hashlib
import json
import types
from pathlib import Path
import re

MIB = 1024**2
EXPECTED = json.loads("{\"path\":\"/mnt/development/projects/caches/pinkha-w1-t2-go-cache-20261127\",\"physicalNotAlias\":true,\"archivedNCacheUsedOrRestored\":false,\"requiresRootExplicitOwnershipRelease\":true,\"requiresActualNative117ThenSwift23\":true,\"nativeReceiptPath\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/runtime-attempt11/receipt.json\",\"swiftReceiptPath\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/swift-attempt4/receipt.json\",\"nativeSource\":{\"path\":\"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/qualify_native117_native11.py\",\"gitBlob\":\"e08629dae72da48b189d1572708ee03227af1587\",\"bytes\":199348,\"sha256\":\"4744b8f607794b414a10b6f77475fc8ac7b9dddd07ba197a5cc8cf9689c5bad2\"},\"swiftSource\":{\"path\":\"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/qualify_swift23_native11.py\",\"gitBlob\":\"253bbb53b3f9207097919d8d15dc326f906a44f0\",\"bytes\":133081,\"sha256\":\"a1391ece2d1dbecbdc09f98a9dd4517a15edb074a3150aff6f1cfce5f12644d9\"},\"futureActualReceiptSHA256MustBeSuppliedByCaller\":true,\"newPhysicalMetadataAndAllocationBaselineRequired\":true,\"sourcePreparationState\":\"FROZEN_NATIVE11_ORDINARY_COPY_AND_SWIFT4_ORIGINAL_JOB_QUALIFIERS_NO_RUNTIME_OR_CACHE_RELEASE\",\"historicalNative7FailurePreserved\":\"9d0be45f5088d76f7c959d38eb9b69e4e6318453e86eabf1d26fc973def7c41e\",\"newNativeEvents\":97,\"retainedNativeEvents\":20,\"actualNativeTotalRequired\":117,\"actualSwiftMethodsRequired\":23,\"physicalOwner\":[2064,168240,16832,0,0],\"historicalMetadataCachePath\":\"/mnt/development/projects/evidence/page154-final-validation-20261125/heart-cutover-native-store/attempt1/cache\",\"buildCacheOrigin\":{\"schema\":\"pinkha-e-explicit-shared-go-cache-origin-v1\",\"path\":\"/mnt/development/projects/caches/pinkha-w1-t2-go-cache-20261127\",\"physicalOwner\":[2064,168240,16832,0,0],\"previousConfiguredPath\":\"/mnt/development/projects/evidence/page154-final-validation-20261125/heart-cutover-native-store/attempt1/cache\",\"priorMetadataCachePath\":\"/mnt/development/projects/evidence/page154-final-validation-20261125/heart-cutover-native-store/attempt1/cache\",\"previousPathAbsenceObservation\":{\"gitBlob\":\"15ab179afda32ee058c3d73475555522dc2a6396\",\"bytes\":21504,\"sha256\":\"f1f910b691ad15fd844fa8b76962aa3c9f1d87c8e5af121d33e61c7cac5bae58\"},\"previousCachePathCreatedByThisController\":false,\"oldCacheRelocationClaim\":false,\"sharedMutableCache\":true,\"freshAllocationBaselineRequired\":true,\"wholeCacheContentQualification\":false,\"cacheHitAssumed\":false},\"nativeTerminalPath\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/runtime-attempt11/terminal-candidate.json\",\"nativeOriginalJobPath\":\"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/native11-original-job.json\",\"plainCacheOriginPath\":\"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/cache-origin-admission.json\",\"swiftTerminalPath\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/swift-attempt4/terminal-candidate.json\",\"swiftOriginalJobPath\":\"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/swift4-original-job.json\",\"nativeCacheView\":\"/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt11-20261127/cache-view\",\"nativeOriginLibrarySource\":{\"path\":\"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/plain_cache_origin_transition.py\",\"bytes\":58310,\"sha256\":\"d708b3bfadaf7e301805dc909aab93e13d8cae6025f7f69f46c9bf6a04d68294\",\"gitBlob\":\"02bf55dfaac52466c5e3585c984d7ec4353862a2\"},\"nativeDispatcherSource\":{\"gitBlob\":\"ba137dd48c63774020e3b14b2e20fff2e6430407\",\"bytes\":28461,\"sha256\":\"ba0cb3111677ff7d723719fede05ce73247138a1eb6681c4a1f7f46c5a8bcd57\"},\"nativeQualifierSource\":{\"path\":\"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/native11_qualified_readonly.py\",\"gitBlob\":\"ee544dd90d23d1c40f4d38ca4ecd55d7fa0004f8\",\"bytes\":127122,\"sha256\":\"644624d301cb6ccc1eebf96b402d563ffdfe9298b7e2ad5dad26b1c207574d08\"},\"swiftQualifierSource\":{\"path\":\"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/swift4_qualified_readonly.py\",\"bytes\":22655,\"sha256\":\"d14c89a0ab4a5822b2718787a184947244a117fa26d9af901a3e354ff7e8d660\",\"gitBlob\":\"3205f6b7122156cb81b280ecac18104e1c4e9629\"},\"originalQualifiedJobsRequired\":true,\"originalProvisionalPrimariesMustRemainUntouched\":true,\"readonlyControlCount\":108,\"nativeCacheRole\":\"Recorded private overlay over independently qualified failed-Native10 ordinary ROOT-filesystem copy, read-only original T2 and three previously qualified ordinary-copy lowers; no transfer of that overlay to the consumer.\",\"consumerCacheRole\":\"Only the unchanged physical T2 root, after explicit Root ownership release and a fresh consumer identity/allocation baseline. No copied lower or Native11 overlay is implicitly admitted.\",\"nativeFailedLowerLibrarySource\":{\"path\":\"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/failed_native10_plain_lower.py\",\"gitBlob\":\"b3d816109a8fa756146eab91c021591069416af6\",\"bytes\":80106,\"sha256\":\"03227fbc43d307ba13f99ce5aa5162373a5130a35dbdf579f33c2581c0bb8461\"},\"nativeFailedLowerReceiptPath\":\"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/failed-native10-plain-lower-admission.json\",\"nativeFailedLowerManifestPath\":\"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/failed-native10-plain-lower-manifest.json\",\"nativeFailedLowerRoot\":\"/var/lib/pinkha-e-failed-native10-plain-copy-20261129-attempt1\",\"nativeFailedLowerOriginalRoot\":\"/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt10-20261127/cache-upper\",\"nativeFailedLowerOriginalOwner\":[2064,185102,16832,0,0],\"nativeFailedLowerSourceCensus\":{\"bytes\":1425074,\"sha256\":\"cca349f6349dafa6be46b23eb0d66262976ece94177ae0aeb3ae9119954c6e2a\"},\"nativeCurrentControlCount\":104,\"swiftCurrentControlCount\":4}")
SWIFT_METHODS = json.loads("[\"PinkhaHeartNativeRunClientTests.testAtomicSelectionInstallsOnlyTheOriginalOwnedSpaceBinding\",\"PinkhaHeartNativeRunClientTests.testBoundWriteRetainsExactReceiptAfterRetirementOrCallerCancellation\",\"PinkhaHeartNativeRunClientTests.testCancelledBeforeHandoffMakesNoNativeActivationCall\",\"PinkhaHeartNativeRunClientTests.testCaptureFailureRetainsAcknowledgementCodeWithoutPrivateAccountInfo\",\"PinkhaHeartNativeRunClientTests.testDelayedRuntimePreflightCannotMintAReplacementActivationGeneration\",\"PinkhaHeartNativeRunClientTests.testFrozenFactoryRefusesAnotherStillCurrentSpaceLeaseBeforeDispatch\",\"PinkhaHeartNativeRunClientTests.testLateActivationReplyCannotInstallIntoAReplacementOwner\",\"PinkhaHeartNativeRunClientTests.testMalformedActivationCannotPublishAnAccountOrBinding\",\"PinkhaHeartNativeRunClientTests.testMalformedOrForeignBoundResponseRemainsUncertainAfterDispatch\",\"PinkhaHeartNativeRunClientTests.testOriginalAccountErrorNeverInstallsAnActivationBinding\",\"PinkhaHeartNativeRunClientTests.testOriginalCallerCancellationAfterActivationWithholdsTheBinding\",\"PinkhaHeartNativeRunClientTests.testOriginalUnboundSelectionCannotManufactureBoundFactories\",\"PinkhaHeartNativeRunClientTests.testOverlappingActivationRepliesCannotEstablishEitherBinding\",\"PinkhaHeartNativeRunClientTests.testRequestIdentityMatchesNativeFramingVector\",\"PinkhaHeartNativeRunInteropTests.testActualNativeFramesBindSwiftActivationAndExactCommittedRetry\",\"PinkhaHeartSpaceIndexClientTests.testCallerCancellationDuringReadWithholdsEntireSnapshot\",\"PinkhaHeartSpaceIndexClientTests.testCompleteAndIncompleteSnapshotsRemainDistinct\",\"PinkhaHeartSpaceIndexClientTests.testContradictoryUnknownAndForeignNativeRepliesFailClosed\",\"PinkhaHeartSpaceIndexClientTests.testInvalidScopeAndRuntimeRefuseBeforeDispatch\",\"PinkhaHeartSpaceIndexClientTests.testMalformedOversizedAndTransportRepliesNeverPublishSnapshot\",\"PinkhaHeartSpaceIndexClientTests.testNativeErrorRetainsOnlyKnownCodesAndNoPrivateDescription\",\"PinkhaHeartSpaceIndexClientTests.testRetirementDuringRuntimeOrReadWithholdsEntireSnapshot\",\"PinkhaHeartSpaceIndexClientTests.testStableCompleteGenerationRequiresOriginalCurrentLease\"]")
NATIVE_PASS = 'PASS_ACTUAL_NATIVE117_POSITIVE_EMPTY_KV_FULLSPACE_ACCOUNT_RUN_CLIPBOARD_NOT_SWIFT_OR_APPLE'
SWIFT_PASS = 'PASS_TWENTYTHREE_ACTUAL_FINAL_SWIFT_OWNER_PROTOCOL_AND_NATIVE_FRAME_METHODS_NOT_APPLE'


def metadata(info):
    return {'device': info.st_dev, 'inode': info.st_ino, 'mode': info.st_mode,
            'uid': info.st_uid, 'gid': info.st_gid, 'nlink': info.st_nlink,
            'size': info.st_size, 'blocks': info.st_blocks, 'atimeNS': info.st_atime_ns,
            'mtimeNS': info.st_mtime_ns, 'ctimeNS': info.st_ctime_ns}


def _load_qualifier(source, label, pin, require, identity):
    raw = pin(Path(source['path']), source['sha256'], source['bytes'])
    require(identity(raw) == {key: source[key] for key in ('bytes', 'sha256')} and
            hashlib.sha1(b'blob '+str(len(raw)).encode('ascii')+b'\0'+raw).hexdigest() == source['gitBlob'],
            'whole independently reviewed readonly qualifier source')
    module = types.ModuleType(label)
    module.__file__ = source['path']
    exec(compile(raw, source['path'], 'exec', dont_inherit=True), module.__dict__)
    return module


def _qualify_inputs(qualified_inputs, native_sha, swift_sha, checkpoint, pin, require, identity):
    require(callable(checkpoint) and type(qualified_inputs) is dict and
            set(qualified_inputs) == {'native', 'swift'}, 'closed mandatory qualified original inputs')
    native_inputs, swift_inputs = qualified_inputs['native'], qualified_inputs['swift']
    require(type(native_inputs) is dict and set(native_inputs) ==
                {'primary', 'terminal', 'originalJob', 'origin', 'failedLowerReceipt', 'failedLowerManifest', 'expectedJob'} and
            type(swift_inputs) is dict and set(swift_inputs) ==
                {'primary', 'terminal', 'originalJob', 'expectedJob'},
            'complete independent native and Swift artifact arguments')
    for inputs, fields in (
        (native_inputs, {'primary': 'nativeReceiptPath', 'terminal': 'nativeTerminalPath',
                        'originalJob': 'nativeOriginalJobPath', 'origin': 'plainCacheOriginPath',
                        'failedLowerReceipt': 'nativeFailedLowerReceiptPath',
                        'failedLowerManifest': 'nativeFailedLowerManifestPath'}),
        (swift_inputs, {'primary': 'swiftReceiptPath', 'terminal': 'swiftTerminalPath',
                       'originalJob': 'swiftOriginalJobPath'})):
        for key, field in fields.items():
            value = inputs[key]
            require(type(value) is dict and set(value) == {'path', 'bytes', 'sha256'} and
                    value['path'] == EXPECTED[field] and type(value['bytes']) is int and
                    0 < value['bytes'] < 16*MIB and type(value['sha256']) is str and
                    re.fullmatch(r'[0-9a-f]{64}', value['sha256']),
                    'one independently supplied exact artifact pin')
    require(native_inputs['primary']['sha256'] == native_sha and
            swift_inputs['primary']['sha256'] == swift_sha,
            'original explicit receipt hashes and qualified pins agree')
    native_expected, swift_expected = native_inputs['expectedJob'], swift_inputs['expectedJob']
    require(type(native_expected) is dict and set(native_expected) ==
                {'id', 'timeoutSeconds', 'dispatcherSource', 'sourceControls'} and
            type(swift_expected) is dict and set(swift_expected) ==
                {'id', 'timeoutSeconds', 'controllerSource'},
            'closed independently supplied original-job expectations')
    require(native_expected == {'id': native_expected['id'], 'timeoutSeconds': 3160,
                'dispatcherSource': EXPECTED['nativeDispatcherSource'],
                'sourceControls': {'main': EXPECTED['nativeSource'],
                                   'originLibrary': EXPECTED['nativeOriginLibrarySource'],
                                   'failedLowerLibrary': EXPECTED['nativeFailedLowerLibrarySource']}} and
            swift_expected == {'id': swift_expected['id'], 'timeoutSeconds': 1350,
                               'controllerSource': EXPECTED['swiftSource']},
            'exact reviewed native transport and Swift controller; no receipt-derived source authority')
    def finite_checkpoint():
        checkpoint()
    finite_checkpoint()
    native_adapter = _load_qualifier(EXPECTED['nativeQualifierSource'], 'native11_qualified_readonly',
                                     pin, require, identity)
    swift_adapter = _load_qualifier(EXPECTED['swiftQualifierSource'], 'swift4_qualified_readonly',
                                    pin, require, identity)
    native = native_adapter.qualify_native11(
        native_inputs['primary'], native_inputs['terminal'], native_inputs['originalJob'],
        native_inputs['origin'], native_inputs['failedLowerReceipt'], native_inputs['failedLowerManifest'],
        native_expected, finite_checkpoint)
    swift = swift_adapter.qualify_swift4(
        swift_inputs['primary'], swift_inputs['terminal'], swift_inputs['originalJob'],
        swift_expected, finite_checkpoint)
    require(native['qualifiedOutcome']['primary'] == native_inputs['primary'] and
            native['qualifiedOutcome']['terminalCandidate'] == native_inputs['terminal'] and
            native['qualifiedOutcome']['originalJob'] == native_inputs['originalJob'] and
            native['qualifiedOutcome']['originReceipt'] == native_inputs['origin'] and
            native['qualifiedOutcome']['failedLowerReceipt'] == native_inputs['failedLowerReceipt'] and
            native['qualifiedOutcome']['failedLowerManifest'] == native_inputs['failedLowerManifest'] and
            native['qualifiedOutcome']['jobID'] == native_expected['id'] and
            swift['qualifiedOutcome']['primary'] == swift_inputs['primary'] and
            swift['qualifiedOutcome']['terminalCandidate'] == swift_inputs['terminal'] and
            swift['qualifiedOutcome']['originalJob'] == swift_inputs['originalJob'] and
            swift['qualifiedOutcome']['controllerSource'] == EXPECTED['swiftSource'] and
            swift['qualifiedOutcome']['jobID'] == swift_expected['id'],
            'both original successful job/terminal outcomes bind every independent input')
    require(len(native['verifiedLogicalCommands']) == 16 and
            sum(row['unitV2Joined'] is True for row in native['verifiedLogicalCommands']) == 7 and
            all(row['normalOriginalGroupClosure'] is True for row in native['verifiedLogicalCommands']),
            'all sixteen original command owners and seven current unit-v2 joins')
    lower = native['failedLowerQualification']
    require(lower['schema'] == 'pinkha-native11-recorded-failed-lower-qualification-v1' and
            lower['receipt'] == native_inputs['failedLowerReceipt'] and
            lower['manifest'] == native_inputs['failedLowerManifest'] and
            lower['librarySource'] == EXPECTED['nativeFailedLowerLibrarySource'] and
            lower['root'] == EXPECTED['nativeFailedLowerRoot'] and
            lower['rootOwner'] == native['native']['failedNative10Lower']['rootOwner'] and
            lower['sourceRoot'] == EXPECTED['nativeFailedLowerOriginalRoot'] and
            lower['sourceRootOwner'] == EXPECTED['nativeFailedLowerOriginalOwner'] and
            lower['sourceCensus'] == EXPECTED['nativeFailedLowerSourceCensus'] and
            lower['tenCurrentControlArtifactsJoined'] is True and
            lower['originalWholeByteAdmissionAndCompleteMetadataPairJoined'] is True and
            lower['currentCacheMetadataOrPayloadReplayed'] is False and
            lower['failedNative10AcceptanceOrTestCredit'] is False and
            lower['cacheHitOrBuildFitClaim'] is False,
            'separately qualified ordinary copy and exact original failed source; no lower ownership transfer')
    controls = {}
    for value, count in ((native, 104), (swift, 4)):
        audit = value['readonlyAudit']
        require(audit['artifactCount'] == len(audit['controlPins']) == count and
                audit['allWholeHashesAndElevenFieldMetadataExact'] is True and
                audit['writes'] == audit['children'] == audit['processProbes'] == audit['cachePayloadBytesRead'] == 0,
                'complete bounded readonly original control qualification')
        for control in audit['controlPins']:
            finite_checkpoint()
            require(type(control) is dict and set(control) ==
                    {'path', 'bytes', 'sha256', 'metadata'} and control['path'] not in controls,
                    'distinct exact qualified control row')
            raw = pin(Path(control['path']), control['sha256'], control['bytes'])
            require(identity(raw) == {key: control[key] for key in ('bytes', 'sha256')} and
                    metadata(Path(control['path']).lstat()) == control['metadata'],
                    'whole original qualified control and all eleven metadata fields')
            controls[control['path']] = dict(control['metadata'])
    require(len(controls) == EXPECTED['readonlyControlCount'] == 108,
            'all104 native plus4 Swift qualified controls remain distinct')
    finite_checkpoint()
    return native, swift, controls


def admit(plan, native_sha, swift_sha, root_release, pin, require, normal, identity, result,
          *, qualified_inputs, checkpoint):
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
    native_qualified, swift_qualified, control_metadata = _qualify_inputs(
        qualified_inputs, native_sha, swift_sha, checkpoint, pin, require, identity)
    native_raw = pin(Path(EXPECTED['nativeReceiptPath']), native_sha, 8*MIB)
    native = json.loads(native_raw)
    require(native == native_qualified['native'] and
            native['status'] == 'PROVISIONAL_NATIVE117_REQUIRES_EXACT_FINAL_RETENTION_GATE' and
            native_qualified['qualifiedOutcome']['status'] == NATIVE_PASS and
            native_qualified['qualifiedOutcome']['terminalReceiptQualified'] is True and
            native_qualified['qualifiedOutcome']['qualifiedByOriginalSuccessfulJobAndLastStdout'] is True and
            native_qualified['qualifiedOutcome']['nativeAcceptanceFromPrimaryOrTerminalAlone'] is False and
            native['errors'] == native['completionErrors'] == [] and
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
            native['environment']['GOCACHE'] == EXPECTED['nativeCacheView'] and
            native['overlayBuildEnvironment']['GOCACHE'] == EXPECTED['nativeCacheView'] and
            native['goToolchain']['actualEnvironment']['GOCACHE'] == EXPECTED['historicalMetadataCachePath'] and
            native['buildCacheOrigin'] == EXPECTED['buildCacheOrigin'] and
            native['buildCacheOwnerUnchanged'] is True and
            native['buildCacheOrigin']['physicalOwner'] == EXPECTED['physicalOwner'] and
            native['resourcePolicy']['sharedCacheGrowthCapBytes'] == 64*MIB and
            type(native['sharedCacheAllocatedBefore']) is int and native['sharedCacheAllocatedBefore'] >= 0 and
            type(native['sampledSharedCacheGrowthPeakBytes']) is int and
            0 <= native['sampledSharedCacheGrowthPeakBytes'] < 64*MIB,
            'actual current E controller, explicit cache owner and strict original64MiB growth policy')
    swift_raw = pin(Path(EXPECTED['swiftReceiptPath']), swift_sha, 8*MIB)
    swift = json.loads(swift_raw)
    require(swift == swift_qualified['swift'] and
            swift['status'] == 'PROVISIONAL_SWIFT23_REQUIRES_EXACT_FINAL_RETENTION_GATE' and
            swift_qualified['qualifiedOutcome']['status'] == SWIFT_PASS and
            swift_qualified['qualifiedOutcome']['terminalReceiptQualified'] is True and
            swift_qualified['qualifiedOutcome']['qualifiedByOriginalSuccessfulJobAndLastStdout'] is True and
            swift_qualified['qualifiedOutcome']['swiftAcceptanceFromPrimaryOrTerminalAlone'] is False and
            swift['native11QualifiedOutcome'] == native_qualified['qualifiedOutcome'] and
            swift['native11OriginalPrimaryStatus'] == native['status'] and
            swift['nativeQualificationReused']['verifiedLogicalCommandCount'] == 16 and
            swift['nativeQualificationReused']['originalWrapperCommandRowsUnchanged'] is True and
            swift['errors'] == swift['completionErrors'] == [] and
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
                {key: swift_source[key] for key in ('bytes', 'sha256')} and
            swift['nativeBuildCacheOrigin'] == EXPECTED['buildCacheOrigin'],
            'actual exact executing Swift release controller and the same explicit native cache origin')
    result['ECacheRelease'] = {
        'protocol': 'pinkha-native117-swift23-original-jobs-cache-release-admission-v4',
        'nativeReceipt': dict(path=EXPECTED['nativeReceiptPath'], **identity(native_raw)),
        'swiftReceipt': dict(path=EXPECTED['swiftReceiptPath'], **identity(swift_raw)),
        'nativeController': native_source, 'swiftController': swift_source,
        'nativePrimaryStatusPreserved': native['status'], 'swiftPrimaryStatusPreserved': swift['status'],
        'nativeQualifiedOutcome': native_qualified['qualifiedOutcome'],
        'swiftQualifiedOutcome': swift_qualified['qualifiedOutcome'],
        'nativeReadonlyAudit': native_qualified['readonlyAudit'],
        'swiftReadonlyAudit': swift_qualified['readonlyAudit'],
        'nativeFailedLowerQualification': native_qualified['failedLowerQualification'],
        'readonlyControlMetadataCount': len(control_metadata),
        'nativeVerifiedLogicalCommandCount': len(native_qualified['verifiedLogicalCommands']),
        'nativeActualWrapperCommandRowsUnchanged': True,
        'qualifiedOriginalJobsRequired': True, 'primaryOrTerminalAloneIsAcceptance': False,
        'currentProducerCacheView': EXPECTED['nativeCacheView'],
        'consumerPrivateOverlayOrPlainCopyReuseGranted': False,
        'actualNewNativeEvents': 97, 'retainedNativeEvents': 20, 'actualNativeEvents': 117,
        'actualSwiftMethods': 23, 'newNativeCommands': 16, 'retainedNativeCommandRows': 3,
        'allRecordedGroupsNormallyClosed': True, 'historicalProcessIDsProbedOrSignaled': False,
        'physicalCache': EXPECTED['path'], 'newNBaselineRequired': True,
        'qualifiedECacheOwner': EXPECTED['physicalOwner'],
        'buildCacheOrigin': EXPECTED['buildCacheOrigin'],
        'historicalMetadataCachePath': EXPECTED['historicalMetadataCachePath'],
        'fullReusableNanosecondCacheBaselineClaimedByE': False,
        'rootOwnershipReleaseIsSeparateCallerPrerequisite': True,
        'native7FailurePreserved': EXPECTED['historicalNative7FailurePreserved']}
    checkpoint()
    return control_metadata
