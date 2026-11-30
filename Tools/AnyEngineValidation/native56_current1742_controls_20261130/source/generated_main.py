"""Current native56 generated-main correspondence; source component only.

The four exact main-module/package contexts remain separate. The future owner
must provide whole currently byte-qualified test source bodies and the whole
owned generated main. This component never opens a file, changes source, runs
Go, supplies a replacement main or qualifies a test result by itself.

The finite lexical census follows the pinned Go test declaration signatures.
Examples require doc.Examples semantics and are deliberately unsupported here:
an Example declaration refuses before a runtime owner may dispatch. That
boundary is not an assertion that the original packages contain no examples.
"""
import hashlib
import json
import re
from collections.abc import Mapping
from pathlib import PurePosixPath

MODEL_PINS = json.loads("{\"SDK\":{\"gitBlob\":\"9d39182c66687a629baf228cfde286bf0add8127\",\"bytes\":4295395,\"sha256\":\"f58ec8f60581811a13b3be3d85e6040bfad5bdfb8628dfa1f6373d9810085d9a\"},\"ANY\":{\"gitBlob\":\"48e106c99ed2c9d13a6ee8e4d04142e2277aa026\",\"bytes\":6478977,\"sha256\":\"07f6137630a4e2f0187a7226c3dcecd5573ad63904fb5055398d1bd6d494117e\"}}")
COMMANDS = json.loads("{\"sdk-object34\":{\"moduleContext\":\"SDK\",\"target\":\"github.com/anyproto/any-sync-sdk/internal/object\",\"packageName\":\"object\",\"modulePath\":\"github.com/anyproto/any-sync-sdk\",\"parents\":[\"TestStructuralEditorEpochSignedReservationAndCurrentProjection\",\"TestStructuralEditorEpochLostAppendReplyRetainsFirstEnvelope\",\"TestStructuralEditorEpochColdReaderUsesHistoricalAuthority\",\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar\",\"TestStructuralEditorEpochAndGroupsRefuseGenericMutationRoutes\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch\",\"TestStructuralEditorNativeGroupsKeepSemanticLineageThroughInverse\",\"TestStructuralEditorNativeSemanticVetoRejectsWholeSignedGroup\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree\",\"TestStructuralEditorNativeCompressedGroupRefusesBeforeCodec\",\"TestStructuralEditorNativePermanentDeleteStillWins\",\"TestStructuralEditorNativeSnapshotGroupEnvelopeIsRefused\",\"TestStructuralEditorNativeGroupNonrootSnapshotBaseIsRefused\",\"TestStructuralEditorInverseSourceOwnsExactReceiptWithoutLocalWriter\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects\"],\"children\":[\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar/changed-before-prepare\",\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar/changed-after-prepare\",\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar/old-operation-id\",\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar/root-is-not-seed\",\"TestStructuralEditorEpochAndGroupsRefuseGenericMutationRoutes/epoch-control\",\"TestStructuralEditorEpochAndGroupsRefuseGenericMutationRoutes/versioned-group\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch/author\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch/seed-checkpoint\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch/foreign-data-type\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch/competing-epoch\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree/legacy-header\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree/foreign-header\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree/wrong-grammar\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree/wrong-epoch\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/missing-receipt\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/epoch-is-not-group\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/wrong-kind\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/redo-of-structural\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/cancelled\"],\"testFiles\":[\"conditional_noop_test.go\",\"create_current_writer_test.go\",\"current_writer_test.go\",\"lexid_test.go\",\"localguard_test.go\",\"object_applygap_test.go\",\"object_close_test.go\",\"object_deleted_test.go\",\"object_localwrite_test.go\",\"object_localwriteif_test.go\",\"object_meta_test.go\",\"object_plaintext_test.go\",\"object_replay_test.go\",\"object_row_cas_test.go\",\"structural_activation_native_test.go\",\"structural_activation_prefix_test.go\",\"structural_activation_replay_test.go\",\"structural_editor_checked_test.go\",\"structural_editor_discovery_test.go\",\"structural_editor_epoch_test.go\",\"structural_editor_group_prepared_test.go\",\"structural_editor_group_replay_test.go\",\"structural_editor_group_source_test.go\",\"structural_editor_inverse_test.go\",\"structural_editor_lifecycle_test.go\",\"structural_editor_materialize_test.go\",\"structural_editor_seed_test.go\",\"structural_editor_snapshot_test.go\",\"structural_legacy_snapshot_test.go\",\"structural_payload_bound_test.go\",\"structural_projection_seed_cells_test.go\",\"wire_test.go\"],\"externalTestFiles\":[]},\"sdk-crdt13\":{\"moduleContext\":\"SDK\",\"target\":\"github.com/anyproto/any-sync-sdk/internal/crdt\",\"packageName\":\"crdt\",\"modulePath\":\"github.com/anyproto/any-sync-sdk\",\"parents\":[\"TestEditorReplayProjectionCannotAdoptReadAheadCachePosition\",\"TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger\",\"TestEditorReplayProjectionExactFloat64MetadataBoundary\",\"TestEditorLifecycleRefusesUnsupportedHistoricalCounterDomain\"],\"children\":[\"TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata/metadata-after-write\",\"TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata/position-moved-after-cells\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger/stale-position\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger/unknown-trigger\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger/bad-parent\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger/ambient-write\",\"TestEditorLifecycleRefusesUnsupportedHistoricalCounterDomain/add-seq\",\"TestEditorLifecycleRefusesUnsupportedHistoricalCounterDomain/apply-seq\"],\"testFiles\":[\"addseq_stamp_test.go\",\"apply_test.go\",\"applyhook_test.go\",\"applyseq_test.go\",\"batch_test.go\",\"conflict_test.go\",\"controller_close_test.go\",\"convergence_regression_test.go\",\"getter_test.go\",\"guard_lookup_test.go\",\"history_filtered_fuzz_test.go\",\"history_replay_bench_test.go\",\"idderive_test.go\",\"indexed_handler_test.go\",\"indexes_test.go\",\"keyed_test.go\",\"local_test.go\",\"meta_deletion_test.go\",\"meta_purge_test.go\",\"meta_query_test.go\",\"meta_test.go\",\"objectstamp_test.go\",\"peek_collection_test.go\",\"precondition_test.go\",\"records_test.go\",\"reindex_test.go\",\"schemahandler_deletebynone_test.go\",\"schemahandler_test.go\",\"structural_activation_replay_test.go\",\"structural_editor_projection_replay_test.go\",\"structural_legacy_replay_test.go\",\"structural_legacy_snapshot_test.go\",\"structural_projection_test.go\",\"traces_test.go\",\"validate_test.go\",\"versions_bench_test.go\",\"versions_test.go\"],\"externalTestFiles\":[]},\"any-editor6\":{\"moduleContext\":\"ANY\",\"target\":\"github.com/anyproto/any/internal/editor\",\"packageName\":\"editor\",\"modulePath\":\"github.com/anyproto/any\",\"parents\":[\"TestStructuralLegacyReplayUsesActualStatelessEditor\"],\"children\":[\"TestStructuralLegacyReplayUsesActualStatelessEditor/native-valid\",\"TestStructuralLegacyReplayUsesActualStatelessEditor/empty-position\",\"TestStructuralLegacyReplayUsesActualStatelessEditor/unknown-root\",\"TestStructuralLegacyReplayUsesActualStatelessEditor/reserved-metadata\",\"TestStructuralLegacyReplayUsesActualStatelessEditor/ordinary-tombstone\"],\"testFiles\":[\"chunker_test.go\",\"handler_test.go\",\"links_test.go\",\"structural_legacy_replay_test.go\"],\"externalTestFiles\":[]},\"any-migrationnative3\":{\"moduleContext\":\"ANY\",\"target\":\"github.com/anyproto/any/internal/pinkha/migrationnative\",\"packageName\":\"migrationnative\",\"modulePath\":\"github.com/anyproto/any\",\"parents\":[\"TestStructuralEditorInverseServiceBuildsDurableUndoRedoAcrossColdStore\",\"TestStructuralEditorInverseServiceKeepsReceiptGuardsAndPreservesNewerField\",\"TestStructuralEditorInverseServiceCannotRestorePermanentNativeTarget\"],\"children\":[],\"testFiles\":[\"definition_crash_test.go\",\"definition_test.go\",\"file_test.go\",\"immutable_record_test.go\",\"inline_file_test.go\",\"native_test.go\",\"part_crash_test.go\",\"part_test.go\",\"peer_test.go\",\"property_update_crash_test.go\",\"property_update_test.go\",\"structural_editor_inverse_test.go\",\"structural_editor_store_test.go\",\"structural_keyboard_store_test.go\"],\"externalTestFiles\":[]}}")
GO_LOAD_TEST = {"gitBlob":"8453cb2dc020b11efda7993355f64ed2db4b2863","bytes":27414,"sha256":"390bda50ce1c632b32cca052b58c85f74054f4bec1ba4c68832eca440059f6d8"}
RAW_FILE_CAP = 2 * 1024 * 1024
SOURCE_TOTAL_CAP = 18515062
SOURCE_TOKEN_CAP = 1048576
FILE_TOKEN_CAP = 262144
GENERATED_HEADER = "// Code generated by 'go test'. DO NOT EDIT.\n"
RUNTIME_ANY = '/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-runtime1/source'
RUNTIME_SDK = RUNTIME_ANY + '/.runtime-artifacts/sdk-source'


