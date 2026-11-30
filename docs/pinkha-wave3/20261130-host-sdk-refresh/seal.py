import ast
import copy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PATHS = {
    'controller.py': 'Scripts/ProductSplit/sdk_mini_composition.py',
    'helper.py': 'Scripts/Runtime/current_preparation_reuse.py',
    'workflow.yml': '.github/workflows/validate-app-split.yml',
    'spec.json': 'Scripts/ProductSplit/sdk_mini_composition_inputs.json',
}


def identity(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'gitBlob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def output(name, value):
    (ROOT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


splices = json.loads((ROOT / 'source-splices.json').read_text())
typed = json.loads((ROOT / 'spec-operations.json').read_text())
pairs = []
declarations = {}
for name, repository_path in PATHS.items():
    before = (ROOT / 'before' / name).read_bytes()
    after = (ROOT / 'after' / name).read_bytes()
    if name != 'spec.json':
        rows = [row for row in splices if row['file'] == name]
        current = before
        for row in rows:
            at = row['byteOffset']; old = row['before'].encode(); new = row['after'].encode()
            assert current[at:at + len(old)] == old
            current = current[:at] + new + current[at + len(old):]
        assert current == after
        for row in reversed(rows):
            at = row['byteOffset']; old = row['before'].encode(); new = row['after'].encode()
            assert current[at:at + len(new)] == new
            current = current[:at] + old + current[at + len(new):]
        assert current == before
    else:
        current = json.loads(before)
        for row in typed:
            parent = current
            for key in row['path'][:-1]:
                parent = parent[key]
            assert list(parent) == row['parentKeyOrderBefore']
            assert (row['path'][-1] in parent) == row['beforePresent']
            if row['beforePresent']:
                assert parent[row['path'][-1]] == row['before']
            parent[row['path'][-1]] = row['after']
            assert list(parent) == row['parentKeyOrderAfter']
        assert (json.dumps(current, ensure_ascii=False, indent=2) + '\n').encode() == after
        for row in reversed(typed):
            parent = current
            for key in row['path'][:-1]:
                parent = parent[key]
            assert list(parent) == row['parentKeyOrderAfter']
            assert parent[row['path'][-1]] == row['after']
            if row['beforePresent']:
                parent[row['path'][-1]] = row['before']
            else:
                del parent[row['path'][-1]]
            assert list(parent) == row['parentKeyOrderBefore']
        assert (json.dumps(current, ensure_ascii=False, indent=2) + '\n').encode() == before
    pairs.append({'path': repository_path, 'mode': '100644', 'localName': name,
                  'before': identity(before), 'after': identity(after),
                  'wholeForward': 'PASS', 'wholeInverse': 'PASS'})
    if name.endswith('.py'):
        def definitions(raw):
            text = raw.decode(); tree = ast.parse(text)
            return {node.name: ast.get_source_segment(text, node).encode()
                    for node in tree.body if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
        old, new = definitions(before), definitions(after)
        declarations[name] = {
            'added': [{ 'name': name, **identity(new[name])} for name in sorted(new.keys() - old.keys())],
            'removed': sorted(old.keys() - new.keys()),
            'changed': [{'name': name, 'before': identity(old[name]), 'after': identity(new[name])}
                        for name in sorted(old.keys() & new.keys()) if old[name] != new[name]],
            'unchanged': [{'name': name, **identity(old[name])}
                          for name in sorted(old.keys() & new.keys()) if old[name] == new[name]],
        }
        assert not declarations[name]['removed']

before_workflow = (ROOT / 'before/workflow.yml').read_text()
after_workflow = (ROOT / 'after/workflow.yml').read_text()
marker = '\n  sdk-mini-composition:\n'
assert before_workflow.split(marker)[0] == after_workflow.split(marker)[0]
assert after_workflow.split(marker)[1].count('fetch-depth: 17') == 1
assert 'fetch-depth: 16' not in after_workflow.split(marker)[1]
controller = (ROOT / 'after/controller.py').read_text()
tree = ast.parse(controller)
head = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'head_scope')
call = next(node for node in ast.walk(head) if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute) and node.func.attr == 'run'
            and node.args and isinstance(node.args[0], ast.List))
operands = ast.literal_eval(call.args[0])[2:]
depth = max(word.count('^1') + word.count('^2') for word in operands)
assert len(operands) == 36 and depth == 16
helper = (ROOT / 'after/helper.py').read_text()
old_helper = (ROOT / 'before/helper.py').read_text()
assert helper[:helper.index('def require(')] == old_helper[:old_helper.index('def require(')]
assert 'PHASE_MAX_DIRECT_CALLS = {"restore": 60, "lifetime-reuse": 7, "paired": 5}' in controller
spec = json.loads((ROOT / 'after/spec.json').read_bytes())
assert spec['ready'] is False
assert spec['fixedSources']['Scripts/Runtime/current_preparation_reuse.py'] == {
    key: identity(helper.encode())[key] for key in ('bytes', 'sha256')}
native_receipt_fn = next(node for node in tree.body if isinstance(node, ast.FunctionDef)
                         and node.name == 'retain_native_compiler_receipts')
receipt_pin = identity(ast.get_source_segment(controller, native_receipt_fn).encode())
assert receipt_pin['sha256'] == '0255cd512f19fe66c663553447da96e9896715c6f013578be751533aaa15be68'
inverse = {
    'schema': 'hanlin-host-refresh-whole-four-file-inverse-v1',
    'base': {'repository': 'davidpovarsky/hanlin-ai',
             'commit': '48a0f040c6fa9c63c6c81946dee8586da55b3339',
             'tree': '61b2df3697b4445570d6b6a6b5222be0d71e257f'},
    'status': 'WHOLE_FORWARD_AND_REVERSE_PASS', 'files': pairs,
    'sourceFormat': 'SEQUENTIAL_UTF8_BYTE_OFFSET_SPLICES', 'sourceOperations': splices,
    'specFormat': 'TYPED_JSON_REPLACE_OR_APPEND_WITH_EXACT_PARENT_KEY_ORDER',
    'specOperations': typed,
    'jsonEncoding': 'UTF8 ensure_ascii=false indent=2 final newline; exact full roundtrip',
}
output('full-inverse.json', inverse)
output('declaration-proof.json', declarations)
output('qualification.json', {
    'schema': 'hanlin-host-refresh-source-qualification-v1', 'status': 'PASS_SOURCE_ONLY',
    'sourcePairs': pairs, 'sourceSplices': len(splices), 'typedJSONOperations': len(typed),
    'wholeForwardInverse': 'PASS', 'localPythonAST': {'files': 2, 'status': 'PASS_PARSE_ONLY'},
    'originalOtherWorkflowJobs': 'WHOLE_PREFIX_IDENTICAL',
    'sourceLineage': {'requiredParent': inverse['base']['commit'], 'exactDiff': '4M',
                      'ancestorOperands': len(operands), 'maximumParentDepth': depth, 'checkoutFetchDepth': 17},
    'nativeReceiptRetentionPeer': {'agent': 'apple_release', 'status': 'PASS_SOURCE_ONLY',
        'function': receipt_pin, 'scope': 'Exact original2da5 fields, original file ownership/copy functions, archive/member/physical joins; no artifact or runtime read'},
    'unchangedExecutionAuthorities': {
        'originalOwner': spec['fixedSources']['Scripts/ProductSplit/query_isolation_route.py'],
        'observedOwner': spec['companionContinuation']['observedOwner'],
        'witnessedMonitor': spec['companionContinuation']['witnessedMonitor'],
        'originalNativeValidator': spec['fixedSources']['Scripts/SDK/native_artifacts.py'],
        'originalPairedRunner': spec['companionExport']['originalPairedRunner'],
        'originalExporter': spec['companionExport']['exporter'],
        'genuineUnmodifiedFive': spec['unmodifiedFiveReuse']['origin'],
    },
    'originalFixtureProductionAndPairedTestBodies': 'UNCHANGED',
    'nativeCurrentInputCount': 16, 'reusedWholeArchives': 19, 'freshHostArchive': 'HanlinNodeHostSupport',
    'currentGenuineSDKInputCountRequired': 404,
    'admittedSDKInputChanges': spec['preparationEvidenceReuse']['hostRefresh']['changedProductionInputPaths'] +
                             spec['preparationEvidenceReuse']['hostRefresh']['genuinelyRegeneratedDocumentPaths'],
    'budget': json.loads((ROOT / 'budget-proof.json').read_text()),
    'scopeLimits': ['No current Host, companion, Expo ABI, Application or device acceptance claimed.',
        'Whole historical Host/failed aggregate receipts stay unchanged.',
        'Nineteen unchanged native/support archives do not prove current consumer ABI compatibility.',
        'The current Application9e Node Host catalog cannot inherit this companion-specific404 fingerprint.',
        'The actual producer Xcode of ExpoUI/ExpoAsset is UNKNOWN until the two exact original receipts are retained.'],
    'runtime': 'NOT_RUN', 'newPredicateTests': 'NOT_RUN', 'dispatch': 'NOT_REQUESTED_OR_EXECUTED',
})
output('receiver-shape.json', {
    'schema': 'hanlin-current-host-refresh-receiver-shape-v1', 'status': 'INACTIVE_SOURCE_CONTRACT',
    'originalBoundCompatibilityGit': 'fa03e243315499185bef58e8b924596acefd445b',
    'sourceDelta': 'Four named controls only, direct48; all eighteen Application and sixteen paired physical source rows plus two primary-only roles are unchanged.',
    'actualProofRequired': {
        'composition-preparation-reuse-admission.json': {'status': 'VERIFIED_CURRENT_HOST_REFRESH_AND_NATIVE_REUSE',
            'host.status': 'EXECUTED_PASS', 'host.origin': 'Actual current repository/source/tree/run/attempt',
            'host.currentSourceBinding': 'Original151 physical current input closure',
            'host.sdkInputCount': 404, 'host.originalSDKManifest': 'Whole fresh actual stage-sdk output',
            'host.originalSDKBefore': 'Whole original5fa SDK manifest; origin unchanged',
            'host.preparedDocumentOutputs': 'Exactly four original generated documentation outputs',
            'sourceCensus.originalGeneratedDocumentationDifferences': 'Whole old/current identity rows, explicit only',
            'foreground.executedCurrentForegroundTests': False},
        'composition-current-native-adoption.json': {'status': 'VERIFIED_CURRENT_HOST_PUBLICATION_AND_NATIVE19_REUSE',
            'publicationExecutedHere': True, 'frameworkConstructionRequested': False,
            'currentHostRefresh': 'Actual current originals, complete original catalog and native19 byte joins'},
        'host-refresh/native-compiler-identities.original.json': {
            'status': 'WHOLE_ORIGINAL_ARCHIVE_AND_INSTALLED_RECEIPTS_RETAINED',
            'consumerABIOrCompilerCompatibility': 'NOT_RUN'},
        'composition-lifetime.receipt.json': 'Original unmodified-five reuse only; zero current focused tests/resolves',
        'paired-product/producer-manifest.json': 'Still requires genuine current MiniApps compilation and original export; pending'},
    'actualRunID': None, 'actualCompanionProduct': None, 'activation': False,
})
print(json.dumps({'fourWholeInverses': 'PASS', 'splices': len(splices), 'jsonOperations': len(typed),
                  'receiptPeerWholeSHA': receipt_pin['sha256'], 'runtime': 'NOT_RUN'}))
