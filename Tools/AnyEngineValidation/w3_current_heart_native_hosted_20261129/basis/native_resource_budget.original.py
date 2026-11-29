"""Device-only bounded resource successor; original 24-GiB route remains separate.

The 10-GiB ceiling is an enforced limit, not a predicted or measured warm footprint.
Disk/log checks use original73bb's existing one-second poll and cleanup. Complete
owned/cache allocation snapshots are finite and sampled; observations never claim
exclusive APFS attribution or a hard aggregate kernel quota.
"""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import resource
import shutil
import stat
import time

GIB, MIB = 1024**3, 1024**2
# Completed simulator sampled growth plus exact device-copy allowance; not a measured device peak or warm credit.
ESTIMATED_INCREMENT_BYTES = 4768817152
MANIFEST = 'e30582913f15cecee4732b9cc41ad23662c8d38832b97389ea991ad17d01fb07'
BUILD_ROOT = Path('/Users/m1/development/anytype-d-active-20261125/native64-apple-20261128/pinkha-dual-native-v1-e30582913f15-device')
PRIOR_WRAPPER_ROOT = Path('/Users/m1/builds/pinkha-native64-simulator-owner-resource-20261129-3')
WRAPPER_ROOT = Path('/Users/m1/builds/pinkha-native64-device-owner-resource-20261129-1')
CACHE_ROOTS = (Path('/Users/m1/caches/anytapy-go1.27.4-build'), Path('/Users/m1/caches/anytapy-go-mod'))
ROOTS = (BUILD_ROOT, WRAPPER_ROOT, *CACHE_ROOTS)
POLICY = {
    'schema': 'native-device-bounded-resource-policy-v1',
    'sourceManifestSHA256': MANIFEST,
    'phase': 'device',
    'growthCapBytes': 10 * GIB,
    'terminalReceiptReserveBytes': 8 * MIB,
    'liveFloorBytes': 2 * GIB,
    'perFileKernelBytes': 2 * GIB,
    'perLogBytes': 64 * MIB,
    'aggregateOriginalLogsBytes': 256 * MIB,
    'logicalGrowthCapBytes': 20 * GIB,
    'metadataEntryCap': 750000,
    'metadataScanSeconds': 30,
    'metadataPulseSeconds': 1,
    'allocationSampleIntervalSeconds': 15,
    'activeSeconds': 3000,
    'ownedRoots': [str(p) for p in ROOTS],
    'historicalNativeAdmissionBytes': 24 * GIB,
    'growthIsSampledLimitNotFitClaim': True,
    'noWarmCacheCredit': True,
}

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def directory_identity(path, missing=False):
    path = Path(path)
    require(path.is_absolute() and str(path) == os.path.normpath(str(path)), 'resource_path_not_canonical')
    for parent in reversed(path.parents):
        s = parent.lstat()
        require(stat.S_ISDIR(s.st_mode), 'resource_parent_not_physical:' + str(parent))
    if missing and not path.exists():
        require(not path.is_symlink(), 'resource_missing_path_is_symlink')
        return {'path': str(path), 'exists': False}
    s = path.lstat()
    require(stat.S_ISDIR(s.st_mode) and s.st_uid == 501, 'resource_root_not_owned_directory:' + str(path))
    return {'path': str(path), 'exists': True, 'device': s.st_dev, 'inode': s.st_ino,
            'uid': s.st_uid, 'gid': s.st_gid, 'mode': stat.S_IMODE(s.st_mode)}

