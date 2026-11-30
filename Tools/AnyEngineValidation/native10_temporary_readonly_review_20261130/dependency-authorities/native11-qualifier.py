#!/usr/bin/env python3
"""Read-only qualification of the fixed Native11 original tool response.

Importing this module performs no I/O. The caller supplies independently pinned
original artifacts, the reviewed main/origin sources, the exact dispatcher and
a finite lifecycle callback. This adapter never imports a controller, constructs
a cache owner, probes a process, starts a child or writes a file.

The original primary remains provisional. Only the separately returned
qualifiedOutcome describes the joined original job/terminal outcome. Consumers
must retain their complete source, event, account, resource and release checks.
"""
import base64
import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import re
import signal
import stat
import time

MIB = 1024**2
ROOT = Path('/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/runtime-attempt11')
BUILD = Path('/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt11-20261127')
PREP = Path('/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1')
WRAPPER = PREP/'readonly_go_cache_native11.py'
WRAPPER_SHA = 'aa6f6ba7990aa09f72db0f26ac8cb623db49bcd7114ab5b39dc1434b517e9309'
UNIT = PREP/'go_unit_exec_cache_native11_v2.py'
UNIT_SHA = 'a76c626feb344f762c69f869125974839a08412b3c9283e82c2d6e57e62e3293'
GO = '/mnt/development/toolchains/go1.27.4/go/bin/go'
GO_SHA = '59c65090beeda377c09007eb8fae1c6aadf0a7b551e65ee13d461092d29e8005'
OFFLINE = '/mnt/development/projects/evidence/pinkha-e-engine-retained-root-relocation-20261127/retained/current8ac/rpc-core-attempt5/private/crash/offline-exec.py'
OFFLINE_SHA = 'cc8e57648682fddfe497eda2b5c21147558c84ac6a707d4869df057fe23260b8'
TAGS = 'pinkha_loaded_account_witness,pinkha_cutover_acceptance,pinkha_torah_index_acceptance,pinkha_native_run_acceptance'
MODULE = '/root/go/pkg/mod'
GOROOT = '/mnt/development/toolchains/go1.27.4/go'
T2 = '/mnt/development/projects/caches/pinkha-w1-t2-go-cache-20261127'
CUSTODY = '/mnt/development/projects/evidence/pinkha-w1-generated-ram-custody-20261128-attempt2'
FAILED_LOWER = '/var/lib/pinkha-e-failed-native10-plain-copy-20261129-attempt1'
LOWER_PATHS = (FAILED_LOWER, T2, CUSTODY+'/queue-candidate',
               CUSTODY+'/structural/cache-upper/candidate',
               CUSTODY+'/structural/cache-upper/baseline')
ROLES = (
    ('module', MODULE, [2049, 529231, 16877, 0, 0], False),
    ('goRoot', GOROOT, [2064, 4718596, 17917, 1001, 1002], True),
    ('cacheLower-failed-native10', FAILED_LOWER, None, False),
    ('cacheLower-t2', T2, [2064, 168240, 16832, 0, 0], False),
    ('cacheLower-queue-candidate', LOWER_PATHS[2], [2064, 1055931, 16832, 0, 0], False),
    ('cacheLower-structural-candidate', LOWER_PATHS[3], [2064, 964797, 16832, 0, 0], False),
    ('cacheLower-structural-baseline', LOWER_PATHS[4], [2064, 964796, 16832, 0, 0], False),
)
BUILD_CAP, EVIDENCE_CAP, SHARED_GROWTH_CAP = 800*MIB, 128*MIB, 64*MIB
ROOT_FLOOR, DEV_FLOOR = 2*1024**3, 512*MIB
REQUEST_CAP, READY_CAP = 65536, 65536
POST_ENV_KEYS = ('PINKHA_GO_CACHE_REQUEST', 'PINKHA_GO_CACHE_REQUEST_SHA256',
                'PINKHA_GO_CACHE_READY_RECEIPT', 'PINKHA_GO_CACHE_READY_BYTES',
                'PINKHA_GO_CACHE_READY_SHA256')

COMMANDS = json.loads("[{\"index\":0,\"label\":\"unit-application\",\"kind\":\"unit\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt2/source/heart\",\"package\":\"./core/application\",\"methods\":[\"TestPinkhaAccountRunRotatesSameAppAndRejectsOldBinding\",\"TestPinkhaAccountRunPendingRetirementCannotRepublish\",\"TestPinkhaAccountRunSupersessionAndClosePreserveOnlyNewestPending\",\"TestPinkhaAccountRunFailedActivationStaysRetiredUntilExplicitSuccess\",\"TestPinkhaAccountSelectionCaptureClaimsOnlyItsOriginalInvocation\",\"TestPinkhaAccountSelectionLateFailureRetiresOnlyItsOwnActivation\",\"TestPinkhaAccountRunAdmittedLeaseDrainsBeforeReplacement\",\"TestPinkhaAccountRunRejectsMalformedCancelledAndUnpublishedBindings\",\"TestPinkhaAppLeaseExcludesStopAndReleasesOnce\",\"TestPinkhaAppLeaseRejectsCancelledContextWithoutLock\",\"TestService_AccountSelect\",\"TestService_AccountStop\",\"TestService_AccountStopRemoveData\",\"TestStartFailure\"]},{\"index\":1,\"label\":\"unit-clipboard\",\"kind\":\"unit\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt2/source/heart\",\"package\":\"./core/block/editor/clipboard\",\"methods\":[\"TestPinkhaClipboard_TransportModelsDetachReservedMarks\",\"TestPinkhaClipboard_CopyDetachesFullPartialAndMultipleRanges\",\"TestPinkhaClipboard_CutUndoRedoPreservesOriginalIdentity\",\"TestPinkhaClipboard_PasteAnyStripsSuppliedAnchorsWithoutChangingSource\",\"TestPinkhaClipboard_PasteMalformedTextAndMarksUsesOriginalSanitizer\",\"TestPinkhaClipboard_PasteHTMLStripsReservedHrefKeepsOrdinaryLink\",\"TestPinkhaClipboard_CodeHTMLRoundTripPreservesLiteralText\"]},{\"index\":2,\"label\":\"unit-core\",\"kind\":\"unit\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt2/source/heart\",\"package\":\"./core\",\"methods\":[\"TestPinkhaTorahSpaceIndexWireRequestRefusesInvalidAndVersionedInput\",\"TestPinkhaTorahSpaceIndexWireRoundTripAndIncompleteProjection\",\"TestPinkhaTorahSpaceIndexWireRejectsUncorrelatedOrContradictorySnapshot\",\"TestPinkhaTorahSpaceIndexWireWithholdsAllSnapshotAfterJoinedAuthorityError\",\"TestPinkhaNativeRequestIdentityBindsScopeOperationAndExactBytes\",\"TestPinkhaNativeRunWireRefusesBeforeOriginalInvocation\",\"TestPinkhaNativeRunWireErrorNeverPublishesNativePrivateText\"]},{\"index\":3,\"label\":\"unit-indexer\",\"kind\":\"unit\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt2/source/heart\",\"package\":\"./core/indexer\",\"methods\":[\"TestPinkhaIndexerEveryTransactionFailureSettlesAcceptedTasks\",\"TestPinkhaIndexerPerTaskFailureDoesNotPoisonCommittedNeighbor\",\"TestPinkhaIndexerCanceledCallerCannotBlockTransactionWorker\"]},{\"index\":4,\"label\":\"unit-service\",\"kind\":\"unit\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt2/source/heart\",\"package\":\"./clientlibrary/service\",\"methods\":[\"TestPinkhaTorahSpaceIndexGeneratedByteBoundary\",\"TestPinkhaNativeRunOriginalGeneratedByteBoundaryRefusesBeforeInvoke\"]},{\"index\":5,\"label\":\"unit-spaceindex\",\"kind\":\"unit\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt2/source/heart\",\"package\":\"./pkg/lib/localstore/objectstore/spaceindex\",\"methods\":[\"TestPinkhaNativeMetadataHeadsAndAdmissionShareTheOriginalTransaction\",\"TestPinkhaTerminalAdmissionRequiresOriginalTombstoneAndPreservesDeletionAudit\",\"TestPinkhaCollectionBoundNeverSucceedsWithPrefix\"]},{\"index\":6,\"label\":\"unit-spaceloader\",\"kind\":\"unit\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt2/source/heart\",\"package\":\"./space/internal/components/spaceloader\",\"methods\":[\"TestPinkhaReadinessLoadedFenceDoesNotStartOrWait\",\"TestPinkhaReadinessLoadedFenceBusyAndRetirement\",\"TestPinkhaReadinessCloseDuringNativeLoading\"]},{\"index\":7,\"label\":\"compile-core-acceptance\",\"kind\":\"build\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt2/source/heart\",\"package\":\"./core\",\"binary\":\"core-acceptance.test\"},{\"index\":8,\"label\":\"compile-service-acceptance\",\"kind\":\"build\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt2/source/heart\",\"package\":\"./clientlibrary/service\",\"binary\":\"service-acceptance.test\"},{\"index\":9,\"label\":\"fullspace-prepare\",\"kind\":\"native\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt4/source/heart\",\"methods\":[\"TestPinkhaTorahSpaceIndexActualNativeTransitions\"],\"binary\":\"core-acceptance.test\"},{\"index\":10,\"label\":\"fullspace-cold\",\"kind\":\"native\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt4/source/heart\",\"methods\":[\"TestPinkhaTorahSpaceIndexActualColdProcess\"],\"binary\":\"core-acceptance.test\"},{\"index\":11,\"label\":\"fullspace-read-wire\",\"kind\":\"native\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt4/source/heart\",\"methods\":[\"TestPinkhaTorahSpaceIndexActualGeneratedRPCAndByteColdSnapshot\"],\"binary\":\"service-acceptance.test\"},{\"index\":12,\"label\":\"fullspace-failed-index-wire\",\"kind\":\"native\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt4/source/heart\",\"methods\":[\"TestPinkhaTorahCutoverGeneratedRPCAndByteRetainIndexFailure\"],\"binary\":\"service-acceptance.test\"},{\"index\":13,\"label\":\"native-run-prepare\",\"kind\":\"native\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt4/source/heart\",\"methods\":[\"TestPinkhaNativeRunActualQueuedWriteActivationAndDrain\"],\"binary\":\"core-acceptance.test\"},{\"index\":14,\"label\":\"native-run-cold\",\"kind\":\"native\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt4/source/heart\",\"methods\":[\"TestPinkhaNativeRunActualColdProcessRejectsPreviousBindings\"],\"binary\":\"core-acceptance.test\"},{\"index\":15,\"label\":\"native-run-byte-copy\",\"kind\":\"native\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt4/source/heart\",\"methods\":[\"TestPinkhaNativeRunActualGeneratedBytesColdCopy\"],\"binary\":\"service-acceptance.test\"}]")


PASS = 'PASS_ACTUAL_NATIVE117_POSITIVE_EMPTY_KV_FULLSPACE_ACCOUNT_RUN_CLIPBOARD_NOT_SWIFT_OR_APPLE'
PRIMARY_STATUS = 'PROVISIONAL_NATIVE117_REQUIRES_EXACT_FINAL_RETENTION_GATE'
TERMINAL_SCHEMA = 'pinkha-native117-retention-terminal-candidate-v1'
STDOUT_SCHEMA = 'pinkha-native117-private-cache-qualified-controller-stdout-v1'
ORIGIN_SCHEMA = 'pinkha-new-plain-go-cache-origin-admission-v3'
ORIGIN_PASS = 'PASS_READONLY_PLAIN_COPY_BYTE_AND_EXACT_METADATA_ADMISSION_V3'
ORIGIN_PATH = str(PREP/'cache-origin-admission.json')
ORIGIN_LIBRARY_PATH = str(PREP/'plain_cache_origin_transition.py')
MAIN_PATH = str(PREP/'qualify_native117_native11.py')
FAILED_LIBRARY_PATH = str(PREP/'failed_native10_plain_lower.py')
FAILED_RECEIPT_PATH = str(PREP/'failed-native10-plain-lower-admission.json')
FAILED_MANIFEST_PATH = str(PREP/'failed-native10-plain-lower-manifest.json')
FAILED_CANDIDATE_PATH = str(PREP/'failed-native10-plain-lower-candidate.json')
FAILED_JOB_PATH = str(PREP/'native10-failed-original-job.json')
FAILED_ROOT = Path('/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/runtime-attempt10')
JOB_PATH = str(PREP/'native11-original-job.json')
PRIMARY_PATH = str(ROOT/'receipt.json')
TERMINAL_PATH = str(ROOT/'terminal-candidate.json')
MEMORY_FLOOR = 3*1024**3
DISPATCH_MEMORY = MEMORY_FLOOR+128*MIB
ROOT_ADMISSION = ROOT_FLOOR+128*MIB
DEV_ADMISSION = DEV_FLOOR+BUILD_CAP+EVIDENCE_CAP+SHARED_GROWTH_CAP
HOST = 'host_299cf75f6b338ecd'
SOURCE_RECEIPT_SHA = 'e876995e703a76c7efa64da988f589e5403fd5d8d9f8ea025f54ceda42235b7a'
MODULE_RECEIPT_SHA = '2b27161c3da95b8a03cd7c77232eeb8504ffde1c2e3c131c39b866baf2a9cc20'
HISTORICAL_CUSTODY_SHA = '3fc3a93c7bcb799b11618f77af13c5c56d81c7f74a04afc67f208bda02c84f38'
SOURCE_COMPLETION_SHA = '7dabe2c823d4c5f07884ff84dc98b5cb86c6b22f239369d3867e24b22073309c'
FIXED_SOURCES = {
    'parentSupport': {'path': str(PREP/'native11_cache_parent.py'), 'bytes': 57213,
        'sha256': 'f326f50f4b561b863d3345d2e1f7b23e47bdd6011278ef7671d38c518c2e86fe',
        'gitBlob': 'c0f95fb6197171b99693328ba8b4b1f9569b6fcc'},
    'wrapper': {'path': str(WRAPPER), 'bytes': 55853, 'sha256': WRAPPER_SHA,
        'gitBlob': '1678416fd77a0747f53eb1b6062658e46b9057c8'},
    'unit': {'path': str(UNIT), 'bytes': 25077, 'sha256': UNIT_SHA,
        'gitBlob': '0be8eba7f79e4334e553612183284cc624ae164c'},
}
METADATA_FIELDS = ('device', 'inode', 'mode', 'uid', 'gid', 'nlink', 'size',
                   'blocks', 'atimeNS', 'mtimeNS', 'ctimeNS')
DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC
FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC | os.O_NONBLOCK
TRACK_SIGNALS = {signal.SIGTERM, signal.SIGINT, signal.SIGALRM, signal.SIGXCPU}


def require(value, message):
    if not value:
        raise RuntimeError(message)


def exact_keys(value, keys, purpose):
    require(type(value) is dict and set(value) == set(keys), purpose)


def integer(value, minimum=0, maximum=(1 << 63)-1):
    return type(value) is int and minimum <= value <= maximum


def finite(value, minimum=0, maximum=3160):
    return type(value) in (int, float) and math.isfinite(value) and minimum <= value <= maximum


def hex_value(value, length=64):
    return type(value) is str and re.fullmatch('[0-9a-f]{%d}' % length, value) is not None


def absolute(value):
    require(type(value) is str and '\x00' not in value and len(value) <= 4096 and
            value.startswith('/') and value != '/' and str(Path(value)) == value and
            '..' not in Path(value).parts, 'one exact normalized absolute file path')
    return value


def pin_part(row, path=None, maximum=256*MIB):
    require(type(row) is dict and {'path', 'bytes', 'sha256'} <= set(row),
            'whole exact artifact pin')
    result = {key: row[key] for key in ('path', 'bytes', 'sha256')}
    absolute(result['path'])
    require(integer(result['bytes'], 1, maximum) and hex_value(result['sha256']) and
            (path is None or result['path'] == path), 'bounded artifact path/bytes/SHA256')
    return result


def strict_pin(row, path, maximum):
    exact_keys(row, ('path', 'bytes', 'sha256'), 'closed caller artifact pin')
    return pin_part(row, path, maximum)


