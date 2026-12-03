#!/usr/bin/env python3
"""Exact R4 compiler-temporary retirement and failure-slice mapping.

SOURCE ONLY. Each future phase needs its own fresh root admission. This program
never creates an R5 admission or a root-qualified R5 proof, starts a producer,
signals a process, removes evidence, or follows a link inside the target tree.
"""
from pathlib import Path
import argparse
import ctypes
import datetime
import fcntl
import hashlib
import json
import os
import signal
import stat
import subprocess
import sys
import time

BASE = Path('/Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor')
ROOT = Path('/Users/m1/builds/notebook-managed-complete-v1-9b78060c-20261202-r3')
SLICE = ROOT / 'slices/simulator'
RETAINED = ROOT / 'slices/simulator-r4-failed'
TMP = SLICE / 'tmp'
CONTROL = BASE / 'r4-compiler-tmp-control-v3'
INPUT = BASE / 'r4-compiler-tmp-input-v3'
SPEC_SHA256 = '76913217bfbe61f73d68bd0d058067a2ae9e2e2be26b574b36f74e1e5fc361a0'
PHASES = ('observe', 'retire', 'map')
OBSERVATION_ENV = {'PATH': '/usr/bin:/bin:/usr/sbin:/sbin', 'LC_ALL': 'C'}
MAX_JSON = 8 * 1024 * 1024
MAX_NODES = 4470
MAX_LSOF_PATHS = 80
MAX_LSOF_ARG_BYTES = 32768
RECEIPT_RESERVE = 15
STOP = {'signal': None}


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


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


def check(deadline):
    require_time(deadline)
    require(STOP['signal'] is None, 'controller-cancellation-observed')


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True) + '\n').encode()


def digest(value):
    return hashlib.sha256(encode(value)).hexdigest()


def metadata(st):
    return {'device': st.st_dev, 'inode': st.st_ino, 'uid': st.st_uid,
            'gid': st.st_gid, 'mode': stat.S_IMODE(st.st_mode), 'nlink': st.st_nlink,
            'bytes': st.st_size, 'mtimeNS': st.st_mtime_ns, 'ctimeNS': st.st_ctime_ns,
            'allocatedBytes': st.st_blocks * 512,
            'kind': 'directory' if stat.S_ISDIR(st.st_mode) else 'file' if stat.S_ISREG(st.st_mode) else 'unsupported'}


def canonical(path, directory=False):
    st = path.lstat()
    require(path.is_absolute() and path.resolve() == path and not stat.S_ISLNK(st.st_mode),
            'canonical-no-link-path-required:' + str(path))
    require((stat.S_ISDIR(st.st_mode) if directory else stat.S_ISREG(st.st_mode)) and
            st.st_uid == 501 and (directory or st.st_nlink == 1),
            'owned-single-file-or-directory-required:' + str(path))
    return st


def file_pin(path, deadline, limit=None, private=False):
    check(deadline)
    before = canonical(path)
    require(limit is None or before.st_size <= limit, 'file-size-bound:' + str(path))
    require(not private or stat.S_IMODE(before.st_mode) & 0o077 == 0, 'private-proof-required')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    h = hashlib.sha256()
    try:
        require(metadata(os.fstat(fd)) == metadata(before), 'file-open-identity-changed')
        while True:
            check(deadline)
            block = os.read(fd, 1 << 20)
            if not block:
                break
            h.update(block)
        require(metadata(os.fstat(fd)) == metadata(before) and metadata(path.lstat()) == metadata(before),
                'file-changed-during-hash')
    finally:
        os.close(fd)
    return {'path': str(path), 'bytes': before.st_size, 'sha256': h.hexdigest()}, metadata(before)


def pinned_json(pin, deadline, expected_path=None, private=False):
    require(isinstance(pin, dict) and set(pin) == {'path', 'bytes', 'sha256'}, 'closed-file-pin-required')
    path = Path(pin['path'])
    require(expected_path is None or path == expected_path, 'exact-proof-path-required')
    actual, old = file_pin(path, deadline, MAX_JSON, private)
    require(actual == pin, 'exact-file-pin-mismatch:' + str(path))
    raw = path.read_bytes()
    require(len(raw) == pin['bytes'] and hashlib.sha256(raw).hexdigest() == pin['sha256'] and
            metadata(path.lstat()) == old, 'proof-changed-during-read')
    return json.loads(raw)


