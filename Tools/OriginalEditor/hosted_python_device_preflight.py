"""One actual prepared-source Python device fixture before SDK compilation."""
import json
import os
from pathlib import Path
import re
import sys

from hosted_private_transport import require, sha, write

FIXTURE = 'Tools/OriginalEditor/HostedSDK/apple_python_device_export_fixture.py'
HELPER = 'Tools/OriginalEditor/hosted_python_device_export.py'
HELPER_SHA256 = '1f0e55089463dec423c15c0aab88675c66bf1058ea83bfeac8a73e9eeb7c292a'
PROFILE = 'Tools/OriginalEditor/HostedSDK/native-python-device-export.json'
PROFILE_SHA256 = '523ec47b92cd650d99e589d0c044122c89f418119cb2d56dd6907b7b859a806d'
PREVIOUS_FIXTURE_SHA256 = 'e59360fbfc7aec680c2457f832e6d669e8db624c4e21d2a4f978fad6b5c86610'


def run_preflight(root, control, execute, *, fixture_sha256):
    root, control = Path(root).resolve(strict=True), Path(control).resolve(strict=True)
    require(control.is_relative_to(root / 'build')
            and os.environ.get('GITHUB_JOB') == 'original-editor-framework'
            and os.environ.get('RUNNER_ENVIRONMENT') == 'github-hosted'
            and re.fullmatch(r'[0-9a-f]{64}', fixture_sha256)
            and sha(root / FIXTURE) == fixture_sha256
            and sha(root / HELPER) == HELPER_SHA256
            and sha(root / PROFILE) == PROFILE_SHA256,
            'Actual same-source Python fixture controller differs')
    prior_path = control / 'DEVICE_EXPORT_PREFLIGHT.json'
    require(prior_path.is_file() and not prior_path.is_symlink(),
            'Original two-device fixture receipt is missing or aliased')
    prior = json.loads(prior_path.read_bytes())
    require(prior['status'] == 'PASS_ACTUAL_TWO_DEVICE_EXPORT_FIXTURES_ONLY'
            and prior['source_sha'] == os.environ.get('GITHUB_SHA')
            and prior['run_id'] == os.environ.get('GITHUB_RUN_ID')
            and prior['run_attempt'] == os.environ.get('GITHUB_RUN_ATTEMPT') == '1'
            and prior['fixture_sha256'] == PREVIOUS_FIXTURE_SHA256
            and prior['helper_sha256'] == '92528e00a439bffaafd1cf0cb3b363100ff849a7cc1401f09750299836e43935'
            and prior['profile_sha256'] == '79dc18267c91baf59dca76eeec87f2542d96ecb573486dc96e180bf1c911683b'
            and prior['positive_count'] == 2 and prior['expected_refusal_count'] == 15
            and prior['sdk_accepted'] is False,
            'Python preflight requires this same source and run\'s actual two-device fixtures')
    owned = control / 'device-export-preflight'
    previous_work = root / 'build/hosted-device-export-preflight-work'
    work = root / 'build/hosted-python-device-preflight-work'
    evidence = owned / 'python-evidence'
    require(owned.is_dir() and previous_work.is_dir()
            and not work.exists() and not work.is_symlink()
            and not evidence.exists() and not evidence.is_symlink(),
            'Python work/evidence are not a fresh continuation of the owned fixture scope')
    result = {'schema': 'otzaria.actual-hosted-python-device-export-preflight/1', 'status': 'FAIL',
        'source_sha': os.environ.get('GITHUB_SHA'), 'run_id': os.environ.get('GITHUB_RUN_ID'),
        'run_attempt': '1', 'fixture_sha256': fixture_sha256,
        'helper_sha256': HELPER_SHA256, 'profile_sha256': PROFILE_SHA256,
        'previous_two_device_fixture_receipt_sha256': sha(prior_path),
        'framework_compilations': 0, 'native_abi_replayed': 0, 'new_archive_downloads': 0,
        'sdk_accepted': False, 'consumer_accepted': False, 'app_store_accepted': False}
    try:
        arguments = [sys.executable, '-B', str(root / FIXTURE),
                     '--source-root', str(root), '--work-dir', str(work),
                     '--evidence-dir', str(evidence),
                     '--owned-path', str(owned), '--owned-path', str(previous_work)]
        execute(arguments, root, control, 'actual-python-device-export-preflight', 600, watch_space=True)
        path = evidence / 'RESULT.json'
        fixture = json.loads(path.read_bytes())
        require(fixture['status'] == 'PASS_ONE_ACTUAL_PYTHON_DEVICE_EXPORT'
                and fixture['source_root'] == str(root) and fixture['runner_sha256'] == fixture_sha256
                and len(fixture['positives']) == fixture['positive_count'] == 1
                and fixture['positives'][0]['framework'] == 'Python.framework'
                and fixture['negative_control_count'] == 0
                and fixture['source_inputs_unchanged'] is True
                and fixture['prepared_source_unchanged'] is True
                and fixture['original_producer_unchanged'] is True
                and fixture['capacity_after']['admissible'] is True
                and all(fixture[name] is False for name in ['sdk_qualified', 'release_accepted',
                    'consumer_executed', 'compiler_executed', 'simulator_executed', 'testflight_uploaded']),
                'Actual Python fixture did not complete its original bounded assertions')
        result.update(status='PASS_ACTUAL_ONE_PYTHON_DEVICE_EXPORT_FIXTURE_ONLY',
            fixture_result={'path': str(path), 'sha256': sha(path)}, positive_count=1,
            temporary_work_root=str(work),
            retained_scope='GENUINE_PREPARED_SOURCE_PROOF_POSITIVE_PREIMAGES_RESULTS_AND_ALL_RECEIPTS',
            full_sdk_qualification='STILL_REQUIRED')
        return result
    except BaseException as error:
        result.update(error_type=type(error).__name__, error=str(error))
        raise
    finally:
        write(control / 'PYTHON_DEVICE_EXPORT_PREFLIGHT.json', result)
