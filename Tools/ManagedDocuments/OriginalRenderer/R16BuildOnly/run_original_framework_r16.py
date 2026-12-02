#!/usr/bin/env python3
"""SOURCE ONLY: one separately admitted build-only continuation of retained R15.

No source checkout/staging, resolver, test, Simulator, cleanup, retry, or native producer.
"""
from pathlib import Path, PurePosixPath
import argparse, datetime, fcntl, hashlib, json, os, platform, plistlib, pwd, resource, shutil, signal, stat, subprocess, time, traceback, zipfile

ROOT = Path('/Users/m1/builds/pro02-original-renderer-20261201')
BASE = Path('/Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor')
INPUT = BASE / 'original-framework-r16-input'
EVIDENCE = BASE / 'original-framework-r16'
PRODUCTS = Path('/Users/m1/caches/managed/derived/18941c25cfa2838a07d20239/Build/Products')
OLD = 'd3f71e4a607f5b11eae39903633780745a51bff4'
QUALIFIED = '17801ff59cb2b7a7979378de6439265ccbac9d8f'
SOURCE = 'c629be50c471258497f9f166a47d159beaf99486'
MANIFEST = '9f52d4265c1ff7ca6e859c2787a083d281728e1521fd6d631d0eedf70db20d19'
LOCK = '12a373f4654336df9a6d7f04535551db60b67f63273750e114fbaab2e12e9bb1'
NATIVE = 'e7c3a6e29d7b5a88fe9ab17ddb2290bde89db806d7efcdd30d304d04e5546756'
ENV = os.environ.copy()
ENV['CFFIXED_USER_HOME'] = '/Users/m1/validation/pinkha-managed-p1-a1076ca/package-home'
ENV['PINKHA_ANY_NATIVE_ARTIFACT'] = 'verified-unified-managed-v1'
ENV['GIT_OPTIONAL_LOCKS'] = '0'

def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for data in iter(lambda: stream.read(1 << 20), b''):
            h.update(data)
    return h.hexdigest()

def write(path, value):
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, indent=2) + '\n')
    temporary.replace(path)

def command(argv, timeout=30, cwd=ROOT):
    p = subprocess.run(argv, cwd=cwd, env=ENV, capture_output=True, text=True, timeout=timeout)
    if p.returncode:
        raise RuntimeError(f'{argv[0]} exited {p.returncode}: {p.stderr[-2000:]}')
    return p.stdout

def health():
    data = {'utc': utc(), 'observerUID': os.getuid(), 'inheritedProcessLimit': list(resource.getrlimit(resource.RLIMIT_NPROC)), 'diskFreeBytes': shutil.disk_usage(ROOT).free}
    for name, argv in [('memory', ['memory_pressure', '-Q']), ('swap', ['sysctl', 'vm.swapusage'])]:
        try:
            p = subprocess.run(argv, capture_output=True, text=True, timeout=5)
            data[name] = {'exit': p.returncode, 'output': p.stdout[-1500:]}
        except Exception as error:
            data[name] = {'error': type(error).__name__}
    try:
        p = subprocess.run(['/bin/ps', '-axo', 'uid=,comm='], capture_output=True, text=True, timeout=5)
        rows = [line.split(None, 1) for line in p.stdout.splitlines() if len(line.split(None, 1)) == 2]
        active = subprocess.run(['/bin/ps', '-axo', 'uid=,pid=,ppid=,rss=,comm='], capture_output=True, text=True, timeout=5)
        data['activeBuildProcessBasenames'] = []
        for line in active.stdout.splitlines():
            fields = line.split(None, 4)
            if len(fields) == 5 and Path(fields[4]).name in ['xcodebuild', 'swift-frontend', 'clang', 'ld']:
                data['activeBuildProcessBasenames'].append({'uid': int(fields[0]), 'pid': int(fields[1]), 'ppid': int(fields[2]), 'rssKiB': int(fields[3]), 'basename': Path(fields[4]).name})
        data['processCount'] = len(rows)
        data['ownUIDProcesses'] = sum(row[0] == str(os.getuid()) for row in rows)
        data['compilerProcesses'] = sum(Path(row[1]).name in ['swift-frontend', 'clang', 'xcodebuild', 'swift-build', 'swift-test'] for row in rows)
    except Exception as error:
        data['processObservationError'] = type(error).__name__
    return data


# Fresh root admission is independent of the retained R15 failure.
DRAIN_RESERVE_SECONDS = 125
MAX_RECEIPT_BYTES = 8 * 1024 * 1024
RECEIPT_RESERVE_BYTES = 2 * MAX_RECEIPT_BYTES
MEASUREMENT_TIMEOUT = 12
MAX_INCREMENT_BYTES = 2 * (1 << 30)
DERIVED = PRODUCTS.parents[1]
PRIOR_INPUT = BASE / 'original-framework-r15-input'
R15_RESULT_SHA = '7d12e9e30c9e71c77227aa5dce100f68e43c5335deba6dad2f441a1962a8b381'
R15_DRAIN_SHA = '6adba8cfa91fb29cc297855d8a6ae262f737bbb9b0ed0f15b5a652f02f6f9720'
R15_MATERIALIZATION_SHA = '1c0362e773007ff6bbbaaafcca0dc4153294802311081138f36103bd0eb1c5a4'


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def read_pinned(row, maximum=32 * 1024 * 1024):
    require(set(row) == {'path', 'bytes', 'sha256'}, 'invalid-pinned-file-role')
    p = Path(row['path'])
    require(p.is_absolute() and p.resolve() == p, 'noncanonical-pinned-path')
    s = p.lstat()
    require(stat.S_ISREG(s.st_mode) and s.st_size == row['bytes'] <= maximum, 'invalid-pinned-file')
    body = p.read_bytes()
    require(hashlib.sha256(body).hexdigest() == row['sha256'], 'pinned-input-mismatch')
    return body


def verify_file_row(row, roots, owners=(501,)):
    require(set(row) == {'path', 'bytes', 'sha256', 'mode'}, 'invalid-inventory-file')
    p = Path(row['path'])
    require(p.is_absolute() and p.resolve() == p and any(p.is_relative_to(r) for r in roots),
            'inventory-path-outside-reviewed-scope')
    s = p.lstat()
    require(stat.S_ISREG(s.st_mode) and s.st_uid in owners and s.st_size == row['bytes'] and
            stat.S_IMODE(s.st_mode) == row['mode'] and sha(p) == row['sha256'],
            'inventory-body-mode-or-owner-changed:' + str(p))
    return str(p)


