"""Adopt a complete genuine hosted native producer into the current SDK source.

The native run, source and immutable receipt keep their original identity. The
new consumer compiles the same original generated/native ABI with the explicit
TorahKit414 package transition and exact private pasteboard compiler correction;
it never claims it produced the donor bytes or that all app source is identical.
"""
import importlib.util
import json
import os
from pathlib import Path
import re

from local_execution import require, sha, git
from hosted_compiler_source import verify as verify_compiler_source

NATIVE_SOURCE = '04e0ab2c916542597a40f3a84669cee7fc44d529'
NATIVE_TREE = '431fcd6c4f8f0fe4f0fe12225275a1a7ea6eab94'
NATIVE_RUN = '46259857756'
BRANCH = 'codex/otzaria-wave1-sdk-shared-deps-20261129'
WORKFLOW = '.github/workflows/otzaria-current-original-sdk.yml'
REPOSITORY = 'davidpovarsky/anytype-swift'
EQUAL_SCOPES = ('Anytype/Resources', 'OriginalEditorFramework',
                'Dependencies/Middleware', 'Modules/ProtobufMessages',
                'Tools/OriginalEditor/ABIPinnedWrapper',
                'Tools/OriginalEditor/build_current_import_abi.py',
                'Tools/OriginalEditor/import_abi_input.py',
                'Tools/OriginalEditor/fresh_swift_input.py',
                'Tools/OriginalEditor/reused_abi_history.py',
                'Tools/PinkhaNativeDerived')


