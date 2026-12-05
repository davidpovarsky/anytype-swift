"""Bind the current hosted swift-log product before checking single definitions.

The historical SharedRuntime ownership profile remains unchanged.  Xcode's
current, already observed automatic Logging product is a separate dynamic
image shared by Logger and the original editor, not code embedded in Logger.
This observation grants no framework, consumer, resource or native acceptance.
"""
import hashlib
import json
from pathlib import Path
import plistlib
import struct

from pbx_source import require


PROFILE = 'otzaria.current-hosted-logging-product/1'
LOGGING_OWNER = 'Logging_35C93DA702091ECE_PackageProduct'
DEPENDENCY_MODULE_OWNERS = {'Logging': LOGGING_OWNER}
LOGGING_PIN = {'revision': '96a2f8a0fa41e9e09af4585e2724c4e825410b91', 'version': '1.6.2'}
APPLICATION_LOGGING_PIN = {'revision': '96a2f8a0fa41e9e09af4585e2724c4e825410b91'}
LOGGER_MANIFEST_SHA256 = '14beaca123a13e4e84aa8d788b55f2d4ee8e3ffe88903ce58a4883b7fb41baf2'
SEAL_PATH = 'Tools/OriginalEditor/HostedSDK/logging-resource-seal-observation.json'
SEAL_SHA256 = 'd99aadab87b584ed72362aa60309fb05875c0213d9a90aca452eebdc4c00f559'
DYLIB_COMMANDS = {0xC, 0xD, 0x80000018, 0x8000001F, 0x80000023, 0x20}


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def regular(path, parent):
    require(path.is_file() and not path.is_symlink() and path.resolve(strict=True) == path
            and path.is_relative_to(parent), 'Aliased or absent current Logging input')
    return path


def parse_dylib_commands(header):
    """Read bounded actual ARM64 Mach-O commands, including strong/weak identity."""
    require(len(header) >= 32, 'Truncated current Logging Mach-O header')
    magic, cpu, subtype, kind, count, size, flags, reserved = struct.unpack_from('<8I', header)
    require(magic == 0xFEEDFACF and cpu == 0x100000C and kind == 6
            and 0 < count <= 4096 and 0 < size <= 2 * 1024**2 and len(header) == 32 + size,
            'Current Logging profile requires an actual bounded ARM64 dynamic image')
    offset, commands = 32, []
    for _ in range(count):
        require(offset + 8 <= len(header), 'Truncated current Logging load command')
        command, length = struct.unpack_from('<II', header, offset)
        require(length >= 8 and length % 8 == 0 and offset + length <= len(header),
                'Malformed current Logging load command length')
        if command in DYLIB_COMMANDS:
            require(length >= 24, 'Truncated current Logging dylib command')
            name_offset = struct.unpack_from('<I', header, offset + 8)[0]
            require(24 <= name_offset < length, 'Malformed current Logging dylib name offset')
            encoded = header[offset + name_offset:offset + length]
            require(b'\0' in encoded, 'Unterminated current Logging dylib name')
            name = encoded.split(b'\0', 1)[0].decode('utf-8')
            require(name and '\n' not in name and '\r' not in name, 'Invalid current Logging dylib name')
            commands.append({'command': command, 'name': name})
        offset += length
    require(offset == len(header), 'Current Logging load command count or extent differs')
    return {'cpu_type': cpu, 'cpu_subtype': subtype, 'file_type': kind,
            'command_count': count, 'load_command_bytes': size, 'dylib_commands': commands}


