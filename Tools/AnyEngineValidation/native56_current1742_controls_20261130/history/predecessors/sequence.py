"""Fixed native56 four-command sequencing for a separately qualified owner.

This is an import-safe source component, not a standalone runtime controller.
The concrete pinned owner supplies a complete actual binding only after its
installed entry/self-source, physical inputs and whole retained input receipt
have been admitted. This explicit invocation boundary avoids a self-hash or
future-receipt literal cycle; no source-only boolean authorizes a child.
The owner retains all source, resource, cache, filesystem, process-retention
and final original-job qualification responsibilities.
"""
import hashlib
import json
from pathlib import Path
import time

OUTPUT = Path('/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-runtime1')
PREPARATION = Path('/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-preparation1')
SOURCES = {'ANY': OUTPUT/'source', 'SDK': OUTPUT/'source'/'.runtime-artifacts'/'sdk-source'}
CACHE = '/mnt/development/projects/caches/pinkha-w1-t2-go-cache-20261127'
BOUNDARY = PREPARATION/'native56_loopback_only.py'
COMMAND_ORDER = ('sdk-object34', 'sdk-crdt13', 'any-editor6', 'any-migrationnative3')
COMMANDS = json.loads("{\"sdk-object34\":{\"id\":\"sdk-object34\",\"moduleContext\":\"SDK\",\"package\":\"github.com/anyproto/any-sync-sdk/internal/object\",\"parents\":[\"TestStructuralEditorEpochSignedReservationAndCurrentProjection\",\"TestStructuralEditorEpochLostAppendReplyRetainsFirstEnvelope\",\"TestStructuralEditorEpochColdReaderUsesHistoricalAuthority\",\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar\",\"TestStructuralEditorEpochAndGroupsRefuseGenericMutationRoutes\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch\",\"TestStructuralEditorNativeGroupsKeepSemanticLineageThroughInverse\",\"TestStructuralEditorNativeSemanticVetoRejectsWholeSignedGroup\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree\",\"TestStructuralEditorNativeCompressedGroupRefusesBeforeCodec\",\"TestStructuralEditorNativePermanentDeleteStillWins\",\"TestStructuralEditorNativeSnapshotGroupEnvelopeIsRefused\",\"TestStructuralEditorNativeGroupNonrootSnapshotBaseIsRefused\",\"TestStructuralEditorInverseSourceOwnsExactReceiptWithoutLocalWriter\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects\"],\"children\":[\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar/changed-before-prepare\",\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar/changed-after-prepare\",\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar/old-operation-id\",\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar/root-is-not-seed\",\"TestStructuralEditorEpochAndGroupsRefuseGenericMutationRoutes/epoch-control\",\"TestStructuralEditorEpochAndGroupsRefuseGenericMutationRoutes/versioned-group\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch/author\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch/seed-checkpoint\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch/foreign-data-type\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch/competing-epoch\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree/legacy-header\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree/foreign-header\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree/wrong-grammar\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree/wrong-epoch\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/missing-receipt\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/epoch-is-not-group\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/wrong-kind\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/redo-of-structural\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/cancelled\"],\"runRegexp\":\"^(TestStructuralEditorEpochSignedReservationAndCurrentProjection|TestStructuralEditorEpochLostAppendReplyRetainsFirstEnvelope|TestStructuralEditorEpochColdReaderUsesHistoricalAuthority|TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar|TestStructuralEditorEpochAndGroupsRefuseGenericMutationRoutes|TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch|TestStructuralEditorNativeGroupsKeepSemanticLineageThroughInverse|TestStructuralEditorNativeSemanticVetoRejectsWholeSignedGroup|TestStructuralEditorNativeHeaderBodyAndEpochMustAgree|TestStructuralEditorNativeCompressedGroupRefusesBeforeCodec|TestStructuralEditorNativePermanentDeleteStillWins|TestStructuralEditorNativeSnapshotGroupEnvelopeIsRefused|TestStructuralEditorNativeGroupNonrootSnapshotBaseIsRefused|TestStructuralEditorInverseSourceOwnsExactReceiptWithoutLocalWriter|TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects)$\",\"cohorts\":[{\"name\":\"native27\",\"parents\":[\"TestStructuralEditorEpochSignedReservationAndCurrentProjection\",\"TestStructuralEditorEpochLostAppendReplyRetainsFirstEnvelope\",\"TestStructuralEditorEpochColdReaderUsesHistoricalAuthority\",\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar\",\"TestStructuralEditorEpochAndGroupsRefuseGenericMutationRoutes\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch\",\"TestStructuralEditorNativeGroupsKeepSemanticLineageThroughInverse\",\"TestStructuralEditorNativeSemanticVetoRejectsWholeSignedGroup\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree\",\"TestStructuralEditorNativeCompressedGroupRefusesBeforeCodec\",\"TestStructuralEditorNativePermanentDeleteStillWins\",\"TestStructuralEditorNativeSnapshotGroupEnvelopeIsRefused\",\"TestStructuralEditorNativeGroupNonrootSnapshotBaseIsRefused\"],\"children\":[\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar/changed-before-prepare\",\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar/changed-after-prepare\",\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar/old-operation-id\",\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar/root-is-not-seed\",\"TestStructuralEditorEpochAndGroupsRefuseGenericMutationRoutes/epoch-control\",\"TestStructuralEditorEpochAndGroupsRefuseGenericMutationRoutes/versioned-group\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch/author\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch/seed-checkpoint\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch/foreign-data-type\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch/competing-epoch\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree/legacy-header\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree/foreign-header\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree/wrong-grammar\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree/wrong-epoch\"],\"eventCount\":27,\"selectionAuthority\":\"fff02472bba4d7c7bdd0abe7218edd77fa15c8e9\"},{\"name\":\"inverse7\",\"parents\":[\"TestStructuralEditorInverseSourceOwnsExactReceiptWithoutLocalWriter\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects\"],\"children\":[\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/missing-receipt\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/epoch-is-not-group\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/wrong-kind\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/redo-of-structural\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/cancelled\"],\"eventCount\":7,\"selectionAuthority\":\"5864f79a1124e092fc4785468db725c651839616\"}]},\"sdk-crdt13\":{\"id\":\"sdk-crdt13\",\"moduleContext\":\"SDK\",\"package\":\"github.com/anyproto/any-sync-sdk/internal/crdt\",\"parents\":[\"TestEditorReplayProjectionCannotAdoptReadAheadCachePosition\",\"TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger\",\"TestEditorReplayProjectionExactFloat64MetadataBoundary\",\"TestEditorLifecycleRefusesUnsupportedHistoricalCounterDomain\"],\"children\":[\"TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata/metadata-after-write\",\"TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata/position-moved-after-cells\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger/stale-position\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger/unknown-trigger\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger/bad-parent\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger/ambient-write\",\"TestEditorLifecycleRefusesUnsupportedHistoricalCounterDomain/add-seq\",\"TestEditorLifecycleRefusesUnsupportedHistoricalCounterDomain/apply-seq\"],\"runRegexp\":\"^(TestEditorReplayProjectionCannotAdoptReadAheadCachePosition|TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata|TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger|TestEditorReplayProjectionExactFloat64MetadataBoundary|TestEditorLifecycleRefusesUnsupportedHistoricalCounterDomain)$\",\"cohorts\":[{\"name\":\"numeric13\",\"parents\":[\"TestEditorReplayProjectionCannotAdoptReadAheadCachePosition\",\"TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger\",\"TestEditorReplayProjectionExactFloat64MetadataBoundary\",\"TestEditorLifecycleRefusesUnsupportedHistoricalCounterDomain\"],\"children\":[\"TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata/metadata-after-write\",\"TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata/position-moved-after-cells\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger/stale-position\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger/unknown-trigger\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger/bad-parent\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger/ambient-write\",\"TestEditorLifecycleRefusesUnsupportedHistoricalCounterDomain/add-seq\",\"TestEditorLifecycleRefusesUnsupportedHistoricalCounterDomain/apply-seq\"],\"eventCount\":13,\"selectionAuthority\":\"ff741ec87af0affa972cb2d4a74847de1148a452\"}]},\"any-editor6\":{\"id\":\"any-editor6\",\"moduleContext\":\"ANY\",\"package\":\"github.com/anyproto/any/internal/editor\",\"parents\":[\"TestStructuralLegacyReplayUsesActualStatelessEditor\"],\"children\":[\"TestStructuralLegacyReplayUsesActualStatelessEditor/native-valid\",\"TestStructuralLegacyReplayUsesActualStatelessEditor/empty-position\",\"TestStructuralLegacyReplayUsesActualStatelessEditor/unknown-root\",\"TestStructuralLegacyReplayUsesActualStatelessEditor/reserved-metadata\",\"TestStructuralLegacyReplayUsesActualStatelessEditor/ordinary-tombstone\"],\"runRegexp\":\"^(TestStructuralLegacyReplayUsesActualStatelessEditor)$\",\"cohorts\":[{\"name\":\"ANY-clone6\",\"parents\":[\"TestStructuralLegacyReplayUsesActualStatelessEditor\"],\"children\":[\"TestStructuralLegacyReplayUsesActualStatelessEditor/native-valid\",\"TestStructuralLegacyReplayUsesActualStatelessEditor/empty-position\",\"TestStructuralLegacyReplayUsesActualStatelessEditor/unknown-root\",\"TestStructuralLegacyReplayUsesActualStatelessEditor/reserved-metadata\",\"TestStructuralLegacyReplayUsesActualStatelessEditor/ordinary-tombstone\"],\"eventCount\":6,\"selectionAuthority\":\"a6610c91aea1a4b69f52f4b3dc1bfc9a3d19ce13\"}]},\"any-migrationnative3\":{\"id\":\"any-migrationnative3\",\"moduleContext\":\"ANY\",\"package\":\"github.com/anyproto/any/internal/pinkha/migrationnative\",\"parents\":[\"TestStructuralEditorInverseServiceBuildsDurableUndoRedoAcrossColdStore\",\"TestStructuralEditorInverseServiceKeepsReceiptGuardsAndPreservesNewerField\",\"TestStructuralEditorInverseServiceCannotRestorePermanentNativeTarget\"],\"children\":[],\"runRegexp\":\"^(TestStructuralEditorInverseServiceBuildsDurableUndoRedoAcrossColdStore|TestStructuralEditorInverseServiceKeepsReceiptGuardsAndPreservesNewerField|TestStructuralEditorInverseServiceCannotRestorePermanentNativeTarget)$\",\"cohorts\":[{\"name\":\"ANY-inverse3\",\"parents\":[\"TestStructuralEditorInverseServiceBuildsDurableUndoRedoAcrossColdStore\",\"TestStructuralEditorInverseServiceKeepsReceiptGuardsAndPreservesNewerField\",\"TestStructuralEditorInverseServiceCannotRestorePermanentNativeTarget\"],\"children\":[],\"eventCount\":3,\"selectionAuthority\":\"5864f79a1124e092fc4785468db725c651839616\"}]}}")
CONTROL_PINS = json.loads("{\"f9\":{\"gitBlob\":\"e2155f395e5839ba0f8ed41e1057b9a228415f2c\",\"bytes\":9527,\"sha256\":\"f9de18c0fdc879ff916ba34e9afa0da9d6b91444eebfa1e5a8d6a50d3523ca56\"},\"ledger\":{\"gitBlob\":\"5898454b195e54d1a73135677de641c4704c1a61\",\"bytes\":33604,\"sha256\":\"9ad5add0c8db650dcd1a592740f154b45bc5c00a086577f17f29d14f31756edb\"},\"loopback\":{\"gitBlob\":\"f85bdf2f1166488a48a21e61bf50193a51ee87fe\",\"bytes\":36759,\"sha256\":\"771781166fa9a4be787043f5452f0fdb76db373211e6eb521c76fefb28bf590a\"},\"release\":{\"gitBlob\":\"0bf7b2b14ee4a2816a08d79848511602793a328f\",\"bytes\":29068,\"sha256\":\"c57d37febde29593f0bf0c6e2d262c8309fa71cfcb7c286b3c971e9c32ad5855\"},\"metadataController\":{\"gitBlob\":\"dbd35b6e0a2153685d52e40fa037d18ed68b4393\",\"bytes\":61900,\"sha256\":\"cfbf10919de2b9803bea1f46d3e5b6bfdb34fde2d6bc12f5256618c748ba17a4\"},\"metadataPacket\":{\"gitBlob\":\"43e3dcf3f58c33d2b329087d581c166bed9ec6ab\",\"bytes\":2091019,\"sha256\":\"12bfd264d375e26a1b2a41828c98edc4d0d0346afdeb0b6c21c4602f700644df\"},\"modelBinding\":{\"gitBlob\":\"b17d07b9ac1a1c0099c5b1cc7cdd54988b65ba9e\",\"bytes\":54651,\"sha256\":\"a683c98d0197a71904b05f5ae093c9ccc6a17174a8d2d6aae003a4657a20838a\"}}")
SOURCE_MAPS = json.loads("{\"combined\":{\"gitBlob\":\"b7fd27ae1e4dc17371d609f35ab0e26a17aa4492\",\"bytes\":393850,\"sha256\":\"7b5c94e607f51234d0841103d07d66d8770c3fe2bb109e661a9bdd44d796b7f2\"},\"SDK\":{\"gitBlob\":\"99c640567edea4134e0bea3eae2460353eb1e9b1\",\"bytes\":164235,\"sha256\":\"beaab7a0f5f97d1dbcb3e0cbb526663ffc652c4df22fb0a8ac18c12773963425\"},\"original\":{\"gitBlob\":\"1bb7c086f3d28a8e7c2aedee26656a2ba40b71b3\",\"bytes\":369957,\"sha256\":\"3552d6f65350c1eba2e9763c7f9a9daa64ada0335f64020ad585fff4a0e286e4\"}}")
RESOURCE_POLICY = json.loads("{\"rootFloorBytes\":2147483648,\"developmentFloorBytes\":536870912,\"rootAdmissionReserveBytes\":33554432,\"developmentAdmissionReserveBytes\":1207959552,\"ownedOutputCapBytes\":671088640,\"observedSharedCacheGrowthCapBytes\":536870912,\"mainSeconds\":900,\"finalSeconds\":90,\"outerSeconds\":1050,\"goMemoryLimit\":\"1GiB\",\"goWorkers\":2,\"memoryAdmissionBytes\":3221225472,\"allocationCensusMinimumIntervalSeconds\":1,\"originalLogsCapBytes\":16777216,\"estimateOnlyNotMeasuredNewPeak\":true,\"estimateBasis\":\"Numeric limits are unchanged from current N24 attempt2. The combined64 plus accepted queue source/product peak on the separately released exact E cache is unmeasured. The original limits stop the run; no cache-hit or capacity sufficiency is assumed.\"}")
LOG_CAP = 16 * 1024 * 1024
MAIN_SECONDS, FINAL_SECONDS, OUTER_SECONDS = 900, 90, 1050
COMMAND_SECONDS = 450
MODEL_PINS = json.loads("{\"SDK\":{\"gitBlob\":\"d8a7ef37e08b446ede5ba8fca8869176a39ab022\",\"bytes\":4305992,\"sha256\":\"308579d30c5a58265af8430e0bef4fa7b115c8efac91ea799b4c765620d5876e\"},\"ANY\":{\"gitBlob\":\"52e907037d00b86916b339eaee6929fd47d6cf5e\",\"bytes\":6385075,\"sha256\":\"c67c40297a046638989c04e637cb5b2f4c92b3f664a3dce4a09a522391aacab3\"}}")
MODEL_METADATA_QUALIFICATION = json.loads("{\"gitBlob\":\"d2dd2848d5fdbb835bac7bfca182eb35f7fdcd7d\",\"bytes\":340750,\"sha256\":\"f33cb4a65f69a7c69dde615df5c11c75c092cd3c25d146c29df4b62a2c5da81b\"}")
COMMAND_MODEL_IDENTITIES = json.loads("{\"sdk-object34\":{\"packages\":590,\"sha256\":\"acda2f3045c5ec22ce808b96b9c320a02d07f513cd90a277e58d1f0676512d8d\"},\"sdk-crdt13\":{\"packages\":275,\"sha256\":\"dc3d13264f2440782230b5aed31acf6ae3e7d06e1086d51d145b0f6c8af84db6\"},\"any-editor6\":{\"packages\":444,\"sha256\":\"360effb2d4747747788de3275a4da0ef4e22170b52c7e29e171a914bb69cc6af\"},\"any-migrationnative3\":{\"packages\":934,\"sha256\":\"72bce329130e6efd01a4b53647d1843183b0009731797b96001b8d4e740474d9\"}}")
# Actual bindings are supplied only at run_bound_commands after owner admission.
_ENTERED = False


