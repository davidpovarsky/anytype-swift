#!/usr/bin/env python3
"""SOURCE ONLY. Closed Kit96 adapter over the original R17 owner and R5 test argv.

Resolve, build and test require distinct root admissions. The one original
resolver stops for root review. No source intake, generator, native producer,
Simulator management, automatic retry or cleanup.
"""
from pathlib import Path
import argparse, collections, datetime, fcntl, hashlib, json, os, platform
import plistlib, pwd, re, signal, stat, subprocess, sys, time

ROOT = Path('/Users/m1/builds/pro02-original-renderer-20261201')
BASE = Path('/Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor')
SOURCE = '2985edb9b1a9fbea6077b1eea0bf6236c9331fa8'
SOURCE_TREE = 'c59456853621464e13d0c4559a3b970cd609e7ea'
NATIVE = '884f17a5450f3d2a384a9572fafb6a0f2a36ad61'
NATIVE_MANIFEST = '9b78060cf3e5ff4163716e17838fbd6af6d7e03840295f0c5c4016f129ab9e3f'
PROFILE = '8a4ccc44cecbe0feb25186421b3adcad6785b7ad7dc720a37b580bc5a026c8ba'
SELECTOR = 'verified-unified-managed-complete-v1'
PROJECT = 'PinkhaAnyOriginalEditorCompleteNative.xcodeproj'
MODULE = 'PinkhaAnyOriginalEditor'
HOST = MODULE + 'Probe'
TESTS = MODULE + 'Tests'
NATIVE_RELATIVE = 'Dependencies/ManagedCompleteMiddleware/Lib.xcframework/ios-arm64-simulator/Lib.framework/Lib'
GENERATOR_SHA = '5f63cca967e4a3362b2332b5013a1e0eafc270c61611b60569b027f320425cb4'
RETAINED_LOCK_SHA = '12a373f4654336df9a6d7f04535551db60b67f63273750e114fbaab2e12e9bb1'
KIT_IDENTITY = 'torahinspectorkit'
KIT_REVISION = '96c94e6d730516982fc51bbdaaf78a0a2ce46963'
DECLARED_LOCK_SHA = 'a4637ba6ccb50ef99672be68a286f601a3a82bbc84378617d5818f92d1851874'
TEST_SOURCES = (
    'AnytypeTests/ManagedOriginalEditor/ManagedAnyCompleteNativeEditorTests.swift',
    'AnytypeTests/ManagedOriginalEditor/ManagedAnyCompleteEditorTests.swift',
    'AnytypeTests/ManagedOriginalEditor/ManagedAnyCompleteVectorCorpus.swift',
)
SELECTION = (
    TESTS + '/ManagedAnyCompleteNativeEditorTests/testActualOriginalCompleteBodyIMEAndProtectedOwnerReopen',
    TESTS + '/ManagedAnyCompleteEditorTests/testRejectedCleanupPreservesCompleteOperationAdmission',
)
FALSE_FLAGS = ('runtimeQualified', 'keyboardActivated', 'torahQuoteRuntimeQualified',
               'torahQuoteActivated', 'completeWindowRuntimeQualified', 'completeWindowActivated')
ENGINE_SHA256 = '4fcb5c31dbf5a1493641d36b8649dc4c631671a4075df84f804952761fdbda2d'
EXPECTATIONS_SHA256 = '72a55937df335ef45457f1327e157190cc86459bc60aa0b4528b109408ac12d4'
MAX_INPUT = 8 * 1024 * 1024
MAX_LOG = 64 * 1024 * 1024
WHOLE_SECONDS = {'resolve': 900, 'build': 2250, 'test': 1325}
WORK_SECONDS = {'resolve': 300, 'build': 1800, 'test': 900}
PHASE_NAMES = {'resolve': 'original-complete-kit96-resolve-r1',
               'build': 'original-complete-kit96-build-r1',
               'test': 'original-complete-kit96-tests-r1'}
PRODUCT_NAMES = (
    'Debug-iphonesimulator/PinkhaAnyOriginalEditorProbe.app/Info.plist',
    'Debug-iphonesimulator/PinkhaAnyOriginalEditorProbe.app/PinkhaAnyOriginalEditorProbe.debug.dylib',
    'Debug-iphonesimulator/PinkhaAnyOriginalEditorProbe.app/__preview.dylib',
    'PinkhaAnyOriginalEditor_iphonesimulator27.0-arm64.xctestrun',
    'Debug-iphonesimulator/PinkhaAnyOriginalEditor.framework/PinkhaAnyOriginalEditor',
    'Debug-iphonesimulator/PinkhaAnyOriginalEditorProbe.app/PinkhaAnyOriginalEditorProbe',
    'Debug-iphonesimulator/PinkhaAnyOriginalEditorProbe.app/PlugIns/PinkhaAnyOriginalEditorTests.xctest/PinkhaAnyOriginalEditorTests',
)


def require(value, message):
    if not value:
        raise RuntimeError(message)


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def pinned(row, maximum=MAX_INPUT):
    require(isinstance(row, dict) and set(row) == {'path', 'bytes', 'sha256'}, 'pinned-role-required')
    p = Path(row['path'])
    require(p.is_absolute() and p.resolve() == p, 'canonical-pinned-path-required')
    before = p.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_uid == 501 and before.st_nlink == 1 and
            not stat.S_IMODE(before.st_mode) & 0o022 and
            0 < before.st_size == row['bytes'] <= maximum and
            re.fullmatch('[0-9a-f]{64}', str(row['sha256'])), 'pinned-owner-type-size-mode')
    fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        opened = os.fstat(fd)
        require((opened.st_dev, opened.st_ino, opened.st_size, opened.st_mtime_ns, opened.st_ctime_ns) ==
                (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns),
                'pinned-open-race')
        with os.fdopen(fd, 'rb', closefd=False) as stream:
            body = stream.read(maximum + 1)
        after = os.fstat(fd)
    finally:
        os.close(fd)
    current = p.lstat()
    require(len(body) == before.st_size and hashlib.sha256(body).hexdigest() == row['sha256'] and
            (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns) ==
            (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns) ==
            (current.st_dev, current.st_ino, current.st_size, current.st_mtime_ns, current.st_ctime_ns),
            'pinned-body-or-identity-changed')
    return body