def observe_current_logging_product(root, distribution, pins, binaries):
    """Validate real source/lock, bundle, image identity and both live link edges."""
    root, distribution = Path(root).resolve(strict=True), Path(distribution).resolve(strict=True)
    seal_path = regular(root / SEAL_PATH, root)
    require(digest(seal_path) == SEAL_SHA256, 'Original observed Logging product seal changed')
    seal = json.loads(seal_path.read_bytes())
    require(seal['framework'] == LOGGING_OWNER + '.framework'
            and seal['identifier'] == 'swift-log.Logging'
            and seal['package']['identity'] == 'swift-log'
            and seal['package']['state'] == LOGGING_PIN,
            'Observed original Logging product identity differs')
    logger_manifest = regular(root / 'Modules/Logger/Package.swift', root)
    require(digest(logger_manifest) == LOGGER_MANIFEST_SHA256,
            'Original Logger dependency declaration changed')
    lock_path = regular(distribution / 'SourceProvenance/Original-Package.resolved', distribution)
    lock_rows = json.loads(lock_path.read_bytes())['pins']
    actual = [row for row in lock_rows if row['identity'] == 'swift-log']
    require(len(actual) == 1 and actual[0] == {**seal['package'], 'state': APPLICATION_LOGGING_PIN} and pins.get('swift-log') == APPLICATION_LOGGING_PIN,
            'Actual current Logging package identity or immutable revision differs')

    identities = {LOGGING_OWNER: 'swift-log.Logging', 'Logger': 'logger.Logger',
                  'AnytypeOriginalEditor': 'org.otzaria.anytype.original-editor'}
    observed = {}
    for name, identifier in identities.items():
        framework = distribution / 'Frameworks' / (name + '.framework')
        require(framework.is_dir() and not framework.is_symlink() and framework.resolve(strict=True) == framework,
                'Current Logging framework is absent or aliased')
        info_path = regular(framework / 'Info.plist', distribution)
        info = plistlib.loads(info_path.read_bytes())
        require(info.get('CFBundleExecutable') == name and info.get('CFBundleIdentifier') == identifier
                and info.get('CFBundlePackageType') == 'FMWK', 'Current Logging framework identity differs')
        binary = regular(framework / name, distribution)
        expected_binary = {'path': binary.relative_to(distribution).as_posix(), 'sha256': digest(binary)}
        require(binaries.get(name) == expected_binary,
                'Current Logging topology is not bound to the actual symbol-scanned image')
        with binary.open('rb') as stream:
            initial = stream.read(32)
            require(len(initial) == 32, 'Truncated current Logging binary')
            size = struct.unpack_from('<I', initial, 20)[0]
            require(0 < size <= 2 * 1024**2, 'Unbounded current Logging command region')
            header = initial + stream.read(size)
        parsed = parse_dylib_commands(header)
        expected_id = '@rpath/' + name + '.framework/' + name
        require([row['name'] for row in parsed['dylib_commands'] if row['command'] == 0xD] == [expected_id],
                'Current Logging dynamic install identity differs')
        observed[name] = {**expected_binary, 'identifier': identifier, 'executable': name,
                          'info_sha256': digest(info_path),
                          'mach_o_header_sha256': hashlib.sha256(header).hexdigest(), **parsed}

    install_name = '@rpath/' + LOGGING_OWNER + '.framework/' + LOGGING_OWNER
    edges = []
    for consumer in ('Logger', 'AnytypeOriginalEditor'):
        links = [row for row in observed[consumer]['dylib_commands'] if row['name'] == install_name]
        require(links == [{'command': 0xC, 'name': install_name}],
                'Current Logger and editor must strongly load the same exact Logging product')
        edges.append({'consumer': consumer, 'command': 'LC_LOAD_DYLIB', 'install_name': install_name})
    return {'schema': PROFILE, 'status': 'OBSERVED_PINNED_CURRENT_HOSTED_LOGGING_PRODUCT',
            'dependency_module_owners': dict(DEPENDENCY_MODULE_OWNERS), 'package': actual[0],
            'original_package_lock_sha256': digest(lock_path),
            'logger_manifest_sha256': LOGGER_MANIFEST_SHA256, 'existing_seal_sha256': SEAL_SHA256,
            'application_revision_pin_adoption': {'original_state': LOGGING_PIN, 'actual_state': APPLICATION_LOGGING_PIN, 'revision_changed': False},
            'binary_identity': observed, 'required_load_edges': edges,
            'acceptance_granted': False}
