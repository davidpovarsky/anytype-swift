import copy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent
before = (ROOT / 'before/spec.json').read_bytes()
value = json.loads(before)
assert before == (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode()
original = copy.deepcopy(value)
operations = []


def ref(path):
    raw = Path(path).read_bytes()
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'gitBlob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def replace(path, after):
    parent = value
    for key in path[:-1]:
        parent = parent[key]
    name = path[-1]
    exists = name in parent
    old = copy.deepcopy(parent.get(name))
    if exists and old == after:
        return
    operations.append({'path': path, 'beforePresent': exists, 'before': old,
                       'after': copy.deepcopy(after), 'parentKeyOrderBefore': list(parent)})
    parent[name] = copy.deepcopy(after)
    operations[-1]['parentKeyOrderAfter'] = list(parent)


source_cause = BASE / 'companion_run46432367634/attempt2/source-cause'
producer_files = {
    'Scripts/Runtime/prepare-runtime-host-sdk-mini-composition.sh': source_cause / 'prepare-runtime-host-sdk-mini-composition.sh',
    'Scripts/Runtime/host_test_proof_sdk_mini.py': source_cause / 'host_test_proof_sdk_mini.py',
    'Scripts/Runtime/runtime_host_archive.py': source_cause / 'runtime_host_archive.py',
    'Scripts/MiniApps/stage-sdk.mjs': source_cause / 'stage-sdk.mjs',
    'Scripts/Audit/audit-miniapp-sdk.mjs': source_cause / 'audit-miniapp-sdk.mjs',
    'Scripts/Audit/audit_miniapp_reachability.py': source_cause / 'audit_miniapp_reachability.py',
    'Scripts/SDK/native_artifacts.py': BASE / 'adapter_acceptance1/app-inputs-basis1/old/Scripts/SDK/native_artifacts.py',
}
producers = {name: ref(path) for name, path in producer_files.items()}
originals = ROOT / 'originals'
for name, path in producer_files.items():
    target = originals / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(path.read_bytes())

old_actual = BASE / 'companion_run46417764890/originals/app-split-evidence'
catalog_path = old_actual / 'preparation-original-46312010544/app-split-evidence/prepared-native/native-artifacts.json'
catalog = json.loads(catalog_path.read_bytes())
assert ref(catalog_path)['gitBlob'] == '4e35a7eed958b03bbd817208263dbc9f1161eb2d'
signature_path = old_actual / 'preparation-original-46312010544/app-split-evidence/current-installed-native-signatures.json'
signatures = json.loads(signature_path.read_bytes())
signed = sorted(row['target'] for row in signatures if row['signaturePresent'])
assert len(signed) == 10
old_restore_path = old_actual / 'composition-restore.receipt.json'
old_restore = json.loads(old_restore_path.read_bytes())
assert old_restore['status'] == 'PASS_CURRENT_PREPARATION_REUSE' and len(old_restore['commands']) == 55
old_host_receipt = old_actual / 'preparation-original-46312010544/app-split-evidence/host191-original-46291525373/app-split-evidence/composition-prepare.receipt.json'
host_receipt = json.loads(old_host_receipt.read_bytes())
old_host_commands = [row for row in host_receipt['commands']
                     if row['argv'] == ['bash', 'Scripts/Runtime/prepare-runtime-host-sdk-mini-composition.sh']]
assert len(old_host_commands) == 1 and old_host_commands[0]['exitCode'] == 0 and old_host_commands[0]['closed'] is True
host_command = old_host_commands[0]
failed_root = BASE / 'companion_run46432367634/attempt2/originals/app-split-evidence'
failure_log = failed_root / 'composition-restore-original-current-catalog-install.log'
failure_command = failed_root / 'composition-restore-original-current-catalog-install.command.json'
failure_receipt = failed_root / 'composition-restore.receipt.json'
failure_message = failure_log.read_text()
assert failure_message == 'Hanlin native artifacts: Node Host support differs from pinned source: MiniApp SDK differs from current host source inputs\n'
failed = json.loads(failure_receipt.read_bytes())
assert failed['status'] == 'FAIL' and len(failed['commands']) == 40

refresh = {
    'schema': 'hanlin-original-host-sdk-refresh-v1',
    'status': 'SOURCE_PREPARED_CURRENT_EXECUTION_NOT_RUN',
    'source': {'commit': '48a0f040c6fa9c63c6c81946dee8586da55b3339',
               'tree': '61b2df3697b4445570d6b6a6b5222be0d71e257f',
               'parent': '19a2914573ae281f2cb41510abd78e4543d63734'},
    'currentChangedPaths': ['.github/workflows/validate-app-split.yml',
                           'Scripts/ProductSplit/sdk_mini_composition.py',
                           'Scripts/ProductSplit/sdk_mini_composition_inputs.json',
                           'Scripts/Runtime/current_preparation_reuse.py'],
    'originalFailure': {
        'repository': 'davidpovarsky/hanlin-ai', 'runID': '46432367634', 'runAttempt': '2',
        'jobID': 141926850489, 'status': 'FAIL', 'message': failure_message,
        'directCommands': 40, 'first39ExitCode': 0, 'failingCommandExitCode': 1,
        'failingCommandSeconds': 40.796846, 'allKnownAndWitnessedClosed': True,
        'currentHostTestsExecuted': 0, 'focusedTestsExecuted': 0, 'pairedTestsExecuted': 0,
        'companionProduct': None,
        'wholeReceipt': ref(failure_receipt), 'wholeCommand': ref(failure_command),
        'wholeLog': ref(failure_log),
        'custodyHandoffGit': '1ec51d4842ef286995df31ddaebd889f76cdc741',
        'custodyIndexGit': 'e2bd835171a8325cd820df00133c31a1005074b9',
        'wholeArtifact': {'id': 15391341694, 'bytes': 234571203,
            'sha256': '0fbf3a0c565adfcf9a00992cb47d8716e1ee9a2fd679746acc44eb9c910a44c4'},
        'attempt1': {'jobID': 141895213702, 'runnerID': 0, 'steps': 0, 'artifacts': 0,
                     'status': 'CANCELLED_BEFORE_RUNNER_NO_PREPARATION_CREDIT'}},
    'originalProducers': producers,
    'counts': {'host': 191, 'lifecycle': 7, 'relocatedCLI': 1},
    'hostMaximumSeconds': 3600,
    'actualPriorFreshHost': {
        'runID': '46291525373', 'sourceCommit': '2aeabcff4035ae1c2b2171a884e977faea7005c5',
        'wholeReceipt': ref(old_host_receipt), 'argv': host_command['argv'],
        'timeoutSeconds': host_command['timeoutSeconds'], 'startedUnix': host_command['startedUnix'],
        'finishedUnix': host_command['finishedUnix'], 'elapsedSeconds': host_command['finishedUnix'] - host_command['startedUnix'],
        'exitCode': host_command['exitCode'], 'closed': host_command['closed'],
        'scope': 'Original fresh Host timing and command provenance; not current execution credit'},
    'sdkSourceInputCount': 404,
    'changedProductionInputPaths': [row['path'] for row in value['preparationEvidenceReuse']['sharedAssistantSourceCorrection']['rows']],
    'genuinelyRegeneratedDocumentPaths': value['generatedEffectiveInputs']['preparedDocumentationPaths'],
    'unchangedSDKInputsOutsideThesePathsRequired': True,
    'regeneratedArchiveTargets': ['HanlinNodeHostSupport'],
    'reusedArchiveTargets': sorted(row['target'] for row in catalog['artifacts'] + catalog['supportArtifacts']
                                  if row['target'] != 'HanlinNodeHostSupport'),
    'nativeInputSHA256': value['nativeInputs'],
    'signedTargets': signed,
    'originalSignatureMembership': ref(signature_path),
    'nativeCompilerReceiptRetention': {
        'status': 'NOT_READ_IN_CURRENT_SUCCESSOR',
        'phase': 'After original native14-plus-support and NodeMobile-only installs; before fresh Host',
        'newOwnerCalls': 0, 'newAssetDownloads': 0, 'frameworkBuilds': 0,
        'perFileMaximumBytes': 65536,
        'producerSource': {'path': 'Scripts/Expo/build-original-expo-source.mjs',
                           **ref(BASE / 'expo_abi_plan1/originals/build-original-expo-source.mjs')},
        'rows': [
            {'target': 'ExpoUI', 'path': 'Packages/HanlinExpoRuntime/Artifacts/ExpoUI.xcframework/.source-build-receipt.json',
             'bytes': 1333, 'sha256': 'e3c85dacbb839c7996413cabf171a928550aba702071bad84b496d0ab2e2dddb'},
            {'target': 'ExpoAsset', 'path': 'Packages/HanlinExpoRuntime/Artifacts/ExpoAsset.xcframework/.source-build-receipt.json',
             'bytes': 1353, 'sha256': '3efd8378d5e3a65ceccaeb478ac127cb4c5da1e513981456ee2005402a6dc1ff'}],
        'output': 'host-refresh/native-compiler-identities.original.json',
        'wholeBodies': 'host-refresh/native-compiler-originals/<target>.source-build-receipt.json',
        'archiveWholeHashAndUniqueMemberCRCModeJoinRequired': True,
        'consumerABIOrCompilerCompatibility': 'NOT_RUN',
        'producerXcodeBeforeActualRead': 'UNKNOWN'},
    'nativeFrameworkConstruction': False,
    'applicationSDKSourceUnchanged': '9e35545895e5da16fc7f8e961ee6d42cc75e2140',
    'applicationCatalogAdoption': 'NOT_AUTHORIZED_BY_THIS_COMPANION_HOST_FINGERPRINT',
    'acceptedForeground53Replay': False, 'acceptedUnmodifiedFiveReplay': False,
    'acceptedLineageAndFourRegressionReplay': False,
    'originalHostArchiveAndProofRemainHistorical': True,
    'nativeArchiveValidationAndSignaturesUnchanged': True,
    'automaticFallbackOrBroaderNativeBuild': False,
}
replace(['ready'], False)
replace(['readinessMeaning'], 'Inactive exact direct48 child: genuine original current SDK staging and Host191/lifecycle7/CLI1/Jitless refresh for the two-source relocation; preserve nineteen native/support archive bytes, original source/signature gates, accepted foreground53/unmodified5 applicability, and literal prior failures. Root alone activates once.')
replace(['preparationEvidenceReuse', 'hostRefresh'], refresh)
for name, pin in producers.items():
    expected = {key: pin[key] for key in ('bytes', 'sha256')}
    if name in value['fixedSources']:
        assert value['fixedSources'][name] == expected
    else:
        replace(['fixedSources', name], expected)
helper_pin = ref(ROOT / 'after/helper.py')
replace(['fixedSources', 'Scripts/Runtime/current_preparation_reuse.py'],
        {key: helper_pin[key] for key in ('bytes', 'sha256')})
replace(['preparationEvidenceReuse', 'executionPlan', 'restore'],
        'Observe original fixed compiler first; authenticate exact current child48 and every original ancestor. Restore original5fa evidence and native inputs, install nineteen unchanged archives through two original selective commands, retain whole ExpoUI/ExpoAsset producer receipts, then run the unchanged genuine fresh Host producer (stage-sdk, lifecycle7, relocatedCLI1, Host191, packed Jitless). Export/verify/publish the original complete catalog, require nineteen archive records and whole bytes unchanged, perform original full installation/source/signature checks, and admit only unrelated exact foreground53/lineage/four-test evidence.')
replace(['preparationEvidenceReuse', 'executionPlan', 'lifetime'],
        'Authenticate original unmodified run46390710577 five passes, all384 source rows, exact six pins and actual current runtime; zero focused test or focused resolver executions.')
replace(['preparationEvidenceReuse', 'executionPlan', 'completedAcceptanceReplayed'], True)
replace(['preparationEvidenceReuse', 'executionPlan', 'replayScope'],
        'Only original Host191/lifecycle7/CLI1/Jitless reexecute for the genuinely changed complete404-input SDK. Foreground53, original unmodified5, lineage1 and four admission regressions are not replayed.')
replace(['currentAcceptance', 'host', 'status'], 'CURRENT_SDK_CHANGED_FRESH_ORIGINAL_HOST199_REQUIRED_NOT_RUN')
replace(['currentAcceptance', 'host', 'historicalProofReuseAllowed'], False)
replace(['currentAcceptance', 'host', 'currentRefresh'], {
    'status': 'NOT_RUN', 'sourceCommit': None, 'runID': None, 'originalHostTests': 191,
    'originalLifecycleTests': 7, 'originalRelocatedCLITests': 1, 'packedJitlessRequired': True,
    'originalHistoricalOriginAndFailedAggregatesPreserved': True,
    'whole404InputChangePolicy': 'Only the exact two Swift relocation inputs plus the four actual original generated documents; all other sourceInput hashes unchanged'})
replace(['currentAcceptance', 'widgetFixtures'],
        'Original deterministic widget generator reconstructs the exact25 declared5fa outputs; all non-document generated source/native output identities remain exact. The original fresh Host producer genuinely regenerates four documentation outputs with complete before/after/packed SDK joins. Neither reconstruction is rendering acceptance.')
for name, after in {
    'status': 'CURRENT_HOST_REFRESH_EXPORT_PUBLISH_INSTALL_NOT_RUN_NATIVE19_REUSE_REQUIRED',
    'currentHostMustExecuteFirst': True, 'currentHostReuseMustBeFullyQualifiedFirst': False,
    'currentSDKMustBeGenuinelyStaged': True,
    'currentSDKSource': 'The unchanged original stage-sdk and fresh Host producer must generate the current404-input SDK. Historical5fa packed SDK/Host remains immutable evidence; only nineteen unchanged native/support archives are reused.'}.items():
    replace(['currentAcceptance', 'runtimeArtifactPreparation', name], after)
replace(['companionContinuation', 'completedBehavioralAcceptanceReplayed'], True)
replace(['companionContinuation', 'currentHostRefreshMeaning'],
        'Original Host199 and packed Jitless require genuine execution because the current SDK fingerprint changed. This does not replay the accepted original unmodified5, foreground53, lineage1 or four admission methods. No Application9e Host/catalog compatibility is asserted.')
accounting = {
    'original19aRestoreReceipt': ref(old_restore_path), 'original19aActualCalls': 55,
    'actual48PrefixCallsBeforeFailure': 40,
    'existing19aTo48ChildDiffRetained': True,
    'newExact48ToCurrentChildDiffCalls': 1,
    'duplicateOuterToolingInstallCallsRemoved': 2,
    'originalToolingStillRunsInsideFreshHost': True,
    'partialOriginalNativeInstallCalls': 2, 'freshOriginalHostCalls': 1,
    'completeOriginalExportVerifyPublishCalls': 3,
    'extraHostMetadataVerificationOwnerCalls': 0,
    'originalBindMetadataAndFinalAdmissionVerifyUnchanged': True,
    'exactOriginalSignedRootCount': 10, 'signedTargets': signed,
    'equation': '55 + 1 - 2 + 2 + 1 + 3 = 60',
    'restorationMaximum': 60, 'lifetimeReuseMaximum': 7, 'pairedMaximum': 5,
    'totalMaximum': 72, 'originalPerOwnerCap': 80,
    'exactAncestryOperands': 36, 'checkoutFetchDepth': 17,
    'originalHostSeconds': 3600, 'globalActiveSeconds': 12480, 'jobMinutes': 210,
    'witnessedCumulativeMaximum': 2048, 'witnessedUnclosedMaximum': 512,
    'nativeCompilerReceiptReads': 2, 'receiptReadOwnerCalls': 0,
    'boundsRaised': False, 'currentRuntime': 'NOT_RUN',
}
replace(['limits', 'physicalRestorationAccounting', 'hostRefreshContinuation'], accounting)

after = (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode()
(ROOT / 'after/spec.json').write_bytes(after)
(ROOT / 'spec-operations.json').write_text(json.dumps(operations, ensure_ascii=False, indent=2) + '\n')
reverse = copy.deepcopy(value)
for op in reversed(operations):
    parent = reverse
    for key in op['path'][:-1]:
        parent = parent[key]
    name = op['path'][-1]
    assert parent[name] == op['after'] and list(parent) == op['parentKeyOrderAfter']
    if op['beforePresent']:
        parent[name] = op['before']
    else:
        del parent[name]
    assert list(parent) == op['parentKeyOrderBefore']
assert reverse == original
assert (json.dumps(reverse, ensure_ascii=False, indent=2) + '\n').encode() == before
(ROOT / 'budget-proof.json').write_text(json.dumps(accounting, indent=2) + '\n')
print(json.dumps({'typedOperations': len(operations), 'wholeInverse': 'PASS',
                  'spec': ref(ROOT / 'after/spec.json'), 'runtime': 'NOT_RUN'}))