def local_pin(path):
    body = path.read_bytes()
    return {'path': str(path), 'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest()}


def write_once(path, value):
    body = (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()
    require(len(body) <= MAX_INPUT, 'bounded-receipt-required')
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as stream:
        stream.write(body); stream.flush(); os.fsync(stream.fileno())
    return {'path': str(path), 'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest()}


def load_engine(input_root, evidence, native_sha, deadline):
    # Original engine definitions only, hash-loaded without pyc or invoking main.
    path = input_root / 'run_original_framework_r16.py'
    source = pinned({'path': str(path), 'bytes': path.stat().st_size, 'sha256': ENGINE_SHA256})
    ns = {'__name__': 'pro02_original_r17_complete_adapter', '__file__': str(path)}
    exec(compile(source, str(path), 'exec'), ns)
    class Module:
        def __getattr__(self, name):
            return ns[name]
        def __setattr__(self, name, value):
            ns[name] = value
    r = Module()
    # ROOT is deliberately unchanged: original command(cwd=ROOT) captures it.
    require(r.ROOT == ROOT and r.BASE == BASE, 'original-owner-root-changed')
    r.INPUT, r.EVIDENCE, r.SOURCE, r.NATIVE = input_root, evidence, SOURCE, native_sha
    r.PROJECT_DIRECTORY, r.NATIVE_LIBRARY_RELATIVE_PATH = PROJECT, NATIVE_RELATIVE
    r.ACTIVE_DEADLINE = deadline
    r.ENV['PINKHA_ANY_NATIVE_ARTIFACT'] = SELECTOR
    r.ENV['PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE'] = '1'
    r.ENV['GIT_NO_LAZY_FETCH'] = '1'
    return r


def read_admission(args):
    require(platform.system() == 'Darwin' and os.getuid() == os.geteuid() == 501 and
            pwd.getpwuid(501).pw_name == 'm1', 'normal-original-m1-only')
    p = Path(args.admission)
    input_root = BASE / (PHASE_NAMES[args.phase] + '-input')
    require(p.parent == input_root and p.name == 'admission.json' and p.resolve() == p and
            input_root.is_dir() and input_root.stat().st_uid == 501 and
            not stat.S_IMODE(input_root.stat().st_mode) & 0o077, 'fresh-private-input-required')
    raw = pinned({'path': str(p), 'bytes': p.stat().st_size, 'sha256': args.admission_sha256})
    a = json.loads(raw)
    require(a['schema'] == 'pro02-original-complete-uikit-phase-admission/2' and
            a['state'] == 'ROOT_ADMITTED_SINGLE_' + args.phase.upper() and a['phase'] == args.phase and
            a['sourceCommit'] == SOURCE and a['sourceTree'] == SOURCE_TREE and
            a['workspace'] == str(ROOT) and a['project'] == PROJECT and
            a['runnerSHA256'] == local_pin(Path(__file__))['sha256'] and
            a['engineSHA256'] == ENGINE_SHA256 and a['expectationsSHA256'] == EXPECTATIONS_SHA256 and
            a['selectors'] == list(SELECTION) and
            a['nativeSourceCommit'] == NATIVE and a['nativeSourceManifestSHA256'] == NATIVE_MANIFEST and
            a['nativeProfileSHA256'] == PROFILE and a['nativeSelector'] == SELECTOR and
            a['requiredNativeDeclarations'] == {name: False for name in FALSE_FLAGS} and
            a['sourceWritesApproved'] is False and
            a['dependencyResolutionApproved'] is (args.phase == 'resolve') and
            a['nativeProducerApproved'] is False and a['retryApproved'] is False and
            a['directOriginalRouteApproved'] is True, 'source-template-is-not-phase-admission')
    for role in ('rootControlReview', 'rootNativeArtifactQualification', 'nativeProducerResult',
                 'sourceIntakeReceipt', 'ownerCoordinationReceipt', 'inventory', 'generatorReceipt'):
        pinned(a[role])
    require(a['rootNativeArtifactQualifiedForThisExactProfile'] is True and
            a['sourceIntakeQualifiedForThisExactSource'] is True,
            'root-actual-native-and-source-intake-required')
    require(a['nativeLibrary']['path'] == str(ROOT / NATIVE_RELATIVE), 'one-original-lib-path-required')
    require(type(a['nativeLibrary']['bytes']) is int and 0 < a['nativeLibrary']['bytes'] <= 1024 * 1024 * 1024 and
            re.fullmatch('[0-9a-f]{64}', str(a['nativeLibrary']['sha256'])), 'actual-lib-pin-required')
    require(isinstance(a['nativeArtifactFiles'], list) and 1 <= len(a['nativeArtifactFiles']) <= 10000 and
            len({row['path'] for row in a['nativeArtifactFiles']}) == len(a['nativeArtifactFiles']) and
            any(all(row.get(k) == a['nativeLibrary'][k] for k in ('path', 'bytes', 'sha256'))
                for row in a['nativeArtifactFiles']), 'actual-full-native-artifact-inventory-required')
    seed = a['retainedResolvedSeed']
    require(seed['path'] == str(input_root / 'retained-original-12a.Package.resolved') and
            seed['bytes'] == 20821 and seed['sha256'] == RETAINED_LOCK_SHA,
            'exact-retained-original-resolver-seed-required')
    pinned(seed)
    if args.phase != 'resolve':
        pinned(a['rootResolverQualification']); pinned(a['resolverResult'])
        require(a['rootResolvedGraphQualifiedForThisExactSource'] is True,
                'separate-root-resolver-review-required')
        require(a['effectiveResolved']['path'] == str(ROOT / PROJECT /
                'project.xcworkspace/xcshareddata/swiftpm/Package.resolved'),
                'one-original-effective-resolved-path')
        pinned(a['effectiveResolved'])
    else:
        require(a['rootResolverQualification'] is None and a['resolverResult'] is None and
                a['effectiveResolved'] is None and
                a['rootResolvedGraphQualifiedForThisExactSource'] is False,
                'resolver-cannot-predeclare-success')
    reservation = a['reservation']
    now = datetime.datetime.now(datetime.timezone.utc)
    dates = [datetime.datetime.fromisoformat(reservation[key]) for key in
             ('approvedUTC', 'latestStartUTC', 'deadlineUTC')]
    require(all(d.utcoffset() is not None for d in dates), 'explicit-admission-timezones-required')
    approved, latest, deadline = dates
    require(approved <= now < deadline and latest < deadline and
            (args.worker_request is not None or now <= latest) and
            0 < (latest - approved).total_seconds() <= 600 and
            125 < (deadline - now).total_seconds() <= WHOLE_SECONDS[args.phase] and
            reservation['systemMarginBytes'] == 4 * (1 << 30) and
            type(reservation['remainingPeerGrowthBytes']) is int and reservation['remainingPeerGrowthBytes'] >= 0 and
            type(reservation['incrementalDiskBytes']) is int and 0 < reservation['incrementalDiskBytes'] <= (1 if args.phase == 'resolve' else 6) * (1 << 30) and
            reservation['memoryForecastBytes'] == 2 * (1 << 30) and
            reservation['jobs'] == 1 and reservation['workTimeoutSeconds'] == WORK_SECONDS[args.phase] and
            reservation['drainReserveSeconds'] == 125 and reservation['automaticExpansion'] is False,
            'original-resource-or-time-bounds-refused')
    inventory = json.loads(pinned(a['inventory']))
    observed = datetime.datetime.fromisoformat(inventory['observedUTC'])
    require(observed.utcoffset() is not None and observed <= now and
            (args.worker_request is not None or (now - observed).total_seconds() <= 900),
            'fresh-current-inventory-required')
    if args.phase == 'test':
        pinned(a['rootBuildQualification']); pinned(a['buildResult'])
        require(a['rootBuildQualifiedForTheseExactProducts'] is True and
                a['a2uiRestoreApproved'] is False, 'separate-build-review-before-test-required')
    return a, inventory, input_root, deadline.timestamp()


def verify_source_scope(r, expectations):
    require(r.command(['git', 'rev-parse', 'HEAD']).strip() == SOURCE and
            r.command(['git', 'rev-parse', 'HEAD^{tree}']).strip() == SOURCE_TREE and
            r.command(['git', 'status', '--porcelain', '--untracked-files=no']) == '', 'exact-clean-kit96-source-required')
    roots = expectations['sourceRoots']
    require(r.command(['git', 'ls-files', '--others', '--exclude-standard', '--', *roots]) == '',
            'untracked-original-source-refused')
    # Full original scoped content, even if a sparse checkout or stat-cache could
    # otherwise hide an absent or altered source. Git blob identity includes size.
    for row in expectations['gitScopeEntries']:
        r.require_time(r.ACTIVE_DEADLINE)
        path = ROOT / row['path']
        s = path.lstat()
        require(s.st_uid == 501, 'source-file-owner')
        if row['gitMode'] == '120000':
            require(stat.S_ISLNK(s.st_mode), 'source-link-type')
            body = os.readlink(path).encode('utf-8')
            digest = hashlib.sha1(b'blob ' + str(len(body)).encode() + b'\0' + body).hexdigest()
        else:
            require(row['gitMode'] in ('100644', '100755') and stat.S_ISREG(s.st_mode) and
                    path.resolve() == path and bool(s.st_mode & 0o111) == (row['gitMode'] == '100755'),
                    'source-type-executable-bit-or-link-drift')
            h = hashlib.sha1(b'blob ' + str(s.st_size).encode() + b'\0')
            with path.open('rb') as stream:
                for chunk in iter(lambda: stream.read(1 << 20), b''):
                    r.require_time(r.ACTIVE_DEADLINE); h.update(chunk)
            digest = h.hexdigest()
        require(digest == row['gitObject'], 'original-git-body-changed:' + row['path'])
    return {'sourceCommit': SOURCE, 'sourceTree': SOURCE_TREE,
            'scopedGitEntriesVerified': len(expectations['gitScopeEntries']), 'trackedStatus': ''}


def read_resolved_graph(r, a, *, resolved):
    # This is an expected pin-set comparison, never a fabricated resolver output.
    # The retained 12a body is historical input; only the actual file is output.
    seed = json.loads(pinned(a['retainedResolvedSeed']))
    require(set(seed) <= {'pins', 'version', 'originHash'} and
            isinstance(seed['pins'], list) and len(seed['pins']) == 78,
            'original-78-pin-seed-required')
    original = {row['identity']: row for row in seed['pins']}
    require(len(original) == 78 and KIT_IDENTITY in original and
            original[KIT_IDENTITY]['kind'] == 'remoteSourceControl' and
            original[KIT_IDENTITY]['location'] ==
                'https://github.com/davidpovarsky/TorahInspectorKit.git',
            'original-kit-identity-required')
    path = ROOT / PROJECT / 'project.xcworkspace/xcshareddata/swiftpm/Package.resolved'
    s = path.lstat()
    require(stat.S_ISREG(s.st_mode) and s.st_uid == 501 and s.st_nlink == 1 and
            not stat.S_IMODE(s.st_mode) & 0o022 and 0 < s.st_size <= MAX_INPUT and
            path.resolve() == path, 'actual-resolved-file-scope')
    actual_pin = {'path': str(path), 'bytes': s.st_size, 'sha256': r.sha(path)}
    raw = pinned(actual_pin)
    current = json.loads(raw)
    require(set(current) == set(seed) and isinstance(current['pins'], list) and
            len(current['pins']) == 78, 'unexpected-resolver-metadata-or-pin-count')
    actual = {row['identity']: row for row in current['pins']}
    require(len(actual) == 78 and set(actual) == set(original), 'resolver-identity-set-changed')
    expected = json.loads(json.dumps(original))
    if resolved:
        expected[KIT_IDENTITY]['state']['revision'] = KIT_REVISION
    else:
        require(actual_pin['bytes'] == 20821 and actual_pin['sha256'] == RETAINED_LOCK_SHA,
                'pre-resolver-seed-body-changed')
    require(actual == expected and current['version'] == seed['version'],
            'resolver-changed-unrelated-pin-or-missed-exact-kit96')
    if 'originHash' in current:
        require(isinstance(current['originHash'], str) and
                re.fullmatch('[0-9a-f]{64}', current['originHash']),
                'actual-resolver-origin-hash-shape')
    return {'schema': 'pro02-original-kit96-resolved-graph/1',
            'state': 'ACTUAL_RESOLVER_OUTPUT_VERIFIED' if resolved else 'HISTORICAL_PRE_RESOLVE_SEED',
            'effectiveResolved': actual_pin, 'retainedSeedSHA256': RETAINED_LOCK_SHA,
            'packageCount': 78, 'kitIdentity': KIT_IDENTITY,
            'kitRevision': actual[KIT_IDENTITY]['state']['revision'],
            'unrelated77PinsExact': True, 'actualOriginHash': current.get('originHash'),
            'rootQualification': False}


def require_resolver_receipt(a, graph):
    proof = json.loads(pinned(a['resolverResult']))
    require(proof['schema'] == 'pro02-original-complete-uikit-phase/2' and
            proof['status'] == 'PASS_RESOLVE_ONLY_NOT_BUILD_OR_TEST' and proof['phaseKind'] == 'resolve' and
            proof['sourceCommit'] == SOURCE and proof['sourceTree'] == SOURCE_TREE and
            proof['nativeSourceCommit'] == NATIVE and proof['nativeSourceManifestSHA256'] == NATIVE_MANIFEST and
            proof['nativeProfileSHA256'] == PROFILE and proof['nativeLibrarySHA256'] == a['nativeLibrary']['sha256'] and
            proof['runnerSHA256'] == a['runnerSHA256'] and proof['engineSHA256'] == ENGINE_SHA256 and
            proof['resolverInvocations'] == 1 and proof['buildInvocations'] == proof['testInvocations'] == 0 and
            proof['nativeProducerInvocations'] == proof['generatorInvocations'] == proof['sourceWrites'] == 0 and
            proof['controllerSignal'] is None and proof['ownedPhaseDrained'] is True and
            proof['postflight']['resolverGraph'] == graph and
            graph['effectiveResolved'] == a['effectiveResolved'], 'actual-exact-resolver-receipt-required')
    for name in ('preflight', 'resolve', 'postflight'):
        role = proof['roleReceipts'][name]
        require(role['exitCode'] == 0 and role['timedOut'] is False and role['controllerSignal'] is None and
                not role['errors'] and role['drain']['ownedGroupAndObservedDescendantsGone'] is True and
                not role['drain']['actions'], 'prior-resolver-phase-or-drain-refused:' + name)
    pinned(proof['resolvedInventory'])
    return {'resolverResultSHA256': a['resolverResult']['sha256'],
            'rootResolverQualificationSHA256': a['rootResolverQualification']['sha256']}


def resolver_inventory(r, a, inventory):
    # Preserve the original preflight inventory. The new expected rows are
    # validated against actual bodies and original Git checkouts immediately.
    graph = read_resolved_graph(r, a, resolved=True)
    candidate = json.loads(json.dumps(inventory))
    effective = graph['effectiveResolved']
    rows = [row for row in candidate['sourceFiles'] if row['path'] == effective['path']]
    require(len(rows) == 1, 'one-generated-lock-in-inventory-required')
    rows[0].update(bytes=effective['bytes'], sha256=effective['sha256'])
    checkouts = [row for row in candidate['packageCheckouts'] if row['identity'] == KIT_IDENTITY]
    require(len(checkouts) == 1, 'one-original-kit-checkout-required')
    checkouts[0]['revision'] = KIT_REVISION
    candidate['observedUTC'] = utc()
    candidate['kit96ResolverDerivation'] = {
        'preflightInventorySHA256': a['inventory']['sha256'],
        'effectiveResolved': effective, 'onlyCheckoutRevisionChange': KIT_IDENTITY,
        'actualBodiesAndGitRecheckedByOriginalVerifier': False,
        'resourceSnapshotAfterResolver': False}
    return candidate, graph


def verify_generated(r, a, inventory, expectations, *, stage):
    generated_path = ROOT / PROJECT / 'pro02-input.json'
    require(a['generatorReceipt']['path'] == str(generated_path), 'original-generator-receipt-path')
    g = json.loads(pinned(a['generatorReceipt']))
    require(g['schema'] == 'pro02.current-original-framework-project/1' and
            g['sourceCommit'] == SOURCE and g['sourceCommitVerifiedAgainstGitHEAD'] is True and
            g['trackedWorktreeClean'] is True and g['generatorSHA256'] == GENERATOR_SHA and
            g['generatedProject'] == PROJECT and g['module'] == MODULE and
            g['requiredEnvironment'] == {'PINKHA_ANY_NATIVE_ARTIFACT': SELECTOR,
                'PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE': '1'} and
            g['newNativeBinaryCreated'] is False and g['sourceBuildAccepted'] is False and
            g['originalRendererUIAccepted'] is False and g['distributionABIQualified'] is False,
            'exact-original-generator-receipt-required')
    wanted = {row['path']: row for row in expectations['declaredInputs']}
    actual = {row['path']: row for row in g['declaredInputFiles']}
    require(len(actual) == len(g['declaredInputFiles']) == 21 and set(actual) == set(wanted),
            'exact-original-21-declared-inputs-required')
    for path, row in wanted.items():
        require(actual[path]['sha256'] == row['sha256'] and actual[path]['bytes'] == row['bytes'],
                'generated-declared-input-mismatch:' + path)
    require(g['testSources'] == list(TEST_SOURCES) and
            g['selectedNativeProfile'] == expectations['selectedNativeProfile'], 'original-test-or-profile-selection')
    resolved = a['phase'] != 'resolve' or stage == 'postflight'
    resolved_graph = read_resolved_graph(r, a, resolved=resolved)
    require(r.sha(ROOT / expectations['trackedLock']['path']) == DECLARED_LOCK_SHA,
            'exact-tracked-kit96-source-proposal')
    if a['phase'] != 'resolve':
        require_resolver_receipt(a, resolved_graph)
    intake = json.loads(pinned(a['sourceIntakeReceipt']))
    require(intake['schema'] == 'pro02-original-complete-uikit-source-intake/2' and
            intake['state'] == 'ROOT_REVIEWED_EXACT_SOURCE_AND_GENERATED_PRE_RESOLVE_INPUTS' and
            intake['sourceCommit'] == SOURCE and intake['sourceTree'] == SOURCE_TREE and
            intake['workspace'] == str(ROOT) and intake['generatedProject'] == PROJECT and
            intake['generatorReceiptSHA256'] == a['generatorReceipt']['sha256'] and
            intake['trackedResolvedSHA256'] == DECLARED_LOCK_SHA and
            intake['preResolveSeedSHA256'] == RETAINED_LOCK_SHA and
            intake['preResolveSeedIsHistoricalOnly'] is True and intake['resolverInvocations'] == 0 and
            intake['sourceBodiesVerifiedAgainstGit'] is True and
            intake['scopedGitEntriesVerified'] == len(expectations['gitScopeEntries']), 'actual-exact-source-intake-join')
    require(r.sha(ROOT / PROJECT / 'project.pbxproj') == g['generatedProjectSHA256'] and
            r.sha(ROOT / PROJECT / 'xcshareddata/xcschemes/PinkhaAnyOriginalEditor.xcscheme') == g['schemeSHA256'],
            'actual-generated-project-or-scheme-changed')
    project_graph = json.loads(r.command(['/usr/bin/plutil', '-convert', 'json', '-o', '-', str(ROOT / PROJECT / 'project.pbxproj')]))
    objects = project_graph['objects']; settings_rows = []
    targets = objects[project_graph['rootObject']]['targets']
    require({objects[t]['name'] for t in targets} == {MODULE, HOST, TESTS}, 'original-three-targets-only')
    for target_id in targets:
        target = objects[target_id]
        for config_id in objects[target['buildConfigurationList']]['buildConfigurations']:
            r.require_time(r.ACTIVE_DEADLINE)
            config = objects[config_id]; settings = config['buildSettings']
            conditions = settings['SWIFT_ACTIVE_COMPILATION_CONDITIONS']
            require(settings['SWIFT_OBJC_INTEROP_MODE'] == 'objcxx' and
                    'PINKHA_PREPARED_EDITOR_SDK' in conditions and 'PINKHA_MANAGED_ORIGINAL_EDITOR' in conditions,
                    'original-editor-target-flags')
            synthetic = 'PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE' in conditions
            require(synthetic == (config['name'].startswith('Debug') and target['name'] in (MODULE, TESTS)),
                    'debug-only-synthetic-flag-required')
            if target['name'] == HOST:
                require(settings['CODE_SIGNING_ALLOWED[sdk=iphonesimulator*]'] == 'YES' and
                        settings['CODE_SIGNING_REQUIRED[sdk=iphonesimulator*]'] == 'YES' and
                        settings['CODE_SIGN_IDENTITY[sdk=iphonesimulator*]'] == '-' and
                        settings['CODE_SIGN_ENTITLEMENTS[sdk=iphonesimulator*]'] == 'NativeApp/TestHost/NativeTestHost.entitlements' and
                        settings['GENERATE_INFOPLIST_FILE'] == 'NO' and
                        settings['INFOPLIST_FILE'] == PROJECT + '/ProbeHost-Info.plist', 'original-private-host-settings')
            settings_rows.append({'target': target['name'], 'configuration': config['name'], 'conditions': conditions})
    require(len(settings_rows) == 18, 'original-18-target-configurations')
    return {'generatedReceiptSHA256': a['generatorReceipt']['sha256'], 'targetSettings': settings_rows,
            'trackedResolvedSHA256': DECLARED_LOCK_SHA,
            'effectiveResolvedSHA256': resolved_graph['effectiveResolved']['sha256'], 'resolvedGraph': resolved_graph}


def verify_toolchain(r, inventory):
    actual = {'xcodeVersion': r.command(['/usr/bin/xcodebuild', '-version']).strip(),
              'swiftVersion': r.command(['/usr/bin/xcrun', 'swift', '--version']).strip(),
              'sdkVersion': r.command(['/usr/bin/xcrun', '--sdk', 'iphonesimulator', '--show-sdk-version']).strip()}
    require(all(actual[k] == inventory['toolchain'][k] for k in actual) and actual['sdkVersion'] == '27.0',
            'original-current-toolchain-drift')
    for tool in ('swift', 'xcodebuild'):
        path = Path(r.command(['/usr/bin/xcrun', '--find', tool]).strip()).resolve()
        row = inventory['toolchain'][tool + 'Executable']
        require(row['path'] == str(path), 'original-toolchain-path-changed')
        r.verify_file_row(row, [path.parent], owners=(0, 501))
    return actual


def verify_history(r):
    # Historical failure/pass attribution stays unchanged; none authorizes the Kit96 source.
    rows = (
        ('original-framework-r15/result.json', r.R15_RESULT_SHA),
        ('original-framework-r15-custody/owned-descendant-drain.json', r.R15_DRAIN_SHA),
        ('original-framework-r12/result.json', '15ac4bf10c3698d3eb2b7200aaaf87cac86d58fce07e6417219bf5f8a04500e8'),
        ('original-projection-native-tests-r5/result.json', '21079e59a0ca89c8021d1fcd7a6ad12ba13fa9f131c3df91dd040221a36f9854'),
        ('original-r12-products-retained/receipt.json', '716f08b89f887003060833a66ff3b57a3ae3e30e6c92b30e22aa6882ef78e25c'),
    )
    for name, digest in rows:
        require(r.sha(BASE / name) == digest, 'retained-historical-proof-changed:' + name)
    retained = json.loads((BASE / rows[-1][0]).read_bytes())
    require(retained['originalFilesRetained'] is True and retained['sourceCommit'] == r.QUALIFIED,
            'protected-r12-retention-receipt')
    for row in retained['verifiedProductsAndResources']:
        r.require_time(r.ACTIVE_DEADLINE)
        original = Path(row['path'])
        require(original.is_relative_to(r.PRODUCTS), 'original-retained-product-scope')
        path = BASE / 'original-r12-products-retained/Products' / original.relative_to(r.PRODUCTS)
        require(path.is_file() and path.stat().st_size == row['bytes'], 'protected-r12-product-missing')
    return {'historicalProofs': [{'path': str(BASE / n), 'sha256': h} for n, h in rows],
            'historicalPassesRerun': 0, 'retentionBodyHashCohortReused': True,
            'protectedR12ProductsRemainRequired': True, 'oldR15FailurePreserved': True}


def verify_products(r):
    # Same seven original product roles; hashes come from THIS completed build.
    rows = []
    for name in PRODUCT_NAMES:
        p = r.PRODUCTS / name
        require(p.resolve() == p and p.is_file() and p.stat().st_uid == 501, 'actual-product-role-missing')
        rows.append({'path': str(p), 'bytes': p.stat().st_size, 'mode': stat.S_IMODE(p.stat().st_mode), 'sha256': r.sha(p)})
    info_path = r.PRODUCTS / PRODUCT_NAMES[0]
    built = plistlib.loads(info_path.read_bytes())
    require(built['NSAppTransportSecurity'] == {'NSExceptionDomains': {'127.0.0.1': {'NSExceptionAllowsInsecureHTTPLoads': True}}},
            'original-loopback-only-host-info')
    scene = built['UIApplicationSceneManifest']; configurations = scene['UISceneConfigurations']['UIWindowSceneSessionRoleApplication']
    require(scene['UIApplicationSupportsMultipleScenes'] is False and len(configurations) == 1 and
            configurations[0]['UISceneConfigurationName'] == 'PRO02 Original Editor Probe' and
            configurations[0]['UISceneDelegateClassName'] == HOST + '.PreparedEditorProbeSceneDelegate',
            'actual-original-host-scene-manifest')
    r.command(['/usr/bin/codesign', '--verify', '--strict', str(info_path.parent)], timeout=15)
    signature = subprocess.run(['/usr/bin/codesign', '-d', '-vv', str(info_path.parent)],
        capture_output=True, text=True, env=r.ENV, timeout=r.bounded_timeout(r.ACTIVE_DEADLINE, 15))
    r.require_time(r.ACTIVE_DEADLINE)
    description = signature.stdout + signature.stderr
    require(signature.returncode == 0 and 'Signature=adhoc' in description and 'Sealed Resources' in description and
            'Info.plist=not bound' not in description, 'actual-original-host-full-bundle-seal')
    xcent = r.PRODUCTS.parent / ('Intermediates.noindex/' + Path(PROJECT).stem +
        '.build/Debug-iphonesimulator/' + HOST + '.build/' + HOST + '.app-Simulated.xcent')
    entitlement = plistlib.loads(xcent.read_bytes()); identity = entitlement['application-identifier']
    require(isinstance(identity, str) and identity.endswith('.' + built['CFBundleIdentifier']) and
            entitlement['keychain-access-groups'] == [identity] and
            'com.apple.security.application-groups' not in entitlement and
            r.sha(ROOT / 'NativeApp/TestHost/NativeTestHost.entitlements') ==
            '7148596996a53442a38f2b73d5db5e47b072334ad0a27b874657d319f6a84406', 'original-private-identity-join')
    run = r.PRODUCTS / PRODUCT_NAMES[3]
    parsed = plistlib.loads(run.read_bytes())
    require(isinstance(parsed, dict) and parsed, 'actual-xctestrun-required')
    return {'products': rows, 'xctestrun': next(row for row in rows if row['path'] == str(run)),
            'compiledProbeInfoPlistSHA256': r.sha(info_path), 'sceneManifestCompiled': True,
            'simulatorPrivateIdentity': {'applicationIdentifier': identity,
                'keychainAccessGroups': entitlement['keychain-access-groups'], 'bundleSignatureVerified': True,
                'packagedEntitlementsSHA256': r.sha(xcent),
                'signatureDescriptionSHA256': hashlib.sha256(description.encode()).hexdigest()},
            'privateIdentityProof': 'Original full bundle seal and compiled entitlement identity verified for these exact products'}


def verify_build_receipt(r, a):
    build = json.loads(pinned(a['buildResult']))
    require(build['schema'] == 'pro02-original-complete-uikit-phase/2' and
            build['status'] == 'PASS_BUILD_FOR_TESTING_ONLY' and build['phaseKind'] == 'build' and
            build['sourceCommit'] == SOURCE and build['sourceTree'] == SOURCE_TREE and
            build['runnerSHA256'] == a['runnerSHA256'] and build['engineSHA256'] == ENGINE_SHA256 and
            build['postflight']['generated']['effectiveResolvedSHA256'] == a['effectiveResolved']['sha256'] and
            build['nativeSourceCommit'] == NATIVE and
            build['nativeLibrarySHA256'] == a['nativeLibrary']['sha256'] and
            build['sourceCompileAccepted'] is True and build['testInvocations'] == 0 and
            build['buildInvocations'] == 1 and build['ownedPhaseDrained'] is True and
            build['roleReceipts']['build']['exitCode'] == 0 and
            build['postflight']['sourceVerified'] is True, 'fresh-reviewed-kit96-build-required')
    proof = build['postflight']['products']
    require({row['path'] for row in proof['products']} == {str(r.PRODUCTS / x) for x in PRODUCT_NAMES}, 'exact-product-roles')
    for row in proof['products']:
        r.verify_file_row(row, [r.PRODUCTS])
    actual = verify_products(r)
    require(actual == proof, 'built-products-or-private-identity-changed')
    return build


def verify_simulator(r, a, required_state=None):
    sim = a['simulator']
    require(re.fullmatch('[A-F0-9-]{36}', str(sim['udid'])) and
            sim['runtime'] == 'com.apple.CoreSimulator.SimRuntime.iOS-27-0' and
            sim['deviceDirectory'] == '/Users/m1/Library/Developer/CoreSimulator/Devices/' + sim['udid'],
            'exact-original-root-admitted-simulator-required')
    pinned(sim['ownerReceipt'])
    devices = json.loads(r.command(['/usr/bin/xcrun', 'simctl', 'list', 'devices', 'available', '--json'], timeout=20))
    rows = [dict(x, runtime=runtime) for runtime, entries in devices['devices'].items()
            for x in entries if x.get('udid') == sim['udid']]
    require(len(rows) == 1 and rows[0]['runtime'] == sim['runtime'] and
            (required_state is None or rows[0]['state'] == required_state), 'simulator-custody-or-state-changed')
    return {key: rows[0][key] for key in ('udid', 'name', 'runtime', 'state')}


def selected_outcomes(r, log):
    require(log.is_file() and log.stat().st_size <= MAX_LOG, 'bounded-original-test-log-required')
    text = log.read_text(errors='replace')
    outcomes = {key: re.findall(r"Test Case '([^']+)' " + key, text) for key in ('started', 'passed', 'failed', 'skipped')}
    def canonical(value):
        # XCTest's two original textual spellings, no basename-only acceptance.
        objc = re.fullmatch(r'-\[(?:([A-Za-z0-9_]+)\.)?([A-Za-z0-9_]+) ([A-Za-z0-9_]+)\]', value)
        swift = re.fullmatch(r'(?:([A-Za-z0-9_]+)\.)?([A-Za-z0-9_]+)\.([A-Za-z0-9_]+)\(\)', value)
        match = objc or swift
        require(match is not None and match[1] in (None, TESTS), 'unrecognized-or-foreign-test-identifier')
        return TESTS + '/' + match[2] + '/' + match[3]
    mapped = {key: [canonical(value) for value in values] for key, values in outcomes.items()}
    require(collections.Counter(mapped['started']) == collections.Counter(SELECTION) ==
            collections.Counter(mapped['passed']) and not mapped['failed'] and not mapped['skipped'] and
            not re.search(r'Test (?:Case|Suite).* skipped|XCTSkip|\*\* TEST (?:EXECUTE )?FAILED \*\*', text),
            'exact-two-started-passed-no-fail-no-skip-required')
    return {'selected': list(SELECTION), 'started': mapped['started'], 'passed': mapped['passed'],
            'failed': [], 'skipped': [], 'executedMethodCount': 2, 'logSHA256': r.sha(log),
            'nativeJourneyMethods': 1, 'localOwnershipMethods': 1}


def worker(args):
    # This child receives no lock delegation: parent retains both actual flocks.
    request = json.loads(pinned({'path': args.worker_request, 'bytes': Path(args.worker_request).stat().st_size,
                                'sha256': args.worker_request_sha256}))
    require(request['schema'] == 'pro02-original-complete-uikit-owned-verification/1' and
            request['phase'] == args.phase and request['stage'] in ('preflight', 'postflight') and
            request['parentPID'] == os.getppid() and request['runnerSHA256'] == local_pin(Path(__file__))['sha256'],
            'original-owned-verification-request')
    a, inventory, input_root, epoch_deadline = read_admission(args)
    deadline = min(request['absoluteDeadlineMonotonic'], time.monotonic() + epoch_deadline - time.time())
    r = load_engine(input_root, Path(request['evidence']), a['nativeLibrary']['sha256'], deadline)
    require(Path(request['evidence']) == BASE / PHASE_NAMES[args.phase] and
            Path(args.worker_request).parent == r.EVIDENCE, 'owned-verification-evidence-scope')
    output = r.EVIDENCE / (request['stage'] + '-verification.json')
    result = {'stage': request['stage'], 'status': 'RUNNING', 'sourceVerified': False, 'startedUTC': utc()}
    try:
        expectations = json.loads(pinned({'path': str(input_root / 'source-expectations.json'),
            'bytes': (input_root / 'source-expectations.json').stat().st_size, 'sha256': EXPECTATIONS_SHA256}))
        result['sourceScope'] = verify_source_scope(r, expectations)
        if args.phase == 'resolve' and request['stage'] == 'postflight':
            effective = ROOT / PROJECT / 'project.xcworkspace/xcshareddata/swiftpm/Package.resolved'
            if effective.is_file() and 0 < effective.stat().st_size <= MAX_INPUT:
                observed = {'path': str(effective), 'bytes': effective.stat().st_size, 'sha256': r.sha(effective)}
                raw = pinned(observed)
                fd = os.open(r.EVIDENCE / 'Package.resolved.actual',
                             os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
                with os.fdopen(fd, 'wb') as stream:
                    stream.write(raw); stream.flush(); os.fsync(stream.fileno())
                result['actualResolverLockObservation'] = observed
            inventory, result['resolverGraph'] = resolver_inventory(r, a, inventory)
        minimum = {str(ROOT / row['path']): row for row in expectations['minimumSourceRows']}
        observed_rows = {row['path']: row for row in inventory['sourceFiles']}
        require(len(observed_rows) == len(inventory['sourceFiles']) and set(minimum) <= set(observed_rows),
                'complete-original-source-minimum-missing')
        for path, row in minimum.items():
            require(observed_rows[path]['bytes'] == row['bytes'] and observed_rows[path]['sha256'] == row['sha256'],
                    'source-minimum-wrong-kit96-body:' + path)
        result['originalInventory'] = r.verify_current_inventory(inventory, include_cache=False,
            snapshot_deadline=deadline, snapshot_phase=request['stage'])
        require(len(inventory['dependencyFiles']) == len(expectations['dependencyFiles']) == 141 and
                {row['path']: row for row in inventory['dependencyFiles']} ==
                {row['path']: row for row in expectations['dependencyFiles']},
                'original-141-dependency-contract-or-kit96-package-bindings-changed')
        result['generated'] = verify_generated(r, a, inventory, expectations, stage=request['stage'])
        if args.phase == 'resolve' and request['stage'] == 'postflight':
            inventory['hanlinSnapshot']['proof'] = result['originalInventory']['hanlinSnapshot']
            inventory['kit96ResolverDerivation']['actualBodiesAndGitRecheckedByOriginalVerifier'] = True
            result['resolvedSourceInventory'] = write_once(r.EVIDENCE / 'resolved-source-inventory.json', inventory)
        result['toolchain'] = verify_toolchain(r, inventory)
        result['historicalCustody'] = verify_history(r)
        for row in a['nativeArtifactFiles']:
            r.verify_file_row(row, [ROOT / 'Dependencies/ManagedCompleteMiddleware/Lib.xcframework'])
        require(r.sha(ROOT / NATIVE_RELATIVE) == a['nativeLibrary']['sha256'], 'actual-884-lib-changed')
        if request['stage'] == 'preflight':
            marker = inventory['reconstructionPreimage']['retentionMarker']
            if args.phase == 'build':
                require(a['cacheRetentionMarkerApproved'] is True, 'original-retention-admission-required')
                result['cacheRetention'] = r.retain_original_cache(marker, args.admission_sha256)
                present = [r.a2ui_destination(row).exists() for row in r.A2UI_OUTPUTS]
                if not any(present):
                    require(a['a2uiRestoreApproved'] is True, 'exact-two-body-restoration-not-admitted')
                    result['exactGeneratedRestore'] = r.restore_exact_a2ui(result, lambda: None)
                else:
                    require(all(present), 'mixed-original-a2ui-preimage-refused')
            elif args.phase == 'test':
                result['buildReceipt'] = {'sha256': a['buildResult']['sha256']}
                verify_build_receipt(r, a)
                result['cacheRetention'] = json.loads(pinned(a['buildResult']))['preflight']['cacheRetention']
                r.verify_cache_retention(result['cacheRetention'])
                result['simulator'] = verify_simulator(r, a, required_state='Shutdown')
        else:
            preflight = json.loads(pinned(request['preflightResult']))
            if args.phase != 'resolve':
                r.verify_cache_retention(preflight['cacheRetention'])
                result['cacheRetention'] = preflight['cacheRetention']
            if args.phase == 'build' and request['primaryExitCode'] == 0:
                result['products'] = verify_products(r)
            if args.phase == 'test':
                verify_build_receipt(r, a)
                result['simulator'] = verify_simulator(r, a)
                if request['primaryExitCode'] == 0:
                    result['outcomes'] = selected_outcomes(r, r.EVIDENCE / 'test.log')
                    bundle = r.EVIDENCE / 'OriginalCompleteNativeTests.xcresult'
                    require(bundle.is_dir(), 'actual-xcresult-required')
                    summary = r.command(['/usr/bin/xcrun', 'xcresulttool', 'get', 'test-results', 'summary', '--path', str(bundle)], timeout=30)
                    json.loads(summary)
                    result['xcresultSummary'] = write_once(r.EVIDENCE / 'xcresult-summary.json', json.loads(summary))
                    result['nativeAttachmentReviewRequired'] = True
                    result['nativeAttachmentName'] = 'original-complete-native-ui-public-receipt'
            result['rawPhaseLogs'] = []
            for name in ('preflight.log', args.phase + '.log'):
                path = r.EVIDENCE / name
                if path.is_file():
                    require(path.stat().st_size <= MAX_LOG, 'retained-raw-phase-log-bound')
                    result['rawPhaseLogs'].append({'path': str(path), 'bytes': path.stat().st_size,
                                                  'sha256': r.sha(path)})
        if args.phase != 'resolve':
            for row in r.A2UI_OUTPUTS:
                path = r.a2ui_destination(row)
                require(path.stat().st_size == row['bytes'] and r.sha(path) == row['sha256'], 'exact-original-a2ui-body-required')
        result['sourceVerified'] = True
        result['status'] = 'PASS_SOURCE_AND_PHASE_CUSTODY_ONLY'
    except BaseException as error:
        result['status'] = 'FAILED'
        result['error'] = {'type': type(error).__name__, 'message': str(error)[:2000]}
    finally:
        result['finishedUTC'] = utc()
        write_once(output, result)
    return 0 if result['status'] == 'PASS_SOURCE_AND_PHASE_CUSTODY_ONLY' else 1


def phase_argv(r, a):
    if a['phase'] == 'resolve':
        return ['/usr/bin/xcodebuild', '-resolvePackageDependencies', '-project', PROJECT,
            '-scheme', MODULE, '-configuration', 'Debug',
            '-clonedSourcePackagesDirPath', str(r.SOURCES),
            '-packageCachePath', str(r.PACKAGES), '-derivedDataPath', str(r.DERIVED)]
    if a['phase'] == 'build':
        return ['/usr/bin/xcodebuild', '-project', PROJECT, '-scheme', MODULE, '-configuration', 'Debug',
            '-destination', 'generic/platform=iOS Simulator', '-jobs', '1', 'ARCHS=arm64', 'ONLY_ACTIVE_ARCH=YES',
            'IPHONEOS_DEPLOYMENT_TARGET=27.0', '-disableAutomaticPackageResolution', '-resultBundlePath',
            str(r.EVIDENCE / 'OriginalCompleteNativeBuild.xcresult'), 'build-for-testing',
            '-derivedDataPath', str(r.DERIVED), '-clonedSourcePackagesDirPath', str(r.SOURCES),
            '-packageCachePath', str(r.PACKAGES)]
    return ['/usr/bin/xcodebuild', '-xctestrun', str(r.PRODUCTS / PRODUCT_NAMES[3]),
        '-destination', 'platform=iOS Simulator,id=' + a['simulator']['udid'], '-destination-timeout', '90',
        '-parallel-testing-enabled', 'NO', '-maximum-concurrent-test-simulator-destinations', '1',
        '-collect-test-diagnostics', 'never', *('-only-testing:' + x for x in SELECTION),
        '-resultBundlePath', str(r.EVIDENCE / 'OriginalCompleteNativeTests.xcresult'), 'test-without-building']


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--phase', choices=('resolve', 'build', 'test'), required=True)
    parser.add_argument('--admission', required=True)
    parser.add_argument('--admission-sha256', required=True)
    parser.add_argument('--worker-request')
    parser.add_argument('--worker-request-sha256')
    args = parser.parse_args()
    if args.worker_request:
        require(args.worker_request_sha256 is not None, 'owned-worker-hash-required')
        return worker(args)
    a, inventory, input_root, epoch_deadline = read_admission(args)
    whole_deadline = time.monotonic() + epoch_deadline - time.time()
    evidence = BASE / PHASE_NAMES[args.phase]
    r = load_engine(input_root, evidence, a['nativeLibrary']['sha256'], whole_deadline - 15)
    os.umask(0o077)
    require(all(p.resolve() == p and p.is_dir() and p.stat().st_uid == 501
                for p in (ROOT, BASE, r.DERIVED, r.SOURCES, r.PACKAGES)), 'original-owned-paths-required')
    python = Path(sys.executable).resolve()
    require(str(python) == a['pythonExecutable']['path'], 'admitted-original-python-path')
    r.verify_file_row(a['pythonExecutable'], [python.parent], owners=(0, 501))
    leases = []
    try:
        for path in (BASE / 'original-framework-compile.lock', r.WORKSPACE_LOCK):
            require(path.resolve() == path, 'canonical-original-lock')
            fd = os.open(path, os.O_RDWR | os.O_NOFOLLOW)
            lease = os.fdopen(fd, 'r+')
            leases.append(lease)
            s = os.fstat(fd)
            require(stat.S_ISREG(s.st_mode) and s.st_uid == 501, 'original-lock-owner-type')
            fcntl.flock(lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
        evidence.mkdir(mode=0o700)
    except BaseException:
        for lease in reversed(leases): lease.close()
        raise
    result = {'schema': 'pro02-original-complete-uikit-phase/2', 'status': 'RUNNING', 'phaseKind': args.phase,
        'sourceCommit': SOURCE, 'sourceTree': SOURCE_TREE, 'nativeSourceCommit': NATIVE,
        'nativeSourceManifestSHA256': NATIVE_MANIFEST, 'nativeProfileSHA256': PROFILE,
        'nativeLibrarySHA256': a['nativeLibrary']['sha256'], 'admissionSHA256': args.admission_sha256,
        'runnerSHA256': a['runnerSHA256'], 'engineSHA256': ENGINE_SHA256, 'startedUTC': utc(),
        'runnerPID': os.getpid(), 'buildInvocations': 0, 'testInvocations': 0, 'verificationInvocations': 0,
        'nativeProducerInvocations': 0, 'generatorInvocations': 0, 'resolverInvocations': 0,
        'sourceWrites': 0, 'cleanupInvocations': 0, 'roleReceipts': {}, 'ownedDrainKnown': True,
        'controllerSignal': None,
        'originalOwnerLocks': [str(BASE / 'original-framework-compile.lock'), str(r.WORKSPACE_LOCK)],
        'sourceCompileAccepted': False, 'originalRendererUIAccepted': False,
        'publicProductionMountQualified': False, 'nativeDeclarationsChanged': False,
        'newNativeArtifactCreated': False, 'historicalTestsRerun': 0,
        'retention': 'All raw logs, xcresult, synthetic private app state, journal and evidence retained; no cleanup or automatic retry.'}
    budget = None; stop = {'signal': None}; old_handlers = {}
    def record_cancellation():
        # Only existing keys change; the signal handler never performs I/O.
        result['controllerSignal'] = stop['signal']
        if stop['signal'] is not None:
            result['status'] = 'FAILED'
            result['sourceCompileAccepted'] = False
    def receive(sig, frame):
        if stop['signal'] is None:
            stop['signal'] = sig
            record_cancellation()
            signal.alarm(0)
    def persist():
        record_cancellation()
        observed_signal = stop['signal']
        r.write(evidence / 'result.json', result)
        if stop['signal'] != observed_signal:
            # The first signal can arrive while the atomic writer serializes or
            # replaces its file. The first-signal latch permits one rewrite.
            record_cancellation()
            r.write(evidence / 'result.json', result)
    def invoke(role, argv, seconds, reserve):
        require(stop['signal'] is None, 'controller-stop-requested')
        receipt = r.wait_owned_build(argv, evidence / (role + '.log'), result, budget, allowed,
            maximum_work_seconds=seconds, role=role, work_reserve_seconds=reserve, stop=stop)
        result['roleReceipts'][role] = receipt
        persist()
        require(not receipt['errors'] and not receipt['timedOut'] and receipt['controllerSignal'] is None and
                receipt['drain']['ownedGroupAndObservedDescendantsGone'] and not receipt['drain']['actions'],
                'original-phase-or-owned-drain-refused:' + role)
        require(receipt['exitCode'] == 0, 'original-phase-exit:' + role)
        return receipt
    def verify(stage, primary_exit=None):
        request = {'schema': 'pro02-original-complete-uikit-owned-verification/1', 'phase': args.phase,
            'stage': stage, 'parentPID': os.getpid(), 'runnerSHA256': a['runnerSHA256'],
            'evidence': str(evidence), 'absoluteDeadlineMonotonic': whole_deadline - 125,
            'primaryExitCode': primary_exit}
        if stage == 'postflight':
            request['preflightResult'] = local_pin(evidence / 'preflight-verification.json')
        request_pin = write_once(evidence / (stage + '-request.json'), request)
        argv = [str(python), str(Path(__file__).resolve()), '--phase', args.phase,
            '--admission', args.admission, '--admission-sha256', args.admission_sha256,
            '--worker-request', request_pin['path'], '--worker-request-sha256', request_pin['sha256']]
        invoke(stage, argv, 180, 125)
        proof = json.loads(pinned(local_pin(evidence / (stage + '-verification.json'))))
        require(proof['status'] == 'PASS_SOURCE_AND_PHASE_CUSTODY_ONLY' and proof['sourceVerified'] is True,
                'source-worker-did-not-complete')
        result[stage] = proof
        persist()
    try:
        for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP, signal.SIGALRM):
            old_handlers[sig] = signal.signal(sig, receive)
        persist()
        # Intake and native artifact placement precede this allocation. Current
        # workspace and original package-home remain in the growth census in
        # case the original compiler writes local package metadata.
        candidates = [ROOT, r.DERIVED, r.SOURCES, r.PACKAGES,
                      Path(r.ENV['CFFIXED_USER_HOME']), evidence]
        if args.phase == 'test':
            device = Path(a['simulator']['deviceDirectory'])
            require(device.is_dir() and device.resolve() == device and device.stat().st_uid == 501,
                    'admitted-existing-simulator-storage-required')
            candidates.append(device)
        budget = r.OwnedDiskBudget(a['reservation'], evidence, candidates=candidates,
                                  charge_in_full=[evidence], absolute_deadline=whole_deadline)
        initial = budget.observe('original-single-baseline', min(whole_deadline - 125, time.monotonic() + 12))
        require(initial['state'] == 'WITHIN_ADMITTED_BOUNDS', 'fresh-budget-observation-refused')
        expected = inventory['ownedAllocatedBytesByPath']
        require(set(expected) == {str(p) for p in candidates if p != evidence} and
                all(type(n) is int and n >= 0 and initial['allocatedBytesByPath'][p] == n for p, n in expected.items()),
                'actual-owned-cache-or-simulator-baseline-drift')
        require(initial['freeDiskBytes'] >= budget.floor + budget.cap + r.RECEIPT_RESERVE_BYTES,
                'fresh-system-peer-and-full-phase-margin-required')
        result['resourceBaseline'] = initial
        allowed = {r.process_identity(row) for row in inventory['reviewedForeignBuildProcesses']}
        verify('preflight')
        argv = phase_argv(r, a)
        result['command'] = argv; persist()
        primary = invoke(args.phase, argv, WORK_SECONDS[args.phase], 180 + 125)
        verify('postflight', primary['exitCode'])
        if args.phase == 'resolve':
            require(result['resolverInvocations'] == 1 and
                    result['buildInvocations'] == result['testInvocations'] == 0 and
                    'resolvedSourceInventory' in result['postflight'],
                    'one-resolver-without-build-or-test-required')
            result['status'] = 'PASS_RESOLVE_ONLY_NOT_BUILD_OR_TEST'
            result['resolvedGraphRequiresSeparateRootReview'] = True
        elif args.phase == 'build':
            require('products' in result['postflight'], 'actual-products-not-qualified')
            result['status'] = 'PASS_BUILD_FOR_TESTING_ONLY'
            result['sourceCompileAccepted'] = True
        else:
            require(result['postflight']['outcomes']['executedMethodCount'] == 2, 'two-selected-methods-required')
            result['status'] = 'PASS_TWO_METHOD_EXECUTION_PENDING_NATIVE_ATTACHMENT_REVIEW'
            result['executedMethodCount'] = 2
            result['nativeUIQualificationRequiresRootReview'] = True
    except BaseException as error:
        result['status'] = 'FAILED'
        result['error'] = {'type': type(error).__name__, 'message': str(error)[:2000]}
        # No new phase starts after cancellation, unresolved drain, or deadline.
        # If primary work failed but its owned group is known drained, preserve
        # the remaining bounded source check without relabeling the failure.
        if (budget is not None and stop['signal'] is None and result.get('ownedDrainKnown') and
                'preflight' in result and 'postflight' not in result.get('roleInvocations', {}) and
                time.monotonic() + 125 < whole_deadline):
            try:
                verify('postflight', result.get('roleReceipts', {}).get(args.phase, {}).get('exitCode'))
            except BaseException as post_error:
                result['postflightError'] = {'type': type(post_error).__name__, 'message': str(post_error)[:2000]}
    finally:
        if budget is not None and time.monotonic() < whole_deadline - 15:
            result['finalResourceObservation'] = r.resources(budget, None, 'final-observation',
                budget.maximum_rss, min(whole_deadline - 15, time.monotonic() + 32))
            try:
                r.require_resources(result['finalResourceObservation'])
            except BaseException as error:
                result['status'] = 'FAILED'; result['finalResourceError'] = str(error)[:1200]
        else:
            result['status'] = 'FAILED'; result['finalResourceObservation'] = {'state': 'DEADLINE_OR_BASELINE_UNAVAILABLE'}
        if args.phase == 'resolve' and result['status'] == 'PASS_RESOLVE_ONLY_NOT_BUILD_OR_TEST':
            try:
                current = json.loads(pinned(result['postflight']['resolvedSourceInventory']))
                allocated = result['finalResourceObservation']['ownedDiskBudget']['allocatedBytesByPath']
                paths = set(current['ownedAllocatedBytesByPath'])
                require(paths <= set(allocated), 'resolved-current-resource-inventory-incomplete')
                current['ownedAllocatedBytesByPath'] = {path: allocated[path] for path in sorted(paths)}
                current['observedUTC'] = utc()
                current['kit96ResolverDerivation']['resourceSnapshotAfterResolver'] = True
                result['resolvedInventory'] = write_once(evidence / 'resolved-current-inventory.json', current)
            except BaseException as error:
                result['status'] = 'FAILED'
                result['resolvedInventoryError'] = {'type': type(error).__name__, 'message': str(error)[:1200]}
        record_cancellation()
        result['ownedPhaseDrained'] = result.get('ownedDrainKnown', False)
        result['remainingPhaseGrowthBytes'] = 0 if result['ownedPhaseDrained'] else None
        result['remainingGrowthState'] = 'TERMINAL_OWNED_PHASE_DRAINED' if result['ownedPhaseDrained'] else 'UNKNOWN_RECONCILIATION_REQUIRED'
        result['finishedUTC'] = utc(); result['newAllocationRequiresRootReview'] = True
        if result['status'] != 'PASS_BUILD_FOR_TESTING_ONLY': result['sourceCompileAccepted'] = False
        try:
            persist()
            print(json.dumps({key: result.get(key) for key in ('status', 'phaseKind', 'sourceCommit',
                'buildInvocations', 'testInvocations', 'ownedPhaseDrained', 'controllerSignal', 'error')}), flush=True)
        finally:
            for sig, handler in old_handlers.items(): signal.signal(sig, handler)
            for lease in reversed(leases): lease.close()
    return 0 if result['status'].startswith('PASS_') else 1


if __name__ == '__main__':
    raise SystemExit(main())