def source_pin(row, path, maximum):
    exact_keys(row, ('path', 'bytes', 'sha256', 'gitBlob'), 'independently pinned reviewed source')
    result = dict(pin_part(row, path, maximum), gitBlob=row['gitBlob'])
    require(hex_value(result['gitBlob'], 40), 'exact reviewed Git source identity')
    return result


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True,
                       allow_nan=False)+'\n').encode('ascii')


def parse(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, 'duplicate original JSON key')
            result[key] = value
        return result
    def reject(value):
        raise ValueError('non-finite original JSON token '+value)
    return json.loads(raw.decode('utf-8', 'strict'), object_pairs_hook=unique,
                      parse_constant=reject)


def metadata(info):
    return {'device': info.st_dev, 'inode': info.st_ino, 'mode': info.st_mode,
            'uid': info.st_uid, 'gid': info.st_gid, 'nlink': info.st_nlink,
            'size': info.st_size, 'blocks': info.st_blocks,
            'atimeNS': info.st_atime_ns, 'mtimeNS': info.st_mtime_ns, 'ctimeNS': info.st_ctime_ns}


def valid_metadata(value):
    exact_keys(value, METADATA_FIELDS, 'complete eleven-field recorded metadata')
    require(all(integer(value[key]) for key in METADATA_FIELDS),
            'lossless nonnegative recorded metadata integers')


def directory_identity(info):
    return [info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid]


def namespace_record(value):
    exact_keys(value, ('device', 'inode'), 'recorded namespace identity')
    require(all(integer(v, 1) for v in value.values()), 'positive recorded namespace integers')


def owner_record(value):
    exact_keys(value, ('pid', 'pgid', 'sid', 'startTicks'), 'recorded original f9 owner')
    require(all(integer(v, 1) for v in value.values()) and
            value['pid'] > 1 and value['pid'] == value['pgid'] == value['sid'],
            'one original process group/session leader')


def manifest_pin(native, path, maximum):
    absolute(path)
    manifest = native['immutableInputManifest']
    require(type(manifest) is dict and path in manifest, 'explicit immutable input membership')
    item = manifest[path]
    exact_keys(item, ('bytes', 'sha256'), 'original complete immutable row')
    return pin_part(dict(item, path=path), path, maximum)


def join_manifest(native, pin):
    require(manifest_pin(native, pin['path'], max(pin['bytes'], 1)) == pin_part(pin),
            'retained whole bytes join the producer immutable ledger')


def native_argv(origin, failed_lower):
    return [MAIN_PATH, '--root', str(ROOT), '--source-receipt',
            str(ROOT.parent/'source-attempt4/receipt.json'), '--source-receipt-sha',
            SOURCE_RECEIPT_SHA, '--module-receipt-sha', MODULE_RECEIPT_SHA,
            '--historical-custody-sha', HISTORICAL_CUSTODY_SHA,
            '--source-completion-sha', SOURCE_COMPLETION_SHA,
            '--plain-cache-origin-bytes', str(origin['bytes']),
            '--plain-cache-origin-sha', origin['sha256'],
            '--failed-cache-lower-receipt-bytes', str(failed_lower['receipt']['bytes']),
            '--failed-cache-lower-receipt-sha', failed_lower['receipt']['sha256'],
            '--failed-cache-lower-manifest-bytes', str(failed_lower['manifest']['bytes']),
            '--failed-cache-lower-manifest-sha', failed_lower['manifest']['sha256']]


class _Reader:
    """Exact known-file reads only. No directory enumeration or process access."""
    def __init__(self, checkpoint):
        require(callable(checkpoint), 'caller finite lifecycle checkpoint required')
        self.checkpoint = checkpoint
        self.started = time.monotonic()
        self.total_bytes = 0
        self.records = {}
        self.descriptors = []

    def guard(self):
        require(self.checkpoint() is None, 'caller checkpoint returns None or raises')
        require(time.monotonic()-self.started < 60 and
                self.total_bytes <= 64*MIB and len(self.records) <= 104 and
                len(self.descriptors) <= 64, 'bounded read-only qualification')
 
    def _open(self, name, flags, parent=None):
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, TRACK_SIGNALS)
        try:
            require(len(self.descriptors) < 64, 'finite owned reader descriptor count before open')
            fd = os.open(name, flags) if parent is None else os.open(name, flags, dir_fd=parent)
            try:
                self.descriptors.append(fd)
            except BaseException:
                os.close(fd)
                raise
            return fd
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)

    def _close_to(self, count):
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, TRACK_SIGNALS)
        try:
            while len(self.descriptors) > count:
                fd = self.descriptors.pop()
                os.close(fd)
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)

    def _read(self, pin, private):
        self.guard()
        absolute(pin['path'])
        start = time.monotonic()
        old_count = len(self.descriptors)
        directories = []
        try:
            fd = self._open('/', DIR_FLAGS)
            root_identity = directory_identity(os.fstat(fd))
            directories.append((fd, None, '/', root_identity))
            for name in Path(pin['path']).parts[1:-1]:
                self.guard()
                parent = fd
                before = os.stat(name, dir_fd=parent, follow_symlinks=False)
                require(stat.S_ISDIR(before.st_mode), 'physical directory ancestor')
                fd = self._open(name, DIR_FLAGS, parent)
                wanted = directory_identity(before)
                require(directory_identity(os.fstat(fd)) == wanted,
                        'same opened directory ancestor')
                directories.append((fd, parent, name, wanted))
            parent = fd
            name = Path(pin['path']).name
            before = os.stat(name, dir_fd=parent, follow_symlinks=False)
            require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and
                    before.st_dev == 2064 and before.st_size == pin['bytes'] and
                    not (stat.S_IMODE(before.st_mode) & 0o022),
                    'one ordinary bounded retained control on the admitted device')
            if private:
                require(before.st_uid == before.st_gid == 0 and
                        stat.S_IMODE(before.st_mode) == 0o600, 'private retained artifact')
            fd = self._open(name, FILE_FLAGS, parent)
            observed = metadata(before)
            require(metadata(os.fstat(fd)) == observed, 'exact file descriptor identity')
            raw = bytearray()
            while len(raw) <= pin['bytes']:
                self.guard()
                require(time.monotonic()-start < 5, 'bounded exact control read')
                part = os.read(fd, min(65536, pin['bytes']+1-len(raw)))
                if not part:
                    break
                self.total_bytes += len(part)
                require(self.total_bytes <= 64*MIB, 'whole read-only byte budget')
                raw.extend(part)
            require(len(raw) == pin['bytes'] and hashlib.sha256(raw).hexdigest() == pin['sha256'],
                    'complete exact retained artifact bytes')
            require(metadata(os.fstat(fd)) == observed ==
                    metadata(os.stat(name, dir_fd=parent, follow_symlinks=False)),
                    'all eleven metadata fields unchanged throughout read')
            for directory_fd, parent_fd, component, expected in reversed(directories):
                require(directory_identity(os.fstat(directory_fd)) == expected,
                        'opened ancestor remains exact')
                current = os.stat('/', follow_symlinks=False) if parent_fd is None else \
                    os.stat(component, dir_fd=parent_fd, follow_symlinks=False)
                require(directory_identity(current) == expected, 'same physical ancestor path')
            self.guard()
            return bytes(raw), dict(pin, metadata=observed)
        finally:
            self._close_to(old_count)

    def raw(self, pin, maximum, private=True):
        pin = pin_part(pin, maximum=maximum)
        require(pin['path'] not in self.records and len(self.records) < 104,
                'one explicitly selected record per pathname')
        raw, observed = self._read(pin, private)
        self.records[pin['path']] = {'pin': pin, 'metadata': observed['metadata'], 'private': private}
        return raw, observed

    def json(self, pin, maximum, private=True):
        raw, observed = self.raw(pin, maximum, private)
        return parse(raw), observed

    def source(self, pin):
        raw, observed = self.raw(pin, 262144, False)
        require(hashlib.sha1(b'blob '+str(len(raw)).encode('ascii')+b'\0'+raw).hexdigest() ==
                pin['gitBlob'], 'whole independently supplied Git source identity')
        return observed

    def finish(self):
        require(not self.descriptors, 'all initial reader descriptors closed')
        for item in self.records.values():
            _, observed = self._read(item['pin'], item['private'])
            require(observed['metadata'] == item['metadata'],
                    'all selected control metadata remains exact at final whole readback')
        self.guard()
        require(not self.descriptors, 'all final reader descriptors closed')
        return {'schema': 'pinkha-native11-readonly-artifact-audit-v1',
                'artifactCount': len(self.records), 'wholeReadPassesPerArtifact': 2,
                'totalBytesRead': self.total_bytes,
                'elapsedSeconds': time.monotonic()-self.started,
                'maximumSeconds': 60, 'maximumBytes': 64*MIB, 'maximumArtifacts': 104,
                'allWholeHashesAndElevenFieldMetadataExact': True,
                'directoryEnumeration': False, 'processProbes': 0, 'children': 0,
                'writes': 0, 'cachePayloadBytesRead': 0,
                'controlPins': [dict(v['pin'], metadata=v['metadata'])
                                for v in self.records.values()]}

    def close(self):
        self._close_to(0)


def normally_closed(row):
    return (row.get('exitCode') == 0 and row.get('processGroupAbsent') is True and
            row.get('forcedCleanup') is False and row.get('signals') == [] and
            row.get('cleanupErrors') == [] and row.get('stopReason') is None and
            not row.get('retentionError') and not row.get('originalError'))

def logical_argv(command, tools):
    python = tools['python']['path']
    if command['kind'] == 'unit':
        selector = '^('+'|'.join(command['methods'])+')$'
        return [GO, 'test', '-json', '-count=1', '-timeout=540s', '-run='+selector,
                '-vet=off', '-mod=readonly', '-p', '1', '-tags=',
                '-overlay='+str(ROOT/'source-overlay.json'),
                '-exec='+python+' -B '+str(UNIT), command['package']]
    if command['kind'] == 'build':
        return [GO, 'test', '-c', '-mod=readonly', '-p', '1', '-tags='+TAGS,
                '-overlay='+str(ROOT/'source-overlay.json'),
                '-o', str(BUILD/'binaries'/command['binary']), command['package']]
    selector = '^('+'|'.join(command['methods'])+')$'
    return [GO, 'tool', 'test2json', '-t', '-p', 'final-engine-'+command['label'],
            tools['unshare']['path'], '--net', '--', python, '-B', OFFLINE,
            str(BUILD/'binaries'/command['binary']), '-test.v', '-test.count=1',
            '-test.timeout=540s', '-test.run='+selector]

def public_environment_keys(command):
    keys = ['GOMODCACHE', 'GOROOT', 'GOCACHE', 'GOTMPDIR', 'TMPDIR', 'GOPROXY',
            'GOSUMDB', 'GOTOOLCHAIN', 'GOENV', 'GOMAXPROCS', 'GOMEMLIMIT',
            'CGO_ENABLED', 'GOFLAGS', 'GOEXPERIMENT', 'GOWORK', 'CGO_LDFLAGS',
            'PINKHA_NATIVE_RUN_PYTHON', 'PINKHA_NATIVE_RUN_UNSHARE']
    if command['kind'] == 'unit':
        keys += ['PINKHA_UNIT_EXEC_SHA256', 'PINKHA_UNIT_GO', 'PINKHA_UNIT_BUILD_ROOT',
                 'PINKHA_UNIT_OWNER_RECORD', 'PINKHA_UNIT_BUILD_CWD',
                 'PINKHA_UNIT_TEST_SELECTOR', 'PINKHA_UNIT_OFFLINE_RUNNER',
                 'PINKHA_UNIT_PACKAGE_CWD', 'PINKHA_UNIT_RECEIPT_ROOT']
    return keys

def private_mount(row):
    return not any(item.startswith(('shared:', 'master:', 'propagate_from:'))
                   for item in row['optionalFields'])


def expected_sources(expected_job):
    exact_keys(expected_job, ('id', 'timeoutSeconds', 'dispatcherSource', 'sourceControls'),
               'closed independently supplied job/source expectation')
    require(type(expected_job['id']) is str and
            re.fullmatch(r'job_[0-9a-f]{12,64}', expected_job['id']) is not None and
            type(expected_job['timeoutSeconds']) is int and expected_job['timeoutSeconds'] == 3160,
            'exact original one-shot background job and timeout')
    dispatcher = expected_job['dispatcherSource']
    exact_keys(dispatcher, ('gitBlob', 'bytes', 'sha256'), 'reviewed dispatcher tuple')
    require(hex_value(dispatcher['gitBlob'], 40) and hex_value(dispatcher['sha256']) and
            integer(dispatcher['bytes'], 1, 262144), 'complete independent dispatcher source')
    dynamic = expected_job['sourceControls']
    exact_keys(dynamic, ('main', 'originLibrary', 'failedLowerLibrary'),
               'all three explicit current dependent sources')
    sources = {key: dict(value) for key, value in FIXED_SOURCES.items()}
    sources['main'] = source_pin(dynamic['main'], MAIN_PATH, 262144)
    sources['originLibrary'] = source_pin(dynamic['originLibrary'], ORIGIN_LIBRARY_PATH, 131072)
    sources['failedLowerLibrary'] = source_pin(dynamic['failedLowerLibrary'], FAILED_LIBRARY_PATH, 131072)
    return sources


