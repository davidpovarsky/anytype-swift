"""Exact original-device export preparation before the original Release sealer.

The upstream archive, complete producer framework and every original FAT slice
remain unchanged. This module owns only a fresh distribution copy. Its receipts
are packaging evidence, never SDK, native UI or App Store acceptance.
"""
import hashlib
import json
import os
from pathlib import Path
import platform
import plistlib
import stat
import struct

from framework_products import framework_closure
from pbx_source import require

HERE = Path(__file__).resolve().parent
PROFILE = HERE / 'application-native-device-exports.json'
PROFILE_SHA256 = '192fdd22d2027a86860f024fef212a1c952bc49146aeb2b2c532670b4b1213b9'
REVISION = '9bcdecfc829d446a773a78b249e894e204b1bcaa'
NAMES = {'libssh2.framework', 'openssl.framework'}
SEAL = '_CodeSignature/CodeResources'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read_profiles(root):
    raw = PROFILE.read_bytes()
    require(digest(raw) == PROFILE_SHA256, 'Device export profile differs')
    value = json.loads(raw)
    require(value.get('schema') == 'otzaria.pinned-native-device-exports/1'
            and value.get('source_revision') == REVISION
            and set(value.get('profiles', {})) == NAMES,
            'Unreviewed device export profile')
    from hosted_native_simulator_signing import regular_file
    for name, expected in value['original_helpers'].items():
        require(digest(regular_file(Path(root) / name, root)) == expected,
                'An original device export prerequisite helper differs')
    return value


def source_identity(root, contract):
    from hosted_native_simulator_signing import regular_file, read_profiles as original_profiles
    from application_split_native_source_identity import source_identity as original_identity
    pin = contract['prepared_source_profile']
    require(pin['path'] == 'Tools/OriginalEditor/HostedSDK/native-simulator-signing.json'
            and digest(regular_file(Path(root) / pin['path'], root)) == pin['sha256'],
            'Prepared original native source contract differs')
    original = original_profiles()
    result = original_identity(root, original)
    for name, profile in contract['profiles'].items():
        require(profile['framework'] == name
                and {k: profile['artifact'][k] for k in ['url', 'checksum']}
                    == original['profiles'][name]['artifact'],
                'Device artifact is not the same pinned original archive')
    return result


def observe_original(path, profile):
    from hosted_native_simulator_signing import observe_pinned_members
    metadata, files = observe_pinned_members(path, profile)
    require({k: v['mode'] for k, v in metadata.items() if v['kind'] == 'directory'}
                == profile['directories']
            and plistlib.loads(files['Info.plist']) == profile['original_info'],
            'Original device directories or plist differ')
    selected = select_original_arm64(files[profile['executable']], profile)
    return metadata, files, selected


def select_original_arm64(raw, profile):
    """Read, authenticate and select; this function never changes source bytes."""
    from HostedRelease.release_signing import thin_layout
    expected = profile['architectures']
    count = len(expected)
    require(count in {1, 2} and len(raw) >= 8 + 20 * count
            and struct.unpack_from('>II', raw) == (0xcafebabe, count),
            'Original device FAT header differs')
    previous_end, selected, observed = 8 + count * 20, None, []
    for index, row in enumerate(expected):
        cpu, subtype, offset, size, alignment = struct.unpack_from('>5I', raw, 8 + 20 * index)
        require((cpu, subtype, offset, size, alignment)
                    == tuple(row[k] for k in ['cpu', 'subtype', 'offset', 'bytes', 'alignment'])
                and cpu == 0x0100000c and subtype in {0, 0x80000002}
                and alignment == 14 and offset % (1 << alignment) == 0
                and previous_end <= offset and 32 <= size <= len(raw) - offset
                and not any(raw[previous_end:offset]),
                'Original device FAT architecture, bounds or padding differ')
        thin = raw[offset:offset + size]
        require(digest(thin) == row['sha256']
                and list(struct.unpack_from('<8I', thin)) == row['mach_o_header'],
                'Original device slice bytes or header differ')
        observed.append({k: row[k] for k in ['cpu', 'subtype', 'offset', 'bytes', 'alignment', 'sha256']})
        if subtype == 0:
            require(selected is None and row == profile['selected_arm64'],
                    'Original device arm64 selection is ambiguous')
            layout = thin_layout(thin, profile['executable'], 'iphoneos')
            require(layout['signature'] is None, 'Original selected device slice acquired a signature')
            selected = thin
        previous_end = offset + size
    require(previous_end == len(raw) and selected is not None,
            'Original device image has an unowned tail or no selected arm64')
    return {'bytes': selected, 'proof': {
        'status': 'EXACT_ORIGINAL_ARM64_SLICE_SELECTED',
        'original_binary_bytes': len(raw), 'original_binary_sha256': digest(raw),
        'original_architectures': observed,
        'selected': {k: profile['selected_arm64'][k]
                     for k in ['cpu', 'subtype', 'offset', 'bytes', 'alignment', 'sha256']},
        'upstream_complete_fat_unchanged': True}}