def need(value, message):
    if not value:
        raise RuntimeError(message)


def _pin(value):
    need(type(value) is dict and set(value) == {'gitBlob', 'bytes', 'sha256'},
         'closed independently qualified whole-body pin')
    need(type(value['bytes']) is int and 0 < value['bytes'] <= 64 * 1024 * 1024,
         'bounded whole-body pin length')
    for key, count in (('gitBlob', 40), ('sha256', 64)):
        text = value[key]
        need(type(text) is str and len(text) == count and
             all(character in '0123456789abcdef' for character in text),
             'exact lowercase whole-body digest')
    return value


def _path_pin(value, basename):
    need(type(value) is dict and set(value) == {'path', 'pin'},
         'closed actual executable path and whole-body pin')
    path = value['path']
    need(type(path) is str and 0 < len(path) <= 4096 and path.startswith('/') and
         str(Path(path)) == path and '..' not in Path(path).parts and
         '\\' not in path and '\0' not in path and Path(path).name == basename,
         'one actual canonical pinned executable')
    _pin(value['pin'])
    return value


def _bound_inputs(binding):
    need(type(binding) is dict,
         'native56 actual metadata/model/GNU/input/release/owner binding is absent')
    need(set(binding) == {
        'schema', 'metadataQualification', 'inputQualification',
        'gnuQualification', 'nativeSwiftReleaseQualification',
        'rootOwnershipRelease', 'ownerSource', 'moduleModels',
        'controlPins', 'sourceMaps', 'driver', 'python', 'resourcePolicy'},
        'closed actual native56 binding fields')
    need(binding['schema'] == 'pinkha-native56-actual-runtime-binding-v1',
         'exact native56 binding schema')
    for key in ('metadataQualification', 'inputQualification', 'gnuQualification',
                'nativeSwiftReleaseQualification', 'rootOwnershipRelease', 'ownerSource'):
        _pin(binding[key])
    need(binding['metadataQualification'] == MODEL_METADATA_QUALIFICATION,
         'the exact successful native56 metadata qualification, without runtime promotion')
    need(binding['controlPins'] == CONTROL_PINS and
         binding['sourceMaps'] == SOURCE_MAPS and
         binding['resourcePolicy'] == RESOURCE_POLICY,
         'unchanged exact controls/maps/original broad-policy envelope')
    _path_pin(binding['driver'], 'go')
    _path_pin(binding['python'], 'python3')
    need(type(binding['moduleModels']) is dict and
         set(binding['moduleModels']) == {'SDK', 'ANY'},
         'two independently admitted original main-module contexts')
    for context in ('SDK', 'ANY'):
        row = binding['moduleModels'][context]
        need(type(row) is dict and set(row) == {'pin', 'exactImportPaths'},
             'closed actual module-specific model')
        _pin(row['pin'])
        need(row['pin'] == MODEL_PINS[context],
             'exact immutable current SDK/ANY compiler-model bytes')
        identities = row['exactImportPaths']
        need(type(identities) is list and 0 < len(identities) <= 1024 and
             all(type(value) is str and 0 < len(value) <= 4096 and '\0' not in value
                 for value in identities) and
             identities == sorted(set(identities)),
             'bounded exact ordinary and synthetic current import identities')
        for command in COMMANDS.values():
            if command['moduleContext'] != context:
                continue
            target = command['package']
            need(target in identities and target+' ['+target+'.test]' in identities and
                 target+'.test' in identities,
                 'selected target and real internal-test/generated-main variants')
    return binding


