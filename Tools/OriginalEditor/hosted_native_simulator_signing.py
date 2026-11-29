"""Constrained export-only seals for three exact original simulator FAT products.

This retains the upstream failure and both original architectures. No source,
resource, plist or executable byte outside native signature allocation changes.
The original SDK strict seal, consumer, ABI and resource checks still follow.
"""
import hashlib
import json
import os
from pathlib import Path
import platform
import plistlib
import struct

from framework_products import framework_closure
from pbx_source import require

HERE = Path(__file__).resolve().parent
PROFILE = HERE / 'HostedSDK/native-simulator-signing.json'
REVISION = '9bcdecfc829d446a773a78b249e894e204b1bcaa'
NAMES = {'Python.framework', 'libssh2.framework', 'openssl.framework'}
PRESERVED_NAMES = {'awk.framework', 'curl_ios.framework', 'files.framework',
                   'ios_system.framework', 'tar.framework', 'text.framework'}
PROFILE_SHA256 = 'cc3146e24bfd3d8a5e049443c8533607d388ca5149f8ddf1d74912e30fd3f421'
SEAL = '_CodeSignature/CodeResources'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def thin_layout(raw, executable, cpu_identity):
    require(len(raw) >= 32, 'Truncated Release image')
    header = struct.unpack_from('<8I', raw)
    magic, cpu, subtype, kind, count, size, flags, reserved = header
    require((magic, cpu, subtype, kind) == (0xfeedfacf, *cpu_identity, 6)
            and 0 < count <= 128 and 32 + size <= len(raw),
            'Expected the pinned simulator thin dynamic architecture')
    cursor, signature, linkedit, platforms, names, commands = 32, None, None, [], [], []
    file_backed_sections = []
    for _ in range(count):
        require(cursor + 8 <= 32 + size, 'Truncated Release load command')
        code, length = struct.unpack_from('<II', raw, cursor)
        require(length >= 8 and length % 8 == 0 and cursor + length <= 32 + size,
                'Invalid Release load command bounds')
        if code == 0x19:
            require(length >= 72, 'Truncated Release segment')
            section_count = struct.unpack_from('<I', raw, cursor + 64)[0]
            require(length == 72 + 80 * section_count, 'Invalid Release section command bounds')
            segment_fileoff, segment_filesize = struct.unpack_from('<2Q', raw, cursor + 40)
            require(segment_fileoff + segment_filesize <= len(raw), 'Release segment escapes its file')
            for section_index in range(section_count):
                section = cursor + 72 + section_index * 80
                section_size = struct.unpack_from('<Q', raw, section + 40)[0]
                section_offset = struct.unpack_from('<I', raw, section + 48)[0]
                section_type = struct.unpack_from('<I', raw, section + 64)[0] & 0xff
                # S_ZEROFILL, S_GB_ZEROFILL, S_THREAD_LOCAL_ZEROFILL occupy
                # virtual memory only. Every nonempty file-backed section
                # bounds header padding even when all its bytes happen to be 0.
                if section_type not in {0x1, 0xc, 0x12} and section_size:
                    require(32 + size <= section_offset
                            and segment_fileoff <= section_offset
                            and section_offset + section_size <= segment_fileoff + segment_filesize,
                            'Release file-backed section overlaps commands or escapes its segment')
                    file_backed_sections.append({'command': section, 'offset': section_offset,
                                                 'bytes': section_size, 'type': section_type})
            if raw[cursor + 8:cursor + 24].split(b'\0', 1)[0] == b'__LINKEDIT':
                require(linkedit is None and struct.unpack_from('<I', raw, cursor + 64)[0] == 0,
                        'Ambiguous or sectional Release LINKEDIT')
                vmaddr, vmsize, fileoff, filesize = struct.unpack_from('<4Q', raw, cursor + 24)
                linkedit = {'command': cursor, 'vmaddr': vmaddr, 'vmsize': vmsize,
                            'fileoff': fileoff, 'filesize': filesize}
        elif code == 0x1d:
            require(signature is None and length == 16, 'Ambiguous Release code signature')
            offset, allocated = struct.unpack_from('<II', raw, cursor + 8)
            signature = {'command': cursor, 'offset': offset, 'allocated': allocated}
        elif code in {0x24, 0x25, 0x2f, 0x30, 0x32}:
            require(code == 0x32 and length >= 24, 'Unreviewed Release build platform command')
            platforms.append(struct.unpack_from('<I', raw, cursor + 8)[0])
        elif code == 0xd:
            start = struct.unpack_from('<I', raw, cursor + 8)[0]
            require(length >= 24 and 24 <= start < length, 'Invalid Release install name')
            names.append(raw[cursor + start:cursor + length].split(b'\0', 1)[0])
        commands.append((code, length, cursor))
        cursor += length
    require(cursor == 32 + size and platforms == [7]
            and names == [('@rpath/' + executable + '.framework/' + executable).encode()]
            and linkedit is not None
            and linkedit['fileoff'] + linkedit['filesize'] == len(raw),
            'Release platform/install-name/LINKEDIT closure differs')
    if signature is not None:
        require(signature['allocated'] > 0 and signature['offset'] > linkedit['fileoff']
                and signature['offset'] + signature['allocated'] == len(raw),
                'Release signature is not a terminal allocation')
    require(file_backed_sections, 'Release image has no original file-backed code/data section')
    return {'header': header, 'commands': commands, 'linkedit': linkedit, 'signature': signature,
            'file_backed_sections': file_backed_sections,
            'first_file_backed_section': min(v['offset'] for v in file_backed_sections)}


