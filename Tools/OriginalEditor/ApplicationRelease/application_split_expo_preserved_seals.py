"""Preserve the exact original Expo/React and NativeScript Simulator seals.

This is the original native-preservation route with a closed current catalog
selection. It never signs, thins, rebuilds or rewrites a native framework.
"""
import hashlib
import json
from pathlib import Path
import platform
import plistlib
import subprocess

from framework_products import framework_closure
from pbx_source import require
from application_split_additional_native_seals import observe_pinned_members, fat_layout
from application_split_native_source_identity import source_identity as application_identity
from hosted_native_simulator_signing import read_profiles as legacy_profiles, regular_file

HERE = Path(__file__).resolve().parent
PROFILE = HERE / 'application-split-expo-preserved-seals.json'
PROFILE_SHA256 = '421fd0da6c43e441aea51d820a9a30f5b06c7857fbfe42a0187b7d4817735ab5'
SOURCE = '917570b6e00a86235f62261ea31e4f0277f0a42d'
REVISION = '284b54803ab9708526cb19afcd5b89f36b72b141'
NAMES = {'ExpoBrownfield.framework', 'ExpoModulesCore.framework',
         'ExpoModulesJSI.framework', 'ExpoModulesWorklets.framework',
         'React.framework', 'ReactNativeDependencies.framework', 'hermesvm.framework',
         'NSCWinterTC.framework', 'NativeScript.framework', 'TKLiveSync.framework'}
SWIFTPM_NAMES = {'NativeScript.framework', 'TKLiveSync.framework'}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read_profiles():
    raw = regular_file(PROFILE, HERE)
    require(digest(raw) == PROFILE_SHA256, 'Original Expo preservation profile changed')
    value = json.loads(raw)
    require(value['schema'] == 'otzaria.original-expo-native-simulator-preserved-seals/1'
            and value['source_sha'] == SOURCE and value['hanlin_revision'] == REVISION
            and set(value['profiles']) == NAMES,
            'Unreviewed original Expo seal preservation scope')
    return value


