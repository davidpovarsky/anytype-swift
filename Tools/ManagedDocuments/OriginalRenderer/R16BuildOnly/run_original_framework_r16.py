#!/usr/bin/env python3
"""SOURCE ONLY: one root-admitted reconstruction of the original c629 build.

The historical main remains build-only. Its deadline-aware original ownership,
inventory and resource helpers are also reused by the closed complete UIKit
adapter. Only the two exact retained A2UI bodies may be restored after admission;
neither entry performs a source checkout, resolver, cleanup or native producer.
"""
from pathlib import Path, PurePosixPath
import argparse, datetime, fcntl, hashlib, json, os, platform, plistlib, pwd, resource, shutil, signal, stat, subprocess, time, traceback, zipfile

ROOT = Path('/Users/m1/builds/pro02-original-renderer-20261201')
BASE = Path('/Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor')
INPUT = BASE / 'original-framework-r17-input'
EVIDENCE = BASE / 'original-framework-r17'
PRODUCTS = Path('/Users/m1/caches/managed/derived/18941c25cfa2838a07d20239/Build/Products')
OLD = 'd3f71e4a607f5b11eae39903633780745a51bff4'
QUALIFIED = '17801ff59cb2b7a7979378de6439265ccbac9d8f'
SOURCE = 'c629be50c471258497f9f166a47d159beaf99486'
MANIFEST = '9f52d4265c1ff7ca6e859c2787a083d281728e1521fd6d631d0eedf70db20d19'
LOCK = '12a373f4654336df9a6d7f04535551db60b67f63273750e114fbaab2e12e9bb1'
NATIVE = 'e7c3a6e29d7b5a88fe9ab17ddb2290bde89db806d7efcdd30d304d04e5546756'
HANLIN_VERIFIER_SHA256 = 'd2675724bc9d3aa66ccd5a3a6d8ba2bc32405990636aad324886c026454b368c'
HANLIN_CONTRACT_SHA256 = 'ee17f604cbec9b93cad1a785d06281764a8ea0a935442f1dfb10a46190ee8ec1'
ENV = os.environ.copy()
ENV['CFFIXED_USER_HOME'] = '/Users/m1/validation/pinkha-managed-p1-a1076ca/package-home'
ENV['PINKHA_ANY_NATIVE_ARTIFACT'] = 'verified-unified-managed-v1'
ENV['GIT_OPTIONAL_LOCKS'] = '0'

# Explicit source bindings; original CLI defaults remain the retained c629 route.
PROJECT_DIRECTORY = 'PinkhaAnyOriginalEditor.xcodeproj'
NATIVE_LIBRARY_RELATIVE_PATH = 'Dependencies/ManagedMiddleware/Lib.xcframework/ios-arm64-simulator/Lib.framework/Lib'
ACTIVE_DEADLINE = None
OBSERVATION_ENV = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LC_ALL": "C"}
FINAL_RECEIPT_RESERVE_SECONDS = 15
MAX_DRAIN_SECONDS = 30
POST_DRAIN_OBSERVATION_SECONDS = 32


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def sha(path):
    require_time(ACTIVE_DEADLINE)
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for data in iter(lambda: stream.read(1 << 20), b''):
            require_time(ACTIVE_DEADLINE)
            h.update(data)
    require_time(ACTIVE_DEADLINE)
    return h.hexdigest()

def write(path, value):
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, indent=2) + '\n')
    temporary.replace(path)

def command(argv, timeout=30, cwd=ROOT):
    require_time(ACTIVE_DEADLINE)
    p = subprocess.run(argv, cwd=cwd, env=ENV, capture_output=True, text=True, timeout=bounded_timeout(ACTIVE_DEADLINE, timeout))
    require_time(ACTIVE_DEADLINE)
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
MAX_INCREMENT_BYTES = 6 * (1 << 30)
DERIVED = PRODUCTS.parents[1]
SOURCES = Path('/Users/m1/caches/managed/sources/18941c25cfa2838a07d20239')
PACKAGES = Path('/Users/m1/caches/managed/packages/77404701492c1775f316e0d0')
WORKSPACE_LOCK = Path('/Users/m1/.local/state/mac-storage/locks/76c6f45835e630794208a188.workspace.lock')
RETENTION_MARKER = DERIVED / '.storage-pin'
STORAGE_DELEGATE_SHA = '612cb6b337fb1d7dca01f2d9bf361cc7d6462c6297431c2717528918a20bc2b9'
A2UI_DEPENDENCY = '3ed9601862ecc78027e20ac80ad8b1b98a5d9079'
A2UI_GENERATOR_SHA = '4345dd46db23f9b60f26965aaea53bd284b0eaf5b28184bb2649f1f31dd8ea38'
A2UI_RESTORE_SHA = '300a674c0f61755c268f27917fcfb9e946d2671fe9451b37eb8e59422ffb45ab'
A2UI_MATERIALIZATION_SHA = 'cf35fb3f3cbc2d87cf6c91f12acd91b52e9c659c82c7c0f73bc75745b38ffb39'
A2UI_OUTPUTS = (
    {'name': 'GeneratedA2UIJSONSchemas.swift', 'target': 'A2UIJSON', 'bytes': 83366,
     'sha256': 'bbfa5901da00ec608aebeae9f8501a7b08025b51beb7a1f7bd9ccc0bfe3ca3ec'},
    {'name': 'GeneratedBasicCatalogComponents.swift', 'target': 'BasicCatalog', 'bytes': 103345,
     'sha256': '44d299b60ebbef0a5e5c11b91bcfbfd9135054f343f2aa0c1cf19deb72e3f0ec'},
)
def a2ui_destination(row):
    return DERIVED / 'Build/Intermediates.noindex/BuildToolPluginIntermediates/a2ui.output' / row['target'] / 'A2UISchemaGeneratorPlugin' / row['name']
RECONSTRUCTION_MISSING_PATHS = tuple(sorted([
    str(DERIVED / 'Build/Intermediates.noindex/XCBuildData/build.db'),
    str(DERIVED / 'Build/Intermediates.noindex/ProtobufMessages.build/Debug-iphonesimulator/ProtobufMessages-t.build/Objects-normal/arm64/ProtobufMessages.SwiftFileList'),
    str(DERIVED / 'Build/Intermediates.noindex/ProtobufMessages.build/Debug-iphonesimulator/ProtobufMessages-t.build/Objects-normal/arm64/ProtobufMessages.swiftmodule'),
    *(str(a2ui_destination(row)) for row in A2UI_OUTPUTS),
]))
RETAINED_CACHE_PINS = {
    str(PRODUCTS / 'Debug-iphonesimulator/ProtobufMessages.swiftmodule/arm64-apple-ios-simulator.swiftmodule'):
        (39796016, 'c7cb364ddaba425ba18033ebb01d791ee1518f78297a3b2378ae70d4c8b34696'),
    str(PRODUCTS / 'Debug/A2UISchemaGenerator'):
        (171168, A2UI_GENERATOR_SHA),
}
FRAMEWORK_BINARY = PRODUCTS / 'Debug-iphonesimulator/PinkhaAnyOriginalEditor.framework/PinkhaAnyOriginalEditor'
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


