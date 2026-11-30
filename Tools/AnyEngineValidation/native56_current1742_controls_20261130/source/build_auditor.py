#!/usr/bin/env python3
"""Native56 observed build audit for four separate immutable module contexts.

This pure source component performs no I/O at import. A concrete source-pinned
owner supplies the actual current input, generated-proof and released-cache
readers. The selected-event helper and source-derived test-main helper are
separately pinned. No callback or caller assertion alone grants runtime credit.
"""
import ast
import hashlib
import json
from collections.abc import Mapping
from pathlib import Path, PurePosixPath
import re
import shlex
import stat

MODEL = None
CONTEXT = None
MODEL_PACKAGES = {}
CHILD_ENV = {}
IMPORTCFG_EMITTED = None
IMPORTCFG_VARIANTS = None
MODEL_PINS = json.loads("{\"SDK\":{\"gitBlob\":\"9d39182c66687a629baf228cfde286bf0add8127\",\"bytes\":4295395,\"sha256\":\"f58ec8f60581811a13b3be3d85e6040bfad5bdfb8628dfa1f6373d9810085d9a\"},\"ANY\":{\"gitBlob\":\"48e106c99ed2c9d13a6ee8e4d04142e2277aa026\",\"bytes\":6478977,\"sha256\":\"07f6137630a4e2f0187a7226c3dcecd5573ad63904fb5055398d1bd6d494117e\"}}")
COMMANDS = json.loads("{\"sdk-object34\":{\"moduleContext\":\"SDK\",\"target\":\"github.com/anyproto/any-sync-sdk/internal/object\",\"relativePackage\":\"./internal/object\",\"packageCount\":590,\"modules\":70,\"parents\":[\"TestStructuralEditorEpochSignedReservationAndCurrentProjection\",\"TestStructuralEditorEpochLostAppendReplyRetainsFirstEnvelope\",\"TestStructuralEditorEpochColdReaderUsesHistoricalAuthority\",\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar\",\"TestStructuralEditorEpochAndGroupsRefuseGenericMutationRoutes\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch\",\"TestStructuralEditorNativeGroupsKeepSemanticLineageThroughInverse\",\"TestStructuralEditorNativeSemanticVetoRejectsWholeSignedGroup\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree\",\"TestStructuralEditorNativeCompressedGroupRefusesBeforeCodec\",\"TestStructuralEditorNativePermanentDeleteStillWins\",\"TestStructuralEditorNativeSnapshotGroupEnvelopeIsRefused\",\"TestStructuralEditorNativeGroupNonrootSnapshotBaseIsRefused\",\"TestStructuralEditorInverseSourceOwnsExactReceiptWithoutLocalWriter\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects\"],\"children\":[\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar/changed-before-prepare\",\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar/changed-after-prepare\",\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar/old-operation-id\",\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar/root-is-not-seed\",\"TestStructuralEditorEpochAndGroupsRefuseGenericMutationRoutes/epoch-control\",\"TestStructuralEditorEpochAndGroupsRefuseGenericMutationRoutes/versioned-group\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch/author\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch/seed-checkpoint\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch/foreign-data-type\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch/competing-epoch\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree/legacy-header\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree/foreign-header\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree/wrong-grammar\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree/wrong-epoch\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/missing-receipt\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/epoch-is-not-group\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/wrong-kind\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/redo-of-structural\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/cancelled\"],\"runRegexp\":\"^(TestStructuralEditorEpochSignedReservationAndCurrentProjection|TestStructuralEditorEpochLostAppendReplyRetainsFirstEnvelope|TestStructuralEditorEpochColdReaderUsesHistoricalAuthority|TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar|TestStructuralEditorEpochAndGroupsRefuseGenericMutationRoutes|TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch|TestStructuralEditorNativeGroupsKeepSemanticLineageThroughInverse|TestStructuralEditorNativeSemanticVetoRejectsWholeSignedGroup|TestStructuralEditorNativeHeaderBodyAndEpochMustAgree|TestStructuralEditorNativeCompressedGroupRefusesBeforeCodec|TestStructuralEditorNativePermanentDeleteStillWins|TestStructuralEditorNativeSnapshotGroupEnvelopeIsRefused|TestStructuralEditorNativeGroupNonrootSnapshotBaseIsRefused|TestStructuralEditorInverseSourceOwnsExactReceiptWithoutLocalWriter|TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects)$\",\"cgo\":[\"net\",\"os/user\",\"runtime/cgo\"],\"repeatedImports\":{\"bytes\":1,\"context\":1,\"encoding/base64\":1,\"encoding/binary\":1,\"encoding/json\":1,\"errors\":1,\"fmt\":1,\"github.com/anyproto/any-store/v2/anyenc\":1,\"github.com/anyproto/any-sync-sdk/internal/commitguard\":1,\"github.com/anyproto/any-sync-sdk/internal/crdt\":1,\"github.com/anyproto/any-sync-sdk/internal/migrationintent\":1,\"github.com/anyproto/any-sync-sdk/internal/structural\":1,\"github.com/anyproto/any-sync-sdk/space\":1,\"github.com/anyproto/any-sync/commonspace/object/acl/list\":1,\"github.com/anyproto/any-sync/commonspace/object/tree/objecttree\":1,\"github.com/anyproto/any-sync/commonspace/object/tree/synctree/updatelistener\":1,\"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto\":1,\"github.com/anyproto/any-sync/util/crypto\":1,\"github.com/klauspost/compress/s2\":1,\"sort\":1,\"strings\":1,\"sync\":1,\"time\":1},\"forTestMetadataSHA256\":\"bafcb1f54737dd96524e6149e5f11f6fe9163013b8605a1d1c4f2c7c43a54243\"},\"sdk-crdt13\":{\"moduleContext\":\"SDK\",\"target\":\"github.com/anyproto/any-sync-sdk/internal/crdt\",\"relativePackage\":\"./internal/crdt\",\"packageCount\":275,\"modules\":15,\"parents\":[\"TestEditorReplayProjectionCannotAdoptReadAheadCachePosition\",\"TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger\",\"TestEditorReplayProjectionExactFloat64MetadataBoundary\",\"TestEditorLifecycleRefusesUnsupportedHistoricalCounterDomain\"],\"children\":[\"TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata/metadata-after-write\",\"TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata/position-moved-after-cells\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger/stale-position\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger/unknown-trigger\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger/bad-parent\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger/ambient-write\",\"TestEditorLifecycleRefusesUnsupportedHistoricalCounterDomain/add-seq\",\"TestEditorLifecycleRefusesUnsupportedHistoricalCounterDomain/apply-seq\"],\"runRegexp\":\"^(TestEditorReplayProjectionCannotAdoptReadAheadCachePosition|TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata|TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger|TestEditorReplayProjectionExactFloat64MetadataBoundary|TestEditorLifecycleRefusesUnsupportedHistoricalCounterDomain)$\",\"cgo\":[\"net\",\"runtime/cgo\"],\"repeatedImports\":{\"bytes\":1,\"context\":1,\"encoding/hex\":1,\"encoding/json\":1,\"errors\":1,\"fmt\":1,\"github.com/anyproto/any-store/v2\":1,\"github.com/anyproto/any-store/v2/anyenc\":1,\"github.com/anyproto/any-store/v2/query\":1,\"github.com/anyproto/any-sync-sdk/internal/schema\":1,\"github.com/anyproto/lexid\":1,\"slices\":1,\"sort\":1,\"strconv\":1,\"strings\":1,\"time\":1},\"forTestMetadataSHA256\":\"e32609e97385e5805e3a4914373541836b504c1251c1e107d92c2ee51220c65e\"},\"any-editor6\":{\"moduleContext\":\"ANY\",\"target\":\"github.com/anyproto/any/internal/editor\",\"relativePackage\":\"./internal/editor\",\"packageCount\":444,\"modules\":53,\"parents\":[\"TestStructuralLegacyReplayUsesActualStatelessEditor\"],\"children\":[\"TestStructuralLegacyReplayUsesActualStatelessEditor/native-valid\",\"TestStructuralLegacyReplayUsesActualStatelessEditor/empty-position\",\"TestStructuralLegacyReplayUsesActualStatelessEditor/unknown-root\",\"TestStructuralLegacyReplayUsesActualStatelessEditor/reserved-metadata\",\"TestStructuralLegacyReplayUsesActualStatelessEditor/ordinary-tombstone\"],\"runRegexp\":\"^(TestStructuralLegacyReplayUsesActualStatelessEditor)$\",\"cgo\":[\"net\",\"runtime/cgo\"],\"repeatedImports\":{\"context\":1,\"errors\":1,\"github.com/anyproto/any-store/v2/anyenc\":1,\"github.com/anyproto/any-sync-sdk/handler\":1,\"github.com/anyproto/any/internal/index\":1,\"strings\":1},\"forTestMetadataSHA256\":\"4ddd6665158823a8a7e607b3bbff21d55c217807d616a49ccfc991dc81e7709c\"},\"any-migrationnative3\":{\"moduleContext\":\"ANY\",\"target\":\"github.com/anyproto/any/internal/pinkha/migrationnative\",\"relativePackage\":\"./internal/pinkha/migrationnative\",\"packageCount\":934,\"modules\":123,\"parents\":[\"TestStructuralEditorInverseServiceBuildsDurableUndoRedoAcrossColdStore\",\"TestStructuralEditorInverseServiceKeepsReceiptGuardsAndPreservesNewerField\",\"TestStructuralEditorInverseServiceCannotRestorePermanentNativeTarget\"],\"children\":[],\"runRegexp\":\"^(TestStructuralEditorInverseServiceBuildsDurableUndoRedoAcrossColdStore|TestStructuralEditorInverseServiceKeepsReceiptGuardsAndPreservesNewerField|TestStructuralEditorInverseServiceCannotRestorePermanentNativeTarget)$\",\"cgo\":[\"net\",\"os/user\",\"runtime/cgo\"],\"repeatedImports\":{},\"forTestMetadataSHA256\":\"8643d05eb0adc3d0fb287e7f5714e5d999f6314add2183a52e6c77c8bc992592\"}}")
EMBED = json.loads("{\"SDK\":{\"google.golang.org/protobuf/internal/editiondefaults\":{\"patterns\":[\"editions_defaults.binpb\"],\"relativeFiles\":[\"editions_defaults.binpb\"],\"files\":[\"/root/go/pkg/mod/google.golang.org/protobuf@v1.36.12/internal/editiondefaults/editions_defaults.binpb\"],\"metadataSHA256\":\"bcf987bda11966b9674f018128ed8c7c71ad1615b11a2683d64ae5afee5af4dc\",\"recordSHA256\":\"17ca6b786d17d1850b6e74e16c72b7ae4ae8f10a1c0c42542c768b4c737dd4eb\",\"originalLog\":{\"gitBlob\":\"709decad6e0f1bdaf0d395cd1a7dd8b61f152deb\",\"bytes\":2241722,\"sha256\":\"b86bde38f5c70b652f85db633976455c0e9b520276f0973fa91321df971109ba\"}},\"github.com/goccy/go-graphviz/internal/wasm\":{\"patterns\":[\"graphviz.wasm\"],\"relativeFiles\":[\"graphviz.wasm\"],\"files\":[\"/root/go/pkg/mod/github.com/goccy/go-graphviz@v0.2.10/internal/wasm/graphviz.wasm\"],\"metadataSHA256\":\"6223ac1f727197182f965cc78c94f88552bf6cc5c384821097b103197064be2b\",\"recordSHA256\":\"4c45da390ac8e568f5f33675ba6797078b994a78696d8509573d838f7f89d250\",\"originalLog\":{\"gitBlob\":\"709decad6e0f1bdaf0d395cd1a7dd8b61f152deb\",\"bytes\":2241722,\"sha256\":\"b86bde38f5c70b652f85db633976455c0e9b520276f0973fa91321df971109ba\"}}},\"ANY\":{\"google.golang.org/protobuf/internal/editiondefaults\":{\"patterns\":[\"editions_defaults.binpb\"],\"relativeFiles\":[\"editions_defaults.binpb\"],\"files\":[\"/root/go/pkg/mod/google.golang.org/protobuf@v1.36.12/internal/editiondefaults/editions_defaults.binpb\"],\"metadataSHA256\":\"86f008855c9af14960df95487fed0fe62ba652dd1f432eae337da2466691e57a\",\"recordSHA256\":\"37c91571179c10e4110f7a81ed5bf24aa0d1c3ffb51c8a995b141aa8dcfeddb9\",\"originalLog\":{\"gitBlob\":\"f1ffb89f4c3011de9cf006b7a333aedbeba8781c\",\"bytes\":4941476,\"sha256\":\"5ed552d984d72ee61cee62a2fe507cf2240966b6dc28591b57049274705d1572\"}},\"github.com/goccy/go-graphviz/internal/wasm\":{\"patterns\":[\"graphviz.wasm\"],\"relativeFiles\":[\"graphviz.wasm\"],\"files\":[\"/root/go/pkg/mod/github.com/goccy/go-graphviz@v0.2.10/internal/wasm/graphviz.wasm\"],\"metadataSHA256\":\"84de9c7a1c38f6110a95810436195b446c4b9be7f1e976312b969e027e57e5f6\",\"recordSHA256\":\"ca4914cea3d442875e7a778d37e1f41e93a73a16e598396aa665a63ea6767fa7\",\"originalLog\":{\"gitBlob\":\"f1ffb89f4c3011de9cf006b7a333aedbeba8781c\",\"bytes\":4941476,\"sha256\":\"5ed552d984d72ee61cee62a2fe507cf2240966b6dc28591b57049274705d1572\"}}}}")
BUILD = Path("/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-runtime1")
SOURCE = None
PACKAGE = None
CACHE = '/mnt/development/projects/caches/pinkha-w1-t2-go-cache-20261127'
CANONICAL_ROOTS = {
    'SDK': '/var/lib/pinkha-w1-structural-sdk838-20261129-metadata1/candidate',
    'ANY': '/var/lib/pinkha-w1-structural-native56-current1742-20261129-metadata1/candidate'}