def _logical_argv(binding, spec):
    return [binding['driver']['path'], 'test', '-json', '-x', '-work',
            '-count=1', '-p', '2', '-parallel=1', '-timeout=420s',
            '-run', spec['runRegexp'], spec['package']]


def _owned_argv(binding, command_id, logical):
    receipt = OUTPUT/('loopback-'+command_id+'.json')
    return [binding['python']['path'], '-I', '-B', str(BOUNDARY),
            '--driver-bytes', str(binding['driver']['pin']['bytes']),
            '--driver-sha256', binding['driver']['pin']['sha256'],
            '--command', command_id, '--receipt', str(receipt),
            '--exec', *logical]


def _environment(owner_environment):
    need(type(owner_environment) is dict and len(owner_environment) <= 256 and
         all(type(key) is str and type(value) is str for key, value in owner_environment.items()) and
         sum(len(key)+len(value) for key, value in owner_environment.items()) <= 65536,
         'bounded owner-qualified environment')
    required = {
        'GOTOOLCHAIN': 'local', 'GOPROXY': 'off', 'GOSUMDB': 'off', 'GOWORK': 'off',
        'GOFLAGS': '-mod=readonly', 'GOCACHE': CACHE, 'GOMODCACHE': '/root/go/pkg/mod',
        'TMPDIR': str(OUTPUT/'fixtures'), 'GOTMPDIR': str(OUTPUT/'temporary'),
        'CGO_ENABLED': '1', 'GOMAXPROCS': '2', 'GOMEMLIMIT': '1GiB',
        'CC': '/usr/bin/aarch64-linux-gnu-gcc-13', 'GOENV': 'off',
        'GOROOT': '/mnt/development/toolchains/go1.27.4/go',
        'GOOS': 'linux', 'GOARCH': 'arm64',
        'PINKHA_FRESH_FILES_FIXTURE_ROOT': str(OUTPUT/'fixtures'),
    }
    need(all(owner_environment.get(key) == value for key, value in required.items()) and
         not any(key.startswith(('LD_', 'DYLD_', 'PYTHONPATH', 'PYTHONHOME')) or
                 key.lower().endswith('_proxy') or
                 (key.startswith('CGO_') and key != 'CGO_ENABLED') for key in owner_environment),
         'original no-download environment and admitted GNU settings without injection')
    return dict(owner_environment)


