"""Actual hosted Release job provenance after this run's qualified Debug SDK.

All three jobs compile one immutable SDK checkout. The Debug source observation
keeps its original bytes; each Release compiler has a separate job/platform
descriptor. No local UUID, machine identity or historical run is impersonated.
"""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys

SOURCE = 'c8ebfb37bf153e15f02d1d8f6e399e2cb5d8496a'
REPOSITORY = 'davidpovarsky/anytype-swift'
SCHEMA = 'otzaria.original-editor.hosted-release-execution/1'
CONFIGURATION = 'Release-Anytype'
SIMULATOR_PASS = 'ACTUAL_ORIGINAL_FRAMEWORK_EXTERNAL_IMPORT_LINK_RESOURCES_PASS'
DEVICE_PASS = 'ACTUAL_ORIGINAL_RELEASE_DEVICE_BUILD_LINK_API_PLATFORM_PASS'
CONTROL_PREFIX = 'Tools/OriginalEditor/HostedRelease/'
BRANCH = 'codex/otzaria-wave1-sdk-shared-deps-20261129'
WORKFLOW = '.github/workflows/otzaria-current-original-sdk.yml'


def require(value, message):
    if not value:
        raise RuntimeError(message)


def digest(path):
    path = Path(path)
    require(path.is_file() and not path.is_symlink(), 'Missing or aliased receipt/control file')
    return hashlib.sha256(path.read_bytes()).hexdigest()


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args], text=True).strip()


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')