def verify(root, path, digest, source):
    root, path = Path(root).resolve(), Path(path)
    require(path.is_file() and not path.is_symlink() and path.resolve() == path
            and path.is_relative_to(root / 'build') and re.fullmatch(r'[a-f0-9]{64}', digest or '')
            and sha(path) == digest, 'Exact owned hosted SDK/native adoption receipt required')
    value = json.loads(path.read_bytes())
    manifest_path = root / 'Tools/OriginalEditor/HostedSDK/native-producer.json'
    manifest = json.loads(manifest_path.read_bytes())
    require(value.get('schema') == 'otzaria.hosted-original-native-sdk-adoption/1'
            and value.get('consumer_source_sha') == source['head_sha'] == git(root, 'rev-parse', 'HEAD')
            and value.get('native_source_sha') == NATIVE_SOURCE and value.get('native_run_id') == NATIVE_RUN
            and value.get('native_manifest_sha256') == sha(manifest_path)
            and value.get('native_receipts_modified') is False
            and value.get('native_builds_replayed') == 0 and value.get('full_sdk_accepted') is False
            and value.get('editor_ui_accepted') is False,
            'Native adoption identity or scope differs')
    require(source['execution_identity']['producer_kind'] == 'github-actions'
            and source['execution_identity']['source_sha'] == os.environ.get('GITHUB_SHA')
            and source['execution_identity']['run_id'] == os.environ.get('GITHUB_RUN_ID')
            and os.environ.get('GITHUB_REPOSITORY') == REPOSITORY
            and os.environ.get('GITHUB_REF') == 'refs/heads/' + BRANCH
            and os.environ.get('GITHUB_WORKFLOW_REF') == REPOSITORY + '/' + WORKFLOW + '@refs/heads/' + BRANCH,
            'Current SDK consumer is not its actual hosted execution')
    native = Path(value['native_root'])
    require(native.is_absolute() and native == native.resolve() == root.parent
            and git(native, 'rev-parse', 'HEAD') == NATIVE_SOURCE
            and git(native, 'rev-parse', 'HEAD^{tree}') == NATIVE_TREE,
            'Native source must retain its real source tree and original absolute build root')
    controls = native / 'build/hosted-controller'
    final = json.loads((controls / 'PINNED_FINAL.json').read_bytes())
    retention = json.loads((controls / 'PINNED_RETENTION.json').read_bytes())
    require(sha(controls / 'PINNED_FINAL.json') == manifest['final']['digest'].removeprefix('sha256:')
            and sha(controls / 'PINNED_RETENTION.json') == manifest['retention']['digest'].removeprefix('sha256:')
            and final['status'] == 'PASS_NATIVE_ABI' and final['source_sha'] == NATIVE_SOURCE
            and final['run_id'] == NATIVE_RUN and final['builder_exit_code'] == 0
            and final['private_retention_asset']['id'] == manifest['retention']['id']
            and retention['qualification_status'] == retention['original_verifier_status'] == 'PASS'
            and retention['native_producer_success'] is True and retention['collector_errors'] == []
            and retention['missing_required_current_files'] == []
            and retention['source_sha'] == NATIVE_SOURCE and retention['run_id'] == NATIVE_RUN,
            'Pinned actual native controller or retained original-verifier closure did not pass')
    admission = native / 'build/hosted-native-evidence/ABI_INPUT.json'
    builder = native / 'build/hosted-native-evidence/RESULT.json'
    result = json.loads(builder.read_bytes())
    require(sha(builder) == final['native_result_sha256'] and result['status'] == 'PASS'
            and result['input_receipt'] == str(admission)
            and result['input_receipt_sha256'] == sha(admission), 'Actual native terminal receipt differs')
    identity = json.loads(admission.read_bytes())['github_execution']
    require(identity['source_sha'] == NATIVE_SOURCE and identity['run_id'] == NATIVE_RUN
            and identity['run_attempt'] == '1', 'Native receipt was relabeled as the new SDK producer')
    helper_path = native / 'Tools/OriginalEditor/hosted_import_abi_input.py'
    spec = importlib.util.spec_from_file_location('actual_original_hosted_native_input', helper_path)
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    admitted = helper.verify(native, admission, sha(admission),
                             {'head_sha': NATIVE_SOURCE, 'execution_identity': identity})
    equivalence = {}
    for scope in EQUAL_SCOPES:
        donor, consumer = (git(folder, 'rev-parse', 'HEAD:' + scope) for folder in (native, root))
        require(donor == consumer, 'A current SDK native/compiler source differs from the qualified donor: ' + scope)
        equivalence[scope] = donor
    compiler_adoption = verify_compiler_source(root, native)
    transition = source['generated_import_source']['shared_torah_dependency_adoption']
    require(transition['native_abi_input_changes'] == 0 and transition['generated_source_changes'] == 0
            and transition['unchanged_package_pins'] == 66
            and transition['after_revision'] == '414e0d3e95d53509381d233a23fcdd28ef24167a'
            and transition['current_source'] == source['head_sha'],
            'Current package composition lacks its exact generated/native source proof')
    names = sorted(p.relative_to(root).as_posix() for p in (root / helper.LIB).rglob('*') if p.is_file())
    require(names == sorted(row['path'] for row in admitted['lib_files']),
            'Current SDK Lib membership differs from the actual native producer')
    for row in admitted['lib_files']:
        helper.exact_file(root, row)
    return {'schema': 'otzaria.hosted-original-native-sdk-adoption/1', 'status': 'PASS',
        'app_source_sha': source['head_sha'], 'producer_kind': 'github-actions',
        'native_producer_source_sha': NATIVE_SOURCE, 'native_producer_run_id': NATIVE_RUN,
        'native_producer_identity': identity, 'native_receipt_sha256': sha(admission),
        'native_manifest_sha256': sha(manifest_path), 'adoption_receipt_sha256': digest,
        'original_native_qualification': admitted, 'native_qualification': admitted['native_qualification'],
        'equivalent_source_scopes': equivalence,
        'reviewed_private_compiler_source_adoption': compiler_adoption,
        'lib_files': admitted['lib_files'], 'native_receipts_modified': False,
        'native_builds_replayed': 0, 'generated_files_verified': 733,
        'generated_files_written': 0, 'full_sdk_accepted': False, 'editor_ui_accepted': False}
