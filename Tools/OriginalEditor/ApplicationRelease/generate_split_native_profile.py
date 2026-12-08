"""Bind the original native export seals to one actually prepared new source.

This only records input identity. It never signs, compiles or qualifies a product.
The derived adapters retain every original source and sealing predicate.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

BASE = '4a8049283c41cd72d08f22b66b58f0c2066b0c02'
PREFIX = 'Tools/OriginalEditor/ApplicationRelease/'
OLD_SOURCE = 'f34d0ffecf613c1219ac5bab00ae2bde2ca03507'
OLD_SDK = '50b69740252c519d46a46ec0e766b17cf25c8064'
BRANCH = 'otz/original-editor-app-successor-475cf768'
PROFILE_NAME = 'application-split-native-source.json'
ADDITIONAL_NAME = 'application-split-additional-native-signing.json'
CLANG_NAME = 'application-split-hanlin-clang-source.json'
MANIFEST_NAME = 'SPLIT_NATIVE_PROFILE_INVERSE.json'
NAMES = (
    'application_native_simulator_signing.py',
    'application_additional_native_seals.py',
    'application_native_source_identity.py',
    'application_additional_native_source.py',
    'application-native-simulator-source-fresh05.json',
    'application-additional-native-signing.json',
    'native-simulator-signing-original.json',
    'application_native_device_export.py',
    'application_python_device_export.py',
    'application_python_device_source.py',
    'application_source_owner.py',
    'verify_application_framework_ownership.py',
    'application_hanlin_clang.py',
    'application_clang_product_closure.py',
    'application-hanlin-clang-source.json',
    'run_release.py',
    'release_ownership.py',
    'release_clang.py',
    'archived_packet_inputs.py',
    'application_consumer_failure_capture.py',
    'release_launch_services.py',
)


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()


def file_identity(raw):
    return {'bytes': len(raw), 'sha256': digest(raw)}


def git(root, *args):
    return subprocess.check_output(['git', '--no-replace-objects', '-C', str(root), *args], timeout=60)


def original_files(control):
    originals = {name: git(control, 'show', BASE + ':' + PREFIX + name) for name in NAMES}
    for name, raw in originals.items():
        require((Path(control) / PREFIX / name).read_bytes() == raw,
                'Historical native source or signing helper changed: ' + name)
    return originals


def validate_binding(record, before, source_root):
    source_root = Path(source_root)
    app = before['assistant_dependency_source']['application_sdk']
    identity = before['execution_identity']
    local = identity['local_execution']
    require(re.fullmatch('[0-9a-f]{40}', record['source_sha'])
            and record['source_sha'] != OLD_SOURCE
            and record['source_sha'] == before['head_sha'] == local['source_sha']
            and local['head_branch'] == BRANCH
            and local['root'] == str(source_root)
            and identity['producer_kind'] == 'local-mac'
            and before['run_id'] == identity['run_id'] == local['execution_id']
            and re.fullmatch('local-[0-9a-f-]{36}', identity['run_id'])
            and local['host']['system'] == 'Darwin'
            and local['host']['architecture'] == 'arm64',
            'Native profile is not the actual new original Mac compiler source')
    require(re.fullmatch('[0-9a-f]{40}', record['revision'])
            and record['revision'] != OLD_SDK
            and record['revision'] == before['assistant_dependency_source']['hanlin_source']
            and record['source_contract_sha256'] == app['sourceContractSHA256']
            and app['mode'] == 'application-v1',
            'Native profile has a different original Hanlin source contract')
    require(record['complete_physical_inventory_entries'] == app['completePhysicalInventoryEntries']
            and record['application_source_state_sha256']
                == before['assistant_dependency_source']['application_source_adoption']['source_manifest_sha256']
            and re.fullmatch('[0-9a-f]{40}', record['sdk_tree']),
            'Native ownership binding differs from the actual complete source observation')
    observed = Path(record['compiled_source_observation']['path'])
    require(observed == Path(local['evidence_root']) / 'source-before.json'
            and observed.is_relative_to(source_root / 'build')
            and record['framework_acceptance'] is False,
            'Native profile borrowed a different compiler observation')


def republished_artifact(original, current, release_tag):
    """Bind a new release URL only when every original payload field is exact."""
    require(isinstance(original, dict) and isinstance(current, dict)
            and set(original) == set(current)
            and {k: v for k, v in original.items() if k != 'url'}
                == {k: v for k, v in current.items() if k != 'url'},
            'Republished native artifact changed original payload identity')
    require(isinstance(release_tag, str)
            and re.fullmatch('sdk-native-v1-[a-f0-9]{64}', release_tag),
            'Unbound native artifact publication tag')
    pieces = original.get('url', '').rsplit('/', 2)
    require(len(pieces) == 3
            and pieces[0].startswith('https://github.com/')
            and pieces[0].endswith('/releases/download')
            and re.fullmatch('sdk-native-v1-[a-f0-9]{64}', pieces[1])
            and pieces[2] == original['archive']
            and current.get('url') == pieces[0] + '/' + release_tag + '/' + pieces[2],
            'Republished native artifact changed source or archive URL')
    return copy.deepcopy(current)


def derive(originals, record, additional):
    """Render only literal source binding/import changes; never edit predicates."""
    require(set(originals) == set(NAMES), 'Incomplete original native profile closure')
    old_record = json.loads(originals['application-native-simulator-source-fresh05.json'])
    old_additional = json.loads(originals['application-additional-native-signing.json'])
    require(record['schema'] == old_record['schema']
            and record['legacy_profile_sha256'] == digest(originals['native-simulator-signing-original.json'])
            and set(record['source_files']) == set(old_record['source_files'])
            and set(record['sdk_files']) == set(old_record['sdk_files'])
            and record['source_files']['Tools/Hanlin/prepare_application_sdk.py']
                == old_record['source_files']['Tools/Hanlin/prepare_application_sdk.py'],
            'Original native source profile scope or preparer changed')
    republished_artifact(old_record['python_artifact'], record['python_artifact'],
                         record['catalog_release_tag'])
    expected = copy.deepcopy(old_additional)
    expected['source_revision'] = record['source_sha']
    expected_source = expected['profiles']['TNSWidgets.framework']['original_source']
    expected_source['catalog_sha256'] = record['catalog_sha256']
    expected_source['artifact'] = republished_artifact(
        old_additional['profiles']['TNSWidgets.framework']['original_source']['artifact'],
        additional['profiles']['TNSWidgets.framework']['original_source']['artifact'],
        record['catalog_release_tag'])
    require(additional == expected,
            'Additional native profile changed original bytes, artifacts, modes or predicates')
    native_raw, additional_raw = encoded(record), encoded(additional)
    clang_profile = json.loads(originals['application-hanlin-clang-source.json'])
    clang_profile.update(revision=record['revision'], tree=record['sdk_tree'],
        original_application_source_contract_sha256=record['source_contract_sha256'],
        original_native_catalog_sha256=record['catalog_sha256'])
    clang_profile['historical_original_declaration_evidence'] = clang_profile.pop('compiled_input')
    clang_profile['current_compiler_input_status'] = 'NOT_RUN_REQUIRE_EXACT_CURRENT_COMPILER_MATCH'
    replacements = {
        'application_native_simulator_signing.py': [
            ('from application_native_source_identity import source_identity as actual_application_source',
             'from application_split_native_source_identity import source_identity as actual_application_source')],
        'application_additional_native_seals.py': [
            ("PROFILE = HERE / 'application-additional-native-signing.json'", "PROFILE = HERE / '" + ADDITIONAL_NAME + "'"),
            ("REVISION = '" + OLD_SOURCE + "'", "REVISION = '" + record['source_sha'] + "'"),
            ("PROFILE_SHA256 = '" + digest(originals['application-additional-native-signing.json']) + "'",
             "PROFILE_SHA256 = '" + digest(additional_raw) + "'"),
            ('from application_additional_native_source import source_identity as original_additional_source',
             'from application_split_additional_native_source import source_identity as original_additional_source')],
        'application_native_source_identity.py': [
            ("PIN=Path(__file__).with_name('application-native-simulator-source-fresh05.json')", "PIN=Path(__file__).with_name('" + PROFILE_NAME + "')"),
            ("SOURCE='" + OLD_SOURCE + "'", "SOURCE='" + record['source_sha'] + "'"),
            ("REVISION='" + OLD_SDK + "'", "REVISION='" + record['revision'] + "'")],
        'application_additional_native_source.py': [
            ('from application_native_source_identity import source_identity as application_identity',
             'from application_split_native_source_identity import source_identity as application_identity'),
            ("SOURCE='" + OLD_SOURCE + "'", "SOURCE='" + record['source_sha'] + "'"),
            ('from application_additional_native_seals import observe_original',
             'from application_split_additional_native_seals import observe_original')],
        'application_native_device_export.py': [
            ('from application_native_source_identity import source_identity as original_identity',
             'from application_split_native_source_identity import source_identity as original_identity')],
        'application_python_device_export.py': [
            ('from application_python_device_source import source_identity as original_application_device_identity',
             'from application_split_python_device_source import source_identity as original_application_device_identity')],
        'application_python_device_source.py': [
            ('from application_native_source_identity import source_identity as application_identity',
             'from application_split_native_source_identity import source_identity as application_identity'),
            ('from application_python_device_export import read_profile',
             'from application_split_python_device_export import read_profile'),
            ('from application_python_device_export import observe_original',
             'from application_split_python_device_export import observe_original')],
        'application_source_owner.py': [
            ('SOURCE="' + OLD_SOURCE + '"', 'SOURCE="' + record['source_sha'] + '"'),
            ('SDK="' + OLD_SDK + '"', 'SDK="' + record['revision'] + '"'),
            ('STATE_SHA="05c79cd454d7c3cc516e4aef53014d7ca40284f23bf5c049beb3e299163306ca"',
             'STATE_SHA="' + record['application_source_state_sha256'] + '"'),
            ('=="982407501c642641a5cba81903634694d1f31854dd586821ff944af3d39d0e01"',
             '=="' + record['source_contract_sha256'] + '"'),
            ('==27532', '==' + str(record['complete_physical_inventory_entries']))],
        'verify_application_framework_ownership.py': [
            ('sys.path.insert(0, str(Path(__file__).resolve().parents[1]))',
             "# Imported consumers keep their source-bound module search path.\n# A standalone invocation resolves source helpers from its explicit actual root.\nif __name__ == '__main__':\n    source_parser = argparse.ArgumentParser(add_help=False)\n    source_parser.add_argument('--root', type=Path, required=True)\n    source_args, _ = source_parser.parse_known_args()\n    sys.path.insert(0, str(source_args.root / 'Tools/OriginalEditor'))"),
            ('from application_source_owner import expected_source',
             'from application_split_source_owner import expected_source')],
        'application_hanlin_clang.py': [
            ("PIN_PATH = Path(__file__).with_name('application-hanlin-clang-source.json')",
             "PIN_PATH = Path(__file__).with_name('" + CLANG_NAME + "')"),
            ("REVISION = '" + OLD_SDK + "'", "REVISION = '" + record['revision'] + "'")],
        'application_clang_product_closure.py': [
            ('from application_hanlin_clang import HanlinDeclarations',
             'from application_split_hanlin_clang import HanlinDeclarations')],
    }
    replacements['application_consumer_failure_capture.py'] = [
        ("'Pinkha-UI27-' + preflight['run_id'] + '-ipad'",
         "'OriginalEditor-Release-' + preflight['run_id'] + '-ipad'"),
    ]
    replacements['release_launch_services.py'] = [
        ('from release_consumer_failure_capture import (',
         'from application_split_release_consumer_failure_capture import ('),
    ]
    # Release uses the same actual new source and preserves the original
    # compiler, signing, API, resource, ownership and archive predicates.
    replacements.update({
        'run_release.py': [
            ('    root, work, evidence = args.root, args.work, args.evidence\n',
             "    root, work, evidence = args.root, args.work, args.evidence\n    source_tools = root / 'Tools/OriginalEditor'\n    sys.path.insert(0, str(source_tools))\n    receipt['source_reader_modules'] = {}\n    for name in ('application_framework_profile', 'application_local_execution',\n                 'application_control_adaptation', 'application_source_transition'):\n        relative = 'Tools/OriginalEditor/' + name + '.py'\n        path = root / relative\n        module = __import__(name)\n        require(path.is_file() and not path.is_symlink() and path.resolve(strict=True) == path\n                and Path(getattr(module, '__file__', '')) == path,\n                'Release source reader came from a different source root or cached module: ' + name)\n        raw = path.read_bytes()\n        require(raw == subprocess.check_output(\n                    ['git', '--no-replace-objects', '-C', str(root), 'show',\n                     args.sdk_source + ':' + relative], timeout=60),\n                'Release source reader differs from the exact committed SDK source: ' + name)\n        receipt['source_reader_modules'][name] = {\n            'path': str(path), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}\n"),
            ('from release_consumer_failure_capture import combine_launch_help, prepare_launch_capture',
             'from application_split_release_consumer_failure_capture import combine_launch_help, prepare_launch_capture'),
            ('from release_launch_services import capture_launch_service_events',
             'from application_split_release_launch_services import capture_launch_service_events'),
            ("str(root / 'Tools/OriginalEditor/HostedRelease/release_consumer_failure_capture.py')",
             "str(Path(__file__).with_name('application_split_release_consumer_failure_capture.py'))"),
            ('        actual_resource_runs(root, evidence, derived, app, checked, oracle, receipt)',
             "        from application_release_capture_identity import capture_identity\n        with capture_identity(root, evidence, execution, descriptor, control, checked, before) as capture_binding:\n            receipt['capture_identity'] = capture_binding\n            write(evidence / 'execution.json', receipt)\n            actual_resource_runs(root, evidence, derived, app, checked, oracle, receipt)"),
            ('from application_release_package_cache import stage',
             'from application_split_release_package_cache import stage'),
            ('from application_native_simulator_signing import ',
             'from application_split_native_simulator_signing import '),
            ('from application_additional_native_seals import ',
             'from application_split_additional_native_seals import '),
            ('from application_native_device_export import ',
             'from application_split_native_device_export import '),
            ('from application_python_device_export import ',
             'from application_split_python_device_export import '),
            ('from application_hanlin_clang import ',
             'from application_split_hanlin_clang import '),
            ('from release_clang import export_clang_declarations',
             'from application_split_release_clang import export_clang_declarations'),
            ('from release_ownership import verify_ownership',
             'from application_split_release_ownership import verify_ownership'),
            ('from archived_packet_inputs import debug_control_binding',
             'from application_split_archived_packet_inputs import debug_control_binding'),
        ],
        'release_ownership.py': [
            ('from verify_application_framework_ownership import ',
             'from verify_application_split_framework_ownership import '),
            ('from application_source_owner import expected_source',
             'from application_split_source_owner import expected_source'),
        ],
        'release_clang.py': [
            ('from application_hanlin_clang import HanlinDeclarations',
             'from application_split_hanlin_clang import HanlinDeclarations'),
        ],
        'archived_packet_inputs.py': [
            ('before["head_sha"]=="' + OLD_SOURCE + '"',
             'before["head_sha"]=="' + record['source_sha'] + '"'),
            ('observation.get("schema")=="otzaria.original-editor.application-debug-control/1"',
             'observation.get("schema")=="otzaria.original-editor.local-split-host/1"'),
            ('    from application_postbuild_input import qualified_postbuild_proof',
             '    from application_split_admission import verify_release_debug_split\n'
             '    verify_release_debug_split(q, before)\n'
             '    from application_postbuild_input import qualified_postbuild_proof'),
        ],
    })
    release_names = {
        'application_consumer_failure_capture.py': 'application_split_release_consumer_failure_capture.py',
        'release_launch_services.py': 'application_split_release_launch_services.py',
        'run_release.py': 'run_application_split_release.py',
        'release_ownership.py': 'application_split_release_ownership.py',
        'release_clang.py': 'application_split_release_clang.py',
        'archived_packet_inputs.py': 'application_split_archived_packet_inputs.py',
    }
    generated = {PROFILE_NAME: native_raw, ADDITIONAL_NAME: additional_raw, CLANG_NAME: encoded(clang_profile)}
    rows = []
    for old_name, edits in replacements.items():
        text = originals[old_name].decode()
        for old, new in edits:
            require(text.count(old) == 1, 'Ambiguous original native adaptation: ' + old_name)
            text = text.replace(old, new, 1)
        new_name = release_names.get(old_name, old_name.replace('application_', 'application_split_', 1))
        generated[new_name] = text.encode()
        rows.append({'original': old_name, 'original_sha256': digest(originals[old_name]),
                     'derived': new_name, 'derived_sha256': digest(text.encode()), 'edits': edits})
    manifest = {'schema': 'otzaria.original-editor.split-native-profile-inverse/1',
        'original_source': BASE, 'source_sha': record['source_sha'], 'hanlin_source': record['revision'],
        'source_observation': record['compiled_source_observation'],
        'original_files': {n: file_identity(raw) for n, raw in originals.items()},
        'derived_files': {n: file_identity(raw) for n, raw in generated.items()},
        'adapters': rows, 'historical_helpers_modified': False,
        'native_seal_predicates_modified': False, 'framework_acceptance': False}
    generated[MANIFEST_NAME] = encoded(manifest)
    return generated, manifest


def prepare(root, evidence, control, destination):
    root, evidence, control, destination = map(Path, (root, evidence, control, destination))
    require(all(p.is_absolute() and p.resolve(strict=True) == p and not p.is_symlink()
                for p in (root, evidence, control)) and not destination.exists(),
            'Aliased native profile input or existing output')
    sys.path[:0] = [str(control / PREFIX), str(root / 'Tools/OriginalEditor'), str(root / 'Tools/Hanlin')]
    from application_framework_profile import source_observation
    from application_local_execution import machine_identity
    from application_native_simulator_signing import regular_file
    originals = original_files(control)
    previous = json.loads(originals['application-native-simulator-source-fresh05.json'])
    original_profile = json.loads(originals['native-simulator-signing-original.json'])
    additional = json.loads(originals['application-additional-native-signing.json'])
    before_path = evidence / 'source-before.json'
    before_raw = regular_file(before_path, root)
    before = json.loads(before_raw)
    require(source_observation(root) == before
            and before['execution_identity']['local_execution']['host'] == machine_identity(),
            'Actual original source observation or compiler host changed')
    sdk = root / 'Dependencies/Hanlin'
    catalog_raw = regular_file(sdk / 'docs/native-artifacts.json', root)
    catalog = json.loads(catalog_raw)
    python = [x for x in catalog['artifacts'] if x['target'] == 'Python']
    widgets = [x for x in catalog['artifacts'] if x['target'] == 'TNSWidgets']
    require(len(python) == len(widgets) == 1,
            'Missing or ambiguous original Python or TNSWidgets artifact')
    republished_artifact(previous['python_artifact'], python[0], catalog['releaseTag'])
    widget_source = additional['profiles']['TNSWidgets.framework']['original_source']
    widget_source['artifact'] = republished_artifact(
        widget_source['artifact'], widgets[0], catalog['releaseTag'])
    record = {'schema': previous['schema'], 'framework_acceptance': False,
        'source_sha': before['head_sha'],
        'revision': before['assistant_dependency_source']['hanlin_source'],
        'source_contract_sha256': before['assistant_dependency_source']['application_sdk']['sourceContractSHA256'],
        'legacy_profile_sha256': digest(originals['native-simulator-signing-original.json']),
        'compiled_source_observation': {'path': str(before_path), 'identity': file_identity(before_raw)},
        'source_files': {p: file_identity(regular_file(root / p, root)) for p in previous['source_files']},
        'sdk_files': {p: file_identity(regular_file(sdk / p, root)) for p in previous['sdk_files']},
        'installation': file_identity(regular_file(sdk / '.hanlin-sdk/installation.json', root)),
        'native_installation': file_identity(regular_file(sdk / '.hanlin-sdk/native-artifacts-installed.json', root)),
        'generated_package_sha256': digest(regular_file(sdk / 'Package.swift', root)),
        'catalog_sha256': digest(catalog_raw), 'catalog_release_tag': catalog['releaseTag'],
        'python_artifact': python[0]}
    record.update(sdk_tree=git(sdk, 'rev-parse', 'HEAD^{tree}').decode().strip(),
        application_source_state_sha256=digest(regular_file(root / 'Tools/OriginalEditor/ApplicationSDK50b/source-transition.json', root)),
        complete_physical_inventory_entries=before['assistant_dependency_source']['application_sdk']['completePhysicalInventoryEntries'])
    validate_binding(record, before, root)
    require(digest(regular_file(root / 'Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved', root))
            == additional['original_lock_sha256'], 'Original79 dependency lock changed')
    for p, expected in original_profile['source_files'].items():
        require(file_identity(regular_file(root / p, root)) == expected, 'Legacy native source bytes changed: ' + p)
    require(file_identity(regular_file(sdk / original_profile['prepared_package_path'], root))
            == {k: original_profile['prepared_package'][k] for k in ('bytes', 'sha256')},
            'Original IOSSystemLite package changed')
    clang_profile = json.loads(originals['application-hanlin-clang-source.json'])
    canonical = root / 'build/application50b-clang-source'
    require(canonical.is_dir() and canonical.resolve(strict=True) == canonical and not canonical.is_symlink()
            and git(canonical, 'rev-parse', 'HEAD').decode().strip() == record['revision'],
            'The new original canonical Clang checkout is not physically prepared')
    require(len(clang_profile['declarations']) == 35 and len(clang_profile['module_maps']) == 5
            and len(clang_profile['headers']) == 30 and len(clang_profile['header_search_paths']) == 7,
            'Original35 Hanlin declaration scope changed')
    for path, expected in clang_profile['declarations'].items():
        raw = regular_file(sdk / path, root)
        blob = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
        require({**file_identity(raw), 'git_blob': blob} == expected
                and raw == regular_file(canonical / path, root)
                and raw == git(canonical, 'show', record['revision'] + ':' + path),
                'New source changed an original Clang declaration or physical input: ' + path)
    additional['source_revision'] = record['source_sha']
    additional['profiles']['TNSWidgets.framework']['original_source']['catalog_sha256'] = record['catalog_sha256']
    generated, manifest = derive(originals, record, additional)
    destination.mkdir(parents=True, exist_ok=False)
    for name, raw in generated.items():
        with (destination / name).open('xb') as stream:
            stream.write(raw)
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(__doc__)
    for name in ('root', 'evidence', 'control', 'destination'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(prepare(args.root, args.evidence, args.control, args.destination), indent=2))