RUNTIME_ROOTS = {'ANY': str(BUILD/'source'),
                'SDK': str(BUILD/'source'/'.runtime-artifacts'/'sdk-source')}
LOG_CAP = 16777216
GO_TOOLS = '/mnt/development/toolchains/go1.27.4/go/pkg/tool/linux_arm64/'
DEFAULT_VET = ['-atomic', '-bools', '-buildtag', '-directive', '-errorsas',
               '-ifaceassert', '-nilfunc', '-printf', '-slog', '-stdversion',
               '-stringintconv', '-tests']
STANDARD_VET = ['-unsafeptr=false', '-unreachable=false']


def need(value, message):
    if not value:
        raise RuntimeError('native56 observed build audit: ' + message)


def now():
    need(CONTEXT['checkpoint']() is None, 'owner absolute deadline/resource checkpoint')


def runtime_path(value):
    need(type(value) is str and value.startswith('/') and
         str(PurePosixPath(value)) == value and '..' not in PurePosixPath(value).parts,
         'exact canonical metadata path')
    for role in ('SDK', 'ANY'):
        root = CANONICAL_ROOTS[role]
        if value == root or value.startswith(root + '/'):
            return RUNTIME_ROOTS[role] + value[len(root):]
    return value


def owned_json(value, depth=0):
    need(depth <= 12, 'finite owned model subrecord')
    if value is None or type(value) in (str, bool, int, float):
        return value
    if isinstance(value, Mapping):
        need(len(value) <= 256 and all(type(k) is str for k in value),
             'bounded model subrecord keys')
        return {k: owned_json(v, depth + 1) for k, v in value.items()}
    need(isinstance(value, (list, tuple)) and len(value) <= 10000,
         'bounded model subrecord sequence')
    return [owned_json(v, depth + 1) for v in value]


def runtime_module(value):
    if value is None:
        return None
    need(isinstance(value, Mapping) and type(value.get('Path')) is str,
         'actual current module record')
    result = owned_json(value)
    for name in ('Dir', 'GoMod'):
        if result.get(name):
            result[name] = runtime_path(result[name])
    if result.get('Replace') is not None:
        result['Replace'] = runtime_module(result['Replace'])
    need(not result.get('Error'), 'no module error in qualified model')
    return result


