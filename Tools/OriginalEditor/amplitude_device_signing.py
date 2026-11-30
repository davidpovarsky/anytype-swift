"""Admit only the checksum-pinned original AmplitudeCore device export.

Its upstream arm64 image uses LC_VERSION_MIN_IPHONEOS. This profile grants no
generic legacy-platform allowance, source modification, or device acceptance.
"""
import hashlib
import json
from pathlib import Path
import plistlib

from pbx_source import require

PROFILE = Path(__file__).resolve().parent / 'amplitude_device_signing.json'
PROFILE_SHA256 = 'bc23946c1d6b476a3fbcfb5cc0bcac0a79035595ce3238905725af077be3cbd4'
EXECUTABLE = 'AmplitudeCore'


def admit_original_device(files, metadata):
    raw = PROFILE.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == PROFILE_SHA256,
            'Unreviewed original AmplitudeCore device profile')
    profile = json.loads(raw)
    expected_files = set(profile['files'])
    expected_directories = {'.'}
    for name in expected_files:
        expected_directories.update(parent.as_posix() for parent in Path(name).parents
                                    if parent.as_posix() != '.')
    require(set(files) == expected_files
            and set(metadata) == expected_files | expected_directories
            and all(row['kind'] == ('file' if name in expected_files else 'directory')
                    for name, row in metadata.items()),
            'Pinned original AmplitudeCore device member closure differs')
    for name, expected in profile['files'].items():
        require(len(files[name]) == expected['bytes']
                and hashlib.sha256(files[name]).hexdigest() == expected['sha256']
                and metadata[name]['mode'] == expected['mode'],
                'Pinned original AmplitudeCore device bytes or mode differ: ' + name)
    info = plistlib.loads(files['Info.plist'])
    require(info.get('CFBundleExecutable') == EXECUTABLE
            and info.get('CFBundleIdentifier') == EXECUTABLE
            and info.get('CFBundlePackageType') == 'FMWK'
            and info.get('CFBundleSupportedPlatforms') == ['iPhoneOS']
            and info.get('DTPlatformName') == 'iphoneos'
            and info.get('MinimumOSVersion') == '11.0',
            'Pinned original AmplitudeCore device platform identity differs')
    return {'status': 'EXACT_ORIGINAL_AMPLITUDECORE_DEVICE_INPUT',
            'profile_sha256': PROFILE_SHA256,
            'package_revision': profile['package_revision'],
            'archive_sha256': profile['archive_sha256'],
            'original_executable_sha256': profile['files'][EXECUTABLE]['sha256'],
            'platform_command': profile['platform_command']}