def read_admission():
    parser = argparse.ArgumentParser()
    parser.add_argument('--admission', required=True)
    parser.add_argument('--admission-sha256', required=True)
    args = parser.parse_args()
    require(platform.system() == 'Darwin' and os.getuid() == os.geteuid() == 501 and
            pwd.getpwuid(501).pw_name == 'm1', 'original-normal-m1-required')
    p = Path(args.admission)
    require(p.parent == INPUT and p.resolve() == p and p.stat().st_size <= 2 * 1024 * 1024,
            'fresh-owned-admission-path-required')
    raw = p.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == args.admission_sha256, 'admission-hash-mismatch')
    a = json.loads(raw)
    require(a['schema'] == 'pro02-original-renderer-r16-admission/1' and
            a['state'] == 'ROOT_ADMITTED_SINGLE_BUILD_ONLY' and
            a['sourceCommit'] == SOURCE and a['runnerSHA256'] == sha(Path(__file__)) and
            a['workspace'] == str(ROOT) and a['derivedData'] == str(DERIVED) and
            a['mode'] == 'build-for-testing-only', 'source-draft-is-not-build-admission')
    r = a['reservation']
    approved = datetime.datetime.fromisoformat(r['approvedUTC'])
    latest = datetime.datetime.fromisoformat(r['latestStartUTC'])
    deadline = datetime.datetime.fromisoformat(r['deadlineUTC'])
    now = datetime.datetime.now(datetime.timezone.utc)
    require(approved.tzinfo is not None and latest.tzinfo is not None and deadline.tzinfo is not None and
            approved <= now <= latest and 0 <= (latest - approved).total_seconds() <= 600 and
            0 < (deadline - now).total_seconds() <= 2250,
            'fresh-bounded-root-admission-required')
    require(r['jobs'] == 1 and r['incrementalDiskBytes'] == MAX_INCREMENT_BYTES and
            r['memoryForecastBytes'] == 2 * (1 << 30) and
            r['systemMarginBytes'] >= 10 * (1 << 30) and
            isinstance(r['remainingPeerGrowthBytes'], int) and r['remainingPeerGrowthBytes'] >= 0,
            'reviewed-capacity-contract-required')
    read_pinned(r['ownerCoordinationReceipt'])
    read_pinned(r['sourceCapacityReview'])
    inventory = json.loads(read_pinned(a['currentInventory']))
    require(inventory['schema'] == 'pro02-original-renderer-r16-current-inventory/1' and
            inventory['state'] == 'READ_ONLY_OBSERVED' and inventory['observerUID'] == 501 and
            inventory['sourceCommit'] == SOURCE and inventory['workspace'] == str(ROOT) and
            inventory['derivedData'] == str(DERIVED) and inventory['trackedStatus'] == '',
            'exact-current-source-inventory-required')
    observed = datetime.datetime.fromisoformat(inventory['observedUTC'])
    require(observed.tzinfo is not None and observed <= approved and
            0 <= (now - observed).total_seconds() <= 900, 'stale-source-capacity-inventory')
    require(inventory['ownedHolderObservation'] == 'NO_HOLDER_OF_EXACT_REVIEWED_SCOPE',
            'current-owned-holder-review-required')
    require(shutil.disk_usage('/System/Volumes/Data').free >= r['systemMarginBytes'] +
            r['remainingPeerGrowthBytes'] + r['incrementalDiskBytes'] + RECEIPT_RESERVE_BYTES,
            'current-10GiB-and-peer-floor-refusal')
    return a, inventory, hashlib.sha256(raw).hexdigest()


def process_snapshot():
    # Only identity, parent/group, state and basename; never arguments or env.
    env = dict(ENV, LC_ALL='C')
    p = subprocess.run(['/bin/ps', '-axo', 'pid=,ppid=,pgid=,uid=,lstart=,stat=,comm='],
                       capture_output=True, text=True, timeout=5, env=env)
    require(p.returncode == 0 and len(p.stdout.encode()) <= 4 * 1024 * 1024,
            'bounded-process-observation-unavailable')
    rows = {}
    for line in p.stdout.splitlines():
        f = line.split(None, 10)
        require(len(f) == 11 and all(x.isdecimal() for x in f[:4]), 'process-row-unparseable')
        pid, ppid, pgid, uid = map(int, f[:4])
        rows[pid] = {'pid': pid, 'ppid': ppid, 'pgid': pgid, 'uid': uid,
                     'start': ' '.join(f[4:9]), 'state': f[9], 'basename': Path(f[10]).name}
    return rows


def process_identity(row):
    return (row['pid'], row['uid'], row['start'])


def build_rows(rows):
    names = {'xcodebuild', 'swift-build', 'swift-test'}  # Admission tracks build drivers; compiler leaves remain observed DATA.
    return [x for x in rows.values() if x['basename'] in names and not x['state'].startswith('Z')]


class OwnedBuildProcesses:
    """Retain observed descendants of this newly created session, including reparenting."""
    def __init__(self, child, started_utc):
        self.child = child
        self.pgid = child.pid
        self.started = datetime.datetime.fromisoformat(started_utc).timestamp()
        self.known = {}
        self.observations = []
        self.actions = []
        self.origins = {}
        self.observation_count = 0
        self.omitted_observations = 0
        require(os.getpgid(child.pid) == self.pgid, 'original-new-session-not-observed')

    def observe(self):
        rows = process_snapshot()
        live = {pid: rows[pid] for pid, old in self.known.items()
                if pid in rows and process_identity(rows[pid]) == process_identity(old)}
        # Popen's start_new_session is original ownership evidence for this group.
        for row in rows.values():
            if row['pgid'] == self.pgid:
                parts = row['start'].split()
                month = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'].index(parts[1]) + 1
                hour, minute, second = map(int, parts[3].split(':'))
                started = time.mktime((int(parts[4]), month, int(parts[2]), hour, minute, second, 0, 0, -1))
                require(row['uid'] == 501 and started >= self.started - 1,
                        'original-session-identity-ambiguous')
                live[row['pid']] = row
                self.origins.setdefault(row['pid'], {'proof': 'original-new-session', 'pgid': self.pgid})
        changed = True
        while changed:
            changed = False
            for row in rows.values():
                if row['pid'] not in live and row['ppid'] in live:
                    require(row['uid'] == 501, 'owned-descendant-uid-changed')
                    live[row['pid']] = row
                    self.origins.setdefault(row['pid'], {'proof': 'observed-parent-chain',
                        'parent': live[row['ppid']]})
                    changed = True
        for pid, row in live.items():
            if pid in self.known and process_identity(self.known[pid]) != process_identity(row):
                raise RuntimeError('owned-pid-start-identity-changed')
            self.known.setdefault(pid, row)
        current = [x for x in live.values() if not x['state'].startswith('Z')]
        self.observation_count += 1
        observation = {'utc': utc(), 'live': current}
        if len(self.observations) >= 64:
            self.observations.pop(1)  # Keep first and final bounded observations; identities/origins are never dropped.
            self.omitted_observations += 1
        self.observations.append(observation)
        require(len(self.known) <= 2048 and len(current) <= 256, 'owned-process-receipt-bound')
        return rows, current

    def signal_live(self, sig, label):
        rows, live = self.observe()
        group = [x for x in live if x['pgid'] == self.pgid]
        if group:
            require(all(x['pid'] in self.known and
                        process_identity(x) == process_identity(self.known[x['pid']]) for x in group),
                    'unowned-session-member')
            try:
                os.killpg(self.pgid, sig)
                self.actions.append({'signal': label, 'processGroup': self.pgid, 'members': group})
            except ProcessLookupError:
                pass
        for old in live:
            if old['pgid'] == self.pgid:
                continue
            # An observed child may detach/reparent. It remains eligible only
            # while its retained PID+UID+start tuple still matches right now.
            current = process_snapshot().get(old['pid'])
            if current is None or process_identity(current) != process_identity(old):
                continue
            require(current['pid'] != os.getpid() and current['uid'] == 501,
                    'foreign-or-runner-process-refused')
            try:
                os.kill(current['pid'], sig)
                self.actions.append({'signal': label, 'retainedDescendant': current})
            except ProcessLookupError:
                pass

    def drain(self):
        # Original bounded TERM20/KILL10 sequence, including after leader exit.
        for sig, seconds, label in ((signal.SIGTERM, 20, 'TERM'), (signal.SIGKILL, 10, 'KILL')):
            self.child.poll()
            _, live = self.observe()
            if not live:
                break
            self.signal_live(sig, label)
            until = time.monotonic() + seconds
            while time.monotonic() < until:
                self.child.poll()
                _, live = self.observe()
                if not live:
                    break
                time.sleep(0.2)
        self.child.poll()
        _, live = self.observe()
        return {'ownedGroupAndObservedDescendantsGone': not live and self.child.returncode is not None,
                'remaining': live, 'known': list(self.known.values()),
                'observations': self.observations, 'observationCount': self.observation_count,
                'omittedIntermediateObservations': self.omitted_observations,
                'origins': self.origins, 'actions': self.actions,
                'ownershipLimit': 'Original new session and directly observed descendant chains only; no daemon-name ownership inference'}