def open_directory(path):
    """Anchor every component; no directory-symlink race may escape a fixed root."""
    path = Path(path)
    require(path.is_absolute() and str(path) == os.path.normpath(str(path)), 'resource_open_canonical_path')
    fd = os.open('/', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for name in path.parts[1:]:
            child = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = child
        answer, fd = fd, None
        return answer
    finally:
        if fd is not None:
            os.close(fd)

def snapshot(roots, deadline, *, pulse, progress):
    """Finite metadata walk; live checks cooperate without recursively sampling.

    A Python callback cannot run while the process is descheduled or a filesystem
    syscall is blocked. Pulse gaps are retained; no hard real-time claim is made.
    """
    require(callable(pulse) and isinstance(progress, dict), 'explicit_metadata_live_pulse_and_progress_required')
    rows = []
    entries = 0
    begun, cpu_begun = time.monotonic(), time.process_time()
    stop = min(deadline, begun + POLICY['metadataScanSeconds'])
    next_pulse, last_pulse = begun, None
    root = None
    allocated = logical = count = links = 0
    progress.update(schema='native-bounded-metadata-progress-v1', status='COLLECTING',
                    scanLimitSeconds=POLICY['metadataScanSeconds'],
                    pulseIntervalSeconds=POLICY['metadataPulseSeconds'],
                    totalCompletedEntries=0, completedRoots=0, pulseCount=0,
                    maximumPulseStartGapSeconds=0.0, completeFootprint=False,
                    pulseSemantics='COOPERATIVE_VISITS_NOT_A_KERNEL_OR_SCHEDULER_GUARANTEE')
    def visit(operation, relative='', force=False):
        nonlocal next_pulse, last_pulse
        now = time.monotonic()
        progress.update(operation=operation, currentRoot=str(root) if root is not None else None,
                        lastRelativePath=relative[:2048], relativePathTruncated=len(relative)>2048,
                        totalCompletedEntries=entries, completedRoots=len(rows),
                        currentRootEntries=count, currentRootAllocatedBytes=allocated,
                        currentRootLogicalBytes=logical, currentRootDisappearances=links,
                        elapsedSeconds=now-begun, cpuSeconds=time.process_time()-cpu_begun)
        require(now < stop, 'native_resource_metadata_bound')
        if force or now >= next_pulse:
            if last_pulse is not None:
                progress['maximumPulseStartGapSeconds'] = max(
                    progress['maximumPulseStartGapSeconds'], now-last_pulse)
            progress['pulsePending'] = True
            pulse()
            progress['pulsePending'] = False
            progress['pulseCount'] += 1
            last_pulse, next_pulse = now, now + POLICY['metadataPulseSeconds']
            require(time.monotonic() < stop, 'native_resource_metadata_bound')
    try:
        visit('start', force=True)
        for root in roots:
            allocated = logical = count = links = 0
            visit('root-identity-before')
            identity = directory_identity(root, missing=root == WRAPPER_ROOT)
            visit('root-identity-after')
            seen = set()
            census = hashlib.sha256()
            def account(relative, s):
                nonlocal entries, allocated, logical, count
                visit('account', relative)
                require(entries < POLICY['metadataEntryCap'], 'native_resource_metadata_bound')
                entries += 1
                count += 1
                key = (s.st_dev, s.st_ino)
                if key not in seen:
                    allocated += s.st_blocks * 512
                    if stat.S_ISREG(s.st_mode):
                        logical += s.st_size
                    seen.add(key)
                fields = (relative, s.st_dev, s.st_ino,
                          s.st_mode, s.st_size, s.st_blocks, s.st_mtime_ns, s.st_ctime_ns)
                census.update((json.dumps(fields, separators=(',', ':')) + '\n').encode())
            def descend(fd, relative, depth):
                nonlocal links
                visit('directory-fstat-before', relative)
                require(depth <= 128, 'resource_directory_depth_or_time_bound')
                account(relative, os.fstat(fd))
                names = []
                visit('directory-enumeration-before', relative)
                with os.scandir(fd) as children:
                    for child in children:
                        visit('directory-enumeration', relative)
                        require(len(names) + entries < POLICY['metadataEntryCap'],
                                'native_resource_directory_enumeration_bound')
                        names.append(child.name)
                visit('directory-sort-before', relative)
                names.sort()
                visit('directory-sort-after', relative)
                for name in names:
                    require(name not in ('', '.', '..') and '/' not in name, 'resource_child_name')
                    child_relative = relative + '/' + name if relative else name
                    visit('child-stat-before', child_relative)
                    try:
                        s = os.stat(name, dir_fd=fd, follow_symlinks=False)
                    except FileNotFoundError:
                        links += 1
                        continue
                    visit('child-stat-after', child_relative)
                    if stat.S_ISDIR(s.st_mode):
                        visit('child-open-before', child_relative)
                        try:
                            child_fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
                        except FileNotFoundError:
                            links += 1
                            continue
                        try:
                            visit('child-open-after', child_relative)
                            current = os.fstat(child_fd)
                            require((s.st_dev, s.st_ino, s.st_mode) == (current.st_dev, current.st_ino, current.st_mode),
                                    'resource_child_directory_replaced')
                            descend(child_fd, child_relative, depth + 1)
                        finally:
                            os.close(child_fd)
                    else:
                        require(stat.S_ISREG(s.st_mode) or stat.S_ISLNK(s.st_mode),
                                'native_resource_special_file:' + child_relative)
                        account(child_relative, s)
            if identity['exists']:
                visit('root-open-before')
                fd = open_directory(root)
                try:
                    visit('root-open-after')
                    opened = os.fstat(fd)
                    require((opened.st_dev, opened.st_ino) == (identity['device'], identity['inode']),
                            'resource_root_replaced_before_open')
                    descend(fd, '', 0)
                finally:
                    os.close(fd)
            visit('root-identity-final-before')
            require(directory_identity(root, missing=root == WRAPPER_ROOT) == identity,
                    'resource_root_identity_changed:' + str(root))
            visit('root-identity-final-after')
            rows.append({'identity': identity, 'allocatedBytes': allocated,
                         'logicalRegularBytes': logical, 'entries': count,
                         'concurrentDisappearances': links, 'metadataSHA256': census.hexdigest(),
                         'symlinksTraversed': False})
        visit('complete', force=True)
        progress.update(status='COMPLETE_METADATA_ONLY', completeFootprint=True,
                        elapsedSeconds=time.monotonic()-begun, cpuSeconds=time.process_time()-cpu_begun)
        return {'roots': rows, 'entries': entries, 'elapsedSeconds': time.monotonic() - begun,
                'measurementScope': 'SAMPLED_LSTAT_BLOCKS_NO_APFS_EXCLUSIVE_ATTRIBUTION'}
    except BaseException as exc:
        # Diagnostic failure must not replace the original scan/live-guard error.
        try:
            progress.update(status='FAILED_PARTIAL_METADATA_NOT_COMPLETE', completeFootprint=False,
                            totalCompletedEntries=entries, completedRoots=len(rows),
                            currentRootEntries=count, currentRootAllocatedBytes=allocated,
                            currentRootLogicalBytes=logical, currentRootDisappearances=links,
                            elapsedSeconds=time.monotonic()-begun, cpuSeconds=time.process_time()-cpu_begun,
                            firstFailure={'type':type(exc).__name__, 'message':str(exc)[:1024]})
        except BaseException:
            pass
        raise
def validate_policy(plan, window, root):
    require(root == BUILD_ROOT and plan['phase'] == window['phase'] == 'device',
            'resource_successor_is_device_only')
    require(plan['deviceResourcePolicy'] == window['deviceResourcePolicy'] == POLICY,
            'exact_device_resource_policy_required')
    concurrent = plan['concurrentGrowthReserveBytes']
    require(type(concurrent) is int and concurrent >= 0
            and concurrent == window['concurrentGrowthReserveBytes'], 'exact_concurrent_growth_reserve_required')
    require(plan['estimatedIncrementBytes'] == window['estimatedIncrementBytes']
            == ESTIMATED_INCREMENT_BYTES, 'exact_device_increment_estimate_required')
    needed = ESTIMATED_INCREMENT_BYTES + POLICY['liveFloorBytes'] + concurrent
    require(plan['minimumFreeBytesBeforeNative'] == window['minimumFreeBytesBeforeNative'] == needed,
            'estimated_increment_plus_original_floor_and_concurrent_reserve_required')
    grant = window['actualResourceAdmission']
    require(isinstance(grant, dict)
            and grant.get('status') == 'ROOT_AUTHORIZED_OBSERVED_BOUNDED_DEVICE_PHASE'
            and grant.get('resourcePolicy') == POLICY
            and grant.get('concurrentGrowthReserveBytes') == concurrent
            and grant.get('estimatedIncrementBytes') == ESTIMATED_INCREMENT_BYTES
            and grant.get('cacheSourceWritersResolved') is True
            and grant.get('observedFreeBytes') >= needed
            and window.get('coordinationEvidence') is not None,
            'fresh_root_resource_and_exact_cache_ownership_grant_required')
    observation = plan['resourceObservation']
    require(observation == window['resourceObservation'] == grant['resourceObservation']
            and isinstance(observation, dict) and set(observation) == {'path','bytes','sha256'}
            and observation['path'] == str(Path(__file__).with_name('device.resource-basis.json'))
            and observation['bytes'] == 246575
            and observation['sha256'] == 'e6cdff1f58cc7909ec6608bef505cb80af07fe0a5a4f6c63787d4501c58d1735',
            'exact_completed_simulator_resource_basis_required')
    fd = os.open(observation['path'], os.O_RDONLY | os.O_NOFOLLOW)
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_uid == 501
                and before.st_size == observation['bytes'], 'owned_resource_observation_required')
        chunks, count = [], 0
        while count <= observation['bytes']:
            chunk = os.read(fd, min(65536, observation['bytes'] + 1 - count))
            if not chunk: break
            chunks.append(chunk)
            count += len(chunk)
        raw = b''.join(chunks)
        after = os.fstat(fd)
    finally:
        os.close(fd)
    named = os.stat(observation['path'], follow_symlinks=False)
    keys = ('st_dev','st_ino','st_mode','st_uid','st_gid','st_size','st_mtime_ns','st_ctime_ns','st_nlink')
    require(all(getattr(before,k) == getattr(after,k) == getattr(named,k) for k in keys)
            and len(raw) == observation['bytes'] and hashlib.sha256(raw).hexdigest() == observation['sha256'],
            'resource_observation_changed')
    actual = json.loads(raw)
    require(actual['status'] == 'SOURCE_VERIFIED_SINGLE_GO_RUNTIME_APPLE_SLICE_BUILT_NOT_ACCEPTED'
            and actual['sourceManifestSHA256'] == MANIFEST and actual['slicePhase'] == 'simulator'
            and actual['sourceUnchanged'] is True and actual['sourceFilesVerified'] == 4930
            and actual['firstFailure'] is None and actual['secondaryErrors'] == []
            and actual['allKnownGroupsClosed'] is True and actual['commandCustodyBlocked'] is False
            and len(actual['commands']) == 11
            and all(x['exitCode'] == 0 and x['status'] == 'PASS_EXIT_0' for x in actual['commands'])
            and plan['materializationReceipt']['sha256']
                == 'fa8b68067ede834272202eba63995e755b9afe1acd924f1158c513d6ad5cb3f7',
            'completed_simulator_basis_and_independent_device_materialization_required')
    resources = actual['boundedSimulatorResources']
    donor_root = BUILD_ROOT.with_name(BUILD_ROOT.name.removesuffix('-device') + '-simulator')
    expected_simulator_policy = {**POLICY,'schema':'native-simulator-bounded-resource-policy-v1',
        'phase':'simulator','ownedRoots':[str(donor_root),str(PRIOR_WRAPPER_ROOT),*map(str,CACHE_ROOTS)]}
    require(resources['policy'] == expected_simulator_policy
            and resources['peakSampledGrowthBytes'] == 4671373312
            and ESTIMATED_INCREMENT_BYTES == resources['peakSampledGrowthBytes'] + 97443840,
            'same_caps_and_explicit_preparation_allowance_required')
    identities = {r['identity']['path']:r['identity'] for r in resources['latestFootprint']['roots']}
    require(set(identities) == set(expected_simulator_policy['ownedRoots']),
            'complete_recorded_simulator_resource_roots_required')
    for path in (donor_root,*CACHE_ROOTS):
        require(directory_identity(path) == identities[str(path)], 'observed_resource_root_replaced')
    directory_identity(BUILD_ROOT)
    return concurrent, needed, observation