def qualify_job(value, expected, origin, failed_lower, sources):
    exact_keys(value, ('ok', 'job'), 'original notifications_get envelope')
    require(value['ok'] is True, 'original notification retrieval succeeded')
    job = value['job']
    exact_keys(job, ('id', 'type', 'source', 'severity', 'tool', 'host', 'status',
                    'exit_code', 'created_at', 'started_at', 'finished_at', 'duration_s',
                    'error', 'output_truncated', 'timeout_s', 'read', 'notified',
                    'notify_spec', 'output'), 'whole original background job shape')
    require(job['id'] == expected['id'] and job['type'] == 'job_result' and
            job['source'] == 'script_run@'+HOST and job['severity'] == 'info' and
            job['tool'] == 'script_run' and job['host'] == HOST and
            job['status'] == 'succeeded' and type(job['exit_code']) is int and
            job['exit_code'] == 0 and job['error'] is None and
            job['output_truncated'] is False and type(job['timeout_s']) is int and
            job['timeout_s'] == expected['timeoutSeconds'] == 3160,
            'actual successful zero-exit nontruncated original Native11 job')
    require(type(job['read']) is bool and type(job['notified']) is dict and
            type(job['notify_spec']) is dict and finite(job['created_at'], 0, 1e12) and
            finite(job['duration_s'], 0, 3160), 'original tool metadata; read is not acceptance')
    stamps = []
    for field in ('started_at', 'finished_at'):
        require(type(job[field]) is str and len(job[field]) <= 64, 'bounded original UTC stamp')
        stamp = datetime.datetime.fromisoformat(job[field].replace('Z', '+00:00'))
        require(stamp.tzinfo is not None and stamp.utcoffset() == datetime.timedelta(0),
                'original UTC timestamp')
        stamps.append(stamp)
    require(stamps[1] >= stamps[0], 'original job completion follows its start')
    output = job['output']
    require(type(output) is str and '\x00' not in output and
            len(output.encode('utf-8')) <= 192*1024, 'bounded complete original stdout')
    lines = output.splitlines()
    require(7 <= len(lines) <= 124 and all(line and len(line.encode('utf-8')) <= 65536
                                        for line in lines), 'one finite original JSON record sequence')
    records = [parse(line.encode('utf-8')) for line in lines]
    require(all(type(item) is dict for item in records), 'original JSON object records only')
    waiting, ready, precheck, final = records[0], records[-3], records[-2], records[-1]
    samples = records[1:-3]
    require(waiting == {'schema': 'pinkha-e-native11-readiness-coordinator-v1',
        'status': 'READINESS_WAITING', 'pid': waiting.get('pid'),
        'requiredMemoryBytes': DISPATCH_MEMORY, 'intervalSeconds': 5.0,
        'maximumSamples': 120, 'maximumWaitingSeconds': 600.0, 'consecutiveRequired': 3,
        'targetNotEntered': True} and integer(waiting['pid'], 2), 'exact bounded waiting record')
    require(3 <= len(samples) <= 120, 'three or more bounded original memory samples')
    consecutive, previous_elapsed, memory_values = 0, -1.0, []
    for index, item in enumerate(samples, 1):
        exact_keys(item, ('schema', 'sample', 'elapsedSeconds', 'memAvailableBytes',
                         'requiredMemoryBytes', 'consecutiveQualified', 'dispatcherInvocationCount'),
                   'closed original readiness sample')
        require(item['schema'] == 'pinkha-e-native11-readiness-sample-v1' and
                type(item['sample']) is int and item['sample'] == index and
                finite(item['elapsedSeconds'], 0, 600) and item['elapsedSeconds'] < 600 and
                item['elapsedSeconds'] > previous_elapsed and
                integer(item['memAvailableBytes']) and
                item['requiredMemoryBytes'] == DISPATCH_MEMORY and
                type(item['dispatcherInvocationCount']) is int and item['dispatcherInvocationCount'] == 0,
                'ordered original pre-entry samples')
        previous_elapsed = item['elapsedSeconds']
        memory_values.append(item['memAvailableBytes'])
        consecutive = consecutive+1 if item['memAvailableBytes'] >= DISPATCH_MEMORY else 0
        require(type(item['consecutiveQualified']) is int and
                item['consecutiveQualified'] == consecutive and
                (consecutive < 3 or index == len(samples)), 'first actual third consecutive admission')
    require(consecutive == 3 and ready['schema'] == 'pinkha-e-native11-readiness-coordinator-v1' and
            ready['status'] == 'READINESS_SATISFIED_DISPATCHER_RESULT_PENDING' and
            ready['pid'] == waiting['pid'] and ready['isolated'] is True and
            ready['dontWriteBytecode'] is True and type(ready['samePIDIsolationBootstrapUsed']) is bool and
            ready['ingress'] == 'sentinel_script_run-python3' and
            ready['transportTemporaryScriptSeparate'] is True and
            type(ready['coordinatorCreatedChildren']) is int and ready['coordinatorCreatedChildren'] == 0 and
            ready['coordinatorCreatedRuntimeBuildOrCacheOutputs'] is False and
            type(ready['dispatcherInvocationCount']) is int and ready['dispatcherInvocationCount'] == 0 and
            ready['oneDispatcherEntryArmed'] is True and
            ready['nativeResult'] == 'DISPATCHER_AND_NATIVE_GATES_STILL_DECIDE' and
            ready['sampleIntervalSeconds'] == 5.0 and ready['maximumSamples'] == 120 and
            ready['maximumWaitingSeconds'] == 600.0 and ready['requiredConsecutiveSamples'] == 3 and
            ready['originalMemoryFloorBytes'] == MEMORY_FLOOR and
            ready['additionalDispatcherReserveBytes'] == 128*MIB and
            ready['requiredMemoryBytes'] == DISPATCH_MEMORY and
            ready['sampleCount'] == len(samples) and ready['consecutiveQualifiedSamples'] == 3 and
            ready['minimumObservedMemoryBytes'] == min(memory_values) and
            ready['maximumObservedMemoryBytes'] == max(memory_values) and
            ready['lastMemoryBytes'] == memory_values[-1] and
            ready['lastSampleElapsedSeconds'] == samples[-1]['elapsedSeconds'] and
            ready['exactDispatcherSource'] == expected['dispatcherSource'] and
            ready['originReceiptInvocationArguments'] == [
                '--plain-cache-origin-bytes', str(origin['bytes']),
                '--plain-cache-origin-sha', origin['sha256'],
                '--failed-cache-lower-receipt-bytes', str(failed_lower['receipt']['bytes']),
                '--failed-cache-lower-receipt-sha', failed_lower['receipt']['sha256'],
                '--failed-cache-lower-manifest-bytes', str(failed_lower['manifest']['bytes']),
                '--failed-cache-lower-manifest-sha', failed_lower['manifest']['sha256']] and ready['errors'] == [],
            'actual bounded readiness arms only the exact original dispatcher')
    require(precheck['schema'] == 'pinkha-e-native11-private-cache-dispatch-v1' and
            precheck['status'] == 'PASS_NATIVE11_PRECHECK_NATIVE_RESULT_PENDING' and
            precheck['sourceBytes'] == sources['main']['bytes'] and
            precheck['sourceSHA256'] == sources['main']['sha256'] and
            precheck['nativeArgv'] == native_argv(origin, failed_lower) and
            precheck['failedCacheLower'] == failed_lower and
            precheck['failedCacheLowerProducerSource'] == sources['failedLowerLibrary'] and
            precheck['failedCacheLowerCurrentMetadataRecheckedByNativeController'] is False and
            precheck['originReceipt'] == origin and
            pin_part(precheck['originProducerSource']) == pin_part(sources['originLibrary']) and
            precheck['originProducerAndCurrentMetadataRecheckedByNativeController'] is False and
            precheck['cacheOwner'] == [2064, 168240, 16832, 0, 0] and
            precheck['nativeControllerEntered'] is False and
            precheck['newOutputCreatedByDispatcher'] is False and
            precheck['newBuildCreatedByDispatcher'] is False and
            type(precheck['childProcessesCreatedByDispatcher']) is int and
            precheck['childProcessesCreatedByDispatcher'] == 0 and precheck['errors'] == [] and
            precheck['requiredMemoryBytes'] == DISPATCH_MEMORY and
            precheck['originalMemoryFloorBytes'] == MEMORY_FLOOR and
            precheck['additionalDispatcherReserveBytes'] == 128*MIB and
            integer(precheck['memAvailableBytes'], DISPATCH_MEMORY) and
            integer(precheck['rootFreeBytes'], ROOT_ADMISSION+1) and
            integer(precheck['developmentFreeBytes'], DEV_ADMISSION+1) and
            finite(precheck['dispatchReadSeconds'], 0, 10) and precheck['dispatchReadSeconds'] < 10,
            'exact source/origin and unchanged immediate pre-entry gates')
    expected_absences = [str(ROOT), str(BUILD), str(ROOT.parent/'swift-attempt4'),
        '/mnt/development/projects/caches/pinkha-e-final-engine-swift-attempt4-20261127']
    require(precheck['absentPaths'] == expected_absences, 'four separately fresh output/build names')
    origin_rows = [row for row in precheck['resourceInputs'] if row.get('kind') == 'plain-cache-origin']
    require(len(precheck['resourceInputs']) == 5 and len(origin_rows) == 1 and
            pin_part(origin_rows[0]) == origin and
            origin_rows[0]['parentOwner'] == [2064, 1101866, 16832, 0, 0],
            'exact original dispatcher resource receipt join')
    for role, kind in (('receipt', 'failed-native10-lower-admission'),
                       ('manifest', 'failed-native10-lower-manifest')):
        selected = [row for row in precheck['resourceInputs'] if row.get('kind') == kind]
        require(len(selected) == 1 and pin_part(selected[0]) == failed_lower[role] and
                selected[0]['parentOwner'] == [2064, 1101866, 16832, 0, 0],
                'exact independently supplied lower dispatcher input '+role)
    require(sum(item.get('schema') == STDOUT_SCHEMA for item in records) == 1 and
            final.get('schema') == STDOUT_SCHEMA, 'one unique final native stdout record, last')
    return final, {
        'id': job['id'], 'status': job['status'], 'exitCode': job['exit_code'],
        'source': job['source'], 'tool': job['tool'], 'host': job['host'],
        'timeoutSeconds': job['timeout_s'], 'outputTruncated': job['output_truncated'],
        'startedAt': job['started_at'], 'finishedAt': job['finished_at'],
        'durationSeconds': job['duration_s'],
        'originalOutputBytes': len(output.encode('utf-8')),
        'originalOutputSHA256': hashlib.sha256(output.encode('utf-8')).hexdigest(),
        'originalRecordCount': len(records), 'readinessSampleCount': len(samples),
        'threeConsecutiveOriginalAdmissions': True,
        'dispatcherSource': dict(expected['dispatcherSource']),
        'exactNativeArgv': list(precheck['nativeArgv']),
        'readFieldUsedForAcceptance': False, 'oldPIDsProbed': False}


def qualify_terminal(native, terminal, stdout, primary_pin, terminal_pin, sources):
    exact_keys(stdout, ('schema', 'status', 'receipt', 'errors', 'completionErrors',
                       'ownedOutputCreated', 'ownedBuildCreated', 'allOwnedGroupsPositivelyAbsent',
                       'terminalGate', 'primaryReceiptAloneIsAcceptance', 'terminalRetentionFailure'),
               'closed original controller final stdout')
    require(stdout['schema'] == STDOUT_SCHEMA and stdout['status'] == PASS and
            stdout['receipt'] == primary_pin['path'] and stdout['errors'] == [] and
            stdout['completionErrors'] == [] and stdout['ownedOutputCreated'] is True and
            stdout['ownedBuildCreated'] is True and stdout['allOwnedGroupsPositivelyAbsent'] is True and
            stdout['primaryReceiptAloneIsAcceptance'] is False and
            stdout['terminalRetentionFailure'] is None, 'original controller qualified terminal success')
    gate = stdout['terminalGate']
    exact_keys(gate, ('status', 'primary', 'terminalCandidate', 'terminalReceiptQualified',
                     'evidenceBytesAfterFinalReceipts', 'encodedPrimaryAndTerminalReservationBytes',
                     'nativeAcceptanceFromPrimaryOrTerminalAlone'), 'closed original final retention gate')
    require(gate['status'] == PASS and gate['primary'] == primary_pin and
            gate['terminalCandidate'] == terminal_pin and gate['terminalReceiptQualified'] is True and
            gate['nativeAcceptanceFromPrimaryOrTerminalAlone'] is False and
            integer(gate['evidenceBytesAfterFinalReceipts'], 0, EVIDENCE_CAP-1) and
            integer(gate['encodedPrimaryAndTerminalReservationBytes'], 1, EVIDENCE_CAP-1),
            'whole primary and terminal pins from actual post-allocation qualification')
    exact_keys(terminal, ('schema', 'status', 'computedOutcome', 'primary',
                          'terminalReceiptQualified', 'requiresQualifiedControllerStdout',
                          'evidenceBytesAfterPrimary', 'allOwnedGroupsPositivelyAbsent', 'controller'),
               'closed original provisional terminal candidate')
    require(terminal['schema'] == TERMINAL_SCHEMA and
            terminal['status'] == 'TERMINAL_CANDIDATE_REQUIRES_SUCCESSFUL_CONTROLLER_STDOUT' and
            terminal['computedOutcome'] == PASS and terminal['primary'] == primary_pin and
            terminal['terminalReceiptQualified'] is False and
            terminal['requiresQualifiedControllerStdout'] is True and
            terminal['allOwnedGroupsPositivelyAbsent'] is True and
            integer(terminal['evidenceBytesAfterPrimary'], 0, EVIDENCE_CAP-1) and
            terminal['controller'] == {key: sources['main'][key] for key in ('bytes', 'sha256')},
            'terminal remains provisional and matches the reviewed actual controller')
    require(type(native) is dict and native['status'] == PRIMARY_STATUS and
            native['computedOutcome'] == PASS and native['terminalReceiptQualified'] is False and
            native['requiresQualifiedControllerStdoutAndTerminal'] is True and
            native['protocol'] == 'pinkha-heart-final-engine-qualification-v1' and
            native['errors'] == [] and native['completionErrors'] == [] and
            native['ownedOutputCreated'] is True and native['ownedBuildCreated'] is True and
            native['allOwnedGroupsPositivelyAbsent'] is True and native['buildRoot'] == str(BUILD) and
            native['sourceReceipt'] == str(ROOT.parent/'source-attempt4/receipt.json') and
            native['sourceReceiptSHA256'] == SOURCE_RECEIPT_SHA,
            'original primary is preserved provisional, with exactly joined computed outcome')
    return gate


def qualify_source_and_policy(reader, native, sources):
    observed_sources = {}
    for role in ('main', 'parentSupport', 'originLibrary', 'wrapper', 'unit', 'failedLowerLibrary'):
        pin = sources[role]
        join_manifest(native, pin)
        observed_sources[role] = reader.source(pin)
    require(native['privateCacheParentControl'] == pin_part(sources['parentSupport']) and
            native['privateCacheOriginControl'] == pin_part(sources['originLibrary']),
            'actual parent and origin producer sources joined exactly')
    policy = native['resourcePolicy']
    expected = {
        'rootAdmissionBytes': ROOT_ADMISSION, 'developmentAdmissionBytes': DEV_ADMISSION,
        'rootLiveFloorBytes': ROOT_FLOOR, 'developmentLiveFloorBytes': DEV_FLOOR,
        'ownedBuildCapBytes': BUILD_CAP, 'ownedEvidenceCapBytes': EVIDENCE_CAP,
        'minimumAdmissionMemAvailableBytes': MEMORY_FLOOR,
        'sharedCacheGrowthCapBytes': SHARED_GROWTH_CAP,
        'controllerSeconds': 2400, 'finalVerificationSeconds': 90,
        'freshCacheBaselineRequired': True, 'cacheHitOrSufficiencyAssumed': False,
        'buildCapChangeFromSeventhBytes': 32*MIB, 'additionalCacheCapChangeFromSeventhBytes': -448*MIB,
        'observedSeventhFailedBuildPeakBytes': 807120305, 'observedSeventhCacheGrowthBytes': 503439360}
    require(policy == expected, 'every original native resource policy field unchanged')
    for key in ('initialOutputAdmission', 'resourceAdmission'):
        require(integer(native[key]['/'], ROOT_ADMISSION+1) and
                integer(native[key]['/mnt/development'], DEV_ADMISSION+1),
                'original initial and pre-command disk admissions')
    require(integer(native['initialOutputMemAvailableBytes'], MEMORY_FLOOR) and
            integer(native['admissionMemAvailableBytes'], MEMORY_FLOOR) and
            integer(native['minimumFreeBytes']['/'], ROOT_FLOOR) and
            integer(native['minimumFreeBytes']['/mnt/development'], DEV_FLOOR) and
            integer(native['sampledBuildPeakBytes'], 0, BUILD_CAP-1) and
            integer(native['sampledEvidencePeakBytes'], 0, EVIDENCE_CAP-1) and
            integer(native['sampledSharedCacheGrowthPeakBytes'], 0, SHARED_GROWTH_CAP-1) and
            finite(native['seconds'], 0, 2490),
            'original strict allocation caps and finite lifetime')
    for key in ('allRecordedInputsUnchanged', 'buildCacheOwnerUnchanged',
                'completeAdmittedPublicModuleUnchanged', 'completeOriginalProducerSourceUnchanged',
                'completePreviousProducerSourceUnchanged', 'completeClipboardProducerSourceUnchanged',
                'completeNativeSourceUnchanged', 'completeEffectiveOverlaySourceUnchanged',
                'secretLogScanPassed'):
        require(native[key] is True, 'mandatory original final source flag '+key)
    counters = {
        'declaredTestEvents': 117, 'declaredParentMethods': 56, 'declaredSubcases': 61,
        'declaredNewTestEvents': 97, 'declaredRetainedPassingTestEvents': 20,
        'actualNewCommandCount': 16, 'actualNewTestEventCount': 97,
        'retainedPassingTestEventCount': 20, 'actualIsolatedTestPIDCount': 14,
        'newIsolatedTestPIDCount': 14, 'actualTopLevelMethods': 56, 'actualSubcases': 61,
        'actualNewTopLevelMethods': 46, 'actualNewSubcases': 51,
        'retainedTopLevelMethods': 10, 'retainedSubcases': 10,
        'actualFreshAccountRoots': 4, 'actualFreshQualifiedAccountCopies': 2,
        'retainedAccountOpens': 0}
    for key, value in counters.items():
        require(type(native[key]) is int and native[key] == value, 'unchanged native accounting '+key)
    require(native['privateCacheScope'] == {
        'buildCapBytes': BUILD_CAP, 'evidenceCapBytes': EVIDENCE_CAP,
        'sharedCacheGrowthCapBytes': SHARED_GROWTH_CAP, 'priorNative9FailureUnchanged': True,
        'priorNative10FailureUnchanged': True, 'failedNative10CompletionOrTestCredit': False,
        'failedNative10CacheLowerCurrentByteAdmissionRequired': True,
        'cacheHitOrBuildFitClaim': False, 'oldUnitV1AndTwentyRetainedEventsReinterpreted': False} and
        native['privateCacheFinal'] == {
        'commands': 16, 'unitV2Owners': 7, 'actualParentNamespacesUnchanged': True,
        'cacheHitsOrBuildFitClaimed': False, 'testOrNativeAcceptanceFromReadyOnly': False},
        'complete sixteen-command and seven-owner current closure')
    return observed_sources


