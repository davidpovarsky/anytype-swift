"""Exact original Hanlin declaration inputs, with prepared-source provenance.

The original Clang exporter/reader remain unchanged. This helper admits only
the 35 reviewed declarations already compiled from the pinned Hanlin source.
It does not add translation units or manufacture compiler-generated module maps.
"""
import hashlib
import json
import os
from pathlib import Path

from clang_product_closure import (
    HEADER_SUFFIXES, Package, clang_arguments, modulemap_declarations,
    relative_path, stable_bytes, unaliased, write_new,
)
from framework_profile import blob
from pbx_source import require

PIN_PATH = Path(__file__).with_name('application-split-hanlin-clang-source.json')
REVISION = '284b54803ab9708526cb19afcd5b89f36b72b141'
SOURCE_KIND = 'PINNED_GIT_PREPARED_LOCAL_HANLIN_DECLARATIONS'
EXPORT_PREFIX = 'Clang/Packages/hanlin-ai-prepared'
MAX_RETENTION_BYTES = 64 * 1024 * 1024


def identity(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def project_root(derived, lock_path):
    root = Path(lock_path).parents[4]
    require(Path(lock_path) == root / 'Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved'
            and Path(derived).parent.parent == root / 'build',
            'Unowned original Hanlin compiler/lock root')
    return root


class HanlinDeclarations:
    def __init__(self, derived, exported, collection, source, lock_path):
        self.root = project_root(derived, lock_path)
        self.prepared = unaliased(self.root / 'Dependencies/Hanlin', self.root, True)
        self.exported = Path(exported)
        pin_raw = stable_bytes(unaliased(PIN_PATH, Path(__file__).parent, False))
        self.pin = json.loads(pin_raw)
        require(self.pin.get('schema') == 'otzaria.original-application-hanlin-clang-source/1'
                and self.pin.get('revision') == REVISION
                and self.pin.get('source_kind') == SOURCE_KIND
                and self.pin.get('export_prefix') == EXPORT_PREFIX
                and self.pin.get('implementation_translation_units_exported_or_added') is False,
                'Unreviewed prepared Hanlin Clang source contract')
        self.maps = self.pin['module_maps']
        self.headers = self.pin['headers']
        self.roots = self.pin['header_search_paths']
        declarations = self.pin['declarations']
        require(len(self.maps) == 5 and len(self.headers) == 30 and len(self.roots) == 7
                and len(set(self.maps + self.headers)) == 35
                and set(declarations) == set(self.maps + self.headers),
                'Prepared Hanlin declaration membership differs')
        for name in self.maps + self.headers + self.roots:
            relative_path(name)
        source_pin = stable_bytes(unaliased(self.root / 'Tools/Hanlin/application-sdk50b.lock.json', self.root, False))
        preparation = stable_bytes(unaliased(self.root / 'Tools/Hanlin/prepare_application_sdk.py', self.root, False))
        application = source['assistant_dependency_source']['application_sdk']
        require(json.loads(source_pin)['revision'] == REVISION
                and source['assistant_dependency_source']['hanlin_source'] == REVISION
                and application['mode'] == 'application-v1'
                and application['sourceContractSHA256'] == self.pin['original_application_source_contract_sha256'],
                'Original application Hanlin preparation/source identity differs')
        marker_raw = stable_bytes(unaliased(self.prepared / '.hanlin-sdk/installation.json', self.prepared, False))
        native_raw = stable_bytes(unaliased(self.prepared / '.hanlin-sdk/native-artifacts-installed.json', self.prepared, False))
        require(identity(marker_raw)['sha256'] == application['originalInstallationSHA256']
                and identity(native_raw)['sha256'] == application['originalNativeInstallationSHA256']
                and source['assistant_dependency_source']['nativeInputs']['catalogSHA256']
                    == self.pin['original_native_catalog_sha256'],
                'Original application installation or native catalog differs')
        canonical = unaliased(self.root / 'build/application50b-clang-source', self.root, True)
        # The Git repository is the original canonical checkout, never its
        # prepared materialization. The original Package reader proves blobs.
        self.package = Package('hanlin-ai', REVISION, canonical,
                               self.exported / EXPORT_PREFIX, self.root)
        self.prepared_proof = {}
        for name, expected in declarations.items():
            raw, git_proof = self.package.read(name)
            actual = stable_bytes(unaliased(self.prepared / name, self.prepared, False))
            require(git_proof['git_mode'] == '100644'
                    and {**identity(raw), 'git_blob': blob(raw)} == expected
                    and raw == actual,
                    'Prepared Hanlin declaration differs from its exact Git blob: ' + name)
            self.prepared_proof[name] = {**git_proof, 'prepared_path': str(self.prepared / name)}
        for name in self.roots:
            directory = unaliased(self.prepared / name, self.prepared, True)
            observed = set()
            for path in directory.rglob('*'):
                require(not path.is_symlink(), 'Prepared Hanlin declaration root contains an alias')
                if path.is_file() and path.suffix.lower() in HEADER_SUFFIXES:
                    observed.add(path.relative_to(self.prepared).as_posix())
            require(observed == {p for p in self.headers if Path(p).is_relative_to(name)},
                    'Prepared Hanlin header root has an unreviewed declaration')
        for name in self.maps:
            raw = stable_bytes(self.prepared / name)
            for match in modulemap_declarations(raw):
                header = match['path'].decode('utf-8')
                relative_path(header)
                require((Path(name).parent / header).as_posix() in self.headers,
                        'Prepared Hanlin module map borrows an unreviewed header')
        maps, includes = clang_arguments(collection['compiler_arguments'])
        require({p.relative_to(self.prepared).as_posix() for p in maps if p.is_relative_to(self.prepared)}
                    == set(self.maps)
                and {p.relative_to(self.prepared).as_posix() for p in includes if p.is_relative_to(self.prepared)}
                    == set(self.roots),
                'Actual compiler Hanlin maps or include roots differ from reviewed membership')
        self.proof = {
            'schema': 'otzaria.original-hanlin-clang-binding/1',
            'source_kind': SOURCE_KIND, 'revision': REVISION,
            'canonical_git_checkout': str(canonical), 'prepared_directory': str(self.prepared),
            'manifest_path': str(PIN_PATH), 'manifest_sha256': hashlib.sha256(pin_raw).hexdigest(),
            'original_source_pin': identity(source_pin),
            'original_preparation_helper': identity(preparation),
            'prepared_source_marker': identity(marker_raw),
            'module_maps': self.maps, 'header_search_paths': self.roots,
            'declarations': self.prepared_proof,
            'source_sha': source['head_sha'], 'run_id': source['run_id'],
            'run_attempt': source['run_attempt'],
            'implementation_translation_units_exported_or_added': False,
            'consumer_or_native_qualification': False,
        }

    def is_map(self, path):
        return path in {self.prepared / name for name in self.maps}

    def is_include(self, path):
        return path in {self.prepared / name for name in self.roots}

    def relative_export(self, path):
        require(path in {self.prepared / name for name in self.maps + self.headers + self.roots},
                'Unreviewed prepared Hanlin declaration path')
        return EXPORT_PREFIX + '/' + path.relative_to(self.prepared).as_posix()

    def mapped(self, path):
        return self.exported / self.relative_export(path)

    def export_headers(self):
        for name in self.headers:
            self.package.export(name)

    def export_map(self, path):
        require(self.is_map(path), 'Unreviewed prepared Hanlin module map')
        name = path.relative_to(self.prepared).as_posix()
        self.package.export(name)
        raw = stable_bytes(self.mapped(path))
        for match in modulemap_declarations(raw):
            require(self.mapped(path.parent / match['path'].decode('utf-8')).is_file(),
                    'Prepared Hanlin module map header was not exported')
        return {'path': self.relative_export(path), 'source': str(path),
                'original_sha256': hashlib.sha256(raw).hexdigest(),
                'exported_sha256': hashlib.sha256(raw).hexdigest(),
                'transformation': 'EXACT_ORIGINAL_TRACKED_BYTES',
                'source_kind': SOURCE_KIND, 'git_revision': REVISION,
                'git_blob': self.package.records[name]['git_blob']}


def retain_actual_clang_inputs(derived, collection, source, lock_path, evidence, configuration, platform):
    """Retain actual compiler inputs before the export/admission guards run.

    This is raw evidence only. In particular, a retained input outside the
    subsequently admitted export roots does not gain acceptance by being saved.
    """
    derived, evidence = Path(derived), Path(evidence)
    root = project_root(derived, lock_path)
    require(configuration in {'Debug-Anytype', 'Release-Anytype'}
            and platform in {'iphoneos', 'iphonesimulator'}, 'Unreviewed Clang retention variant')
    require(all(collection.get(key) == source[other] for key, other in
                [('source_sha', 'head_sha'), ('run_id', 'run_id'), ('run_attempt', 'run_attempt')]),
            'Actual Clang retention source/run identity differs')
    maps, includes = clang_arguments(collection['compiler_arguments'])
    destination = evidence / 'actual-clang-inputs'
    require(not os.path.lexists(destination), 'Refusing existing raw Clang input retention')
    destination.mkdir()
    records = []
    retained_bytes = 0
    receipt = {'schema': 'otzaria.actual-clang-compiler-input-retention/1',
               'status': 'RETAINING_NOT_QUALIFIED', 'source_sha': source['head_sha'],
               'run_id': source['run_id'], 'run_attempt': source['run_attempt'],
               'compiler_line_sha256': collection['compiler_line_sha256'],
               'build_started_at': collection['build_started_at'],
               'build_finished_at': collection['build_finished_at'],
               'configuration': configuration, 'platform': platform,
               'actual_module_maps': [], 'retained_files': records,
               'consumer_or_native_qualification': False}

    def retain(path, relative, owned_root=root):
        nonlocal retained_bytes
        raw = stable_bytes(unaliased(path, owned_root, False))
        require(len(raw) <= 8 * 1024 * 1024
                and retained_bytes + len(raw) <= MAX_RETENTION_BYTES,
                'Raw Clang input retention exceeds reviewed size bounds')
        write_new(destination / relative, raw)
        record = {'original_path': str(path), 'retained_path': relative, **identity(raw)}
        records.append(record)
        retained_bytes += len(raw)
        return record

    class RetainedPackage(Package):
        def export(self, name):
            nonlocal retained_bytes
            if name in self.records:
                return
            raw, _ = self.read(name)
            require(retained_bytes + len(raw) <= MAX_RETENTION_BYTES,
                    'Raw package declarations exceed remaining aggregate retention budget')
            # The original exporter still checks source Git bytes, per-file and
            # per-package limits. Admission of the aggregate happens before write.
            super().export(name)
            proof = self.records[name]
            records.append({'original_path': str(self.checkout / name),
                            'retained_path': (self.output / name).relative_to(destination).as_posix(),
                            'bytes': proof['bytes'], 'sha256': proof['sha256']})
            retained_bytes += proof['bytes']

    try:
        # Capture every observed map first, including an unadmitted local map,
        # so a later exporter/root refusal cannot lose its original bytes.
        for index, path in enumerate(maps):
            require(path.suffix == '.modulemap', 'Unexpected actual compiler map suffix')
            receipt['actual_module_maps'].append(retain(path, 'ModuleMaps/' + str(index) + '/' + path.name))
        lock = retain(Path(lock_path), 'Original-Package.resolved')
        workspace_file = derived / 'SourcePackages/workspace-state.json'
        workspace_record = retain(workspace_file, 'workspace-state.json')
        pins = {p['identity'].lower(): p['state']['revision'] for p in json.loads((destination / lock['retained_path']).read_bytes())['pins']}
        workspace = json.loads((destination / workspace_record['retained_path']).read_bytes())
        package_root = derived / 'SourcePackages/checkouts'
        selected = {p.relative_to(package_root).parts[0] for p in maps + includes if p.is_relative_to(package_root)}
        actual = {}
        for item in workspace['object']['dependencies']:
            if item['state'].get('name') in {'local', 'fileSystem'}:
                continue
            name, package_identity = item['subpath'], item['packageRef']['identity'].lower()
            relative_path(name)
            require('/' not in name and name not in actual
                    and pins.get(package_identity) == item['state'].get('checkoutState', {}).get('revision'),
                    'Original retained Clang package differs from its lock')
            actual[name] = (package_identity, pins[package_identity])
        require(selected and selected <= actual.keys(), 'Unpinned retained Clang package')
        receipt['packages'] = {}
        for name in sorted(selected):
            package_identity, revision = actual[name]
            package = RetainedPackage(package_identity, revision, package_root / name,
                                      destination / 'Packages' / name, derived)
            package.headers()
            receipt['packages'][name] = {'identity': package_identity, 'revision': revision,
                                        'original_tracked_declarations': package.records}
        # Preserve the explicit local preparation proof and all 35 reviewed
        # source declarations independently of the later local-root admission.
        retain(PIN_PATH, 'application-hanlin-clang-source.json', owned_root=Path(__file__).parent)
        retain(root / 'Tools/Hanlin/application-sdk50b.lock.json', 'Hanlin-source.json')
        retain(root / 'Tools/Hanlin/prepare_application_sdk.py', 'Hanlin-prepare_sdk.py')
        retain(root / 'Dependencies/Hanlin/.hanlin-sdk/installation.json', 'Hanlin-prepared-source.json')
        pin = json.loads(PIN_PATH.read_bytes())
        for name in sorted(pin['declarations']):
            retain(root / 'Dependencies/Hanlin' / name, 'Hanlin/' + name)
        # Conventional product include declarations can be generated. Keep
        # their exact bytes as well; target-only hmaps remain explicitly excluded
        # from the binary consumer by the unchanged original exporter predicates.
        product_include = derived / ('Build/Products/' + configuration + '-' + platform + '/include')
        receipt['product_include_exists'] = os.path.lexists(product_include)
        if receipt['product_include_exists']:
            unaliased(product_include, derived, True)
            for path in sorted(product_include.rglob('*')):
                require(not path.is_symlink(), 'Raw product include contains an alias')
                if path.is_file():
                    require(path.suffix.lower() in HEADER_SUFFIXES | {'.modulemap'},
                            'Unreviewed raw product include file')
                    retain(path, 'ProductInclude/' + path.relative_to(product_include).as_posix())
        require(sum(row['bytes'] for row in records) == retained_bytes <= MAX_RETENTION_BYTES,
                'Combined actual Clang input retention exceeds reviewed size bound')
        receipt['status'] = 'ACTUAL_CLANG_INPUT_BYTES_RETAINED_NOT_QUALIFIED'
    except BaseException as error:
        receipt['status'] = 'PARTIAL_RAW_CLANG_INPUT_RETENTION_NOT_QUALIFIED'
        receipt['error'] = {'type': type(error).__name__, 'message': str(error)}
        raise
    finally:
        write_new(destination / 'RETENTION.json', (json.dumps(receipt, indent=2, sort_keys=True) + '\n').encode())
    return receipt