def bind_model(model_set, command_id, model_pin):
    need(command_id in COMMANDS, 'one original native56 command')
    spec = COMMANDS[command_id]
    need(dict(model_pin) == MODEL_PINS[spec['moduleContext']],
         'exact independent module-model byte identity')
    view = model_set.command_view(command_id, model_pin)
    need(view['command'] == command_id and view['moduleContext'] == spec['moduleContext'] and
         len(view['packages']) == spec['packageCount'] and
         list(view['selectedParents']) == spec['parents'] and
         list(view['selectedChildren']) == spec['children'],
         'exact current command package subset and unchanged selected56 partition')
    packages = []
    modules = {}
    for identity in sorted(view['packages']):
        now()
        source = view['packages'][identity]
        need(source['id'] == identity and identity in view['exactPackageIdentities'],
             'exact independently admitted package variant')
        converted = {
            'id': identity, 'baseImportPath': source['baseImportPath'],
            'name': source['name'], 'forTest': source['forTest'],
            'dir': runtime_path(source['dir']), 'standard': source['standard'],
            'generatedTestMain': source['generatedTestMain'],
            'compilerBuiltin': source['metadataOnlyBuiltin'],
            'metadataSHA256': source['metadata']['canonicalDescriptionSHA256'],
            'module': runtime_module(source['module']),
            'imports': list(source['imports']), 'importMap': dict(source['importMap']),
            'cgoFlags': owned_json(source['cgoFlags']),
            'ignoredFiles': sorted(runtime_path(p) for field in
                ('IgnoredGoFiles', 'IgnoredOtherFiles') for p in source['ignoredFiles'][field]),
        }
        for out, field in (('goFiles', 'GoFiles'), ('cgoFiles', 'CgoFiles'),
                           ('cFiles', 'CFiles'), ('cxxFiles', 'CXXFiles'),
                           ('mFiles', 'MFiles'), ('hFiles', 'HFiles'),
                           ('sFiles', 'SFiles'), ('fFiles', 'FFiles'),
                           ('swigFiles', 'SwigFiles'), ('swigCXXFiles', 'SwigCXXFiles'),
                           ('sysoFiles', 'SysoFiles'), ('embedFiles', 'EmbedFiles')):
            converted[out] = [model_set.runtime_source_path(command_id, model_pin, p)
                              for p in source['files'][field]]
        module = converted['module']
        if module is not None:
            if module['Path'] in modules:
                need(modules[module['Path']] == module, 'one unchanged module identity per context')
            else:
                modules[module['Path']] = module
        packages.append(converted)
    need(len(modules) == spec['modules'] and
         sorted(p['id'] for p in packages if p['cgoFiles']) == spec['cgo'],
         'actual per-command module set and exact two-or-three Cgo packages')
    rows = []
    for source in view['directSources']:
        path = model_set.runtime_source_path(command_id, model_pin, source['path'])
        rows.append({'path': path, 'canonicalPath': source['path'],
                     'metadataFields': list(source['metadataFields']),
                     'packages': list(source['packages'])})
    return {'schema': 'pinkha-native56-command-build-view-v1',
            'command': command_id, 'moduleContext': spec['moduleContext'],
            'model': dict(model_pin), 'packageIdentitySHA256': view['packageIdentitySHA256'],
            'packages': packages, 'modules': modules, 'sourceFiles': rows,
            'selected': {'parents': list(spec['parents']), 'children': list(spec['children']),
                         'events': spec['parents'] + spec['children']},
            'target': spec['target'], 'runRegexp': spec['runRegexp'],
            'cgo': list(spec['cgo']), 'repeatedImports': dict(spec['repeatedImports']),
            'forTestMetadataSHA256': spec['forTestMetadataSHA256']}


def parse(raw):
    def unique(pairs):
        value={}
        for key,item in pairs:
            need(key not in value,'duplicate actual generated JSON field')
            value[key]=item
        return value
    return json.loads(raw.decode('utf-8'),object_pairs_hook=unique,
        parse_constant=lambda value: (_ for _ in ()).throw(RuntimeError('nonfinite JSON')))

def base_package(value):
    need(type(value) is str,'literal package name')
    return value.split(' [',1)[0]

def generated_path(value, work, allow_cache=True):
    need(type(value) is str and len(value) <= 4096 and '\\' not in value and
         '\0' not in value and '..' not in PurePosixPath(value).parts and
         str(PurePosixPath(value)) == value,
         'canonical bounded actual generated path')
    if value.startswith(work + '/'):
        return value
    prefix = CACHE + '/'
    need(allow_cache and value.startswith(prefix) and
         re.fullmatch('[0-9a-f]{2}/[0-9a-f]{64}-d', value[len(prefix):]),
         'only actual owned WORK or released original native-cache data name')
    return value


def artifact(value, work):
    value = generated_path(value, work)
    row = CONTEXT['artifact'](value, work)
    need(type(row) is dict and row['logicalPath'] == value and
         row['origin'] in ('owned', 'released-native-cache') and
         type(row['metadata11']) is list and len(row['metadata11']) == 11 and
         all(type(x) is str and x.isascii() and x.isdecimal() and
             str(int(x)) == x for x in row['metadata11']) and
         stat.S_ISREG(int(row['metadata11'][2])) and int(row['metadata11'][5]) == 1,
         'current ordinary actual artifact under the fixed source-pinned owner')
    need((value.startswith(work + '/') and row['origin'] == 'owned') or
         (value.startswith(CACHE + '/') and row['origin'] == 'released-native-cache'),
         'actual path agrees with its owned or released-cache origin')
    return owned_json(row)


def keep_generated(path, work, proofs):
    path = generated_path(path, work, False)
    raw, pin = CONTEXT['read'](path, 2097152)
    need(type(raw) is bytes and len(raw) <= 2097152 and type(pin) is dict and
         pin['path'] == path and pin['bytes'] == len(raw) and
         pin['sha256'] == hashlib.sha256(raw).hexdigest(),
         'bounded whole actual generated proof from the owner physical reader')
    if not any(x['original']['path'] == path for x in proofs):
        need(len(proofs) < 1024, 'finite distinct small build proofs')
        retained = CONTEXT['keep'](path, raw, pin)
        need(type(retained) is dict and retained['path'] == path and
             retained['bytes'] == len(raw) and
             retained['sha256'] == hashlib.sha256(raw).hexdigest() and
             retained['preservedOriginalOwnedWork'] is True,
             'retain the genuine WORK proof in place with final recheck; no substitute')
        proofs.append({'original': owned_json(pin), 'retained': owned_json(retained)})
    return raw


def admit_global_build_prelude(event, record_number, completed, work, work_parent):
    """Return immutable next state for the two observed background records.

    The caller binds work_parent to its admitted owned GOTMPDIR, increments
    record_number for every actual JSON Action event, and requires completed==2
    before every nonempty-package event and at end of the complete original log.
    Nonempty package identities remain an independent exact-variant gate.
    """
    need(type(record_number) is int and type(completed) is int and
         completed in (0, 1) and record_number == completed + 1,
         'global build prelude occurs only as the first two JSON events')
    need(type(work_parent) is str and work_parent.startswith('/') and
         len(work_parent) <= 4096 and '\\' not in work_parent and
         '\0' not in work_parent and
         all(p not in ('', '.', '..') for p in work_parent.split('/')[1:]),
         'caller supplies its exact canonical owned work parent')
    need(type(event) is dict and
         set(event) == {'ImportPath', 'Action', 'Output'} and
         event['ImportPath'] == '' and event['Action'] == 'build-output' and
         type(event['Output']) is str,
         'closed genuine background build-output record')
    pattern = re.escape(work_parent) + r'/go-build[0-9]+'
    if completed == 0:
        need(work is None and
             re.fullmatch('WORK=' + pattern + '\n', event['Output']) is not None,
             'one exact fresh owned WORK declaration')
        return 1, event['Output'][5:-1]
    need(type(work) is str and re.fullmatch(pattern, work) is not None and
         event['Output'] == 'mkdir -p $WORK/b001/\n',
         'one exact generated test-directory prelude after WORK')
    return 2, work

def displayed_source_path(value, cwd):
    need(type(value) is str and type(cwd) is str and len(value) <= 4096 and
         '\\' not in value and '\0' not in value and
         '..' not in PurePosixPath(value).parts and
         cwd.startswith('/') and str(PurePosixPath(cwd)) == cwd and
         '..' not in PurePosixPath(cwd).parts,
         'bounded canonical displayed source path and actual admitted cwd')
    if value.startswith('/'):
        need(str(PurePosixPath(value)) == value, 'canonical absolute displayed source')
        return value
    if value.startswith('./'):
        need(value == './' + str(PurePosixPath(value)),
             'only the actual ShowCmd current-directory abbreviation')
    else:
        need(value not in ('', '.', '..') and '/' not in value and
             value == PurePosixPath(value).name,
             'only the actual ccompile basename, never an arbitrary relative path')
    return str(Path(cwd) / value)