def replace_owned_file(path, expected, replacement):
    """Preserve the existing file identity and permissions in the owned export."""
    path = Path(path)
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
            and path.read_bytes() == expected, 'Device export target changed or is aliased')
    descriptor = os.open(path, os.O_WRONLY | os.O_NOFOLLOW)
    try:
        opened = os.fstat(descriptor)
        require((opened.st_dev, opened.st_ino, opened.st_nlink)
                    == (before.st_dev, before.st_ino, 1),
                'Device export target changed before its owned write')
        with os.fdopen(descriptor, 'wb', closefd=False) as stream:
            stream.write(replacement)
            stream.truncate()
            stream.flush()
            os.fsync(stream.fileno())
    finally:
        os.close(descriptor)
    require(path.read_bytes() == replacement, 'Device export write differs from its exact intended bytes')


def metadata_identity(rows):
    return {name: {k: v for k, v in row.items() if k not in {'bytes', 'sha256'}}
            for name, row in rows.items()}


def normalize_libssh2(root, target, evidence, profile, selected, command):
    from HostedRelease.release_signing import thin_layout
    from hosted_libssh2_bitcode import verify as verify_bitcode_removal
    packaging = profile['device_packaging']
    require(profile['framework'] == 'libssh2.framework'
            and {'bytes': len(selected), 'sha256': digest(selected)}
                == packaging['original_arm64'], 'Unreviewed device LLVM-removal input')
    old_layout = thin_layout(selected, 'libssh2', 'iphoneos')
    build_commands = [offset for code, length, offset in old_layout['commands'] if code == 0x32]
    require(len(build_commands) == 1
            and struct.unpack_from('<3I', selected, build_commands[0] + 8)
                == (2, packaging['minimum_os_raw'], packaging['sdk_raw']),
            'Original device platform, minimum OS or SDK differs')
    label = 'native-device-libssh2'
    tool_text = command(['xcrun', '--find', 'bitcode_strip'], root, evidence, label + '-strip-tool', 30).strip()
    tool = Path(tool_text)
    require(tool.is_absolute() and tool.name == 'bitcode_strip'
            and tool.is_file() and not tool.is_symlink()
            and tool.stat().st_size == packaging['apple_bitcode_strip']['bytes'],
            'Actual Apple bitcode-strip tool differs')
    tool_bytes = tool.read_bytes()
    tool_identity = {'bytes': len(tool_bytes), 'sha256': digest(tool_bytes)}
    from application_bitcode_strip_xcode272 import validate_tool_identity
    tool_review = validate_tool_identity(root, tool, tool_identity, packaging, evidence, command)
    executable = target / 'libssh2'
    before_metadata = framework_closure(target)
    require(executable.read_bytes() == selected, 'Selected original device bytes changed before strip')
    output = evidence / (label + '-apple-stripped-arm64.bin')
    require(not output.exists() and not output.is_symlink(), 'Device bitcode output is not fresh')
    command([str(tool), str(executable), '-r', '-o', str(output)],
            root, evidence, label + '-apple-bitcode-strip', 60)
    require(output.is_file() and not output.is_symlink() and output.stat().st_nlink == 1
            and output.stat().st_size == packaging['stripped_arm64']['bytes'],
            'Apple bitcode-strip output is missing, aliased or unbounded')
    stripped = output.read_bytes()
    require({'bytes': len(stripped), 'sha256': digest(stripped)} == packaging['stripped_arm64'],
            'Actual Apple bitcode-strip output differs from the reviewed exact transformation')
    preservation = verify_bitcode_removal(selected, stripped)
    require(framework_closure(target) == before_metadata and executable.read_bytes() == selected,
            'Apple strip changed its owned input or another resource')
    replace_owned_file(executable, selected, stripped)
    info = target / 'Info.plist'
    original_info = info.read_bytes()
    old, new = packaging['minimum_os_literal']['before'], packaging['minimum_os_literal']['after']
    require(original_info.count(old.encode()) == 1
            and plistlib.loads(original_info) == profile['original_info']
            and profile['original_info']['MinimumOSVersion'] == old
            and new == '14.0' and packaging['minimum_os_raw'] == 14 << 16,
            'Original device minimum-OS placeholder differs from the actual Mach-O minimum')
    normalized_info = original_info.replace(old.encode(), new.encode(), 1)
    require({'bytes': len(normalized_info), 'sha256': digest(normalized_info)}
                == packaging['minimum_os_literal']['output']
            and plistlib.loads(normalized_info) == {**profile['original_info'], 'MinimumOSVersion': new},
            'Minimum-OS literal repair changed an unrelated original plist value')
    replace_owned_file(info, original_info, normalized_info)
    require(metadata_identity(framework_closure(target)) == metadata_identity(before_metadata),
            'Device packaging changed filesystem identity or permissions')
    return {'status': 'EXACT_APPLE_LLVM_REMOVAL_AND_MACHO_MINIMUM_LITERAL_VERIFIED',
            'original_arm64': packaging['original_arm64'], 'stripped_arm64': packaging['stripped_arm64'],
            'apple_tool': {'path': str(tool), **tool_identity}, 'runtime_preservation': preservation,
            **({'apple_tool_review': tool_review} if tool_review is not None else {}),
            'minimum_os_literal': packaging['minimum_os_literal'],
            'original_minimum_os_raw': packaging['minimum_os_raw'],
            'all_other_original_info_values_unchanged': True,
            'original_producer_mutations': 0, 'device_runtime_accepted': False,
            'app_store_accepted': False}