def qualify_origin(native, origin, origin_pin, source):
    require(origin['schema'] == ORIGIN_SCHEMA and origin['status'] == ORIGIN_PASS and
            pin_part(origin['librarySource']) == pin_part(source) and
            native['privateCacheOriginReceipt'] == origin_pin,
            'one actual current-v3 complete byte admission from the independently pinned source')
    counts = {'before': 6513, 'after': 6513, 'hashedBytes': 347876210, 'hashedFiles': 5742}
    require(origin['counts'] == counts and all(type(v) is int for v in origin['counts'].values()) and
            origin['inputScope'] == list(LOWER_PATHS[2:]) and
            finite(origin['elapsedSeconds'], 0, 45) and origin['elapsedSeconds'] < 45,
            'complete finite original three-root byte admission')
    for key in ('all6513CurrentTenFieldsExact', 'all6513OldNineNonAtimeFieldsExact',
                'all5742WholeFileSHA256Exact', 'allCurrentCopyMetadataAndXattrsUnchanged',
                'allSourceRootsPhysicalSingleDevice', 'onlyExplicitAtimeTransitionsApplied',
                'inputsBeforeAfterExact'):
        require(origin[key] is True, 'original byte admission flag '+key)
    for key in ('originalCustodyRewritten', 'copiedPayloadEmitted', 'oldRunRootsRead',
                'originalOverlayRestorationClaim', 'cacheHitOrBuildFitClaim'):
        require(origin[key] is False, 'no widened origin authority '+key)
    for key in ('projectWrites', 'children', 'mountsOrCacheMutations'):
        require(type(origin[key]) is int and origin[key] == 0, 'read-only original byte admission '+key)
    summary = native['plainCacheOrigin']
    require(summary['schema'] == 'pinkha-fixed-plain-cache-origin-reuse-v2' and
            summary['status'] == 'PAIRED_CURRENT_METADATA_VERIFIED_NO_BYTE_REPLAY' and
            type(summary['completedPairs']) is int and summary['completedPairs'] == 1 and
            type(summary['completeMetadataPasses']) is int and summary['completeMetadataPasses'] == 2 and
            summary['beforeAwaitingAfter'] is False and summary['failed'] is False and
            summary['priorActualByteAdmissionCounts'] == counts and
            summary['transitionValidation'] == origin['transitionValidation'] and
            summary['observerDirectoryTransitionValidation'] ==
                origin['observerDirectoryTransitionValidation'] and
            summary['oldRunRootsRead'] is False and summary['runtimeRelease'] is False and
            summary['parentOwnsActualAdmissionAndResourceQualification'] is True,
            'one full original strict before/after metadata pair without byte replay')
    for key in ('cacheBytesReplayed', 'projectWrites', 'cacheMutations', 'children'):
        require(type(summary[key]) is int and summary[key] == 0, 'readonly metadata reuse '+key)
    control_keys = ('librarySource', 'custody', 'observationSummary', 'metadataMap',
                    'observerSource', 'observerDirectoryTransition')
    exact_keys(summary['inputPins'], control_keys+('originReceipt',), 'complete v3 original input set')
    for key in control_keys:
        require(summary['inputPins'][key] == origin[key], 'exact prior/current origin input '+key)
        join_manifest(native, pin_part(origin[key]))
    require(pin_part(summary['inputPins']['originReceipt']) == origin_pin,
            'same independently supplied original byte receipt')
    join_manifest(native, origin_pin)
    roots = origin['roots']
    require(type(roots) is list and len(roots) == 3, 'three exact actual copy roots')
    for root, path in zip(roots, LOWER_PATHS[2:]):
        require(root['path'] == path and root['wholeFileHashesJoined'] is True and
                root['finalFullInventoryEqual'] is True and hex_value(root['actualInventorySHA256']) and
                type(root['rootIdentity']) is list and len(root['rootIdentity']) == 10 and
                all(integer(value) for value in root['rootIdentity']), 'complete exact copied-root proof')
    require(sum(row['entries'] for row in roots) == 6513 and
            sum(row['files'] for row in roots) == 5742 and
            sum(row['logicalFileBytes'] for row in roots) == 347876210,
            'whole original copy counts remain exact')
    expected_roots = [{key: row[key] for key in ('path', 'rootIdentity', 'entries', 'actualInventorySHA256')}
                      for row in roots]
    for phase, key in (('before', 'lastBefore'), ('after', 'lastAfter')):
        actual = summary[key]
        require(actual == native['plainCacheOrigin'+phase.capitalize()+'Commands'] and
                actual['phase'] == phase and type(actual['entries']) is int and actual['entries'] == 6513 and
                actual['roots'] == expected_roots and
                type(actual['cacheBytesRead']) is int and actual['cacheBytesRead'] == 0 and
                type(actual['cacheFilesRehashed']) is int and actual['cacheFilesRehashed'] == 0 and
                actual['allNamesMetadataAndXattrsExact'] is True and
                actual['allInputMetadataExact'] is True and actual['testOrNativeAcceptance'] is False and
                actual['originReceipt'] == summary['inputPins']['originReceipt'] and
                actual['metadataMap'] == origin['metadataMap'] and
                finite(actual['elapsedSeconds'], 0, 45) and actual['elapsedSeconds'] < 45,
                'complete recorded metadata pass '+phase)
    return {'schema': ORIGIN_SCHEMA, 'receipt': origin_pin, 'counts': counts,
            'actualByteProofAndCompleteOriginalMetadataPairJoined': True,
            'currentCopyCensusOrPayloadReplayedByConsumer': False}




FAILED_LIBRARY_SOURCE = {"path":"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/failed_native10_plain_lower.py","bytes":80106,"sha256":"03227fbc43d307ba13f99ce5aa5162373a5130a35dbdf579f33c2581c0bb8461","gitBlob":"b3d816109a8fa756146eab91c021591069416af6"}

# Pure exact-data constants/predicates from the pinned ordinary-copy library.
# They never import a producer, walk either cache tree or read cache payload.
_FAILED_MIB = 1024**2
_FAILED_PREP = Path('/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1')
_FAILED_PREP_OWNER = [2064, 1101866, 16832, 0, 0]
_FAILED_RUNTIME = Path('/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/runtime-attempt10')
_FAILED_BUILD = Path('/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt10-20261127')
_FAILED_SOURCE = _FAILED_BUILD/'cache-upper'
_FAILED_SOURCE_OWNER = [2064, 185102, 16832, 0, 0]
_FAILED_COPY_PARENT = Path('/var/lib')
_FAILED_COPY_PARENT_OWNER = [2049, 83657, 16877, 0, 0]
_FAILED_COPY = _FAILED_COPY_PARENT/'pinkha-e-failed-native10-plain-copy-20261129-attempt1'
_FAILED_COPY_DEVICE = 2049
_FAILED_COPY_CAP, _FAILED_COPY_DIRECTORY_CAP, _FAILED_COPY_PARENT_RESERVE = 512*_FAILED_MIB, 65536, 65536
_FAILED_ROOT_NATIVE_ADMISSION, _FAILED_DEV_NATIVE_ADMISSION = 2281701376, 1577058304
_FAILED_SOURCE_CENSUS = {'bytes': 1425074,
    'sha256': 'cca349f6349dafa6be46b23eb0d66262976ece94177ae0aeb3ae9119954c6e2a'}
_FAILED_ROOT_SOURCE_XATTRS = [['trusted.overlay.impure', 'eQ=='],
                      ['trusted.overlay.uuid', 'ASjYZK0SQ1CCUjV9yd7G9g==']]
_FAILED_LIBRARY = _FAILED_PREP/'failed_native10_plain_lower.py'
_FAILED_ADMISSION = _FAILED_PREP/'failed-native10-plain-lower-admission.json'
_FAILED_MANIFEST = _FAILED_PREP/'failed-native10-plain-lower-manifest.json'
_FAILED_CANDIDATE = _FAILED_PREP/'failed-native10-plain-lower-candidate.json'
_FAILED_EXPECTED_ENTRIES, _FAILED_EXPECTED_FILES, _FAILED_EXPECTED_DIRECTORIES = 4749, 4492, 257
_FAILED_EXPECTED_LOGICAL_ENTRY_BYTES = 485741460
_FAILED_EXPECTED_ALLOCATED_BYTES = _FAILED_EXPECTED_CHARGED_BYTES = 501964800
_FAILED_ENTRY_CAP, _FAILED_FD_CAP, _FAILED_DEPTH_CAP = 8000, 32, 4
_FAILED_WALL_SECONDS, _FAILED_ADDRESS_SPACE_BYTES = 45, 256*_FAILED_MIB
_FAILED_MANIFEST_CAP, _FAILED_RECEIPT_CAP, _FAILED_CONTROL_CAP = 4*_FAILED_MIB, 32768, 64*_FAILED_MIB
_FAILED_CONTROL_COUNT = 10
_FAILED_ROOT_FLOOR, _FAILED_DEV_FLOOR, _FAILED_OUTPUT_BUDGET = 2*1024**3, 512*_FAILED_MIB, 8*_FAILED_MIB
_FAILED_MANIFEST_SCHEMA = 'pinkha-failed-native10-ordinary-copy-lower-manifest-v1'
_FAILED_CANDIDATE_SCHEMA = 'pinkha-failed-native10-ordinary-copy-lower-candidate-v1'
_FAILED_CANDIDATE_STATUS = 'PROVISIONAL_FAILED_NATIVE10_ORDINARY_COPY_REQUIRES_ORIGINAL_SUCCESSFUL_JOB'
_FAILED_STDOUT_SCHEMA = 'pinkha-failed-native10-ordinary-copy-lower-byte-admission-v1'
_FAILED_PASS = 'PASS_FAILED_NATIVE10_ORDINARY_COPY_BYTES_AS_READONLY_LOWER_NOT_NATIVE_ACCEPTANCE'
_FAILED_REUSE_SCHEMA = 'pinkha-failed-native10-ordinary-copy-lower-reuse-v1'
_FAILED_HOST = 'host_299cf75f6b338ecd'
_FAILED_FAILED_JOB_ID = 'job_ca11912e067d'
_FAILED_FAILURE_MESSAGE = 'owned native product and compiler temporary allocation cap'
_FAILED_METADATA_FIELDS = ('device', 'inode', 'mode', 'uid', 'gid', 'nlink', 'size',
                   'blocks', 'atimeNS', 'mtimeNS', 'ctimeNS')
_FAILED_DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC
_FAILED_FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC | os.O_NONBLOCK
_FAILED_SIGNALS = {signal.SIGTERM, signal.SIGINT, signal.SIGALRM, signal.SIGXCPU}
_FAILED_FAILURE_PINS = {
    'originalFailedJob': {'path': str(_FAILED_PREP/'native10-failed-original-job.json'),
        'bytes': 10934, 'sha256': '5f4b5afd3d85adf85098ceba06e8624a80613f4681a3ee6353255d4dd9c8ff48'},
    'request': {'path': str(_FAILED_RUNTIME/'cache-requests/00-unit-application.json'),
        'bytes': 4441, 'sha256': '34a87c7dc429c0597bb04181cd25047ce47ea66d7b2d0397e89f0d4db24b52e5'},
    'ready': {'path': str(_FAILED_RUNTIME/'cache-receipts/00-unit-application.json'),
        'bytes': 22895, 'sha256': '10a6c5e3b14b466a5b182292a85e5b9936c917cb5a143a0d7d1557e668c5a345'},
    'started': {'path': str(_FAILED_RUNTIME/'commands/unit-application/started.json'),
        'bytes': 606, 'sha256': '9242f60eb10d33e38465b3070ed4e2d9cbd9d5ff75beb85edc0df80985b7cbe8'},
    'result': {'path': str(_FAILED_RUNTIME/'commands/unit-application/result.json'),
        'bytes': 1138, 'sha256': '9ca9b54b517c7f9a69ee68747ad8c9de83fa201eece4af93ba6ea24dbae3e7eb'},
    'terminalFailure': {'path': str(_FAILED_RUNTIME/'terminal-failure.json'),
        'bytes': 348, 'sha256': 'd3206f596b0997c7e7bfab42aa6d02ed28ed744832f783ed4ed8c8a4466a22c0'},
}
_FAILED_PROVENANCE_ROLES = frozenset(('librarySource', *_FAILED_FAILURE_PINS))
_FAILED_ALL_ROLES = frozenset((*_FAILED_PROVENANCE_ROLES, 'admission', 'manifest', 'candidate'))


def _failed_digest(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def _failed_exact_metadata(value):
    exact_keys(value, _FAILED_METADATA_FIELDS, 'closed eleven-field integer metadata')
    require(all(integer(value[name]) for name in _FAILED_METADATA_FIELDS), 'unrounded exact metadata integers')
    return value


def _failed_fixed_pin(value, path, maximum, source=False):
    exact_keys(value, ('path', 'bytes', 'sha256', 'gitBlob') if source else
               ('path', 'bytes', 'sha256'), 'closed independent whole-file pin')
    require(value['path'] == str(path) and integer(value['bytes'], 1, maximum) and
            type(value['sha256']) is str and re.fullmatch('[0-9a-f]{64}', value['sha256']),
            'fixed absolute input and exact bounded bytes/SHA')
    if source:
        require(type(value['gitBlob']) is str and re.fullmatch('[0-9a-f]{40}', value['gitBlob']),
                'independently pinned library Git identity')
    return dict(value)


def _failed_pin_only(value):
    return {key: value[key] for key in ('path', 'bytes', 'sha256')}


def _failed_safe_relative(value):
    require(type(value) is str and len(value.encode('utf-8', 'strict')) <= 4096 and
            (value == '' or (not value.startswith('/') and
             len(value.split('/')) <= _FAILED_DEPTH_CAP and
             all(part not in ('', '.', '..') and '\0' not in part for part in value.split('/')))),
            'bounded exact UTF8 relative cache name')


def _failed_validate_source_xattrs(value, relative):
    require(type(value) is list and len(value) <= 2 and
            all(type(row) is list and len(row) == 2 and
                type(row[0]) is str and type(row[1]) is str for row in value),
            'closed bounded original xattr pairs')
    names = [row[0] for row in value]
    require(names == sorted(set(names)) and
            set(names) <= {'trusted.overlay.impure', 'trusted.overlay.origin', 'trusted.overlay.uuid'},
            'only actual source-only names; no metacopy, redirect, opaque or whiteout')
    for name, encoded in value:
        require(len(encoded) <= 40, 'bounded canonical original attribute bytes')
        raw = base64.b64decode(encoded, validate=True)
        require(base64.b64encode(raw).decode('ascii') == encoded, 'canonical exact attribute bytes')
        if name == 'trusted.overlay.impure':
            require(raw == b'y', 'exact impure marker retained only as data')
        elif name == 'trusted.overlay.uuid':
            require(relative == '' and encoded == _FAILED_ROOT_SOURCE_XATTRS[1][1] and len(raw) == 16,
                    'exact root-only UUID retained only as data')
        else:
            require(relative != '' and 0 < len(raw) <= 29, 'bounded opaque original handle data')
    if relative == '':
        require(value == _FAILED_ROOT_SOURCE_XATTRS, 'exact original root attribute pair')
    return value


def _failed_totals(rows):
    return {'entries': len(rows),
            'files': sum(row['kind'] == 'file' for row in rows.values()),
            'directories': sum(row['kind'] == 'directory' for row in rows.values()),
            'logicalEntryBytes': sum(row['metadata']['size'] for row in rows.values()),
            'logicalFileBytes': sum(row['metadata']['size'] for row in rows.values() if row['kind'] == 'file'),
            'allocatedBytes': sum(row['metadata']['blocks']*512 for row in rows.values()),
            'chargedBytes': sum(max(row['metadata']['size'], row['metadata']['blocks']*512)
                                for row in rows.values())}


def _failed_require_source_totals(value):
    exact_keys(value, ('entries', 'files', 'directories', 'logicalEntryBytes', 'logicalFileBytes',
                       'allocatedBytes', 'chargedBytes'), 'closed original inventory totals')
    require(all(integer(item) for item in value.values()) and
            (value['entries'], value['files'], value['directories'], value['logicalEntryBytes'],
             value['allocatedBytes'], value['chargedBytes']) ==
            (_FAILED_EXPECTED_ENTRIES, _FAILED_EXPECTED_FILES, _FAILED_EXPECTED_DIRECTORIES, _FAILED_EXPECTED_LOGICAL_ENTRY_BYTES,
             _FAILED_EXPECTED_ALLOCATED_BYTES, _FAILED_EXPECTED_CHARGED_BYTES) and
            0 <= value['logicalFileBytes'] <= value['logicalEntryBytes'],
            'exact root-inclusive original inventory, with directory bytes never hashed')


def _failed_require_copy_totals(value, source_totals):
    exact_keys(value, source_totals, 'same closed destination inventory fields')
    require(all(integer(item) for item in value.values()) and
            (value['entries'], value['files'], value['directories'], value['logicalFileBytes']) ==
            (_FAILED_EXPECTED_ENTRIES, _FAILED_EXPECTED_FILES, _FAILED_EXPECTED_DIRECTORIES, source_totals['logicalFileBytes']) and
            value['logicalEntryBytes'] >= value['logicalFileBytes'] and
            value['chargedBytes']+_FAILED_COPY_PARENT_RESERVE <= _FAILED_COPY_CAP and
            value['allocatedBytes'] <= value['chargedBytes'],
            'exact copied bytes/counts and bounded actual destination allocation')


def _failed_copy_owner(value):
    require(type(value) is list and len(value) == 5 and
            all(integer(item) for item in value) and value[0] == _FAILED_COPY_DEVICE and
            value[1] > 0 and value[2:] == [stat.S_IFDIR|0o700, 0, 0],
            'complete actual fresh ROOTFS private owner; no guessed inode')
    return list(value)


def _failed_source_census(scope, rows):
    """Exact Root observer shape: Python integers, root dot, no terminal LF."""
    value, groups = {}, {}
    for relative, row in rows.items():
        scope.guard()
        attrs = _failed_validate_source_xattrs(row['xattrs'], relative)
        group = tuple(item[0] for item in attrs)
        groups[group] = groups.get(group, 0)+1
        value['.' if relative == '' else relative] = {
            'kind': row['kind'], 'metadata': [row['metadata'][name] for name in _FAILED_METADATA_FIELDS],
            'xattrs': attrs, 'names': row['names'] if row['kind'] == 'directory' else []}
    require(groups == {(): 3287, ('trusted.overlay.impure', 'trusted.overlay.origin'): 254,
                        ('trusted.overlay.impure', 'trusted.overlay.uuid'): 1,
                        ('trusted.overlay.origin',): 1207}, 'exact complete observed attribute groups')
    raw = json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True,
                     allow_nan=False).encode()
    require(_failed_digest(raw) == _FAILED_SOURCE_CENSUS, 'entire exact original metadata/names/attribute census')
    return dict(_FAILED_SOURCE_CENSUS)


