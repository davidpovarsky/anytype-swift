"""Compose the exact TorahKit414 pin and separately reviewed compiler correction.

Historical source predicates run against their real, unmodified c8 checkout.
The current checkout must differ in product source only by one package revision
literal and the exact private Foundation ReadOptions correction. Neither source
observation grants resolver, compiler, SDK or UI acceptance.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess

from generated_import_source import verify_generated_source as verify_original_generated_source
from assistant_dependency_source import observe as observe_original_assistant
from local_execution import require
from hosted_compiler_source import PATH as COMPILER_PATH, verify as verify_compiler_source

BASE = 'c8ebfb37bf153e15f02d1d8f6e399e2cb5d8496a'
OLD = '23db0f84e88d9ee9c7053c49de86903fc7bb5785'
NEW = '414e0d3e95d53509381d233a23fcdd28ef24167a'
PROJECT = 'Anytype.xcodeproj/project.pbxproj'
LOCK = 'Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved'
PACKAGE = 'Modules/PinkhaKit/Package.swift'
PROFILE = 'Tools/OriginalEditor/framework_profile.json'
MANIFEST = 'Tools/OriginalEditor/HostedSDK/torahkit414-source.json'
PATHS = (PROJECT, LOCK, PACKAGE)
PRODUCTS = ('Anytype/Sources', 'Anytype/Resources', 'Modules',
            'OriginalEditorFramework', 'Dependencies/Middleware')


def git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args], timeout=60)


def record(data):
    return {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()}


def file_bytes(root, relative, committed=True):
    path = root / relative
    require(path.is_file() and not path.is_symlink() and path.resolve() == path,
            'Missing or aliased shared-dependency source: ' + relative)
    raw = path.read_bytes()
    if committed:
        require(record(raw)['git_blob'] == git(root, 'rev-parse', 'HEAD:' + relative).decode().strip(),
                'Current shared-dependency working bytes differ from Git: ' + relative)
    return raw


def validate_delta(root, baseline, profile):
    root, baseline = Path(root).resolve(), Path(baseline).resolve()
    require(root != baseline and git(baseline, 'rev-parse', 'HEAD').decode().strip() == BASE
            and not git(baseline, 'diff', '--name-only', 'HEAD').strip(),
            'Original source observation needs the real clean c8 baseline')
    subprocess.run(['git', '-C', str(root), 'merge-base', '--is-ancestor', BASE, 'HEAD'],
                   check=True, timeout=60)
    raw_manifest = file_bytes(root, MANIFEST)
    manifest = json.loads(raw_manifest)
    require(manifest.get('schema') == 'otzaria.original-sdk-torah414-source-adoption/1'
            and manifest.get('base_source') == BASE
            and manifest.get('base_product_source') == '52a62b04817d279ed560396fa5f57a1662372ace'
            and manifest.get('host_reviewed_source') == 'd0c4204627b2946ac3a492ee1e5fc750f79c5b33'
            and manifest.get('repository') == 'davidpovarsky/TorahInspectorKit'
            and manifest.get('before_revision') == OLD and manifest.get('after_revision') == NEW
            and manifest.get('generated_source_changes') == 0 and manifest.get('native_abi_input_changes') == 0
            and manifest.get('sdk_acceptance') is False and manifest.get('host_acceptance') is False,
            'Unreviewed original shared-dependency transition or overstated scope')
    changed = manifest['changed_files']
    require([row['path'] for row in changed] == list(PATHS), 'Shared dependency input set differs')
    for row in changed:
        name = row['path']
        before = file_bytes(baseline, name)
        after = file_bytes(root, name)
        require(before.count(OLD.encode()) == 1
                and after == before.replace(OLD.encode(), NEW.encode(), 1)
                and record(before) == row['before'] and record(after) == row['after'],
                'Shared dependency transition contains more than its exact revision literal: ' + name)
    old_lock, new_lock = (json.loads((folder / LOCK).read_bytes()) for folder in (baseline, root))
    before = {x['identity']: x for x in old_lock['pins']}
    after = {x['identity']: x for x in new_lock['pins']}
    require(len(before) == len(after) == len(old_lock['pins']) == len(new_lock['pins']) == 67
            and set(before) == set(after)
            and {name for name in before if before[name] != after[name]} == {'torahinspectorkit'}
            and before['torahinspectorkit']['state'] == {'revision': OLD}
            and after['torahinspectorkit']['state'] == {'revision': NEW},
            'Current SDK resolver input changes a dependency outside TorahKit')
    old_profile_raw = file_bytes(baseline, PROFILE)
    old_profile = json.loads(old_profile_raw)
    expected_profile = old_profile_raw
    replacements = {
        OLD: NEW,
        old_profile['candidate_project_sha256']: changed[0]['after']['sha256'],
        old_profile['package_resolved_blob']: changed[1]['after']['git_blob'],
    }
    for before, after in replacements.items():
        require(expected_profile.count(before.encode()) == 1, 'Ambiguous original profile input')
        expected_profile = expected_profile.replace(before.encode(), after.encode(), 1)
    require(file_bytes(root, PROFILE) == expected_profile and json.loads(expected_profile) == profile,
            'Framework profile changes beyond its exact shared-dependency binding')
    compiler = verify_compiler_source(root, baseline)
    require(git(root, 'diff', '--name-status', BASE, 'HEAD', '--', *PRODUCTS).decode().splitlines()
            == ['M\t' + name for name in sorted((PACKAGE, COMPILER_PATH))]
            and not git(root, 'diff', '--name-only', 'HEAD', '--', *PRODUCTS).strip(),
            'Original product, facade, generated source or native middleware changed')
    expected_outside = {PROJECT, LOCK, PACKAGE, PROFILE, COMPILER_PATH}
    delta = git(root, 'diff', '--name-status', BASE, 'HEAD').decode().splitlines()
    for line in delta:
        status, name = line.split('\t')
        require((name in expected_outside and status == 'M') or
                (status == 'A' and (name.startswith('Tools/OriginalEditor/') or
                                   name == '.github/workflows/otzaria-current-original-sdk.yml')),
                'Unreviewed modification outside explicit hosted producer additions: ' + name)
    baseline_trees = {name: git(baseline, 'rev-parse', 'HEAD:' + name).decode().strip() for name in PRODUCTS}
    current_trees = {name: git(root, 'rev-parse', 'HEAD:' + name).decode().strip() for name in PRODUCTS}
    require(all(current_trees[name] == baseline_trees[name] for name in PRODUCTS
                if name not in ('Modules', 'Anytype/Sources')),
            'Shared dependency transition changed another original product tree')
    return old_profile, {'schema': manifest['schema'], 'status': 'EXACT_SHARED_DEPENDENCY_AND_COMPILER_SOURCE_ONLY',
        'baseline_source': BASE, 'current_source': git(root, 'rev-parse', 'HEAD').decode().strip(),
        'manifest_sha256': hashlib.sha256(raw_manifest).hexdigest(), 'changed_inputs': changed,
        'before_revision': OLD, 'after_revision': NEW, 'baseline_product_trees': baseline_trees,
        'current_product_trees': current_trees, 'unchanged_package_pins': 66,
        'compiler_compatibility_source_adoption': compiler,
        'generated_source_changes': 0, 'native_abi_input_changes': 0,
        'resolver_acceptance': False, 'sdk_acceptance': False, 'host_acceptance': False}


def observe(root, profile):
    require(os.environ.get('OTZARIA_REVIEWED_SDK_BASELINE'), 'Real original SDK baseline is required')
    baseline = Path(os.environ['OTZARIA_REVIEWED_SDK_BASELINE']).resolve()
    original_profile, transition = validate_delta(root, baseline, profile)
    original_generated = verify_original_generated_source(baseline, original_profile)
    original_assistant = observe_original_assistant(
        baseline, original_profile['assistant_capability_dependency_adoption'])
    require(original_generated['composed_product_trees'] == transition['baseline_product_trees'],
            'Original historical source chain does not close on c8')
    # Preserve the historical observations and identify the new pin explicitly.
    generated = {**original_generated,
        'historical_composed_product_trees': original_generated['composed_product_trees'],
        'composed_product_trees': transition['current_product_trees'],
        'compiler_compatibility_source_adoption': transition['compiler_compatibility_source_adoption'],
        'shared_torah_dependency_adoption': transition}
    assistant = {'schema': 'anytype.original-assistant-with-torah414-source/1',
        'historical_assistant_source_observation': original_assistant,
        'current_source': transition['current_source'], 'hanlin_source': original_assistant['hanlin_source'],
        'shared_torah_dependency_adoption': transition,
        'compiled_or_live_acceptance': 'NOT_GRANTED_BY_SOURCE_REVIEW'}
    return generated, assistant, transition
