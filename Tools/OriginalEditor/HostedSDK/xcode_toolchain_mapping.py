"""Explicit read-only Xcode path adaptation for the reviewed dedicated SDK route.

The donor's absolute member names, file index and hashes remain unchanged. Only
its two pinned SDKSettings files may be read from the existing physical Xcode
bundle. This module neither restores toolchains nor qualifies an SDK.
"""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import stat
import subprocess

from HostedSDK import runner_route

LOGICAL_XCODE = PurePosixPath('/Applications/Xcode_27.app')
PHYSICAL_XCODE = Path('/Applications/Xcode.app')
DEVELOPER_DIR = '/Applications/Xcode.app/Contents/Developer'
DONOR_SOURCE = '04e0ab2c916542597a40f3a84669cee7fc44d529'
DONOR_INDEX = '10d9520cd332b0b5bed993327e8713227bdf5f715ea77ffc25fe71965a94b76c'
SETTINGS = {
    'Contents/Developer/Platforms/iPhoneOS.platform/Developer/SDKs/iPhoneOS.sdk/SDKSettings.plist':
        {'platform': 'iphoneos', 'bytes': 3129,
         'sha256': 'ed5084e9e0f5c001b5e0674d31c87a54f87f3530a46bcba79c7bafb36584c989'},
    'Contents/Developer/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator.sdk/SDKSettings.plist':
        {'platform': 'iphonesimulator', 'bytes': 2516,
         'sha256': 'd217fa1ae2a58d197871b59b93ac5970dc6422e8782a7b486d67768285cbbffa'},
}
BUNDLE_METADATA = {
    'Contents/Info.plist': {'bytes': 34501,
        'sha256': '537783b4c639af6ee31208fe2ec12a40bacbb0fc8f5dd2820f54e03063c4dbe8'},
    'Contents/version.plist': {'bytes': 530,
        'sha256': '99aa0f4ffa738d03c9d86b273745d4a3945c7cdc7462221033fb807463d895e9'},
}
require = runner_route.require


def file_identity(value):
    return {key: getattr(value, key) for key in
            ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_size',
             'st_mtime_ns', 'st_ctime_ns')}


def pinned_file(path, pin):
    """Read one small physical file and reject aliases or a changed identity."""
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path,
            'Mapped Xcode file has an aliased physical path')
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_size == pin['bytes'],
            'Mapped Xcode file type or size differs')
    identity = file_identity(before)
    with path.open('rb') as stream:
        require(file_identity(os.fstat(stream.fileno())) == identity,
                'Mapped Xcode descriptor differs from its named file')
        raw = stream.read(pin['bytes'] + 1)
        require(file_identity(os.fstat(stream.fileno())) == identity,
                'Mapped Xcode file changed while reading')
    require(file_identity(path.lstat()) == identity and len(raw) == pin['bytes']
            and hashlib.sha256(raw).hexdigest() == pin['sha256'],
            'Mapped Xcode file changed or differs from the pinned donor bytes')
    return {'physical_path': str(path), 'bytes': len(raw), 'sha256': pin['sha256'],
            'identity': identity}