def controller_observation(root):
    root = Path(root).resolve(strict=True)
    require(not git(root, 'diff', '--name-only', 'HEAD')
            and git(root, 'rev-parse', 'HEAD') == os.environ.get('GITHUB_SHA')
            and os.environ.get('GITHUB_REF') == 'refs/heads/' + BRANCH,
            'Hosted Release controller must be its actual clean immutable SDK source')
    files = git(root, 'ls-files', '--', CONTROL_PREFIX).splitlines()
    require(files and not git(root, 'ls-files', '--others', '--', CONTROL_PREFIX),
            'Untracked hosted Release controller inputs')
    observed = {}
    for name in files:
        path = root / name
        require(path.is_file() and not path.is_symlink()
                and git(root, 'hash-object', '--', name) == git(root, 'rev-parse', 'HEAD:' + name),
                'Hosted Release controller differs from committed source')
        raw = path.read_bytes()
        observed[name] = {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
    return {'sha': git(root, 'rev-parse', 'HEAD'), 'tree': git(root, 'rev-parse', 'HEAD^{tree}'),
            'root': str(root), 'files': observed}


def verify_original_helpers(root, control_root):
    records = json.loads((control_root / CONTROL_PREFIX / 'REUSED_ORIGINAL_CONTROLS.json').read_text())
    for item in records.values():
        require(digest(root / item['original_path']) == item['original_sha256']
                and (root / item['original_path']).read_bytes() == subprocess.check_output(
                    ['git', '-C', str(root), 'show', SOURCE + ':' + item['original_path']]),
                'A current reused original helper differs from its exact reviewed source: ' + item['original_path'])
    return records


def validate_execution(value, root, control, platform_name):
    from HostedSDK.runner_route import observe_runner, validate_environment, validate_recorded_route
    require(platform_name in {'iphoneos', 'iphonesimulator'}
            and value.get('schema') == SCHEMA and value.get('repository') == REPOSITORY
            and value.get('source_sha') == git(root, 'rev-parse', 'HEAD') == os.environ.get('GITHUB_SHA')
            and value.get('root') == str(root) and value.get('source_tree') == git(root, 'rev-parse', 'HEAD^{tree}')
            and value.get('control_sha') == control['sha'] and value.get('control_tree') == control['tree']
            and value.get('control_root') == control['root'] and value.get('control_files') == control['files']
            and value.get('platform') == platform_name and value.get('configuration') == CONFIGURATION
            and value.get('host') == {'system': platform.system(), 'architecture': platform.machine(), 'hostname': platform.node()}
            and value['host']['system'] == 'Darwin' and value['host']['architecture'] == 'arm64'
            and value.get('acceptance') == 'PROVENANCE_ONLY_NOT_ACCEPTANCE',
            'Actual hosted Release source/control/platform/machine provenance differs')
    require(re.fullmatch(r'[1-9][0-9]*', value.get('execution_id', ''))
            and value['execution_id'] == os.environ.get('GITHUB_RUN_ID')
            and os.environ.get('GITHUB_REPOSITORY') == REPOSITORY
            and os.environ.get('GITHUB_REF') == 'refs/heads/' + BRANCH
            and os.environ.get('GITHUB_WORKFLOW_REF') == REPOSITORY + '/' + WORKFLOW + '@refs/heads/' + BRANCH
            and os.environ.get('GITHUB_JOB') == 'original-editor-release'
            and os.environ.get('GITHUB_RUN_ATTEMPT') == '1'
            and not os.environ.get('OTZARIA_LOCAL_EXECUTION'), 'Release must have its own actual hosted job context')
    reference = validate_environment(root)
    context_path = Path(os.environ['OTZARIA_HOSTED_RELEASE_JOB_CONTEXT'])
    require(context_path.is_relative_to(root / 'build') and digest(context_path) == os.environ['OTZARIA_HOSTED_RELEASE_JOB_CONTEXT_SHA256'],
            'Release job context changed after authenticated API observation')
    context = json.loads(context_path.read_bytes())
    job = context['job']
    require(context['source_sha'] == value['source_sha'] and context['run_id'] == int(value['execution_id'])
            and context['platform'] == platform_name and context['workflow_path'] == WORKFLOW
            and job['id'] == value['github_job_id'] and job['run_id'] == int(value['execution_id'])
            and job['name'] == value['github_job_name'] == 'original-editor-release-' + platform_name,
            'Actual Release job/platform identity differs')
    runner_route = observe_runner(root, job, job_name=job['name'],
        repository_id=reference['value']['repository_id'] if reference is not None else None)
    for record in (context, value):
        require(validate_recorded_route(root, record, job, job_name=job['name']) == runner_route,
                'Release context and execution disagree on the actual runner route')


def identity(value, path):
    return {'producer_kind': 'github-actions', 'source_sha': value['source_sha'],
            'run_id': value['execution_id'], 'run_attempt': '1',
            'github_job_id': value['github_job_id'], 'github_job_name': value['github_job_name'],
            'hosted_execution_sha256': digest(path), 'hosted_execution': value}


def admit_original_owner(root, abi_execution, abi_execution_sha256, abi_source_before,
                         abi_receipt, abi_sha256, simulator_qualification,
                         simulator_qualification_sha256, source_sha):
    from hosted_framework_profile import source_observation
    from hosted_native_sdk_input import verify
    from HostedSDK.runner_route import validate_recorded_route
    paths = list(map(Path, [abi_execution, abi_source_before, abi_receipt, simulator_qualification]))
    require(all(p.is_absolute() and p.is_relative_to(root / 'build') and not p.is_symlink() for p in paths),
            'Actual Debug/native receipts must stay in this owned original SDK checkout')
    require(digest(abi_execution) == abi_execution_sha256, 'Authenticated Debug SDK job context differs')
    original = json.loads(Path(abi_execution).read_bytes())
    require(original['schema'] == 'otzaria.actual-hosted-debug-sdk-producer/1'
            and original['source_sha'] == source_sha == git(root, 'rev-parse', 'HEAD') == os.environ['GITHUB_SHA']
            and original['run_id'] == int(os.environ['GITHUB_RUN_ID']) and original['run_attempt'] == 1
            and original['job']['name'] == 'original-editor-framework'
            and original['job']['run_id'] == original['run_id']
            and original['job']['status'] == 'completed' and original['job']['conclusion'] == 'success'
            and original['packet_status'] == 'PASS_ORIGINAL_DEBUG_SDK'
            and original['source_before_sha256'] == digest(abi_source_before)
            and original['qualification_sha256'] == simulator_qualification_sha256,
            'Release requires the actual completed Debug job of this same immutable SDK workflow')
    require(not os.environ.get('OTZARIA_LOCAL_EXECUTION'), 'Hosted Release cannot borrow a local execution')
    before = json.loads(Path(abi_source_before).read_bytes())
    validate_recorded_route(root, original, original['job'], job_name='original-editor-framework',
        source_inputs=before.get('source_inputs', {}))
    # The actual workflow source/run are shared; the compiler/job descriptors are separate.
    require(before == source_observation(root), 'Current source differs from the actual qualified Debug SDK source')
    admitted = verify(root, Path(abi_receipt), abi_sha256, before)
    require(digest(simulator_qualification) == simulator_qualification_sha256,
            'Retained actual Debug qualification bytes differ')
    qualification = json.loads(Path(simulator_qualification).read_bytes())
    require(qualification.get('status') == SIMULATOR_PASS and qualification.get('phase') == 'COMPLETE'
            and qualification.get('source_sha') == source_sha
            and qualification.get('execution_identity') == before['execution_identity']
            and qualification.get('heart') == admitted
            and qualification.get('shared_runtime_ownership', {}).get('status') == 'PASS_OBSERVED_SINGLE_SHARED_IMPLEMENTATIONS'
            and len(qualification.get('verified_runtime_observations', [])) == 2
            and {v.get('language') for v in qualification['verified_runtime_observations']} == {'en', 'he'},
            'Actual full original Debug SDK prerequisite is incomplete')
    return before, admitted, dict(os.environ)


def current_build_context(before, execution, descriptor):
    require(before['head_sha'] == execution['source_sha'], 'Release/source closure mismatch')
    context = dict(before)
    context.update(status='RELEASE_COMPILER_CONTEXT_SOURCE_FACTS_UNCHANGED',
                   run_id=execution['execution_id'], run_attempt='1',
                   execution_identity=identity(execution, descriptor),
                   original_source_observation_sha256=hashlib.sha256(
                       (json.dumps(before, indent=2, sort_keys=True) + '\n').encode()).hexdigest())
    return context


def create_execution(root, control, evidence, work, platform_name, argv, source_sha):
    from HostedSDK.runner_route import route_fields
    require(platform.system() == 'Darwin' and platform.machine() == 'arm64' and sys.version_info >= (3, 12),
            'Actual Apple silicon/Python 3.12+ required')
    require(not evidence.exists() and not work.exists()
            and evidence.is_relative_to(root / 'build') and work.is_relative_to(root / 'build')
            and not evidence.is_relative_to(work) and not work.is_relative_to(evidence),
            'Release evidence and work must be fresh disjoint owned directories')
    context = json.loads(Path(os.environ['OTZARIA_HOSTED_RELEASE_JOB_CONTEXT']).read_bytes())
    value = {'schema': SCHEMA, 'repository': REPOSITORY, 'execution_id': os.environ['GITHUB_RUN_ID'],
             'source_sha': source_sha, 'source_tree': git(root, 'rev-parse', 'HEAD^{tree}'), 'root': str(root),
             'control_sha': control['sha'], 'control_tree': control['tree'], 'control_root': control['root'],
             'control_files': control['files'], 'configuration': CONFIGURATION, 'platform': platform_name,
             'github_job_id': context['job']['id'], 'github_job_name': context['job']['name'],
             'architectures': ['arm64'], 'host': {'system': platform.system(), 'architecture': platform.machine(),
                                                'hostname': platform.node()},
             'evidence_root': str(evidence), 'work_root': str(work), 'controller_argv': argv,
             'started_at': timestamp(), 'owner': 'ChatGPT/builtin-wave1', 'acceptance': 'PROVENANCE_ONLY_NOT_ACCEPTANCE',
             **route_fields(context.get('runner_route'))}
    validate_execution(value, root, control, platform_name)
    evidence.mkdir(parents=True)
    path = evidence / 'release-execution.json'
    write(path, value)
    return value, path