def _failed_array_metadata(value):
    require(type(value) is list and len(value) == len(_FAILED_METADATA_FIELDS) and
            all(integer(item) for item in value), 'exact compact eleven-field integer metadata')
    return dict(zip(_FAILED_METADATA_FIELDS, value))


def _failed_manifest_rows(value, source, provenance, scope):
    exact_keys(value, ('schema', 'root', 'rootOwner', 'sourceRoot', 'sourceRootOwner',
                       'sourceCensus', 'producerSource', 'provenanceInputs',
                       'sourceTotals', 'totals', 'entries', 'policy'), 'closed ordinary-copy manifest')
    require(value['schema'] == _FAILED_MANIFEST_SCHEMA and value['root'] == str(_FAILED_COPY) and
            value['sourceRoot'] == str(_FAILED_SOURCE) and value['sourceRootOwner'] == _FAILED_SOURCE_OWNER and
            value['sourceCensus'] == _FAILED_SOURCE_CENSUS and value['producerSource'] == source and
            value['provenanceInputs'] == provenance and value['policy'] == _failed_policy(),
            'exact original source and new ordinary-copy provenance')
    root_owner = _failed_copy_owner(value['rootOwner'])
    require(type(value['entries']) is list and len(value['entries']) == _FAILED_EXPECTED_ENTRIES,
            'exact bounded root-inclusive correspondence')
    source_rows, copied_rows, source_ids, copied_ids = {}, {}, set(), set()
    for row in value['entries']:
        scope.guard()
        require(type(row) is dict and row.get('kind') in ('directory', 'file'), 'ordinary manifest member')
        directory = row['kind'] == 'directory'
        exact_keys(row, ('relativePath', 'kind', 'sourceMetadata', 'sourceXattrs',
                        'metadata', 'xattrs', 'names' if directory else 'sha256'),
                   'closed one-to-one original/copy member')
        name = row['relativePath']
        _failed_safe_relative(name)
        require(name not in source_rows and row['xattrs'] == [], 'unique plain destination member')
        original, copied = _failed_array_metadata(row['sourceMetadata']), _failed_array_metadata(row['metadata'])
        attrs = _failed_validate_source_xattrs(row['sourceXattrs'], name)
        for info, device, identities in ((original, _FAILED_SOURCE_OWNER[0], source_ids), (copied, _FAILED_COPY_DEVICE, copied_ids)):
            require(info['device'] == device and info['uid'] == info['gid'] == 0 and
                    not (stat.S_IMODE(info['mode']) & 0o7022) and
                    ((directory and stat.S_ISDIR(info['mode'])) or
                     (not directory and stat.S_ISREG(info['mode']) and info['nlink'] == 1)),
                    'exact per-tree kind, ownership and permissions')
            physical = (info['device'], info['inode'])
            require(info['inode'] > 0 and physical not in identities, 'unique physical member per tree')
            identities.add(physical)
        require(original['mode'] == copied['mode'], 'all original permission bits on new inode')
        original_row = {'relativePath': name, 'kind': row['kind'], 'metadata': original, 'xattrs': attrs}
        copied_row = {'relativePath': name, 'kind': row['kind'], 'metadata': copied, 'xattrs': []}
        if directory:
            require(type(row['names']) is list and len(row['names']) <= _FAILED_ENTRY_CAP and
                    row['names'] == sorted(set(row['names'])) and
                    copied['size'] <= _FAILED_COPY_DIRECTORY_CAP and copied['blocks']*512 <= _FAILED_COPY_DIRECTORY_CAP,
                    'complete sorted names and finite destination directory allocation')
            for child in row['names']:
                scope.guard()
                _failed_safe_relative(child)
                require(child and '/' not in child, 'immediate child only')
            original_row['names'], copied_row['names'] = list(row['names']), list(row['names'])
        else:
            require(integer(original['size'], 0, 256*_FAILED_MIB) and original['size'] == copied['size'] and
                    type(row['sha256']) is str and re.fullmatch('[0-9a-f]{64}', row['sha256']),
                    'same exact file size and verified whole _failed_digest')
            original_row['sha256'] = copied_row['sha256'] = row['sha256']
        source_rows[name], copied_rows[name] = original_row, copied_row
    require(list(source_rows) == sorted(source_rows) and '' in source_rows and
            source_rows['']['kind'] == copied_rows['']['kind'] == 'directory' and
            [source_rows['']['metadata'][field] for field in ('device', 'inode', 'mode', 'uid', 'gid')] ==
                _FAILED_SOURCE_OWNER and
            [copied_rows['']['metadata'][field] for field in ('device', 'inode', 'mode', 'uid', 'gid')] ==
                root_owner and not (source_ids & copied_ids), 'canonical independent physical roots')
    children = {name: [] for name, row in source_rows.items() if row['kind'] == 'directory'}
    for name in source_rows:
        scope.guard()
        if name:
            parent, _, child = name.rpartition('/')
            require(parent in children, 'every child has a declared directory')
            children[parent].append(child)
    for name, names in children.items():
        require(sorted(names) == source_rows[name]['names'] == copied_rows[name]['names'],
                'exhaustive membership in both trees')
        subdirectories = sum(source_rows[(name+'/'+child) if name else child]['kind'] == 'directory'
                             for child in names)
        require(copied_rows[name]['metadata']['nlink'] == 2+subdirectories, 'exact fresh directory link count')
    source_totals, copy_totals = _failed_totals(source_rows), _failed_totals(copied_rows)
    _failed_require_source_totals(source_totals)
    _failed_require_copy_totals(copy_totals, source_totals)
    require(source_totals == value['sourceTotals'] and copy_totals == value['totals'],
            'complete original/copy aggregate identities')
    _failed_source_census(scope, source_rows)
    return source_rows, copied_rows, root_owner


def _failed_policy():
    return {'sourceCacheWrites': 0, 'sourceAttributeMutations': 0, 'sourceRelocations': 0,
            'children': 0, 'processProbes': 0, 'mounts': 0, 'accountReads': 0,
            'oldPlainCopyPayloadReads': 0, 'native10OutcomePreserved': 'FAIL',
            'newTestEventsCredited': 0, 'nativeAcceptance': False, 'cacheHitOrBuildFitClaim': False,
            'nativeRuntimeCapsUnchanged': True, 'ordinaryCopyOnly': True, 'readOnlyLowerOnly': True,
            'destinationEmptyXattrsRequired': True, 'sourceXattrsRetainedOnlyAsData': True,
            'sourceAndDestinationPermissionsEqual': True, 'noAtimeExceptions': True,
            'rootInclusiveEntriesPerTree': _FAILED_EXPECTED_ENTRIES, 'sourcePayloadHashPasses': 1,
            'destinationPayloadVerificationPasses': 1, 'partialCopiesRetainedUnqualified': True}


def _failed_job(value, success):
    exact_keys(value, ('ok', 'job'), 'original notifications_get envelope')
    require(value['ok'] is True, 'original job retrieval')
    job = value['job']
    exact_keys(job, ('id', 'type', 'source', 'severity', 'tool', 'host', 'status',
                    'exit_code', 'created_at', 'started_at', 'finished_at', 'duration_s',
                    'error', 'output_truncated', 'timeout_s', 'read', 'notified',
                    'notify_spec', 'output'), 'complete original job schema')
    require(type(job['id']) is str and re.fullmatch('[A-Za-z0-9_-]{1,128}', job['id']) and
            job['type'] == 'job_result' and job['source'] == 'script_run@'+_FAILED_HOST and
            job['tool'] == 'script_run' and job['host'] == _FAILED_HOST and
            job['status'] == ('succeeded' if success else 'failed') and
            job['severity'] == ('info' if success else 'warning') and
            type(job['exit_code']) is int and job['exit_code'] == (0 if success else 1) and
            job['error'] is None and job['output_truncated'] is False and
            type(job['timeout_s']) is int and job['timeout_s'] == (60 if success else 3160),
            'exact successful admission job or preserved failed Native10 job')
    require(type(job['read']) is bool and type(job['notified']) is dict and
            type(job['notify_spec']) is dict and
            type(job['created_at']) in (int, float) and math.isfinite(job['created_at']) and
            0 <= job['created_at'] <= 1e12 and
            type(job['duration_s']) in (int, float) and math.isfinite(job['duration_s']) and
            0 <= job['duration_s'] <= job['timeout_s'], 'finite actual original job duration')
    stamps = []
    for key in ('started_at', 'finished_at'):
        require(type(job[key]) is str and len(job[key]) <= 64, 'bounded actual UTC stamp')
        stamp = datetime.datetime.fromisoformat(job[key].replace('Z', '+00:00'))
        require(stamp.tzinfo is not None and stamp.utcoffset() == datetime.timedelta(0), 'actual UTC stamp')
        stamps.append(stamp)
    require(stamps[1] >= stamps[0], 'actual job completion after start')
    output = job['output']
    require(type(output) is str and '\0' not in output and
            0 < len(output.encode('utf-8')) <= _FAILED_RECEIPT_CAP, 'bounded complete original stdout')
    lines = output.splitlines()
    require(len(lines) == (1 if success else 7) and all(lines),
            'one final admission stdout or exact retained Native10 failure stream')
    return job, [parse(line.encode('utf-8')) for line in lines]


def _failed_failure_join(values):
    original, rows = _failed_job(values['originalFailedJob'], False)
    request, ready = values['request'], values['ready']
    started, result, failure = values['started'], values['result'], values['terminalFailure']
    require(original['id'] == _FAILED_FAILED_JOB_ID and
            rows[5]['schema'] == 'pinkha-e-native10-private-cache-dispatch-v1' and
            rows[5]['status'] == 'PASS_NATIVE10_PRECHECK_NATIVE_RESULT_PENDING' and
            rows[5]['sourceBytes'] == 192570 and
            rows[5]['sourceSHA256'] == 'a3e1f62bad743a05cb0ca072d6b72dad4764c82061eceacf10712011136bbe88',
            'exact actual failed source attempt, with no native acceptance from precheck')
    final = rows[-1]
    require(final['schema'] == 'pinkha-native117-private-cache-qualified-controller-stdout-v1' and
            final['status'] == 'FAIL' and final['receipt'] is final['terminalGate'] is None and
            final['primaryReceiptAloneIsAcceptance'] is False and
            final['allOwnedGroupsPositivelyAbsent'] is True and
            final['terminalRetentionFailure'] == _FAILED_FAILURE_PINS['terminalFailure'],
            'original failed final stdout and exact terminal-failure witness')
    require(request['schema'] == 'pinkha-native97-private-cache-request-v1' and
            ready['schema'] == 'pinkha-native97-private-cache-ready-v1' and
            request['commandIndex'] == ready['commandIndex'] == 0 and
            request['label'] == ready['label'] == 'unit-application' and
            request['previous'] is None and
            ready['previousNormalClosedCommand'] == {'firstCommand': True, 'previousOwnedGroupProbed': False} and
            ready['firstCommandUpperAndWorkEmpty'] is True and
            ready['status'] == 'READY_PRIVATE_READONLY_CACHE_BEFORE_GO_EXEC_NOT_NATIVE_ACCEPTANCE' and
            ready['stage'] == 'verified-before-ready' and ready['execCountAtReceipt'] == 0 and
            ready['goBuildExecutionClaim'] is ready['testExecutionClaim'] is ready['nativeAcceptanceClaim'] is False,
            'original first-command empty upper and pre-exec-only READY')
    require(_failed_pin_only(ready['request']) == _FAILED_FAILURE_PINS['request'] and
            request['ownedDirectoryIdentities'] == ready['ownedDirectoryIdentities'] and
            request['ownedDirectoryIdentities'][str(_FAILED_SOURCE)] == _FAILED_SOURCE_OWNER and
            ready['root'] == str(_FAILED_RUNTIME) and ready['buildRoot'] == str(_FAILED_BUILD) and
            ready['verifiedCacheOverlay']['upper'] == str(_FAILED_SOURCE) and
            ready['privateUpperChargedToUnchangedBuildCapBytes'] == 800*_FAILED_MIB and
            request['reservation']['buildCapBytes'] == ready['parentReservation']['buildCapBytes'] == 800*_FAILED_MIB and
            request['reservation']['sharedCacheGrowthCapBytes'] == 64*_FAILED_MIB and
            request['reservation']['evidenceCapBytes'] == 128*_FAILED_MIB,
            'actual owned upper, unchanged original build/evidence/cache limits')
    exact_keys(ready['wrapperSource'], ('path', 'bytes', 'sha256', 'metadata'), 'complete READY source row')
    _failed_exact_metadata(ready['wrapperSource']['metadata'])
    require(request['originalGoArgv'] == ready['originalGoArgv'] and
            request['wrapperSource'] == _failed_pin_only(ready['wrapperSource']) and
            request['driver'] == _failed_pin_only(ready['driver']) and
            request['originalGoArgv'][0] == request['driver']['path'] and
            request['wrapperSource']['path'] == str(_FAILED_PREP/'readonly_go_cache.py') and
            request['wrapperSource']['bytes'] == 54188 and
            request['wrapperSource']['sha256'] ==
                'fdf32709c55237bcd8da5475ad1c8f97ad88514d579613052605bf1c4bd1dddf',
            'exact failed owner request and executed wrapper source')
    expected_argv = [request['python']['path'], '-I', '-B', request['wrapperSource']['path'],
                     _FAILED_FAILURE_PINS['request']['path'], _FAILED_FAILURE_PINS['ready']['path']]
    require(started['argv'] == result['argv'] == expected_argv and
            started['cwd'] == result['cwd'] == request['cwd'] == ready['cwd'] and
            started['pid'] == result['pid'] == result['pgid'] ==
                ready['selfOwner']['pid'] == ready['selfOwner']['pgid'] == ready['selfOwner']['sid'] == 2328932 and
            result['processGroupAbsent'] is True and result['forcedCleanup'] is True and
            result['exitCode'] == -15 and result['signals'] == [15] and result['cleanupErrors'] == [] and
            result['stopReason'] == _FAILED_FAILURE_MESSAGE and
            result['originalError'] == {'type': 'RuntimeError', 'message': _FAILED_FAILURE_MESSAGE} and
            result['logSHA256'] == hashlib.sha256(b'').hexdigest(),
            'recorded failed owned group closed after SIGTERM, with zero log/test credit')
    require(failure['schema'] == 'pinkha-native117-retention-failure-v1' and failure['status'] == 'FAIL' and
            failure['terminalReceiptQualified'] is False and
            failure['primary'] == {'candidatePath': str(_FAILED_RUNTIME/'receipt.json'), 'qualified': False} and
            failure['error'] == {'type': 'RuntimeError', 'message': _FAILED_FAILURE_MESSAGE},
            'failed primary/terminal remain unqualified')
    return {'originalJobID': _FAILED_FAILED_JOB_ID, 'status': 'FAIL', 'groupPID': result['pid'],
            'historicalGroupAbsenceRecorded': True, 'currentProcessProbe': False,
            'forcedCleanupPreserved': True, 'newNativeOrTestCredit': 0}