def original_device_unsigned_failure(path, root, evidence, label, command, profile):
    """Admit only the measured unsigned diagnostic of this exact device FAT."""
    require(path.name == profile['framework'] and path.name in NAMES,
            'Device unsigned observation names another original framework')
    arguments = ['codesign', '--verify', '--strict', str(path)]
    try:
        command(arguments, root, evidence, label, 30)
    except RuntimeError as error:
        require(str(error) == 'Actual Release command failed or left an undrained child: ' + label,
                'Unexpected original device signature failure boundary')
        result = json.loads((evidence / (label + '.command.json')).read_bytes())
        stderr = (evidence / (label + '.stderr.log')).read_bytes()
        stdout = (evidence / (label + '.stdout.log')).read_bytes()
        require(result['command'] == arguments and result['returncode'] == 1
                and result['timed_out'] is False and result['timeout_seconds'] == 30
                and result['stderr_sha256'] == digest(stderr) and result['stdout_sha256'] == digest(stdout)
                and stdout == b''
                and stderr == (str(path) + profile['original_unsigned_stderr_suffix']).encode()
                and result.get('owned_group_drained') is True
                and result.get('unexpected_children_after_parent_exit') is False,
                'Only the exact source-bound unsigned device FAT failure is eligible')
        return result
    raise ValueError('Original device strict signature unexpectedly passed; no preparation is authorized')


