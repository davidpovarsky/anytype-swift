"""A truthful capture-only view of the current original Release execution.

The qualified Debug source/ABI owner is retained outside this narrow scope.
No descriptor or identity grants native, runtime or product acceptance.
"""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import uuid

from release_contract import digest, require, validate_execution

KEYS = ('OTZARIA_LOCAL_EXECUTION', 'OTZARIA_LOCAL_EXECUTION_SHA256')
PURPOSE = 'CAPTURE_ONLY_CURRENT_RELEASE_EXECUTION_NOT_ABI_OWNER'


def validate_capture_binding(root, evidence, execution, descriptor, control, preflight, before):
    """Validate both distinct real owners without relabelling their evidence."""
    from application_local_execution import current_identity, git, machine_identity
    root, evidence, descriptor = map(Path, (root, evidence, descriptor))
    require(root.is_absolute() and root.resolve(strict=True) == root
            and evidence.resolve(strict=True) == evidence and evidence.is_relative_to(root / 'build')
            and execution.get('evidence_root') == str(evidence)
            and descriptor == evidence / 'release-execution.json'
            and descriptor.is_file() and not descriptor.is_symlink()
            and json.loads(descriptor.read_bytes()) == execution,
            'Release capture descriptor is not the actual owned execution')
    validate_execution(execution, root, control, 'iphonesimulator')
    require(execution['host'] == machine_identity(), 'Release capture actual machine differs')
    require(preflight.get('status') == 'PREFLIGHT_PASS_UI_NOT_RUN'
            and preflight.get('platform') == 'iphonesimulator'
            and {key: preflight.get(key) for key in ('source_sha', 'run_id', 'run_attempt')}
                == {'source_sha': execution['source_sha'], 'run_id': execution['execution_id'], 'run_attempt': '1'},
            'Release capture preflight source or current UUID differs')
    selected = preflight.get('selected', {}).get('ipad', {})
    udid = selected.get('udid', '')
    require(isinstance(udid, str) and str(uuid.UUID(udid)).upper() == udid.upper()
            and selected.get('name') == 'OriginalEditor-Release-' + execution['execution_id'] + '-ipad',
            'Release capture requires its exact original owned simulator name and UUID')
    original = current_identity()
    require(original == before.get('execution_identity')
            and original['source_sha'] == execution['source_sha']
            and original['run_id'] != execution['execution_id'],
            'Release capture cannot replace or borrow the qualified Debug ABI owner')
    return original, git(root, 'branch', '--show-current')


@contextmanager
def capture_identity(root, evidence, execution, descriptor, control, preflight, before):
    """Scope the original local reader to the genuine Release runtime only."""
    import application_local_execution as local
    from prepare_application_local_execution import write as write_original_descriptor
    root, evidence, descriptor = map(Path, (root, evidence, descriptor))
    original, branch = validate_capture_binding(root, evidence, execution, descriptor, control, preflight, before)
    previous = {key: os.environ[key] for key in KEYS}
    record = {'schema': local.SCHEMA, 'repository': local.REPOSITORY,
        'execution_id': execution['execution_id'], 'source_sha': execution['source_sha'],
        'source_tree': execution['source_tree'], 'head_branch': branch, 'root': str(root),
        'host': execution['host'], 'owner': execution['owner'], 'started_at': execution['started_at'],
        'evidence_root': str(evidence), 'work_root': execution['work_root'],
        'runner_sha256': local.sha(root / 'Tools/OriginalEditor/run_application_framework_acceptance.py'),
        'acceptance': 'PROVENANCE_ONLY_NOT_ACCEPTANCE', 'purpose': PURPOSE,
        'release_execution_sha256': digest(descriptor),
        'release_control_sha': execution['control_sha'],
        'qualified_debug_execution_id': original['run_id'],
        'qualified_debug_execution_sha256': original['local_execution_sha256'],
        'new_execution_id_allocated': False, 'original_abi_identity_changed': False}
    local.validate_record(record, root, execution['source_sha'], execution['source_tree'], branch,
                          local.machine_identity())
    path = evidence / 'release-capture-local-execution.json'
    write_original_descriptor(path, record)
    environment = {KEYS[0]: str(path), KEYS[1]: digest(path)}
    identity = local.current_identity(dict(os.environ, **environment))
    require({key: identity[key] for key in ('source_sha', 'run_id', 'run_attempt')}
            == {key: preflight[key] for key in ('source_sha', 'run_id', 'run_attempt')},
            'Original local reader rejected the current Release capture identity')
    binding = {'schema': 'otzaria.original-editor.release-capture-identity/1',
        'release_execution_id': execution['execution_id'], 'release_execution_sha256': digest(descriptor),
        'descriptor': str(path), 'descriptor_sha256': environment[KEYS[1]],
        'original_debug_execution_id': original['run_id'],
        'original_debug_execution_sha256': original['local_execution_sha256'],
        'original_local_reader_sha256': digest(Path(local.__file__)),
        'scope': 'actual_resource_runs_only', 'acceptance': 'PROVENANCE_ONLY_NOT_ACCEPTANCE'}
    try:
        os.environ.update(environment)
        # This is the fully derived original helper, including its unchanged
        # producer, owned-device, nonce, installed-app and diagnostic predicates.
        from application_split_release_consumer_failure_capture import validate_producer
        validate_producer({key: preflight[key] for key in ('source_sha', 'run_id', 'run_attempt')})
        yield binding
    finally:
        os.environ.update(previous)
