"""Prepare three authentic, unconfigured SDK runner payloads; no activation."""
import argparse
import contextlib
import datetime
import fcntl
import hashlib
import json
import os
import pathlib
import signal
import stat
import subprocess
import sys
import tarfile
import time

P = pathlib.Path
MAC_OWNER_ROOT = P('/Users/m1')
PLAN_SHA256 = '317a011721a8ebd645c53eae40e137587aba2056702152d1d84c69f4ce0b00f9'
ARCHIVE = P('/Users/m1/actions-runner-anytype/actions-runner-osx-arm64-2.338.2.tar.gz')
ROOT = P('/Users/m1/builds/otzaria-original-sdk-runner-20261130')
EVIDENCE = P('/Users/m1/builds/otzaria-system-integration-20261130/verification/sdk-runner-payload-preparation-20261130')
ROLES = ('debug', 'iphoneos', 'iphonesimulator')
FORBIDDEN = {'.runner', '.credentials', '.credentials_rsaparams', '.env', '.path',
             '_work', '_diag', 'OWNER.json', 'config', '.git'}


def need(condition, message):
    if not condition:
        raise RuntimeError(message)


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode()


def digest(stream):
    h = hashlib.sha256()
    for block in iter(lambda: stream.read(8 * 1024 * 1024), b''):
        h.update(block)
    return h.hexdigest()


def identity(s):
    return {'device': s.st_dev, 'inode': s.st_ino, 'mode': s.st_mode,
            'uid': s.st_uid, 'gid': s.st_gid, 'bytes': s.st_size,
            'mtimeNS': str(s.st_mtime_ns), 'ctimeNS': str(s.st_ctime_ns),
            'nlink': s.st_nlink, 'blocks512': s.st_blocks}


def physical(path, missing=False):
    path = P(path)
    need(path.is_absolute() and '..' not in path.parts, 'Non-absolute or traversing path')
    current = P(path.anchor)
    for i, part in enumerate(path.parts[1:]):
        current /= part
        try:
            s = current.lstat()
        except FileNotFoundError:
            need(missing, 'Required physical path is absent: ' + str(current))
            return path
        need(not stat.S_ISLNK(s.st_mode), 'Unexpected path alias: ' + str(current))
        if i < len(path.parts) - 2:
            need(stat.S_ISDIR(s.st_mode), 'Non-directory path ancestor')
    return path


def syncdir(path):
    fd = os.open(str(path), os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def save_json(path, value, replace=False):
    path = pathlib.Path(path)
    payload = (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=True) + '\n').encode()
    destination = path.with_suffix(path.suffix + '.tmp') if replace else path
    with destination.open('xb') as out:
        out.write(payload)
        out.flush()
        os.fsync(out.fileno())
    if replace:
        os.replace(destination, path)
    directory = os.open(path.parent, os.O_RDONLY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)
    return hashlib.sha256(payload).hexdigest()


@contextlib.contextmanager
def maintenance_locks():
    # Same paths, acquisition order and bounded contention semantics as the
    # existing reviewed Hanlin archive controller. No lock substitution.
    end = time.monotonic() + 120
    while True:
        held = []
        try:
            for relative in ('.local/state/mac-storage/maintenance.lock',
                             'caches/.scaleway-cache-maintenance.lock'):
                handle = (MAC_OWNER_ROOT / relative).open('a')
                held.append(handle)
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            break
        except BlockingIOError:
            for handle in held:
                handle.close()
            if time.monotonic() >= end:
                raise TimeoutError('existing maintenance owner retained the shared locks')
            time.sleep(2)
        except BaseException:
            for handle in held:
                handle.close()
            raise
    try:
        yield
    finally:
        for handle in reversed(held):
            handle.close()