def prepare_native_device_export(root, products, exported, evidence, name, command):
    from amplitude_simulator_signing import retain_files
    from HostedRelease.release_signing import seal_framework
    require(platform.system() == 'Darwin', 'Device export preparation needs the actual Apple host')
    root, products, exported, evidence = map(Path, (root, products, exported, evidence))
    contract = read_profiles(root)
    require(name in NAMES, 'Unreviewed original native device framework')
    profile = contract['profiles'][name]
    source = source_identity(root, contract)
    original, target = products / name, exported / 'Frameworks' / name
    build = (root / 'build').resolve(strict=True)
    paths = [original, target, evidence]
    require(all(p.resolve(strict=True).is_relative_to(build) for p in paths)
            and all(not a.resolve().is_relative_to(b.resolve())
                    for a in paths for b in paths if a is not b),
            'Unowned or overlapping original device export paths')
    for boundary in paths:
        current = boundary
        while current != root:
            require(not current.is_symlink() and current.parent != current,
                    'Device export parent is aliased')
            current = current.parent
    source_metadata, source_files, selected = observe_original(original, profile)
    before_metadata, before_files, export_selection = observe_original(target, profile)
    require(source_files == before_files and selected == export_selection
            and all((target / member).stat().st_nlink == 1 for member in before_files),
            'Device export differs from or hard-links its original producer')
    label = 'native-device-' + profile['executable']
    receipt_path = evidence / (label + '-export.json')
    require(not receipt_path.exists() and not receipt_path.is_symlink(),
            'Device export evidence already exists')
    receipt = {'schema': 'otzaria.constrained-original-native-device-export/1', 'status': 'FAIL',
        'framework': name, 'platform': 'iphoneos', 'source': str(original), 'export': str(target),
        'source_proof': source, 'profile_sha256': PROFILE_SHA256,
        'before_source_metadata': source_metadata, 'before_export_metadata': before_metadata,
        'sdk_qualification': False, 'consumer_qualification': False,
        'native_editor_ui_tests': 0, 'app_store_acceptance': False,
        'native_post_signature': 'NOT_RUN'}
    receipt['retained_original'] = retain_files(evidence, label + '-original', source_files)
    receipt['retained_export_before'] = retain_files(evidence, label + '-export-before', before_files)
    try:
        for suffix, path in [('original', original), ('export-before', target)]:
            receipt[suffix + '_strict_failure'] = original_device_unsigned_failure(
                path, root, evidence, label + '-' + suffix + '-strict-signature', command, profile)
        require(framework_closure(original) == source_metadata
                and framework_closure(target) == before_metadata,
                'Original device inputs changed after preflight')
        executable = profile['executable']
        replace_owned_file(target / executable, before_files[executable], selected['bytes'])
        receipt['arm64_selection'] = selected['proof']
        selected_metadata = framework_closure(target)
        selected_files = {p: (target / p).read_bytes() for p in before_files}
        require(metadata_identity(selected_metadata) == metadata_identity(before_metadata)
                and {p for p in before_files if before_files[p] != selected_files[p]} == {executable}
                and selected_files[executable] == selected['bytes'],
                'Device slice selection changed an unrelated original member or metadata')
        receipt['retained_selected_export'] = retain_files(evidence, label + '-selected-arm64', selected_files)
        if name == 'libssh2.framework':
            receipt['device_packaging'] = normalize_libssh2(
                root, target, evidence, profile, selected['bytes'], command)
        receipt['original_release_seal'] = seal_framework(root, exported, name, 'iphoneos', evidence, command)
        after_metadata = framework_closure(target)
        after_files = {p: (target / p).read_bytes() for p, row in after_metadata.items() if row['kind'] == 'file'}
        permitted = {executable} | ({'Info.plist'} if name == 'libssh2.framework' else set())
        require(set(after_files) == set(before_files) | {SEAL}
                and {p for p in before_files if before_files[p] != after_files[p]} == permitted
                and set(after_metadata) == set(before_metadata) | {'_CodeSignature', SEAL}
                and metadata_identity({p: after_metadata[p] for p in before_metadata})
                    == metadata_identity(before_metadata),
                'Device export changed an unreviewed original resource or metadata')
        require(framework_closure(original) == source_metadata,
                'Device export preparation changed its original producer')
        receipt.update(status='PASS_CONSTRAINED_ORIGINAL_NATIVE_DEVICE_EXPORT',
                       original_producer_unchanged=True, complete_upstream_architectures_retained=True,
                       original_release_sealer_unchanged=True, native_post_signature='PASS')
        return receipt
    except BaseException as error:
        receipt.update(error_type=type(error).__name__, error=str(error))
        raise
    finally:
        retention_error = None
        try:
            observed = framework_closure(target)
            receipt['after_export_metadata'] = observed
            receipt['retained_export_after'] = retain_files(evidence, label + '-export-after',
                {p: (target / p).read_bytes() for p, row in observed.items() if row['kind'] == 'file'})
        except BaseException as error:
            receipt['after_observation_error'] = {'type': type(error).__name__, 'message': str(error)}
            if receipt['status'] != 'FAIL':
                receipt['status'] = 'FAIL'
                retention_error = error
        with receipt_path.open('x') as stream:
            stream.write(json.dumps(receipt, indent=2, sort_keys=True) + '\n')
        if retention_error is not None:
            raise retention_error