def preserve_thin(before, after, executable, cpu_identity):
    old, new = thin_layout(before, executable, cpu_identity), thin_layout(after, executable, cpu_identity)
    require(new['signature'] is not None, 'Owned Release export is still unsigned')
    old_commands = [v for v in old['commands'] if v[0] != 0x1d]
    new_commands = [v for v in new['commands'] if v[0] != 0x1d]
    require(old_commands == new_commands, 'Release signing changed existing command positions')
    a, b = old['linkedit'], new['linkedit']
    require(a['command'] == b['command'] and a['fileoff'] == b['fileoff'] and a['vmaddr'] == b['vmaddr']
            and b['vmsize'] == (b['filesize'] + 16383) // 16384 * 16384,
            'Release signing changed LINKEDIT placement or allocation rounding')
    new_signature = new['signature']
    if old['signature']:
        require(old['commands'] == new['commands']
                and old['signature']['offset'] == new_signature['offset'],
                'Existing signature moved during Release signing')
        end = old['signature']['offset']
        masks = [(a['command'] + 32, 8), (a['command'] + 48, 8),
                 (old['signature']['command'] + 12, 4)]
        left, right = bytearray(before[:end]), bytearray(after[:end])
    else:
        # codesign may add exactly one command in pre-existing zero header
        # padding. No original load command, code, resource or linkedit data is
        # dropped; only terminal zero alignment before the new signature exists.
        command_offset = 32 + old['header'][5]
        require(new_signature['command'] == command_offset
                and new['commands'][-1] == (0x1d, 16, command_offset)
                and new['header'][4] == old['header'][4] + 1
                and new['header'][5] == old['header'][5] + 16
                and before[command_offset:command_offset + 16] == bytes(16)
                and command_offset + 16 <= old['first_file_backed_section']
                and old['file_backed_sections'] == new['file_backed_sections']
                and new_signature['offset'] == (len(before) + 15) // 16 * 16,
                'New Release signature changed nonempty header/code storage')
        end = new_signature['offset']
        left = bytearray(before + bytes(end - len(before)))
        right = bytearray(after[:end])
        masks = [(16, 8), (a['command'] + 32, 8), (a['command'] + 48, 8), (command_offset, 16)]
    for offset, length in masks:
        left[offset:offset + length] = right[offset:offset + length] = bytes(length)
    require(left == right, 'Release signing modified original executable or nonsignature data')
    signature = after[end:]
    require(len(signature) >= 12 and struct.unpack_from('>I', signature)[0] == 0xfade0cc0,
            'Missing native code-signing SuperBlob')
    return {'status': 'ALL_NONSIGNATURE_BYTES_PRESERVED',
            'normalized_payload_sha256': hashlib.sha256(left).hexdigest(),
            'signature_offset': end, 'added_signature_command': old['signature'] is None,
            'masked_signature_allocation_fields': masks, 'before': old, 'after': new}


