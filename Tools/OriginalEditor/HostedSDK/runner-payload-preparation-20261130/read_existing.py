"""Exact existing official runner input observation. No destination writes."""
import datetime, hashlib, json, os, pathlib, stat, subprocess, tarfile, time

P = pathlib.Path
ARCHIVE = P('/Users/m1/actions-runner-anytype/actions-runner-osx-arm64-2.338.2.tar.gz')
ARCHIVE_SHA = '25a065af409ffa317ab4d5a3b614dd15fc9c40f2172bc1b35a1b1258e919a388'
PAYLOAD = P('/Users/m1/builds/otzaria-system-integration-runner-77df16aa-20261130')
PROPOSED = P('/Users/m1/builds/otzaria-original-sdk-runner-20261130')
FORBIDDEN = {'.runner', '.credentials', '.credentials_rsaparams', '.env', '.path', '_work', '_diag', 'OWNER.json', 'config', '.git'}

def record(p):
    s = p.lstat()
    return {'device': s.st_dev, 'inode': s.st_ino, 'mode': s.st_mode,
            'uid': s.st_uid, 'gid': s.st_gid, 'bytes': s.st_size,
            'mtimeNS': s.st_mtime_ns, 'ctimeNS': s.st_ctime_ns,
            'nlink': s.st_nlink, 'blocks512': s.st_blocks}

def digest(f):
    h = hashlib.sha256()
    for b in iter(lambda: f.read(8 * 1024 * 1024), b''):
        h.update(b)
    return h.hexdigest()

def canonical(v):
    return json.dumps(v, sort_keys=True, separators=(',', ':')).encode()

def call(argv, limit=15):
    p = subprocess.run(argv, capture_output=True, text=True, timeout=limit)
    return {'argv': argv, 'returncode': p.returncode, 'stdout': p.stdout, 'stderr': p.stderr}

def safe_name(name):
    while name.startswith('./'):
        name = name[2:]
    if name in ('', '.'):
        return '.'
    parts = name.rstrip('/').split('/')
    if name.startswith('/') or '\\' in name or any(x in ('', '.', '..') for x in parts):
        raise ValueError('non-canonical archive member')
    if any(ord(c) < 32 for c in name):
        raise ValueError('control character in member')
    return '/'.join(parts)