class NativeResourceBudget:
    def __init__(self, plan, window, root, receipt):
        self.concurrent, needed, self.observation = validate_policy(plan, window, root)
        self.receipt, self.start = receipt, time.monotonic()
        self.deadline = self.start + POLICY['activeSeconds']
        self.owned_command_deadline = None
        self.log_paths = []
        self.current_log = None
        self.previous_limit = None
        self.checks = self.samples = self.live_checks = 0
        self.peak = self.peak_logical = self.peak_logs = 0
        self.minimum_free = None
        self.record = {'policy': POLICY, 'resourceObservation': self.observation,
                       'concurrentGrowthReserveBytes': self.concurrent,
                       'admissionRequiredBytes': needed, 'warmCacheFitClaimed': False,
                       'estimatedIncrementBytes': ESTIMATED_INCREMENT_BYTES,
                       'estimateIsMeasuredPeak': False,
                       'original24GiBRouteModified': False, 'sampledChecks': 0,
                       'baselineMetadataProgress': {}}
        # Install bounded diagnostics before the first scan, which can fail.
        receipt['boundedDeviceResources'] = self.record
        self.before = snapshot(ROOTS, self.deadline, pulse=self.check_live,
                               progress=self.record['baselineMetadataProgress'])
        data_device = os.stat('/System/Volumes/Data', follow_symlinks=False).st_dev
        require(all(r['identity'].get('device') == data_device for r in self.before['roots']),
                'all_bounded_native_roots_must_share_actual_Data_volume')
        require(all(r['concurrentDisappearances'] == 0 for r in self.before['roots']),
                'baseline_resource_tree_changed_before_owned_commands')
        self.latest = self.before
        self.last_scan = time.monotonic()
        self.free_before, _ = self.check_live()
        require(self.free_before >= needed, 'actual_fresh_native_growth_admission_unavailable')
        self.record.update(freeBytesBefore=self.free_before, footprintBefore=self.before)
    def install_file_limit(self):
        require(self.previous_limit is None, 'resource_file_limit_replay')
        previous = resource.getrlimit(resource.RLIMIT_FSIZE)
        require(previous[0] == resource.RLIM_INFINITY or previous[0] >= POLICY['perFileKernelBytes'],
                'existing_stricter_file_limit_not_raised')
        require(previous[1] == resource.RLIM_INFINITY or previous[1] >= POLICY['perFileKernelBytes'],
                'existing_hard_file_limit_not_raised')
        resource.setrlimit(resource.RLIMIT_FSIZE, (POLICY['perFileKernelBytes'], previous[1]))
        self.previous_limit = previous
        self.record['inheritedFileSoftLimitBytes'] = POLICY['perFileKernelBytes']

    def begin_command(self, log):
        log = Path(log)
        require(log.parent.parent == BUILD_ROOT / 'evidence-device-continuation-1/owned-commands'
                and log.name == 'original.log' and log not in self.log_paths,
                'fixed_original_owned_command_log_required')
        self.log_paths.append(log)
        self.current_log = log
        self.check(force=True)

    def check_live(self):
        """No allocation walk: safe to call cooperatively inside a snapshot."""
        now = time.monotonic()
        require(now < self.deadline, 'bounded_native_resource_phase_deadline')
        if self.owned_command_deadline is not None:
            require(now < self.owned_command_deadline,
                    'native_owned_command_deadline_during_resource_sample')
        logs = 0
        for path in self.log_paths:
            if not path.exists():
                require(path == self.current_log and not path.is_symlink(), 'prior_original_log_disappeared')
                continue
            s = path.lstat()
            require(stat.S_ISREG(s.st_mode) and s.st_size <= POLICY['perLogBytes'],
                    'native_original_log_envelope_exceeded')
            logs += s.st_size
        require(logs <= POLICY['aggregateOriginalLogsBytes'], 'native_original_logs_aggregate_exceeded')
        free = shutil.disk_usage('/System/Volumes/Data').free
        require(free >= POLICY['liveFloorBytes'] + self.concurrent, 'native_live_and_concurrent_reserve_unavailable')
        self.minimum_free = free if self.minimum_free is None else min(self.minimum_free, free)
        self.peak_logs = max(self.peak_logs, logs)
        self.live_checks += 1
        self.record.update(liveChecks=self.live_checks, minimumSampledFreeBytes=self.minimum_free,
                           peakSampledOriginalLogBytes=self.peak_logs,
                           ownedCommandDeadlineArmed=self.owned_command_deadline is not None)
        return free, logs

    def check(self, force=False):
        free, logs = self.check_live()
        scanned = force or time.monotonic() - self.last_scan >= POLICY['allocationSampleIntervalSeconds']
        if scanned:
            self.record['latestMetadataProgress'] = {}
            self.latest = snapshot(ROOTS, self.deadline, pulse=self.check_live,
                                   progress=self.record['latestMetadataProgress'])
            self.last_scan = time.monotonic()
            self.samples += 1
        pairs = zip(self.before['roots'], self.latest['roots'])
        growth = logical = 0
        for old, new in pairs:
            require(old['identity'] == new['identity'], 'native_resource_root_identity_drift')
            growth += max(0, new['allocatedBytes'] - old['allocatedBytes'])
            logical += max(0, new['logicalRegularBytes'] - old['logicalRegularBytes'])
        require(growth <= POLICY['growthCapBytes'] - POLICY['terminalReceiptReserveBytes'],
                'native_owned_and_shared_cache_growth_cap_with_original_terminal_reserve')
        require(logical <= POLICY['logicalGrowthCapBytes'], 'native_logical_growth_cap')
        free, logs = self.check_live()
        # A stale allocation sample must not deny growth that has just occurred.
        # Remaining-estimate admission is checked on each complete fresh sample
        # and command boundary. The independent10GiB ceiling remains above;
        # scan pulses and original owner polls retain live floor/log checks.
        if scanned:
            # Preserve the complete fresh comparison before its guard can raise.
            # The earlier latestFootprint/peak fields remain successful-check data.
            self.record['lastRemainingEstimateComparison'] = {
                'sampleComplete': True,
                'freeBytes': free,
                'estimatedIncrementBytes': ESTIMATED_INCREMENT_BYTES,
                'positiveAllocatedGrowthBytes': growth,
                'positiveLogicalGrowthBytes': logical,
                'remainingEstimatedBytes': max(0, ESTIMATED_INCREMENT_BYTES - growth),
                'liveFloorBytes': POLICY['liveFloorBytes'],
                'concurrentGrowthReserveBytes': self.concurrent,
                'requiredFreeBytes': POLICY['liveFloorBytes'] + self.concurrent
                                     + max(0, ESTIMATED_INCREMENT_BYTES - growth),
                'accepted': free >= POLICY['liveFloorBytes'] + self.concurrent
                            + max(0, ESTIMATED_INCREMENT_BYTES - growth),
                'baselineFootprint': self.before,
                'freshFootprint': self.latest,
            }
            require(free >= POLICY['liveFloorBytes'] + self.concurrent
                    + max(0, ESTIMATED_INCREMENT_BYTES - growth),
                    'native_remaining_estimate_and_live_reserve_unavailable')
        self.peak = max(self.peak, growth)
        self.peak_logical = max(self.peak_logical, logical)
        self.checks += 1
        self.record.update(sampledChecks=self.checks, allocationSamples=self.samples,
                           peakSampledGrowthBytes=self.peak, peakSampledLogicalGrowthBytes=self.peak_logical,
                           peakSampledOriginalLogBytes=self.peak_logs, minimumSampledFreeBytes=self.minimum_free,
                           latestFootprint=self.latest,
                           enforcement='ORIGINAL_OWNER_POLL_AND_COOPERATIVE_SCAN_LIVE_CHECKS')
        return free
    def poll_proxy(self, original):
        budget = self
        class OriginalDiskUsageProxy:
            def disk_usage(self, path):
                budget.check()
                return original.disk_usage(path)
            def __getattr__(self, name):
                return getattr(original, name)
        return OriginalDiskUsageProxy()

    def close(self):
        if self.previous_limit is not None:
            resource.setrlimit(resource.RLIMIT_FSIZE, self.previous_limit)
            self.previous_limit = None
        self.record['fileLimitRestored'] = True
        self.record['originalKnownGroupsClosedAtRestore'] = self.receipt.get('allKnownGroupsClosed') is True