def _failed_qualify_candidate(value, source, manifest_pin, provenance, source_totals, totals, root_owner):
    exact_keys(value, ('schema', 'status', 'computedOutcome', 'producerSource', 'manifest',
                       'provenanceSHA256', 'sourceRoot', 'sourceRootOwner', 'sourceCensus',
                       'sourceTotals', 'root', 'rootOwner', 'totals', 'hashedFiles', 'hashedBytes',
                       'copiedFiles', 'copiedBytes', 'destinationVerifiedBytes',
                       'requiresFinalMetadataResourceAndOriginalJobChecks', 'terminalReceiptQualified',
                       'policy'), 'closed provisional ordinary-copy candidate')
    require(value['schema'] == _FAILED_CANDIDATE_SCHEMA and value['status'] == _FAILED_CANDIDATE_STATUS and
            value['computedOutcome'] == _FAILED_PASS and value['producerSource'] == source and
            value['manifest'] == manifest_pin and
            value['provenanceSHA256'] == hashlib.sha256(canonical(provenance)).hexdigest() and
            value['sourceRoot'] == str(_FAILED_SOURCE) and value['sourceRootOwner'] == _FAILED_SOURCE_OWNER and
            value['sourceCensus'] == _FAILED_SOURCE_CENSUS and value['sourceTotals'] == source_totals and
            value['root'] == str(_FAILED_COPY) and value['rootOwner'] == _failed_copy_owner(root_owner) and
            value['totals'] == totals and value['hashedFiles'] == value['copiedFiles'] == _FAILED_EXPECTED_FILES and
            value['hashedBytes'] == value['copiedBytes'] == value['destinationVerifiedBytes'] ==
                source_totals['logicalFileBytes'] == totals['logicalFileBytes'] and
            value['requiresFinalMetadataResourceAndOriginalJobChecks'] is True and
            value['terminalReceiptQualified'] is False and value['policy'] == _failed_policy(),
            'candidate alone is provisional; exact source stream and whole verified ordinary copy')


def _failed_qualify_stdout(value, source, manifest_pin):
    exact_keys(value, ('schema', 'status', 'producerSource', 'manifest', 'candidate', 'outputMetadata',
                       'sourceRoot', 'sourceRootOwner', 'sourceCensus', 'sourceTotals',
                       'root', 'rootOwner', 'totals', 'allSourceMetadataNamesXattrsExact',
                       'allCacheMetadataNamesXattrsExact', 'allProvenanceBytesAndMetadataExact',
                       'allOutputBytesAndMetadataExact', 'postWriteResources', 'elapsedSeconds',
                       'limits', 'policy'), 'one closed qualified ordinary-copy stdout')
    candidate_pin = _failed_fixed_pin(value['candidate'], _FAILED_CANDIDATE, _FAILED_RECEIPT_CAP)
    require(value['schema'] == _FAILED_STDOUT_SCHEMA and value['status'] == _FAILED_PASS and
            value['producerSource'] == source and value['manifest'] == manifest_pin and
            value['sourceRoot'] == str(_FAILED_SOURCE) and value['sourceRootOwner'] == _FAILED_SOURCE_OWNER and
            value['sourceCensus'] == _FAILED_SOURCE_CENSUS and value['root'] == str(_FAILED_COPY) and
            value['rootOwner'] == _failed_copy_owner(value['rootOwner']) and
            value['allSourceMetadataNamesXattrsExact'] is True and
            value['allCacheMetadataNamesXattrsExact'] is True and
            value['allProvenanceBytesAndMetadataExact'] is True and
            value['allOutputBytesAndMetadataExact'] is True and value['policy'] == _failed_policy() and
            value['limits'] == _failed_limits() and
            type(value['elapsedSeconds']) in (int, float) and math.isfinite(value['elapsedSeconds']) and
            0 <= value['elapsedSeconds'] < _FAILED_WALL_SECONDS,
            'successful final stdout qualifies only the exact new ordinary lower')
    exact_keys(value['outputMetadata'], ('manifest', 'candidate'), 'both final control identities')
    _failed_exact_metadata(value['outputMetadata']['manifest'])
    _failed_exact_metadata(value['outputMetadata']['candidate'])
    _failed_require_source_totals(value['sourceTotals'])
    _failed_require_copy_totals(value['totals'], value['sourceTotals'])
    resources = value['postWriteResources']
    exact_keys(resources, ('rootFreeBytes', 'developmentFreeBytes', 'newOutputAllocatedBytes',
                           'newCopyAllocatedBytes', 'newCopyChargedBytes', 'copyParentReservationBytes',
                           'rootFloorBytes', 'developmentFloorBytes', 'rootNativeAdmissionBytes',
                           'developmentNativeAdmissionBytes', 'newOutputBudgetBytes', 'newCopyBudgetBytes'),
               'closed post-copy/write resources')
    require(all(integer(item) for item in resources.values()) and
            resources['rootFreeBytes'] >= resources['rootNativeAdmissionBytes'] == _FAILED_ROOT_NATIVE_ADMISSION and
            resources['developmentFreeBytes'] >= resources['developmentNativeAdmissionBytes'] ==
                _FAILED_DEV_NATIVE_ADMISSION and
            resources['rootFloorBytes'] == _FAILED_ROOT_FLOOR and resources['developmentFloorBytes'] == _FAILED_DEV_FLOOR and
            resources['newOutputAllocatedBytes'] <= resources['newOutputBudgetBytes'] == _FAILED_OUTPUT_BUDGET and
            resources['newCopyAllocatedBytes'] == value['totals']['allocatedBytes'] and
            resources['newCopyChargedBytes'] == value['totals']['chargedBytes'] and
            resources['copyParentReservationBytes'] == _FAILED_COPY_PARENT_RESERVE and
            resources['newCopyChargedBytes']+resources['copyParentReservationBytes'] <=
                resources['newCopyBudgetBytes'] == _FAILED_COPY_CAP,
            'exact final copy/evidence allocation and unchanged native admission floors')
    return candidate_pin


def _failed_limits():
    return {'wallSeconds': _FAILED_WALL_SECONDS, 'addressSpaceBytes': _FAILED_ADDRESS_SPACE_BYTES,
            'entryCapPerTree': _FAILED_ENTRY_CAP, 'declaredTrees': 2, 'descriptorCap': _FAILED_FD_CAP,
            'manifestBytes': _FAILED_MANIFEST_CAP, 'candidateAndAdmissionBytes': _FAILED_RECEIPT_CAP,
            'maximumFileBytes': 256*_FAILED_MIB, 'fileSizeRLimitBytes': 256*_FAILED_MIB,
            'maximumSourcePayloadBytes': _FAILED_EXPECTED_LOGICAL_ENTRY_BYTES,
            'maximumDestinationVerificationBytes': _FAILED_EXPECTED_LOGICAL_ENTRY_BYTES,
            'outputBudgetBytes': _FAILED_OUTPUT_BUDGET, 'ordinaryCopyBudgetBytes': _FAILED_COPY_CAP,
            'newDirectoryCapBytes': _FAILED_COPY_DIRECTORY_CAP, 'copyParentReserveBytes': _FAILED_COPY_PARENT_RESERVE}


def qualify_failed_lower(reader, native, receipt_pin, manifest_pin, source):
    """Join ten controls, original copy bytes and the recorded two-tree pair."""
    require(source == FAILED_LIBRARY_SOURCE,
            'exact source of the copied pure ordinary-copy data contract')
    require(native['failedNative10LowerControl'] == source and
            native['failedNative10LowerPins'] ==
                {'receipt': receipt_pin, 'manifest': manifest_pin},
            'same independently supplied ordinary-copy source and input pins')
    summary = native['failedNative10Lower']
    exact_keys(summary, ('schema', 'status', 'completedPair', 'failures', 'receipt',
                        'manifest', 'librarySource', 'candidate', 'root', 'rootOwner',
                        'totals', 'sourceRoot', 'sourceRootOwner', 'sourceCensus', 'sourceTotals',
                        'originalNative10Failure', 'admissionOriginalJobID',
                        'before', 'after', 'inputPinCount', 'cachePayloadBytesRead',
                        'wholeByteAdmissionReplayed', 'nativeAcceptance', 'cacheHitOrBuildFitClaim'),
               'closed complete recorded ordinary-copy reuse summary')
    candidate_pin = strict_pin(summary['candidate'], FAILED_CANDIDATE_PATH, 32768)
    inputs = native['failedNative10LowerInputs']
    exact_keys(inputs, _FAILED_ALL_ROLES, 'all ten original current-use copy inputs')
    expected = {'librarySource': pin_part(source), 'admission': receipt_pin,
                'manifest': manifest_pin, 'candidate': candidate_pin,
                **_FAILED_FAILURE_PINS}
    values = {}
    for role, wanted in expected.items():
        reader.guard()
        item = inputs[role]
        exact_keys(item, ('path', 'bytes', 'sha256', 'metadata'),
                   'closed original current-use control with all eleven metadata fields')
        require(pin_part(item) == wanted, 'fixed complete ordinary-copy input '+role)
        valid_metadata(item['metadata'])
        join_manifest(native, wanted)
        if role == 'librarySource':
            observed = reader.records[wanted['path']]
            require(observed['pin'] == wanted and observed['metadata'] == item['metadata'],
                    'already whole-read source joins the original full input metadata')
        else:
            maximum = 4*MIB if role == 'manifest' else 32768
            values[role], observed = reader.json(wanted, maximum)
            require(observed['metadata'] == item['metadata'],
                    'current retained bytes and all eleven fields join the original input '+role)
    provenance = {role: inputs[role] for role in _FAILED_PROVENANCE_ROLES}
    failure = _failed_failure_join(values)
    admission_job, lines = _failed_job(values['admission'], True)
    stdout = lines[0]
    require(_failed_qualify_stdout(stdout, source, manifest_pin) == candidate_pin,
            'successful original copy stdout binds the exact provisional candidate')
    manifest = values['manifest']
    _, _, root_owner = _failed_manifest_rows(manifest, source, provenance, reader)
    _failed_qualify_candidate(values['candidate'], source, manifest_pin, provenance,
                             manifest['sourceTotals'], manifest['totals'], root_owner)
    require(stdout['totals'] == manifest['totals'] and
            stdout['sourceTotals'] == manifest['sourceTotals'] and stdout['rootOwner'] == root_owner and
            stdout['outputMetadata']['manifest'] == inputs['manifest']['metadata'] and
            stdout['outputMetadata']['candidate'] == inputs['candidate']['metadata'],
            'both exact inventory totals, qualified destination owner and final output identities')
    require(summary['schema'] == _FAILED_REUSE_SCHEMA and
            summary['status'] == 'VERIFIED_COMPLETE_PAIR' and
            summary['completedPair'] is True and summary['failures'] == [] and
            summary['receipt'] == receipt_pin and summary['manifest'] == manifest_pin and
            summary['librarySource'] == source and summary['candidate'] == candidate_pin and
            summary['root'] == FAILED_LOWER and summary['rootOwner'] == root_owner and
            summary['totals'] == manifest['totals'] and
            summary['sourceRoot'] == str(_FAILED_SOURCE) and
            summary['sourceRootOwner'] == _FAILED_SOURCE_OWNER and
            summary['sourceCensus'] == _FAILED_SOURCE_CENSUS and
            summary['sourceTotals'] == manifest['sourceTotals'] and
            summary['originalNative10Failure'] == failure and
            summary['admissionOriginalJobID'] == admission_job['id'] and
            type(summary['inputPinCount']) is int and summary['inputPinCount'] == 10 and
            type(summary['cachePayloadBytesRead']) is int and summary['cachePayloadBytesRead'] == 0 and
            summary['wholeByteAdmissionReplayed'] is False and
            summary['nativeAcceptance'] is False and summary['cacheHitOrBuildFitClaim'] is False,
            'complete separately qualified ordinary copy with original failure preserved')
    for phase in ('before', 'after'):
        row = summary[phase]
        exact_keys(row, ('phase', 'entries', 'files', 'directories', 'controls',
                        'sourceEntries', 'sourceCensus', 'manifestSHA256', 'cachePayloadBytesRead',
                        'allSourceMetadataNamesXattrsExact',
                        'allMetadataNamesXattrsExact', 'allInputBytesAndMetadataExact',
                        'elapsedSeconds'), 'closed original complete two-tree metadata pass')
        require(row == native['failedNative10Lower'+phase.capitalize()+'Commands'] and
                row['phase'] == phase and
                all(type(row[key]) is int for key in
                    ('entries', 'files', 'directories', 'controls', 'sourceEntries', 'cachePayloadBytesRead')) and
                (row['entries'], row['files'], row['directories'], row['controls'],
                 row['sourceEntries'], row['cachePayloadBytesRead']) == (4749, 4492, 257, 10, 4749, 0) and
                row['sourceCensus'] == _FAILED_SOURCE_CENSUS and
                row['manifestSHA256'] == manifest_pin['sha256'] and
                row['allSourceMetadataNamesXattrsExact'] is True and
                row['allMetadataNamesXattrsExact'] is True and
                row['allInputBytesAndMetadataExact'] is True and
                finite(row['elapsedSeconds'], 0, 45) and row['elapsedSeconds'] < 45,
                'original bounded complete ordinary-copy metadata pass '+phase)
    return {'schema': 'pinkha-native11-recorded-failed-lower-qualification-v1',
            'receipt': receipt_pin, 'manifest': manifest_pin, 'candidate': candidate_pin,
            'librarySource': source, 'originalAdmissionJobID': admission_job['id'],
            'root': FAILED_LOWER, 'rootOwner': list(root_owner),
            'sourceRoot': str(_FAILED_SOURCE), 'sourceRootOwner': list(_FAILED_SOURCE_OWNER),
            'sourceCensus': dict(_FAILED_SOURCE_CENSUS),
            'originalNative10Failure': failure, 'tenCurrentControlArtifactsJoined': True,
            'originalWholeByteAdmissionAndCompleteMetadataPairJoined': True,
            'currentCacheMetadataOrPayloadReplayed': False,
            'failedNative10AcceptanceOrTestCredit': False,
            'cacheHitOrBuildFitClaim': False}