def write_new(path, value, limit=MAX_JSON):
    raw = encode(value)
    require(len(raw) <= limit, 'receipt-bound')
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(fd, 'wb', closefd=False) as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(fd)
    finally:
        os.close(fd)
    return {'path': str(path), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def aware(value):
    parsed = datetime.datetime.fromisoformat(value)
    require(parsed.tzinfo is not None and parsed.utcoffset() == datetime.timedelta(0), 'aware-utc-required')
    return parsed.timestamp()


def hold_locks(spec, deadline):
    held = []
    try:
        for row in spec['locks']:
            check(deadline)
            path = Path(row['path'])
            st = canonical(path)
            require((st.st_dev, st.st_ino) == (row['device'], row['inode']), 'original-lock-replaced')
            fd = os.open(path, os.O_RDWR | os.O_NOFOLLOW)
            held.append((fd, row))
            require(metadata(os.fstat(fd)) == metadata(st), 'lock-open-identity-changed')
            fcntl.flock(fd, (fcntl.LOCK_SH if row['mode'] == 'SH' else fcntl.LOCK_EX) | fcntl.LOCK_NB)
        verify_locks(held)
        return held
    except BaseException:
        for fd, unused in reversed(held):
            os.close(fd)
        raise


def verify_locks(held):
    for fd, row in held:
        st, now = os.fstat(fd), Path(row['path']).lstat()
        require(stat.S_ISREG(now.st_mode) and st.st_uid == now.st_uid == 501 and
                st.st_nlink == now.st_nlink == 1 and
                (st.st_dev, st.st_ino) == (now.st_dev, now.st_ino) == (row['device'], row['inode']),
                'held-lock-identity-changed')


def known_failure(spec, deadline):
    proof = {name: pinned_json(pin, deadline) for name, pin in spec['knownProofs'].items()}
    prior, process, after = proof['originalResult'], proof['originalProcess'], proof['postFailureSource']
    require(prior.get('status') == 'FAIL_RETAINED_NO_RETRY' and prior.get('resourceHandbackEligible') is False and
            prior.get('sourceUnchanged') is None and process.get('exitCode') == -15 and
            process['drain'].get('ownedGroupAndObservedDescendantsGone') is True,
            'original-failure-fields-must-remain-exact')
    require(proof['failureCustody'].get('state') == 'ACTUAL_FAILED_ORIGINALS_COPIED_BYTE_EXACT' and
            proof['failureCustody'].get('originalFailureRetained') is True and
            [r['original'] for r in proof['failureCustody']['files']] == spec['originalEvidence'],
            'original-41-row-custody-required')
    require(proof['failureReview'].get('state') == 'ROOT_CONFIRMED_ORIGINAL_RESOURCE_STOP_FAILURE_RETAINED' and
            proof['failureReview'].get('appleArtifactQualified') is False and
            after.get('state') == 'ORIGINAL_FULL_SOURCE_VERIFIED_AFTER_FAILED_PRODUCER' and
            after.get('nativeCommit') == spec['nativeCommit'] and
            after.get('sourceManifestSHA256') == spec['sourceManifestSHA256'] and
            after.get('originalSourceBodiesAndLocksUnchanged') is True and
            after.get('originalFailureRewritten') is False and after.get('newProducerAdmitted') is False,
            'separate-original-failure-and-source-proof-required')
    known = process['drain']['known']
    require(len(known) == spec['originalKnownProcessIdentityCount'] and
            all(r['uid'] == 501 and r['pid'] > 0 and isinstance(r['start'], str) for r in known),
            'original-observed-producer-identities-required')
    return known


def no_handles_and_lineage(known, slice_path, deadline):
    check(deadline)
    current = process_snapshot(deadline)
    live = [r for r in known if r['pid'] in current and process_identity(current[r['pid']]) == process_identity(r)]
    require(not live, 'original-producer-identity-still-present')
    # Enumerate the whole closed slice without following links. Every directory,
    # regular file and the slice root itself is submitted to the exact-path lsof
    # form already used by the original successful 80-node metadata collector.
    root_before = metadata(canonical(slice_path, True))
    before = tree_rows(slice_path, deadline, MAX_NODES + 128)
    require(metadata(canonical(slice_path, True)) == root_before, 'slice-root-changed-during-handle-inventory')
    paths = [str(slice_path)] + [str(slice_path / row['relativePath']) for row in before]
    require(len(paths) == len(set(paths)) == len(before) + 1 and
            len(paths) <= MAX_NODES + 128 + 1, 'complete-bounded-slice-handle-membership-required')
    prefix = ['/usr/sbin/lsof', '-nP', '-Fpcfn', '--']
    prefix_bytes = sum(len(os.fsencode(arg)) + 1 for arg in prefix)
    batches, batch, argument_bytes = [], [], prefix_bytes
    for path in paths:
        check(deadline)
        size = len(os.fsencode(path)) + 1
        require(prefix_bytes + size <= MAX_LSOF_ARG_BYTES, 'single-handle-path-argument-bound')
        if batch and (len(batch) == MAX_LSOF_PATHS or argument_bytes + size > MAX_LSOF_ARG_BYTES):
            batches.append((batch, argument_bytes))
            batch, argument_bytes = [], prefix_bytes
        batch.append(path)
        argument_bytes += size
    if batch:
        batches.append((batch, argument_bytes))
    require([path for batch, unused in batches for path in batch] == paths,
            'no-skipped-or-duplicated-handle-paths')
    observations = []
    for number, (batch, argument_bytes) in enumerate(batches):
        check(deadline)
        require(1 <= len(batch) <= MAX_LSOF_PATHS and argument_bytes <= MAX_LSOF_ARG_BYTES,
                'closed-handle-batch-bound')
        began = time.monotonic()
        p = subprocess.run(prefix + batch, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           timeout=bounded_timeout(deadline, 10), env=OBSERVATION_ENV)
        check(deadline)
        require(len(p.stdout) + len(p.stderr) <= 1 << 20, 'lsof-output-bound')
        # The existing no-handle predicate is unchanged for every batch.
        require(p.returncode == 1 and p.stdout == b'' and p.stderr == b'',
                'handles-or-incomplete-handle-observation:batch-' + str(number))
        observations.append({'batch': number, 'pathCount': len(batch), 'argvBytes': argument_bytes,
                             'pathsSHA256': digest(batch), 'seconds': time.monotonic() - began,
                             'exitCode': 1, 'stdoutBytes': 0, 'stderrBytes': 0})
    after = tree_rows(slice_path, deadline, MAX_NODES + 128)
    root_after = metadata(canonical(slice_path, True))
    require(before == after and root_before == root_after, 'complete-slice-handle-membership-or-identity-changed')
    check(deadline)
    return {'observedUTC': utc(), 'knownOriginalIdentities': len(known), 'matchingLiveIdentities': [],
            'handleScope': str(slice_path), 'handleMode': 'EXACT_PATH_BATCHES_COMPLETE_SLICE',
            'handlePathCount': len(paths), 'fileCount': sum(r['kind'] == 'file' for r in before),
            'directoryCountIncludingRoot': 1 + sum(r['kind'] == 'directory' for r in before),
            'sliceRootMetadata': root_before,
            'membershipBeforeSHA256': digest(before), 'membershipAfterSHA256': digest(after),
            'completeMembershipAndIdentityFence': True, 'lsofBatches': observations,
            'lsofExitCode': 1, 'stdoutBytes': 0, 'stderrBytes': 0,
            'globalNoProcessClaim': False, 'futureNoHandleGuarantee': False}


def tree_rows(path, deadline, maximum, relative_root=None):
    relative_root = path if relative_root is None else relative_root
    canonical(path, True)
    result = []
    root_fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    device = os.fstat(root_fd).st_dev
    def visit(fd, parent):
        check(deadline)
        before = metadata(os.fstat(fd))
        with os.scandir(fd) as entries:
            names = []
            for entry in entries:
                check(deadline)
                require(len(names) < maximum, 'directory-membership-bound')
                names.append(entry.name)
        for name in sorted(names):
            check(deadline)
            child = parent / name
            relative = child.relative_to(relative_root).as_posix()
            require(len(result) < maximum and len(relative.encode()) <= 1024 and len(Path(relative).parts) <= 16,
                    'closed-tree-bound')
            st = os.stat(name, dir_fd=fd, follow_symlinks=False)
            row = metadata(st)
            require(row['kind'] in ('file', 'directory') and st.st_uid == 501 and st.st_gid == 20 and
                    st.st_dev == device and not stat.S_ISLNK(st.st_mode) and
                    not row['mode'] & 0o022 and (row['kind'] != 'file' or st.st_nlink == 1),
                    'tree-link-owner-mode-device-or-type-refused:' + relative)
            row['relativePath'] = relative
            result.append(row)
            if row['kind'] == 'directory':
                child_fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
                try:
                    require(metadata(os.fstat(child_fd)) == {k: v for k, v in row.items() if k != 'relativePath'},
                            'directory-open-identity-changed')
                    visit(child_fd, child)
                finally:
                    os.close(child_fd)
        require(metadata(os.fstat(fd)) == before, 'directory-changed-during-inventory')
    try:
        visit(root_fd, path)
    finally:
        os.close(root_fd)
    return sorted(result, key=lambda r: r['relativePath'])


def protected(spec, slice_path, deadline):
    evidence, expected_names = [], set()
    for row in spec['originalEvidence']:
        check(deadline)
        member = Path(row['member'])
        path = Path(row['originalPath'])
        if member.parts[0] == 'producer-evidence':
            require(path == SLICE / 'evidence' / Path(*member.parts[1:]), 'closed-original-evidence-path')
            path = slice_path / 'evidence' / Path(*member.parts[1:])
            expected_names.add(Path(*member.parts[1:]).as_posix())
        else:
            base = {'controller': BASE / 'managed-complete-884-producer-r4',
                    'intake': BASE / 'managed-complete-884-producer-input-r4'}.get(member.parts[0])
            require(base is not None and path == base / Path(*member.parts[1:]), 'closed-original-controller-path')
        pin, meta = file_pin(path, deadline, row['bytes'])
        require(pin['bytes'] == row['bytes'] and pin['sha256'] == row['sha256'] and
                meta['uid'] == row['originalUID'] == 501 and meta['gid'] == row['originalGID'] and
                meta['mode'] == int(row['originalMode'], 8) and meta['nlink'] == 1,
                'protected-original-evidence-changed:' + row['member'])
        evidence.append({'member': row['member'], 'sha256': pin['sha256'], 'metadata': meta})
    members = tree_rows(slice_path / 'evidence', deadline, 128)
    require(len(evidence) == 41 and len(expected_names) == 30 and
            {r['relativePath'] for r in members if r['kind'] == 'file'} == expected_names,
            'exact-thirty-evidence-members-required')
    prepared = {}
    for relative, old in spec['historicalPreparedFiles'].items():
        pin, meta = file_pin(ROOT / relative, deadline, old['bytes'])
        require(all(pin[k] == old[k] for k in ('path', 'bytes', 'sha256')) and
                meta['mode'] == old['mode'] and meta['uid'] == old['uid'] == 501 and meta['nlink'] == 1,
                'prepared-input-changed:' + relative)
        prepared[relative] = dict(pin, mode=meta['mode'], uid=meta['uid'], gid=meta['gid'], nlink=1)
    for directory, names in ((ROOT / 'tools', set(spec['copiedOriginalToolNames']) | {'go', 'gomobile', 'gobind'}),
                             (ROOT / 'workspace', {'go.work', 'go.work.sum'})):
        canonical(directory, True)
        require(set(os.listdir(directory)) == names, 'exact-prepared-directory-membership-required')
    require(len(prepared) == 25, 'exact-twenty-five-prepared-inputs-required')
    return {'originalEvidence': evidence, 'preparedFiles': prepared,
            'stableProtectedSHA256': digest({'evidence': evidence, 'prepared': prepared})}


def slice_inventory(slice_path, deadline):
    canonical(slice_path, True)
    rows = []
    for child in sorted(slice_path.iterdir()):
        check(deadline)
        require(len(rows) < 16 and not child.is_symlink() and child.resolve() == child, 'slice-child-bound-or-link')
        st = child.lstat()
        require(st.st_uid == 501 and st.st_gid == 20 and st.st_dev == slice_path.stat().st_dev,
                'slice-child-owner-or-device-changed')
        rows.append({'name': child.name, 'metadata': metadata(st)})
    require(any(r['name'] == 'evidence' for r in rows), 'retained-evidence-directory-required')
    return {'directory': metadata(slice_path.stat()), 'children': rows}


def temporary_inventory(spec, deadline):
    st = canonical(TMP, True)
    require(all(metadata(st)[k] == v for k, v in spec['historicalTmp'].items()), 'original-tmp-root-identity-changed')
    require(sorted(os.listdir(TMP)) == spec['temporaryChildren'], 'exact-two-temporary-children-required')
    rows = tree_rows(TMP, deadline, MAX_NODES)
    require(all(Path(r['relativePath']).parts[0] in spec['temporaryChildren'] for r in rows), 'temporary-scope-drift')
    allocated = st.st_blocks * 512 + sum(r['allocatedBytes'] for r in rows)
    require(0 < allocated <= spec['bounds']['maximumTemporaryAllocatedBytes'], 'temporary-allocation-bound')
    return {'root': metadata(st), 'members': rows, 'memberCount': len(rows), 'allocatedBytes': allocated,
            'logicalFileBytes': sum(r['bytes'] for r in rows if r['kind'] == 'file'), 'contentHashesTaken': False}


def checked_parent(root_fd, relative, index):
    fd = os.dup(root_fd)
    parts = Path(relative).parts[:-1]
    try:
        for number, name in enumerate(parts, 1):
            next_fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = next_fd
            old = index['/'.join(parts[:number])]
            actual = metadata(os.fstat(fd))
            require(all(actual[k] == old[k] for k in ('device', 'inode', 'uid', 'gid', 'mode', 'kind')),
                    'parent-directory-identity-changed')
        return fd
    except BaseException:
        os.close(fd)
        raise


def journal(fd, value):
    raw = encode(value)
    require(len(raw) <= 2048 and os.lseek(fd, 0, os.SEEK_CUR) + len(raw) <= 4 * 1024 * 1024,
            'action-journal-size-bound')
    require(os.write(fd, raw) == len(raw), 'action-journal-write-failed')


def retire_tmp(inventory, held, result, journal_fd, deadline):
    index = {r['relativePath']: r for r in inventory['members']}
    parent_fd = os.open(SLICE, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    root_fd = os.open('tmp', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent_fd)
    try:
        require(metadata(os.fstat(root_fd)) == inventory['root'], 'tmp-anchor-changed')
        files = [r for r in inventory['members'] if r['kind'] == 'file']
        directories = sorted((r for r in inventory['members'] if r['kind'] == 'directory'),
                             key=lambda r: (-len(Path(r['relativePath']).parts), r['relativePath']))
        for row in files + directories:
            check(deadline)
            verify_locks(held)
            anchor = metadata(os.stat('tmp', dir_fd=parent_fd, follow_symlinks=False))
            require(all(anchor[k] == inventory['root'][k] for k in ('device', 'inode', 'uid', 'gid', 'mode', 'kind')) and
                    (SLICE.lstat().st_dev, SLICE.lstat().st_ino) == (os.fstat(parent_fd).st_dev, os.fstat(parent_fd).st_ino),
                    'temporary-or-slice-anchor-replaced')
            fd = checked_parent(root_fd, row['relativePath'], index)
            try:
                name = Path(row['relativePath']).name
                actual = metadata(os.stat(name, dir_fd=fd, follow_symlinks=False))
                keys = tuple(k for k in row if k != 'relativePath') if row['kind'] == 'file' else (
                    'device', 'inode', 'uid', 'gid', 'mode', 'kind')
                require(all(actual[k] == row[k] for k in keys), 'deletion-member-identity-changed')
                action = 'unlink' if row['kind'] == 'file' else 'rmdir'
                entry = {'action': action, 'relativePath': row['relativePath'], 'inode': row['inode']}
                journal(journal_fd, dict(entry, state='intent'))
                result['mutationStarted'] = True
                if action == 'unlink':
                    os.unlink(name, dir_fd=fd)
                else:
                    os.rmdir(name, dir_fd=fd)
                result['completedUnlinks' if action == 'unlink' else 'completedRmdirs'] += 1
                journal(journal_fd, dict(entry, state='completed'))
            finally:
                os.close(fd)
        check(deadline)
        require(os.listdir(root_fd) == [], 'temporary-root-not-empty')
        actual = metadata(os.stat('tmp', dir_fd=parent_fd, follow_symlinks=False))
        require(all(actual[k] == inventory['root'][k] for k in ('device', 'inode', 'uid', 'gid', 'mode', 'kind')),
                'tmp-name-no-longer-matches-anchor')
        journal(journal_fd, {'action': 'rmdir', 'relativePath': '.', 'state': 'intent'})
        os.rmdir('tmp', dir_fd=parent_fd)
        result['completedRmdirs'] += 1
        journal(journal_fd, {'action': 'rmdir', 'relativePath': '.', 'state': 'completed'})
    finally:
        os.close(root_fd)
        os.close(parent_fd)


def map_slice(before, result, journal_fd, deadline):
    check(deadline)
    require(not os.path.lexists(RETAINED) and not os.path.lexists(TMP), 'mapping-destination-or-tmp-present')
    fd = os.open(ROOT / 'slices', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        old = metadata(os.stat('simulator', dir_fd=fd, follow_symlinks=False))
        require(old == before['directory'] and old['device'] == os.fstat(fd).st_dev, 'same-filesystem-slice-changed')
        # Apple's bsd/sys/stdio.h declares this exact API and RENAME_EXCL=0x4.
        # No overwrite, copy, fallback move, or destination-directory creation.
        libc = ctypes.CDLL('/usr/lib/libSystem.B.dylib', use_errno=True)
        rename = libc.renameatx_np
        rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
        rename.restype = ctypes.c_int
        journal(journal_fd, {'action': 'rename-excl', 'from': str(SLICE), 'to': str(RETAINED), 'state': 'intent'})
        result['mutationStarted'] = True
        rc = rename(fd, b'simulator', fd, b'simulator-r4-failed', 4)
        require(rc == 0, 'exclusive-rename-refused-errno:' + str(ctypes.get_errno()))
        result['renameCompleted'] = True
        journal(journal_fd, {'action': 'rename-excl', 'from': str(SLICE), 'to': str(RETAINED), 'state': 'completed'})
        after = metadata(os.stat('simulator-r4-failed', dir_fd=fd, follow_symlinks=False))
        require(all(after[k] == old[k] for k in ('device', 'inode', 'uid', 'gid', 'mode', 'kind')) and
                not os.path.lexists(SLICE), 'renamed-slice-identity-or-source-presence')
    finally:
        os.close(fd)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--admission', required=True)
    args = parser.parse_args()
    started = time.monotonic()
    require(sys.platform == 'darwin' and os.getuid() == os.geteuid() == 501, 'normal-m1-darwin-only')
    require(Path(__file__).resolve() == CONTROL / 'retire_and_map_r4_tmp.py', 'exact-staged-control-path')
    admission_path = Path(args.admission)
    admission_stat = canonical(admission_path)
    require(admission_stat.st_size <= 65536, 'admission-bound')
    require(admission_path.parent == INPUT and admission_path.name in [p + '.admission.json' for p in PHASES],
            'exact-phase-admission-path')
    initial = admission_path.read_bytes()
    require(len(initial) <= 65536, 'admission-bound')
    admission = json.loads(initial)
    expected = {'schema', 'state', 'phase', 'createdUTC', 'expiresUTC', 'maximumSeconds', 'controller', 'sourceSpec',
                'rootSourceReview', 'independentSourceReview', 'priorObservation', 'priorRetirement',
                'temporaryRetirementQualification'}
    require(set(admission) == expected and admission['schema'] == 'pro02-r4-tmp-phase-admission-v1', 'closed-admission-schema')
    phase = admission['phase']
    require(phase in PHASES and admission_path.name == phase + '.admission.json' and
            admission['state'] == 'ROOT_ADMITTED_R4_TMP_' + phase.upper(), 'one-explicit-root-phase-required')
    now = time.time()
    remaining = aware(admission['expiresUTC']) - now
    require(0 <= now - aware(admission['createdUTC']) <= 60 and
            type(admission['maximumSeconds']) is int and 30 <= admission['maximumSeconds'] <= 120 and
            RECEIPT_RESERVE < remaining <= admission['maximumSeconds'], 'fresh-finite-admission-required')
    end = started + min(remaining, admission['maximumSeconds'])
    deadline = end - RECEIPT_RESERVE
    spec = pinned_json(admission['sourceSpec'], deadline, CONTROL / 'source-spec.json')
    require(admission['sourceSpec']['sha256'] == SPEC_SHA256, 'exact-sealed-source-spec-required')
    self_pin, unused = file_pin(CONTROL / 'retire_and_map_r4_tmp.py', deadline)
    require(self_pin == admission['controller'], 'exact-controller-pin-required')
    for name, leaf in (('rootSourceReview', 'root-source-review.json'),
                       ('independentSourceReview', 'independent-source-review.json')):
        pinned_json(admission[name], deadline, CONTROL / 'proofs' / leaf, True)
    require(all(metadata(canonical(ROOT, True))[k] == v for k, v in spec['historicalRoot'].items()),
            'original-native-root-identity-changed')
    output = BASE / ('r4-tmp-' + phase + '-v2')
    canonical(BASE, True)
    require(not os.path.lexists(output), 'fresh-one-use-output-required-no-retry')
    output.mkdir(mode=0o700)
    result = {'schema': 'pro02-r4-tmp-phase-result-v1', 'phase': phase, 'state': 'FAIL_RETAINED_NO_RETRY',
              'startedUTC': utc(), 'controller': self_pin, 'sourceSpec': admission['sourceSpec'],
              'admissionSHA256': hashlib.sha256(initial).hexdigest(), 'errors': [], 'mutationStarted': False,
              'completedUnlinks': 0, 'completedRmdirs': 0, 'renameCompleted': False, 'controllerSignal': None,
              'originalFailureRewritten': False, 'retainedSliceFullyChargedInRoot': True,
              'nativeArtifactQualified': False, 'r5Admitted': False, 'rootQualificationGranted': False,
              'cooperativeDeadlineOnly': True, 'requiresActualOuterTerminalReview': True,
              'resourceHandbackEligible': False, 'physicalReclaimBytes': None}
    held, journal_fd = [], None
    def receive(number, unused_frame):
        if STOP['signal'] is None:
            STOP['signal'] = number
    signal.signal(signal.SIGTERM, receive)
    signal.signal(signal.SIGINT, receive)
    try:
        journal_fd = os.open(output / 'actions.jsonl', os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        held = hold_locks(spec, deadline)
        result['heldLocks'] = spec['locks']
        known = known_failure(spec, deadline)
        require(not os.path.lexists(RETAINED), 'retained-slice-already-present')
        before = protected(spec, SLICE, deadline)
        result['protectedBefore'] = before
        result['sliceBefore'] = slice_inventory(SLICE, deadline)
        result['beforeSafety'] = no_handles_and_lineage(known, SLICE, deadline)
        result['freeBefore'] = os.statvfs(ROOT).f_bavail * os.statvfs(ROOT).f_frsize
        if phase in ('observe', 'retire'):
            require(admission['priorRetirement'] is None and admission['temporaryRetirementQualification'] is None,
                    'no-cross-phase-authority')
            inventory = temporary_inventory(spec, deadline)
            result['temporaryInventory'] = inventory
            if phase == 'observe':
                require(admission['priorObservation'] is None, 'observation-has-no-predecessor')
            else:
                previous = pinned_json(admission['priorObservation'], deadline, BASE / 'r4-tmp-observe-v3/result.json', True)
                require(previous.get('state') == 'OBSERVED_ONLY_REQUIRES_ROOT_REVIEW' and previous.get('phase') == 'observe' and
                        previous.get('errors') == [] and previous.get('controllerSignal') is None and
                        previous.get('controller') == self_pin and previous.get('sourceSpec') == admission['sourceSpec'] and
                        0 <= time.time() - aware(previous['finishedUTC']) <= 300 and
                        previous['temporaryInventory'] == inventory and previous['protectedBefore'] == before and
                        previous['sliceBefore'] == result['sliceBefore'], 'fresh-exact-observation-must-match')
                verify_locks(held)
                retire_tmp(inventory, held, result, journal_fd, deadline)
                require(not os.path.lexists(TMP), 'temporary-root-survived')
        else:
            require(admission['priorObservation'] is None and not os.path.lexists(TMP), 'map-only-after-tmp-absent')
            previous = pinned_json(admission['priorRetirement'], deadline, BASE / 'r4-tmp-retire-v3/result.json', True)
            require(previous.get('state') == 'RETIRED_ONLY_REQUIRES_ROOT_REVIEW' and previous.get('errors') == [] and
                    previous.get('controllerSignal') is None and previous.get('controller') == self_pin and
                    previous.get('sourceSpec') == admission['sourceSpec'] and previous.get('renameCompleted') is False and
                    previous.get('temporaryAbsentAfter') is True and previous['protectedAfter'] == before,
                    'exact-successful-retirement-receipt-required')
            qualification = pinned_json(admission['temporaryRetirementQualification'], deadline,
                BASE / 'managed-complete-884-producer-input-r5/reuse-proofs/r4-temporary-retirement-root-review.json', True)
            require(qualification.get('schema') == 'pro02-root-r4-compiler-tmp-retirement-v1' and
                    qualification.get('state') == 'ROOT_QUALIFIED_R4_COMPILER_TMP_RETIREMENT' and
                    qualification.get('actualRetirementResult') == admission['priorRetirement'] and
                    qualification.get('originalFailureRewritten') is False and qualification.get('r5Admitted') is False,
                    'separate-root-retirement-review-required')
            verify_locks(held)
            map_slice(result['sliceBefore'], result, journal_fd, deadline)
        current_slice = RETAINED if phase == 'map' else SLICE
        result['protectedAfter'] = protected(spec, current_slice, deadline)
        require(result['protectedAfter'] == before, 'protected-evidence-or-preparation-postcheck-changed')
        result['sliceAfter'] = slice_inventory(current_slice, deadline)
        before_children = [r for r in result['sliceBefore']['children'] if phase != 'retire' or r['name'] != 'tmp']
        require(result['sliceAfter']['children'] == before_children, 'unrelated-slice-children-changed')
        result['afterSafety'] = no_handles_and_lineage(known, current_slice, deadline)
        verify_locks(held)
        result['temporaryAbsentAfter'] = not os.path.lexists(current_slice / 'tmp')
        result['freeAfter'] = os.statvfs(ROOT).f_bavail * os.statvfs(ROOT).f_frsize
        result['observedFreeDeltaBytes'] = result['freeAfter'] - result['freeBefore']
        result['freeDeltaIsNotAttributedPhysicalReclaim'] = True
        result['preparedInventoryCandidate'] = {'schema': 'pinkha-r4-prepared-reuse-current-inventory-v1',
            'state': 'UNQUALIFIED_REQUIRES_ROOT_REVIEW', 'observedUTC': utc(), 'uid': 501, 'root': str(ROOT),
            'producerCommit': spec['producerCommit'], 'nativeCommit': spec['nativeCommit'],
            'sourceManifestSHA256': spec['sourceManifestSHA256'],
            'sourceAfterSHA256': spec['knownProofs']['postFailureSource']['sha256'],
            'retentionMappingSHA256': None, 'files': result['protectedAfter']['preparedFiles']}
        if phase == 'map':
            result['retentionMappingCandidate'] = {
                'schema': 'pinkha-r4-prepared-reuse-retention-v1', 'state': 'UNQUALIFIED_REQUIRES_ROOT_REVIEW',
                'root': str(ROOT), 'originalSlice': str(SLICE), 'retainedSlice': str(RETAINED),
                'nativeCommit': spec['nativeCommit'], 'sourceManifestSHA256': spec['sourceManifestSHA256'],
                'originalFailureSHA256': spec['knownProofs']['originalResult']['sha256'],
                'originalProcessSHA256': spec['knownProofs']['originalProcess']['sha256'],
                'sourceAfterSHA256': spec['knownProofs']['postFailureSource']['sha256'],
                'custodyIndexSHA256': spec['knownProofs']['failureCustody']['sha256'],
                'retainedSliceFullyChargedInRoot': True, 'originalFailureRewritten': False,
                'nativeArtifactQualified': False,
                'retainedSliceChildNames': sorted(r['name'] for r in result['sliceAfter']['children']),
                'temporaryDisposition': 'RETIRED_BY_SEPARATE_ROOT_QUALIFIED_ACTION',
                'temporaryRetirementQualification': admission['temporaryRetirementQualification']}
        result['state'] = {'observe': 'OBSERVED_ONLY_REQUIRES_ROOT_REVIEW',
                           'retire': 'RETIRED_ONLY_REQUIRES_ROOT_REVIEW',
                           'map': 'MAPPED_ONLY_REQUIRES_ROOT_REVIEW'}[phase]
        check(deadline)
    except BaseException as error:
        result['state'] = 'FAIL_RETAINED_NO_RETRY'
        result['errors'].append({'type': type(error).__name__, 'message': str(error)[:2048]})
    finally:
        if journal_fd is not None:
            try:
                os.fsync(journal_fd)
            except OSError as error:
                result['errors'].append({'type': type(error).__name__, 'message': 'action-journal-fsync-failed'})
                result['state'] = 'FAIL_RETAINED_NO_RETRY'
            os.close(journal_fd)
        result['controllerSignal'] = STOP['signal']
        if STOP['signal'] is not None or time.monotonic() >= end:
            result['state'] = 'FAIL_RETAINED_NO_RETRY'
        result['finishedUTC'] = utc()
        result['durationSeconds'] = time.monotonic() - started
        result['locksHeldThroughFinalReceipt'] = bool(held)
        try:
            result_pin = write_new(output / 'result.json', result)
        finally:
            for fd, unused in reversed(held):
                os.close(fd)
    print(json.dumps({'result': result_pin, 'state': result['state'], 'phase': phase, 'rootQualificationGranted': False}))
    return 0 if result['state'] != 'FAIL_RETAINED_NO_RETRY' and STOP['signal'] is None and time.monotonic() < end else 1


if __name__ == '__main__':
    raise SystemExit(main())
