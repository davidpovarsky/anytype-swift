"""Post-merge original Rich12, outbox CAS7 and lifecycle5 on one committed graph.

Each package keeps its own private scratch. Original exact-case, source,
dependency, resource, public compile and physical closure gates remain.
"""
import collections
import fcntl
import hashlib
import json
import os
import re
import shutil
import stat
import sys
import time
import traceback
from pathlib import Path

import component_process_core as core
import owned_return

SOURCE = 'abcf24b403747a389e76bd86c957f9a19c33fc75'
MANIFEST_SHA = 'f8cd6e0283960638d462efddb80b3d81ae4d35d55b7a898daecebb9b0c6f8480'
AGENT = 'agent-1f52697d54344dd9aa6a7ca42e490a25'
CONVERSATION = 'conv-56df3cb99b3b4f8796b9573fc70be6d5'
RUN = 'chat-fafc875ed06e4e86bd312d2cf876d73d'
GIB = 1024 ** 3
SUITES = [
    ('PinkhaAnyHost', 'AnyManagedRichReadTests', 8,
     'Tests/PinkhaAnyHostTests/AnyManagedRichReadTests.swift',
     'e5bb1fd21ccad6ccc8117afdeefedfdeabe1c18b21f45611e3f9f6b7e5601d01'),
    ('PinkhaAnyHost', 'AnyStructuralRichReadTests', 1,
     'Tests/PinkhaAnyHostTests/AnyStructuralRichReadTests.swift',
     'd8840d064a476346b4a7907f71505de65d1c14b93dc8b0a830cada1d8bfcd870'),
    ('UnifiedDocumentsSDK', 'NativeRichReadAdmissionTests', 3,
     'Tests/UnifiedDocumentsSDKTests/NativeRichReadAdmissionTests.swift',
     '9b8c56cf6dc2e9768a158af81b52171a52a37f53b2ebc5ac836bc4511dd07647'),
    ('UnifiedDocumentsSDK', 'ManagedDocumentsOfflineQueueTests', 7,
     'Tests/UnifiedDocumentsSDKTests/ManagedDocumentsOfflineQueueTests.swift',
     'e8a31a6469dcfc7a2924e33af49a880e111f5c00c80463af5c80665180d713b3'),
    ('UnifiedDocumentsSDK', 'ManagedDocumentLifecycleVersionTests', 4,
     'Tests/UnifiedDocumentsSDKTests/ManagedDocumentLifecycleVersionTests.swift',
     '7737536241598642566dc49d33a8a9bf4648b6cea5135843e475f6e5de105be2'),
    ('UnifiedDocumentsSDK', 'UnifiedDocumentsSDKTests', 1,
     'Tests/UnifiedDocumentsSDKTests/UnifiedDocumentsSDKTests.swift',
     '26a49fd5dd1b52e40582186056cec1ce763069024416ab80916ba9397bc9c960'),
]
SELECTED_METHODS = {'AnyStructuralRichReadTests': ['testTypedReadComparisonRejectsStyleOnlyDriftWithTheSameNativeWindow'], 'ManagedDocumentsOfflineQueueTests': ['testCapturedQueueRejectsCanonicalEquivalentButByteDifferentVersionWithoutDispatch', 'testCapturedQueueExactOpaqueVersionKeepsOriginalPreconditionAndDispatchesOnce', 'testOriginalProtectedJournalRetainsExactAttemptAndReceiptAcrossColdOpen', 'testCapturedOfflineEditReacquiresCurrentSessionOnlyBeforeItsFirstDispatch', 'testMatchingTextNeverAcknowledgesOrReplaysAnUncertainLegacyWrite', 'testSignedReconciliationUsesOriginalCASAfterRestartAndDoesNotOverwriteLaterText', 'testConflictKeepsOriginalRawSnapshotForExplicitHostRebase'], 'UnifiedDocumentsSDKTests': ['testMetadataCASAndNativeTrashRestorePreserveLogicalID']}
COMPILE_FIXTURE = 'Tests/UnifiedDocumentsSDKPublicAPITests/RichReadOnlyCompileFixture.swift'
COMPILE_SHA = 'efa1d2022896dfce257e60393b327057a4e778bd7d08c39d1182fee4e7445b51'


