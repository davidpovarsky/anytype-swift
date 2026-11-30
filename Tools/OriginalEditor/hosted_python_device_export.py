"""Select the exact original Python device arm64 container, then seal normally.

The original framework and its complete FAT binary remain unchanged. Only the
fresh exported copy loses its zero-padded single-architecture FAT container.
The original thin Release sealer still proves every nonsignature byte and runs
the real strict signature checks. This module grants no SDK or device runtime
acceptance and performs no bitcode, resource or plist transformation.
"""
import hashlib
import json
from pathlib import Path
import platform
import struct

from framework_products import framework_closure
from pbx_source import require

HERE = Path(__file__).resolve().parent
PROFILE = HERE / 'HostedSDK/native-python-device-export.json'
PROFILE_SHA256 = '9f7147cbb5f6f37581f0ec6b085bb7797319b0688a73ca29f98cb9bb45f900f4'
NAME = 'Python.framework'
REVISION = '9bcdecfc829d446a773a78b249e894e204b1bcaa'
SEAL = '_CodeSignature/CodeResources'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read_profile(root):
    from hosted_native_simulator_signing import regular_file
    raw = PROFILE.read_bytes()
    require(digest(raw) == PROFILE_SHA256, 'Python device export profile differs')
    value = json.loads(raw)
    require(value['schema'] == 'otzaria.pinned-original-python-device-export/1'
            and value['source_revision'] == REVISION
            and value['prepared_framework_path']
                == 'Vendor/Python/Python.xcframework/ios-arm64/Python.framework'
            and value['profile']['framework'] == NAME
            and value['profile']['executable'] == 'Python'
            and len(value['profile']['architectures']) == 1
            and value['profile']['selected_original_signature'] is None
            and value['profile']['llvm_segments'] == []
            and value['source_product_changes'] == 0 and value['sdk_accepted'] is False,
            'Unreviewed original Python device container scope')
    for name, expected in value['original_helpers'].items():
        require(digest(regular_file(Path(root) / name, root)) == expected,
                'An original Python export prerequisite helper differs')
    return value


def observe_original(path, profile):
    from hosted_native_simulator_signing import observe_pinned_members
    from hosted_native_device_export import select_original_arm64
    from HostedRelease.release_signing import thin_layout
    metadata, files = observe_pinned_members(path, profile)
    require(SEAL not in files, 'Pinned unsigned Python source acquired a resource seal')
    import plistlib
    require(plistlib.loads(files['Info.plist']) == profile['original_info'],
            'Original Python device plist differs')
    selected = select_original_arm64(files['Python'], profile)
    raw = selected['bytes']
    layout = thin_layout(raw, 'Python', 'iphoneos')
    platforms, llvm = [], []
    for code, length, offset in layout['commands']:
        if code == 0x32:
            number, minimum, sdk = struct.unpack_from('<3I', raw, offset + 8)
            platforms.append({'offset': offset, 'platform': number,
                              'minimum_os_raw': minimum, 'sdk_raw': sdk})
        if code == 0x19 and raw[offset + 8:offset + 24].split(b'\0', 1)[0] == b'__LLVM':
            llvm.append(offset)
    require(layout['signature'] is None and platforms == profile['platform_commands']
            and llvm == [] and profile['original_info']['MinimumOSVersion'] == '13.0',
            'Original Python signature, platform or packaging facts differ')
    selected['proof'].update(original_selected_signature=None,
                             unsigned_proved_by_original_macho_parser=True,
                             original_platform_commands=platforms, llvm_segments=[],
                             plist_and_resources_unchanged=True)
    return metadata, files, selected


def source_identity(root, contract):
    from hosted_native_simulator_signing import (regular_file,
        read_profiles as read_original, source_identity as original_identity)
    root = Path(root).resolve(strict=True)
    identity = original_identity(root, read_original())
    catalog = json.loads(regular_file(root / 'Tools/Hanlin/assistant_native_artifacts.json', root))
    selected = [row for row in catalog['artifacts'] if row['target'] == 'Python']
    require(len(selected) == 1
            and all(selected[0][key] == contract['artifact'][key] for key in ['bytes', 'checksum', 'url'])
            and catalog['sourceCommit'] == contract['artifact']['catalog_source'],
            'Original Python device archive differs from the genuine catalog')
    device = [row for row in selected[0]['libraries'] if row['platform'] == 'ios' and row.get('variant') is None]
    require(device == [{'architectures': ['arm64'], 'binary': 'ios-arm64/Python.framework/Python',
                        'binarySHA256': contract['profile']['files']['Python']['sha256'],
                        'identifier': 'ios-arm64', 'platform': 'ios', 'variant': None}],
            'Original Python device member differs from the canonical source declaration')
    prepared = root / 'Dependencies/Hanlin'
    marker = json.loads(regular_file(prepared / '.pinkha-source.json', root))
    prefix = contract['prepared_framework_path'] + '/'
    marked = {name[len(prefix):]: value for name, value in marker['files'].items() if name.startswith(prefix)}
    expected = {name: row['sha256'] for name, row in contract['profile']['files'].items()}
    require(marked == expected and len(marked) == 287,
            'Genuine prepared Python source membership or bytes differ')
    metadata, files, selected = observe_original(prepared / contract['prepared_framework_path'],
                                                 contract['profile'])
    return {**identity, 'prepared_framework_path': contract['prepared_framework_path'],
            'matched_prepared_source_files': len(files),
            'actual_prepared_directory_modes': {name: row['mode'] for name, row in metadata.items()
                                                if row['kind'] == 'directory'},
            'upstream_zip_directory_modes_presumed': False,
            'selected_original_signature': selected['proof']['original_selected_signature'],
            'device_archive': contract['artifact'], 'sdk_accepted': False}