def stop(children):
    def alive(group):
        try:
            os.killpg(group, 0)
            return True
        except ProcessLookupError:
            return False
    groups = [child.pid for child in children]
    # These are the distinct sessions/groups created by this controller. A
    # leader exiting does not release descendants that still own pipe ends.
    for child in children:
        try:
            os.killpg(child.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    deadline = time.monotonic() + 10
    while any(alive(group) for group in groups) and time.monotonic() < deadline:
        for child in children:
            child.poll()
        time.sleep(0.1)
    for child in children:
        try:
            os.killpg(child.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    unjoined = []
    for child in children:
        try:
            child.wait(timeout=5)
        except subprocess.TimeoutExpired:
            unjoined.append(child.pid)
    deadline = time.monotonic() + 5
    while any(alive(group) for group in groups) and time.monotonic() < deadline:
        time.sleep(0.1)
    return {'ownedGroups': groups, 'remainingGroups': [group for group in groups if alive(group)],
        'unjoinedChildPIDs': unjoined}


def free_bytes():
    p = subprocess.run(['/bin/df', '-k', '/System/Volumes/Data'], capture_output=True,
                       text=True, check=True, timeout=10)
    return int(p.stdout.splitlines()[-1].split()[3]) * 1024


def safe_name(name):
    while name.startswith('./'):
        name = name[2:]
    if name in ('', '.'):
        return '.'
    parts = name.rstrip('/').split('/')
    need(not name.startswith('/') and '\\' not in name and
         not any(x in ('', '.', '..') for x in parts) and
         not any(ord(c) < 32 for c in name), 'Non-canonical archive member')
    need(parts[0] not in FORBIDDEN, 'Runner configuration is not an official payload input')
    return '/'.join(parts)


def link_target(name, target):
    need(not target.startswith('/') and '\\' not in target, 'Absolute archive link')
    parts = []
    for part in (P(name).parent / target).parts:
        if part == '..':
            need(parts, 'Archive link escapes its role')
            parts.pop()
        elif part != '.':
            parts.append(part)
    return '/'.join(parts)


def archive_manifest(stream, check=lambda: None):
    stream.seek(0)
    manifest = {}
    with tarfile.open(fileobj=stream, mode='r:gz') as archive:
        for member in archive:
            name = safe_name(member.name)
            need(name not in manifest and len(manifest) < 12000, 'Duplicate or excessive archive members')
            row = {'mode': member.mode & 0o7777}
            need(not row['mode'] & 0o7000, 'Special permission bits are not admitted')
            if member.isfile():
                with archive.extractfile(member) as source:
                    row.update(type='file', bytes=member.size, sha256=digest(source))
            elif member.isdir():
                row['type'] = 'directory'
            elif member.issym():
                row.update(type='symlink', target=member.linkname)
                link_target(name, member.linkname)
            else:
                raise RuntimeError('Archive hard links or special nodes are not admitted')
            manifest[name] = row
            if len(manifest) % 64 == 0:
                check()
    need(manifest.get('.', {}).get('type') == 'directory', 'Missing authentic archive root')
    for name, row in manifest.items():
        for parent in P(name).parents:
            key = parent.as_posix()
            need(manifest.get(key, {}).get('type') == 'directory', 'Missing or aliased member parent')
        if row['type'] == 'symlink':
            target = link_target(name, row['target'])
            need(manifest.get(target, {}).get('type') in ('file', 'directory'), 'Link target is not an authentic internal member')
    return manifest


def walk_nodes(root, maximum=36000):
    if not os.path.lexists(root):
        return []
    physical(root)
    rows = []
    def fail(error):
        raise error
    for folder, dirs, files in os.walk(root, followlinks=False, onerror=fail):
        paths = [P(folder), *(P(folder) / name for name in files),
                 *(P(folder) / name for name in dirs if (P(folder) / name).is_symlink())]
        for path in paths:
            need(len(rows) < maximum, 'Owned scope exceeds the bounded entry inventory')
            rows.append((path, path.lstat()))
    return rows


def payload_manifest(root, check=lambda: None):
    result, ids = {}, {}
    for index, (path, before) in enumerate(walk_nodes(root, 12000)):
        name = path.relative_to(root).as_posix()
        row = {'mode': stat.S_IMODE(before.st_mode)}
        if stat.S_ISREG(before.st_mode):
            need(before.st_nlink == 1, 'Materialized payload has a foreign hard link')
            with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), 'rb') as source:
                need(identity(os.fstat(source.fileno())) == identity(before), 'Opened role file changed')
                row.update(type='file', bytes=before.st_size, sha256=digest(source))
                need(identity(os.fstat(source.fileno())) == identity(before), 'Role bytes changed while hashing')
        elif stat.S_ISDIR(before.st_mode):
            row['type'] = 'directory'
        elif stat.S_ISLNK(before.st_mode):
            row.update(type='symlink', target=os.readlink(path))
        else:
            raise RuntimeError('Role contains a special node')
        need(identity(path.lstat()) == identity(before), 'Role name identity changed')
        result[name], ids[name] = row, identity(before)
        if index % 64 == 0:
            check()
    return result, ids