def option(args,name,required=False):
    values=[args[i+1] for i,x in enumerate(args[:-1]) if x==name]
    values += [x[len(name)+1:] for x in args if x.startswith(name+'=')]
    need(len(values)<=1,'unique reported option '+name)
    if required:
        need(len(values)==1,'required reported option '+name)
    return values[0] if values else None


def parse_events_and_trace(raw, ledger, deadline):
    need(type(raw) is bytes and len(raw) <= LOG_CAP and b'\0' not in raw,
         'whole bounded original native command log')
    variants = frozenset(x['id'] for x in MODEL['packages'])
    trace, events = ledger.qualify_events_and_trace(
        raw, MODEL['command'], variants, deadline, str(BUILD/'temporary'), CHILD_ENV)
    need(type(trace) is list and type(events) is dict and
         events['schema'] == 'pinkha-native56-current-selection-observed-events-v3' and
         events['globalBuildPreludeRecords'] == 2 and
         type(events.get('nativeCgoBackground')) is dict and
         events['nativeCgoBackground'].get('standaloneRuntimeAcceptance') is False and
         events['selectedParents'] == len(MODEL['selected']['parents']) and
         events['selectedChildren'] == len(MODEL['selected']['children']) and
         events['standaloneRuntimeAcceptance'] is False,
         'same exact source-pinned selected-event/parser contract')
    return trace, events


def trace_commands(lines, background):
    need(type(background) is dict and set(background) == {
             'records', 'probeFlags', 'sourceDerivedRepresentationOnly',
             'standaloneRuntimeAcceptance', 'traceLineIndexes'} and
         background['sourceDerivedRepresentationOnly'] is True and
         background['standaloneRuntimeAcceptance'] is False,
         'the exact current ledger retains source-only Cgo background evidence')
    records, indexes = background['records'], background['traceLineIndexes']
    need(type(records) is list and type(indexes) is list and
         len(records) == len(indexes) <= 14 and
         all(type(i) is int and 0 <= i < len(lines) for i in indexes) and
         indexes == sorted(set(indexes)) and
         all(type(row) is dict and row['output'] == lines[i] + '\n'
             for i, row in zip(indexes, records)),
         'every admitted original background record has its exact unique trace coordinate')
    expected_background = dict(zip(indexes, records))
    consumed_background = []
    work = None
    commands, diagnostics = [], []
    diagnostic_actors = set()
    heredoc = False
    cwd = str(SOURCE)
    allowed = {str(SOURCE)} | {x['dir'] for x in MODEL['packages'] if not x['generatedTestMain']}
    for line_index, original in enumerate(lines):
        now()
        background_row = expected_background.get(line_index)
        need(background_row is None or not heredoc,
             'background commands cannot be hidden within an original configuration body')
        line = original.strip()
        if not line:
            need(background_row is None, 'no empty admitted background record')
            continue
        if heredoc:
            if line == 'EOF':
                heredoc = False
            continue
        if line.startswith('WORK='):
            need(background_row is None, 'original WORK setup remains a separate closed prelude')
            work_value = line[5:]
            need(work is None and re.fullmatch(re.escape(str(BUILD/'temporary')) +
                 r'/go-build[0-9]+', work_value), 'one actual owned work root')
            work = work_value
            continue
        if '<<' in line and line.startswith('cat '):
            need(background_row is None and 'EOF' in line and work is not None,
                 'known retained config/source emission')
            heredoc = True
            continue
        if line.startswith('#') or line[0] in '{[}"':
            need(background_row is None, 'no disguised admitted background record')
            continue
        if not line.startswith(('/', '$', 'go tool ', 'cd ', 'mkdir ', 'cp ', 'rm ',
                                'GOROOT=', 'TERM=', 'CGO_LDFLAGS=')):
            need(background_row is None, 'no dropped admitted background record')
            continue
        need(work is not None, 'work precedes actual reported commands')
        args = shlex.split(line.replace('$WORK', work).replace('$GOROOT', CHILD_ENV['GOROOT']), posix=True)
        assignments = []
        while args and re.fullmatch('[A-Z][A-Z0-9_]*=.*', args[0]):
            assignments.append(args.pop(0))
        need(len(assignments) <= 8 and all(x.startswith(('GOROOT=', 'TERM=', 'CGO_LDFLAGS='))
             for x in assignments), 'closed genuine Go/Cgo printed environment keys')
        if not args:
            need(background_row is None, 'admitted background has an actual command')
            continue
        if args[0] == 'cd':
            need(len(args) == 2 and not assignments, 'one printed directory')
            cwd = str(SOURCE) if args[1] == '.' else args[1]
            need(str(PurePosixPath(cwd)) == cwd and (cwd in allowed or cwd == work or
                 cwd.startswith(work + '/')), 'closed actual source/owned generated cwd')
            if background_row is not None:
                need(background_row['kind'] == 'work-directory' and cwd == work and
                     background_row['cwd'] == work and original == 'cd $WORK',
                     'exact source-derived BackgroundShell directory change')
                consumed_background.append(line_index)
            continue
        if args[0] in ('mkdir', 'cp', 'rm'):
            need(background_row is None, 'no extra global file operation from the Cgo exception')
            continue
        if args[:3] in (['go', 'tool', 'pack'], ['go', 'tool', 'buildid']):
            need(background_row is None and args[-2:] == ['#', 'internal'],
                 'Go reports its own internal archive/build-ID action')
            for value in args[3:-2]:
                if value.startswith('/'):
                    generated_path(value, work)
            continue
        need(args[-2:] != ['#', 'internal'], 'no unknown reported internal action')
        if background_row is not None:
            need(background_row['kind'] == 'compiler-flag-probe' and not assignments and
                 args[-2:] == ['||', 'true'] and args[:-2] == background_row['argv'] and
                 cwd == background_row['cwd'] == work,
                 'one exact retained probe at its original coordinate and actual WORK cwd')
            args = args[:-2]
            consumed_background.append(line_index)
        else:
            need(not any(value in ('||', '&&', ';') for value in args),
                 'no general shell suffix or background command exception')
        if len(args) >= 9 and args[-7:-1] == ['#', 'test', 'for', 'internal', 'linking', 'errors']:
            need(background_row is None and not assignments and
                 args[-1] in ('(succeeded)', '(failed)') and
                 args[0] == CHILD_ENV['CC'] and '-c' not in args[:-7],
                 'only the actual gccld completion diagnostic, never another executable invocation')
            actual = args[:-7]
            previous = [(i, row) for i, row in enumerate(commands)
                        if row['argv'] == actual and row['environment'] == ['TERM=dumb'] and
                        row['cwd'] == str(SOURCE) and 'backgroundProbe' not in row]
            need(len(previous) == 1 and previous[0][0] not in diagnostic_actors and
                 len(diagnostics) < len(MODEL['cgo']),
                 'one source-defined link diagnostic for one prior actual Cgo probe')
            actor = previous[0][0]
            diagnostic_actors.add(actor)
            diagnostics.append({'traceLineIndex': line_index, 'output': original,
                                'reportedCommandIndex': actor,
                                'status': args[-1][1:-1], 'diagnosticOnly': True})
            continue
        need('#' not in args, 'no unsupported literal command annotation')
        need(len(commands) < 4096, 'bounded finite current Cgo build trace before append')
        row = {'argv': args, 'environment': assignments, 'cwd': cwd}
        if background_row is not None:
            row['backgroundProbe'] = owned_json(background_row)
        commands.append(row)
    need(work is not None and not heredoc and consumed_background == indexes,
         'complete actual trace and every exact background coordinate consumed once')
    need([row['backgroundProbe']['flag'] for row in commands if 'backgroundProbe' in row] ==
         background['probeFlags'], 'exact once-per-key original background probe order')
    return work, commands, diagnostics