class OwnedDeadlineExpired(RuntimeError):
    pass


def require_time(deadline):
    if deadline is not None and time.monotonic() >= deadline:
        raise OwnedDeadlineExpired("owned-absolute-deadline-exhausted")


def bounded_timeout(deadline, maximum):
    if deadline is None:
        return maximum
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise OwnedDeadlineExpired("owned-absolute-deadline-exhausted")
    return min(maximum, remaining)


def earlier_deadline(first, second):
    return second if first is None else first if second is None else min(first, second)


def resources(budget, tracker, reason, maximum_rss, deadline=None):
    """Original bounded OS observations; only owned live PIDs enter RSS totals."""
    result = {"utc": utc(), "ownedDiskBudget": budget.observe(reason, deadline),
              "absoluteDeadlineMonotonic": deadline, "observationComplete": True}
    for name, argv in (
        ("memory", ["/usr/bin/memory_pressure", "-Q"]),
        ("swap", ["/usr/sbin/sysctl", "vm.swapusage"]),
    ):
        try:
            p = subprocess.run(argv, capture_output=True, text=True, timeout=bounded_timeout(deadline, 5),
                               env=OBSERVATION_ENV)
            require_time(deadline)
            result[name] = {"exit": p.returncode, "output": p.stdout[-1500:]}
        except Exception as error:
            result[name] = {"error": type(error).__name__}
            result["observationComplete"] = False
    result["ownedRSSBytes"] = 0
    if tracker is not None:
        try:
            _, live = tracker.observe(deadline)
            if live:
                pids = {r["pid"] for r in live}
                p = subprocess.run(["/bin/ps", "-o", "pid=,rss=", "-p",
                                    ",".join(str(n) for n in sorted(pids))],
                                   capture_output=True, text=True, timeout=bounded_timeout(deadline, 5),
                                   env=OBSERVATION_ENV)
                require_time(deadline)
                # A process may exit between identity and RSS observations.
                require(p.returncode in (0, 1), "owned-rss-observation-unavailable")
                seen = set()
                total = 0
                for line in p.stdout.splitlines():
                    require_time(deadline)
                    fields = line.split()
                    require(len(fields) == 2 and all(x.isdecimal() for x in fields),
                            "owned-rss-row-unparseable")
                    pid, rss = map(int, fields)
                    require(pid in pids and pid not in seen, "owned-rss-scope-changed")
                    seen.add(pid)
                    total += rss * 1024
                result["ownedRSSBytes"] = total
                result["ownedRSSPIDs"] = sorted(seen)
        except BaseException as error:
            result["ownedRSSObservationError"] = {"type": type(error).__name__, "message": str(error)[:1200]}
            result["observationComplete"] = False
    result["deadlineExpired"] = deadline is not None and time.monotonic() >= deadline
    result["maximumOwnedRSSBytes"] = maximum_rss
    return result