def verify_current_inventory(inventory, include_cache=False):
    require(command(['git', 'rev-parse', 'HEAD']).strip() == SOURCE and
            command(['git', 'status', '--porcelain', '--untracked-files=no']) == '',
            'already-materialized-c629-required')
    files = inventory['sourceFiles']
    require(files and len(files) <= 20000 and len({x['path'] for x in files}) == len(files),
            'bounded-current-input-inventory-required')
    for row in files:
        verify_file_row(row, [ROOT])
    generated = json.loads((ROOT / 'PinkhaAnyOriginalEditor.xcodeproj/pro02-input.json').read_text())
    minimum = {str(ROOT / x['path']) for x in generated['declaredInputFiles']}
    minimum |= {str(ROOT / 'PinkhaAnyOriginalEditor.xcodeproj' / x) for x in
                ['pro02-input.json', 'project.pbxproj', 'ProbeHost-Info.plist',
                 'project.xcworkspace/contents.xcworkspacedata',
                 'xcshareddata/xcschemes/PinkhaAnyOriginalEditor.xcscheme',
                 'project.xcworkspace/xcshareddata/swiftpm/Package.resolved']}
    minimum.add(str(ROOT / 'Dependencies/ManagedMiddleware/Lib.xcframework/ios-arm64-simulator/Lib.framework/Lib'))
    require(minimum <= {x['path'] for x in files}, 'declared-original-input-missing-from-inventory')
    pins = json.loads((ROOT / 'PinkhaAnyOriginalEditor.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved').read_text())['pins']
    wanted = {x['identity']: x['state']['revision'] for x in pins}
    checkouts = inventory['packageCheckouts']
    require({x['identity'] for x in checkouts} == set(wanted) and len(checkouts) == len(wanted),
            'complete-original-package-checkout-inventory-required')
    for row in checkouts:
        path = Path(row['path'])
        require(path.resolve() == path and path.is_dir() and
                (path.is_relative_to(ROOT) or path.is_relative_to(Path('/Users/m1/caches/managed'))),
                'package-checkout-outside-original-route')
        require(row['revision'] == wanted[row['identity']] and
                command(['git', 'rev-parse', 'HEAD'], cwd=path).strip() == row['revision'] and
                command(['git', 'status', '--porcelain', '--untracked-files=no'], cwd=path) == '',
                'original-package-checkout-drift')
    dependency_files = inventory['dependencyFiles']
    require(len(dependency_files) <= 20000, 'bounded-dependency-file-inventory-required')
    for row in dependency_files:
        verify_file_row(row, [ROOT, Path('/Users/m1/caches/managed')])
    routes = inventory['routeFiles']
    require(any(x['path'] == '/Users/m1/.local/bin/mac-storage' for x in routes),
            'original-mac-storage-route-unpinned')
    for row in routes:
        verify_file_row(row, [Path('/Users/m1/.local/bin'), Path('/Users/m1/.local/lib'),
                              Path('/Users/m1/.local/share/mac-storage')], owners=(0, 501))
    if include_cache:
        cache = inventory['cacheWitnesses']
        required = str(DERIVED / 'Build/Intermediates.noindex/XCBuildData/build.db')
        require(any(x['path'] == required and x['bytes'] > 0 for x in cache),
                'retained-original-build-db-required-no-broad-rebuild')
        require(len(cache) <= 256, 'bounded-cache-witness-required')
        for row in cache:
            verify_file_row(row, [DERIVED])
    return {'sourceFiles': len(files), 'packageCheckouts': len(checkouts),
            'originalRouteFiles': len(routes), 'dependencyFiles': len(dependency_files),
            'cacheWitnessesChecked': include_cache}


def verify_retained_derived(transfer):
    # Compare retained generated bytes; never extract, restage, or rewrite locks.
    with zipfile.ZipFile(PRIOR_INPUT / 'derived-project-c629be5.zip') as archive:
        seen = set()
        require(len(archive.infolist()) == 6 and sum(x.file_size for x in archive.infolist()) < 1024 * 1024,
                'original-derived-packet-shape-changed')
        for item in archive.infolist():
            name = PurePosixPath(item.filename)
            require(not name.is_absolute() and '..' not in name.parts and
                    name.parts[0] == 'PinkhaAnyOriginalEditor.xcodeproj' and
                    item.filename not in seen and not item.is_dir(), 'derived-member-refused')
            seen.add(item.filename)
            if item.filename.endswith('/swiftpm/Package.resolved'):
                continue  # Generator's historical input is NOT the actual resolved12a lock.
            body = archive.read(item)
            require((ROOT / item.filename).read_bytes() == body, 'retained-derived-body-changed')
    materialization = PRIOR_INPUT / 'materialization.json'
    require(sha(materialization) == R15_MATERIALIZATION_SHA, 'original-r15-materialization-changed')
    previous = json.loads(materialization.read_text())
    require(previous['sourceCommit'] == SOURCE and previous['actualResolvedLockSHA256'] == LOCK and
            previous['resolvedLockReusedUnchanged'], 'original-r15-materialization-refused')
    return {'receiptPath': str(materialization), 'sha256': sha(materialization),
            'sourceOrGeneratedFilesWritten': 0, 'resolvedLockWritten': False}