def need(value, message):
    if not value:
        raise RuntimeError('native56 generated-main correspondence: ' + message)


def _identifier_start(character):
    return character == '_' or character.isalpha()


def _identifier_rest(character):
    return _identifier_start(character) or character.isdecimal()


def tokens(raw, checkpoint, maximum=FILE_TOKEN_CAP):
    need(type(raw) is bytes and len(raw) <= RAW_FILE_CAP and b'\0' not in raw,
         'bounded complete original Go text')
    need(callable(checkpoint) and type(maximum) is int and 0 < maximum <= FILE_TOKEN_CAP,
         'finite inherited lexical checkpoint')
    text = raw.decode('utf-8', 'strict')
    at, result, comments, since = 0, [], [], 0
    if text.startswith('\ufeff'):
        at = 1
    while at < len(text):
        if since >= 4096:
            checkpoint()
            since = 0
        start = at
        character = text[at]
        if character.isspace():
            at += 1
        elif text.startswith('//', at):
            end = text.find('\n', at + 2)
            at = len(text) if end < 0 else end
            comments.append(text[start:at])
        elif text.startswith('/*', at):
            end = text.find('*/', at + 2)
            need(end >= 0, 'complete Go block comment')
            at = end + 2
            comments.append(text[start:at])
        elif character in ('"', "'", '\x60'):
            delimiter = character
            at += 1
            while at < len(text):
                current = text[at]
                at += 1
                if current == delimiter:
                    break
                if delimiter != '\x60' and current == '\\':
                    need(at < len(text), 'complete Go quoted escape')
                    at += 1
                need(delimiter == '\x60' or current not in '\r\n',
                     'ordinary quoted Go literal does not cross a line')
            else:
                raise RuntimeError('native56 generated-main correspondence: unfinished Go literal')
            need(len(result) < maximum, 'finite Go lexical tokens')
            result.append(('literal', text[start:at]))
        elif _identifier_start(character):
            at += 1
            while at < len(text) and _identifier_rest(text[at]):
                at += 1
            need(len(result) < maximum, 'finite Go lexical tokens')
            result.append(('identifier', text[start:at]))
        else:
            at += 1
            need(len(result) < maximum, 'finite Go lexical tokens')
            result.append(('punctuation', character))
        since += at - start
    checkpoint()
    return result, comments