def read_profiles():
    raw = PROFILE.read_bytes()
    require(digest(raw) == PROFILE_SHA256, 'Native simulator signing profile bytes differ')
    value = json.loads(raw)
    require(value.get('schema') == 'otzaria.pinned-native-simulator-export-seals/1'
            and value.get('source_revision') == REVISION
            and set(value.get('profiles', {})) == NAMES
            and set(value.get('preserved_profiles', {})) == PRESERVED_NAMES,
            'Unreviewed native simulator signing profile')
    return value


def regular_file(path, boundary):
    path, boundary = Path(path), Path(boundary).resolve(strict=True)
    require(path.is_file() and not path.is_symlink()
            and path.resolve(strict=True).is_relative_to(boundary), 'Aliased native source input')
    current = path.parent
    while current != boundary:
        require(not current.is_symlink() and current.parent != current,
                'Native source input has an aliased parent')
        current = current.parent
    return path.read_bytes()


def source_identity(root, contract):
    root = Path(root).resolve(strict=True)
    files = {}
    for name, expected in contract['source_files'].items():
        raw = regular_file(root / name, root)
        require({'bytes': len(raw), 'sha256': digest(raw)} == expected,
                'Original Hanlin source/catalog/preparation helper differs')
        files[name] = expected
    pin = json.loads(regular_file(root / 'Tools/Hanlin/source.json', root))
    catalog = json.loads(regular_file(root / 'Tools/Hanlin/assistant_native_artifacts.json', root))
    require(pin['revision'] == REVISION
            and pin['assistantCapabilities']['nativeCatalogSHA256']
                == files['Tools/Hanlin/assistant_native_artifacts.json']['sha256'],
            'Original Hanlin native source identity differs')
    prepared = root / 'Dependencies/Hanlin'
    marker_raw = regular_file(prepared / '.pinkha-source.json', root)
    marker = json.loads(marker_raw)
    name = contract['prepared_package_path']
    package_raw = regular_file(prepared / name, root)
    package = {'bytes': len(package_raw), 'sha256': digest(package_raw),
               'git_blob': hashlib.sha1(b'blob ' + str(len(package_raw)).encode()
                                       + b'\0' + package_raw).hexdigest()}
    require(package == contract['prepared_package']
            and marker.get('revision') == REVISION
            and marker.get('assistantCapabilities') == pin['assistantCapabilities']
            and marker.get('nativeInputs', {}).get('catalogSHA256')
                == pin['assistantCapabilities']['nativeCatalogSHA256']
            and marker.get('files', {}).get(name) == package['sha256'],
            'Prepared Hanlin package differs from its authentic source marker')
    python = [a for a in catalog['artifacts'] if a['target'] == 'Python']
    expected = contract['profiles']['Python.framework']
    require(len(python) == 1
            and all(python[0][k] == expected['artifact'][k] for k in ['url', 'checksum', 'bytes'])
            and catalog['sourceCommit'] == expected['artifact']['catalog_source']
            and any(v['variant'] == 'simulator'
                    and v['binarySHA256'] == expected['files']['Python']['sha256']
                    for v in python[0]['libraries']), 'Original Python catalog artifact differs')
    declarations = {**contract['profiles'], **contract['preserved_profiles']}
    for framework in sorted(set(declarations) - {'Python.framework'}):
        name = declarations[framework]['executable']
        artifact = declarations[framework]['artifact']
        declaration = ('.binaryTarget(name: "' + name + '", url: "' + artifact['url']
                       + '", checksum: "' + artifact['checksum'] + '")').encode()
        require(package_raw.count(declaration) == 1, 'Original native binary target declaration differs')
    return {'source_kind': 'PINNED_GIT_PREPARED_HANLIN_NATIVE_ARTIFACTS',
            'revision': REVISION, 'source_files': files, 'prepared_package': package,
            'prepared_source_marker': {'bytes': len(marker_raw), 'sha256': digest(marker_raw)}}


