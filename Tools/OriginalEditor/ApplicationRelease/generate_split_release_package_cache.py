"""Derive the original cache-only controller for an actual split Debug owner.

Preview records real source/cache metadata but writes no loadable controller.
Activation requires the actual COMPLETE split qualification. No package clone,
resolver, compiler, signature or runtime acceptance is performed here.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

BASE = '3d6309af1e184636303017c0089cae33b6967b94'
PREFIX = 'Tools/OriginalEditor/ApplicationRelease/'
POLICY = 'application-release-package-cache.json'
CACHE = 'application_release_package_cache.py'
RELOCATE = 'application_relocate_package_cache.py'
NAMES = (POLICY, CACHE, RELOCATE)
CURRENT_POLICY = 'application-split-release-package-cache.json'
CURRENT_CACHE = 'application_split_release_package_cache.py'
CURRENT_RELOCATE = 'application_split_relocate_package_cache.py'
MANIFEST = 'SPLIT_RELEASE_PACKAGE_CACHE_INVERSE.json'


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()


def identity(raw):
    return {'bytes': len(raw), 'sha256': digest(raw)}


def git(root, *args):
    return subprocess.check_output(['git', '--no-replace-objects', '-C', str(root), *args], timeout=60)


def exact(path, *, directory=False):
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path and not path.is_symlink()
            and (path.is_dir() if directory else path.is_file()),
            'Cache binding input is missing, aliased or has the wrong kind')
    return path


def original_files(control):
    values = {name: git(control, 'show', BASE + ':' + PREFIX + name) for name in NAMES}
    for name, raw in values.items():
        require((Path(control) / PREFIX / name).read_bytes() == raw,
                'Original package cache authority changed: ' + name)
    return values


def relocated(value, old_root, old_work, root, work):
    """Only replace the two original absolute owner namespaces."""
    if isinstance(value, dict):
        return {k: relocated(v, old_root, old_work, root, work) for k, v in value.items()}
    if isinstance(value, list):
        return [relocated(v, old_root, old_work, root, work) for v in value]
    if isinstance(value, str):
        if value == str(old_work) or value.startswith(str(old_work) + '/'):
            return str(work) + value[len(str(old_work)):]
        if value == str(old_root) or value.startswith(str(old_root) + '/'):
            return str(root) + value[len(str(old_root)):]
    return value


def artifact_order_only(state):
    """SwiftPM may serialize identical artifact rows in a different order."""
    value = copy.deepcopy(state)
    rows = value['object']['artifacts']
    keys = [(row['packageRef']['identity'], row['targetName']) for row in rows]
    require(len(rows) == len(set(keys)) == 47, 'Original artifact rows are missing or repeated')
    value['object']['artifacts'] = sorted(rows, key=lambda row: (row['packageRef']['identity'], row['targetName']))
    return value


def bind_metadata(original, before, execution, lock, state, root, before_raw, state_raw):
    """Read the current metadata; never invent a completed qualification."""
    root = Path(root)
    owner = before['execution_identity']
    local = owner['local_execution']
    work = Path(local['work_root'])
    evidence = Path(local['evidence_root'])
    sdk = before['assistant_dependency_source']
    require(before['head_sha'] == owner['source_sha'] == local['source_sha'] == execution['source_sha']
            and before['run_id'] == owner['run_id'] == local['execution_id'] == execution['run_id']
            and execution['execution_identity'] == owner
            and owner['producer_kind'] == 'local-mac'
            and local['root'] == str(root)
            and local['head_branch'] == 'otz/original-editor-app-successor-475cf768'
            and local['host']['system'] == 'Darwin' and local['host']['architecture'] == 'arm64'
            and work.parent == evidence.parent == root / 'build'
            and re.fullmatch(r'local-[0-9a-f-]{36}', before['run_id'])
            and re.fullmatch(r'[0-9a-f]{40}', before['head_sha'])
            and re.fullmatch(r'[0-9a-f]{40}', execution['control_sha'])
            and before['head_sha'] != original['source_sha'],
            'Cache binding differs from the actual new compiler owner')
    require(sdk['application_sdk']['mode'] == 'application-v1'
            and re.fullmatch(r'[0-9a-f]{40}', sdk['hanlin_source'])
            and sdk['hanlin_source'] != original['hanlin_source'],
            'Cache binding differs from the current original Hanlin source')
    require(len(lock['pins']) == 79
            and {row['identity']: row for row in lock['pins']} == original['pins'],
            'Original exact 79 dependency pins changed')
    old_root = Path(original['source_root'])
    old_work = old_root / Path(original['seed_relative_path']).parent
    expected_state = relocated(original['workspace_state'], old_root, old_work, root, work)
    require(artifact_order_only(state) == artifact_order_only(expected_state),
            'Original 47-artifact cache metadata changed beyond owner paths and serialization order')
    policy = copy.deepcopy(original)
    policy.update(source_root=str(root), source_sha=before['head_sha'], debug_owner=before['run_id'],
                  hanlin_source=sdk['hanlin_source'], workspace_state=state,
                  workspace_sha256=digest(state_raw),
                  seed_relative_path=(work / 'producer-derived-preserved').relative_to(root).as_posix())
    for field in ('local_dependencies', 'local_artifacts'):
        policy[field] = relocated(original[field], old_root, old_work, root, work)
    policy['source_before'] = {'path': (evidence / 'source-before.json').relative_to(root).as_posix(),
                              'sha256': digest(before_raw)}
    policy['qualification'] = {'path': (work / 'distribution/QUALIFICATION.json').relative_to(root).as_posix(),
                               'sha256': None}
    policy['qualification_fields'].update(source_sha=before['head_sha'], run_id=before['run_id'],
                                          control_sha=execution['control_sha'])
    return policy


def derive(originals, policy):
    """Literal bindings and imports only; inverse must restore every byte."""
    require(set(originals) == set(NAMES), 'Incomplete original cache authority')
    original = json.loads(originals[POLICY])
    require(set(policy) == set(original) and policy['schema'] == original['schema']
            and policy['cache_only'] is True and policy['new_native_acceptance'] is False,
            'Package cache schema or acceptance boundary changed')
    policy_raw = encoded(policy)
    changes = {
        CACHE: [
            ('POLICY = HERE / "' + POLICY + '"', 'POLICY = HERE / "' + CURRENT_POLICY + '"'),
            ('POLICY_SHA256 = "' + digest(originals[POLICY]) + '"',
             'POLICY_SHA256 = "' + digest(policy_raw) + '"'),
            ('SOURCE = "' + original['source_sha'] + '"', 'SOURCE = "' + policy['source_sha'] + '"'),
            ('DEBUG_OWNER = "' + original['debug_owner'] + '"', 'DEBUG_OWNER = "' + policy['debug_owner'] + '"'),
            ('HANLIN = "' + original['hanlin_source'] + '"', 'HANLIN = "' + policy['hanlin_source'] + '"'),
            ('from application_relocate_package_cache import relocate',
             'from application_split_relocate_package_cache import relocate'),
        ],
        RELOCATE: [('from application_release_package_cache import read_policy',
                    'from application_split_release_package_cache import read_policy')],
    }
    names = {CACHE: CURRENT_CACHE, RELOCATE: CURRENT_RELOCATE}
    generated = {CURRENT_POLICY: policy_raw}
    rows = []
    for name, edits in changes.items():
        text = originals[name].decode()
        for old, new in edits:
            require(old != new and text.count(old) == 1, 'Ambiguous original cache adaptation: ' + name)
            text = text.replace(old, new, 1)
        restored = text
        for old, new in reversed(edits):
            require(restored.count(new) == 1, 'Ambiguous original cache inverse: ' + name)
            restored = restored.replace(new, old, 1)
        require(restored.encode() == originals[name], 'Cache adaptation changed an original predicate')
        generated[names[name]] = text.encode()
        rows.append({'original': name, 'original_sha256': digest(originals[name]),
                     'derived': names[name], 'derived_sha256': digest(text.encode()), 'edits': edits})
    manifest = {'schema': 'otzaria.original-editor.split-release-package-cache-inverse/1',
        'original_source': BASE, 'source_sha': policy['source_sha'], 'debug_owner': policy['debug_owner'],
        'hanlin_source': policy['hanlin_source'], 'source_before': policy['source_before'],
        'qualification': policy['qualification'], 'adapters': rows,
        'original_files': {name: identity(raw) for name, raw in originals.items()},
        'derived_files': {name: identity(raw) for name, raw in generated.items()},
        'cache_validation_predicates_modified': False, 'clone_algorithm_modified': False,
        'relocation_predicates_modified': False, 'new_native_acceptance': False,
        'package_clone_performed': False}
    generated[MANIFEST] = encoded(manifest)
    return generated, manifest


def prepare(root, evidence, control, destination, qualification=None, preview=False):
    root, evidence, control = [exact(p, directory=True) for p in (root, evidence, control)]
    destination = Path(destination)
    require(destination.is_absolute() and destination.resolve() == destination
            and not destination.exists() and not destination.is_symlink(),
            'Cache binding requires a fresh actual destination')
    originals = original_files(control)
    original = json.loads(originals[POLICY])
    before_path = exact(evidence / 'source-before.json')
    before_raw = before_path.read_bytes()
    before = json.loads(before_raw)
    execution = json.loads(exact(evidence / 'execution.json').read_bytes())
    local = before['execution_identity']['local_execution']
    require(str(evidence) == local['evidence_root'] and str(root) == local['root']
            and git(root, 'rev-parse', 'HEAD').decode().strip() == before['head_sha']
            and git(root, 'rev-parse', 'HEAD^{tree}').decode().strip() == local['source_tree']
            and git(root, 'branch', '--show-current').decode().strip() == local['head_branch']
            and git(root / 'Dependencies/Hanlin', 'rev-parse', 'HEAD').decode().strip()
                == before['assistant_dependency_source']['hanlin_source'],
            'Cache binding source, branch, tree or installed Hanlin differs')
    seed = exact(Path(local['work_root']) / 'producer-derived-preserved', directory=True)
    state_raw = exact(seed / 'SourcePackages/workspace-state.json').read_bytes()
    lock_raw = exact(root / original['lock']['path']).read_bytes()
    require(digest(lock_raw) == original['lock']['sha256']
            and lock_raw == git(root, 'show', before['head_sha'] + ':' + original['lock']['path']),
            'Original committed dependency lock differs')
    for relative, sha256 in original['original_helpers'].items():
        raw = exact(root / relative).read_bytes()
        require(digest(raw) == sha256 and raw == git(root, 'show', before['head_sha'] + ':' + relative),
                'Original cache helper bytes differ')
    policy = bind_metadata(original, before, execution, json.loads(lock_raw), json.loads(state_raw),
                           root, before_raw, state_raw)
    sys.path[:0] = [str(control / PREFIX), str(root / 'Tools/OriginalEditor')]
    from application_local_execution import machine_identity
    require(machine_identity() == local['host'], 'Package cache belongs to a different physical compiler host')
    qualification_proof = None
    if preview:
        require(qualification is None, 'Preview cannot claim a completed qualification')
    else:
        require(qualification is not None, 'Actual COMPLETE split qualification is required')
        qualification = exact(qualification)
        require(qualification == root / policy['qualification']['path'],
                'Qualification belongs to another compiler distribution')
        raw = qualification.read_bytes()
        actual = json.loads(raw)
        from application_split_admission import verify_release_debug_split
        qualification_proof = verify_release_debug_split(actual, before)
        from application_release_package_cache import validate_metadata
        validate_metadata(policy, before, actual, json.loads(lock_raw), json.loads(state_raw))
        policy['qualification']['sha256'] = digest(raw)
    generated, manifest = derive(originals, policy)
    destination.mkdir(parents=True, exist_ok=False)
    if preview:
        # A preview does not install any importable cache controller or policy.
        generated = {'application-split-release-package-cache.preview.json': encoded(policy)}
        manifest.update(status='PREVIEW_ACTUAL_METADATA_WAITING_COMPLETE_DEBUG_QUALIFICATION',
                        ready_for_staging=False, preview_only=True)
        generated['PREVIEW.json'] = encoded(manifest)
    else:
        manifest.update(status='BOUND_TO_ACTUAL_COMPLETE_SPLIT_DEBUG_QUALIFICATION',
                        ready_for_staging=True, preview_only=False,
                        original_split_qualification=qualification_proof)
        generated[MANIFEST] = encoded(manifest)
    for name, raw in generated.items():
        with (destination / name).open('xb') as stream:
            stream.write(raw)
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(__doc__)
    for name in ('root', 'evidence', 'control', 'destination'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--qualification', type=Path)
    parser.add_argument('--preview', action='store_true')
    args = parser.parse_args()
    print(json.dumps(prepare(args.root, args.evidence, args.control, args.destination,
                             args.qualification, args.preview), indent=2))
