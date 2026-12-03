#!/usr/bin/env python3
"""Original f003 root preparation with exact R5 prepared-reuse and new-cache inputs; no dispatch."""
import os, pathlib, json, stat, hashlib, subprocess, platform, fcntl, time, argparse
from datetime import datetime, timezone, timedelta

assert os.getuid() == os.geteuid() == 501 and platform.system() == 'Darwin' and platform.machine() == 'arm64'
B = pathlib.Path('/Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor')
I = B / 'managed-complete-884-producer-input-r5'
HISTORY = B / 'managed-complete-884-producer-input-r4'
R = pathlib.Path('/Users/m1/builds/notebook-managed-complete-v1-9b78060c-20261202-r3')
O = B / 'managed-complete-884-producer-r5'
G = pathlib.Path('/Users/m1/caches/anytapy-go1.27.4-build')
M = pathlib.Path('/Users/m1/caches/anytapy-go-mod')
L = B / 'managed-complete-go-cache.lock'
CL = pathlib.Path('/Users/m1/caches/.scaleway-cache-maintenance.lock')
C = I / 'controller/Tools/ManagedDocuments/ProductNative/CompleteRunner'
GO = pathlib.Path('/Users/m1/toolchains/anytapy-go1.27.4/go/bin/go')
DEP = pathlib.Path('/Users/m1/builds/notebook-managed-source-v1-bb18b8ef-20261201/native-dependencies.tar.gz')
began_monotonic = time.monotonic()
preparation_deadline = began_monotonic + 120
os.umask(0o077)
for p in [B, I, I/'root-controls', I/'source-proofs', R, R/'source', M, G]:
    assert p.is_dir() and p.resolve() == p and p.stat().st_uid == 501
assert not O.exists() and not O.is_symlink()
assert L.is_file() and not L.is_symlink() and L.stat().st_uid == 501
for name in ['root-request-inventory-r4.json', 'current-inventory-inventory-r4.json', 'cache-ownership-inventory-r4.json', 'capacity-admission-inventory-r4.json', 'root-producer-admission-inventory-r4.json', 'root-producer-input-preparation-inventory-r4.json']:
    assert not os.path.lexists(I/name)
assert not os.path.lexists(R/'slices/simulator')
assert not os.path.lexists(I/'root-dispatch.json')
for name in ['managed-preparation.json', 'native-dependencies.tar.gz']:
    assert (R/name).is_file() and (R/name).resolve() == R/name
for name in ['tools', 'workspace', 'slices/simulator-r4-failed']:
    assert (R/name).is_dir() and (R/name).resolve() == R/name and (R/name).stat().st_uid == 501
assert not os.path.lexists(R/'slices/simulator-r4-failed/tmp')

def bounded(maximum):
    left = preparation_deadline - time.monotonic()
    assert left > 0, 'root-input-preparation-deadline'
    return min(maximum, left)