def require_resources(value):
    require(value.get("observationComplete", True) and not value.get("deadlineExpired", False),
            "resource-observation-incomplete-or-deadline-exhausted")
    require(value["ownedDiskBudget"]["state"] == "WITHIN_ADMITTED_BOUNDS",
            "owned-disk-observation-or-budget-refused")
    require(value["memory"].get("exit") == 0 and value["swap"].get("exit") == 0,
            "current-memory-or-swap-observation-unavailable")
    require(value["ownedRSSBytes"] <= value["maximumOwnedRSSBytes"],
            "owned-process-family-memory-ceiling-exceeded")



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
    require(a['schema'] == 'pro02-original-renderer-reconstruction-admission/1' and
            a['state'] == 'ROOT_ADMITTED_SINGLE_RECONSTRUCTION_BUILD_ONLY' and
            a['sourceCommit'] == SOURCE and a['runnerSHA256'] == sha(Path(__file__)) and
            a['workspace'] == str(ROOT) and a['derivedData'] == str(DERIVED) and
            a['mode'] == 'reconstruct-original-build-for-testing-only' and
            a['cacheRetentionMarkerApproved'] is True and
            a['directOriginalRouteApproved'] is True and
            a['originalWorkspaceLock'] == str(WORKSPACE_LOCK), 'source-draft-is-not-build-admission')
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
    read_pinned(a['retentionPolicyReview'])
    inventory = json.loads(read_pinned(a['currentInventory']))
    require(inventory['schema'] == 'pro02-original-renderer-reconstruction-current-inventory/2' and
            inventory['state'] == 'READ_ONLY_OBSERVED' and inventory['observerUID'] == 501 and
            inventory['sourceCommit'] == SOURCE and inventory['workspace'] == str(ROOT) and
            inventory['derivedData'] == str(DERIVED) and inventory['trackedStatus'] == '' and
            inventory['originalWorkspaceLock'] == str(WORKSPACE_LOCK),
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


def process_snapshot(deadline=None):
    # Only identity, parent/group, state and basename; never arguments or env.
    env = dict(OBSERVATION_ENV, LC_ALL='C')
    p = subprocess.run(['/bin/ps', '-axo', 'pid=,ppid=,pgid=,uid=,lstart=,stat=,comm='],
                       capture_output=True, text=True, timeout=bounded_timeout(deadline, 5), env=env)
    require_time(deadline)
    require(p.returncode == 0 and len(p.stdout.encode()) <= 4 * 1024 * 1024,
            'bounded-process-observation-unavailable')
    rows = {}
    for line in p.stdout.splitlines():
        require_time(deadline)
        f = line.split(None, 10)
        # Darwin can render unrelated system UIDs as signed decimal (for example -2).
        # Parsing is observation only; owned groups and descendants still require UID501.
        require(len(f) == 11 and all(x.isdecimal() for x in f[:3]) and
                (f[3].isdecimal() or (f[3].startswith('-') and f[3][1:].isdecimal())),
                'process-row-unparseable')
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
    def __init__(self, child, started_utc, deadline=None):
        self.child = child
        self.pgid = child.pid
        self.started = datetime.datetime.fromisoformat(started_utc).timestamp()
        self.known = {}
        self.observations = []
        self.actions = []
        self.origins = {}
        self.observation_count = 0
        self.omitted_observations = 0
        self.deadline = deadline
        require_time(deadline)
        require(os.getpgid(child.pid) == self.pgid, 'original-new-session-not-observed')

    def observe(self, deadline=None):
        deadline = earlier_deadline(self.deadline, deadline)
        require_time(deadline)
        rows = process_snapshot(deadline)
        live = {pid: rows[pid] for pid, old in self.known.items()
                if pid in rows and process_identity(rows[pid]) == process_identity(old)}
        # Popen's start_new_session is original ownership evidence for this group.
        for row in rows.values():
            require_time(deadline)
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
                require_time(deadline)
                if row['pid'] not in live and row['ppid'] in live:
                    require(row['uid'] == 501, 'owned-descendant-uid-changed')
                    live[row['pid']] = row
                    self.origins.setdefault(row['pid'], {'proof': 'observed-parent-chain',
                        'parent': live[row['ppid']]})
                    changed = True
        for pid, row in live.items():
            require_time(deadline)
            if pid in self.known and process_identity(self.known[pid]) != process_identity(row):
                raise RuntimeError('owned-pid-start-identity-changed')
            self.known.setdefault(pid, row)
        current = [x for x in live.values() if not x['state'].startswith('Z')]
        require_time(deadline)
        self.observation_count += 1
        observation = {'utc': utc(), 'live': current}
        if len(self.observations) >= 64:
            self.observations.pop(1)  # Keep first and final bounded observations; identities/origins are never dropped.
            self.omitted_observations += 1
        self.observations.append(observation)
        require(len(self.known) <= 2048 and len(current) <= 256, 'owned-process-receipt-bound')
        return rows, current

    def signal_live(self, sig, label, deadline=None):
        deadline = earlier_deadline(self.deadline, deadline)
        rows, live = self.observe(deadline)
        group = [x for x in live if x['pgid'] == self.pgid]
        if group:
            require(all(x['pid'] in self.known and
                        process_identity(x) == process_identity(self.known[x['pid']]) for x in group),
                    'unowned-session-member')
            try:
                require_time(deadline)
                os.killpg(self.pgid, sig)
                self.actions.append({'signal': label, 'processGroup': self.pgid, 'members': group})
            except ProcessLookupError:
                pass
        for old in live:
            require_time(deadline)
            if old['pgid'] == self.pgid:
                continue
            # An observed child may detach/reparent. It remains eligible only
            # while its retained PID+UID+start tuple still matches right now.
            current = process_snapshot(deadline).get(old['pid'])
            if current is None or process_identity(current) != process_identity(old):
                continue
            require(current['pid'] != os.getpid() and current['uid'] == 501,
                    'foreign-or-runner-process-refused')
            try:
                require_time(deadline)
                os.kill(current['pid'], sig)
                self.actions.append({'signal': label, 'retainedDescendant': current})
            except ProcessLookupError:
                pass

    def drain(self):
        # Both passes, every final identity snapshot, and sleeps consume ONE
        # absolute window. Expiry never triggers an extra confirming snapshot.
        began = time.monotonic()
        deadline = earlier_deadline(self.deadline, began + MAX_DRAIN_SECONDS)
        live = list(self.known.values())
        errors = []
        cleared = False
        try:
            require(self.deadline is not None, 'absolute-drain-deadline-required')
            require_time(deadline)
            for sig, end_offset, label in ((signal.SIGTERM, 20, 'TERM'), (signal.SIGKILL, 30, 'KILL')):
                until = min(deadline, began + end_offset)
                require_time(until)
                self.child.poll()
                _, live = self.observe(until)
                if not live:
                    cleared = self.child.returncode is not None
                    break
                self.signal_live(sig, label, until)
                while time.monotonic() < until:
                    self.child.poll()
                    _, live = self.observe(until)
                    if not live:
                        cleared = self.child.returncode is not None
                        break
                    remaining = until - time.monotonic()
                    if remaining > 0:
                        time.sleep(min(0.2, remaining))
                if cleared:
                    break
            if not cleared:
                require_time(deadline)
                self.child.poll()
                _, live = self.observe(deadline)
                cleared = not live and self.child.returncode is not None
        except BaseException as error:
            errors.append({'type': type(error).__name__, 'message': str(error)[:1200]})
            cleared = False
        expired = time.monotonic() >= deadline
        if expired:
            cleared = False
            if not errors:
                errors.append({'type': 'OwnedDeadlineExpired', 'message': 'Final drain observation deadline exhausted.'})
        return {'ownedGroupAndObservedDescendantsGone': cleared,
                'remaining': live, 'known': list(self.known.values()),
                'observations': self.observations, 'observationCount': self.observation_count,
                'omittedIntermediateObservations': self.omitted_observations,
                'origins': self.origins, 'actions': self.actions,
                'absoluteDeadlineMonotonic': deadline,
                'deadlineExpired': expired,
                'remainingIdentityUnresolved': not cleared,
                'errors': errors,
                'resourceHandbackEligible': cleared and not errors,
                'ownershipLimit': 'Original new session and directly observed descendant chains only; no daemon-name ownership inference'}


def load_hanlin_snapshot_verifier():
    """Load only the reviewed adjacent read-only verifier bytes; never a module path."""
    directory = Path(__file__).resolve().parent
    namespace = {"__name__": "pro02_hanlin_snapshot_verified_source"}
    rows = {}
    for name, expected_hash, maximum in (
            ("verify_hanlin_snapshot.py", HANLIN_VERIFIER_SHA256, 65536),
            ("hanlin-snapshot-inputs.json", HANLIN_CONTRACT_SHA256, 65536)):
        path = directory / name
        require(path.resolve() == path, "hanlin-shared-input-not-canonical")
        before = path.lstat()
        before_identity = (before.st_dev, before.st_ino, before.st_mode, before.st_uid,
                           before.st_gid, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
        require(stat.S_ISREG(before.st_mode) and before.st_uid == 501 and
                stat.S_IMODE(before.st_mode) & 0o022 == 0 and
                0 < before.st_size <= maximum, "hanlin-shared-input-owner-mode-bound")
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        try:
            opened = os.fstat(fd)
            require((opened.st_dev, opened.st_ino, opened.st_mode, opened.st_uid,
                     opened.st_gid, opened.st_size, opened.st_mtime_ns, opened.st_ctime_ns) ==
                    before_identity, "hanlin-shared-input-open-race")
            body = b""
            while len(body) <= maximum:
                chunk = os.read(fd, min(65536, maximum + 1 - len(body)))
                if not chunk:
                    break
                body += chunk
            after = os.fstat(fd)
        finally:
            os.close(fd)
        current = path.lstat()
        require(len(body) == before.st_size and hashlib.sha256(body).hexdigest() == expected_hash and
                (after.st_dev, after.st_ino, after.st_mode, after.st_uid, after.st_gid,
                 after.st_size, after.st_mtime_ns, after.st_ctime_ns) == before_identity and
                (current.st_dev, current.st_ino, current.st_mode, current.st_uid, current.st_gid,
                 current.st_size, current.st_mtime_ns, current.st_ctime_ns) == before_identity,
                "hanlin-shared-input-body-or-identity-drift")
        rows[name] = {"path": str(path), "bytes": len(body), "sha256": expected_hash,
                      "mode": stat.S_IMODE(before.st_mode)}
        if name == "verify_hanlin_snapshot.py":
            source = body
    # Executing these exact reviewed definitions writes no pyc and performs no
    # filesystem or process work. Actual reads occur only in verify_snapshot.
    exec(compile(source, str(directory / "verify_hanlin_snapshot.py"), "exec"), namespace)
    require(namespace["CONTRACT_SHA256"] == HANLIN_CONTRACT_SHA256,
            "hanlin-shared-contract-source-binding")
    return namespace["verify_snapshot"], rows

def verify_current_inventory(inventory, include_cache=False, *, snapshot_deadline, snapshot_phase):
    require(command(['git', 'rev-parse', 'HEAD']).strip() == SOURCE and
            command(['git', 'status', '--porcelain', '--untracked-files=no']) == '',
            'already-materialized-c629-required')
    files = inventory['sourceFiles']
    require(files and len(files) <= 20000 and len({x['path'] for x in files}) == len(files),
            'bounded-current-input-inventory-required')
    for row in files:
        verify_file_row(row, [ROOT])
    generated = json.loads((ROOT / (PROJECT_DIRECTORY + '/pro02-input.json')).read_text())
    minimum = {str(ROOT / x['path']) for x in generated['declaredInputFiles']}
    minimum |= {str(ROOT / PROJECT_DIRECTORY / x) for x in
                ['pro02-input.json', 'project.pbxproj', 'ProbeHost-Info.plist',
                 'project.xcworkspace/contents.xcworkspacedata',
                 'xcshareddata/xcschemes/PinkhaAnyOriginalEditor.xcscheme',
                 'project.xcworkspace/xcshareddata/swiftpm/Package.resolved']}
    minimum.add(str(ROOT / NATIVE_LIBRARY_RELATIVE_PATH))
    require(minimum <= {x['path'] for x in files}, 'declared-original-input-missing-from-inventory')
    pins = json.loads((ROOT / (PROJECT_DIRECTORY + '/project.xcworkspace/xcshareddata/swiftpm/Package.resolved')).read_text())['pins']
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
    delegate = '/Users/m1/.local/share/mac-storage/mac_storage.py'
    require(any(row['path'] == delegate and row['sha256'] == STORAGE_DELEGATE_SHA
                for row in routes), 'original-retention-and-lock-policy-source-drift')
    # A copied vendor snapshot has no current Git HEAD. Revalidate all actual
    # bodies now, independently of the previously observed inventory proof.
    recorded = inventory["hanlinSnapshot"]
    require(recorded["schema"] == "pro02-original-renderer-hanlin-snapshot-binding/1" and
            recorded["verifierSHA256"] == HANLIN_VERIFIER_SHA256 and
            recorded["contractSHA256"] == HANLIN_CONTRACT_SHA256,
            "reviewed-hanlin-snapshot-interface-required")
    verify_snapshot, loaded = load_hanlin_snapshot_verifier()
    snapshot = verify_snapshot(Path(loaded["hanlin-snapshot-inputs.json"]["path"]),
                               deadline=snapshot_deadline, phase=snapshot_phase)
    old_proof, current_proof = recorded["proof"], snapshot.proof
    require(old_proof["state"] == "CURRENT_SNAPSHOT_VERIFIED_NO_BUILD_ACCEPTANCE" and
            old_proof["metadataAndMembershipRechecked"] is True and
            old_proof["fileBodiesRehashedThisInvocation"] == 24098 and
            old_proof["actualBuildAccepted"] is False,
            "prior-hanlin-observation-not-complete")
    for key in ("root", "sourceCommit", "supplierRevision", "currentGitRevision",
                "sourceKind", "contractSHA256", "counts", "effectiveSnapshotSHA256",
                "observedSnapshotSHA256"):
        require(old_proof[key] == current_proof[key], "hanlin-current-closure-drift:" + key)
    if include_cache:
        verify_reconstruction_preimage(inventory)
    return {'sourceFiles': len(files), 'packageCheckouts': len(checkouts),
            'originalRouteFiles': len(routes), 'dependencyFiles': len(dependency_files),
            'reconstructionPreimageChecked': include_cache, 'hanlinSnapshot': current_proof,
            'hanlinSharedInputs': loaded}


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


def verify_marker_preimage(row):
    require(isinstance(row, dict) and row.get('path') == str(RETENTION_MARKER) and
            row.get('state') in ('absent', 'regular'), 'closed-retention-marker-preimage')
    if row['state'] == 'absent':
        require(set(row) == {'path', 'state'} and not RETENTION_MARKER.exists() and
                not RETENTION_MARKER.is_symlink(), 'retention-marker-preimage-changed')
    else:
        require(set(row) == {'path', 'state', 'bytes', 'sha256', 'mode'} and
                type(row['bytes']) is int and 0 <= row['bytes'] <= 65536,
                'bounded-existing-retention-marker')
        verify_file_row({k: row[k] for k in ('path', 'bytes', 'sha256', 'mode')}, [DERIVED])


def verify_reconstruction_preimage(inventory):
    pre = inventory['reconstructionPreimage']
    require(set(pre) == {'missingPaths', 'retainedFiles', 'retentionMarker'} and
            pre['missingPaths'] == list(RECONSTRUCTION_MISSING_PATHS),
            'exact-five-observed-missing-paths-required')
    for name in pre['missingPaths']:
        p = Path(name)
        require(p.resolve() == p and p.is_relative_to(DERIVED) and
                not p.exists() and not p.is_symlink(), 'missing-cache-preimage-changed:' + name)
    rows = pre['retainedFiles']
    require(isinstance(rows, list) and 3 <= len(rows) <= 256 and
            len({x['path'] for x in rows}) == len(rows), 'closed-retained-product-witnesses')
    by_path = {row['path']: row for row in rows}
    require((set(RETAINED_CACHE_PINS) | {str(FRAMEWORK_BINARY)}) <= set(by_path),
            'original-retained-product-witness-missing')
    for name, (size, digest) in RETAINED_CACHE_PINS.items():
        require(by_path[name]['bytes'] == size and by_path[name]['sha256'] == digest,
                'retained-original-product-identity-changed')
    for row in rows:
        verify_file_row(row, [DERIVED])
    verify_marker_preimage(pre['retentionMarker'])


def retain_original_cache(preimage, admission_sha):
    verify_marker_preimage(preimage)
    created = preimage['state'] == 'absent'
    if created:
        body = (json.dumps({'contract': 'pro02-original-renderer-cache-retention-v1',
            'sourceCommit': SOURCE, 'admissionSHA256': admission_sha, 'createdUTC': utc(),
            'purpose': 'Preserve original18941 intermediates and products for pending DATA8 and reuse',
            'releaseOwner': 'root explicit review; no automatic release or cleanup'},
            sort_keys=True, indent=2) + '\n').encode()
        fd = os.open(RETENTION_MARKER, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, 'wb') as stream:
            stream.write(body); stream.flush(); os.fsync(stream.fileno())
        require(RETENTION_MARKER.read_bytes() == body, 'retention-marker-write-readback')
    state = RETENTION_MARKER.lstat()
    require(stat.S_ISREG(state.st_mode) and state.st_uid == 501 and state.st_size <= 65536,
            'retention-marker-owner-or-shape')
    return {'path': str(RETENTION_MARKER), 'bytes': state.st_size, 'sha256': sha(RETENTION_MARKER),
            'mode': stat.S_IMODE(state.st_mode), 'createdThisInvocation': created,
            'retainedAfterTerminal': True, 'globalStorageConfigurationChanged': False,
            'originalPolicySHA256': STORAGE_DELEGATE_SHA}


def verify_cache_retention(row):
    verify_file_row({k: row[k] for k in ('path', 'bytes', 'sha256', 'mode')}, [DERIVED])
    require(row['path'] == str(RETENTION_MARKER) and row['retainedAfterTerminal'] is True,
            'retention-marker-scope-changed')


def ensure_owned_cache_parent(parent, created):
    require(parent.resolve() == parent and parent.is_relative_to(DERIVED),
            'generated-output-parent-escape')
    here = DERIVED
    for part in parent.relative_to(DERIVED).parts:
        here = here / part
        if not here.exists():
            require(not here.is_symlink(), 'generated-output-parent-link')
            here.mkdir(mode=0o700)
            created.append(str(here))
        state = here.lstat()
        require(here.resolve() == here and stat.S_ISDIR(state.st_mode) and state.st_uid == 501,
                'generated-output-parent-owner-or-kind')


def restore_exact_a2ui(result, persist):
    original = BASE / 'original-framework-r14-a2ui-restore'
    receipt_path = original / 'receipt.json'
    material_path = BASE / 'original-framework-a2ui-materialization-r1/receipt.json'
    require(sha(receipt_path) == A2UI_RESTORE_SHA and sha(material_path) == A2UI_MATERIALIZATION_SHA,
            'original-a2ui-restoration-provenance-changed')
    old, material = json.loads(receipt_path.read_text()), json.loads(material_path.read_text())
    require(old['status'] == 'PASS_EXACT_ORIGINAL_GENERATED_OUTPUTS_RESTORED' and
            old['dependencyCommit'] == material['dependencyCommit'] == A2UI_DEPENDENCY and
            old['generatorSHA256'] == material['originalBuiltGeneratorSHA256'] == A2UI_GENERATOR_SHA and
            old['inputFiles'] == material['inputFiles'] and len(old['inputFiles']) == 11,
            'original-a2ui-exact-input-join')
    dependency = SOURCES / 'checkouts/a2ui'
    require(dependency.resolve() == dependency and
            command(['git', 'rev-parse', 'HEAD'], cwd=dependency).strip() == A2UI_DEPENDENCY and
            command(['git', 'status', '--porcelain', '--untracked-files=no'], cwd=dependency) == '',
            'original-a2ui-checkout-changed')
    for name, row in old['inputFiles'].items():
        relative = PurePosixPath(name)
        require(not relative.is_absolute() and '..' not in relative.parts,
                'original-a2ui-input-path')
        path = dependency / name
        require(path.resolve() == path and path.is_file() and path.stat().st_uid == 501 and
                path.stat().st_size == row['bytes'] and sha(path) == row['sha256'],
                'original-a2ui-json-input-changed')
    for proof in old['sourceProof'].values():
        path = Path(proof['path'])
        require(path.resolve() == path and path.is_relative_to(dependency) and
                path.is_file() and path.stat().st_uid == 501 and sha(path) == proof['sha256'],
                'original-a2ui-plugin-or-generator-source-changed')
    generator = PRODUCTS / 'Debug/A2UISchemaGenerator'
    require(generator.resolve() == generator and generator.is_file() and
            generator.stat().st_uid == 501 and generator.stat().st_size == 171168 and
            sha(generator) == A2UI_GENERATOR_SHA, 'original-a2ui-generator-body-changed')
    require(sha(ROOT / (PROJECT_DIRECTORY + '/project.xcworkspace/xcshareddata/swiftpm/Package.resolved')) == LOCK and
            sha(ROOT / NATIVE_LIBRARY_RELATIVE_PATH) == NATIVE,
            'original-lock-or-native-changed-before-restoration')
    outputs = {item['output']['path']: item['output'] for item in old['commands']}
    require(set(outputs) == {str(a2ui_destination(row)) for row in A2UI_OUTPUTS},
            'exact-two-original-generated-destinations')
    bodies = []
    for row in A2UI_OUTPUTS:
        dest = a2ui_destination(row)
        recorded = outputs[str(dest)]
        require(recorded['bytes'] == row['bytes'] and recorded['sha256'] == row['sha256'],
                'original-generated-output-identity')
        source = original / row['name']
        require(source.resolve() == source and source.is_file() and source.stat().st_uid == 501 and
                source.stat().st_size == row['bytes'], 'retained-original-generated-body-missing')
        body = source.read_bytes()
        require(len(body) == row['bytes'] and hashlib.sha256(body).hexdigest() == row['sha256'] and
                dest.resolve() == dest and not dest.exists() and not dest.is_symlink(),
                'generated-output-body-or-absent-preimage-changed')
        bodies.append((row, source, dest, body))
    report = {'contract': 'pro02-original-renderer-two-body-restoration-v1',
        'state': 'RESTORING_EXACT_RETAINED_BODIES', 'sourceCommit': SOURCE,
        'originalReceipt': {'path': str(receipt_path), 'sha256': A2UI_RESTORE_SHA},
        'originalSourceCommit': old['sourceCommit'], 'dependencyCommit': A2UI_DEPENDENCY,
        'generatorSHA256': A2UI_GENERATOR_SHA, 'verifiedJSONInputCount': 11,
        'generatorInvocations': 0, 'compilerInvocations': 0, 'sourceOrLockWrites': 0,
        'restoredBytes': 0, 'createdDirectories': [], 'entries': []}
    result['exactGeneratedRestore'] = report
    write(EVIDENCE / 'exact-generated-restoration.json', report); persist()
    try:
        for row, source, dest, body in bodies:
            entry = {'source': str(source), 'destination': str(dest), 'bytes': row['bytes'],
                     'sha256': row['sha256'], 'preState': 'ABSENT', 'state': 'COPY_ENTERED'}
            report['entries'].append(entry)
            write(EVIDENCE / 'exact-generated-restoration.json', report); persist()
            ensure_owned_cache_parent(dest.parent, report['createdDirectories'])
            fd = os.open(dest, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            with os.fdopen(fd, 'wb') as stream:
                stream.write(body); stream.flush(); os.fsync(stream.fileno())
            require(dest.resolve() == dest and dest.stat().st_size == row['bytes'] and
                    sha(dest) == row['sha256'], 'exact-generated-restoration-readback')
            entry.update(state='EXACT_BODY_RESTORED', mode=stat.S_IMODE(dest.stat().st_mode))
            report['restoredBytes'] += len(body)
            result['generatedRestoreBytes'] = report['restoredBytes']
            write(EVIDENCE / 'exact-generated-restoration.json', report); persist()
        require(report['restoredBytes'] == 186711 and len(report['entries']) == 2,
                'exact-generated-restoration-total')
        report['state'] = 'PASS_EXACT_TWO_RETAINED_BODIES_RESTORED'
        write(EVIDENCE / 'exact-generated-restoration.json', report); persist()
        return report
    except BaseException as error:
        report['state'] = 'FAILED_PARTIAL_RESTORATION_RETAINED'
        report['failureType'] = type(error).__name__
        write(EVIDENCE / 'exact-generated-restoration.json', report); persist()
        raise


def wait_owned_build(argv, log, result, budget, allowed_foreign, *,
                     maximum_work_seconds=1800, role='build',
                     work_reserve_seconds=DRAIN_RESERVE_SECONDS, stop=None):
    """One closed original phase; original534 absolute drain semantics."""
    require(role in ('resolve', 'build', 'test', 'preflight', 'postflight'), 'closed-original-phase-required')
    limit = {'resolve': 300, 'build': 1800, 'test': 900, 'preflight': 180, 'postflight': 180}[role]
    require(0 < maximum_work_seconds <= limit and work_reserve_seconds >= DRAIN_RESERVE_SECONDS,
            'original-phase-work-or-drain-bound')
    absolute_deadline = budget.absolute_deadline
    observation_deadline = absolute_deadline - FINAL_RECEIPT_RESERVE_SECONDS
    child = tracker = None
    errors, samples = [], []
    timed_out = False
    phase_began = time.monotonic()
    command_began = None
    if stop is None:
        stop = {'signal': None}
    old_handlers = {}
    previous_drains_known = result.get('ownedDrainKnown', True)

    def receive(sig, frame):
        if stop['signal'] is None:
            stop['signal'] = sig
            signal.alarm(0)

    def sample(reason):
        deadline = min(observation_deadline, time.monotonic() + POST_DRAIN_OBSERVATION_SECONDS)
        require_time(deadline)
        rows = process_snapshot(deadline)
        owned = tracker.known if tracker is not None else {}
        foreign = [x for x in build_rows(rows) if x['pid'] not in owned or
                   process_identity(x) != process_identity(owned[x['pid']])]
        require(all(process_identity(x) in allowed_foreign for x in foreign),
                'new-unreviewed-peer-build-phase')
        value = resources(budget, tracker, reason, budget.maximum_rss, deadline)
        samples.append(value)
        require_resources(value)
        require_time(deadline)
        result['lastResourceObservation'] = value
        result['ownedGrowthBytes'] = value['ownedDiskBudget'].get('ownedGrowthBytes')
        write(EVIDENCE / 'result.json', result)

    try:
        for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP, signal.SIGALRM):
            old_handlers[sig] = signal.signal(sig, receive)
        sample('before-owned-' + role)
        require(stop['signal'] is None, 'cancelled-before-original-phase')
        remaining = absolute_deadline - time.monotonic() - work_reserve_seconds
        maximum = min(maximum_work_seconds, remaining)
        require(maximum > 0, 'owned-deadline-exhausted-before-original-phase')
        require(role not in result.get('roleInvocations', {}), 'original-phase-may-not-be-retried')
        with log.open('xb') as stream:
            started = utc()
            command_began = time.monotonic()
            child = subprocess.Popen(argv, cwd=ROOT, env=ENV, stdin=subprocess.DEVNULL,
                                     stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
            result.setdefault('roleInvocations', {})[role] = {
                'pid': child.pid, 'startedUTC': started, 'commandTimeoutSeconds': maximum}
            result['ownedDrainKnown'] = False
            if role == 'build':
                result['ownedBuildStarted'] = True
                result['compilePID'] = child.pid
                result['compileStartedUTC'] = started
                result['buildInvocations'] = result.get('buildInvocations', 0) + 1
            elif role == 'test':
                result['ownedTestStarted'] = True
                result['testPID'] = child.pid
                result['testStartedUTC'] = started
                result['testInvocations'] = result.get('testInvocations', 0) + 1
            elif role == 'resolve':
                result['resolverInvocations'] = result.get('resolverInvocations', 0) + 1
            else:
                result['verificationInvocations'] = result.get('verificationInvocations', 0) + 1
            tracker = OwnedBuildProcesses(child, started, observation_deadline)
            tracker.observe()
            result['ownedProcessGroup'] = child.pid
            write(EVIDENCE / 'result.json', result)
            next_resource = time.monotonic() + 10
            while True:
                tracker.observe()
                code = child.poll()
                if stop['signal'] is not None:
                    raise RuntimeError('owned-controller-stop-requested:' + str(stop['signal']))
                if time.monotonic() - command_began > maximum:
                    timed_out = True
                    raise RuntimeError('bounded-original-phase-timeout:' + role)
                if code is not None:
                    break
                if time.monotonic() >= next_resource:
                    sample('during-owned-' + role)
                    next_resource = time.monotonic() + 10
                time.sleep(1)
            stream.flush(); os.fsync(stream.fileno())
    except BaseException as error:
        errors.append({'stage': 'owned-' + role, 'type': type(error).__name__,
                       'message': str(error)[:1200]})
    finally:
        drain = {'ownedGroupAndObservedDescendantsGone': child is None,
                 'remaining': [], 'actions': [], 'errors': [],
                 'resourceHandbackEligible': child is None}
        if tracker is not None:
            drain = tracker.drain()
        elif child is not None:
            drain.update(ownedGroupAndObservedDescendantsGone=False,
                         resourceHandbackEligible=False, remainingIdentityUnresolved=True)
            errors.append({'stage': 'owned-drain', 'type': 'IdentityUnavailable',
                           'message': 'Original child exists without verified identity; no PID/name fallback.'})
        try:
            sample('after-owned-' + role + '-drain')
        except BaseException as error:
            errors.append({'stage': 'post-drain-observation', 'type': type(error).__name__,
                           'message': str(error)[:1200]})
        for sig, handler in old_handlers.items():
            signal.signal(sig, handler)
        result['ownedDrainKnown'] = previous_drains_known and drain['ownedGroupAndObservedDescendantsGone']
        result.setdefault('ownedPhaseDrains', {})[role] = drain
        result['ownedProcessDrain'] = drain
        receipt = {'schema': 'pro02-original-renderer-owned-phase/1', 'role': role,
            'command': argv, 'pid': child.pid if child is not None else None,
            'processGroup': tracker.pgid if tracker is not None else None,
            'exitCode': child.poll() if child is not None else None,
            'seconds': time.monotonic() - phase_began, 'timedOut': timed_out,
            'controllerSignal': stop['signal'], 'errors': errors, 'drain': drain,
            'absoluteDeadlineMonotonic': absolute_deadline,
            'resourceSamples': samples, 'logPath': str(log),
            'logHashPendingOwnedPostflight': True}
        write(EVIDENCE / ('owned-' + role + '-process.json'), receipt)
    return receipt

class OwnedDiskBudget:
    """One allocation baseline for the exact original cache paths and fresh evidence."""
    def __init__(self, reservation, evidence, candidates=None, charge_in_full=None, absolute_deadline=None):
        candidates = [DERIVED, SOURCES, PACKAGES, evidence] if candidates is None else candidates
        charge_in_full = [evidence] if charge_in_full is None else charge_in_full
        self.maximum_rss = reservation["memoryForecastBytes"]
        self.deadline = datetime.datetime.fromisoformat(reservation['deadlineUTC']).timestamp()
        self.absolute_deadline = (time.monotonic() + self.deadline - time.time()
                                  if absolute_deadline is None else absolute_deadline)
        self.cap = reservation['incrementalDiskBytes']
        self.floor = reservation['systemMarginBytes'] + reservation['remainingPeerGrowthBytes']
        self.evidence = evidence
        self.charge_in_full = set(str(p) for p in charge_in_full)
        self.paths = []
        for p in candidates:
            if any(p == kept or kept in p.parents for kept in self.paths):
                continue
            self.paths = [kept for kept in self.paths if p not in kept.parents]
            self.paths.append(p)
        self.baseline = None

    def observe(self, reason, deadline=None):
        # Measurement failure is DATA retained in the receipt. It cannot escape
        # a caller's finally and erase an earlier process error or violation.
        result = {'reason': reason, 'atUTC': utc(), 'incrementalDiskBytes': self.cap,
                  'systemAndPeerFloorBytes': self.floor, 'receiptReserveBytes': RECEIPT_RESERVE_BYTES,
                  'scopedPaths': [str(p) for p in self.paths]}
        try:
            deadline = earlier_deadline(self.absolute_deadline, deadline)
            require_time(deadline)
            require(all(p.resolve() == p and p.is_dir() and p.stat().st_uid == 501 for p in self.paths),
                    'owned-budget-path-missing-symlink-or-owner-change')
            output = subprocess.check_output(['/usr/bin/du', '-sk', *(str(p) for p in self.paths)],
                text=True, stderr=subprocess.PIPE, timeout=bounded_timeout(deadline, MEASUREMENT_TIMEOUT))
            require_time(deadline)
            current = {}
            for line in output.splitlines():
                require_time(deadline)
                count, path = line.split('\t', 1)
                require(count.isdecimal() and path in result['scopedPaths'] and path not in current,
                        'owned-budget-du-output-mismatch')
                current[path] = int(count) * 1024
            require(set(current) == set(result['scopedPaths']), 'owned-budget-incomplete-measurement')
            if self.baseline is None:
                self.baseline = dict(current)
                # New source/input/evidence paths are charged in full, including
                # their initial allocation and every output written later.
                for path in self.charge_in_full:
                    require(path in current, 'fully-charged-path-not-in-deduplicated-scope')
                    self.baseline[path] = 0
            free = shutil.disk_usage('/System/Volumes/Data').free
            require_time(deadline)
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
    require(all(p.resolve() == p and p.is_dir() and p.stat().st_uid == 501
                for p in (ROOT, BASE, DERIVED, SOURCES, PACKAGES)),
            'original-canonical-workspace-and-caches-required')
    lock_fd = os.open(BASE / 'original-framework-compile.lock', os.O_RDWR | os.O_NOFOLLOW)
    require(os.fstat(lock_fd).st_uid == 501 and stat.S_ISREG(os.fstat(lock_fd).st_mode),
            'original-owner-lock-required')
    lease = os.fdopen(lock_fd, 'r+')
    fcntl.flock(lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
    workspace_lease = None
    try:
        require(WORKSPACE_LOCK.resolve() == WORKSPACE_LOCK, 'canonical-original-workspace-lock')
        workspace_fd = os.open(WORKSPACE_LOCK, os.O_RDWR | os.O_NOFOLLOW)
        workspace_lease = os.fdopen(workspace_fd, 'r+')
        state = os.fstat(workspace_lease.fileno())
        require(stat.S_ISREG(state.st_mode) and state.st_uid == 501,
                'original-shared-workspace-lock-owner')
        fcntl.flock(workspace_lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
        EVIDENCE.mkdir(mode=0o700)
    except BaseException:
        if workspace_lease is not None:
            workspace_lease.close()
        lease.close()
        raise
    budget = OwnedDiskBudget(admission['reservation'], EVIDENCE)
    process_result = None
    compile_start = None
    log = EVIDENCE / 'compile.log'
    result = {'schema': 'pro02-original-renderer-apple-build/3', 'status': 'RUNNING', 'phase': 'preflight', 'sourceCommit': SOURCE, 'previousSourceCommit': SOURCE, 'historicalR15Predecessor': OLD, 'nativeSourceCommit': 'd5279d963e2ae43d554956981fd7e484e19bdfe4', 'nativeLibrarySHA256': NATIVE, 'runnerPID': os.getpid(), 'runnerSHA256': sha(Path(__file__)), 'startedUTC': utc(), 'testCount': 0, 'simulatorInvocations': 0, 'nativeBuildInvocations': 0, 'originalRendererUIAccepted': False, 'nativeRuntimeAccepted': False, 'preflight': health(), 'admissionSHA256': admission_sha, 'sourceWrites': 0, 'resolverInvocations': 0, 'continuationOfR15': False, 'reconstructionAfterMissingIntermediates': True, 'originalR16SourcePlan': '63839b395350f8ef0f498ecc65b3c3115f227495', 'maintenanceInvocations': 0, 'syntheticStorageLeasesCreated': 0, 'generatedRestoreBytes': 0}
    def persist():
        write(EVIDENCE / 'result.json', result)
    persist()
    try:
        assert command(['git', 'rev-parse', 'HEAD']).strip() == SOURCE
        assert command(['git', 'status', '--porcelain', '--untracked-files=no']) == ''
        result['currentInputVerificationBefore'] = verify_current_inventory(inventory, include_cache=True,
            snapshot_deadline=time.monotonic() + max(0.0, budget.deadline - time.time() - DRAIN_RESERVE_SECONDS),
            snapshot_phase='build-entry')
        initial_budget = budget.observe('reconstruction-baseline-before-any-restore')
        expected_allocated = inventory['ownedAllocatedBytesByPath']
        require(set(expected_allocated) == {str(DERIVED), str(SOURCES), str(PACKAGES)} and
                all(type(n) is int and n >= 0 for n in expected_allocated.values()) and
                initial_budget['state'] == 'WITHIN_ADMITTED_BOUNDS' and
                all(initial_budget['allocatedBytesByPath'][p] == n for p, n in expected_allocated.items()),
                'original-cache-baseline-drift')
        result['resourceBaseline'] = initial_budget
        result['actualOwnerLocks'] = [str(BASE / 'original-framework-compile.lock'), str(WORKSPACE_LOCK)]
        persist()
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
        # Restoration is an admitted cache write, never a source/package update.
        # Establish the retention marker before restoring the exact original bodies.
        result['cacheRetention'] = retain_original_cache(inventory['reconstructionPreimage']['retentionMarker'], admission_sha)
        persist()
        result['phase'] = 'exact-two-body-restore'
        result['exactGeneratedRestore'] = restore_exact_a2ui(result, persist)
        result['generatedRestoreBytes'] = result['exactGeneratedRestore']['restoredBytes']
        require_resource_observation(observed_resources(health, budget, 'after-exact-two-body-restore'))
        result['phase'] = 'preflight-after-exact-restoration'
        persist()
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
        result['phase'] = 'verify-already-materialized-original-source'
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
        write(EVIDENCE / 'reconstruction-input-verification.json', {'schema': 'pro02-original-renderer-reconstruction-input/1',
            'sourceCommit': SOURCE, 'transferSHA256': MANIFEST, 'resolvedLockSHA256': LOCK,
            'originalProjectSHA256': original_project_sha, 'targetSettings': target_settings,
            'retainedMaterializationSHA256': R15_MATERIALIZATION_SHA, 'sourceOrProjectWrites': 0})
        shutil.copy2(lock, EVIDENCE / 'Package.resolved')
        result['materializationSHA256'] = R15_MATERIALIZATION_SHA
        result['sourceDelta'] = transfer['sourceDelta']
        result['resolvedLockSHA256'] = LOCK
        result['phase'] = 'reconstruct-original-build-for-testing'
        argv = ['/usr/bin/xcodebuild', '-project', 'PinkhaAnyOriginalEditor.xcodeproj',
                '-scheme', 'PinkhaAnyOriginalEditor', '-configuration', 'Debug',
                '-destination', 'generic/platform=iOS Simulator', '-jobs', '1',
                'ARCHS=arm64', 'ONLY_ACTIVE_ARCH=YES', 'IPHONEOS_DEPLOYMENT_TARGET=27.0',
                '-disableAutomaticPackageResolution', '-resultBundlePath',
                str(EVIDENCE / 'OriginalRendererBuild-r17-reconstruction.xcresult'), 'build-for-testing',
                '-derivedDataPath', str(DERIVED), '-clonedSourcePackagesDirPath', str(SOURCES),
                '-packageCachePath', str(PACKAGES)]
        result['buildRoute'] = {'kind': 'original-direct-xcodebuild-with-both-existing-locks',
            'originalStorageDelegateSHA256': STORAGE_DELEGATE_SHA,
            'originalRouteReceipt': 'retained-r15-managed_build',
            'derived': str(DERIVED), 'sources': str(SOURCES), 'packages': str(PACKAGES),
            'storageMaintenanceInvoked': False, 'managedLeaseCreated': False}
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
        for row in A2UI_OUTPUTS:
            require(a2ui_destination(row).stat().st_size == row['bytes'] and
                    sha(a2ui_destination(row)) == row['sha256'],
                    'original-generated-output-drift-after-build')
        verify_cache_retention(result['cacheRetention'])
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
            result['currentInputVerificationAfter'] = verify_current_inventory(inventory,
                snapshot_deadline=time.monotonic() + max(0.0, budget.deadline - time.time() - DRAIN_RESERVE_SECONDS),
                snapshot_phase='final-source-check')
            if 'cacheRetention' in result:
                verify_cache_retention(result['cacheRetention'])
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
        result['allocation'] = 'One admitted 6GiB-ceiling original reconstruction; completion not forecast. DATA8 requires separate root result review and Simulator admission'
        if result['status'] != 'PASS_BUILD_FOR_TESTING_ONLY':
            result['sourceCompileAccepted'] = False
        try:
            persist()
            print(json.dumps({k: result.get(k) for k in ['status', 'phase', 'sourceCommit', 'compileExitCode', 'compileSeconds', 'error']}), flush=True)
        finally:
            # The narrow retention marker remains for DATA8/reuse and root review.
            workspace_lease.close()
            lease.close()

if __name__ == '__main__':
    main()