def owners_clear():
    refs = (str(ARCHIVE), str(ROOT), str(EVIDENCE))
    process = subprocess.run(['/bin/ps', '-axo', 'pid=,args='], capture_output=True,
                             text=True, check=True, timeout=10)
    for line in process.stdout.splitlines():
        parts = line.split(None, 1)
        if len(parts) == 2 and int(parts[0]) != os.getpid():
            need(not any(ref in parts[1] for ref in refs), 'Another process refers to the exact source/destination scope')
    leases = MAC_OWNER_ROOT / '.local/state/mac-storage/leases'
    if leases.exists():
        files = list(leases.iterdir())
        need(len(files) <= 128, 'Lease inventory exceeds its bound')
        for file in files:
            need(file.is_file() and not file.is_symlink() and file.stat().st_size <= 1024**2, 'Unreviewed lease entry')
            raw = file.read_bytes()
            need(not any(ref.encode() in raw for ref in refs), 'An existing lease refers to this operation scope')
    p = subprocess.run(['/usr/sbin/lsof', '-nP', '-Fpn', str(ARCHIVE)],
                       capture_output=True, text=True, timeout=20)
    need(p.returncode == 1 and not p.stdout and not p.stderr, 'Exact source archive is open or its check was inconclusive')


class Preparation:
    def __init__(self, plan, stream, started=None):
        self.plan, self.stream = plan, stream
        self.start = time.monotonic() if started is None else started
        self.deadline = self.start + plan['maximumSeconds'] - plan['settlementReserveSeconds']
        self.child = None
        self.owns_root = self.owns_evidence = False
        self.minimum_free = None
        self.maximum_payload = self.maximum_proof = 0
        self.result = {'schema': 'otzaria.original-sdk-runner-payload-result/1',
                       'planSHA256': PLAN_SHA256, 'startedAt': now(), 'state': 'PRECHECK',
                       'roles': [], 'commands': [], 'nativeAcceptance': False,
                       'sdkAcceptance': False, 'runnerRegistrations': 0, 'listenersStarted': 0,
                       'repoVariableChanges': 0, 'builds': 0, 'downloads': 0, 'deletions': 0,
                       'configurationScriptsInvoked': 0, 'sourcePayloadCopied': False,
                       'cloneReliance': False, 'allocationWindowHandbackAllowed': True}

    def guard(self, measure=True):
        need(time.monotonic() < self.deadline, 'Payload preparation work deadline expired')
        value = free_bytes()
        self.minimum_free = value if self.minimum_free is None else min(self.minimum_free, value)
        need(value >= self.plan['budget']['osFloor'], 'Actual free bytes crossed the 2GiB OS floor')
        if measure:
            payload = sum(s.st_blocks * 512 for _, s in walk_nodes(ROOT)) if self.owns_root else 0
            proof = sum(s.st_blocks * 512 for _, s in walk_nodes(EVIDENCE)) if self.owns_evidence else 0
            self.maximum_payload, self.maximum_proof = max(self.maximum_payload, payload), max(self.maximum_proof, proof)
            need(payload <= self.plan['budget']['threeRolePayloadAllowance'], 'Actual full charged payload cap exceeded')
            need(proof <= self.plan['budget']['proofCap'] - self.plan['guards']['proofReserveBytes'], 'Proof cap reached; final receipt reserve retained')
        return value

    def extract(self, role):
        destination = ROOT / role
        need(not os.path.lexists(destination), 'Existing or partial role is never overwritten')
        free_before = self.guard()
        remaining = len(ROLES) - len(self.result['roles'])
        required = remaining * self.plan['budget']['completePayloadChargeAllowancePerCopy']
        required += self.plan['budget']['proofCap'] + self.plan['budget']['osFloor']
        need(free_before >= required, 'Remaining full-copy role/proof budget is not available')
        destination.mkdir(mode=0o700)
        syncdir(ROOT)
        self.stream.seek(0)
        argv = ['/usr/bin/tar', '-xpf', '/dev/fd/' + str(self.stream.fileno()), '-C', str(destination)]
        command = {'role': role, 'argv': argv, 'archiveSource': str(ARCHIVE), 'state': 'RUNNING',
                   'startedAt': now(), 'freeBeforeBytes': free_before, 'seconds': self.plan['tarSecondsPerRole']}
        self.result['commands'].append(command)
        save_json(EVIDENCE / 'RESULT.json', self.result, replace=True)
        try:
            with (EVIDENCE / (role + '.stdout')).open('xb') as stdout, (EVIDENCE / (role + '.stderr')).open('xb') as stderr:
                env = {'PATH': '/usr/bin:/bin:/usr/sbin:/sbin', 'LC_ALL': 'C', 'TMPDIR': str(EVIDENCE / 'tmp')}
                self.child = subprocess.Popen(argv, stdout=stdout, stderr=stderr, pass_fds=(self.stream.fileno(),),
                                              start_new_session=True, env=env)
                command['pid'] = self.child.pid
                save_json(EVIDENCE / 'RESULT.json', self.result, replace=True)
                until = time.monotonic() + self.plan['tarSecondsPerRole']
                while self.child.poll() is None:
                    need(time.monotonic() < until, 'Original tar extraction exceeded its role deadline')
                    self.guard()
                    time.sleep(self.plan['monitorIntervalSeconds'])
                command['exitCode'] = self.child.returncode
                need(self.child.returncode == 0, 'Original tar failed; partial role and exact logs retained')
                # Tar must not leave a background descendant after its leader exits.
                try:
                    os.killpg(self.child.pid, 0)
                except ProcessLookupError:
                    pass
                else:
                    raise RuntimeError('Original tar left a live owned process group')
                self.child = None
            command['state'] = 'PASS'
        except BaseException:
            command['state'] = 'FAILED'
            raise
        finally:
            command['finishedAt'] = now()
            save_json(EVIDENCE / 'RESULT.json', self.result, replace=True)
        return destination, free_before

    def execute(self, expected):
        # The read-only admission descriptor is closed before this lock scope.
        # Re-open the exact immutable source only after the fresh closed-file check.
        with maintenance_locks():
            owners_clear()
            need(not os.path.lexists(ROOT) and not os.path.lexists(EVIDENCE), 'Fresh preparation/evidence roots required')
            free_before = self.guard(False)
            need(free_before >= self.plan['budget']['initialAdmissionBytes'], 'Full three-copy preparation budget is unavailable')
            with os.fdopen(os.open(str(ARCHIVE), os.O_RDONLY | os.O_NOFOLLOW), 'rb') as stream:
                self.stream = stream
                need(identity(os.fstat(stream.fileno())) == self.plan['sourcePackage']['identity'] == identity(ARCHIVE.lstat()), 'Fresh archive identity changed')
                need(digest(stream) == self.plan['sourcePackage']['sha256'], 'Fresh authentic archive hash differs')
                EVIDENCE.mkdir(mode=0o700)
                self.owns_evidence = True
                self.result.update(state='PREPARING_UNCONFIGURED', freeBeforeBytes=free_before)
                save_json(EVIDENCE / 'RESULT.json', self.result)
                syncdir(EVIDENCE.parent)
                try:
                    ROOT.mkdir(mode=0o700)
                    self.owns_root = True
                    syncdir(ROOT.parent)
                    (EVIDENCE / 'tmp').mkdir(mode=0o700)
                    save_json(ROOT / 'OWNER.json', {'scope': 'AUTHENTIC_UNCONFIGURED_SDK_RUNNER_PAYLOADS_ONLY',
                              'owner': 'chat-77df16aa660a48a4b7f0353e720f77e0', 'planSHA256': PLAN_SHA256,
                              'archiveSHA256': self.plan['sourcePackage']['sha256'], 'roles': list(ROLES)})
                    with (ROOT / '.storage-pin').open('x') as pin:
                        pin.write('Planned original SDK runner payloads; owner chat-77df16aa660a48a4b7f0353e720f77e0\n')
                        pin.flush()
                        os.fsync(pin.fileno())
                    syncdir(ROOT)
                    save_json(EVIDENCE / 'official-manifest.json', expected)
                    for role in ROLES:
                        destination, role_free_before = self.extract(role)
                        actual, ids = payload_manifest(destination, lambda: self.guard(False))
                        need(actual == expected, 'Complete extracted role bytes/modes/link set differ from the authentic archive')
                        need(not any((destination / name).exists() or (destination / name).is_symlink() for name in FORBIDDEN), 'Role contains configuration or credentials')
                        for name, original in ids.items():
                            path = destination if name == '.' else destination / name
                            need(identity(path.lstat()) == original, 'Role identity changed across complete validation')
                        role_record = {'role': role, 'path': str(destination), 'manifestSHA256': hashlib.sha256(encoded(actual)).hexdigest(),
                                       'identityManifestSHA256': hashlib.sha256(encoded(ids)).hexdigest(),
                                       'chargedBytes': sum(row['blocks512'] * 512 for row in ids.values()),
                                       'freeBeforeBytes': role_free_before, 'freeAfterBytes': self.guard(),
                                       'configured': False, 'listenerStarted': False, 'state': 'VERIFIED_OFFICIAL_PAYLOAD_UNCONFIGURED'}
                        save_json(EVIDENCE / (role + '-identity.json'), ids)
                        self.result['roles'].append(role_record)
                        save_json(EVIDENCE / 'RESULT.json', self.result, replace=True)
                    self.stream.seek(0)
                    need(digest(self.stream) == self.plan['sourcePackage']['sha256'], 'Archive changed during preparation')
                    need(identity(os.fstat(self.stream.fileno())) == self.plan['sourcePackage']['identity'] == identity(ARCHIVE.lstat()), 'Archive descriptor/name identity changed')
                    self.guard()
                    self.result['state'] = 'PREPARED_THREE_AUTHENTIC_UNCONFIGURED_PAYLOADS'
                except BaseException as error:
                    self.result.update(state='FAILED_PARTIAL_PAYLOADS_RETAINED', error={'type': type(error).__name__, 'message': str(error)})
                    if self.child is not None:
                        self.result['settlement'] = stop([self.child])
                        self.result['allocationWindowHandbackAllowed'] = not (self.result['settlement']['remainingGroups'] or self.result['settlement']['unjoinedChildPIDs'])
                    raise
                finally:
                    self.result.update(finishedAt=now(), elapsedSeconds=time.monotonic()-self.start,
                                       minimumFreeBytes=self.minimum_free, maximumPayloadChargedBytes=self.maximum_payload,
                                       maximumProofChargedBytes=self.maximum_proof,
                                       retainedPartialRolePaths=[str(ROOT / role) for role in ROLES if os.path.lexists(ROOT / role)])
                    save_json(EVIDENCE / 'RESULT.json', self.result, replace=True)
        return self.result