def write_receipt(path, value):
    raw = (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return {'path': str(path), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


class PhysicalReads:
    """An exact two-file read mapping; all other transport paths stay literal."""
    def __init__(self, descriptor, toolchain, evidence):
        self.descriptor, self.toolchain, self.evidence = descriptor, toolchain, Path(evidence)
        self.files = {str(LOGICAL_XCODE / relative): pinned_file(PHYSICAL_XCODE / relative, pin)
                      for relative, pin in SETTINGS.items()}
        self.seen = set()

    def read_path(self, logical, size):
        key = str(logical)
        if not PurePosixPath(key).is_relative_to(LOGICAL_XCODE):
            return logical
        require(key in self.files, 'Unreviewed third Xcode path cannot be mapped')
        row = self.files[key]
        path = Path(row['physical_path'])
        require(size == row['bytes'], 'Retained SDKSettings size differs from the exact mapping')
        require(path.resolve(strict=True) == path
                and file_identity(path.lstat()) == row['identity'],
                'Mapped Xcode file changed before its retained-byte comparison')
        return path

    def observe_stream(self, logical, stream, size, digest):
        key = str(logical)
        if key not in self.files:
            return
        row = self.files[key]
        require(key not in self.seen and size == row['bytes'] and digest == row['sha256'],
                'Mapped SDKSettings stream differs or was observed twice')
        require(file_identity(os.fstat(stream.fileno())) == row['identity']
                and file_identity(Path(row['physical_path']).lstat()) == row['identity'],
                'Mapped SDKSettings open or named file changed during comparison')
        self.seen.add(key)

    def finish(self, retention, observed):
        require(self.seen == set(self.files), 'Both exact SDKSettings reads are required')
        require(retention['source_sha'] == DONOR_SOURCE
                and retention['index_sha256'] == DONOR_INDEX,
                'Physical-read receipt cannot relabel another native donor')
        rows = []
        for logical, row in sorted(self.files.items()):
            expected = {'original_path': logical, 'member': 'files' + logical,
                        'bytes': row['bytes'], 'sha256': row['sha256']}
            require(observed.get(expected['member']) == expected,
                    'Original native member path or hash changed in the mapping')
            path = Path(row['physical_path'])
            require(path.resolve(strict=True) == path
                    and file_identity(path.lstat()) == row['identity'],
                    'Mapped SDKSettings file changed before closure completion')
            rows.append({**expected, 'physical_read_path': str(path),
                         'physical_identity': row['identity']})
        value = {'schema': 'otzaria.dedicated-sdk-physical-toolchain-reads/1',
                 'status': 'EXACT_TWO_PHYSICAL_READS_MATCH_UNCHANGED_DONOR',
                 'runner_descriptor': self.descriptor, 'toolchain': self.toolchain,
                 'donor_source_sha': DONOR_SOURCE, 'donor_index_sha256': DONOR_INDEX,
                 'files': rows, 'retained_index_modified': False,
                 'external_files_written': 0, 'sdk_acceptance': False}
        return write_receipt(self.evidence / 'NATIVE_TOOLCHAIN_PHYSICAL_READS.json', value)


def for_current_route(root, retention, evidence):
    """Called only by the real native-input preparer; default is a strict no-op."""
    if runner_route.selected_route() is None:
        return None
    descriptor = runner_route.validate_environment(root)
    require(platform.system() == 'Darwin' and platform.machine() == 'arm64',
            'Dedicated toolchain mapping requires the actual Apple ARM64 host')
    require(retention['source_sha'] == DONOR_SOURCE and retention['index_sha256'] == DONOR_INDEX,
            'Only the exact reviewed native donor may use the two-file mapping')
    require(os.environ.get('DEVELOPER_DIR') == DEVELOPER_DIR
            and PHYSICAL_XCODE.is_dir() and PHYSICAL_XCODE.resolve(strict=True) == PHYSICAL_XCODE
            and Path(DEVELOPER_DIR).resolve(strict=True) == Path(DEVELOPER_DIR),
            'Dedicated Xcode installation must be the existing physical bundle')
    evidence = Path(evidence)
    path = evidence / 'NATIVE_TOOLCHAIN_CHECKS.json'
    require(not path.exists(), 'Toolchain checks require a fresh receipt')
    report = {'schema': 'otzaria.dedicated-sdk-physical-toolchain/1', 'status': 'RUNNING',
              'physical_bundle': str(PHYSICAL_XCODE), 'developer_dir': DEVELOPER_DIR,
              'runner_descriptor': descriptor, 'commands': [],
              'external_files_written': 0, 'sdk_acceptance': False}

    def command(argv, expected=None, sdk_directory=None, timeout=30):
        row = {'argv': argv, 'timeout_seconds': timeout, 'status': 'RUNNING'}
        report['commands'].append(row)
        write_receipt(path, report)
        try:
            result = subprocess.run(argv, capture_output=True, timeout=timeout)
            row.update(returncode=result.returncode, stdout=result.stdout.decode('utf-8'),
                       stderr=result.stderr.decode('utf-8'))
            require(result.returncode == 0, 'Physical Xcode verification command failed')
            if expected is not None:
                require(row['stdout'].strip() == expected, 'Physical Xcode tool version differs')
            if sdk_directory is not None:
                returned = Path(row['stdout'].strip())
                require(returned.is_absolute() and returned.resolve(strict=True) == sdk_directory,
                        'xcrun selected a different physical SDK')
            row['status'] = 'PASS'
        except BaseException as error:
            row.update(status='FAIL', error_type=type(error).__name__, error=str(error))
            raise
        finally:
            write_receipt(path, report)

    try:
        pins = {**BUNDLE_METADATA, **SETTINGS}
        before = {relative: pinned_file(PHYSICAL_XCODE / relative, pin)
                  for relative, pin in pins.items()}
        report['files_before'] = before
        command(['/usr/bin/codesign', '--verify', '--deep', '--strict',
                 '-R', '=anchor apple and identifier = "com.apple.dt.Xcode"', str(PHYSICAL_XCODE)],
                timeout=180)
        command(['/usr/bin/xcodebuild', '-version'], expected='Xcode 27.0\nBuild version 27A266a')
        for relative, pin in SETTINGS.items():
            command(['/usr/bin/xcrun', '--sdk', pin['platform'], '--show-sdk-version'], expected='27.0')
            command(['/usr/bin/xcrun', '--sdk', pin['platform'], '--show-sdk-path'],
                    sdk_directory=(PHYSICAL_XCODE / relative).parent)
        after = {relative: pinned_file(PHYSICAL_XCODE / relative, pin)
                 for relative, pin in pins.items()}
        require(after == before, 'Physical Xcode metadata changed during tool verification')
        report.update(status='PASS_ACTUAL_PHYSICAL_XCODE_TOOLCHAIN', files_after=after)
    except BaseException as error:
        report.update(status='FAIL', error_type=type(error).__name__, error=str(error))
        raise
    finally:
        toolchain = write_receipt(path, report)
    return PhysicalReads(descriptor, toolchain, evidence)