def fat_layout(raw, profile, *, original=False):
    require(len(raw) >= 48 and struct.unpack_from('>II', raw) == (0xcafebabe, 2),
            'Expected the exact two-architecture native FAT image')
    result, previous_end = [], 48
    for index, expected in enumerate(profile['architectures']):
        cpu, subtype, offset, size, alignment = struct.unpack_from('>5I', raw, 8 + index * 20)
        # The observed Apple allocator normalizes both FAT slices to 16 KiB;
        # only the original x86 container alignment may therefore rise 12->14.
        # Slice code/data stay separately compared, and every gap remains zero.
        expected_alignment = expected['alignment'] if original else 14
        require((cpu, subtype, alignment)
                    == (expected['cpu'], expected['subtype'], expected_alignment)
                and (cpu, subtype) == [(0x01000007, 3), (0x0100000c, 0)][index]
                and alignment in {12, 14}
                and offset == (previous_end + (1 << alignment) - 1) // (1 << alignment) * (1 << alignment)
                and 32 <= size <= len(raw) - offset
                and not any(raw[previous_end:offset]),
                'Native FAT architecture, alignment, bounds or padding differ')
        thin = raw[offset:offset + size]
        layout = thin_layout(thin, profile['executable'], (cpu, subtype))
        if original:
            require(size == expected['bytes'] and digest(thin) == expected['sha256']
                    and (layout['signature'] is None) == (index == 0),
                    'Original native architecture/signature bytes differ')
        result.append({'cpu': cpu, 'subtype': subtype, 'offset': offset, 'bytes': size,
                       'alignment': alignment, 'thin': thin, 'layout': layout})
        previous_end = offset + size
    require(previous_end == len(raw), 'Unexpected trailing native FAT payload')
    return result


def signature_semantics(thin, layout, previous, files, identifier, cpu):
    signature = layout['signature']
    require(signature is not None, 'Native simulator export remains unsigned')
    start, allocated = signature['offset'], signature['allocated']
    raw = thin[start:start + allocated]
    require(len(raw) >= 36, 'Truncated native signature envelope')
    magic, length, count = struct.unpack_from('>3I', raw)
    require(magic == 0xfade0cc0 and count == 3 and 36 <= length <= len(raw),
            'Unreviewed native signing envelope shape')
    previous_padding = previous[start + length:start + allocated]
    previous_padding += bytes(allocated - length - len(previous_padding))
    require(raw[length:] == previous_padding, 'Native signature allocation padding is not its original preimage or zero growth')
    blobs, ranges = {}, []
    for index in range(count):
        slot, offset = struct.unpack_from('>2I', raw, 12 + 8 * index)
        require(slot not in blobs and 36 <= offset <= length - 8, 'Invalid native signing blob index')
        kind, size = struct.unpack_from('>2I', raw, offset)
        require(size >= 8 and offset + size <= length
                and not any(offset < end and begin < offset + size for begin, end in ranges),
                'Invalid or overlapping native signing blob')
        ranges.append((offset, offset + size))
        blobs[slot] = raw[offset:offset + size]
    require(set(blobs) == {0, 2, 0x10000}
            and blobs[2] == struct.pack('>3I', 0xfade0c01, 12, 0)
            and blobs[0x10000] == struct.pack('>2I', 0xfade0b01, 8),
            'Native export acquired entitlements, requirements or a signing authority')
    directory = blobs[0]
    require(len(directory) >= 88 and struct.unpack_from('>I', directory)[0] == 0xfade0c02,
            'Missing native CodeDirectory')
    version, flags, hashes, ident, specials, pages, limit = struct.unpack_from('>7I', directory, 8)
    hash_size, hash_type, platform_id, page = struct.unpack_from('>4B', directory, 36)
    require(version in {0x20400, 0x20500, 0x20600} and flags == 2
            and (hash_size, hash_type, platform_id, page) == (32, 2, 0, 14 if cpu == 0x0100000c else 12)
            and specials == 3 and limit == start
            and struct.unpack_from('>I', directory, 44)[0] == 0
            and struct.unpack_from('>I', directory, 48)[0] == 0
            and struct.unpack_from('>Q', directory, 56)[0] in {0, limit}
            and 88 <= ident < len(directory)
            and directory[ident:].split(b'\0', 1)[0] == identifier.encode(),
            'Native ad-hoc signature identity, authority or executable limit differs')
    page_bytes = 1 << page
    require(pages == (limit + page_bytes - 1) // page_bytes
            and hashes >= specials * 32 and hashes + pages * 32 <= len(directory),
            'Native signing coverage differs')
    for index in range(pages):
        require(directory[hashes + index * 32:hashes + (index + 1) * 32]
                == hashlib.sha256(thin[index * page_bytes:min((index + 1) * page_bytes, limit)]).digest(),
                'Native executable signing page hash differs')
    for index, payload in [(1, files['Info.plist']), (2, blobs[2]), (3, files[SEAL])]:
        require(directory[hashes - index * 32:hashes - (index - 1) * 32]
                == hashlib.sha256(payload).digest(), 'Native special signing slot differs')
    return {'status': 'ACTUAL_ADHOC_SHA256_PAGES_AND_RESOURCES_VERIFIED', 'identifier': identifier,
            'page_exponent': page, 'code_pages': pages, 'code_limit': limit,
            'superblob_bytes': length, 'allocated_signature_bytes': allocated,
            'entitlements': [], 'signing_authority': None}


