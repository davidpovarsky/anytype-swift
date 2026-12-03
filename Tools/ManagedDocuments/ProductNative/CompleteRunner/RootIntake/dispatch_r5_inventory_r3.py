#!/usr/bin/env python3
"""Exact original root lock/exec dispatch with R5 prepared-reuse pins."""
import os, pathlib, stat, json, hashlib, fcntl, subprocess, platform, time, argparse
from datetime import datetime, timezone

assert os.getuid() == 501 and platform.system() == 'Darwin' and platform.machine() == 'arm64'
B = pathlib.Path('/Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor')
I = B/'managed-complete-884-producer-input-r5'
O = B/'managed-complete-884-producer-r5'
HISTORY = B/'managed-complete-884-producer-input-r4'
A = I/'root-producer-admission-inventory-r3.json'
ap = argparse.ArgumentParser(description='One root-pinned R5 original prepared producer dispatch; no retry.')
ap.add_argument('--admission-sha256', required=True)
ap.add_argument('--request-sha256', required=True)
args = ap.parse_args()
assert pathlib.Path(__file__).resolve() == I/'root-controls/dispatch_r5_inventory_r3.py'
raw = A.read_bytes()
assert len(raw) <= 128*1024 and hashlib.sha256(raw).hexdigest() == args.admission_sha256
a = json.loads(raw)
assert a['schema'] == 'pinkha-managed-complete-producer-admission-v1' and a['state'] == 'ROOT_ADMITTED_SINGLE_INVOCATION'
assert a['runnerSHA256'] == 'd7001220864327cc625ae35fd85c95a037146367ae3bcb4524205faa2fcfa4a8'
assert a['guardSHA256'] == 'a82b4be9d0a9f7d696f39d5ec93bcd6e84bff644b81bb64dbad073b83f38198f'
assert a['sourceInputsSHA256'] == '0612a63b05daa896af9ccb01ad238f0136427a4020770d5bcc3160aa53b3727c'
assert a['producerCommit'] == 'f466fb5e9544327c8a748e1ddb5336a23cde1412'
assert a['nativeCommit'] == '884f17a5450f3d2a384a9572fafb6a0f2a36ad61'
assert a['paths'] == {'input':str(I),'output':str(O),
    'root':'/Users/m1/builds/notebook-managed-complete-v1-9b78060c-20261202-r3',
    'goCache':'/Users/m1/caches/anytapy-go1.27.4-build','moduleCache':'/Users/m1/caches/anytapy-go-mod'}
assert a['reservation']['incrementalDiskBytes'] == 4*(1 << 30) and a['reservation']['systemMarginBytes'] == 4*(1 << 30)
assert a['reservation']['remainingPeerGrowthBytes'] == 2*(1 << 30)
assert a['reservation']['memoryForecastBytes'] == 2*(1 << 30) and a['reservation']['maximumOwnedRSSBytes'] == 4*(1 << 30)
assert a['reservation']['drainReserveSeconds'] == 125 and a['reservation']['maximumWorkSeconds'] == 3000
assert a['reservation']['dispatchTimeoutSeconds'] == 3600 and a['goJobs'] == 1
assert a['reservation']['verificationMaximumSeconds'] == 60 and a['reservation']['finalReceiptReserveSeconds'] == 15
assert not O.exists() and not (I/'root-dispatch.json').exists()
def check(p):
    f = pathlib.Path(p['path']); s = f.lstat()
    assert stat.S_ISREG(s.st_mode) and s.st_uid == 501 and s.st_nlink == 1
    b = f.read_bytes()
    assert len(b) == p['bytes'] and hashlib.sha256(b).hexdigest() == p['sha256']
    return json.loads(b) if f.suffix == '.json' else None