def digest(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            bounded(1)
            h.update(b)
    return h.hexdigest()

def pin(p):
    bounded(1)
    assert p.resolve() == p
    s = p.lstat()
    assert stat.S_ISREG(s.st_mode) and s.st_nlink == 1 and s.st_uid == 501
    return {'path': str(p), 'bytes': s.st_size, 'sha256': digest(p)}

def check(p, n, h):
    q = pin(p)
    assert q['bytes'] == n and q['sha256'] == h, str(p)
    return q

def write(p, value):
    bounded(1)
    raw = (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + '\n').encode()
    fd = os.open(str(p), os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    assert p.read_bytes() == raw
    return pin(p)



def verify_empty_cache(creation):
    # Root creates the directory separately. This helper only observes the exact
    # fixed path and refuses an existing populated or replaced cache.
    cache_path = pathlib.Path('/Users/m1/caches/anytapy-go1.27.4-build')
    assert creation['path'] == str(cache_path) and creation['uid'] == 501
    assert creation['mode'] == '0700' and creation['allocatedBytes'] == 0
    assert creation['empty'] is True and cache_path.resolve() == cache_path
    st = cache_path.lstat()
    assert stat.S_ISDIR(st.st_mode) and st.st_uid == 501 and stat.S_IMODE(st.st_mode) == 0o700
    assert (st.st_dev, st.st_ino) == (creation['device'], creation['inode'])
    assert not any(cache_path.iterdir()), 'fresh-project-cache-must-still-be-empty'

def root_request(path, expected_sha):
    assert path == I/'root-controls/preparation-request-inventory-r4.json' and path.resolve() == path
    rp = pin(path)
    assert rp['bytes'] <= 32768 and rp['sha256'] == expected_sha
    q = json.loads(path.read_bytes())
    required = {'schema','state','controlSourceCommit','deadlineUTC','remainingPeerGrowthBytes','maximumOwnedRSSBytes','coordinationReference','pairTerminalRootReview','peerReconciliation','wrapperSourceReview','preparerSourceReview','nativeTerminalCopy','relayTerminalCopy','buildCacheCreation','retentionMapping','preparationInventory'}
    assert set(q) == required and q['schema'] == 'pro02-managed-complete-r5-root-preparation-request-v1'
    assert q['state'] == 'ROOT_AUTHORIZED_ONE_R5_INPUT_PREPARATION'
    assert q['controlSourceCommit'] == 'd3210a504518813c6980b8f45bc9323bf21e0343'
    assert type(q['remainingPeerGrowthBytes']) is int and q['remainingPeerGrowthBytes'] == 2*(1 << 30)
    assert q['maximumOwnedRSSBytes'] == 4 * (1 << 30)
    assert isinstance(q['coordinationReference'], str) and 0 < len(q['coordinationReference']) <= 2048
    until = datetime.fromisoformat(q['deadlineUTC'])
    assert until.tzinfo is not None and until.utcoffset().total_seconds() == 0
    assert q['deadlineUTC'] == until.isoformat(), 'use-one-canonical-original-UTC-deadline-string'
    assert 300 < (until-datetime.now(timezone.utc)).total_seconds() <= 3600
    expected_paths = {
      'pairTerminalRootReview': HISTORY/'source-proofs/paired-r2-terminal-root-review.json',
      'peerReconciliation': I/'source-proofs/current-peer-reconciliation-inventory-r4.json',
      'wrapperSourceReview': I/'source-proofs/r5-inventory-revision-root-source-review-r4.json',
      'preparerSourceReview': I/'source-proofs/r5-inventory-revision-preparer-root-source-review-r4.json',
      'nativeTerminalCopy': HISTORY/'source-proofs/paired-r2-native-result.json',
      'relayTerminalCopy': HISTORY/'source-proofs/paired-r2-relay-result.json',
      'buildCacheCreation': I/'source-proofs/fresh-build-cache-root-proof.json',
      'retentionMapping': I/'reuse-proofs/root-r4-retention-mapping.json',
      'preparationInventory': I/'reuse-proofs/r4-preparation-current-inventory-r4.json'}
    proofs = {}
    values = {}
    for role, expected_path in expected_paths.items():
        p = q[role]
        assert set(p) == {'path','bytes','sha256'} and p['path'] == str(expected_path)
        assert type(p['bytes']) is int and 0 < p['bytes'] <= 8*1024*1024
        proofs[role] = check(expected_path, p['bytes'], p['sha256'])
        values[role] = json.loads(expected_path.read_bytes())
    assert proofs['pairTerminalRootReview']['bytes'] == 8937 and proofs['pairTerminalRootReview']['sha256'] == '6001405021a2f9ffa4d866959d493e582d9199ac87882faaf0e9a802e86d973d'
    pair = values['pairTerminalRootReview']
    assert pair['contract'] == 'pro02-root-paired-status-ack-drain-qualification-v1'
    assert pair['state'] == 'ROOT_QUALIFIED_ONE_ORIGINAL_PAIRED_STATUS_ACK_AND_DRAIN'
    assert pair['nativeControlCommit'] == 'f7676804e9e2fed32ca68c8c1cf5629cab762ffb'
    assert pair['swiftControlCommit'] == '4cb327ca95caa130a9b3b9e1d7c0310aeab301d3'
    assert pair['nativeSourceCommit'] == '884f17a5450f3d2a384a9572fafb6a0f2a36ad61'
    assert pair['swiftSourceCommit'] == '6843cf2a012940d9048c97e52dbc99b5640eb812'
    for flag in ('nativeOwnedGroupDrained','macOwnedGroupsAndObservedDescendantsGone',
                 'resourceHandbackEligible','pairedStatusACKDrainQualified'):
        assert pair[flag] is True
    for flag in ('productionActivation','embeddedNativeArtifactAccepted','UIKitAccepted','fullThreeApplicationAccepted'):
        assert pair[flag] is False
    for role, job in (('native','job_13595a06eb3d'),('mac','job_9678a4043a22')):
        terminal = pair['actualTerminals'][role]
        assert terminal['jobID'] == job and terminal['exitCode'] == 0
        began = datetime.fromisoformat(terminal['startedUTC'])
        ended = datetime.fromisoformat(terminal['finishedUTC'])
        assert began.tzinfo is not None and ended.tzinfo is not None
        assert began.timestamp() <= ended.timestamp() <= time.time()
    for source_role, copy_role, expected_bytes, expected_sha in (
      ('nativeResult','nativeTerminalCopy',5631,'73bd562954cef0aee134fc10b385551d52e767f189bbf589edc26fe86c5064c7'),
      ('relayResult','relayTerminalCopy',83255,'4980041e773ed3b64b91058f0ce3d6297f5e273baafdae59eb72d9285c90e164')):
        original = pair[source_role]
        assert set(original) == {'path','bytes','sha256'}
        assert original['path'].startswith('/mnt/development/projects/evidence/pro02-structural-complete-status-drain-http-20261202/')
        assert original['bytes'] == expected_bytes and original['sha256'] == expected_sha
        assert all(original[k] == proofs[copy_role][k] for k in ('bytes','sha256'))
    creation = values['buildCacheCreation']
    assert creation['schema'] == 'pro02-managed-complete-r5-fresh-build-cache-root-proof-v1'
    assert creation['state'] == 'ROOT_CREATED_FRESH_EMPTY_PROJECT_BUILD_CACHE'
    assert creation['previousPathAbsent'] is True and creation['createdSeparatelyByRoot'] is True
    assert creation['retainedCompatibleBuildCache'] is False and creation['warmCacheReused'] is False and creation['cacheFilesCopied'] == 0
    assert creation['sourceFilesCopied'] == 0 and creation['producerInvocations'] == 0
    created = datetime.fromisoformat(creation['createdUTC'])
    assert created.tzinfo is not None and max(datetime.fromisoformat(pair['actualTerminals'][r]['finishedUTC']).timestamp() for r in ('native','mac')) <= created.timestamp() <= time.time()
    verify_empty_cache(creation)
    peers = values['peerReconciliation']
    assert peers['schema'] == 'pro02-managed-complete-r5-current-peer-reconciliation-v1'
    assert peers['state'] == 'ROOT_RECONCILED_CURRENT_PEER_ALLOCATION'
    assert peers['remainingPeerGrowthBytes'] == q['remainingPeerGrowthBytes']
    assert peers['coordinationReference'] == q['coordinationReference']
    assert peers['memoryForecastBytes'] == 2*(1 << 30) and peers['maximumOwnedRSSBytes'] == q['maximumOwnedRSSBytes']
    assert peers['cacheExclusiveUseReconciled'] is True and peers['pairAllocationClosed'] is True
    assert 0 <= time.time()-datetime.fromisoformat(peers['observedUTC']).timestamp() <= 900
    review = values['wrapperSourceReview']
    assert review['schema'] == 'pro02-managed-complete-r5-dispatch-root-review-v1'
    assert review['state'] == 'SOURCE_REVIEWED_NOT_ACTUAL_ADMISSION'
    assert review['baseControlSourceCommit'] == '8cf1cf907495b8c0efc79de41d24de01717f10e3'
    assert review['sourceRevision'] == 'IMMUTABLE_CURRENT_INVENTORY_R4'
    revision_independent = review['independentReview']
    assert set(revision_independent) == {'path','bytes','sha256'}
    assert revision_independent['path'] == str(I/'source-proofs/r5-inventory-revision-independent-source-review-r4.json')
    assert type(revision_independent['bytes']) is int and 0 < revision_independent['bytes'] <= 128*1024
    proofs['revisionIndependentSourceReview'] = check(pathlib.Path(revision_independent['path']), revision_independent['bytes'], revision_independent['sha256'])
    assert digest(I/'root-controls/dispatch_r5_inventory_r4.py') == review['dispatcherSHA256']
    assert review['dispatcherSHA256'] == '29e239b59ccd3d10d125eb2863b254c94146e0b59cf922f2781073a648b68295'
    assert review['originalDispatcherSHA256'] == '721519522edd44fe49fb53db60d3af30cde836ac781e481188e7cb80ffa41de6'
    assert review['controlSourceCommit'] == q['controlSourceCommit']
    assert review['runnerSHA256'] == 'ac210bca47d904e5f5c01f6fbc58546d3297e614f7ff31fd8f341b255c8378f6'
    assert review['guardSHA256'] == 'a82b4be9d0a9f7d696f39d5ec93bcd6e84bff644b81bb64dbad073b83f38198f'
    assert review['sourceInputsSHA256'] == '4529b5c0013342a861c574839ffc2c08aef5c3cc16db6a4020c79b38318677ec'
    preparation_review=values['preparerSourceReview']
    assert preparation_review['schema']=='pro02-managed-complete-r5-preparation-root-review-v1'
    assert preparation_review['state']=='SOURCE_REVIEWED_NOT_ACTUAL_ADMISSION'
    assert preparation_review['preparerSHA256']==digest(I/'root-controls/prepare_r5_admission_inventory_r4.py')
    assert preparation_review['originalPreparerSHA256']=='f003c39f57b2380e259683b424f13cdfd04e7fad578ca3b90990c512b6620668'
    assert preparation_review['creatorSHA256']=='daba63ee06c2acb5ad040919212606c270e44eeccc28e715263af1ab652aed94'
    assert preparation_review['dispatcherSHA256']==review['dispatcherSHA256']
    assert preparation_review['controlSourceCommit']==q['controlSourceCommit']
    return q, rp, proofs

ap = argparse.ArgumentParser(description='Original root-only R5 input preparation; no producer, source materialization, MAP or dispatch.')
ap.add_argument('--request-sha256', required=True)
args = ap.parse_args()
assert pathlib.Path(__file__).resolve() == I/'root-controls/prepare_r5_admission_inventory_r4.py'
request, preparation_request_pin, request_proofs = root_request(I/'root-controls/preparation-request-inventory-r4.json', args.request_sha256)
preparation_deadline = min(preparation_deadline, time.monotonic() + (datetime.fromisoformat(request['deadlineUTC'])-datetime.now(timezone.utc)).total_seconds()-300)
assert not (I/'root-dispatch.json').exists()
assert (I/'static-stage-result.json').is_file()
check(I/'root-static-bootstrap-result.json',4459,'a229cdf2093e55f7e893853a964d79cc4dcd07f4aa57e6d16ba4aad4f5a0f90a')
check(I/'static-stage-result.json',25005,'18ce22b368b29e57d0fdbf162d33cc12051bae0274471136707de9c8243435a5')
stage = json.loads((I/'static-stage-result.json').read_bytes())
assert stage['state'] == 'STATIC_CONTROLS_STAGED_NO_ADMISSION' and stage['sourceCommit'] == '8cf1cf907495b8c0efc79de41d24de01717f10e3'
assert stage['fileCount'] == 64 and stage['nativeSourceFilesCopied'] == 0
for row in stage['files']:
    check(pathlib.Path(row['path']), row['bytes'], row['sha256'])
runner = check(C/'run_managed_complete_inventory_r4.py', 44769, 'ac210bca47d904e5f5c01f6fbc58546d3297e614f7ff31fd8f341b255c8378f6')
guard = check(C/'owned_producer_guard.py', 25482, 'a82b4be9d0a9f7d696f39d5ec93bcd6e84bff644b81bb64dbad073b83f38198f')
inputs = check(C/'source-inputs-inventory-r4.json', 50514, '4529b5c0013342a861c574839ffc2c08aef5c3cc16db6a4020c79b38318677ec')
check(C/'admission-inventory-r4.template.json', 4874, '413e74b4456535e38782368ad38e7aaa09ed1d89bff201f47a72910a5541956d')
base_source_review = check(I/'source-proofs/root-source-publication-review.json', 5031, '849fd7bd067fa2f538137ef2713625a46a189045633aebd477d829287bf9ba4a')
base_independent = check(I/'source-proofs/independent-prepared-source-review.json', 15376, 'be927da0f6a9ba5616528a44ebabbf6c66b91d3f2c8f0f7ddd2d73dae6c25cf1')
source_review = request_proofs['wrapperSourceReview']
independent = request_proofs['revisionIndependentSourceReview']
gp = check(GO, 16190880, 'd4f87582b3289f95d5913feeda16a0682e6ec9ac37b48a600b32b00fb58b1b81')
dp = check(DEP, 55038316, 'a20d84bcffa31bab35909ad0555142ec5b1f54f07c1482fb023675ad81309159')
material = check(R/'managed-complete-source-copy.json', 1815, '08b80d720fd095c91cc96b4d00795a0ff835ff7a5c605cf0b3f676a5cfa164ae')
j = json.loads((C/'source-inputs-inventory-r4.json').read_bytes())
for rel, x in j['originalProducerFiles'].items():
    check(I/'controller'/rel, x['bytes'], x['sha256'])
    assert stat.S_IMODE((I/'controller'/rel).stat().st_mode) == (int(x['gitMode'],8) & 0o777)
for rel, expected_sha256 in j['nativeLocks'].items():
    assert isinstance(expected_sha256, str) and pin(R/'source'/rel)['sha256'] == expected_sha256

cs = CL.lstat()
assert stat.S_ISREG(cs.st_mode) and cs.st_uid == 501 and cs.st_nlink == 1 and CL.resolve() == CL
clfd = os.open(str(CL), os.O_RDONLY | os.O_NOFOLLOW)
lock_wait_end = min(preparation_deadline,time.monotonic() + 20)
while True:
    try:
        fcntl.flock(clfd, fcntl.LOCK_SH | fcntl.LOCK_NB)
        break
    except BlockingIOError:
        if time.monotonic() >= lock_wait_end:
            holders = subprocess.run(['/usr/sbin/lsof', '-n', '-P', '-Fpcufln', str(CL)], capture_output=True, text=True, timeout=bounded(3))
            print(json.dumps({'state': 'PREPARATION_REFUSED_MAINTENANCE_LOCK', 'pid': os.getpid(), 'holderMetadata': holders.stdout, 'holderExit': holders.returncode, 'producerInvocations': 0}), flush=True)
            raise
        time.sleep(min(0.2, max(0, lock_wait_end-time.monotonic())))
assert os.fstat(clfd).st_ino == cs.st_ino == CL.stat().st_ino

lfd = os.open(str(L), os.O_RDWR | os.O_NOFOLLOW)
fcntl.flock(lfd, fcntl.LOCK_EX | fcntl.LOCK_NB)
creation_pin = request_proofs['buildCacheCreation']
check(pathlib.Path(creation_pin['path']), creation_pin['bytes'], creation_pin['sha256'])
creation = json.loads(pathlib.Path(creation_pin['path']).read_bytes())
verify_empty_cache(creation)
ls = os.fstat(lfd)
assert (ls.st_dev,ls.st_ino,ls.st_uid)==(L.lstat().st_dev,L.lstat().st_ino,501)
assert stat.S_ISREG(ls.st_mode) and ls.st_nlink==1
assert creation['maintenanceLockHeldDuringCreation']=={'path':str(CL),'device':cs.st_dev,'inode':cs.st_ino,'uid':cs.st_uid}
assert creation['exclusiveCacheLockHeldDuringCreation']=={'path':str(L),'device':ls.st_dev,'inode':ls.st_ino,'uid':ls.st_uid}

mapping_pin = request_proofs['retentionMapping']
prepared_pin = request_proofs['preparationInventory']
mapping = json.loads(pathlib.Path(mapping_pin['path']).read_bytes())
prepared = json.loads(pathlib.Path(prepared_pin['path']).read_bytes())
assert mapping['schema']=='pinkha-r4-prepared-reuse-retention-v1' and mapping['state']=='ROOT_QUALIFIED_R4_RETENTION_MAPPING'
assert mapping['root']==str(R) and mapping['originalSlice']==str(R/'slices/simulator') and mapping['retainedSlice']==str(R/'slices/simulator-r4-failed')
assert mapping['temporaryDisposition']=='RETIRED_BY_SEPARATE_ROOT_QUALIFIED_ACTION'
assert mapping['retainedSliceFullyChargedInRoot'] is True and mapping['originalFailureRewritten'] is False
retirement_pin=mapping['temporaryRetirementQualification']
assert set(retirement_pin)=={'path','bytes','sha256'} and retirement_pin['path']==str(I/'reuse-proofs/r4-temporary-retirement-root-review.json')
check(pathlib.Path(retirement_pin['path']),retirement_pin['bytes'],retirement_pin['sha256'])
retirement=json.loads(pathlib.Path(retirement_pin['path']).read_bytes())
assert retirement['schema']=='pro02-root-r4-compiler-tmp-retirement-v1' and retirement['state']=='ROOT_QUALIFIED_R4_COMPILER_TMP_RETIREMENT'
assert prepared['schema']=='pinkha-r4-prepared-reuse-current-inventory-v1' and prepared['state']=='ROOT_QUALIFIED_R4_PREPARATION_CURRENT_INVENTORY'
assert prepared['root']==str(R) and prepared['uid']==501 and prepared['producerCommit']=='f466fb5e9544327c8a748e1ddb5336a23cde1412'
assert prepared['nativeCommit']=='884f17a5450f3d2a384a9572fafb6a0f2a36ad61' and prepared['sourceManifestSHA256']=='9b78060cf3e5ff4163716e17838fbd6af6d7e03840295f0c5c4016f129ab9e3f'
assert prepared['retentionMappingSHA256']==mapping_pin['sha256'] and prepared['sourceAfterSHA256']=='e20dc5a4bd259166d869864613c939cdbd6e244681478489871e81a290f921e5'
assert 0 <= time.time()-datetime.fromisoformat(prepared['observedUTC']).timestamp() <= 900
expected_prepared=j['r4PreparedReuse']['historicalPreparedFiles']
assert len(expected_prepared)==25 and set(prepared['files'])==set(expected_prepared)
for relative,row in prepared['files'].items():
    assert set(row)=={'path','bytes','sha256','mode','uid','gid','nlink'}
    assert row['path']==str(R/relative) and row['uid']==501 and row['nlink']==1
    assert all(row[k]==expected_prepared[relative][k] for k in ('path','bytes','sha256','mode','uid'))
# The same bounded before-source worker rehashes the25 actual prepared
# bodies and41 retained originals under its own producer/cache locks.
for known in j['r4PreparedReuse']['knownProofs'].values():
    check(pathlib.Path(known['path']),known['bytes'],known['sha256'])

ps = subprocess.check_output(['/bin/ps', '-axo', 'pid=,ppid=,pgid=,uid=,lstart=,command='], text=True, timeout=bounded(5))
compilers, uses = [], []
for line in ps.splitlines():
    fs = line.strip().split(None, 9)
    if len(fs) < 10:
        continue
    argv = fs[9]
    exe = argv.split()[0]
    name = pathlib.Path(exe).name
    assert name not in ['go','gomobile','gobind'] and '/go/pkg/tool/' not in exe and '/anytapy-go1.27.4/' not in exe, 'fresh-unreconciled-native-cache-writer'
    row = {'pid': int(fs[0]), 'uid': int(fs[3]), 'start': ' '.join(fs[4:9]), 'executable': exe, 'argvSHA256': hashlib.sha256(argv.encode()).hexdigest(), 'scope': 'independent Apple tool; no PRO02 root/cache argv reference; current pinned peer reconciliation required'}
    if any(s in name for s in ['xcodebuild', 'swift-frontend', 'swift-build', 'swift-test', 'gomobile', 'gobind', 'clang']) or name == 'go':
        compilers.append(row)
    if int(fs[0]) != os.getpid() and any(str(p) in argv for p in [R, G, M, B/'complete-direct-mac-r2-evidence', B/'complete-status-drain-runtime-r2']):
        uses.append(row)
assert not uses, 'active-root-or-cache-reference'
df = subprocess.check_output(['/bin/df', '-k', '/System/Volumes/Data'], text=True, timeout=bounded(5))
free = int(df.splitlines()[-1].split()[3]) * 1024
allocated = {str(p): int(subprocess.check_output(['/usr/bin/du', '-sk', str(p)], text=True, timeout=bounded(15)).split()[0]) * 1024 for p in [R, I, M, G]}
assert allocated[str(G)] == 0, 'fresh-cache-must-have-zero-original-du-baseline'
floor, peer, cap = 4*(1 << 30), request['remainingPeerGrowthBytes'], 4*(1 << 30)
initial = allocated[str(R)] + allocated[str(I)]
print(json.dumps({'state':'FRESH_R5_CAPACITY_OBSERVATION_BEFORE_ADMISSION','pid':os.getpid(),'freeDiskBytes':free,'initialChargedBytes':initial,'peerAllowanceBytes':peer,'requiredFreeBytes':floor+peer+cap-initial,'compilerCensus':compilers}),flush=True)
assert initial + 16*(1 << 20) <= cap and free >= floor + peer + max(16*(1 << 20), cap - initial)
memory = subprocess.run(['/usr/bin/memory_pressure','-Q'],capture_output=True,text=True,timeout=bounded(5))
swap = subprocess.run(['/usr/sbin/sysctl','vm.swapusage'],capture_output=True,text=True,timeout=bounded(5))
assert memory.returncode == 0 and swap.returncode == 0
df = subprocess.check_output(['/bin/df', '-k', '/System/Volumes/Data'], text=True, timeout=bounded(5))
free = int(df.splitlines()[-1].split()[3]) * 1024
assert free >= floor + peer + max(16*(1 << 20), cap - initial)
# All fresh metadata and writes below remain under maintenance SH/cache EX.
started = datetime.now(timezone.utc)
deadline = datetime.fromisoformat(request['deadlineUTC'])
assert 300 < (deadline-started).total_seconds() <= 3600
assert 0 <= time.time()-datetime.fromisoformat(prepared['observedUTC']).timestamp() <= 900
assert 0 <= time.time()-datetime.fromisoformat(json.loads(pathlib.Path(request_proofs['peerReconciliation']['path']).read_bytes())['observedUTC']).timestamp() <= 900
verify_empty_cache(creation)
assert allocated[str(M)] == creation['moduleCacheAllocatedBytesBeforeAndAfter']
identities = {}
for p in (R,I,M,G):
    st=p.lstat()
    assert stat.S_ISDIR(st.st_mode) and p.resolve()==p and st.st_uid==501 and not st.st_mode & 0o022
    identities[str(p)]={'path':str(p),'device':st.st_dev,'inode':st.st_ino,'uid':st.st_uid,'gid':st.st_gid,'mode':stat.S_IMODE(st.st_mode)}
for p in (R,I,M):
    assert identities[str(p)]==creation['preservedDirectoryIdentities'][str(p)]
assert identities[str(G)]['gid']==20 and identities[str(G)]['mode']==0o700
assert not os.path.lexists(O) and not os.path.lexists(I/'root-dispatch.json')
assert not os.path.lexists(R/'slices/simulator') and not os.path.lexists(R/'slices/simulator-r4-failed/tmp')
paths={'input':str(I),'root':str(R),'output':str(O),'goCache':str(G),'moduleCache':str(M)}
current={
    'schema':'pinkha-managed-complete-current-inventory-v1',
    'observedUTC':started.isoformat(),'uid':501,'hostname':platform.node(),
    'sourceManifestSHA256':'9b78060cf3e5ff4163716e17838fbd6af6d7e03840295f0c5c4016f129ab9e3f',
    'paths':paths,'producerRootIdle':True,'remainingPeerGrowthBytes':peer,
    'freeDiskBytes':free,'initialAllocatedBytesByPath':allocated,'compilerCensus':compilers,
    'rootOrCacheArgvReferences':uses,'originalProducerFilesRehashed':54,'nativeLocksRehashed':len(j['nativeLocks']),
    'memoryObservation':{'exitCode':memory.returncode,'stdout':memory.stdout[-1500:]},
    'swapObservation':{'exitCode':swap.returncode,'stdout':swap.stdout[-1500:]},
    'nativeDependencyArchive':dp,'sourceMaterialization':material,
    'cacheBuildWasAbsent':True,'cacheBuildCreatedEmpty':True,'buildCacheCreationProof':creation_pin,
    'warmCacheReused':False,'retainedCompatibleBuildCache':False,
    'existingCachesObserved':identities,
    'retentionMapping':mapping_pin,'retainedR4PreparationCurrentInventory':prepared_pin,
    'preparedObservedUTCNotRenewed':prepared['observedUTC'],
    'compilerInvocations':0,'runtimeInvocations':0}
cp=write(I/'current-inventory-inventory-r4.json',current)
cache={
    'state':'ROOT_RECONCILED_EXCLUSIVE_MUTABLE_CACHE_USE','cachePaths':[str(G),str(M)],
    'deadlineUTC':request['deadlineUTC'],'coordinationReference':request['coordinationReference'],
    'cooperatingOwnerLock':str(L),'lockIdentity':{'inode':ls.st_ino,'device':ls.st_dev,'uid':ls.st_uid},
    'maintenanceLock':{'path':str(CL),'inode':cs.st_ino,'device':cs.st_dev,'uid':cs.st_uid,
                       'mode':'shared advisory, required through whole invocation'},
    'buildCacheCurrentIdentityAndAllocation':{**identities[str(G)],'allocatedBytes':allocated[str(G)]},
    'moduleCacheCurrentIdentityAndAllocation':{**identities[str(M)],'allocatedBytes':allocated[str(M)]},
    'newEmptyBuildCache':True,'warmCacheReused':False,'retainedCompatibleBuildCache':False,
    'buildCacheCreationProof':creation_pin,
    'currentRootAndCacheUsers':uses,
    'cacheBaselinePolicy':'The build cache was separately created at its exact absent disposable path. Its current allocation is zero; the original module cache remains. Original a82 takes one actual total-cache baseline, then charges positive total growth without a reset. This preparer creates/clears neither cache.',
    'buildCacheForecast':'No warm-build or completion guarantee. Whole4GiB charged cap, separate4GiB OS floor and2GiB peer allowance. No automatic retry or cap increase.',
    'preparationLeaseOnly':'Preparation releases both locks. The original dispatcher freshly takes maintenanceSH/cacheEX, releases only temporary cacheEX, and inherits maintenanceSH through exec to unchanged8cf.'}
kp=write(I/'cache-ownership-inventory-r4.json',cache)
# R5 dispatcher consumes this exact closed shape. The root preparation request
# remains a different immutable input, avoiding a request/cache hash cycle.
dispatch_request={
    'schema':'pro02-managed-complete-r5-root-dispatch-request-v1',
    'state':'ROOT_AUTHORIZED_ONE_R5_PREPARED_REUSE_DISPATCH',
    'controlSourceCommit':request['controlSourceCommit'],'deadlineUTC':request['deadlineUTC'],
    'remainingPeerGrowthBytes':peer,'maximumOwnedRSSBytes':request['maximumOwnedRSSBytes'],
    'coordinationReference':request['coordinationReference'],
    'pairTerminalRootReview':request_proofs['pairTerminalRootReview'],
    'peerReconciliation':request_proofs['peerReconciliation'],
    'wrapperSourceReview':request_proofs['wrapperSourceReview'],
    'nativeTerminalCopy':request_proofs['nativeTerminalCopy'],
    'relayTerminalCopy':request_proofs['relayTerminalCopy'],'cacheOwnership':kp}
request_pin=write(I/'root-request-inventory-r4.json',dispatch_request)
required=floor+peer+max(16*(1 << 20),cap-initial)
capacity={
    'schema':'pro02-native-complete-actual-capacity-admission-v1',
    'state':'ROOT_ADMITTED_SINGLE_SIMULATOR_PRODUCER_EXISTING_PREPARED_REUSE',
    'observedUTC':started.isoformat(),'deadlineUTC':request['deadlineUTC'],'uid':501,
    'sourceManifestSHA256':current['sourceManifestSHA256'],'freeDiskBytes':free,
    'fullInitialRootInputOutputAllocatedBytes':initial,'initialAllocatedBytesByPath':allocated,
    'totalOwnCapBytes':cap,'minimumSystemFreeBytes':floor,'remainingPeerGrowthBytes':peer,
    'receiptReserveBytes':16*(1 << 20),'remainingOwnBudgetBytes':cap-initial,
    'requiredInitialFreeBytes':required,'maximumOwnedRSSBytes':4*(1 << 30),
    'memoryForecastBytes':2*(1 << 30),'goJobs':1,'maximumWorkSeconds':3000,'dispatchTimeoutSeconds':3600,
    'drainReserveSeconds':125,'verificationMaximumSeconds':60,'finalReceiptReserveSeconds':15,
    'sourceReview':source_review,'independentReview':independent,
    'baseSourceReview':base_source_review,'baseIndependentReview':base_independent,
    'coordinationReference':request['coordinationReference'],
    'pairTerminalRootReview':request_proofs['pairTerminalRootReview'],
    'currentPeerReconciliation':request_proofs['peerReconciliation'],
    'wrapperSourceReview':request_proofs['wrapperSourceReview'],
    'buildCacheCreationProof':creation_pin,'warmCacheReused':False,
    'preparerSourceReview':request_proofs['preparerSourceReview'],
    'freshRootRequest':request_pin,'preparationRequest':preparation_request_pin,
    'retentionMapping':mapping_pin,'currentPreparedInventory':prepared_pin,
    'memoryObservation':current['memoryObservation'],'swapObservation':current['swapObservation'],
    'actualSourceCopy':material,'futureActualArtifact':None,'runtimeAdmission':False}
capacity_pin=write(I/'capacity-admission-inventory-r4.json',capacity)
a=json.loads((C/'admission-inventory-r4.template.json').read_bytes())
assert a['state']=='UNADMITTED_SOURCE_TEMPLATE' and a['preparedReuse']['proofs']==j['r4PreparedReuse']['knownProofs']
a.update(state='ROOT_ADMITTED_SINGLE_INVOCATION',runnerSHA256=runner['sha256'],guardSHA256=guard['sha256'],sourceInputsSHA256=inputs['sha256'],goJobs=1)
a['reservation'].update(deadlineUTC=request['deadlineUTC'],remainingPeerGrowthBytes=peer,maximumOwnedRSSBytes=4*(1 << 30))
a['proofs']={'currentInventory':cp,'sourceMaterialization':material,'cacheOwnership':kp,'toolchain':gp}
a['actualSourceReview']=source_review
a['actualCapacityAdmission']=capacity_pin
a['actualIndependentRootQualification']=independent
a['preparedReuse']['retentionMapping']=mapping_pin
a['preparedReuse']['preparationInventory']=prepared_pin
a['note']='One original f466 simulator bind through the exactd321 inventory-path successor after unchanged R4 mapping and a newly observed qualified current25, original paired R2 proof and fresh root source/cache/peer/capacity intake. The build cache is newly created and empty; the module cache is retained. Original fullROOT charge,4GiB own/4GiB OS/2GiB peer, jobs1 and all worker/drain/artifact gates remain. No source recopy, automatic retry, runtime/UI acceptance or rewritten R4 failure.'
assert a['reservation']['incrementalDiskBytes']==cap and a['reservation']['systemMarginBytes']==floor
assert a['reservation']['drainReserveSeconds']==125 and a['reservation']['maximumWorkSeconds']==3000
assert a['reservation']['dispatchTimeoutSeconds']==3600 and a['reservation']['verificationMaximumSeconds']==60 and a['reservation']['finalReceiptReserveSeconds']==15
assert 300 < (deadline-datetime.now(timezone.utc)).total_seconds() <= 3600
assert 0 <= time.time()-datetime.fromisoformat(prepared['observedUTC']).timestamp() <= 900
ad=write(I/'root-producer-admission-inventory-r4.json',a)
receipt={
    'schema':'pro02-native-complete-root-input-preparation-v1','state':'ROOT_INPUT_PREPARED_NOT_DISPATCHED',
    'finishedUTC':datetime.now(timezone.utc).isoformat(),'admission':ad,'currentInventory':cp,
    'cacheOwnership':kp,'capacityAdmission':capacity_pin,'rootRequest':request_pin,
    'preparationRequest':preparation_request_pin,'existingBuildCache':str(G),'existingCooperatingLock':str(L),
    'maintenanceLockIdentity':cache['maintenanceLock'],
    'controllerSource':'d3210a504518813c6980b8f45bc9323bf21e0343',
    'producerSource':'f466fb5e9544327c8a748e1ddb5336a23cde1412',
    'compilerInvocations':0,'producerInvocations':0,'runtimeInvocations':0,
    'originalNativeSourceChanged':False,'nativeSourceFilesCopied':0,
    'cacheCreatedByThisPreparation':False,'cacheCreatedSeparatelyByRoot':True,
    'buildCacheCreationProof':creation_pin,'warmCacheReused':False,
    'existingCachePermissionsChangedByThisPreparation':False,
    'pairTerminalRootReview':request_proofs['pairTerminalRootReview'],
    'currentPeerReconciliation':request_proofs['peerReconciliation'],
    'preparerSourceReview':request_proofs['preparerSourceReview'],
    'retentionMapping':mapping_pin,'currentPreparedInventory':prepared_pin,
    'preparedObservedUTCNotRenewed':prepared['observedUTC'],
    'retainedOriginalR4Result':j['r4PreparedReuse']['knownProofs']['originalResult'],
    'retainedOriginalR4Status':'FAIL','originalR4FailureRewritten':False,
    'retainedPostFailureSource':j['r4PreparedReuse']['knownProofs']['postFailureSource'],
    'canonicalSliceAbsent':True,'retainedSliceFullyChargedInRoot':True}
rp=write(I/'root-producer-input-preparation-inventory-r4.json',receipt)
os.close(lfd)
os.close(clfd)
fd=os.open(str(I),os.O_RDONLY)
os.fsync(fd)
os.close(fd)
print(json.dumps({'state':receipt['state'],'admission':ad,'preparation':rp,'rootRequest':request_pin,
                  'deadlineUTC':request['deadlineUTC'],'freeDiskBytes':free,'initialChargedBytes':initial,
                  'requiredFreeBytes':required,'warmCacheReused':False,'compilerInvocations':0,'producerInvocations':0}),flush=True)