def executable_preservation(before_files, after_files, profile):
    executable = profile['executable']
    old = fat_layout(before_files[executable], profile, original=True)
    new = fat_layout(after_files[executable], profile)
    proofs = []
    for before, after in zip(old, new):
        preservation = preserve_thin(before['thin'], after['thin'], executable,
                                     (before['cpu'], before['subtype']))
        semantic = signature_semantics(after['thin'], after['layout'], before['thin'], after_files,
                                       profile['identifier'], after['cpu'])
        proofs.append({'cpu': before['cpu'], 'subtype': before['subtype'],
                       'original_fat_offset': before['offset'], 'new_fat_offset': after['offset'],
                       'original_fat_alignment': before['alignment'],
                       'new_fat_alignment': after['alignment'],
                       'preservation': preservation, 'signature': semantic})
    return {'status': 'BOTH_ORIGINAL_ARCHITECTURES_AND_ALL_NONSIGNATURE_BYTES_PRESERVED',
            'before_sha256': digest(before_files[executable]),
            'after_sha256': digest(after_files[executable]), 'architectures': proofs}


def observe_pinned_members(path, profile):
    metadata = framework_closure(path)
    expected_files = set(profile['files'])
    directories = {'.'}
    for name in expected_files:
        require(not Path(name).is_absolute() and '..' not in Path(name).parts,
                'Unsafe native framework profile member')
        directories.update(p.as_posix() for p in Path(name).parents if p.as_posix() != '.')
    require(set(metadata) == expected_files | directories
            and all(v['kind'] == ('file' if k in expected_files else 'directory')
                    for k, v in metadata.items()), 'Pinned native framework membership or alias differs')
    files = {}
    for name, expected in profile['files'].items():
        raw = (path / name).read_bytes()
        require({'bytes': len(raw), 'sha256': digest(raw), 'mode': metadata[name]['mode']} == expected,
                'Pinned native framework bytes or permissions differ: ' + name)
        files[name] = raw
    info = plistlib.loads(files['Info.plist'])
    require(info.get('CFBundleExecutable') == profile['executable']
            and info.get('CFBundleIdentifier') == profile['identifier']
            and info.get('CFBundlePackageType') == 'FMWK', 'Original native plist identity differs')
    return metadata, files


def observe_original(path, profile):
    metadata, files = observe_pinned_members(path, profile)
    require(plistlib.loads(files['Info.plist']) == profile['original_info'], 'Original native plist differs')
    fat_layout(files[profile['executable']], profile, original=True)
    return metadata, files


def original_unsigned_failure(path, root, evidence, label, command):
    arguments = ['codesign', '--verify', '--strict', str(path)]
    try:
        command(arguments, root, evidence, label, 30)
    except (ValueError, RuntimeError) as error:
        release_failure = str(error) == 'Actual Release command failed or left an undrained child: ' + label
        require(str(error) == 'Actual command failed: ' + label or release_failure,
                'Unexpected native signature failure boundary')
        result = json.loads((evidence / (label + '.command.json')).read_bytes())
        stderr = (evidence / (label + '.stderr.log')).read_bytes()
        stdout = (evidence / (label + '.stdout.log')).read_bytes()
        require(result['command'] == arguments and result['returncode'] == 1
                and result['timed_out'] is False and result['timeout_seconds'] == 30
                and result['stderr_sha256'] == digest(stderr) and result['stdout_sha256'] == digest(stdout)
                and stderr.decode().strip() == str(path) + ': code object is not signed at all',
                'Only the exact unsigned native simulator failure is eligible')
        if release_failure:
            require(result.get('owned_group_drained') is True
                    and result.get('unexpected_children_after_parent_exit') is False,
                    'Original Release unsigned observation left an undrained child')
        return result
    raise ValueError('Original native strict signature unexpectedly passed; no sealing is authorized')