def digest(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

def pin(p):
    s = p.lstat()
    assert stat.S_ISREG(s.st_mode) and s.st_nlink == 1 and s.st_uid == 501
    return {'path': str(p), 'bytes': s.st_size, 'sha256': digest(p)}

def exact_check(p, n, h):
    q = pin(p)
    assert q['bytes'] == n and q['sha256'] == h, str(p)
    return q



def verify_existing_caches(ownership):
    # Observe the two existing caches only. Original 8cf/a82 takes its one actual
    # allocation baseline after acquiring its own locks; this does not reset it.
    for key, path in (
      ('buildCacheCurrentIdentityAndAllocation', '/Users/m1/caches/anytapy-go1.27.4-build'),
      ('moduleCacheCurrentIdentityAndAllocation', '/Users/m1/caches/anytapy-go-mod')):
        row = ownership[key]
        assert set(row) == {'path','device','inode','uid','gid','mode','allocatedBytes'}
        assert row['path'] == path and row['uid'] == 501
        assert all(type(row[k]) is int and row[k] >= 0 for k in ('device','inode','uid','gid','mode','allocatedBytes'))
        cache_path = pathlib.Path(path)
        st = cache_path.lstat()
        assert stat.S_ISDIR(st.st_mode) and cache_path.resolve() == cache_path
        assert (st.st_dev, st.st_ino, st.st_uid, st.st_gid, stat.S_IMODE(st.st_mode)) == (
            row['device'], row['inode'], row['uid'], row['gid'], row['mode'])

def root_request(path, expected_sha):
    assert path == I/'root-request-inventory-r3.json' and path.resolve() == path
    rp = pin(path)
    assert rp['bytes'] <= 32768 and rp['sha256'] == expected_sha
    q = json.loads(path.read_bytes())
    required = {'schema','state','controlSourceCommit','deadlineUTC','remainingPeerGrowthBytes','maximumOwnedRSSBytes','coordinationReference','pairTerminalRootReview','peerReconciliation','wrapperSourceReview','nativeTerminalCopy','relayTerminalCopy','cacheOwnership'}
    assert set(q) == required and q['schema'] == 'pro02-managed-complete-r5-root-dispatch-request-v1'
    assert q['state'] == 'ROOT_AUTHORIZED_ONE_R5_PREPARED_REUSE_DISPATCH'
    assert q['controlSourceCommit'] == 'aa86cf8d7380948c2ee10827236410bfb03b82a2'
    assert type(q['remainingPeerGrowthBytes']) is int and q['remainingPeerGrowthBytes'] == 2*(1 << 30)
    assert q['maximumOwnedRSSBytes'] == 4 * (1 << 30)
    assert isinstance(q['coordinationReference'], str) and 0 < len(q['coordinationReference']) <= 2048
    until = datetime.fromisoformat(q['deadlineUTC'])
    assert until.tzinfo is not None and until.utcoffset().total_seconds() == 0
    assert q['deadlineUTC'] == until.isoformat(), 'use-one-canonical-original-UTC-deadline-string'
    assert 300 < (until-datetime.now(timezone.utc)).total_seconds() <= 3600
    expected_paths = {
      'pairTerminalRootReview': HISTORY/'source-proofs/paired-r2-terminal-root-review.json',
      'peerReconciliation': I/'source-proofs/current-peer-reconciliation-inventory-r3.json',
      'wrapperSourceReview': I/'source-proofs/r5-inventory-revision-root-source-review-r3.json',
      'nativeTerminalCopy': HISTORY/'source-proofs/paired-r2-native-result.json',
      'relayTerminalCopy': HISTORY/'source-proofs/paired-r2-relay-result.json',
      'cacheOwnership': I/'cache-ownership-inventory-r3.json'}
    proofs = {}
    values = {}
    for role, expected_path in expected_paths.items():
        p = q[role]
        assert set(p) == {'path','bytes','sha256'} and p['path'] == str(expected_path)
        assert type(p['bytes']) is int and 0 < p['bytes'] <= 8*1024*1024
        proofs[role] = exact_check(expected_path, p['bytes'], p['sha256'])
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
    ownership = values['cacheOwnership']
    assert ownership['state'] == 'ROOT_RECONCILED_EXCLUSIVE_MUTABLE_CACHE_USE'
    assert ownership['cachePaths'] == [a['paths']['goCache'], a['paths']['moduleCache']]
    assert ownership['deadlineUTC'] == q['deadlineUTC'] and ownership['coordinationReference'] == q['coordinationReference']
    verify_existing_caches(ownership)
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
    assert digest(I/'root-controls/dispatch_r5_inventory_r3.py') == review['dispatcherSHA256']
    assert review['originalDispatcherSHA256'] == '721519522edd44fe49fb53db60d3af30cde836ac781e481188e7cb80ffa41de6'
    for key in ('runnerSHA256', 'guardSHA256', 'sourceInputsSHA256'):
        assert review[key] == a[key]
    assert review['controlSourceCommit'] == q['controlSourceCommit']
    return q, rp, proofs

request, request_pin, request_proofs = root_request(I/'root-request-inventory-r3.json', args.request_sha256)
assert a['reservation']['deadlineUTC'] == request['deadlineUTC']
assert a['reservation']['remainingPeerGrowthBytes'] == request['remainingPeerGrowthBytes']
current = check(a['proofs']['currentInventory'])
cache = check(a['proofs']['cacheOwnership'])
assert a['proofs']['cacheOwnership'] == request_proofs['cacheOwnership']
for k in ['sourceMaterialization', 'toolchain']:
    check(a['proofs'][k])
for k in ['actualSourceReview', 'actualCapacityAdmission', 'actualIndependentRootQualification']:
    check(a[k])
capacity = check(a['actualCapacityAdmission'])
assert capacity['schema'] == 'pro02-native-complete-actual-capacity-admission-v1'
assert capacity['state'] == 'ROOT_ADMITTED_SINGLE_SIMULATOR_PRODUCER_EXISTING_PREPARED_REUSE'
assert capacity['freshRootRequest'] == request_pin
assert capacity['currentPeerReconciliation'] == request_proofs['peerReconciliation']
assert capacity['sourceReview'] == a['actualSourceReview'] and capacity['independentReview'] == a['actualIndependentRootQualification']
assert capacity['retentionMapping'] == a['preparedReuse']['retentionMapping']
assert capacity['currentPreparedInventory'] == a['preparedReuse']['preparationInventory']
assert capacity['deadlineUTC'] == request['deadlineUTC'] and capacity['remainingPeerGrowthBytes'] == request['remainingPeerGrowthBytes']
now = datetime.now(timezone.utc)
assert 0 <= (now - datetime.fromisoformat(current['observedUTC'])).total_seconds() <= 900
remaining = (datetime.fromisoformat(a['reservation']['deadlineUTC']) - now).total_seconds()
assert 300 < remaining <= 3600
cl = cache['maintenanceLock']; p = pathlib.Path(cl['path'])
s = p.lstat()
assert (s.st_ino, s.st_dev, s.st_uid) == (cl['inode'], cl['device'], 501) and stat.S_ISREG(s.st_mode) and s.st_nlink == 1
fd = os.open(str(p), os.O_RDONLY | os.O_NOFOLLOW)
lock_wait_start = time.monotonic()
lock_wait_end = lock_wait_start + 20
while True:
    try:
        fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
        break
    except BlockingIOError:
        if time.monotonic() >= lock_wait_end:
            holders = subprocess.run(['/usr/sbin/lsof','-n','-P','-Fpcufln',str(p)],capture_output=True,text=True,timeout=3)
            print(json.dumps({'state':'ROOT_REFUSED_MAINTENANCE_LOCK_TIMEOUT_BEFORE_CONTROLLER','pid':os.getpid(),'holderMetadata':holders.stdout,'holderExit':holders.returncode,'producerInvocations':0}),flush=True)
            raise
        time.sleep(min(0.2,max(0,lock_wait_end-time.monotonic())))
lock_wait_seconds = time.monotonic() - lock_wait_start
assert os.fstat(fd).st_ino == p.stat().st_ino == cl['inode']
lock = pathlib.Path(cache['cooperatingOwnerLock']); ls = lock.lstat()
assert (ls.st_ino, ls.st_dev, ls.st_uid) == (cache['lockIdentity']['inode'], cache['lockIdentity']['device'], 501)
lfd = os.open(str(lock), os.O_RDWR | os.O_NOFOLLOW)
fcntl.flock(lfd, fcntl.LOCK_EX | fcntl.LOCK_NB)
ownership_pin = request_proofs['cacheOwnership']
exact_check(pathlib.Path(ownership_pin['path']), ownership_pin['bytes'], ownership_pin['sha256'])
ownership = json.loads(pathlib.Path(ownership_pin['path']).read_bytes())
verify_existing_caches(ownership)
ps = subprocess.check_output(['/bin/ps','-axo','pid=,ppid=,pgid=,uid=,lstart=,command='], text=True, timeout=5)
compilers = []
for line in ps.splitlines():
    f = line.strip().split(None,9)
    if len(f) < 10:
        continue
    argv = f[9]; exe = argv.split()[0]; name = pathlib.Path(exe).name
    assert int(f[0]) == os.getpid() or not any(p in argv for p in [*(a['paths'][k] for k in ['root','goCache','moduleCache']), str(B/'complete-direct-mac-r2-evidence'), str(B/'complete-status-drain-runtime-r2')]), 'unreconciled-root-or-cache-user'
    assert name not in ['go','gomobile','gobind'] and '/go/pkg/tool/' not in exe and '/anytapy-go1.27.4/' not in exe, 'unreconciled-native-cache-writer'
    if any(x in name for x in ['xcodebuild','swift-frontend','swift-build','swift-test','clang']):
        compilers.append({'pid':int(f[0]),'uid':int(f[3]),'start':' '.join(f[4:9]),'executable':exe,'argvSHA256':hashlib.sha256(argv.encode()).hexdigest(),'scope':'independent Apple tool; no PRO02 root/cache argv reference; current pinned peer allowance retained'})
df = subprocess.check_output(['/bin/df','-k','/System/Volumes/Data'], text=True, timeout=5)
free = int(df.splitlines()[-1].split()[3]) * 1024
roots = [pathlib.Path(a['paths'][k]) for k in ('root','input','goCache','moduleCache')]
allocated = {str(p): int(subprocess.check_output(['/usr/bin/du','-sk',str(p)],text=True,timeout=15).split()[0])*1024 for p in roots}
for key, path_key in (('buildCacheCurrentIdentityAndAllocation', 'goCache'), ('moduleCacheCurrentIdentityAndAllocation', 'moduleCache')):
    assert allocated[a['paths'][path_key]] == ownership[key]['allocatedBytes'], 'existing-cache-allocation-changed-since-root-observation'
initial = allocated[a['paths']['root']] + allocated[a['paths']['input']]
cap = a['reservation']['incrementalDiskBytes']; floor = a['reservation']['systemMarginBytes']; peer = a['reservation']['remainingPeerGrowthBytes']
assert initial + 16*(1 << 20) <= cap and free >= floor + peer + max(16*(1 << 20), cap-initial)
memory = subprocess.run(['/usr/bin/memory_pressure','-Q'],capture_output=True,text=True,timeout=5)
swap = subprocess.run(['/usr/sbin/sysctl','vm.swapusage'],capture_output=True,text=True,timeout=5)
assert memory.returncode == 0 and swap.returncode == 0
df = subprocess.check_output(['/bin/df','-k','/System/Volumes/Data'], text=True, timeout=5)
free = int(df.splitlines()[-1].split()[3]) * 1024
assert free >= floor + peer + max(16*(1 << 20), cap-initial)
remaining = (datetime.fromisoformat(a['reservation']['deadlineUTC'])-datetime.now(timezone.utc)).total_seconds()
assert 300 < remaining <= 3600
assert not O.exists() and not (pathlib.Path(a['paths']['root'])/'slices/simulator').exists()
root = pathlib.Path(a['paths']['root'])
retained = root/'slices/simulator-r4-failed'
assert retained.is_dir() and retained.resolve() == retained and retained.stat().st_uid == 501
assert not os.path.lexists(retained/'tmp')
for name in ('managed-preparation.json','native-dependencies.tar.gz'):
    assert (root/name).is_file() and (root/name).resolve() == root/name
for name in ('tools','workspace'):
    assert (root/name).is_dir() and (root/name).resolve() == root/name
reuse = a['preparedReuse']
assert reuse['mode'] == 'ROOT_REVIEWED_SAME_ROOT_R4_PREPARED_REUSE'
assert reuse['retentionMapping']['path'] == str(I/'reuse-proofs/root-r4-retention-mapping.json')
assert reuse['preparationInventory']['path'] == str(I/'reuse-proofs/r4-preparation-current-inventory-r3.json')
mapping = check(reuse['retentionMapping'])
prepared = check(reuse['preparationInventory'])
assert mapping['schema'] == 'pinkha-r4-prepared-reuse-retention-v1' and mapping['state'] == 'ROOT_QUALIFIED_R4_RETENTION_MAPPING'
assert mapping['root'] == str(root) and mapping['originalSlice'] == str(root/'slices/simulator') and mapping['retainedSlice'] == str(retained)
assert mapping['temporaryDisposition'] == 'RETIRED_BY_SEPARATE_ROOT_QUALIFIED_ACTION'
assert mapping['retainedSliceFullyChargedInRoot'] is True and mapping['originalFailureRewritten'] is False
assert mapping['temporaryRetirementQualification']['path'] == str(I/'reuse-proofs/r4-temporary-retirement-root-review.json')
retirement = check(mapping['temporaryRetirementQualification'])
assert retirement['schema'] == 'pro02-root-r4-compiler-tmp-retirement-v1' and retirement['state'] == 'ROOT_QUALIFIED_R4_COMPILER_TMP_RETIREMENT'
assert prepared['schema'] == 'pinkha-r4-prepared-reuse-current-inventory-v1' and prepared['state'] == 'ROOT_QUALIFIED_R4_PREPARATION_CURRENT_INVENTORY'
assert prepared['root'] == str(root) and prepared['uid'] == 501
assert prepared['nativeCommit'] == a['nativeCommit'] and prepared['producerCommit'] == a['producerCommit']
assert prepared['sourceManifestSHA256'] == a['sourceManifestSHA256']
assert prepared['retentionMappingSHA256'] == reuse['retentionMapping']['sha256']
assert 0 <= time.time()-datetime.fromisoformat(prepared['observedUTC']).timestamp() <= 900
controller = I/'controller/Tools/ManagedDocuments/ProductNative/CompleteRunner/run_managed_complete_inventory_r3.py'
assert hashlib.sha256(controller.read_bytes()).hexdigest() == a['runnerSHA256']
inputs_path = controller.with_name('source-inputs-inventory-r3.json')
assert digest(inputs_path) == a['sourceInputsSHA256']
assert digest(controller.with_name('owned_producer_guard.py')) == a['guardSHA256']
inputs = json.loads(inputs_path.read_bytes())
expected_prepared = inputs['r4PreparedReuse']['historicalPreparedFiles']
assert set(prepared['files']) == set(expected_prepared) and len(expected_prepared) == 25
for relative, prepared_pin in prepared['files'].items():
    assert set(prepared_pin) == {'path','bytes','sha256','mode','uid','gid','nlink'}
    assert prepared_pin['path'] == str(root/relative) and prepared_pin['uid'] == 501 and prepared_pin['nlink'] == 1
    assert all(prepared_pin[k] == expected_prepared[relative][k] for k in ('path','bytes','sha256','mode','uid'))
# The unchanged bounded before-source worker verifies all 25 actual bodies and
# all 41 retained originals under the original producer/cache locks before bind.
remaining = (datetime.fromisoformat(a['reservation']['deadlineUTC'])-datetime.now(timezone.utc)).total_seconds()
assert 300 < remaining <= 3600
record = {'schema':'pro02-native-complete-root-dispatch-v1','state':'DISPATCHING_ORIGINAL_F466_VIA_AA86_ONCE','observedUTC':now.isoformat(),'uid':501,'pid':os.getpid(),'admissionSHA256':hashlib.sha256(raw).hexdigest(),'maintenanceLockHeld':cl,'maintenanceLockWaitSeconds':lock_wait_seconds,'cacheLockReconciled':cache['lockIdentity'],'foreignCompilerCensus':compilers,'freeDiskBytes':free,'deadlineUTC':a['reservation']['deadlineUTC'],'remainingSeconds':remaining,'rootRequest':request_pin,'pairTerminalRootReview':request_proofs['pairTerminalRootReview'],'currentPeerReconciliation':request_proofs['peerReconciliation'],'cacheOwnershipProof':request_proofs['cacheOwnership'],'retentionMapping':reuse['retentionMapping'],'currentPreparedInventory':reuse['preparationInventory'],'temporaryRetirementQualification':mapping['temporaryRetirementQualification'],'allocatedBytesByPath':allocated,'initialChargedBytes':initial,'requiredFreeBytes':floor+peer+max(16*(1 << 20),cap-initial),'memoryObservation':{'exitCode':memory.returncode,'stdout':memory.stdout[-1500:]},'swapObservation':{'exitCode':swap.returncode,'stdout':swap.stdout[-1500:]},'newCompilerInvocationsBeforeExec':0,'runtimeInvocations':0}
body = (json.dumps(record,sort_keys=True,indent=2)+'\n').encode()
outfd = os.open(str(I/'root-dispatch.json'),os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(outfd,'wb') as f:
    f.write(body); f.flush(); os.fsync(f.fileno())
os.close(lfd)
os.set_inheritable(fd,True)
print(json.dumps({'state':record['state'],'pid':os.getpid(),'rootDispatchSHA256':hashlib.sha256(body).hexdigest(),'deadlineUTC':record['deadlineUTC']}),flush=True)
env = {'PATH':'/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin','LC_ALL':'C','PYTHONDONTWRITEBYTECODE':'1','DEVELOPER_DIR':'/Applications/Xcode.app/Contents/Developer'}
os.execve('/opt/homebrew/bin/python3.12',['/opt/homebrew/bin/python3.12',str(controller),'--admission',str(A),'--admission-sha256',hashlib.sha256(raw).hexdigest()],env)