def looks_like_test(name, prefix):
    return name.startswith(prefix) and (
        len(name) == len(prefix) or not name[len(prefix)].islower())


def parameter_kind(values):
    # Exact finite supported isTestFunc forms: one optional name, a pointer to
    # T/B/F/M or a selector ending in that identifier, no results or type params.
    if values and values[-1] == ',':
        values = values[:-1]
    if values and values[0] != '*':
        need(len(values) >= 2 and values[1] == '*' and
             all(_identifier_rest(x) for x in values[0]),
             'one optional test parameter name')
        values = values[1:]
    need(values and values[0] == '*', 'test parameter is a pointer')
    value = values[1:]
    need((len(value) == 1 or (len(value) == 3 and value[1] == '.')) and
         value[-1] in ('T', 'B', 'F', 'M') and
         all(_identifier_rest(x) for x in value[0]),
         'exact original Go test parameter kind')
    return value[-1]


def declarations(raw, package_name, checkpoint):
    stream, _comments = tokens(raw, checkpoint)
    values = [value for _kind, value in stream]
    need(len(values) >= 2 and values[:2] == ['package', package_name],
         'same actual original test package')
    found, depth = [], 0
    for at, value in enumerate(values):
        if at % 1024 == 0:
            checkpoint()
        if value == '{':
            depth += 1
        elif value == '}':
            depth -= 1
            need(depth >= 0, 'balanced source declaration braces')
        if value != 'func' or depth != 0:
            continue
        # Methods and anonymous functions have no immediate declared identifier.
        if at + 2 >= len(values) or stream[at + 1][0] != 'identifier':
            continue
        name = values[at + 1]
        relevant = name == 'TestMain' or any(
            looks_like_test(name, prefix) for prefix in ('Test', 'Benchmark', 'Fuzz', 'Example'))
        if not relevant:
            continue
        need(not looks_like_test(name, 'Example'),
             'Example-bearing native test source requires separate exact doc.Examples correspondence')
        need(values[at + 2] == '(', 'test function cannot have type parameters')
        end = at + 3
        while end < len(values) and values[end] != ')':
            need(values[end] not in ('(', '{', '}', ';'),
                 'closed finite original test parameter grammar')
            end += 1
        need(end + 1 < len(values) and values[end + 1] == '{',
             'test function has no results and has an actual body')
        kind = parameter_kind(values[at + 3:end])
        if name == 'TestMain':
            need(kind in ('T', 'M'), 'original TestMain is T test or M entry')
            category = 'tests' if kind == 'T' else 'testMain'
        elif looks_like_test(name, 'Test'):
            need(kind == 'T', 'original Test signature')
            category = 'tests'
        elif looks_like_test(name, 'Benchmark'):
            need(kind == 'B', 'original Benchmark signature')
            category = 'benchmarks'
        else:
            need(kind == 'F', 'original Fuzz signature')
            category = 'fuzzTargets'
        need(len(found) < 4096, 'bounded complete original test declarations')
        found.append({'name': name, 'category': category})
    need(depth == 0, 'complete balanced original test source')
    return found, len(stream)