def main():
    started = time.monotonic()
    def interrupted(signum, frame):
        raise InterruptedError('Owned payload preparation interrupted by signal ' + str(signum))
    signal.signal(signal.SIGTERM, interrupted)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', required=True)
    parser.add_argument('--execute', action='store_true', help='Only after separate source review and allocation-window authorization')
    args = parser.parse_args()
    raw = P(args.plan).read_bytes()
    need(hashlib.sha256(raw).hexdigest() == PLAN_SHA256, 'Frozen plan identity differs')
    plan = json.loads(raw)
    need(sys.platform == 'darwin' and os.getuid() == 501, 'Expected existing Mac m1 context required')
    need(plan['destinationRoot'] == str(ROOT) and plan['evidenceRoot'] == str(EVIDENCE) and plan['roles'] == list(ROLES), 'Preparation scope changed')
    need(os.statvfs('/System/Volumes/Data').f_frsize == plan['budget']['filesystemBlockBytes'], 'Actual filesystem allocation unit changed')
    for row in plan['instructions']:
        need(hashlib.sha256(P(row['path']).read_bytes()).hexdigest() == row['sha256'], 'Live source instructions changed; re-review required')
    for path in (ARCHIVE, ROOT.parent, EVIDENCE.parent):
        physical(path)
    for path in (ROOT, EVIDENCE):
        physical(path, True)
        need(not os.path.lexists(path), 'An existing destination/partial operation must be reviewed, never overwritten')
    tool = plan['tool']
    need(os.readlink('/usr/bin/tar') == tool['link'] and str(P('/usr/bin/tar').resolve()) == tool['resolved'], 'Original tar tool alias changed')
    with P(tool['resolved']).open('rb') as stream:
        need(digest(stream) == tool['sha256'], 'Original installed tar bytes differ')
    need(identity(ARCHIVE.lstat()) == plan['sourcePackage']['identity'], 'Exact retained archive identity changed')
    owners_clear()
    fd = os.open(str(ARCHIVE), os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, 'rb') as stream:
        need(identity(os.fstat(stream.fileno())) == plan['sourcePackage']['identity'], 'Opened archive identity differs')
        need(digest(stream) == plan['sourcePackage']['sha256'], 'Authentic existing archive hash differs')
        expected = archive_manifest(stream, lambda: need(time.monotonic() - started < plan['maximumSeconds'] - plan['settlementReserveSeconds'], 'Input observation exceeded the bounded operation time'))
        need(hashlib.sha256(encoded(expected)).hexdigest() == plan['officialManifestSHA256'], 'Complete official payload manifest differs')
        need(identity(os.fstat(stream.fileno())) == plan['sourcePackage']['identity'] == identity(ARCHIVE.lstat()), 'Archive changed during source admission')
        if not args.execute:
            print(json.dumps({'state': 'READ_ONLY_INPUT_ADMISSION', 'planSHA256': PLAN_SHA256,
                              'manifestSHA256': plan['officialManifestSHA256'], 'requiredFreeBytes': plan['budget']['initialAdmissionBytes'],
                              'availableBytesObserved': free_bytes(), 'mutations': 0, 'activationAuthorized': False}))
            return
    # No descriptor remains open during the execution-time ownership check.
    print(json.dumps(Preparation(plan, None, started=started).execute(expected), sort_keys=True))


if __name__ == '__main__':
    try:
        main()
    except BaseException as error:
        print(json.dumps({'state': 'FAILED_NO_ACTIVATION', 'type': type(error).__name__, 'message': str(error)}), file=sys.stderr)
        sys.exit(1)