def seal_pinned_export(root, original, target, evidence, profile, command, source_proof):
    """Actual constrained transform; a fixture is not live producer qualification."""
    from amplitude_simulator_signing import retain_files
    require(platform.system() == 'Darwin', 'Native simulator sealing needs the actual Apple host')
    root, original, target, evidence = map(Path, (root, original, target, evidence))
    build = (root / 'build').resolve(strict=True)
    require(profile['framework'] in NAMES
            and profile == read_profiles()['profiles'][profile['framework']] and original != target
            and all(p.resolve(strict=True).is_relative_to(build) for p in [original, target, evidence])
            and not original.resolve().is_relative_to(target.resolve())
            and not target.resolve().is_relative_to(original.resolve()),
            'Unowned or overlapping native simulator export paths')
    for boundary in [original, target, evidence]:
        current = boundary
        while current != root:
            require(not current.is_symlink() and current.parent != current,
                    'Native simulator export parent is aliased')
            current = current.parent
    source_metadata, source_files = observe_original(original, profile)
    before_metadata, before_files = observe_original(target, profile)
    require(source_files == before_files
            and all((target / name).stat().st_nlink == 1 for name in before_files),
            'Native export differs from or hard-links its original producer')
    label = 'native-' + profile['executable']
    receipt = {'schema': 'otzaria.constrained-native-simulator-seal/1', 'status': 'FAIL',
               'framework': profile['framework'], 'source': str(original), 'export': str(target),
               'source_proof': source_proof, 'profile_sha256': PROFILE_SHA256,
               'before_source_metadata': source_metadata, 'before_export_metadata': before_metadata,
               'sdk_qualification': False, 'consumer_qualification': False,
               'native_editor_ui_tests': 0, 'native_post_signature': 'NOT_RUN'}
    receipt['retained_original'] = retain_files(evidence, label + '-original', source_files)
    receipt['retained_export_before'] = retain_files(evidence, label + '-export-before', before_files)
    try:
        for suffix, path in [('original', original), ('export-before', target)]:
            receipt[suffix + '_strict_failure'] = original_unsigned_failure(
                path, root, evidence, label + '-' + suffix + '-strict-signature', command)
        require(framework_closure(original) == source_metadata and framework_closure(target) == before_metadata,
                'Native signing inputs changed after preflight')
        command(['codesign', '--force', '--sign', '-', '--timestamp=none', '--identifier',
                 profile['identifier'], str(target)], root, evidence, label + '-export-adhoc-sign', 60)
        after_metadata = framework_closure(target)
        after_files = {name: (target / name).read_bytes() for name, row in after_metadata.items() if row['kind'] == 'file'}
        executable = profile['executable']
        require(set(after_metadata) == set(before_metadata) | {'_CodeSignature', SEAL}
                and set(after_files) == set(before_files) | {SEAL}
                and {name for name in before_files if before_files[name] != after_files[name]} == {executable},
                'Native sealing changed an original resource, plist or member')
        for name, previous in before_metadata.items():
            actual = after_metadata[name]
            require({k: v for k, v in actual.items() if k not in {'bytes', 'sha256'}}
                    == {k: v for k, v in previous.items() if k not in {'bytes', 'sha256'}},
                    'Native signing changed original filesystem metadata: ' + name)
        receipt['mach_o_preservation'] = executable_preservation(before_files, after_files, profile)
        command(['codesign', '--verify', '--strict', str(target)], root, evidence,
                label + '-export-after-strict-signature', 30)
        details = command(['codesign', '-d', '--verbose=4', str(target)], root, evidence,
                          label + '-export-after-identity', 30)
        details += (evidence / (label + '-export-after-identity.stderr.log')).read_text(errors='replace')
        require('Signature=adhoc' in details and 'Authority=' not in details
                and ('Identifier=' + profile['identifier'] + '\n') in details,
                'Native export signature acquired an unexpected authority or identifier')
        require(framework_closure(original) == source_metadata and framework_closure(target) == after_metadata,
                'Native verification changed the original or owned export')
        receipt.update(status='PASS_CONSTRAINED_NATIVE_SIMULATOR_EXPORT_SIGNATURE',
                       native_post_signature='PASS', original_producer_unchanged=True,
                       original_info_and_resources_unchanged=True, nonsignature_executable_unchanged=True)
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
                {name: (target / name).read_bytes() for name, row in observed.items() if row['kind'] == 'file'})
        except BaseException as error:
            receipt['after_observation_error'] = {'type': type(error).__name__, 'message': str(error)}
            if receipt['status'] != 'FAIL':
                receipt['status'] = 'FAIL'
                retention_error = error
        (evidence / (label + '-simulator-signing.json')).write_text(json.dumps(receipt, indent=2, sort_keys=True) + '\n')
        if retention_error is not None:
            raise retention_error