def _render(spec, tables, test_main):
    # Instantiates only the non-coverage, no-external-test branch of the exact
    # installed testmainTmpl. It is a comparison value, never a file to compile.
    imported = '"os" ' + ('"reflect" ' if test_main else '') + \
        '"testing" "testing/internal/testdeps" _test ' + json.dumps(spec['target'])
    body = 'package main\nimport (' + imported + ')\n'
    for name, go_type in (('tests', 'InternalTest'), ('benchmarks', 'InternalBenchmark'),
                          ('fuzzTargets', 'InternalFuzzTarget')):
        body += 'var ' + name + ' = []testing.' + go_type + '{\n'
        for method in tables[name]:
            body += '{' + json.dumps(method, ensure_ascii=False) + ', _test.' + method + '},\n'
        body += '}\n'
    body += 'var examples = []testing.InternalExample{}\n'
    body += 'func init() { testdeps.ModulePath = ' + json.dumps(spec['modulePath']) + \
        '; testdeps.ImportPath = ' + json.dumps(spec['target']) + ' }\n'
    body += 'func main() { m := testing.MainStart(testdeps.TestDeps{}, tests, benchmarks, fuzzTargets, examples)\n'
    if test_main:
        body += '_test.TestMain(m)\nos.Exit(int(reflect.ValueOf(m).Elem().FieldByName("exitCode").Int()))\n'
    else:
        body += 'os.Exit(m.Run())\n'
    body += '}\n'
    # The actual generator uses newlines, never explicit semicolons here.
    return (GENERATED_HEADER + body.replace('; testdeps.ImportPath', '\n testdeps.ImportPath')).encode('utf-8')