started = time.monotonic()
archive_identity = record(ARCHIVE)
assert stat.S_ISREG(archive_identity['mode']) and archive_identity['nlink'] == 1
assert ARCHIVE.resolve() == ARCHIVE and PAYLOAD.resolve() == PAYLOAD
fd = os.open(str(ARCHIVE), os.O_RDONLY | os.O_NOFOLLOW)
with os.fdopen(fd, 'rb') as source:
    assert digest(source) == ARCHIVE_SHA
    source.seek(0)
    expected, observed, identities = {}, {}, {}
    counts = {'regularFiles': 0, 'directories': 0, 'symlinks': 0, 'regularBytes': 0}
    links, mismatch, mode_counts, top_names = [], [], {}, set()
    block = os.statvfs('/System/Volumes/Data').f_frsize
    file_charge = 0
    with tarfile.open(fileobj=source, mode='r:gz') as tar:
        for m in tar:
            name = safe_name(m.name)
            if name in expected:
                raise ValueError('duplicate member')
            if name != '.':
                top_names.add(name.split('/')[0])
            if name.split('/')[0] in FORBIDDEN:
                raise ValueError('runner configuration present in official archive')
            entry = {'mode': m.mode & 0o7777}
            if m.isfile():
                with tar.extractfile(m) as f:
                    entry.update(type='file', bytes=m.size, sha256=digest(f))
                counts['regularFiles'] += 1
                counts['regularBytes'] += m.size
                file_charge += ((m.size + block - 1) // block) * block
            elif m.isdir():
                entry.update(type='directory')
                counts['directories'] += 1
            elif m.issym():
                target = P(name).parent / m.linkname
                if m.linkname.startswith('/') or '\\' in m.linkname:
                    raise ValueError('absolute archive link')
                levels = []
                for part in target.parts:
                    if part == '..':
                        if not levels:
                            raise ValueError('escaping archive link')
                        levels.pop()
                    elif part != '.':
                        levels.append(part)
                entry.update(type='symlink', target=m.linkname)
                links.append({'path': name, 'target': m.linkname})
                counts['symlinks'] += 1
            else:
                raise ValueError('non-file/directory/link archive member')
            expected[name] = entry
            mode_key = entry['type'] + ':' + oct(entry['mode'])
            mode_counts[mode_key] = mode_counts.get(mode_key, 0) + 1
            p = PAYLOAD if name == '.' else PAYLOAD / name
            ident = record(p)
            identities[name] = ident
            actual = {'mode': stat.S_IMODE(ident['mode'])}
            if stat.S_ISREG(ident['mode']):
                with os.fdopen(os.open(str(p), os.O_RDONLY | os.O_NOFOLLOW), 'rb') as f:
                    actual.update(type='file', bytes=ident['bytes'], sha256=digest(f))
            elif stat.S_ISDIR(ident['mode']):
                actual['type'] = 'directory'
            elif stat.S_ISLNK(ident['mode']):
                actual.update(type='symlink', target=os.readlink(p))
            else:
                raise ValueError('unexpected payload node type')
            observed[name] = actual
            if actual != entry:
                mismatch.append({'path': name, 'fields': sorted(k for k in set(actual) | set(entry) if actual.get(k) != entry.get(k))})
            if record(p) != ident:
                raise ValueError('payload member changed during read')
    if record(ARCHIVE) != archive_identity:
        raise ValueError('archive changed during read')
    for name, ident in identities.items():
        if record(PAYLOAD if name == '.' else PAYLOAD / name) != ident:
            raise ValueError('payload identity changed across full comparison')

root_mode_expected = expected.get('.', {}).get('mode')
root_mode_actual = observed.get('.', {}).get('mode')
entries_identical = not mismatch
space = os.statvfs('/System/Volumes/Data')
source_open = call(['/usr/sbin/lsof', '-nP', '-Fpn', str(ARCHIVE)], 20)
processes = call(['/bin/ps', '-axo', 'pid=,ppid=,etime=,comm='], 10)
matches = [line for line in processes['stdout'].splitlines() if any(str(p) in line for p in [ARCHIVE, PAYLOAD, PROPOSED])]
processes['stdout'] = '\n'.join(matches)
guidance = []
for p in [P('/Users/m1/AGENTS.md'), P('/Users/m1/builds/AGENTS.md')]:
    b = p.read_bytes()
    assert len(b) <= 32 * 1024
    guidance.append({'path': str(p), 'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest(), 'text': b.decode()})

destinations = []
for p in [PROPOSED, *(PROPOSED / role for role in ['debug', 'iphoneos', 'iphonesimulator'])]:
    destinations.append({'path': str(p), 'exists': p.exists() or p.is_symlink(), 'identity': record(p) if p.exists() or p.is_symlink() else None})
metadata_reserve = (counts['directories'] + counts['symlinks'] + 1) * block
per_copy = file_charge + metadata_reserve
result = {'schema': 'otzaria.sdk-runner-payload-readonly/1', 'at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
          'archive': {'path': str(ARCHIVE), 'sha256': ARCHIVE_SHA, 'identity': archive_identity, 'stable': True, 'openFiles': source_open},
          'payload': {'path': str(PAYLOAD), 'reserved': True, 'sourceForCopy': False, 'officialEntriesCompared': counts, 'allEntriesIdentical': entries_identical,
                      'mismatches': mismatch[:30], 'mismatchCount': len(mismatch), 'rootModeExpected': root_mode_expected, 'rootModeActual': root_mode_actual,
                      'officialManifestSHA256': hashlib.sha256(canonical(expected)).hexdigest(), 'actualManifestSHA256': hashlib.sha256(canonical(observed)).hexdigest(),
                      'identityManifestSHA256': hashlib.sha256(canonical(identities)).hexdigest(), 'identitiesStable': True,
                      'officialTopLevelNames': sorted(top_names), 'officialModeCounts': mode_counts, 'officialLinks': links,
                      'forbiddenConfigurationMembers': [], 'privateConfigurationContentRead': False,
                      'officialAllocatedBytesObserved': sum(v['blocks512'] * 512 for v in identities.values())},
          'budget': {'filesystemBlockBytes': block, 'logicalRegularBytesPerCopy': counts['regularBytes'], 'fullCopyRoundedFileBytes': file_charge,
                     'directoryAndLinkBlockAllowancePerCopy': metadata_reserve, 'completePayloadChargeAllowancePerCopy': per_copy,
                     'threeRolePayloadAllowance': 3 * per_copy, 'proofCap': 64 * 1024 * 1024, 'osFloor': 2 * 1024**3,
                     'initialAdmissionBytes': 3 * per_copy + 64 * 1024 * 1024 + 2 * 1024**3,
                     'actualFutureExtractionPeakMeasured': False},
          'availableBytesObserved': space.f_bavail * space.f_frsize, 'destinations': destinations,
          'processCheck': processes, 'guidance': guidance, 'elapsedSeconds': time.monotonic() - started,
          'mutations': {'archive': 0, 'destinationWrites': 0, 'registration': 0, 'listener': 0, 'toolInstallation': 0, 'builds': 0, 'locks': 0}}
print(json.dumps(result, sort_keys=True))