def prepare_native_simulator_export(root, products, exported, evidence, name, command):
    contract = read_profiles()
    require(name in NAMES, 'Unreviewed native simulator framework')
    source = source_identity(root, contract)
    return seal_pinned_export(root, Path(products) / name, Path(exported) / 'Frameworks' / name,
                              evidence, contract['profiles'][name], command, source)


def preserve_original_simulator_seal(root, products, exported, evidence, name, command):
    """Keep six already valid exact ad-hoc seals; never apply a new signature."""
    require(platform.system() == 'Darwin', 'Original signature verification requires the actual Apple host')
    contract = read_profiles()
    require(name in PRESERVED_NAMES, 'Unreviewed original native signature preservation')
    source = source_identity(root, contract)
    profile = contract['preserved_profiles'][name]
    root, products, exported, evidence = map(Path, (root, products, exported, evidence))
    original, target = products / name, exported / 'Frameworks' / name
    build = (root / 'build').resolve(strict=True)
    require(all(p.resolve(strict=True).is_relative_to(build) for p in [original, target, evidence])
            and original.resolve() != target.resolve()
            and not original.resolve().is_relative_to(target.resolve())
            and not target.resolve().is_relative_to(original.resolve()),
            'Unowned original native signature preservation paths')
    source_metadata, source_files = observe_pinned_members(original, profile)
    export_metadata, export_files = observe_pinned_members(target, profile)
    require(source_files == export_files, 'Originally signed native export differs from its producer')
    label = 'preserved-native-' + profile['executable']
    for suffix, path in [('original', original), ('export', target)]:
        command(['codesign', '--verify', '--strict', str(path)], root, evidence,
                label + '-' + suffix + '-strict-signature', 30)
    details = command(['codesign', '-d', '--verbose=4', str(target)], root, evidence, label + '-identity', 30)
    details += (evidence / (label + '-identity.stderr.log')).read_text(errors='replace')
    require('Signature=adhoc' in details and 'Authority=' not in details
            and 'TeamIdentifier=not set' in details
            and ('Identifier=' + profile['identifier'] + '\n') in details,
            'Original native signature identity or authority differs')
    require(framework_closure(original) == source_metadata and framework_closure(target) == export_metadata,
            'Original signature verification changed product bytes or metadata')
    return {'schema': 'otzaria.preserved-native-simulator-seal/1',
            'status': 'PASS_ORIGINAL_NATIVE_SIMULATOR_ADHOC_SEAL_UNCHANGED',
            'framework': name, 'source_proof': source, 'profile_sha256': PROFILE_SHA256,
            'source': str(original), 'export': str(target), 'source_files': profile['files'],
            'source_metadata': source_metadata, 'export_metadata': export_metadata,
            'signing_executed': False, 'original_producer_unchanged': True,
            'original_export_unchanged': True, 'native_post_signature': 'PASS',
            'sdk_qualification': False, 'consumer_qualification': False, 'native_editor_ui_tests': 0}


