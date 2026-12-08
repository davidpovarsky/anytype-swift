"""Preserve the seven exact published Expo/React Simulator seals.

This is the original native-preservation route with a closed current catalog
selection. It never signs, thins, rebuilds or rewrites a native framework.
"""
import hashlib
import json
from pathlib import Path
import platform
import plistlib

from framework_products import framework_closure
from pbx_source import require
from application_split_additional_native_seals import observe_pinned_members, fat_layout
from application_split_native_source_identity import source_identity as application_identity
from hosted_native_simulator_signing import read_profiles as legacy_profiles, regular_file

HERE = Path(__file__).resolve().parent
PROFILE = HERE / 'application-split-expo-preserved-seals.json'
PROFILE_SHA256 = '265e07c4c3783bc5d2b922a9f8a8794d691e46576765e7cd7b9f6c231e9eab84'
SOURCE = '917570b6e00a86235f62261ea31e4f0277f0a42d'
REVISION = '284b54803ab9708526cb19afcd5b89f36b72b141'
NAMES = {'ExpoBrownfield.framework', 'ExpoModulesCore.framework',
         'ExpoModulesJSI.framework', 'ExpoModulesWorklets.framework',
         'React.framework', 'ReactNativeDependencies.framework', 'hermesvm.framework'}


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
    rows = [item for item in catalog['artifacts'] if item['target'] == profile['executable']]
    require(len(rows) == 1 and rows[0] == profile['artifact'],
            'Original Expo artifact no longer matches its published source')
    libraries = [row for row in rows[0]['libraries'] if row.get('variant') == 'simulator']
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