def owned_physical_source_record(path, raw, physical):
    """Copy only the closed exact current private-source read witness."""
    keys = {'path', 'bytes', 'sha256', 'gitBlob', 'before', 'opened', 'after', 'named'}
    need(type(physical) is dict and set(physical) == keys,
         'closed whole current source physical witness')
    pin = {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
           'gitBlob': hashlib.sha1(b'blob ' + str(len(raw)).encode('ascii') +
                                  b'\0' + raw).hexdigest()}
    need(physical['path'] == path and
         all(physical[key] == value for key, value in pin.items()),
         'current physical witness matches the actual whole source')
    vectors = {}
    for name in ('before', 'opened', 'after', 'named'):
        row = physical[name]
        need(type(row) is list and len(row) == 11 and
             all(type(value) is str and 1 <= len(value) <= 30 and
                 value.isascii() and value.isdecimal() and
                 str(int(value)) == value for value in row),
             'eleven exact canonical integer-string physical fields')
        vectors[name] = list(row)
    row = vectors['before']
    need(all(vector == row for vector in vectors.values()) and
         int(row[2]) == 0o100600 and row[3:6] == ['0', '0', '1'] and
         int(row[6]) == len(raw),
         'same private root-owned singly linked regular source before/open/after/name')
    return {'path': path, **pin, **vectors}


def prepare_expected_main(model_set, command_id, model_pin, read_source, checkpoint):
    need(command_id in COMMANDS and callable(read_source) and callable(checkpoint),
         'one fixed native command and actual source-bound reader')
    spec = COMMANDS[command_id]
    need(dict(model_pin) == MODEL_PINS[spec['moduleContext']],
         'exact independent whole module model')
    view = model_set.command_view(command_id, model_pin)
    need(view['command'] == command_id and view['moduleContext'] == spec['moduleContext'] and
         list(view['selectedParents']) == spec['parents'] and
         list(view['selectedChildren']) == spec['children'],
         'same exact current command selection')
    package = view['packages'][spec['target']]
    need(package['name'] == spec['packageName'] and
         list(package['declaredTestFiles']) == spec['testFiles'] and
         list(package['declaredExternalTestFiles']) == spec['externalTestFiles'] == [],
         'exact current metadata test-file declaration order; no inferred external package')
    internal = spec['target'] + ' [' + spec['target'] + '.test]'
    need(internal in view['packages'], 'actual internal-test variant is present')
    source_rows = {row['path']: row for row in view['directSources']}
    tables = {'tests': [], 'benchmarks': [], 'fuzzTargets': []}
    test_main, names, records, total_bytes, total_tokens = None, set(), [], 0, 0
    for filename in spec['testFiles']:
        checkpoint()
        need(type(filename) is str and PurePosixPath(filename).name == filename and
             filename.endswith('_test.go'), 'one exact original test-file leaf')
        canonical = package['dir'] + '/' + filename
        need(canonical in source_rows and canonical in view['packages'][internal]['files']['GoFiles'],
             'actual internal-test compile source, not a declaration-only path')
        expected = source_rows[canonical]['expectedSource']
        need(isinstance(expected, Mapping) and expected['bytes'] <= RAW_FILE_CAP,
             'existing immutable source-map byte pin')
        runtime = model_set.runtime_source_path(command_id, model_pin, canonical)
        root = RUNTIME_SDK if spec['moduleContext'] == 'SDK' else RUNTIME_ANY
        need(runtime.startswith(root + '/') and '..' not in PurePosixPath(runtime).parts,
             'current private copied-source location')
        need(total_bytes + expected['bytes'] <= SOURCE_TOTAL_CAP,
             'prospective bounded full existing source corpus')
        raw, physical = read_source(runtime, expected['bytes'])
        need(type(raw) is bytes and len(raw) == expected['bytes'] and
             hashlib.sha256(raw).hexdigest() == expected['sha256'] and
             type(physical) is dict and physical['path'] == runtime and
             physical['bytes'] == len(raw) and physical['sha256'] == expected['sha256'],
             'whole actual private test source equals unchanged map pin')
        physical = owned_physical_source_record(runtime, raw, physical)
        total_bytes += len(raw)
        need(total_bytes <= SOURCE_TOTAL_CAP, 'bounded full existing source corpus')
        found, count = declarations(raw, spec['packageName'], checkpoint)
        total_tokens += count
        need(total_tokens <= SOURCE_TOKEN_CAP, 'finite complete declaration census')
        for item in found:
            name, category = item['name'], item['category']
            need(name not in names, 'one original test/benchmark/fuzz/TestMain definition')
            names.add(name)
            if category == 'testMain':
                need(test_main is None, 'one original TestMain entry')
                test_main = name
            else:
                tables[category].append(name)
        records.append({'canonicalSource': canonical, 'currentSource': runtime,
                        'bytes': len(raw), 'sha256': expected['sha256'],
                        'physical': physical, 'declarations': found})
    need(set(spec['parents']) <= set(tables['tests']),
         'every selected current parent is an actual preserved test declaration')
    expected_raw = _render(spec, tables, test_main)
    expected_tokens, comments = tokens(expected_raw, checkpoint)
    need(comments == [GENERATED_HEADER.rstrip('\n')], 'one defining generated header')
    return {'schema': 'pinkha-native56-current-generated-main-expectation-v1',
            'command': command_id, 'moduleContext': spec['moduleContext'],
            'model': dict(model_pin), 'goLoadTest': dict(GO_LOAD_TEST),
            'sourceRecords': records, 'testFileCount': len(records),
            'sourceBytes': total_bytes, 'lexicalTokens': total_tokens,
            'tables': tables, 'testMain': test_main,
            'selectedParents': list(spec['parents']),
            'expectedTokens': expected_tokens,
            'sourceDerivationOnly': True, 'runtimeAcceptance': False}