def recorded_source_roles(failed_lower):
    exact_keys(failed_lower, ('receipt', 'manifest', 'root', 'rootOwner'),
               'closed request binding from independently qualified ordinary copy')
    require(failed_lower['root'] == FAILED_LOWER, 'fixed independently qualified destination path')
    actual_owner = _failed_copy_owner(failed_lower['rootOwner'])
    return tuple((name, path, list(actual_owner) if path == FAILED_LOWER else list(expected), executable)
                 for name, path, expected, executable in ROLES)


def recorded_mounts(ready, command, failed_lower):
    roles = recorded_source_roles(failed_lower)
    true_flags = ('namespaceChangedBeforeMount', 'propagationMadePrivateRecursively',
        'canonicalModulePathPreserved', 'canonicalGoRootPathPreserved', 'sharedT2CacheReadOnly',
        'sourceRootMetadataUnchangedBeforeExec', 'upperReuseRequiresImmediatePriorPositiveGroupClosure',
        'originalSourceDescriptorsClosedBeforeExec', 'noChildBeforeSoleExec', 'noCleanupDeletionOrFallback',
        'parentMustPostReadbackRecountAndVerifyInputsAfterPositiveGroupClosure',
        'plainCopiesAreNewOriginsNotRestoredOverlayHandles', 'plainCopyContentAdmissionOwnedByParent',
        'failedCacheLowerIsReadOnlyNotMutableResume', 'failedCacheContentAdmissionOwnedByParent')
    false_flags = ('goBuildExecutionClaim', 'testExecutionClaim', 'nativeAcceptanceClaim',
        'generalFilesystemSandboxClaim', 'cacheHitOrBuildFitClaim', 'wholeSharedCacheContentClaim',
        'parentNamespaceUnchangedClaim', 'plainCopyContentHashesReexecutedByWrapper',
        'originalCopyXattrsAppliedByThisWrapper',
        'failedNative10AcceptanceClaim', 'failedCacheContentHashesReexecutedByWrapper')
    require(all(ready[key] is True for key in true_flags) and
            all(ready[key] is False for key in false_flags), 'recorded exact private-cache scope')
    require(ready['wrapperDeadlineSeconds'] == 10.0 and ready['receiptMaximumBytes'] == READY_CAP and
            finite(ready['wrapperElapsedSecondsBeforeReceipt'], 0, 10) and
            ready['wrapperElapsedSecondsBeforeReceipt'] < 10 and
            ready['privateUpperChargedToUnchangedBuildCapBytes'] == BUILD_CAP and
            ready['sharedCacheGrowthCapUnchangedBytes'] == SHARED_GROWTH_CAP and
            ready['lowerPrecedence'] == list(LOWER_PATHS) and
            ready['firstCommandUpperAndWorkEmpty'] is (command['index'] == 0) and
            ready['receiptReservation'] == {'maximumBytes': READY_CAP,
                'parentMustRecountAfterReadbackAndGroupClosure': True},
            'recorded unchanged wrapper/receipt/resource limits')
    sources = ready['verifiedReadOnlySources']
    exact_keys(sources, [row[0] for row in roles], 'all seven exact current source roles')
    for name, path, expected, executable in roles:
        source = sources[name]
        before, after, mount = source['before'], source['after'], source['mount']
        valid_metadata(before)
        valid_metadata(after)
        options = {'ro', 'nosuid', 'nodev', 'noatime'} | (set() if executable else {'noexec'})
        identity = [before[key] for key in ('device', 'inode', 'mode', 'uid', 'gid')]
        require(source['path'] == path and source['expectedIdentity'] == expected == identity and
                source['stReadonly'] is True and source['executable'] is executable and
                before == after and set(source['requiredOptions']) == options and
                mount['mountPoint'] == path and options.issubset(set(mount['options'])) and
                'rw' not in mount['options'] and (not executable or 'noexec' not in mount['options']) and
                mount['majorMinor'] == '%d:%d' % (os.major(before['device']), os.minor(before['device'])) and
                private_mount(mount), 'complete recorded source self-bind and metadata '+name)
    overlay = ready['verifiedCacheOverlay']
    mount, view = overlay['mount'], overlay['view']
    valid_metadata(view)
    options = 'lowerdir='+':'.join(LOWER_PATHS)+',upperdir='+str(BUILD/'cache-upper')+\
              ',workdir='+str(BUILD/'cache-work')+',index=off,metacopy=off,redirect_dir=nofollow'
    flags = {'rw', 'nosuid', 'nodev', 'noexec', 'noatime'}
    require(overlay['stReadonly'] is False and overlay['lowers'] == list(LOWER_PATHS) and
            overlay['upper'] == str(BUILD/'cache-upper') and overlay['work'] == str(BUILD/'cache-work') and
            overlay['requestedOptions'] == options and set(overlay['requiredMountOptions']) == flags and
            mount['mountPoint'] == str(BUILD/'cache-view') and mount['root'] == '/' and
            mount['fileSystemType'] == mount['mountSource'] == 'overlay' and
            flags.issubset(set(mount['options'])) and 'ro' not in mount['options'] and
            private_mount(mount) and stat.S_ISDIR(view['mode']) and view['uid'] == 0 and
            not (stat.S_IMODE(view['mode']) & 0o077) and
            mount['majorMinor'] == '%d:%d' % (os.major(view['device']), os.minor(view['device'])),
            'recorded exact private overlay without a current mount probe')
    super_options = {}
    for item in mount['superOptions']:
        require(type(item) is str, 'recorded mount option string')
        if '=' in item:
            key, value = item.split('=', 1)
            require(key not in super_options, 'unique recorded overlay option')
            super_options[key] = value
    require(super_options.get('lowerdir') == ':'.join(LOWER_PATHS) and
            super_options.get('upperdir') == str(BUILD/'cache-upper') and
            super_options.get('workdir') == str(BUILD/'cache-work') and
            all(key not in super_options or super_options[key] == value for key, value in
                [('index', 'off'), ('metacopy', 'off'), ('redirect_dir', 'nofollow')]),
            'recorded ordered lowers and no contradictory overlay policy')


def recorded_environment(native, request, ready, command):
    base = native['environment'] if command['kind'] == 'native' else native['overlayBuildEnvironment']
    require(type(base) is dict and all(type(k) is str and type(v) is str for k, v in base.items()),
            'original public environment strings')
    expected = dict(base)
    if command['kind'] == 'unit':
        selector = '^('+'|'.join(command['methods'])+')$'
        expected.update({
            'PINKHA_UNIT_EXEC_SHA256': UNIT_SHA, 'PINKHA_UNIT_BUILD_ROOT': str(BUILD),
            'PINKHA_UNIT_RECEIPT_ROOT': str(ROOT/'private/unit-executions'),
            'PINKHA_UNIT_OWNER_RECORD': str(ROOT/'commands'/command['label']/'started.json'),
            'PINKHA_UNIT_BUILD_CWD': command['cwd'], 'PINKHA_UNIT_GO': GO,
            'PINKHA_UNIT_PACKAGE_CWD': str(Path(command['cwd'])/command['package'].removeprefix('./')),
            'PINKHA_UNIT_TEST_SELECTOR': selector, 'PINKHA_UNIT_OFFLINE_RUNNER': OFFLINE})
    require(ready['requiredEnvironment'] == {key: expected[key] for key in public_environment_keys(command)} and
            expected['GOCACHE'] == str(BUILD/'cache-view') and expected['GOMODCACHE'] == MODULE and
            expected['GOROOT'] == GOROOT and expected['GOTMPDIR'] == str(BUILD/'temporary') and
            expected['TMPDIR'] == str(BUILD/'temporary') and
            expected['PINKHA_NATIVE_RUN_PYTHON'] == request['python']['path'] and
            expected['PINKHA_NATIVE_RUN_UNSHARE'] == request['unshare']['path'] and
            hex_value(request['environmentSHA256']) and
            ready['environmentBeforePostReceiptAdditionsSHA256'] == request['environmentSHA256'] and
            ready['postReceiptEnvironmentKeys'] == list(POST_ENV_KEYS),
            'original recorded environment join without reconstructing unretained private keys')


def qualify_unit(reader, native, command, request, ready, record, command_row, pins, tools):
    label = command['label']
    entry = native['temporaryUnitExecutions'][label]
    require(entry['GoManagesTemporaryExecutableLifetime'] is True and
            entry['retainedBinaryCopyCreated'] is False and entry['testResultCacheDisabled'] is True and
            entry['goVetNotAddedToOriginalAcceptanceScope'] is True,
            'original unit temporary lifetime and scope')
    path = str(ROOT/'private/unit-executions'/(label+'.json'))
    pin = pin_part(dict(entry['file'], path=path), path, 16384)
    join_manifest(native, pin)
    execution, _ = reader.json(pin, 16384)
    require(execution == entry['proof'] and
            execution['protocol'] == 'pinkha-go-temporary-unit-exec-private-cache-v2' and
            execution['phase'] == label and execution['shimSHA256'] == UNIT_SHA and
            execution['controllerOwnedGroup'] is True and
            execution['ownerJournalSHA256'] == pins['started']['sha256'] and
            type(execution['signalsSent']) is int and execution['signalsSent'] == 0 and
            execution['descriptorRetainedThroughOriginalNamespaceRunner'] is True,
            'original whole v2 execution proof and journal')
    owner = {key: execution['owner'][key] for key in ('pid', 'pgid', 'sid', 'startTicks')}
    require(owner == ready['selfOwner'] == record['readyOwner'] and
            owner['pid'] == command_row['pid'] and
            execution['self']['pid'] == execution['pid'] and integer(execution['pid'], 2) and
            execution['self']['pgid'] == execution['self']['sid'] == owner['pid'] and
            integer(execution['self']['startTicks'], owner['startTicks']) and
            type(execution['ancestorPIDs']) is list and 2 <= len(execution['ancestorPIDs']) <= 32 and
            all(integer(value, 2) for value in execution['ancestorPIDs']) and
            execution['ancestorPIDs'][0] == execution['pid'] and
            execution['ancestorPIDs'][-1] == owner['pid'],
            'recorded actual live owner ancestry; never re-probed')
    proof = execution['privateCacheOwnerAttestation']
    require(proof['schema'] == 'pinkha-current-cache-wrapped-go-unit-owner-v2' and
            proof['request'] == ready['request'] and
            proof['failedCacheLower'] == request['failedCacheLower'] and
            pin_part(proof['readyReceipt']) == pins['ready'] and
            proof['readyReceipt']['metadata'] == record['readyMetadata'] and
            proof['wrapperSource'] == ready['wrapperSource'] and proof['unitShim'] == tools['unitShim'] and
            proof['originalGoArgv'] == request['originalGoArgv'] and
            proof['actualStartedArgv'] == record['actualWrapperArgv'] and
            proof['ownerJournalSHA256'] == pins['started']['sha256'] and
            proof['wrapperOwnerBeforeExec'] == owner and
            pin_part(proof['liveGoExecutable']) == tools['driver'] and
            proof['liveGoExecutable']['metadata'] == ready['driver']['metadata'] and
            proof['liveGoExecutable']['sameLiveOwnerExecutable'] is True and
            proof['isolatedMountNamespace'] == ready['isolatedNamespace'] and
            proof['originalNetworkNamespace'] == ready['originalNetNamespace'] and
            proof['logicalCommandAndActualLiveOwnerJoined'] is True and
            type(proof['historicalProcessProbes']) is int and proof['historicalProcessProbes'] == 0 and
            proof['historicalV1EvidenceReinterpreted'] is False and
            record['unitV2OwnerAndNamespaceJoined'] is True,
            'exact original v2 live exe/owner/logical command/namespace attestation')
    binary = execution['originalExecutable']
    absolute(binary)
    require(Path(binary).is_relative_to(BUILD/'temporary') and Path(binary).name.endswith('.test') and
            integer(execution['executable']['bytes'], 1, 256*MIB) and
            hex_value(execution['executable']['sha256']) and
            integer(execution['executableDescriptor'], 3) and
            execution['workingDirectory'] ==
                str(Path(command['cwd'])/command['package'].removeprefix('./')) and
            type(execution['argv']) is list and execution['argv'][0] == binary,
            'original bounded Go-owned temporary executable proof; no file reread')
    args = execution['argv'][1:]
    require(all(type(arg) is str and not arg.startswith('--') for arg in args),
            'original Go single-dash unit arguments')
    selector = '^('+'|'.join(command['methods'])+')$'
    selections = {key: [arg for arg in args if arg.split('=', 1)[0] == key]
                  for key in ('-test.run', '-test.count', '-test.timeout')}
    require(selections['-test.run'] == ['-test.run='+selector] and
            selections['-test.count'] == ['-test.count=1'] and
            selections['-test.timeout'] in (['-test.timeout=9m0s'], ['-test.timeout=540s']) and
            not any(arg.split('=', 1)[0] in
                    ('-test.list', '-test.bench', '-test.fuzz', '-test.shuffle', '-test.skip') for arg in args),
            'exact original uncached unit selector')
    return execution, pin