def _normal(row):
    return (type(row) is dict and row.get('exitCode') == 0 and
            row.get('stopReason') is None and row.get('processGroupAbsent') is True and
            row.get('forcedCleanup') is False and row.get('signals') == [] and
            row.get('cleanupErrors') == [] and not row.get('retentionError') and
            not row.get('originalError'))


def run_bound_commands(owner, f9, event_ledger, binding):
    """Run once through actual f9 after the bound owner's complete admission.

    owner is a separately frozen/pinned controller interface, never an arbitrary
    callback object supplied by a user. Its required semantics are described by
    this source's contract; no dictionary flag is a replacement for its actual
    source/input/GNU/release/resource and physical-ownership checks.
    """
    global _ENTERED
    binding = _bound_inputs(binding)  # First: validate the complete actual invocation binding.
    need(not _ENTERED, 'one native56 sequence entry; no retry or output reuse')
    _ENTERED = True
    began = time.monotonic()
    need(type(owner.main_deadline) in (int, float) and
         0 < owner.main_deadline-began <= MAIN_SECONDS,
         'inherit the already-running original main deadline without resetting it')
    main_deadline = owner.main_deadline
    need(owner.source_pin == binding['ownerSource'] and
         owner.control_pins == CONTROL_PINS and owner.resource_policy == RESOURCE_POLICY and
         owner.output == OUTPUT and owner.preparation == PREPARATION,
         'the separately qualified exact owner/control/resource interface')
    need(event_ledger.COMMANDS == COMMANDS and callable(event_ledger.qualify_events_and_trace) and
         callable(event_ledger.native_cgo_context) and
         callable(f9.run) and type(owner.processes) is list and not owner.processes,
         'exact four-command ledger and one empty original f9 ownership ledger')
    need(all(callable(getattr(owner, name, None)) for name in (
        'assert_invocation_binding', 'guard',
        'qualified_model_packages', 'qualified_command_packages',
        'recheck_command_inputs', 'persist_command',
        'read_original_log', 'qualify_loopback_receipt', 'qualify_complete_build_trace',
        'retain_command_evidence', 'recheck_all_inputs_and_source')),
        'all source-bound owner admission/audit/retention hooks exist before any effect')

    def deadline():
        need(time.monotonic() < main_deadline, 'original native56 main deadline')

    deadline()
    # The actual owner has already completed original-job/release admission,
    # source staging, the private mount transition and current input closure.
    # It now rejoins this exact binding to its physically retained, complete
    # input receipt and installed self-source. A dictionary flag is insufficient.
    need(owner.assert_invocation_binding(binding) is None,
         'actual completed owner input receipt and single invocation boundary')
    deadline()
    owner.guard(admission=True, force=True)
    owner.guard(force=True)
    environment = _environment(owner.environment)
    results = []

    def observe():
        try:
            deadline()
            owner.guard()
            return None
        except BaseException as error:
            return type(error).__name__+': '+str(error)

    for command_id in COMMAND_ORDER:
        deadline()
        need(len(results) == len(owner.processes) and
             all(_normal(row) for row in owner.processes),
             'all earlier owned groups already normally closed before next command')
        spec = COMMANDS[command_id]
        context = spec['moduleContext']
        model = binding['moduleModels'][context]
        # Owner must read/hash the exact model and confirm its identities. This
        # comparison never strips a synthetic suffix or crosses module contexts.
        actual_identities = owner.qualified_model_packages(context, model['pin'])
        need(type(actual_identities) is frozenset and
             actual_identities == frozenset(model['exactImportPaths']),
             'actual exact variant set from this whole qualified module model')
        command_identities = owner.qualified_command_packages(command_id, model['pin'])
        identity_expectation = COMMAND_MODEL_IDENTITIES[command_id]
        need(type(command_identities) is frozenset and
             command_identities <= actual_identities and
             len(command_identities) == identity_expectation['packages'] and
             all(type(value) is str for value in command_identities),
             'bounded exact command dependency subset, not every package in the module')
        command_identity_sha = hashlib.sha256(json.dumps(
            sorted(command_identities), ensure_ascii=True,
            separators=(',', ':')).encode('ascii')).hexdigest()
        need(command_identity_sha == identity_expectation['sha256'],
             'all command-specific ordinary/synthetic identities match the frozen model')
        logical = _logical_argv(binding, spec)
        argv = _owned_argv(binding, command_id, logical)
        folder = OUTPUT/command_id
        cwd = SOURCES[context]
        owner.guard(force=True)
        owner.recheck_command_inputs(command_id, binding)
        remaining = main_deadline-time.monotonic()
        need(remaining > 0, 'positive original command time budget')

        def persist(path, value):
            path = Path(path)
            need(path.parent == folder and path.name in ('started.json', 'result.json'),
                 'only this original f9 command journal')
            owner.persist_command(path, value)

        def digest(path):
            path = Path(path)
            need(path == folder/'original.log', 'only this original f9 log')
            raw = owner.read_original_log(path, LOG_CAP)
            need(type(raw) is bytes and len(raw) <= LOG_CAP, 'bounded whole original log')
            return hashlib.sha256(raw).hexdigest()

        before_count = len(owner.processes)
        log_path, row = f9.run(folder, argv, cwd, dict(environment),
                              min(COMMAND_SECONDS, remaining), observe, persist,
                              digest, owner.processes)
        need(len(owner.processes) == before_count+1 and
             owner.processes[-1] is row and _normal(row) and
             row.get('argv') == argv and row.get('cwd') == str(cwd) and
             Path(log_path) == folder/'original.log',
             'same exact original f9 invocation and normally closed owned group')
        owner.guard(force=True)
        raw = owner.read_original_log(Path(log_path), LOG_CAP)
        need(type(raw) is bytes and len(raw) <= LOG_CAP and
             hashlib.sha256(raw).hexdigest() == row.get('logSHA256'),
             'whole current original log equals the f9 retained digest')
        policy = owner.qualify_loopback_receipt(command_id, binding, logical, environment, row)
        need(type(policy) is dict and
             policy.get('schema') == 'pinkha-native56-loopback-policy-v1' and
             policy.get('status') == 'POLICY_ARMED_BEFORE_EXEC_NOT_RUNTIME_ACCEPTANCE' and
             policy.get('command') == command_id and policy.get('moduleContext') == context and
             policy.get('argv') == logical and
             policy.get('environment') == {key: environment[key] for key in (
                 'GOTOOLCHAIN', 'GOPROXY', 'GOSUMDB', 'GOWORK', 'GOFLAGS',
                 'GOCACHE', 'GOMODCACHE', 'TMPDIR', 'GOTMPDIR', 'CGO_ENABLED',
                 'GOMAXPROCS', 'GOMEMLIMIT', 'PINKHA_FRESH_FILES_FIXTURE_ROOT')} and
             policy.get('execCountAtReceipt') == 0,
             'same actual exact pre-exec policy receipt, not standalone runtime acceptance')
        trace, events = event_ledger.qualify_events_and_trace(
            raw, command_id, command_identities, deadline, environment['GOTMPDIR'], environment)
        need(events.get('schema') == 'pinkha-native56-current-selection-observed-events-v3' and
             events.get('globalBuildPreludeRecords') == 2 and
             type(events.get('nativeCgoBackground')) is dict and
             events['nativeCgoBackground'].get('standaloneRuntimeAcceptance') is False and
             type(events.get('ownedBuildWork')) is str and
             events['selectedParents'] == len(spec['parents']) and
             events['selectedChildren'] == len(spec['children']) and
             events['standaloneRuntimeAcceptance'] is False,
             'unchanged exact selected events; no helper-level runtime credit')
        # No pure-Go auditor is silently used for Cgo. The exact actual owner's
        # bound audit source must qualify the whole raw log plus every trace
        # action against this context's source/GNU/tool model and cache policy.
        build = owner.qualify_complete_build_trace(command_id, raw, trace, model['pin'], binding)
        need(type(build) is dict and
             build.get('schema') == 'pinkha-native56-complete-build-audit-v1' and
             build.get('command') == command_id and build.get('moduleContext') == context and
             build.get('model') == model['pin'] and
             build.get('packageIdentitySHA256') == command_identity_sha and
             build.get('workDirectory') == events['ownedBuildWork'] and
             all(build.get(key) is True for key in (
                 'allRawLogActionsAccounted', 'sourceByteClosureQualified',
                 'goToolActionsQualified', 'cgoGNUActionsQualified',
                 'cacheAttributionQualified')),
             'complete exact-context build audit; no absent/false or pure-Go substitute')
        owner.recheck_command_inputs(command_id, binding)
        owner.guard(force=True)
        result = {'command': command_id, 'moduleContext': context,
                  'commandPackageIdentities': len(command_identities),
                  'packageIdentitySHA256': command_identity_sha,
                  'originalOwnedCommand': row, 'events': events,
                  'loopbackPolicy': policy, 'buildAudit': build,
                  'requiresOwnerFinalSourceResourceReceiptAndOriginalJobQualification': True}
        owner.retain_command_evidence(command_id, result)
        results.append(result)
        deadline()

    need(len(results) == len(owner.processes) == 4 and
         all(_normal(row) for row in owner.processes) and
         sum(row['events']['selectedParents'] for row in results) == 24 and
         sum(row['events']['selectedChildren'] for row in results) == 32,
         'four exact commands and all 56 selected events, no extra cohort')
    owner.guard(force=True)
    owner.recheck_all_inputs_and_source(binding)
    deadline()
    return {'schema': 'pinkha-native56-four-command-sequence-v1',
            'status': 'COMMAND_SEQUENCE_CLOSED_OWNER_FINALIZATION_REQUIRED',
            'commands': results, 'selectedParents': 24, 'selectedChildren': 32,
            'selectedEvents': 56, 'standaloneRuntimeAcceptance': False,
            'ownerFinalizationAndOriginalSuccessfulJobStillRequired': True}