def prepare_python_device_export(root, products, exported, evidence, command):
    from amplitude_simulator_signing import retain_files
    from hosted_native_device_export import replace_owned_file, metadata_identity
    from HostedRelease.release_signing import seal_framework
    require(platform.system() == 'Darwin', 'Python device export needs the actual Apple host')
    root, products, exported, evidence = map(Path, (root, products, exported, evidence))
    contract = read_profile(root)
    source = source_identity(root, contract)
    profile = contract['profile']
    original, target = products / NAME, exported / 'Frameworks' / NAME
    build = (root / 'build').resolve(strict=True)
    paths = [original, target, evidence]
    require(all(path.resolve(strict=True).is_relative_to(build) for path in paths)
            and all(not a.resolve().is_relative_to(b.resolve())
                    for a in paths for b in paths if a is not b),
            'Unowned or overlapping original Python export paths')
    for boundary in paths:
        current = boundary
        while current != root:
            require(not current.is_symlink() and current.parent != current,
                    'Python device export parent is aliased')
            current = current.parent
    source_metadata, source_files, selected = observe_original(original, profile)
    before_metadata, before_files, export_selection = observe_original(target, profile)
    require(source_files == before_files and selected == export_selection
            and metadata_identity(source_metadata) == metadata_identity(before_metadata)
            and all((target / name).stat().st_nlink == 1 for name in before_files),
            'Python export differs from or hard-links its actual original producer')
    label = 'native-device-Python'
    receipt_path = evidence / (label + '-export.json')
    require(not receipt_path.exists() and not receipt_path.is_symlink(),
            'Python export evidence already exists')
    receipt = {'schema': 'otzaria.exact-original-python-device-container-export/1', 'status': 'FAIL',
        'framework': NAME, 'platform': 'iphoneos', 'source': str(original), 'export': str(target),
        'source_proof': source, 'profile_sha256': PROFILE_SHA256,
        'before_source_metadata': source_metadata, 'before_export_metadata': before_metadata,
        'sdk_qualification': False, 'consumer_qualification': False, 'app_store_acceptance': False,
        'native_editor_ui_tests': 0, 'bitcode_transformations': 0, 'plist_changes': 0}
    receipt['retained_original'] = retain_files(evidence, label + '-original', source_files)
    receipt['retained_export_before'] = retain_files(evidence, label + '-export-before', before_files)
    try:
        # The exact original slice has no LC_CODE_SIGNATURE. This fact comes
        # from the unchanged original parser and exact bytes, not an assumed
        # codesign diagnostic. The original Release sealer signs fresh exports.
        replace_owned_file(target / 'Python', before_files['Python'], selected['bytes'])
        receipt['arm64_container_selection'] = selected['proof']
        selected_metadata = framework_closure(target)
        selected_files = {name: (target / name).read_bytes() for name in before_files}
        require(metadata_identity(selected_metadata) == metadata_identity(before_metadata)
                and {name for name in before_files if before_files[name] != selected_files[name]} == {'Python'}
                and selected_files['Python'] == selected['bytes'],
                'Python container removal changed an unrelated original member or metadata')
        receipt['retained_selected_export'] = retain_files(evidence, label + '-selected-arm64', selected_files)
        receipt['original_release_seal'] = seal_framework(root, exported, NAME, 'iphoneos', evidence, command)
        after_metadata = framework_closure(target)
        after_files = {name: (target / name).read_bytes() for name, row in after_metadata.items() if row['kind'] == 'file'}
        require(set(after_files) == set(before_files) | {SEAL}
                and {name for name in before_files if before_files[name] != after_files[name]} == {'Python'}
                and set(after_metadata) == set(before_metadata) | {'_CodeSignature', SEAL}
                and metadata_identity({name: after_metadata[name] for name in before_metadata})
                    == metadata_identity(before_metadata),
                'Python export changed an original resource or filesystem metadata')
        require(framework_closure(original) == source_metadata,
                'Python container preparation changed the original producer')
        receipt.update(status='PASS_EXACT_PYTHON_DEVICE_CONTAINER_AND_ORIGINAL_SEAL',
            original_producer_unchanged=True, complete_upstream_fat_retained=True,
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
                {name: (target / name).read_bytes() for name, row in observed.items() if row['kind'] == 'file'})
        except BaseException as error:
            receipt['after_observation_error'] = {'type': type(error).__name__, 'message': str(error)}
            if receipt['status'] != 'FAIL':
                receipt['status'] = 'FAIL'
                retention_error = error
        with receipt_path.open('x') as stream:
            stream.write(json.dumps(receipt, indent=2, sort_keys=True) + '\n')
        if retention_error is not None:
            raise retention_error