def source_variant(package,files,work):
    public=[x for x in files if not x.startswith(work+'/')]
    generated=[x for x in files if x.startswith(work+'/')]
    candidates=[]
    for row in MODEL['packages']:
        if row['generatedTestMain'] or row['compilerBuiltin'] or package not in (row['id'],row['baseImportPath']):
            continue
        if sorted(public)!=sorted(row['goFiles']):
            continue
        if not row['cgoFiles']:
            if generated:
                continue
        else:
            allowed={'_cgo_gotypes.go','_cgo_import.go'}|{
                Path(x).stem+'.cgo1.go' for x in row['cgoFiles']}
            required={'_cgo_gotypes.go'}|{Path(x).stem+'.cgo1.go' for x in row['cgoFiles']}
            basenames={Path(x).name for x in generated}
            if not required<=basenames<=allowed or len(basenames)!=len(generated):
                continue
            if len({str(Path(x).parent) for x in generated})!=1:
                continue
        candidates.append(row)
    need(len(candidates)==1,'actual compiler sources match one exact public/generated Cgo variant')
    return candidates[0]

def embed_config(path, variant, output, work, proofs):
    if variant is None or not variant['embedFiles']:
        need(path is None, 'no embed configuration for a package without declared assets')
        return None
    declared = EMBED[MODEL['moduleContext']].get(variant['id'])
    need(type(declared) is dict and
         variant['metadataSHA256'] == declared['metadataSHA256'] and
         variant['embedFiles'] == declared['files'] and
         len(declared['patterns']) == len(declared['relativeFiles']) == 1 and
         declared['patterns'] == declared['relativeFiles'],
         'exact separately retained SDK or ANY embed description, without a glob inference')
    relative = declared['relativeFiles'][0]
    asset = variant['embedFiles'][0]
    need(any(row['path'] == asset and 'EmbedFiles' in row['metadataFields'] and
             variant['id'] in row['packages'] for row in MODEL['sourceFiles']),
         'embedded asset is an actual required current source byte input')
    need(type(path) is str and path == str(Path(output).parent/'embedcfg'),
         'original compiler action owns its exact embedcfg')
    raw = keep_generated(path, work, proofs)
    cfg = parse(raw)
    need(type(cfg) is dict and set(cfg) == {'Patterns', 'Files'} and
         cfg['Patterns'] == {relative: [relative]} and cfg['Files'] == {relative: asset},
         'whole generated embed map equals its exact original pattern and admitted asset path')
    return {'id': variant['id'], 'path': path, 'bytes': len(raw),
            'sha256': hashlib.sha256(raw).hexdigest(),
            'patterns': cfg['Patterns'], 'files': cfg['Files'],
            'metadataDescriptionSHA256': variant['metadataSHA256'],
            'originalMetadataRecordSHA256': declared['recordSHA256'],
            'assetByteWitnessAndBeforeAfterMetadataRequired': True,
            'assetPayloadRereadByThisPureFunction': False}


def original_importcfg_emissions(log_raw,work,expected_paths):
    need(type(log_raw) is bytes and len(log_raw)<=LOG_CAP and b'\0' not in log_raw,
         'bounded exact original importcfg trace')
    need(type(work) is str and re.fullmatch(
         re.escape(str(BUILD/'temporary'))+r'/go-build[0-9]+',work),
         'original importcfg work belongs to the fixed owned build')
    pattern=re.escape(work)+r'/b[0-9]{3}/importcfg(?:\.link)?'
    need(type(expected_paths) is list and 0<=len(expected_paths)<=len(MODEL['packages'])+1 and
         all(type(p) is str and re.fullmatch(pattern,p) for p in expected_paths) and
         len(set(expected_paths))==len(expected_paths),
         'closed finite importcfg paths from actual compiler and linker arguments')
    expected=set(expected_paths);emitted={};records=0;body_bytes=0
    variants={r['id'] for r in MODEL['packages']}|{PACKAGE}
    for line in log_raw.decode('utf-8').splitlines():
        now()
        need(len(line.encode())<=1048576,'bounded original importcfg event line')
        if not line.startswith('{"'):
            continue
        obj=parse(line.encode())
        if type(obj) is not dict or 'Action' not in obj:
            continue
        records+=1
        need(records<=40000,'bounded original importcfg event records')
        if obj['Action']!='build-output':
            continue
        output=obj.get('Output')
        need(type(output) is str,'original importcfg build output text')
        cat=re.fullmatch(r"cat >("+pattern+r") << 'EOF' # internal\n([\s\S]*)EOF\n",output)
        echo=re.fullmatch(r"echo '# import config' > \$WORK/(b[0-9]{3}/importcfg) # internal\n",
                          output)
        if cat is None and echo is None:
            continue
        need(set(obj)=={'ImportPath','Action','Output'} and
             type(obj['ImportPath']) is str and obj['ImportPath'] in variants,
             'exact admitted variant of original importcfg emission')
        path=cat.group(1) if cat is not None else work+'/'+echo.group(1)
        body=cat.group(2).encode() if cat is not None else b'# import config\n'
        need(path in expected and path not in emitted,
             'one exact original emission per declared importcfg')
        need(0<len(body)<=2097152 and b'\0' not in body,
             'finite complete original importcfg body')
        body_bytes+=len(body)
        need(body_bytes<=2097152,'bounded complete importcfg emission bodies')
        emitted[path]={'body':body,'bytes':len(body),
            'sha256':hashlib.sha256(body).hexdigest(),'jsonRecord':records,
            'variant':obj['ImportPath'],'kind':'cat' if cat is not None else 'echo'}
    need(set(emitted)==expected,'all declared importcfg bodies emitted exactly once')
    return emitted

def module_info(quoted):
    need(type(quoted) is str and 2 <= len(quoted) <= 524288 and
         quoted.startswith('"') and quoted.endswith('"'),
         'bounded literal original Go-quoted link metadata')
    decoded = ast.literal_eval(quoted)
    need(type(decoded) is str, 'literal module build information, never evaluation')
    known = MODEL['modules']
    main = [value for value in known.values() if value.get('Main') is True]
    need(len(main) == 1, 'one actual module-context main module')
    deps, replacements, seen_main, pending, settings = {}, {}, False, None, {}
    for line in decoded.splitlines():
        now()
        if line.startswith(('dep\t', 'mod\t')):
            need(pending is None, 'each declared module replacement immediately follows its module')
            parts = line.split('\t')
            need(len(parts) in (3, 4) and parts[1] in known,
                 'actual module line belongs to this exact command context')
            kind, path, version = parts[:3]
            checksum = parts[3] if len(parts) == 4 else ''
            expected = known[path]
            if kind == 'mod':
                need(not seen_main and expected.get('Main') is True and
                     path == main[0]['Path'] and version == '(devel)' and checksum == '',
                     'one unchanged main module')
                seen_main = True
            else:
                need(path not in deps and expected.get('Main') is not True and
                     version == expected.get('Version', '') and
                     checksum == expected.get('Sum', ''),
                     'exact per-command dependency version and checksum')
                deps[path] = {'version': version, 'sum': checksum}
            if expected.get('Replace') is not None:
                pending = path
        elif line.startswith('=>\t'):
            need(pending is not None, 'only the current model explicitly authorizes a replacement')
            parts = line.split('\t')
            expected = known[pending]['Replace']
            need(len(parts) in (3, 4) and parts[1] == expected['Path'] and
                 parts[2] == expected.get('Version', '') and
                 (parts[3] if len(parts) == 4 else '') == expected.get('Sum', ''),
                 'exact original local-SDK or versioned dependency replacement')
            replacements[pending] = {'path': parts[1], 'version': parts[2],
                                     'sum': parts[3] if len(parts) == 4 else ''}
            pending = None
        elif line.startswith('build\t'):
            setting = line[6:]
            need('=' in setting, 'literal retained build setting')
            key, value = setting.split('=', 1)
            need(key not in settings, 'one value for each actual build-info setting')
            settings[key] = value
            fixed = {'-buildmode': 'exe', '-compiler': 'gc',
                     'CGO_ENABLED': '1', 'GOOS': 'linux', 'GOARCH': 'arm64'}
            need(key not in fixed or value == fixed[key],
                 'reported build setting does not contradict the fixed actual command')
            need(key not in ('-race', '-msan', '-asan', '-cover', '-linkshared'),
                 'no instrumentation or shared-link build setting')
        else:
            # The immutable driver supplies the original Go build-info framing
            # and path/toolchain lines. They remain retained in the full raw cfg;
            # they are not independently used as source or module authority.
            need(not line.startswith(('dep', 'mod', '=>')),
                 'no malformed module identity record hidden as a framing line')
    need(seen_main and pending is None and
         set(deps) == {path for path, value in known.items() if value.get('Main') is not True} and
         set(replacements) == {path for path, value in known.items() if value.get('Replace') is not None},
         'complete command-specific module/replacement set, never the other command graph')
    return {'main': main[0]['Path'], 'dependencies': deps,
            'replacements': replacements, 'reportedBuildSettings': settings,
            'buildSettingsAreNotAnIndependentAuthority': True}