def original_swiftpm_source(root, products, contract, profile, name):
    """Read only the two exact ios-spm remote binary targets already compiled."""
    require(name in SWIFTPM_NAMES, 'Unreviewed SwiftPM framework preservation')
    pin = contract['swiftpm_origin']
    packages = products.parents[2] / 'SourcePackages'
    require(packages.resolve(strict=True) == packages
            and packages.is_relative_to(root / 'build'),
            'Original SwiftPM binary artifacts have another physical owner')
    lock = root / pin['lock_path']
    raw_lock = regular_file(lock, root)
    require(digest(raw_lock) == pin['lock_sha256']
            and raw_lock == subprocess.check_output(
                ['git', '--no-replace-objects', '-C', str(root),
                 'show', SOURCE + ':' + pin['lock_path']]),
            'Original committed SwiftPM lock changed')
    lock_value = json.loads(raw_lock)
    require(lock_value['version'] == pin['lock_schema']
            and [row for row in lock_value['pins'] if row['identity'] == 'ios-spm'] == [pin['pin']],
            'Original locked NativeScript package source changed')
    checkout = packages / pin['checkout_path']
    raw_manifest = regular_file(checkout / 'Package.swift', root)
    require(checkout.resolve(strict=True) == checkout
            and subprocess.check_output(
                ['git', '--no-replace-objects', '-C', str(checkout), 'rev-parse', 'HEAD'],
                text=True).strip() == pin['pin']['state']['revision']
            and digest(raw_manifest) == pin['manifest_sha256']
            and raw_manifest == subprocess.check_output(
                ['git', '--no-replace-objects', '-C', str(checkout),
                 'show', pin['pin']['state']['revision'] + ':Package.swift']),
            'Original NativeScript checkout or declared binary targets changed')
    raw_workspace = regular_file(packages / 'workspace-state.json', root)
    require(digest(raw_workspace) == pin['workspace_sha256'],
            'Actual original SwiftPM artifact resolution changed')
    workspace = json.loads(raw_workspace)
    require(workspace['version'] == pin['workspace_version']
            and [row for row in workspace['object']['dependencies']
                 if row['packageRef']['identity'] == 'ios-spm'] == pin['workspace_dependencies'],
            'Actual NativeScript package checkout binding changed')
    artifact = profile['swiftpm_artifact']
    require([row for row in workspace['object']['artifacts']
             if row['targetName'] == profile['executable']] == [artifact]
            and artifact['packageRef']['identity'] == pin['pin']['identity']
            and artifact['packageRef']['location'] == pin['pin']['location']
            and artifact['source']['type'] == 'remote'
            and artifact['source']['checksum'] in raw_manifest.decode()
            and ('/' + profile['executable'] + '.xcframework.zip') in raw_manifest.decode(),
            'Actual SwiftPM binary target URL/checksum or artifact owner changed')
    package_requirement = root / pin['hanlin_requirement']['path']
    require(digest(regular_file(package_requirement, root)) == pin['hanlin_requirement']['sha256'],
            'Original Hanlin NativeScript product dependency changed')
    relative = Path(profile['relative_path'])
    require(not relative.is_absolute() and '..' not in relative.parts,
            'Unsafe original SwiftPM artifact slice')
    original = packages / relative
    xcframework = Path(artifact['path'])
    require(xcframework == packages / profile['xcframework_path']
            and xcframework.resolve(strict=True) == xcframework
            and xcframework.is_relative_to(packages / 'artifacts/ios-spm'),
            'Original SwiftPM XCFramework path changed or is aliased')
    raw_info = regular_file(xcframework / 'Info.plist', root)
    require(digest(raw_info) == profile['xcframework_info_sha256'],
            'Original SwiftPM XCFramework declaration changed')
    libraries = [row for row in plistlib.loads(raw_info)['AvailableLibraries']
                 if row.get('SupportedPlatform') == 'ios'
                 and row.get('SupportedPlatformVariant') == 'simulator']
    require(libraries == [profile['slice']]
            and set(libraries[0]['SupportedArchitectures']) == {'arm64', 'x86_64'}
            and original == xcframework / libraries[0]['LibraryIdentifier'] / libraries[0]['LibraryPath']
            and original.resolve(strict=True) == original,
            'Original NativeScript iOS Simulator slice or architectures changed')
    return original

def source_identity(root, products, contract, name):
    root, products = Path(root), Path(products)
    require(name in NAMES and contract == read_profiles(),
            'Unreviewed original Expo framework preservation')
    require(products.resolve(strict=True) == products
            and products.name == 'Release-Anytype-iphonesimulator'
            and products.parent.name == 'Products' and products.parent.parent.name == 'Build'
            and products.parents[2].parent.parent == root / 'build',
            'Original Expo compiler products have another owner')
    identity = application_identity(root, legacy_profiles())
    sdk = root / 'Dependencies/Hanlin'
    raw = regular_file(sdk / 'docs/native-artifacts.json', root)
    catalog = json.loads(raw)
    require(digest(raw) == identity['native_catalog_sha256'] == contract['catalog_sha256']
            and catalog['state'] == 'published',
            'Original Expo published catalog differs')
    profile = contract['profiles'][name]
    if name in SWIFTPM_NAMES:
        original = original_swiftpm_source(root, products, contract, profile, name)
        metadata, files = observe_pinned_members(original, profile)
        fat_layout(files[profile['executable']], profile, original=True)
        return original, profile, identity, metadata, files
    rows = [item for item in catalog['artifacts'] if item['target'] == profile['executable']]
    require(len(rows) == 1 and rows[0] == profile['artifact'],
            'Original Expo artifact no longer matches its published source')
    libraries = [row for row in rows[0]['libraries']
                 if row.get('variant') == 'simulator' and row.get('platform') == 'ios']
    require(len(libraries) == 1 and libraries[0]['platform'] == 'ios'
            and set(libraries[0]['architectures']) == {'arm64', 'x86_64'}
            and libraries[0]['binarySHA256'] == profile['files'][profile['executable']]['sha256'],
            'Original Expo published two-architecture executable differs')
    relative = Path(rows[0]['installPath']) / Path(libraries[0]['binary']).parent
    require(relative.as_posix() == profile['relative_path']
            and not relative.is_absolute() and '..' not in relative.parts,
            'Original Expo artifact slice owner changed')
    original = sdk / relative
    require(original.resolve(strict=True) == original and original.is_relative_to(sdk),
            'Original Expo published source is aliased')
    metadata, files = observe_pinned_members(original, profile)
    fat_layout(files[profile['executable']], profile, original=True)
    return original, profile, identity, metadata, files