def wait_owned_build(argv, log, result, budget, allowed_foreign):
    """R15 single build, with original bounded group drain after every exit."""
    child = None
    tracker = None
    errors, samples = [], []
    timed_out = False
    began = time.monotonic()
    stop = {'signal': None}
    old_handlers = {}
    process_receipt = None

    def receive(sig, frame):
        stop['signal'] = sig

    def sample(reason):
        value = observed_resources(health, budget, reason)
        samples.append(value)
        require_resource_observation(value)
        require('processObservationError' not in value and
                value.get('memory', {}).get('exit') == 0 and value.get('swap', {}).get('exit') == 0,
                'current-original-resource-observation-unavailable')
        rows = process_snapshot()
        owned = tracker.known if tracker is not None else {}
        foreign = [x for x in build_rows(rows) if x['pid'] not in owned or
                   process_identity(x) != process_identity(owned[x['pid']])]
        require(all(process_identity(x) in allowed_foreign for x in foreign),
                'new-unreviewed-peer-build-phase')
        if log.exists():
            with log.open('r', errors='replace') as stream:
                broad = [line.strip() for line in stream
                         if line.startswith('SwiftCompile ') and "in target 'PinkhaAnyOriginalEditor'" in line]
            require(not broad, 'original-framework-recompile-outside-approved-continuation')
        result['lastResourceObservation'] = value
        result['ownedGrowthBytes'] = value['ownedDiskBudget'].get('ownedGrowthBytes')
        write(EVIDENCE / 'result.json', result)

    try:
        for sig in (signal.SIGTERM, signal.SIGINT):
            old_handlers[sig] = signal.signal(sig, receive)
        sample('before-owned-build')
        remaining = budget.deadline - time.time() - DRAIN_RESERVE_SECONDS
        require(remaining > 0, 'owned-deadline-exhausted-before-build')
        maximum = min(1800, remaining)  # Original R15 command bound is unchanged.
        with log.open('xb') as stream:
            started = utc()
            child = subprocess.Popen(argv, cwd=ROOT, env=ENV, stdin=subprocess.DEVNULL,
                                     stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
            result['ownedBuildStarted'] = True
            result['ownedDrainKnown'] = False
            result['compilePID'] = child.pid
            tracker = OwnedBuildProcesses(child, started)
            tracker.observe()
            result['ownedProcessGroup'] = child.pid
            result['compileStartedUTC'] = started
            write(EVIDENCE / 'result.json', result)
            next_resource = time.monotonic() + 10
            while True:
                tracker.observe()
                code = child.poll()
                if code is not None:
                    break
                if stop['signal'] is not None:
                    raise RuntimeError('owned-controller-stop-requested:' + str(stop['signal']))
                if time.monotonic() - began > maximum:
                    timed_out = True
                    raise RuntimeError('bounded-build-only-phase-timeout')
                if time.monotonic() >= next_resource:
                    sample('during-owned-build')
                    next_resource = time.monotonic() + 10
                time.sleep(1)
            stream.flush(); os.fsync(stream.fileno())
    except BaseException as error:
        errors.append({'stage': 'owned-build', 'type': type(error).__name__, 'message': str(error)[:1200]})
    finally:
        drain = {'ownedGroupAndObservedDescendantsGone': child is None, 'remaining': [], 'actions': []}
        if tracker is not None:
            try:
                drain = tracker.drain()
            except BaseException as error:
                drain.update(ownedGroupAndObservedDescendantsGone=False, known=list(tracker.known.values()),
                             origins=tracker.origins, observations=tracker.observations, actions=tracker.actions,
                             remainingIdentityUnresolved=True)
                errors.append({'stage': 'owned-drain', 'type': type(error).__name__, 'message': str(error)[:1200]})
        elif child is not None:
            # No unproven PID/name fallback. A missing identity is a failed
            # handback requiring root reconciliation, never a successful drain.
            drain['ownedGroupAndObservedDescendantsGone'] = False
            drain['remainingIdentityUnresolved'] = True
            errors.append({'stage': 'owned-drain', 'type': 'IdentityUnavailable',
                           'message': 'new child created but owned identity tracker unavailable'})
        try:
            sample('after-owned-drain')
        except BaseException as error:
            errors.append({'stage': 'post-drain-observation', 'type': type(error).__name__, 'message': str(error)[:1200]})
        for sig, handler in old_handlers.items():
            signal.signal(sig, handler)
        result['ownedDrainKnown'] = drain['ownedGroupAndObservedDescendantsGone']
        result['ownedProcessDrain'] = drain
        process_receipt = {'schema': 'pro02-original-renderer-r16-owned-build/1',
            'command': argv, 'pid': child.pid if child is not None else None,
            'processGroup': tracker.pgid if tracker is not None else None,
            'exitCode': child.poll() if child is not None else None,
            'seconds': time.monotonic() - began, 'timedOut': timed_out,
            'controllerSignal': stop['signal'], 'errors': errors, 'drain': drain,
            'resourceSamples': samples, 'logSHA256': sha(log) if log.is_file() else None}
        write(EVIDENCE / 'owned-build-process.json', process_receipt)
    return process_receipt


class OwnedDiskBudget:
    """Original c9 allocation guard, scoped to the retained R15 derived cache plus fresh evidence."""
    def __init__(self, reservation, evidence):
        self.deadline = datetime.datetime.fromisoformat(reservation['deadlineUTC']).timestamp()
        self.cap = reservation['incrementalDiskBytes']
        self.floor = reservation['systemMarginBytes'] + reservation['remainingPeerGrowthBytes']
        self.evidence = evidence
        candidates = [DERIVED, evidence]
        self.paths = []
        for p in candidates:
            if any(p == kept or kept in p.parents for kept in self.paths):
                continue
            self.paths = [kept for kept in self.paths if p not in kept.parents]
            self.paths.append(p)
        self.baseline = None

    def observe(self, reason):
        # Measurement failure is DATA retained in the receipt. It cannot escape
        # a caller's finally and erase an earlier process error or violation.
        result = {'reason': reason, 'atUTC': utc(), 'incrementalDiskBytes': self.cap,
                  'systemAndPeerFloorBytes': self.floor, 'receiptReserveBytes': RECEIPT_RESERVE_BYTES,
                  'scopedPaths': [str(p) for p in self.paths]}
        try:
            require(all(p.resolve() == p and p.is_dir() and p.stat().st_uid == 501 for p in self.paths),
                    'owned-budget-path-missing-symlink-or-owner-change')
            output = subprocess.check_output(['/usr/bin/du', '-sk', *(str(p) for p in self.paths)],
                text=True, stderr=subprocess.PIPE, timeout=MEASUREMENT_TIMEOUT)
            current = {}
            for line in output.splitlines():
                count, path = line.split('\t', 1)
                require(count.isdecimal() and path in result['scopedPaths'] and path not in current,
                        'owned-budget-du-output-mismatch')
                current[path] = int(count) * 1024
            require(set(current) == set(result['scopedPaths']), 'owned-budget-incomplete-measurement')
            if self.baseline is None:
                self.baseline = dict(current)
                # The new evidence directory is charged in full, including its
                # initial directory allocation and every output written later.
                self.baseline[str(self.evidence)] = 0
            free = shutil.disk_usage('/System/Volumes/Data').free
            growth = max(0, sum(current.values()) - sum(self.baseline.values()))
            violations = []
            if growth + RECEIPT_RESERVE_BYTES > self.cap:
                violations.append('owned-scope-incremental-disk-exceeded')
            if free < self.floor + RECEIPT_RESERVE_BYTES:
                violations.append('system-or-peer-disk-margin-crossed')
            result.update(state='VIOLATION' if violations else 'WITHIN_ADMITTED_BOUNDS',
                allocatedBytesByPath=current, baselineAllocatedBytesByPath=dict(self.baseline),
                ownedGrowthBytes=growth, growthIncludingReceiptReserveBytes=growth + RECEIPT_RESERVE_BYTES,
                freeDiskBytes=free, requiredFreeBytes=self.floor + RECEIPT_RESERVE_BYTES,
                violations=violations)
        except BaseException as error:
            result.update(state='MEASUREMENT_UNAVAILABLE',
                          measurementError={'type': type(error).__name__, 'message': str(error)[:1200]})
        return result


def observed_resources(resource_reader, budget, reason):
    try:
        result = resource_reader()
    except BaseException as error:
        result = {'originalResourceReaderError': {'type': type(error).__name__, 'message': str(error)[:1200]}}
    result['ownedDiskBudget'] = budget.observe(reason)
    return result


def require_resource_observation(value):
    require('originalResourceReaderError' not in value and
            value['ownedDiskBudget']['state'] == 'WITHIN_ADMITTED_BOUNDS',
            'owned-resource-observation-refused')



def main():
    admission, inventory, admission_sha = read_admission()
    os.umask(0o077)
    require(ROOT.resolve() == ROOT and BASE.resolve() == BASE and DERIVED.resolve() == DERIVED,
            'original-canonical-workspace-required')
    lock_fd = os.open(BASE / 'original-framework-compile.lock', os.O_RDWR | os.O_NOFOLLOW)
    require(os.fstat(lock_fd).st_uid == 501 and stat.S_ISREG(os.fstat(lock_fd).st_mode),
            'original-owner-lock-required')
    lease = os.fdopen(lock_fd, 'r+')
    fcntl.flock(lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
    EVIDENCE.mkdir(mode=0o700)
    budget = OwnedDiskBudget(admission['reservation'], EVIDENCE)
    process_result = None
    compile_start = None
    log = EVIDENCE / 'compile.log'
    result = {'schema': 'pro02-original-renderer-apple-build/3', 'status': 'RUNNING', 'phase': 'preflight', 'sourceCommit': SOURCE, 'previousSourceCommit': SOURCE, 'historicalR15Predecessor': OLD, 'nativeSourceCommit': 'd5279d963e2ae43d554956981fd7e484e19bdfe4', 'nativeLibrarySHA256': NATIVE, 'runnerPID': os.getpid(), 'runnerSHA256': sha(Path(__file__)), 'startedUTC': utc(), 'testCount': 0, 'simulatorInvocations': 0, 'nativeBuildInvocations': 0, 'originalRendererUIAccepted': False, 'nativeRuntimeAccepted': False, 'preflight': health(), 'admissionSHA256': admission_sha, 'sourceWrites': 0, 'resolverInvocations': 0, 'continuationOfR15': True}
    def persist():
        write(EVIDENCE / 'result.json', result)
    persist()
    try:
        assert command(['git', 'rev-parse', 'HEAD']).strip() == SOURCE
        assert command(['git', 'status', '--porcelain', '--untracked-files=no']) == ''
        result['currentInputVerificationBefore'] = verify_current_inventory(inventory, include_cache=True)
        initial_budget = budget.observe('continuation-baseline')
        require(initial_budget['state'] == 'WITHIN_ADMITTED_BOUNDS' and
                initial_budget['allocatedBytesByPath'][str(DERIVED)] == inventory['derivedAllocatedBytes'],
                'retained-cache-baseline-drift')
        result['resourceBaseline'] = initial_budget
        allowed_foreign = {process_identity(x) for x in inventory['reviewedForeignBuildProcesses']}
        r15 = BASE / 'original-framework-r15/result.json'
        require(sha(r15) == R15_RESULT_SHA, 'retained-r15-result-changed')
        previous_r15 = json.loads(r15.read_text())
        require(previous_r15['status'] == 'FAILED' and previous_r15['compileExitCode'] == 143 and
                previous_r15['sourceHEADAfter'] == SOURCE and previous_r15['testCount'] == 0 and
                previous_r15['ownedStopReason'] == 'owned-cache-and-evidence-growth-exceeded-approved-2GiB-phase' and
                previous_r15['ownedGrowthBytes'] == 2169360384, 'retained-r15-failure-not-matched')
        drain_path = BASE / 'original-framework-r15-custody/owned-descendant-drain.json'
        require(sha(drain_path) == R15_DRAIN_SHA, 'retained-r15-drain-changed')
        historical_drain = json.loads(drain_path.read_text())
        require(historical_drain['ownedDescendantsRemain'] is False and historical_drain['after'] == [],
                'original-r15-handback-not-closed')
        result['retainedR15Failure'] = {'path': str(r15), 'sha256': R15_RESULT_SHA,
            'observedGrowthBytes': 2169360384, 'historicalDrainedGrowthBytes': 2184429568,
            'drainSHA256': R15_DRAIN_SHA, 'notCurrentAdmission': True}
        result['toolchain'] = command(['xcodebuild', '-version']).strip()
        result['swiftVersion'] = command(['xcrun', 'swift', '--version']).strip()
        result['sdkVersion'] = command(['xcrun', '--sdk', 'iphonesimulator', '--show-sdk-version']).strip()
        require(result['toolchain'] == previous_r15['toolchain'] == inventory['toolchain']['xcodeVersion'] and
                result['swiftVersion'] == previous_r15['swiftVersion'] == inventory['toolchain']['swiftVersion'] and
                result['sdkVersion'] == previous_r15['sdkVersion'] == inventory['toolchain']['sdkVersion'],
                'original-r15-toolchain-drift')
        for tool in ('swift', 'xcodebuild'):
            executable = Path(command(['/usr/bin/xcrun', '--find', tool]).strip()).resolve()
            row = inventory['toolchain'][tool + 'Executable']
            require(str(executable) == row['path'], 'actual-toolchain-path-drift')
            verify_file_row(row, [executable.parent], owners=(0, 501))
        assert sha(PRIOR_INPUT / 'transfer.json') == MANIFEST
        transfer = json.loads((PRIOR_INPUT / 'transfer.json').read_text())
        assert transfer['sourceCommit'] == SOURCE and transfer['previousSourceCommit'] == OLD
        for item in transfer['artifacts']:
            p = PRIOR_INPUT / item['name']
            assert p.stat().st_size == item['bytes'] and sha(p) == item['sha256']
        for item in transfer['sourceDelta']:
            p = ROOT / item['path']
            assert p.stat().st_size == item['bytes'] and sha(p) == item['sha256']
        native = ROOT / 'Dependencies/ManagedMiddleware/Lib.xcframework/ios-arm64-simulator/Lib.framework/Lib'
        assert sha(native) == NATIVE
        old_result_path = BASE / 'original-framework-r12/result.json'
        assert sha(old_result_path) == '15ac4bf10c3698d3eb2b7200aaaf87cac86d58fce07e6417219bf5f8a04500e8'
        old_result = json.loads(old_result_path.read_text())
        assert old_result['compileExitCode'] == 0 and old_result['status'] == 'PASS' and old_result['sourceCommit'] == QUALIFIED
        assert sha(BASE / 'original-framework-r12/compile.log') == 'e8d1f3d67d39b848f36d93bbcf33d030821901b9be3c4aa438b2684f3b680160'
        prior_test = BASE / 'original-projection-native-tests-r5'
        assert sha(prior_test / 'result.json') == '21079e59a0ca89c8021d1fcd7a6ad12ba13fa9f131c3df91dd040221a36f9854'
        prior = json.loads((prior_test / 'result.json').read_text())
        assert prior['sourceCommit'] == QUALIFIED and prior['status'] == 'PASS'
        assert prior['executedMethodCount'] == 1 and len(prior['passed']) == 1 and not prior['failed']
        assert 'testOriginalUIKitParagraphUsesOneNativeOwnerAndReopensAfterSave' in prior['passed'][0]
        assert sha(prior_test / 'test.log') == '58a5d0aa63c118ccccb3ac3ac0b028f2b0cc45354378389952c546e8c6af838f'
        shutil.copy2(prior_test / 'result.json', EVIDENCE / 'reused-r5-result.json')
        result['priorTestResult'] = {'resultSHA256': sha(prior_test / 'result.json'), 'logSHA256': sha(prior_test / 'test.log'), 'executedMethods': 1, 'passed': prior['passed'], 'failed': [], 'reuse': 'R3 ten unchanged projection passes, R4 corrected formatting pass and R5 genuine original UIKit/native RTL pass are not selected for the next DATA gate'}
        assert transfer['newDataTestCount'] == 8 and len(transfer['runtimeTestSelection']) == 8
        result['nextSelectedDataMethods'] = transfer['runtimeTestSelection']
        lock = ROOT / 'PinkhaAnyOriginalEditor.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved'
        assert sha(lock) == LOCK
        original_project = ROOT / 'Anytype.xcodeproj/project.pbxproj'
        original_project_sha = sha(original_project)
        a2ui_path = BASE / 'original-framework-a2ui-materialization-r1/receipt.json'
        assert sha(a2ui_path) == 'cf35fb3f3cbc2d87cf6c91f12acd91b52e9c659c82c7c0f73bc75745b38ffb39'
        a2ui = json.loads(a2ui_path.read_text())
        assert a2ui['exitCode'] == 0 and a2ui['sourceStillClean']
        failed_r14 = BASE / 'original-framework-r14/result.json'
        assert sha(failed_r14) == '1f3122be1303d92244bb26a9b44b0676286551c12a81007ac1c4f2f1e26c0270'
        previous_preflight = json.loads(failed_r14.read_text())
        assert previous_preflight['status'] == 'FAILED' and previous_preflight['phase'] == 'preflight'
        assert 'compilePID' not in previous_preflight and previous_preflight['sourceHEADAfter'] == OLD
        restored_path = BASE / 'original-framework-r14-a2ui-restore/receipt.json'
        assert sha(restored_path) == '300a674c0f61755c268f27917fcfb9e946d2671fe9451b37eb8e59422ffb45ab'
        restored = json.loads(restored_path.read_text())
        assert restored['status'] == 'PASS_EXACT_ORIGINAL_GENERATED_OUTPUTS_RESTORED'
        assert restored['generatorSHA256'] == a2ui['originalBuiltGeneratorSHA256']
        assert restored['dependencyCommit'] == a2ui['dependencyCommit'] and restored['inputFiles'] == a2ui['inputFiles']
        result['retainedPreflightFailure'] = {'path': str(failed_r14), 'sha256': sha(failed_r14), 'compilerInvocations': 0}
        result['exactA2UIRestorationReceipt'] = {'path': str(restored_path), 'sha256': sha(restored_path)}
        for item in a2ui['commands']:
            assert item['exitCode'] == 0 and sha(Path(item['output']['path'])) == item['output']['sha256']
        result['originalA2UIMaterializationReceiptSHA256'] = sha(a2ui_path)
        result['phase'] = 'verify-retained-r12-products'
        persist()
        custody_path = BASE / 'original-r12-projection-r5-evidence-r1/index.json'
        assert sha(custody_path) == '6f24a1cfe0ee66da41ec5faf8868420b4c3d0a7d64431a0cc7a9736e05214ce1'
        custody = json.loads(custody_path.read_text())
        assert custody['sourceCommit'] == QUALIFIED
        retained = BASE / 'original-r12-products-retained'
        retention_path = retained / 'receipt.json'
        assert sha(retention_path) == '716f08b89f887003060833a66ff3b57a3ae3e30e6c92b30e22aa6882ef78e25c'
        retention = json.loads(retention_path.read_text())
        assert retention['sourceCommit'] == QUALIFIED and retention['originalFilesRetained']
        for item in retention['verifiedProductsAndResources']:
            path = Path(item['path'])
            assert path.is_relative_to(PRODUCTS)
            clone = retained / 'Products' / path.relative_to(PRODUCTS)
            assert clone.is_file() and clone.stat().st_size == item['bytes']
            # Reuse the exact previously verified immutable custody receipt; current R13 Products may differ.
        shutil.copy2(retention_path, EVIDENCE / 'r12-products-retention.json')
        result['r12ProductRetention'] = {'receiptPath': str(retention_path), 'receiptSHA256': sha(retention_path), 'previouslyVerifiedProductsAndResources': len(retention['verifiedProductsAndResources']), 'alreadyRetained': True, 'bodyHashCohortReused': True}
        prior_r13 = BASE / 'original-framework-r13/result.json'
        assert sha(prior_r13) == 'f4b77addeda1e5e1590aa08d6b8f2d5306624a9db6fc8ee85a2435ebf3857e4c'
        previous = json.loads(prior_r13.read_text())
        assert previous['sourceCommit'] == OLD and previous['compileExitCode'] == 65 and previous['testCount'] == 0
        result['retainedR13Failure'] = {'path': str(prior_r13), 'sha256': sha(prior_r13), 'logSHA256': previous['compileLogSHA256']}
        result['incrementalBudgetBytes'] = MAX_INCREMENT_BYTES
        result['ownedBytesBefore'] = sum(initial_budget['baselineAllocatedBytesByPath'].values())
        result['frameworkBefore'] = {'path': str(PRODUCTS / 'Debug-iphonesimulator/PinkhaAnyOriginalEditor.framework/PinkhaAnyOriginalEditor'), 'sha256': sha(PRODUCTS / 'Debug-iphonesimulator/PinkhaAnyOriginalEditor.framework/PinkhaAnyOriginalEditor')}
        result['phase'] = 'verify-already-materialized-continuation'
        result['retainedMaterialization'] = verify_retained_derived(transfer)
        assert sha(lock) == LOCK and sha(original_project) == original_project_sha and sha(native) == NATIVE
        probe_info_path = ROOT / 'PinkhaAnyOriginalEditor.xcodeproj/ProbeHost-Info.plist'
        assert sha(probe_info_path) == transfer['generatedProbeInfoPlistSHA256'] == '19ea1cf0a8141639c07f27a6b678d366f0b09d00a2af56d92cc79e78e90778c0'
        probe_info = plistlib.loads(probe_info_path.read_bytes())
        assert probe_info['NSAppTransportSecurity'] == {'NSExceptionDomains': {'127.0.0.1': {'NSExceptionAllowsInsecureHTTPLoads': True}}}
        scene = probe_info['UIApplicationSceneManifest']
        assert scene['UIApplicationSupportsMultipleScenes'] is False
        configuration = scene['UISceneConfigurations']['UIWindowSceneSessionRoleApplication']
        assert len(configuration) == 1 and configuration[0]['UISceneConfigurationName'] == 'PRO02 Original Editor Probe'
        assert configuration[0]['UISceneDelegateClassName'] == '$(PRODUCT_MODULE_NAME).PreparedEditorProbeSceneDelegate'
        result['generatedProbeInfoPlistSHA256'] = sha(probe_info_path)
        project = ROOT / 'PinkhaAnyOriginalEditor.xcodeproj/project.pbxproj'
        graph = json.loads(command(['/usr/bin/plutil', '-convert', 'json', '-o', '-', str(project)]))
        objects = graph['objects']
        reachable_targets = objects[graph['rootObject']]['targets']
        target_settings = []
        for target_id in reachable_targets:
            target = objects[target_id]
            for config_id in objects[target['buildConfigurationList']]['buildConfigurations']:
                config = objects[config_id]
                settings = config['buildSettings']
                assert settings['SWIFT_OBJC_INTEROP_MODE'] == 'objcxx'
                conditions = settings['SWIFT_ACTIVE_COMPILATION_CONDITIONS']
                assert 'PINKHA_PREPARED_EDITOR_SDK' in conditions and 'PINKHA_MANAGED_ORIGINAL_EDITOR' in conditions
                if target['name'] == 'PinkhaAnyOriginalEditorProbe':
                    assert settings['CODE_SIGNING_ALLOWED[sdk=iphonesimulator*]'] == 'YES'
                    assert settings['CODE_SIGNING_REQUIRED[sdk=iphonesimulator*]'] == 'YES'
                    assert settings['CODE_SIGN_IDENTITY[sdk=iphonesimulator*]'] == '-'
                    assert settings['CODE_SIGN_ENTITLEMENTS[sdk=iphonesimulator*]'] == 'NativeApp/TestHost/NativeTestHost.entitlements'
                    assert settings['GENERATE_INFOPLIST_FILE'] == 'NO'
                    assert settings['INFOPLIST_FILE'] == 'PinkhaAnyOriginalEditor.xcodeproj/ProbeHost-Info.plist'
                target_settings.append({'target': target['name'], 'configuration': config['name'], 'cxx': settings['SWIFT_OBJC_INTEROP_MODE'], 'conditions': conditions})
        assert len(target_settings) == 18
        text = project.read_text()
        for path in transfer['selectedTestSources']:
            assert path in text
        write(EVIDENCE / 'continuation-input-verification.json', {'schema': 'pro02-r16-continuation-input/1',
            'sourceCommit': SOURCE, 'transferSHA256': MANIFEST, 'resolvedLockSHA256': LOCK,
            'originalProjectSHA256': original_project_sha, 'targetSettings': target_settings,
            'retainedMaterializationSHA256': R15_MATERIALIZATION_SHA, 'sourceOrProjectWrites': 0})
        shutil.copy2(lock, EVIDENCE / 'Package.resolved')
        result['materializationSHA256'] = R15_MATERIALIZATION_SHA
        result['sourceDelta'] = transfer['sourceDelta']
        result['resolvedLockSHA256'] = LOCK
        result['phase'] = 'incremental-build-for-testing'
        wrapper = ['/Users/m1/.local/bin/mac-storage', 'build', '--workspace', str(ROOT), '--project', 'PinkhaAnyOriginalEditor', '--profile', 'iOS27-current-original', '--need-gib', '2', '--']
        argv = wrapper + ['-project', 'PinkhaAnyOriginalEditor.xcodeproj', '-scheme', 'PinkhaAnyOriginalEditor', '-configuration', 'Debug', '-destination', 'generic/platform=iOS Simulator', '-jobs', '1', 'ARCHS=arm64', 'ONLY_ACTIVE_ARCH=YES', 'IPHONEOS_DEPLOYMENT_TARGET=27.0', '-disableAutomaticPackageResolution', '-resultBundlePath', str(EVIDENCE / 'OriginalRendererBuild-r16.xcresult'), 'build-for-testing']
        assert not any(argument.startswith(('CODE_SIGNING_ALLOWED=', 'CODE_SIGNING_REQUIRED=', 'CODE_SIGN_IDENTITY=')) for argument in argv)
        result['command'] = argv
        result['compileStartedUTC'] = utc()
        compile_start = time.monotonic()
        persist()
        log = EVIDENCE / 'compile.log'
        process_result = wait_owned_build(argv, log, result, budget, allowed_foreign)
        result['ownedBuildProcessReceiptSHA256'] = sha(EVIDENCE / 'owned-build-process.json')
        result['ownedProcessDrain'] = process_result['drain']
        code = process_result['exitCode']
        require(not process_result['errors'] and not process_result['timedOut'] and
                process_result['drain']['ownedGroupAndObservedDescendantsGone'] and
                not process_result['drain']['actions'], 'owned-build-or-drain-failed')
        result['compileExitCode'] = code
        result['compileSeconds'] = time.monotonic() - compile_start
        result['compileLogSHA256'] = sha(log)
        assert code == 0, f'build-for-testing exited {code}'
        assert sha(lock) == LOCK and sha(native) == NATIVE
        assert command(['git', 'rev-parse', 'HEAD']).strip() == SOURCE
        assert command(['git', 'status', '--porcelain', '--untracked-files=no']) == ''
        for item in transfer['sourceDelta']:
            assert sha(ROOT / item['path']) == item['sha256']
        xctestrun = PRODUCTS / 'PinkhaAnyOriginalEditor_iphonesimulator27.0-arm64.xctestrun'
        result['xctestrunSHA256'] = sha(xctestrun)
        result['xctestrunPath'] = str(xctestrun)
        built_info = PRODUCTS / 'Debug-iphonesimulator/PinkhaAnyOriginalEditorProbe.app/Info.plist'
        built = plistlib.loads(built_info.read_bytes())
        assert built['NSAppTransportSecurity'] == {'NSExceptionDomains': {'127.0.0.1': {'NSExceptionAllowsInsecureHTTPLoads': True}}}
        actual_scene = built['UIApplicationSceneManifest']
        assert actual_scene['UIApplicationSupportsMultipleScenes'] is False
        actual_configuration = actual_scene['UISceneConfigurations']['UIWindowSceneSessionRoleApplication']
        assert len(actual_configuration) == 1
        assert actual_configuration[0]['UISceneConfigurationName'] == 'PRO02 Original Editor Probe'
        assert actual_configuration[0]['UISceneDelegateClassName'] == 'PinkhaAnyOriginalEditorProbe.PreparedEditorProbeSceneDelegate'
        shutil.copy2(built_info, EVIDENCE / 'compiled-probe-Info.plist')
        result['compiledProbeInfoPlistSHA256'] = sha(built_info)
        result['sceneManifestCompiled'] = True
        host = built_info.parent
        verified_signature = command(['/usr/bin/codesign', '--verify', '--strict', str(host)])
        signature = subprocess.run(['/usr/bin/codesign', '-d', '-vv', str(host)], capture_output=True, text=True, timeout=15)
        assert signature.returncode == 0
        signature_description = signature.stdout + signature.stderr
        assert 'Signature=adhoc' in signature_description and 'Sealed Resources' in signature_description
        assert 'Info.plist=not bound' not in signature_description
        (EVIDENCE / 'probe-codesign.txt').write_text(signature_description)
        intermediate = PRODUCTS.parent / 'Intermediates.noindex/PinkhaAnyOriginalEditor.build/Debug-iphonesimulator/PinkhaAnyOriginalEditorProbe.build'
        simulated = intermediate / 'PinkhaAnyOriginalEditorProbe.app-Simulated.xcent'
        entitlement = plistlib.loads(simulated.read_bytes())
        identity = entitlement['application-identifier']
        assert isinstance(identity, str) and identity.endswith('.' + built['CFBundleIdentifier'])
        assert entitlement['keychain-access-groups'] == [identity]
        assert 'com.apple.security.application-groups' not in entitlement
        shutil.copy2(simulated, EVIDENCE / 'probe-Simulated.xcent')
        result['simulatorPrivateIdentity'] = {'applicationIdentifier': identity, 'keychainAccessGroups': entitlement['keychain-access-groups'], 'sourceTemplateSHA256': sha(ROOT / 'NativeApp/TestHost/NativeTestHost.entitlements'), 'packagedEntitlementsSHA256': sha(simulated), 'signatureDescriptionSHA256': sha(EVIDENCE / 'probe-codesign.txt'), 'bundleSignatureVerified': True}
        assert result['simulatorPrivateIdentity']['sourceTemplateSHA256'] == '7148596996a53442a38f2b73d5db5e47b072334ad0a27b874657d319f6a84406'
        result['privateIdentityPackagingRebuiltThisInvocation'] = 'ProcessProductPackaging' in log.read_text(errors='replace')
        result['privateIdentityProof'] = 'Actual unchanged compiled private identity and full bundle seal verified; prior exact R11/R12 packaging evidence retained'
        result['probeApplicationLaunched'] = False
        result['status'] = 'PASS_BUILD_FOR_TESTING_ONLY'
        result['sourceCompileAccepted'] = True
        result['phase'] = 'complete-compile-only'
    except BaseException as error:
        result['status'] = 'FAILED'
        result['errorType'] = type(error).__name__
        result['error'] = str(error)
        traceback.print_exc()
    finally:
        result['finishedUTC'] = utc()
        result['postflight'] = health()
        final_budget = budget.observe('final-receipt')
        result['finalOwnedDiskBudget'] = final_budget
        result['ownedBytesAfter'] = sum(final_budget.get('allocatedBytesByPath', {}).values())
        result['ownedGrowthBytes'] = final_budget.get('ownedGrowthBytes')
        if final_budget['state'] != 'WITHIN_ADMITTED_BOUNDS':
            result['status'] = 'FAILED'
            result['finalResourceRefusal'] = final_budget
        if process_result is not None:
            result['compileExitCode'] = process_result['exitCode']
        if compile_start is not None:
            result['compileSeconds'] = time.monotonic() - compile_start
        if log.is_file():
            result['compileLogSHA256'] = sha(log)
        try:
            result['sourceHEADAfter'] = command(['git', 'rev-parse', 'HEAD']).strip()
            result['trackedStatusAfter'] = command(['git', 'status', '--porcelain', '--untracked-files=no'])
            result['nativeLibrarySHA256After'] = sha(ROOT / 'Dependencies/ManagedMiddleware/Lib.xcframework/ios-arm64-simulator/Lib.framework/Lib')
            result['resolvedLockSHA256After'] = sha(ROOT / 'PinkhaAnyOriginalEditor.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved')
            result['currentInputVerificationAfter'] = verify_current_inventory(inventory)
            require(result['sourceHEADAfter'] == SOURCE and result['trackedStatusAfter'] == '' and
                    result['nativeLibrarySHA256After'] == NATIVE and result['resolvedLockSHA256After'] == LOCK,
                    'postflight-original-input-drift')
        except Exception as observation_error:
            result['postflightSourceObservationError'] = {'type': type(observation_error).__name__, 'message': str(observation_error)[:1200]}
            result['status'] = 'FAILED'
        result['remainingApprovedGrowthBytes'] = max(0, MAX_INCREMENT_BYTES - max(0, result.get('ownedGrowthBytes') or 0))
        drained = not result.get('ownedBuildStarted', False) or result.get('ownedDrainKnown', False)
        result['ownedPhaseDrained'] = drained
        result['remainingPhaseGrowthBytes'] = 0 if drained else None
        result['remainingGrowthState'] = 'TERMINAL_OWNED_PHASE_DRAINED' if drained else 'UNKNOWN_OWNED_PROCESS_RECONCILIATION_REQUIRED'
        result['newAllocationRequiresRootReview'] = True
        result['allocation'] = 'R16 one admitted build-only continuation; DATA8 requires separate root result review and Simulator admission'
        if result['status'] != 'PASS_BUILD_FOR_TESTING_ONLY':
            result['sourceCompileAccepted'] = False
        persist()
        lease.close()
        print(json.dumps({k: result.get(k) for k in ['status', 'phase', 'sourceCommit', 'compileExitCode', 'compileSeconds', 'error']}), flush=True)

if __name__ == '__main__':
    main()