def import_config(path, work, proofs, linked=False):
    raw = keep_generated(path, work, proofs)
    emission, binding = IMPORTCFG_EMITTED.get(str(path)), IMPORTCFG_VARIANTS.get(str(path))
    need(type(emission) is dict and set(emission) == {
             'body', 'bytes', 'sha256', 'jsonRecord', 'variant', 'kind'} and
         type(binding) is dict and set(binding) == {'id', 'linked'} and
         binding['linked'] is linked and emission['variant'] == binding['id'] and
         raw == emission['body'] and len(raw) == emission['bytes'] and
         hashlib.sha256(raw).hexdigest() == emission['sha256'],
         'whole physical importcfg equals its exact original emission and observed actor')
    variants = [row for row in MODEL['packages'] if row['id'] == binding['id']]
    need(len(variants) == 1, 'one actual model variant for the original configuration')
    variant = variants[0]
    counts = {}
    for key in variant['imports']:
        counts[key] = counts.get(key, 0) + 1
    repeated_policy = {base_package(key): count - 1 for key, count in counts.items() if count > 1}
    if not linked and variant['forTest'] == PACKAGE:
        need(variant['metadataSHA256'] == MODEL['forTestMetadataSHA256'] and
             repeated_policy == MODEL['repeatedImports'],
             'exact current selected ForTest metadata multiplicity')
    else:
        need(not repeated_policy, 'no duplicate policy borrowed by another variant or linker')
    expected_maps = {key: base_package(value) for key, value in variant['importMap'].items()
                     if key != base_package(value)}
    maps, seen, repeated, repeated_counts, artifacts = {}, {}, [], {}, []
    module_record = None
    for body_line, line in enumerate(raw.decode('utf-8').splitlines(), 1):
        now()
        if not line or line.startswith('#'):
            continue
        if line.startswith('packagefile '):
            body = line[len('packagefile '):]
            need('=' in body, 'complete original archive mapping')
            key, value = body.split('=', 1)
            need(key == base_package(key) and key in MODEL_PACKAGES and
                 not all(p['compilerBuiltin'] for p in MODEL_PACKAGES[key]),
                 'exact current non-builtin archive import identity')
            if key in seen:
                need(not linked and variant['forTest'] == PACKAGE and seen[key] == value and
                     repeated_counts.get(key, 0) < repeated_policy.get(key, 0),
                     'only exact current ForTest repetitions with the identical archive target')
                repeated_counts[key] = repeated_counts.get(key, 0) + 1
                repeated.append({'key': key, 'archive': value, 'bodyLine': body_line})
            else:
                seen[key] = value
            # Every occurrence gets its own current owner observation, including
            # an allowed equal duplicate. Repeats never skip the physical gate.
            artifacts.append(artifact(value, work))
        elif line.startswith('importmap '):
            body = line[len('importmap '):]
            need('=' in body and not linked, 'compile-only literal import mapping')
            key, value = body.split('=', 1)
            need(key not in maps and expected_maps.get(key) == value and value in MODEL_PACKAGES,
                 'one exact current metadata import remapping')
            maps[key] = value
        elif line.startswith('modinfo '):
            need(linked and module_record is None, 'one original linker module-info record')
            module_record = module_info(line[len('modinfo '):])
        else:
            raise RuntimeError('native56 observed build audit: unknown importcfg record')
    need(repeated_counts == repeated_policy,
         'every equal repeat matches the exact current multiplicity, with no extra key')
    need(maps == ({} if linked else expected_maps),
         'complete exact original compile importmap without omitted mappings')
    need((module_record is not None) is linked,
         'module metadata appears exactly once for link, never compile')
    return {'path': path, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'packageFiles': sorted(seen), 'moduleInformation': module_record,
            'artifacts': artifacts, 'identicalRepeatedPackageFiles': repeated,
            'importMap': maps,
            'originalEmission': {key: emission[key] for key in
                ('bytes', 'sha256', 'jsonRecord', 'variant', 'kind')}}



def testmain_proof(path, work, proofs, expectation, main_helper):
    raw = keep_generated(path, work, proofs)
    proof = main_helper.qualify_generated_main(expectation, path, work, raw, CONTEXT['checkpoint'])
    need(proof['schema'] == 'pinkha-native56-current-generated-main-proof-v1' and
         proof['command'] == MODEL['command'] and
         proof['moduleContext'] == MODEL['moduleContext'] and
         proof['path'] == path and proof['bytes'] == len(raw) and
         proof['sha256'] == hashlib.sha256(raw).hexdigest() and
         proof['completeTokenCorrespondence'] is True and
         proof['generatedMainRewritten'] is False and
         proof['standaloneRuntimeAcceptance'] is False,
         'whole genuine main equals the source-derived installed-generator branch')
    return proof



def analysis_module(actual, expected):
    if expected is None:
        need(actual is None, 'standard library has no module substitution')
        return
    fields = {'Path', 'Version', 'Replace', 'Time', 'Main', 'Indirect',
              'Dir', 'GoMod', 'GoVersion', 'Error'}
    need(type(actual) is dict and set(actual) <= fields and
         not actual.get('Error'), 'closed current analysis.Module shape')
    for field in ('Path', 'Version', 'Dir', 'GoMod', 'GoVersion'):
        need((actual.get(field) or '') == (expected.get(field) or ''),
             'same actual per-context vet module ' + field)
    for field in ('Main', 'Indirect'):
        need(actual.get(field, False) is expected.get(field, False),
             'same actual per-context vet module boolean')
    need(actual.get('Time') == expected.get('Time'),
         'same original module publication timestamp')
    analysis_module(actual.get('Replace'), expected.get('Replace'))



def vet_config(path, args, work, proofs):
    raw = keep_generated(path, work, proofs)
    cfg = parse(raw)
    need(type(cfg) is dict and cfg.get('Compiler') == 'gc' and
         cfg.get('SucceedOnTypecheckFailure') is False and not cfg.get('FixArchive'),
         'actual vet keeps original gc typechecking and never applies source fixes')
    files = cfg.get('GoFiles') or []
    need(type(files) is list and all(type(p) is str for p in files),
         'complete literal vet Go inputs')
    model = source_variant(cfg.get('ID'), files, work)
    need(cfg.get('Dir') == model['dir'] and
         cfg.get('ImportPath') in (model['id'], model['baseImportPath']),
         'actual vet directory and source-qualified variant, including original test files')
    known = set(model['sFiles'] + model['hFiles'] + model['cFiles'])
    need(set(cfg.get('NonGoFiles') or []) <= known,
         'only declared active vet non-Go names')
    need(sorted(cfg.get('IgnoredFiles') or []) == model['ignoredFiles'],
         'same current ignored names; this is not an ignored-byte or hermetic analyzer claim')
    flags = STANDARD_VET if model['standard'] else DEFAULT_VET
    need(args[1:-1] == flags, 'original actual default or standard vet flag vector')
    for field in ('PackageFile', 'PackageVetx'):
        values = cfg.get(field) or {}
        need(type(values) is dict, 'literal generated vet dependency map')
        for key, value in values.items():
            need(key == base_package(key) and key in MODEL_PACKAGES,
                 'known exact module-context vet dependency')
            artifact(value, work)
    imports = cfg.get('ImportMap') or {}
    need(type(imports) is dict, 'literal generated vet import map')
    declared_maps = {key: base_package(value) for key, value in model['importMap'].items()}
    allowed_values = {base_package(value) for value in model['imports']} | {
        'runtime/cgo', 'syscall', 'unsafe'} if model['cgoFiles'] else {
        base_package(value) for value in model['imports']}
    for key, value in imports.items():
        pseudo_c = key == value == 'C' and bool(model['cgoFiles'])
        need(pseudo_c or (value in MODEL_PACKAGES and
             (declared_maps.get(key) == value or key == value) and value in allowed_values),
             'actual source aliases or original generated-Cgo import identities only')
    for key, value in declared_maps.items():
        need(imports.get(key) == value, 'all current source import aliases retained')
    for key, value in (cfg.get('Standard') or {}).items():
        need(key in MODEL_PACKAGES and value is True and
             all(row['standard'] for row in MODEL_PACKAGES[key]),
             'actual vet standard-package classification')
    for field in ('VetxOutput', 'Stdout'):
        generated_path(cfg[field], work, False)
    analysis_module(cfg.get('Module'), model['module'])
    need(type(cfg.get('VetxOnly')) is bool, 'actual vet result mode')
    return {'id': model['id'], 'standard': model['standard'], 'vetxOnly': cfg['VetxOnly'],
            'ignoredAnalyzerInputs': len(model['ignoredFiles']), 'ignoredBytesQualified': False,
            'defaultFlagsPreserved': True, 'moduleContext': MODEL['moduleContext'],
            'moduleReplacementPreserved': bool(model['module'] and model['module'].get('Replace'))}