def preserve_original_expo_seal(root, products, exported, evidence, name, command):
    """Read-only actual Apple validation; no native or editor acceptance."""
    require(platform.system() == 'Darwin', 'Original Expo seals require the actual Apple host')
    root, products, exported, evidence = map(Path, (root, products, exported, evidence))
    contract = read_profiles()
    original, profile, source, source_metadata, source_files = source_identity(
        root, products, contract, name)
    product, target = products / name, exported / 'Frameworks' / name
    build = (root / 'build').resolve(strict=True)
    for path in (product, target, evidence):
        require(path.resolve(strict=True) == path and path.is_relative_to(build),
                'Original Expo preservation path is unowned or aliased')
    require(original != product != target and not target.is_relative_to(product)
            and not product.is_relative_to(target), 'Original Expo source/export ownership overlaps')
    product_metadata, product_files = observe_pinned_members(product, profile)
    target_metadata, target_files = observe_pinned_members(target, profile)
    require(source_files == product_files == target_files,
            'Original Expo published, compiled and exported bytes differ')
    architecture_proof = fat_layout(target_files[profile['executable']], profile, original=True)
    label = 'preserved-expo-' + profile['executable']
    for suffix, path in [('published', original), ('compiled', product), ('export', target)]:
        command(['codesign', '--verify', '--strict', '--all-architectures', str(path)],
                root, evidence, label + '-' + suffix + '-strict-signature', 30)
    details = command(['codesign', '-d', '--verbose=4', str(target)], root, evidence,
                      label + '-identity', 30)
    details += (evidence / (label + '-identity.stderr.log')).read_text(errors='replace')
    require('Signature=adhoc' in details and 'Authority=' not in details
            and 'TeamIdentifier=not set' in details
            and ('Identifier=' + profile['identifier'] + '\n') in details,
            'Original Expo signature identity or authority differs')
    require(framework_closure(original) == source_metadata
            and framework_closure(product) == product_metadata
            and framework_closure(target) == target_metadata,
            'Original Expo verification changed source, compiler or export bytes/metadata')
    return {'schema': 'otzaria.preserved-expo-native-simulator-seal/1',
            'status': 'PASS_ORIGINAL_EXPO_NATIVE_SIMULATOR_ADHOC_SEAL_UNCHANGED',
            'framework': name, 'source_proof': source, 'profile_sha256': PROFILE_SHA256,
            'source': str(original), 'compiled': str(product), 'export': str(target),
            'source_files': profile['files'], 'source_metadata': source_metadata,
            'compiled_metadata': product_metadata, 'export_metadata': target_metadata,
            'architectures': [{key: row[key] for key in
                ('cpu', 'subtype', 'offset', 'bytes', 'alignment')} for row in architecture_proof],
            'signing_executed': False, 'original_producer_unchanged': True,
            'original_export_unchanged': True, 'nonsignature_executable_unchanged': True,
            'native_post_signature': 'PASS', 'sdk_qualification': False,
            'consumer_qualification': False, 'native_editor_ui_tests': 0}
