"""Actual pinned device fixtures before the hosted SDK's expensive compiler.

This reuses the original device export/sealing predicates on genuine prepared
Hanlin source. Original archives, transformation preimages/results and receipts
stay in the existing private controller retention. Temporary refusal fixtures
have a separate owned work root. Fixture success grants no SDK, consumer or
App Store acceptance.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import time
import urllib.request

from hosted_private_transport import require, sha, write

FIXTURE = 'Tools/OriginalEditor/HostedSDK/apple_device_export_fixture.py'
HELPER = 'Tools/OriginalEditor/hosted_native_device_export.py'
HELPER_SHA256 = '34a4c553191c0c0302aa431bb1b30c6503ec6656a5a9f8a399345761a0a8a9a1'
PROFILE = 'Tools/OriginalEditor/HostedSDK/native-device-exports.json'
PROFILE_SHA256 = '192fdd22d2027a86860f024fef212a1c952bc49146aeb2b2c532670b4b1213b9'
RESERVE = 2 * 1024**3
BUDGET = 128 * 1024**2


def download_original(pin, destination):
    """Fetch only the pinned public archive, with exact size/digest and a deadline."""
    require(pin['url'].startswith('https://github.com/holzschu/')
            and isinstance(pin['bytes'], int) and 0 < pin['bytes'] <= 16 * 1024**2
            and re.fullmatch(r'[0-9a-f]{64}', pin['checksum'])
            and not destination.exists() and not destination.is_symlink(),
            'Unreviewed or nonfresh original device archive transport')
    started = time.monotonic()
    request = urllib.request.Request(pin['url'], headers={'User-Agent': 'Otzaria-original-device-fixture'})
    size, digest = 0, hashlib.sha256()
    with urllib.request.urlopen(request, timeout=30) as response, destination.open('xb') as output:
        while data := response.read(min(1024**2, pin['bytes'] - size + 1)):
            require(time.monotonic() - started < 120 and size + len(data) <= pin['bytes'],
                    'Original device archive exceeded its size or transport deadline')
            output.write(data)
            size += len(data)
            digest.update(data)
    require(size == pin['bytes'] and digest.hexdigest() == pin['checksum'],
            'Original device archive bytes differ from the canonical source pin')
    return {'url': pin['url'], 'bytes': size, 'sha256': digest.hexdigest(),
            'path': str(destination), 'credential_headers': False}


def run_preflight(root, control, execute, *, fixture_sha256):
    root, control = Path(root).resolve(strict=True), Path(control).resolve(strict=True)
    require(control.is_relative_to(root / 'build')
            and os.environ.get('GITHUB_JOB') == 'original-editor-framework'
            and os.environ.get('RUNNER_ENVIRONMENT') == 'github-hosted'
            and re.fullmatch(r'[0-9a-f]{64}', fixture_sha256)
            and sha(root / FIXTURE) == fixture_sha256
            and sha(root / HELPER) == HELPER_SHA256
            and sha(root / PROFILE) == PROFILE_SHA256,
            'Actual same-source hosted device fixture controller differs')
    from hosted_native_device_export import read_profiles, source_identity
    contract = read_profiles(root)
    source = source_identity(root, contract)
    owned = control / 'device-export-preflight'
    require(not owned.exists() and not owned.is_symlink()
            and shutil.disk_usage(root).free >= RESERVE + BUDGET,
            'Fresh bounded device fixture and Apple OS margin do not fit')
    owned.mkdir()
    inputs = owned / 'inputs'
    inputs.mkdir()
    observed = {}
    result = {'schema': 'otzaria.actual-hosted-device-export-preflight/1', 'status': 'FAIL',
              'source_sha': os.environ.get('GITHUB_SHA'), 'run_id': os.environ.get('GITHUB_RUN_ID'),
              'run_attempt': os.environ.get('GITHUB_RUN_ATTEMPT'),
              'fixture_sha256': fixture_sha256, 'helper_sha256': HELPER_SHA256,
              'profile_sha256': PROFILE_SHA256, 'prepared_source': source,
              'framework_compilations': 0, 'native_abi_replayed': 0,
              'sdk_accepted': False, 'consumer_accepted': False, 'app_store_accepted': False}
    try:
        for name in ['libssh2.framework', 'openssl.framework']:
            profile = contract['profiles'][name]
            path = inputs / (profile['executable'] + '-dynamic.xcframework.zip')
            observed[name] = download_original(profile['artifact'], path)
        result['original_archives'] = observed
        write(owned / 'ORIGINAL_ARCHIVES.json', observed)
        # The original archiver must never receive the deliberate hard links or
        # dangling aliases used only in refusal controls. Actual positive export
        # preimages/results are already retained as regular files by the helper
        # under evidence, alongside every original command and source receipt.
        work = root / 'build/hosted-device-export-preflight-work'
        evidence = owned / 'evidence'
        arguments = [sys.executable, '-B', str(root / FIXTURE),
                     '--source-root', str(root), '--work-dir', str(work),
                     '--evidence-dir', str(evidence), '--owned-path', str(owned),
                     '--libssh2-archive', observed['libssh2.framework']['path'],
                     '--openssl-archive', observed['openssl.framework']['path']]
        execute(arguments, root, control, 'actual-device-export-preflight', 600, watch_space=True)
        path = evidence / 'RESULT.json'
        fixture = json.loads(path.read_bytes())
        require(fixture['status'] == 'PASS_TWO_ACTUAL_DEVICE_EXPORTS_AND_FIFTEEN_REFUSALS'
                and fixture['source_root'] == str(root) and fixture['runner_sha256'] == fixture_sha256
                and {item['framework'] for item in fixture['positives']}
                    == {'libssh2.framework', 'openssl.framework'} and len(fixture['positives']) == 2
                and len(fixture['negative_controls']) == fixture['negative_control_count'] == 15
                and all(item['status'] == 'PASS_EXPECTED_REFUSAL' for item in fixture['negative_controls'])
                and fixture['original_archives_unchanged'] is True
                and fixture['original_producers_unchanged'] is True and fixture['source_inputs_unchanged'] is True
                and fixture['capacity_after']['admissible'] is True
                and all(fixture[name] is False for name in ['sdk_qualified', 'release_accepted',
                    'consumer_executed', 'compiler_executed', 'simulator_executed', 'testflight_uploaded']),
                'Actual device fixture did not complete its original bounded assertions')
        require(all(sha(Path(row['path'])) == row['sha256'] for row in observed.values()),
                'A pinned original archive changed after the fixture')
        result.update(status='PASS_ACTUAL_TWO_DEVICE_EXPORT_FIXTURES_ONLY',
                      fixture_result={'path': str(path), 'sha256': sha(path)},
                      positive_count=2, expected_refusal_count=15,
                      temporary_refusal_work_root=str(work),
                      retained_scope='ORIGINAL_ARCHIVES_POSITIVE_PREIMAGES_RESULTS_AND_ALL_RECEIPTS',
                      full_sdk_qualification='STILL_REQUIRED')
        return result
    except BaseException as error:
        result.update(error_type=type(error).__name__, error=str(error), original_archives=observed)
        raise
    finally:
        write(control / 'DEVICE_EXPORT_PREFLIGHT.json', result)