def audit(model_set, command_id, model_pin, environment, log_raw, supplied_trace,
          ledger, main_helper, main_expectation, gnu_files, context, deadline):
    global MODEL, CONTEXT, MODEL_PACKAGES, CHILD_ENV, IMPORTCFG_EMITTED, IMPORTCFG_VARIANTS
    global SOURCE, PACKAGE
    need(MODEL is None and CONTEXT is None and IMPORTCFG_EMITTED is None and
         IMPORTCFG_VARIANTS is None, 'one fresh audit namespace per original command')
    need(type(context) is dict and set(context) == {
             'checkpoint', 'read', 'keep', 'artifact', 'tool', 'cgo'} and
         all(callable(value) for value in context.values()),
         'closed physical/source/GNU callbacks from the concrete pinned owner')
    CONTEXT = context
    MODEL = bind_model(model_set, command_id, model_pin)
    PACKAGE = MODEL['target']
    SOURCE = Path(RUNTIME_ROOTS[MODEL['moduleContext']])
    CHILD_ENV = dict(environment)
    need(CHILD_ENV.get('GOROOT') == '/mnt/development/toolchains/go1.27.4/go' and
         CHILD_ENV.get('GOCACHE') == CACHE and CHILD_ENV.get('CGO_ENABLED') == '1' and
         CHILD_ENV.get('GOTMPDIR') == str(BUILD/'temporary') and
         CHILD_ENV.get('GOFLAGS') == '-mod=readonly' and
         CHILD_ENV.get('GOTOOLCHAIN') == 'local' and
         CHILD_ENV.get('GOPROXY') == CHILD_ENV.get('GOSUMDB') == 'off' and
         type(CHILD_ENV.get('CC')) is str and CHILD_ENV['CC'].startswith('/'),
         'same actual fixed driver/GNU/no-download environment')
    cgo_shape = ledger.native_cgo_context(command_id, CHILD_ENV)
    MODEL_PACKAGES = {}
    for row in MODEL['packages']:
        MODEL_PACKAGES.setdefault(row['baseImportPath'], []).append(row)
    need(type(main_expectation) is dict and main_expectation['command'] == command_id and
         main_expectation['model'] == dict(model_pin),
         'current owner-derived expectation was prepared before dispatch')
    trace, events = parse_events_and_trace(log_raw, ledger, deadline)
    need(type(supplied_trace) is list and supplied_trace == trace,
         'same complete raw log and trace already checked by the sequence')
    work, commands, link_diagnostics = trace_commands(trace, events['nativeCgoBackground'])
    need(work == events['ownedBuildWork'], 'same exact original global prelude WORK')
    binary_path = work + '/b001/' + PACKAGE.rsplit('/', 1)[1] + '.test'
    expected_argv = [binary_path, '-test.paniconexit0', '-test.v=test2json',
                     '-test.count=1', '-test.parallel=1', '-test.timeout=7m0s',
                     '-test.run=' + MODEL['runRegexp']]
    target = next(row for row in MODEL['packages'] if row['id'] == PACKAGE)
    proofs, cfgs, cfg_variants = [], set(), {}
    compile_rows, asm_rows, vet_rows, link_rows = [], [], [], []
    cgo_rows, gnu_rows, embed_rows, tool_rows = [], [], [], []
    testmain, test_invocations = None, []
    cgo_models = [row for row in MODEL['packages'] if row['cgoFiles']]
    need(sorted(row['id'] for row in cgo_models) == MODEL['cgo'] and
         all(not row[name] for row in cgo_models for name in
             ('cxxFiles', 'mFiles', 'fFiles', 'swigFiles', 'swigCXXFiles', 'sysoFiles')) and
         all(not row['cgoFlags'][name] for row in cgo_models for name in
             ('CgoCXXFLAGS', 'CgoFFLAGS', 'CgoPkgConfig')),
         'only current original C/assembly Cgo inputs, with no new language or pkg-config action')
    need(all(not row['sysoFiles'] for row in MODEL['packages']),
         'current exact command metadata has no transitive precompiled syso inputs')
    source_paths = {row['path'] for row in MODEL['sourceFiles']}
    need(type(gnu_files) is list and 0 < len(gnu_files) <= 4096 and
         all(type(row) is dict and type(row.get('path')) is str and
             type(row.get('roles')) is list for row in gnu_files),
         'whole actual GNU closure supplied only after independent success/current-input admission')
    gnu_exes = {row['path'] for row in gnu_files
                if set(row['roles']) & {'driver', 'cc1', 'as', 'collect2', 'ld'}}
    need(CHILD_ENV['CC'] in gnu_exes, 'configured absolute compiler has actual executable-role admission')
    for command in commands:
        now()
        args, cwd = command['argv'], command['cwd']
        exe = args[0]
        if exe == binary_path:
            need(args == expected_argv and cwd == target['dir'] and not command['environment'],
                 'one direct original Go-generated test invocation with all unchanged normalized flags')
            test_invocations.append(args)
            continue
        if exe.startswith(GO_TOOLS):
            name = exe[len(GO_TOOLS):]
            need(name in ('compile', 'asm', 'link', 'vet', 'cgo'),
                 'only exact admitted Go action executables')
            tool = CONTEXT['tool'](exe)
            need(type(tool) is dict and tool['path'] == exe and
                 tool['currentByteAndMetadataQualified'] is True,
                 'actual current whole Go tool identity through the fixed owner')
            tool_rows.append(owned_json(tool))
            if args[1:] == ['-V=full']:
                continue
            need(not any(value.startswith(('-coveragecfg', '-race', '-msan', '-asan',
                         '-pgoprofile', '-linkshared')) for value in args),
                 'no instrumentation or shared-link substitution')
            if name == 'compile':
                package = option(args, '-p', True)
                output = generated_path(option(args, '-o', True), work, False)
                files = [displayed_source_path(value, cwd) for value in args[1:]
                         if value.endswith('.go')]
                variant = None
                if len(files) == 1 and files[0] == work + '/b001/_testmain.go':
                    need(package == 'main' and testmain is None,
                         'one observed genuine generated-test-main compile')
                    testmain = files[0]
                else:
                    variant = source_variant(package, files, work)
                    public = [value for value in files if not value.startswith(work + '/')]
                    generated = [value for value in files if value.startswith(work + '/')]
                    need(set(public) <= source_paths,
                         'every actual public compiler file belongs to this exact command byte closure')
                    for value in generated:
                        keep_generated(value, work, proofs)
                    compile_rows.append({'id': variant['id'], 'publicFiles': public,
                                         'generatedFiles': generated, 'output': output})
                cfg = option(args, '-importcfg')
                if cfg is not None:
                    cfg = generated_path(cfg, work, False)
                    need(cfg not in cfg_variants and len(cfg_variants) < len(MODEL['packages']) + 1,
                         'one actual compiler actor per finite importcfg')
                    cfgs.add((cfg, False))
                    cfg_variants[cfg] = {'id': variant['id'] if variant else PACKAGE + '.test',
                                         'linked': False}
                embedded = embed_config(option(args, '-embedcfg'), variant, output, work, proofs)
                if embedded is not None:
                    embed_rows.append(embedded)
                for flag in ('-symabis', '-asmhdr'):
                    value = option(args, flag)
                    if value:
                        keep_generated(generated_path(value, work, False), work, proofs)
            elif name == 'asm':
                files = [displayed_source_path(value, cwd) for value in args[1:]
                         if value.endswith('.s')]
                package = option(args, '-p', True)
                candidates = [row for row in MODEL['packages']
                              if package in (row['id'], row['baseImportPath']) and
                              row['dir'] == cwd and set(files) <= set(row['sFiles'])]
                need(files and len(candidates) == 1 and set(files) <= source_paths,
                     'one exact metadata assembly package, cwd and source subset')
                output = generated_path(option(args, '-o', True), work, False)
                includes = [args[index + 1] for index, value in enumerate(args[:-1]) if value == '-I']
                need(len(includes) == 2 and includes[0].rstrip('/') == str(Path(output).parent) and
                     includes[1] == CHILD_ENV['GOROOT'] + '/pkg/include',
                     'only original generated and independently captured Go assembly include roots')
                asm_rows.append({'id': candidates[0]['id'], 'files': files, 'output': output})
            elif name == 'link':
                output = generated_path(option(args, '-o', True), work, False)
                need(output == binary_path and option(args, '-buildmode', True) == 'exe',
                     'actual native link output is the same original direct test binary')
                cfg = generated_path(option(args, '-importcfg', True), work, False)
                need(cfg not in cfg_variants and len(cfg_variants) < len(MODEL['packages']) + 1,
                     'one linker actor per original configuration')
                cfgs.add((cfg, True))
                cfg_variants[cfg] = {'id': PACKAGE + '.test', 'linked': True}
                extld = option(args, '-extld')
                need(extld is None or extld == CHILD_ENV['CC'],
                     'only the independently admitted configured external linker driver')
                link_rows.append({'output': output, 'argv': args})
            elif name == 'vet':
                need(args[-1].endswith('/vet.cfg'), 'one actual generated vet configuration')
                vet_rows.append(vet_config(generated_path(args[-1], work, False), args, work, proofs))
            else:
                for value in args[1:]:
                    if value.endswith(('.go', '.c', '.h', '.o')):
                        path = displayed_source_path(value, cwd)
                        need(path.startswith(work + '/') or
                             any(path in row['cgoFiles'] for row in cgo_models),
                             'Cgo reads only exact original Cgo files or owned intermediates')
                objdir = option(args, '-objdir')
                if objdir:
                    generated_path(objdir.rstrip('/'), work, False)
                cgo_rows.append(command)
        elif exe in gnu_exes:
            tool = CONTEXT['tool'](exe)
            need(type(tool) is dict and tool['path'] == exe and
                 tool['currentByteAndMetadataQualified'] is True,
                 'actual current whole GNU executable, never a metadata-only plugin role')
            tool_rows.append(owned_json(tool))
            if cwd == str(SOURCE):
                output = option(args, '-o', True)
                need(exe == CHILD_ENV['CC'] and '-c' not in args and
                     command['environment'] == ['TERM=dumb'] and
                     re.fullmatch(re.escape(work) + r'/b[0-9]{3}/_cgo_\.o', output) and
                     '-o' in args and 'backgroundProbe' not in command,
                     'only source-defined gccld uses the original module-root cwd')
                at = args.index('-o')
                ledger.native_cgo_compiler_prefix(
                    [value.replace(work, '$WORK') for value in args[:at]], cgo_shape, work)
                objdir = str(Path(output).parent)
                objects = [value for value in args[at + 2:] if value.endswith('.o')]
                need(objects and objects[0] == objdir + '/_cgo_main.o' and
                     len(objects) == len(set(objects)) and
                     all(str(Path(value).parent) == objdir and
                         re.fullmatch(r'(?:_cgo_main|_x[0-9]{3})\.o', Path(value).name)
                         for value in objects),
                     'same owned native Cgo main and object inputs, without undeclared syso files')
            else:
                need(cwd in {row['dir'] for row in cgo_models} or
                     cwd == work or cwd.startswith(work + '/'),
                     'GNU work belongs to a current Cgo package or exact owned directory')
            need(not any(value.startswith(('@', '-fplugin', '-specs=', '-wrapper'))
                         for value in args[1:]),
                 'no injected response file, plugin, specs or wrapper')
            for value in args[1:]:
                if value.endswith(('.c', '.S', '.s', '.o', '.h')):
                    path = displayed_source_path(value, cwd)
                    need(path.startswith(work + '/') or
                         any(path in row['cFiles'] + row['sFiles'] + row['hFiles']
                             for row in cgo_models),
                         'GNU original input belongs to the exact current Cgo source set')
                    if path.startswith(work + '/') and value.endswith(('.c', '.h', '.S', '.s')):
                        keep_generated(path, work, proofs)
            gnu_rows.append(command)
        else:
            raise RuntimeError('native56 observed build audit: unexpected reported executable ' + exe[:512])
    need(len(test_invocations) == 1 and len(link_rows) <= 1,
         'one actual selected binary execution; at most one new link with normal cache reuse')
    if testmain is None:
        testmain = work + '/b001/_testmain.go'
    IMPORTCFG_EMITTED = original_importcfg_emissions(log_raw, work, sorted(cfg_variants))
    IMPORTCFG_VARIANTS = cfg_variants
    need(set(cfg_variants) == {path for path, _linked in cfgs},
         'complete actual compiler/link configuration set, without fresh-cache assumptions')
    main_proof = testmain_proof(testmain, work, proofs, main_expectation, main_helper)
    imports = [import_config(path, work, proofs, linked) for path, linked in sorted(cfgs)]
    need(len({row['id'] for row in compile_rows}) == len(compile_rows),
         'no duplicate ordinary compiler variant')
    binary = artifact(binary_path, work)
    cgo = CONTEXT['cgo'](MODEL, work, cgo_rows, gnu_rows, gnu_files, proofs,
                         {'compiledPackages': compile_rows,
                          'reportedCommands': commands,
                          'internalLinkProbeDiagnostics': link_diagnostics})
    need(type(cgo) is dict and cgo.get('schema') == 'pinkha-native56-current-cgo-proof-v1' and
         cgo.get('command') == command_id and cgo.get('model') == dict(model_pin) and
         cgo.get('packages') == MODEL['cgo'] and
         all(cgo.get(key) is True for key in (
             'originalSuccessfulSharedGNUJobQualified', 'currentGNUInputBytesQualified',
             'exactModelSourceAndFlagsQualified', 'actualGeneratedInputsQualified')) and
         ('os/user' not in MODEL['cgo'] or cgo.get('separateOsUserDeltaQualified') is True),
         'actual source-pinned shared GNU and exact os/user delta proof remains mandatory')
    return {'schema': 'pinkha-native56-observed-build-audit-v1',
            'command': command_id, 'moduleContext': MODEL['moduleContext'],
            'model': dict(model_pin), 'packageIdentitySHA256': MODEL['packageIdentitySHA256'],
            'workDirectory': work, 'reportedToolCommands': len(commands),
            'compiledPackages': compile_rows, 'assembly': asm_rows, 'vet': vet_rows,
            'defaultVetEnabledByOriginalCommand': True,
            'targetDefaultVetActionObserved': any(
                base_package(row['id']) == PACKAGE and not row['vetxOnly'] for row in vet_rows),
            'importConfigurations': imports, 'embeddedConfigurations': embed_rows,
            'originalImportConfigEmissionCount': len(IMPORTCFG_EMITTED),
            'identicalRepeatedPackageFilesObserved': sum(
                len(row['identicalRepeatedPackageFiles']) for row in imports),
            'repeatedPackageFilesPolicy': 'EXACT_CURRENT_VARIANT_MULTIPLICITY_AND_ORIGINAL_BODY',
            'generatedTestMain': main_proof, 'link': link_rows, 'cgo': cgo_rows,
            'gnu': gnu_rows, 'currentGNUProof': cgo,
            'nativeCgoBackground': events['nativeCgoBackground'],
            'internalLinkProbeDiagnostics': link_diagnostics,
            'compilerIdentityProbeIsUnprintedTrustedDriverDependency': True,
            'actualTestArgv': expected_argv,
            'actualTestExecPrefix': [], 'linkedOrCacheCopiedBinary': binary,
            'currentReportedToolObservations': tool_rows,
            'normalReleasedBuildCacheHitsAllowed': True, 'completeFreshCompileCoverageClaim': False,
            'testResultCacheDisabled': True, 'testEvents': events,
            'retainedGeneratedProofs': proofs, 'ignoredAnalyzerBytesQualified': False,
            'hermeticGNUOrAnalyzerIOClaim': False, 'standaloneRuntimeAcceptance': False}