def qualify_commands(reader, native, origin_pin, failed_lower, sources):
    roles = recorded_source_roles(failed_lower)
    commands, audits = native['commands'], native['privateCacheCommands']
    require(type(commands) is list and type(audits) is list and
            len(commands) == len(audits) == len(COMMANDS) == 16,
            'all sixteen actual wrapped command closures')
    tools = native['privateCacheTools']
    exact_keys(tools, ('driver', 'python', 'unshare', 'unitShim', 'wrapperSource'),
               'five exact original tool controls')
    for key, item in tools.items():
        require(item == pin_part(item), 'closed original tool pin '+key)
        join_manifest(native, item)
    require(tools['driver']['path'] == GO and tools['driver']['sha256'] == GO_SHA and
            native['goToolchain']['driver'] == {key: tools['driver'][key] for key in ('bytes', 'sha256')} and
            tools['unitShim'] == pin_part(sources['unit']) and
            tools['wrapperSource'] == pin_part(sources['wrapper']) and
            tools['python']['path'] == native['environment']['PINKHA_NATIVE_RUN_PYTHON'] and
            tools['unshare']['path'] == native['environment']['PINKHA_NATIVE_RUN_UNSHARE'],
            'original driver, admitted Python/unshare and exact new source pins')
    expected_labels = [row['label'] for row in COMMANDS]
    exact_keys(native['commandResourceObservations'], expected_labels, 'one resource record per actual command')
    namespace_labels = [row['label'] for row in COMMANDS if row['kind'] != 'build']
    exact_keys(native['nativeNamespaceProofs'], namespace_labels, 'fourteen current namespace records')
    exact_keys(native['temporaryUnitExecutions'], expected_labels[:7], 'only seven current v2 unit records')
    rows, original_owners, native_pids = [], set(), set()
    previous_pins, role_owners, parent_mnt, parent_net = None, None, None, None
    for command, record, command_row in zip(COMMANDS, audits, commands):
        reader.guard()
        index, label = command['index'], command['label']
        require(type(record['commandIndex']) is int and record['commandIndex'] == index and
                record['label'] == label and record['status'] == 'QUALIFIED_NORMAL_COMMAND_AND_CACHE_BOUNDARY',
                'exact current completed cache command index')
        name = '%02d-%s.json' % (index, label)
        paths = {'request': str(ROOT/'cache-requests'/name),
                 'ready': str(ROOT/'cache-receipts'/name),
                 'started': str(ROOT/'commands'/label/'started.json'),
                 'result': str(ROOT/'commands'/label/'result.json')}
        pins, objects, observed = {}, {}, {}
        for key in ('request', 'ready', 'started', 'result'):
            pin = strict_pin(record[key], paths[key], 65536)
            join_manifest(native, pin)
            objects[key], observed[key] = reader.json(pin, 65536)
            pins[key] = pin
        request, ready, started, result = (objects[key] for key in ('request', 'ready', 'started', 'result'))
        exact_keys(request, ('schema', 'commandIndex', 'label', 'originalGoArgv', 'cwd', 'cwdIdentity',
                             'environmentSHA256', 'driver', 'python', 'unshare', 'unitShim',
                             'wrapperSource', 'parentMountNamespace', 'ownedDirectoryIdentities',
                             'cacheOrigin', 'failedCacheLower', 'previous', 'receipt', 'reservation'),
                   'closed current request')
        wanted_argv = logical_argv(command, tools)
        wrapper_argv = [tools['python']['path'], '-I', '-B', str(WRAPPER), paths['request'], paths['ready']]
        require(request['schema'] == 'pinkha-native97-private-cache-request-v1' and
                type(request['commandIndex']) is int and request['commandIndex'] == index and
                request['label'] == label and request['cwd'] == command['cwd'] and
                request['originalGoArgv'] == wanted_argv == record['originalGoArgv'] and
                record['actualWrapperArgv'] == wrapper_argv and record['readyPath'] == paths['ready'] and
                request['cacheOrigin'] == origin_pin and request['failedCacheLower'] == failed_lower and
                all(request[key] == tools[key] for key in tools),
                'exact original logical and actual six-argument wrapper commands')
        require(result == command_row and normally_closed(result) and
                type(result['exitCode']) is int and result['argv'] == wrapper_argv and
                result['cwd'] == command['cwd'] and integer(result['pid'], 2) and
                result['pid'] == result['pgid'] and started['argv'] == wrapper_argv and
                started['cwd'] == command['cwd'] and started['pid'] == result['pid'],
                'whole original normal f9 result and started journal; no historical PID probe')
        require(type(request['cwdIdentity']) is list and len(request['cwdIdentity']) == 5 and
                all(integer(value) for value in request['cwdIdentity']) and
                request['receipt'] == {'path': paths['ready'],
                    'schema': 'pinkha-native97-private-cache-ready-v1', 'maximumBytes': READY_CAP,
                    'postEnvironmentKeys': list(POST_ENV_KEYS)}, 'original exact cwd and READY contract')
        reservation = request['reservation']
        exact_keys(reservation, ('requestBytes', 'receiptBytes', 'evidenceAllocatedBeforeRequestBytes',
                                'evidenceCapBytes', 'buildCapBytes', 'sharedCacheGrowthCapBytes',
                                'rootLiveFloorBytes', 'developmentLiveFloorBytes'), 'original exact reservation')
        require(all(type(value) is int for value in reservation.values()) and
                reservation['requestBytes'] == REQUEST_CAP and reservation['receiptBytes'] == READY_CAP and
                reservation['evidenceCapBytes'] == EVIDENCE_CAP and reservation['buildCapBytes'] == BUILD_CAP and
                reservation['sharedCacheGrowthCapBytes'] == SHARED_GROWTH_CAP and
                reservation['rootLiveFloorBytes'] == ROOT_FLOOR and
                reservation['developmentLiveFloorBytes'] == DEV_FLOOR and
                0 <= reservation['evidenceAllocatedBeforeRequestBytes'] <
                    EVIDENCE_CAP-REQUEST_CAP-READY_CAP-65536, 'original strict reserved output budget')
        owners = request['ownedDirectoryIdentities']
        wanted_dirs = [ROOT, BUILD, ROOT/'cache-requests', ROOT/'cache-receipts',
                       BUILD/'cache-view', BUILD/'cache-upper', BUILD/'cache-work',
                       BUILD/'temporary', BUILD/'binaries']
        exact_keys(owners, [str(path) for path in wanted_dirs], 'all nine exact owned output roles')
        identities = set()
        for value in owners.values():
            require(type(value) is list and len(value) == 5 and all(integer(v) for v in value) and
                    value[0] == 2064 and value[3] == 0 and stat.S_ISDIR(value[2]) and
                    not (stat.S_IMODE(value[2]) & 0o077), 'recorded private output directory')
            identities.add(tuple(value[:2]))
        require(len(identities) == 9 and
                not identities.intersection(tuple(row[2][:2]) for row in roles),
                'distinct original output and read-only source roles')
        namespace_record(request['parentMountNamespace'])
        if index == 0:
            role_owners, parent_mnt = owners, request['parentMountNamespace']
        require(owners == role_owners and request['parentMountNamespace'] == parent_mnt,
                'same exact output owners and parent namespace throughout the one sequence')
        require(ready['schema'] == 'pinkha-native97-private-cache-ready-v1' and
                ready['status'] == 'READY_PRIVATE_READONLY_CACHE_BEFORE_GO_EXEC_NOT_NATIVE_ACCEPTANCE' and
                ready['stage'] == 'verified-before-ready' and type(ready['commandIndex']) is int and
                ready['commandIndex'] == index and ready['label'] == label and
                ready['root'] == str(ROOT) and ready['buildRoot'] == str(BUILD) and
                ready['cwd'] == command['cwd'] and ready['cwdIdentity'] == request['cwdIdentity'] and
                ready['originalGoArgv'] == wanted_argv and
                ready['request'] == observed['request'] == record['readyRequest'] and
                ready['receiptPath'] == paths['ready'] and type(ready['execCountAtReceipt']) is int and
                ready['execCountAtReceipt'] == 0 and record['readyMetadata'] == observed['ready']['metadata'],
                'whole actual READY/request/retained metadata correspondence')
        owner_record(ready['selfOwner'])
        require(ready['selfOwner'] == record['readyOwner'] and ready['selfOwner']['pid'] == result['pid'],
                'same actual original f9 owner')
        owner_key = (ready['selfOwner']['pid'], ready['selfOwner']['startTicks'])
        require(owner_key not in original_owners, 'unique original command owner identity')
        original_owners.add(owner_key)
        for key in ('originalNamespace', 'isolatedNamespace', 'originalNetNamespace'):
            namespace_record(ready[key])
            require(record[key] == ready[key], 'parent retained the exact original namespace record')
        if index == 0:
            parent_net = ready['originalNetNamespace']
        require(ready['originalNamespace'] == parent_mnt and ready['originalNetNamespace'] == parent_net and
                ready['isolatedNamespace'] != parent_mnt and
                ready['ownedDirectoryIdentities'] == owners and
                ready['parentQualifiedCacheOriginReceipt'] == origin_pin and
                ready['parentQualifiedFailedCacheLower'] == failed_lower and
                ready['parentReservation'] == reservation,
                'original child-only isolation and independently qualified origin')
        recorded_environment(native, request, ready, command)
        for key in tools:
            require(pin_part(ready[key]) == tools[key], 'recorded exact tool '+key)
            valid_metadata(ready[key]['metadata'])
            closure = record['toolMetadataClosure'][key]
            exact_keys(closure, ('before', 'after', 'onlyPossibleMetadataDifference',
                                 'readerOrExecAttributionClaim'), 'closed original tool metadata closure')
            valid_metadata(closure['before'])
            valid_metadata(closure['after'])
            require(closure['before'] == ready[key]['metadata'] and
                    all(closure['before'][field] == closure['after'][field]
                        for field in METADATA_FIELDS if field != 'atimeNS') and
                    (key != 'driver' or closure['before'] == closure['after']) and
                    closure['onlyPossibleMetadataDifference'] == 'atimeNS' and
                    closure['readerOrExecAttributionClaim'] is False,
                    'original tool bytes/non-atime closure; RO Go retains all fields')
        require(record['readyWrapperSource'] == ready['wrapperSource'] and
                record['readyDriver'] == ready['driver'] and
                ready['offlineHelper']['path'] == OFFLINE and ready['offlineHelper']['sha256'] == OFFLINE_SHA,
                'unchanged exact wrapper, Go and original network helper')
        join_manifest(native, pin_part(ready['offlineHelper']))
        for key in ('actualParentNamespacesUnchanged', 'actualParentCacheViewUnmounted',
                    'allDeclaredReadOnlyRolesJoined', 'actualCompleteOwnedGroupNormallyAbsent'):
            require(record[key] is True, 'actual parent post-closure gate '+key)
        require(record['nativeAcceptanceFromReadyAlone'] is False, 'READY alone never qualifies native tests')
        recorded_mounts(ready, command, failed_lower)
        previous = ready['previousNormalClosedCommand']
        require(request['previous'] == previous_pins and
                previous['previousOwnedGroupProbed'] is False and previous['firstCommand'] is (index == 0),
                'original immediate-predecessor pin chain without historical probing')
        if index:
            require(previous['previousCommandIndex'] == index-1 and
                    previous['previousLabel'] == COMMANDS[index-1]['label'] and
                    previous['normalPositiveAbsenceFromQualifiedF9Result'] is True and
                    set(previous['inputs']) == {'request', 'ready', 'result'} and
                    all(pin_part(previous['inputs'][key]) == previous_pins[key]
                        for key in previous_pins), 'complete immediate prior normal closure')
        else:
            exact_keys(previous, ('firstCommand', 'previousOwnedGroupProbed'), 'first command has no predecessor')
        stdio = ready['standardDescriptors']
        require(stdio['stdin'] == 'DEVNULL' and
                stdio['stdoutAndStderr'] == str(ROOT/'commands'/label/'original.log') and
                stdio['additionalOriginalInputDescriptorsTransferred'] is False and
                integer(stdio['logDevice'], 1) and integer(stdio['logInode'], 1),
                'original closed standard descriptors; logs are not reread')
        phase = native['commandResourceObservations'][label]
        require(phase['normalClosureObserved'] is True and phase['ownedCommandsRecorded'] == 1 and
                phase['buildCapBytes'] == BUILD_CAP and
                phase['cacheGrowthCapBytesFromFreshBaseline'] == SHARED_GROWTH_CAP and
                phase['cacheHitAssumed'] is False and phase['activeCompilerTemporaryDeletion'] is False and
                integer(phase['buildPeakBytes'], 0, BUILD_CAP-1) and
                integer(phase['evidencePeakBytes'], 0, EVIDENCE_CAP-1) and
                integer(phase['sharedCacheGrowthPeakBytes'], 0, SHARED_GROWTH_CAP-1),
                'original per-command strict resource bounds and normal closure')
        unit_pin = None
        execution = None
        if command['kind'] == 'unit':
            execution, unit_pin = qualify_unit(reader, native, command, request, ready,
                                              record, command_row, pins, tools)
        elif 'unitV2OwnerAndNamespaceJoined' in record:
            raise RuntimeError('unit-v2 credit attached to a non-unit command')
        if command['kind'] != 'build':
            namespace_path = str(ROOT/'private/namespaces'/(label+'-namespace.json'))
            namespace_entry = native['nativeNamespaceProofs'][label]
            namespace_pin = pin_part(dict(namespace_entry['file'], path=namespace_path),
                                     namespace_path, 65536)
            if command['kind'] == 'unit':
                join_manifest(native, namespace_pin)
            namespace_proof, _ = reader.json(namespace_pin, 65536)
            require(namespace_proof == namespace_entry['proof'] and
                    namespace_proof['interfaces'] == ['lo'] and
                    type(namespace_proof['externalRoutes']) is int and namespace_proof['externalRoutes'] == 0 and
                    namespace_proof['parentNamespace'] == 'net:[%d]' % parent_net['inode'] and
                    namespace_proof['parentNamespace'] == native['environment']['PINKHA_CUTOVER_PARENT_NET_NAMESPACE'] and
                    namespace_proof['namespace'] != namespace_proof['parentNamespace'] and
                    integer(namespace_proof['pid'], 2) and namespace_proof['pid'] not in native_pids,
                    'original unique actual external-network isolation proof')
            if execution is not None:
                require(namespace_proof['pid'] == execution['pid'],
                        'same recorded unit process through original namespace exec')
            native_pids.add(namespace_proof['pid'])
        rows.append({
            'index': index, 'label': label, 'kind': command['kind'],
            'originalGoArgv': list(wanted_argv), 'actualWrapperArgv': list(wrapper_argv),
            'cwd': command['cwd'], 'pid': result['pid'],
            'ownerStartTicks': ready['selfOwner']['startTicks'],
            **pins, 'normalOriginalGroupClosure': True,
            'unitV2Joined': command['kind'] == 'unit', 'unitExecutionProof': unit_pin})
        previous_pins = {key: pins[key] for key in ('request', 'ready', 'result')}
    require(len(rows) == 16 and len(original_owners) == 16 and len(native_pids) == 14 and
            sum(row['unitV2Joined'] for row in rows) == 7, 'complete finite original command/owner closure')
    return rows


def qualify_native11(primary_pin, terminal_pin, original_job_pin, origin_pin,
                     failed_lower_receipt_pin, failed_lower_manifest_pin, expected_job, checkpoint):
    """Return original provisional native plus an explicitly qualified outcome.

    Pins are exact independently supplied {path, bytes, sha256}; expected_job is
    {id, timeoutSeconds:3160, dispatcherSource:{gitBlob,bytes,sha256},
     sourceControls:{main:{path,bytes,sha256,gitBlob},
                     originLibrary:{path,bytes,sha256,gitBlob},
                     failedLowerLibrary:{path,bytes,sha256,gitBlob}}}.
    All locators are fixed below PREP/ROOT. checkpoint must return None or raise.

    No controller/source is executed, no original PID is inspected, no namespace
    is entered and no original receipt is normalized or written.
    """
    sources = expected_sources(expected_job)
    primary_pin = strict_pin(primary_pin, PRIMARY_PATH, 16*MIB-1)
    terminal_pin = strict_pin(terminal_pin, TERMINAL_PATH, 65536)
    original_job_pin = strict_pin(original_job_pin, JOB_PATH, 262144)
    origin_pin = strict_pin(origin_pin, ORIGIN_PATH, 32768)
    failed_lower_receipt_pin = strict_pin(failed_lower_receipt_pin, FAILED_RECEIPT_PATH, 32768)
    failed_lower_manifest_pin = strict_pin(failed_lower_manifest_pin, FAILED_MANIFEST_PATH, 4*MIB)
    failed_lower = {'receipt': failed_lower_receipt_pin, 'manifest': failed_lower_manifest_pin}
    reader = _Reader(checkpoint)
    try:
        envelope, _ = reader.json(original_job_pin, 262144)
        stdout, original_job = qualify_job(envelope, expected_job, origin_pin, failed_lower, sources)
        native, _ = reader.json(primary_pin, 16*MIB-1)
        terminal, _ = reader.json(terminal_pin, 65536)
        gate = qualify_terminal(native, terminal, stdout, primary_pin, terminal_pin, sources)
        source_audit = qualify_source_and_policy(reader, native, sources)
        origin, _ = reader.json(origin_pin, 32768)
        origin_audit = qualify_origin(native, origin, origin_pin, sources['originLibrary'])
        failed_lower_audit = qualify_failed_lower(reader, native, failed_lower_receipt_pin,
                                                  failed_lower_manifest_pin, sources['failedLowerLibrary'])
        failed_lower_binding = dict(failed_lower, root=failed_lower_audit['root'],
                                    rootOwner=list(failed_lower_audit['rootOwner']))
        logical_commands = qualify_commands(reader, native, origin_pin, failed_lower_binding, sources)
        require(len(reader.records) == 104,
                'exact four top-level, six source, nine additional lower and eighty-five command artifacts')
        audit = reader.finish()
        qualified = {
            'schema': 'pinkha-native11-original-job-qualified-outcome-v1', 'status': PASS,
            'originalJob': original_job_pin, 'primary': primary_pin,
            'terminalCandidate': terminal_pin, 'originReceipt': origin_pin,
            'failedLowerReceipt': failed_lower_receipt_pin, 'failedLowerManifest': failed_lower_manifest_pin,
            'jobID': original_job['id'], 'originalJobStatus': original_job['status'],
            'originalJobExitCode': original_job['exitCode'],
            'originalJobOutputTruncated': False, 'terminalReceiptQualified': True,
            'primaryStatusPreserved': PRIMARY_STATUS,
            'nativeAcceptanceFromPrimaryOrTerminalAlone': False,
            'qualifiedByOriginalSuccessfulJobAndLastStdout': True,
            'evidenceBytesAfterFinalReceipts': gate['evidenceBytesAfterFinalReceipts'],
            'recordedOriginalCommandCount': 16, 'recordedUnitV2OwnerCount': 7,
            'historicalReceiptsReinterpreted': False,
            'currentProcessOrCacheAdmissionConferred': False}
        return {'native': native, 'qualifiedOutcome': qualified,
                'verifiedLogicalCommands': logical_commands,
                'originalJobQualification': original_job, 'qualifiedStdout': stdout,
                'terminalCandidate': terminal, 'originQualification': origin_audit,
                'failedLowerQualification': failed_lower_audit,
                'sourceControls': sources, 'observedSourceControls': source_audit,
                'readonlyAudit': audit}
    finally:
        reader.close()