def qualify_generated_main(expectation, path, work, raw, checkpoint):
    need(type(expectation) is dict and
         expectation.get('schema') == 'pinkha-native56-current-generated-main-expectation-v1' and
         expectation['command'] in COMMANDS, 'same owner-derived pre-dispatch expectation')
    need(type(work) is str and re.fullmatch(
         re.escape(RUNTIME_ANY[:-len('/source')] + '/temporary') + r'/go-build[0-9]+', work),
         'actual fixed native owned WORK')
    need(type(path) is str and re.fullmatch(
         re.escape(work) + r'/b[0-9]{3}/_testmain[.]go', path),
         'one original driver-owned generated main')
    need(type(raw) is bytes and len(raw) <= RAW_FILE_CAP and
         (raw.startswith(GENERATED_HEADER.encode('ascii')) or
          raw.startswith(b'\n' + GENERATED_HEADER.encode('ascii'))),
         'bounded whole actual generated-main bytes and genuine header')
    actual_tokens, comments = tokens(raw, checkpoint)
    need(comments == [GENERATED_HEADER.rstrip('\n')],
         'no other comments or compiler directives in generated main')
    need(actual_tokens == expectation['expectedTokens'],
         'complete actual installed-generator branch and all preserved declarations agree')
    return {'schema': 'pinkha-native56-current-generated-main-proof-v1',
            'command': expectation['command'], 'moduleContext': expectation['moduleContext'],
            'path': path, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'sourceFiles': expectation['testFileCount'],
            'declaredTests': len(expectation['tables']['tests']),
            'declaredBenchmarks': len(expectation['tables']['benchmarks']),
            'declaredFuzzTargets': len(expectation['tables']['fuzzTargets']),
            'originalTestMain': expectation['testMain'],
            'selectedParents': len(expectation['selectedParents']),
            'generatedMainRewritten': False, 'completeTokenCorrespondence': True,
            'examplesSupported': False, 'goLoadTest': dict(GO_LOAD_TEST),
            'standaloneRuntimeAcceptance': False}