def file_record(path, dependency=False):
    st = path.lstat()
    assert stat.S_ISREG(st.st_mode) and not path.is_symlink(), str(path)
    permissions = stat.S_IMODE(st.st_mode)
    allowed = (0o444, 0o555, 0o644, 0o755) if dependency else (0o644, 0o755)
    assert permissions in allowed, ('unexpected source mode', str(path))
    raw = path.read_bytes()
    record = {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'mode': '100755' if stat.S_IMODE(st.st_mode) & 0o111 else '100644',
            'blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}
    if dependency:
        record['physical_permissions'] = permissions
    return record


def source_check(root, manifest):
    expected = {x['path']: {k: x[k] for k in ('bytes', 'sha256', 'mode', 'blob')}
                for x in manifest['files']}
    actual = {}
    for p in sorted((root / 'source').rglob('*')):
        if p.is_symlink() or p.is_file():
            actual[str(p.relative_to(root / 'source'))] = file_record(p)
    assert actual == expected, 'full committed source bytes/mode/blob inventory changed'
    return {'source': SOURCE, 'files': len(actual),
            'inventory_sha256': hashlib.sha256(json.dumps(actual, sort_keys=True).encode()).hexdigest()}


def dependency_check(root, scratch, active_package):
    pins = json.loads((root / 'source/Modules/PinkhaAnyHost/Package.resolved').read_text())['pins']
    sdk_pins = json.loads((root / 'source/Modules/UnifiedDocumentsSDK/Package.resolved').read_text())['pins']
    assert pins == sdk_pins, 'original Host and SDK pins must agree'
    required = {x['identity']: x for x in pins}
    assert set(required) == {'torahinspectorkit', 'swift-crypto', 'swift-asn1'}
    assert required['torahinspectorkit']['state']['revision'] == 'fc4b0aca347e6ad9f9172231b3f06d0fba184fea'
    assert required['swift-crypto']['state']['version'] == '3.12.3'
    assert required['swift-asn1']['state']['version'] == '1.7.6'
    state = json.loads((scratch / 'workspace-state.json').read_text())
    deps = state['object']['dependencies']
    records = {}
    local_names = {'pinkhaanyengine': 'PinkhaAnyEngine', 'pinkhaanyintegration': 'PinkhaAnyIntegration',
                   'pinkhakit': 'PinkhaKit'}
    assert active_package in ('PinkhaAnyHost', 'UnifiedDocumentsSDK')
    if active_package == 'UnifiedDocumentsSDK':
        local_names['pinkhaanyhost'] = 'PinkhaAnyHost'
    local_seen = set()
    for dep in deps:
        ref = dep['packageRef']
        identity = ref['identity']
        if ref['kind'] == 'fileSystem':
            assert identity in local_names and identity not in local_seen, ('unexpected local dependency', identity)
            local = root / 'source/Modules' / local_names[identity]
            assert ref['location'] == str(local) and ref['name'] == local_names[identity]
            assert dep['state'] == {'name': 'fileSystem', 'path': str(local)}
            assert dep['basedOn'] is None and dep['subpath'] == identity and local.resolve(strict=True) == local
            local_seen.add(identity)
            continue
        assert identity in required and identity not in records, ('unexpected external dependency', identity)
        assert ref['kind'] == 'remoteSourceControl' and ref['location'] == required[identity]['location']
        assert dep['basedOn'] is None and dep['state']['name'] == 'sourceControlCheckout'
        p = scratch / 'checkouts' / dep['subpath']
        pin = required[identity]
        assert core.query(['/usr/bin/git', '-C', str(p), 'rev-parse', 'HEAD']) == pin['state']['revision']
        assert not core.query(['/usr/bin/git', '-C', str(p), 'status', '--porcelain', '--untracked-files=all'])
        # SwiftPM's original local clone shares its own private bare object store.
        # Bind that exact path and origin; foreign or chained alternates are refused.
        repositories = {'swift-crypto': 'swift-crypto-7e0614ea',
                        'swift-asn1': 'swift-asn1-7065ad2c',
                        'torahinspectorkit': 'TorahInspectorKit-776a6c0e'}
        bare = scratch / 'repositories' / repositories[identity]
        objects = bare / 'objects'
        alternate = p / '.git/objects/info/alternates'
        assert alternate.is_file() and not alternate.is_symlink()
        alternate_raw = alternate.read_bytes()
        assert alternate_raw == (str(objects) + '\n').encode()
        assert objects.is_dir() and objects.resolve(strict=True) == objects
        assert not (objects / 'info/alternates').exists(), 'chained object store not part of this scope'
        assert core.query(['/usr/bin/git', '--git-dir', str(bare), 'rev-parse', '--is-bare-repository']) == 'true'
        assert core.query(['/usr/bin/git', '--git-dir', str(bare), 'config', '--get', 'remote.origin.url']) == pin['location']
        assert core.query(['/usr/bin/git', '--git-dir', str(bare), 'cat-file', '-t', pin['state']['revision']]) == 'commit'
        tracked = core.query(['/usr/bin/git', '-C', str(p), 'ls-tree', '-rz', 'HEAD']).split('\0')
        rows = {}
        for entry in tracked:
            if not entry:
                continue
            header, rel = entry.split('\t', 1)
            git_mode, git_type, git_blob = header.split()
            assert git_type == 'blob', 'unbound submodule in dependency'
            q = p / rel
            if q.is_symlink():
                target = os.readlink(q)
                body = os.fsencode(target)
                assert git_mode == '120000'
                assert hashlib.sha1(b'blob ' + str(len(body)).encode() + b'\0' + body).hexdigest() == git_blob
                rows[rel] = {'symlink': target, 'blob': git_blob}
            else:
                rows[rel] = file_record(q, dependency=True)
                assert rows[rel]['mode'] == git_mode and rows[rel]['blob'] == git_blob, 'dependency bytes/mode differ from pinned tree'
        records[identity] = {'revision': pin['state']['revision'], 'location': pin['location'],
                             'state': dep['state'], 'files': rows,
                             'private_object_store': {'path': str(objects), 'origin': pin['location'],
                                                      'alternate_sha256': hashlib.sha256(alternate_raw).hexdigest()}}
    assert local_seen == set(local_names), 'all original local path dependencies required'
    assert set(records) == set(required), 'all three original remote dependencies required'
    return records


def parse_tests(stdout, stderr, suite, expected):
    text = stdout.decode('utf-8', 'strict')
    # XCTest itself writes one line per event. Separate stderr from the start;
    # no warning normalization, ignored failures, rewritten methods or selectors.
    event = re.compile(r"^Test Case '-\[(?:[A-Za-z_][\w]*\.)?(\w+) (test\w+)\]' (started|passed|failed|skipped)(?:[. ]|$)", re.M)
    found = event.findall(text)
    started = [s + '.' + m for s, m, result in found if result == 'started']
    passed = [s + '.' + m for s, m, result in found if result == 'passed']
    failed = [s + '.' + m for s, m, result in found if result == 'failed']
    skipped = [s + '.' + m for s, m, result in found if result == 'skipped']
    summaries = [(int(a), int(b)) for a, b in re.findall(r'Executed (\d+) tests?, with (\d+) failures?', text)]
    wanted = [suite + '.' + name for name in expected]
    complete = collections.Counter(started) == collections.Counter(wanted)
    terminal = collections.Counter(passed + failed + skipped) == collections.Counter(wanted)
    error_lines = [x for x in (text + '\n' + stderr.decode('utf-8', 'strict')).splitlines()
                   if re.search(r'(?:^|:) error:|Test Case .* (?:failed|skipped)|error: Exited', x)]
    return {'expected': wanted, 'started': started, 'passed': passed, 'failed': failed,
            'skipped': skipped, 'summaries': summaries, 'error_lines': error_lines,
            'enumeration_complete': complete, 'terminal_complete': terminal,
            'test_pass': bool(complete and terminal and not failed and not skipped and not error_lines
                              and collections.Counter(passed) == collections.Counter(wanted)
                              and summaries and all(x == (len(wanted), 0) for x in summaries))}


def tree_record(path):
    result = {}
    for p in sorted(path.rglob('*')):
        rel = str(p.relative_to(path))
        st = p.lstat()
        if p.is_symlink():
            result[rel] = {'symlink': os.readlink(p), 'mode': stat.S_IMODE(st.st_mode)}
        elif p.is_file():
            result[rel] = {'bytes': st.st_size, 'sha256': core.digest(p), 'mode': stat.S_IMODE(st.st_mode)}
        else:
            result[rel] = {'directory': True, 'mode': stat.S_IMODE(st.st_mode)}
    return result


def main():
    config_path = Path(sys.argv[1]).resolve()
    config = json.loads(config_path.read_bytes())
    assert config['source'] == SOURCE and config['phase'] == 'rich-readonly-postmerge24'
    assert config['own_peak_ram_bytes'] <= 3 * GIB and config['own_new_bytes'] <= 4 * GIB
    assert config['work_seconds'] <= 1200 and config['work_seconds'] > 0
    assert config['disk_reserve_bytes'] >= 1.5 * GIB and config['ram_reserve_bytes'] >= 1.5 * GIB
    assert config['peer_new_bytes'] == sum(x['new_bytes'] for x in config['peer_forecasts'])
    assert config['peer_ram_bytes'] == sum(x['ram_bytes'] for x in config['peer_forecasts'])
    assert config['authorization'] and config['coordination'] and time.time() < config['start_by_epoch']
    assert core.query(['/bin/hostname']) == config['hostname']
    root = Path(config['root']).resolve()
    assert os.getuid() == 501 and sys.platform == 'darwin'
    assert root.parent == Path('/Users/m1/builds')
    assert root.name == 'pinkha-noam-v5-ud-postmerge24-abcf-56df3cb9'
    assert root.is_dir() and (root / '.storage-pin').is_file()
    assert core.digest(root / 'SOURCE-MANIFEST.json') == MANIFEST_SHA
    manifest = json.loads((root / 'SOURCE-MANIFEST.json').read_bytes())
    assert manifest['source'] == SOURCE
    out = root / 'evidence' / config['attempt']
    out.mkdir(parents=True, mode=0o700, exist_ok=False)
    receipt = {'source': SOURCE, 'phase': config['phase'], 'started_at': core.utc(),
               'controller_pid': os.getpid(), 'controller_sha256': core.digest(__file__),
               'core_sha256': core.digest(core.__file__), 'owned_return_sha256': core.digest(owned_return.__file__),
               'config': config, 'config_sha256': core.digest(config_path), 'steps': [], 'suites': [],
               'peak_rss_bytes': 0, 'peak_allocated_bytes': 0, 'peak_logical_bytes': 0,
               'component_pass': False, 'entered': False,
               'boundary': 'Original Rich12 plus focused captured-outbox CAS7, lifecycle4 and original metadata control plus public API compile on the current merged graph. No HTTP/native engine/storage/UI/Notebook host/synchronization/full app/device/TestFlight acceptance.'}
    lock = None
    runtime = None
    dep_baselines = {}
    active_package = None
    before = None
    errors = []
    lease = None
    lease_path = None
    plan = None
    try:
        before = source_check(root, manifest)
        receipt['source_before'] = before
        expected = {}
        for package, suite, count, fixture, fixture_sha in SUITES:
            source = root / 'source/Modules' / package / fixture
            assert core.digest(source) == fixture_sha
            names = re.findall(r'\bfunc (test\w+)\(', source.read_text())
            assert len(names) == len(set(names))
            if suite in SELECTED_METHODS:
                selected = SELECTED_METHODS[suite]
                assert all(name in names for name in selected)
                assert len(selected) == len(set(selected)) == count
                expected[suite] = selected
            else:
                assert len(names) == count
                expected[suite] = names
        assert core.digest(root / 'source/Modules/UnifiedDocumentsSDK' / COMPILE_FIXTURE) == COMPILE_SHA
        plan = json.loads(core.query(['/Users/m1/.local/bin/mac-storage', 'plan', '--workspace', str(root),
                                      '--project', 'Unified Documents SDK', '--profile', 'rich-readonly-postmerge24-' + config['attempt']]))
        core.atomic(out / 'storage-plan.json', plan)
        state = Path('/Users/m1/.local/state/mac-storage')
        lock = (state / 'locks' / plan['workspace_lock_key']).open('a')
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        lease_path = state / 'leases' / (plan['job_key'] + '.json')
        assert not lease_path.exists(), 'this original plan scope must be new'
        before = source_check(root, manifest)
        host = core.capacity()
        baseline = core.allocated(root)
        receipt.update(admission=host, baseline_usage=baseline)
        assert host['pressure_level'] == 1
        assert host['disk_free_bytes'] >= config['disk_reserve_bytes'] + config['peer_new_bytes'] + config['own_new_bytes']
        assert host['memory_available_estimate_bytes'] >= config['ram_reserve_bytes'] + config['peer_ram_bytes'] + config['own_peak_ram_bytes']
        census = core.processes()
        core.atomic(out / 'entry-process-census.json', census)
        assert not any(str(root) in row['command'] and row['pid'] != os.getpid()
                       and 'run_component24.py' not in row['command'] for row in census.values()), 'workspace already has a live user'
        cache = root / 'private-cache'
        for name in ['scratch', 'downloads', 'configuration', 'security', 'clang-modules', 'swift-modules', 'tmp']:
            (cache / name).mkdir(parents=True, mode=0o700, exist_ok=True)
        scratch = cache / 'scratch'
        env = dict(os.environ)
        for key in list(env):
            if key.startswith(('GIT_CONFIG_', 'PINKHA_')) or key in [
                'GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_OBJECT_DIRECTORY', 'GIT_ALTERNATE_OBJECT_DIRECTORIES',
                'GIT_CONFIG', 'GIT_COMMON_DIR', 'GIT_NAMESPACE', 'GIT_REPLACE_REF_BASE', 'SWIFTPM_MIRROR_CONFIG',
                'SWIFTPM_CUSTOM_BIN_DIR', 'TOOLCHAINS', 'SDKROOT', 'SWIFTCI_USE_LOCAL_DEPS']:
                env.pop(key, None)
        env.update(GIT_CONFIG_SYSTEM='/dev/null', GIT_CONFIG_GLOBAL='/dev/null', GIT_TERMINAL_PROMPT='0',
                   GIT_ALLOW_PROTOCOL='https:file', GIT_NO_LAZY_FETCH='1', GIT_NO_REPLACE_OBJECTS='1',
                   GIT_OPTIONAL_LOCKS='0', CLANG_MODULE_CACHE_PATH=str(cache / 'clang-modules'),
                   SWIFTPM_MODULECACHE_OVERRIDE=str(cache / 'swift-modules'), TMPDIR=str(cache / 'tmp'),
                   TERM='dumb', NO_COLOR='1', CLICOLOR='0')
        lease = {**plan, 'state': 'running', 'pid': os.getpid(), 'started': core.utc(), 'agent_id': AGENT,
                 'conversation_id': CONVERSATION, 'run': RUN, 'estimate_incremental_bytes': config['own_new_bytes'],
                 'estimate_incremental_memory_bytes': config['own_peak_ram_bytes'], 'ephemeral': False,
                 'derived': str(scratch), 'packages': str(cache / 'downloads')}
        with lease_path.open('x') as f:
            json.dump(lease, f)
        receipt['lease_path'] = str(lease_path)
        receipt['entered'] = True
        runtime = {'phase': config['phase'], 'work': root, 'out': out, 'receipt': receipt, 'config': config,
                   'children': [], 'identities': {}, 'lease': lease, 'lease_path': lease_path, 'environment': env,
                   'work_deadline': time.monotonic() + config['work_seconds'],
                   'disk_ceiling_bytes': max(baseline['allocated_bytes'], baseline['logical_bytes']) + config['own_new_bytes']}
        core.RUNTIME = runtime
        owned_return.install(core)
        core.atomic(out / 'ADMISSION.json', receipt)
        for label, cmd in [('swift-version', ['/usr/bin/xcrun', 'swift', '--version']),
                           ('xcode-version', ['/usr/bin/xcodebuild', '-version'])]:
            assert core.execute(cmd, label, out / (label + '.log'), 30, runtime) == 0
            actual = (out / (label + '.log')).read_text().strip()
            assert actual == config['toolchain'][label], 'original toolchain changed: ' + label
        for package, suite, count, fixture, fixture_sha in SUITES:
            base = root / 'source/Modules' / package
            scratch = cache / 'scratch' / package
            args = ['--package-path', str(base), '--scratch-path', str(scratch), '--cache-path', str(cache / 'downloads'),
                    '--config-path', str(cache / 'configuration'), '--security-path', str(cache / 'security')]
            resolve = ['/usr/bin/xcrun', 'swift', 'package', *args, 'resolve', '--force-resolved-versions']
            # Both Host selectors share the same original already-resolved
            # package. Resolve each package once; never rerun an accepted test.
            if active_package != package:
                assert core.execute(resolve, package + '-resolve', out / (package + '-resolve.log'), 240, runtime) == 0
                active_package = package
                state_raw = (scratch / 'workspace-state.json').read_bytes()
                with (out / (package + '-workspace-state.before.json')).open('xb') as handle:
                    handle.write(state_raw)
            dep = dependency_check(root, scratch, active_package)
            if package not in dep_baselines:
                dep_baselines[package] = dep
                core.atomic(out / (package + '-dependency-before.json'), dep)
                core.atomic(out / 'dependency-before.json', dep_baselines)
            else:
                assert dep == dep_baselines[package], 'active package dependency sources changed'
            assert source_check(root, manifest) == before
            selector = suite
            if suite in SELECTED_METHODS:
                assert SELECTED_METHODS[suite]
                selector = '|'.join(suite + '/' + name for name in SELECTED_METHODS[suite])
            command = ['/usr/bin/xcrun', 'swift', 'test', '--build-system', 'native', *args,
                       '--disable-automatic-resolution', '--jobs', '1', '--filter', selector]
            code = core.execute(command, suite, out / (suite + '.log'), config['work_seconds'], runtime)
            stdout = (out / (suite + '.log')).read_bytes()
            stderr = (out / (suite + '.stderr.log')).read_bytes()
            tests = parse_tests(stdout, stderr, suite, expected[suite])
            tests.update(suite=suite, source_sha256=fixture_sha, command=command, exit_code=code,
                         build_pass=b'Build complete!' in stdout or b'Build complete!' in stderr)
            receipt['suites'].append(tests)
            if code != 0 or not tests['test_pass'] or not tests['build_pass']:
                raise AssertionError('original ' + suite + ' compile/test acceptance failed')
            bundles = [p for p in scratch.rglob(package + 'PackageTests.xctest') if p.is_dir() and not p.is_symlink()]
            assert len(bundles) == 1, 'one original actual XCTest bundle required'
            bundle = bundles[0]
            records = tree_record(bundle)
            reserve = sum(x.get('bytes', 0) + 4096 for x in records.values()) + 16 * 1024**2
            usage = core.allocated(root)
            assert max(usage['allocated_bytes'], usage['logical_bytes']) + reserve <= runtime['disk_ceiling_bytes']
            assert shutil.disk_usage(root).free >= config['disk_reserve_bytes'] + config['peer_new_bytes'] + reserve
            sealed = out / (package + 'PackageTests.xctest')
            if not sealed.exists():
                shutil.copytree(bundle, sealed, symlinks=True)
                core.atomic(out / (package + '-binary-manifest.json'), records)
            # The second Host selector must retain the exact same built bundle.
            assert tree_record(sealed) == records == tree_record(bundle)
            tests['binary'] = {'original': str(bundle), 'sealed': str(sealed),
                               'manifest_sha256': core.digest(out / (package + '-binary-manifest.json'))}
            if package == 'UnifiedDocumentsSDK':
                objects = [p for p in scratch.rglob('RichReadOnlyCompileFixture.swift.o') if p.is_file()]
                filelists = [p for p in scratch.rglob('sources')
                             if p.is_file() and p.parent.name == 'UnifiedDocumentsSDKPublicAPITests.build']
                assert len(objects) == len(filelists) == 1
                assert str(base / COMPILE_FIXTURE) in filelists[0].read_text().splitlines()
                assert objects[0].stat().st_size > 0
                receipt['public_api_compile'] = {'source': str(base / COMPILE_FIXTURE), 'source_sha256': COMPILE_SHA,
                    'object': str(objects[0]), 'object_sha256': core.digest(objects[0]),
                    'filelist': str(filelists[0]), 'filelist_sha256': core.digest(filelists[0])}
        receipt['acceptance_complete'] = True
    except BaseException as exc:
        receipt['error'] = {'type': type(exc).__name__, 'message': str(exc), 'traceback': traceback.format_exc()}
    finally:
        def attempt(label, fn):
            try:
                return fn()
            except BaseException as exc:
                errors.append(label + ': ' + repr(exc))
                return None
        if runtime is not None:
            receipt['final_owned_closure'] = [attempt('return ' + str(c.pid), lambda c=c: core.stop_owned(c))
                                              for c in runtime['children']]
            receipt['owned_identities'] = runtime['identities']
            receipt['physical_return'] = all(x and x.get('verified') for x in receipt['final_owned_closure'])
        else:
            receipt['physical_return'] = True
        if before is not None:
            receipt['source_after'] = attempt('source after', lambda: source_check(root, manifest))
            receipt['source_unchanged'] = receipt['source_after'] == before
        if dep_baselines:
            dep_after = {}
            for package in dep_baselines:
                package_scratch = root / 'private-cache/scratch' / package
                current = attempt('dependency after ' + package,
                    lambda package=package, package_scratch=package_scratch:
                        dependency_check(root, package_scratch, package))
                dep_after[package] = current
                if current is not None:
                    attempt('dependency receipt ' + package,
                        lambda package=package, current=current:
                            core.atomic(out / (package + '-dependency-after.json'), current))
            receipt['dependency_unchanged'] = dep_after == dep_baselines
            attempt('dependency receipt', lambda: core.atomic(out / 'dependency-after.json', dep_after))
        receipt['final_usage'] = attempt('usage after', lambda: core.allocated(root))
        receipt['capacity_after'] = attempt('capacity after', core.capacity)
        receipt['control_unchanged'] = attempt('control readback', lambda: (
            core.digest(__file__) == receipt['controller_sha256']
            and core.digest(config_path) == receipt['config_sha256']
            and core.digest(core.__file__) == receipt['core_sha256']
            and core.digest(owned_return.__file__) == receipt['owned_return_sha256']))
        if runtime is not None and receipt['final_usage']:
            receipt['disk_within_cap'] = max(receipt['final_usage']['allocated_bytes'], receipt['final_usage']['logical_bytes']) <= runtime['disk_ceiling_bytes']
        if lease is not None:
            lease.update(state='finished' if receipt['physical_return'] and not errors else 'closure_pending',
                         finished=core.utc(), physical_return=receipt['physical_return'])
            attempt('lease final', lambda: core.atomic(lease_path, lease))
            if lease_path.exists():
                receipt['lease_sha256'] = attempt('lease readback', lambda: core.digest(lease_path))
        if lock is not None:
            attempt('unlock', lock.close)
        receipt['finalizer_errors'] = errors
        receipt['component_pass'] = bool(receipt.get('acceptance_complete') and not receipt.get('error')
            and not errors and receipt.get('source_unchanged') and receipt.get('dependency_unchanged')
            and receipt['physical_return'] and receipt.get('disk_within_cap') and receipt['control_unchanged']
            and receipt.get('public_api_compile') and len(receipt['suites']) == 6)
        receipt['finished_at'] = core.utc()
        core.atomic(out / 'RESULT.json', receipt)
        print(json.dumps({'component_pass': receipt['component_pass'], 'entered': receipt['entered'],
                          'physical_return': receipt['physical_return'], 'error': receipt.get('error'),
                          'result': str(out / 'RESULT.json')}), flush=True)
    return 0 if receipt['component_pass'] else 1


if __name__ == '__main__':
    sys.exit(main())
