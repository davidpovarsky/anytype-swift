#!/usr/bin/env python3
"""Run the final23 Swift methods on canonical account/run and index wire types.

Eight index methods, fourteen new owner/run methods and one exact captured
NEW-native-frame interop method execute once. The old E8 controller is NOT_RUN,
and original E5/17 remains a separate acceptance. No Apple/native account runs.
This successor consumes the explicit Native11 private-cache producer through
its separately qualified original job/terminal outcome and untouched provisional
primary. Historical E-cache observations and retained events remain unchanged.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import signal
import stat
import sys
import time
import types

sys.dont_write_bytecode = True
MIB = 1024**2
HISTORICAL_CUSTODY_ROOT = Path('/mnt/development/projects/evidence/pinkha-e-historical-native-binary-full-custody-preparation-20261128-attempt2')
HISTORICAL_CUSTODY_HELPER = HISTORICAL_CUSTODY_ROOT/'historical_binary_custody.py'
HISTORICAL_CUSTODY_HELPER_SHA = '9c394d8e6dccc074c2bfbf9eff77e5276baf8cdcf8d5277f50db3fc9f7a769a0'
HISTORICAL_CUSTODY_RECEIPT = Path('/mnt/development/projects/evidence/pinkha-e-historical-native-binary-custody-20261128-attempt1/result.json')
HERE = Path('/mnt/development/projects/worktrees/anytype-cutover-final-20261127/Tools/TorahNativeOperations/legacy_cutover/account_run_binding_source_draft_20261127/runtime')
PACKAGE = HERE.parent
SUPPORT = PACKAGE.parent
DEPENDENCY_SUPPORT = SUPPORT/'fullspace_runtime_20261127'
WIRE = SUPPORT/'fullspace_wire_source_draft_20261127'
PARENT = Path('/mnt/development/projects/evidence/pinkha-e-final-engine-20261127')
RETAINED = Path('/mnt/development/projects/evidence/pinkha-e-engine-retained-root-relocation-20261127')
GENERATION = RETAINED/'successor-runs/native-account-run-wire-generation1'
INDEX_GENERATION = RETAINED/'successor-runs/fullspace-read-wire-generation1'
INDEX_GENERATION_SHA = 'a03b08d705b078b3591817778c951b4b3745334576473d8e59b6523c425241fa'
RUN_HANDWRITTEN_SHA = '42518ac5abf7f2fd53667abe95cc7a385c0ce1a78c3e9900dd3769dd5badda8e'
RUN_PRODUCT_SHA = '64d4ee40a748065175dd723f9b262dfab052795205c8c42ebb1357b097b04dff'
RUN_GENERATOR_SHA = '6e70ae57a868919a8899a60fff2d88bf8ba8653c1b330627515e05f82af0b0cc'
SWIFT_SCOPE_SHA = '11b275928afd0da6db173daaf6bfdcd7e19211545ead71410e95e8962466bbd5'
NATIVE_INVENTORY_SHA = '2fd27694a9ee9de00b5b93f466ecee3f1bfacb3d04b2345eb1a2179aa9551a96'
OLD_E8_SHA = '7dbc6dd7f035c2f48af4cc5b1bd6dc49c47a7a5ba396f9702c29005effb65f64'
HANDWRITTEN_SHA = 'bf3f012186d7f071b8c6a291df7f15a636a7f0e1f03696e3aaf2116032c463a0'
GENERATOR_SHA = '3fe745fa39020ef2d515727719e92cd04e76c34f56e5715361c040071e5bc667'
REUSE_SHA = '0243e62f553e4adad00b5e73870426244898b92290ec4c0e9642a3600effc416'
NATIVE_PREP = Path('/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1')
NATIVE_QUALIFIER_SHA = '4744b8f607794b414a10b6f77475fc8ac7b9dddd07ba197a5cc8cf9689c5bad2'
NATIVE_CONTINUATION = NATIVE_PREP/'qualify_native117_native11.py'
NATIVE_QUALIFIER_PIN = {'path': str(NATIVE_CONTINUATION), 'bytes': 199348,
    'sha256': NATIVE_QUALIFIER_SHA, 'gitBlob': 'e08629dae72da48b189d1572708ee03227af1587'}
NATIVE_ADAPTER = NATIVE_PREP/'native11_qualified_readonly.py'
NATIVE_ADAPTER_BYTES = 127122
NATIVE_ADAPTER_SHA = '644624d301cb6ccc1eebf96b402d563ffdfe9298b7e2ad5dad26b1c207574d08'
NATIVE_SUPPORT = NATIVE_PREP/'native11_cache_parent.py'
NATIVE_SUPPORT_SHA = 'f326f50f4b561b863d3345d2e1f7b23e47bdd6011278ef7671d38c518c2e86fe'
NATIVE_ORIGIN_LIBRARY_PIN = {'path': str(NATIVE_PREP/'plain_cache_origin_transition.py'), 'bytes': 58310,
    'sha256': 'd708b3bfadaf7e301805dc909aab93e13d8cae6025f7f69f46c9bf6a04d68294',
    'gitBlob': '02bf55dfaac52466c5e3585c984d7ec4353862a2'}
NATIVE_FAILED_LOWER_LIBRARY_PIN = {
    'path': str(NATIVE_PREP/'failed_native10_plain_lower.py'), 'bytes': 80106,
    'sha256': '03227fbc43d307ba13f99ce5aa5162373a5130a35dbdf579f33c2581c0bb8461',
    'gitBlob': 'b3d816109a8fa756146eab91c021591069416af6'}
# Incomplete source checkpoint: exact reviewed Native11 dispatcher not yet frozen.
# This value must be replaced by its complete independently pinned source tuple.
NATIVE_DISPATCHER_PIN = None
SEVENTH_NATIVE_SHA = '9d0be45f5088d76f7c959d38eb9b69e4e6318453e86eabf1d26fc973def7c41e'
SEVENTH_AUDIT_SHA = '7dabe2c823d4c5f07884ff84dc98b5cb86c6b22f239369d3867e24b22073309c'
PREVIOUS_SWIFT_QUALIFIER_SHA = 'a5cb6d2d7d0384251b960d9a8febb4284efcad3bf115fdd22f1c3aa21d3ca9a3'
FIFTH_NATIVE_SHA = 'b64e92a63c861ca671ad901b58dd6259062a9057611c5964d66558c53afe6d4d'
SIXTH_NATIVE_SHA = '39c5653c0594ca57c2621679e7e0d5fc6aa4924c56cb20d177fe88476fbe809f'
KV_PACKAGE = Path('/mnt/development/projects/evidence/pinkha-e-mock-dependency-20261127/empty-kv-prepared1')
KV_INSTALL_SHA = '16afc2ea7c3a3ac7cfb9240239b13019d116677f31fd7ae354097de55e07400a'
FOURTH_NATIVE_SHA = '1ffea46b38c217fbc4f8fc88e99bd293282202803ea69ec067c3ab0b5635da44'
THIRD_NATIVE_SHA = '01e84caa20da9a290041e0c3785dbea956ad6bcb3540d74b1d9318c1839b90a3'
CLIPBOARD_TEST = 'heart/core/block/editor/clipboard/pinkha_semantic_clipboard_test.go'
SECOND_NATIVE_SHA = '35b928428d3031dbd92d66cac74dd52fffc5263f7c2b3d6953d9a5cc55ccca2c'
FIXED_TEST = 'heart/pkg/lib/localstore/objectstore/spaceindex/pinkha_native_admission_test.go'
PRIOR_NATIVE_SHA = '5f07c99fb5954cf547cbd18d39a5a6c1d60b0e96df18fee450f689626694ca6e'
ORIGINAL_SWIFT_QUALIFIER_SHA = '36885c40be7ad300df3ac6979e386a4a79dd4e4f934320bb04f765c1989be4b6'
OWNED_SHA = 'f9de18c0fdc879ff916ba34e9afa0da9d6b91444eebfa1e5a8d6a50d3523ca56'
LIFECYCLE_SHA = '040ffa3fcf93094369e24928732aeba9eb10fdb673db76ab7540a887748aa27d'
ROOT_FLOOR, DEV_FLOOR = 2*1024**3, 512*MIB
BUILD_CAP, EVIDENCE_CAP = 384*MIB, 64*MIB
METHODS = {
    'PinkhaHeartNativeRunClientTests.testAtomicSelectionInstallsOnlyTheOriginalOwnedSpaceBinding',
    'PinkhaHeartNativeRunClientTests.testBoundWriteRetainsExactReceiptAfterRetirementOrCallerCancellation',
    'PinkhaHeartNativeRunClientTests.testCancelledBeforeHandoffMakesNoNativeActivationCall',
    'PinkhaHeartNativeRunClientTests.testCaptureFailureRetainsAcknowledgementCodeWithoutPrivateAccountInfo',
    'PinkhaHeartNativeRunClientTests.testDelayedRuntimePreflightCannotMintAReplacementActivationGeneration',
    'PinkhaHeartNativeRunClientTests.testFrozenFactoryRefusesAnotherStillCurrentSpaceLeaseBeforeDispatch',
    'PinkhaHeartNativeRunClientTests.testLateActivationReplyCannotInstallIntoAReplacementOwner',
    'PinkhaHeartNativeRunClientTests.testMalformedActivationCannotPublishAnAccountOrBinding',
    'PinkhaHeartNativeRunClientTests.testMalformedOrForeignBoundResponseRemainsUncertainAfterDispatch',
    'PinkhaHeartNativeRunClientTests.testOriginalAccountErrorNeverInstallsAnActivationBinding',
    'PinkhaHeartNativeRunClientTests.testOriginalCallerCancellationAfterActivationWithholdsTheBinding',
    'PinkhaHeartNativeRunClientTests.testOriginalUnboundSelectionCannotManufactureBoundFactories',
    'PinkhaHeartNativeRunClientTests.testOverlappingActivationRepliesCannotEstablishEitherBinding',
    'PinkhaHeartNativeRunClientTests.testRequestIdentityMatchesNativeFramingVector',
    'PinkhaHeartNativeRunInteropTests.testActualNativeFramesBindSwiftActivationAndExactCommittedRetry',
    'PinkhaHeartSpaceIndexClientTests.testCallerCancellationDuringReadWithholdsEntireSnapshot',
    'PinkhaHeartSpaceIndexClientTests.testCompleteAndIncompleteSnapshotsRemainDistinct',
    'PinkhaHeartSpaceIndexClientTests.testContradictoryUnknownAndForeignNativeRepliesFailClosed',
    'PinkhaHeartSpaceIndexClientTests.testInvalidScopeAndRuntimeRefuseBeforeDispatch',
    'PinkhaHeartSpaceIndexClientTests.testMalformedOversizedAndTransportRepliesNeverPublishSnapshot',
    'PinkhaHeartSpaceIndexClientTests.testNativeErrorRetainsOnlyKnownCodesAndNoPrivateDescription',
    'PinkhaHeartSpaceIndexClientTests.testRetirementDuringRuntimeOrReadWithholdsEntireSnapshot',
    'PinkhaHeartSpaceIndexClientTests.testStableCompleteGenerationRequiresOriginalCurrentLease',
}
_journal = 0
_lifecycle_deadline = None


def require(value, message):
    if not value:
        raise RuntimeError(message)


def source_checkpoint():
    require(_lifecycle_deadline is not None and time.monotonic() < _lifecycle_deadline,
            'same finite Swift controller/final-verification deadline')


def metadata(info):
    return {'device': info.st_dev, 'inode': info.st_ino, 'mode': info.st_mode,
            'uid': info.st_uid, 'gid': info.st_gid, 'nlink': info.st_nlink,
            'size': info.st_size, 'blocks': info.st_blocks, 'atimeNS': info.st_atime_ns,
            'mtimeNS': info.st_mtime_ns, 'ctimeNS': info.st_ctime_ns}


def read_noatime(path, maximum, expected=None):
    source_checkpoint()
    require(path.is_absolute() and path.resolve() == path and not path.is_symlink(),
            'physical bounded NOATIME input')
    descriptor = os.open(path, os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NOATIME)
    try:
        before = os.fstat(descriptor)
        require(stat.S_ISREG(before.st_mode) and 0 <= before.st_size <= maximum and
                metadata(before) == metadata(path.lstat()), 'bounded exact opened input')
        chunks, count = [], 0
        while count <= before.st_size:
            source_checkpoint()
            part = os.read(descriptor, min(65536, before.st_size+1-count))
            if not part:
                break
            count += len(part); chunks.append(part)
        raw = b''.join(chunks)
        require(count == before.st_size and
                metadata(os.fstat(descriptor)) == metadata(before) == metadata(path.lstat()),
                'whole bytes and all eleven fields unchanged during NOATIME read')
        value = {'bytes': count, 'sha256': hashlib.sha256(raw).hexdigest()}
        require(expected is None or value == expected, 'whole independently pinned input bytes')
        source_checkpoint()
        return raw
    finally:
        os.close(descriptor)


def row(path):
    require(path.is_absolute() and path.resolve() == path and not path.is_symlink(), 'exact physical input')
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode), 'regular qualification input')
    descriptor = os.open(path, os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NOATIME)
    try:
        with os.fdopen(descriptor, 'rb', closefd=False) as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        require(os.fstat(descriptor) == before == path.lstat(), 'input changed during noatime read')
    finally:
        os.close(descriptor)
    return {'bytes': before.st_size, 'sha256': digest}


def save(path, value):
    global _journal
    _journal += 1
    raw = (json.dumps(value, indent=2, sort_keys=True, allow_nan=False)+'\n').encode()
    require(len(raw) < 16*MIB, 'bounded Swift qualification receipt')
    temporary = path.with_name(path.name+'.owned-next-'+str(os.getpid())+'-'+str(_journal))
    with temporary.open('xb') as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())
    os.replace(temporary, path)
    descriptor = os.open(path.parent, os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def bounded_entries(folder, maximum, transient):
    source_checkpoint()
    require(folder.resolve() == folder and not folder.is_symlink(), 'physical bounded traversal root')
    root_info = folder.lstat()
    require(stat.S_ISDIR(root_info.st_mode), 'ordinary traversal root')
    count, pending = 1, [folder]
    yield folder, root_info
    while pending:
        source_checkpoint()
        directory = pending.pop()
        try:
            descriptor = os.open(directory, os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NOATIME)
        except FileNotFoundError:
            if transient and directory != folder:
                continue
            raise
        try:
            opened = os.fstat(descriptor)
            named = directory.lstat()
            require(stat.S_ISDIR(opened.st_mode) and
                    (opened.st_dev, opened.st_ino) == (named.st_dev, named.st_ino),
                    'same opened ordinary directory')
            with os.scandir(descriptor) as entries:
                for entry in entries:
                    source_checkpoint()
                    require(count < maximum, 'bounded discovery before retaining each entry')
                    count += 1
                    path = directory/entry.name
                    try:
                        info = entry.stat(follow_symlinks=False)
                    except FileNotFoundError:
                        if transient:
                            continue
                        raise
                    if stat.S_ISLNK(info.st_mode):
                        # Count the link inode itself without ever following the
                        # ordinary SwiftPM build/debug link into another tree.
                        require(transient, 'no source or evidence alias')
                    else:
                        require(stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode),
                                'no special traversal member')
                        if stat.S_ISDIR(info.st_mode):
                            pending.append(path)
                    yield path, info
            source_checkpoint()
            current = os.fstat(descriptor)
            require((current.st_dev, current.st_ino) == (opened.st_dev, opened.st_ino),
                    'same bounded directory descriptor after discovery')
        finally:
            os.close(descriptor)


def inventory(folder):
    require(folder.resolve() == folder and folder.is_dir(), 'physical source package')
    values = {}
    for path, info in bounded_entries(folder, 300, False):
        if stat.S_ISDIR(info.st_mode):
            continue
        source_checkpoint()
        values[path.relative_to(folder).as_posix()] = row(path)
        require(len(values) <= 300, 'bounded source package')
    return values


def allocated(folder, transient):
    total, count = 0, 0
    for path, info in bounded_entries(folder, 20000, transient):
        source_checkpoint()
        total += max(info.st_size, info.st_blocks*512); count += 1
        require(count <= 20000, 'bounded focused Swift output')
    return total


def main():
    global _lifecycle_deadline
    if sys.flags.optimize:
        raise RuntimeError('qualification guards must remain enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', required=True, type=Path)
    parser.add_argument('--generation-sha', required=True)
    parser.add_argument('--native-receipt', required=True, type=Path)
    parser.add_argument('--native-sha', required=True)
    parser.add_argument('--native-bytes', required=True, type=int)
    parser.add_argument('--native-terminal-bytes', required=True, type=int)
    parser.add_argument('--native-terminal-sha', required=True)
    parser.add_argument('--native-job-bytes', required=True, type=int)
    parser.add_argument('--native-job-sha', required=True)
    parser.add_argument('--native-job-id', required=True)
    parser.add_argument('--plain-cache-origin-bytes', required=True, type=int)
    parser.add_argument('--plain-cache-origin-sha', required=True)
    parser.add_argument('--failed-native10-lower-receipt-bytes', required=True, type=int)
    parser.add_argument('--failed-native10-lower-receipt-sha', required=True)
    parser.add_argument('--failed-native10-lower-manifest-bytes', required=True, type=int)
    parser.add_argument('--failed-native10-lower-manifest-sha', required=True)
    parser.add_argument('--historical-custody-sha', required=True)
    args = parser.parse_args()
    require(os.geteuid() == 0 and os.uname().nodename == 'torah-social', 'authorized Oracle host')
    require(args.root == PARENT/'swift-attempt4',
            'exclusive fixed Swift qualification output for the explicit new native cache origin')
    require(PARENT.resolve() == PARENT and PARENT.is_dir(), 'physical final engine evidence parent')
    require(args.native_receipt == PARENT/'runtime-attempt11/receipt.json',
            'exact independently qualified Native11 primary location')
    require(all(re.fullmatch('[0-9a-f]{64}', value) for value in
            [args.generation_sha, args.native_sha, args.native_terminal_sha,
             args.native_job_sha, args.plain_cache_origin_sha,
             args.failed_native10_lower_receipt_sha, args.failed_native10_lower_manifest_sha]),
            'caller-pinned completed qualification records')
    require(0 < args.native_bytes < 16*MIB and 0 < args.native_terminal_bytes <= 65536 and
            0 < args.native_job_bytes <= 262144 and 0 < args.plain_cache_origin_bytes <= 32768 and
            0 < args.failed_native10_lower_receipt_bytes <= 32768 and
            0 < args.failed_native10_lower_manifest_bytes <= 4*MIB and
            type(args.native_job_id) is str and 0 < len(args.native_job_id) <= 128,
            'all future actual job/terminal/origin byte pins are mandatory and bounded')
    os.umask(0o077)
    root = args.root
    build = Path('/mnt/development/projects/caches')/('pinkha-e-final-engine-'+root.name+'-20261127')
    package = root/'package'
    owned_root, owned_build, receipt_retained = False, False, False
    began = time.monotonic()
    _lifecycle_deadline = began+1200
    result = {'status': 'FAIL', 'protocol': 'pinkha-heart-final-engine-swift23-v1',
        'commands': [], 'errors': [], 'completionErrors': [], 'dependencyCompilerInvocations': 0,
        'originalSeventeenMethodsReplayed': False, 'nativeProcesses': 0, 'nativeAccountsOpened': 0,
        'appleAcceptance': False, 'declaredActualNativeFrameInterop': True,
        'oldEightMethodControllerRemainsNotRun': True,
        'scope': 'Eight index + fourteen account/run ownership + one actual NEW-native-frame interop method; coherent Native117 proof separately reused, including the positive empty-protocol witness',
        'resourcePolicy': {'rootAdmissionBytes': ROOT_FLOOR+128*MIB,
            'developmentAdmissionBytes': DEV_FLOOR+BUILD_CAP+EVIDENCE_CAP,
            'rootLiveFloorBytes': ROOT_FLOOR, 'developmentLiveFloorBytes': DEV_FLOOR,
            'ownedBuildCapBytes': BUILD_CAP, 'ownedEvidenceCapBytes': EVIDENCE_CAP,
            'swiftCommandSeconds': 900, 'controllerSeconds': 1200, 'finalVerificationSeconds': 90},
        'buildRoot': str(build), 'ownedOutputCreated': False, 'ownedBuildCreated': False}
    immutable = {}
    historical_custody = None
    native_readonly = None
    native_control_metadata = {}
    terminal_gate = None
    owned, reuse, admission, original_package, new_package = None, None, None, None, None

    def keep(path, digest=None):
        value = row(path)
        require(digest is None or value['sha256'] == digest, 'pinned input changed: '+str(path))
        require(immutable.setdefault(str(path), value) == value, 'input changed during admission')
        return value

    def json_input(path, digest):
        original = keep(path, digest)
        require(original['bytes'] <= 16*MIB, 'bounded JSON input')
        raw = read_noatime(path, 16*MIB, original)
        require(hashlib.sha256(raw).hexdigest() == digest, 'input changed while decoded')
        return json.loads(raw)

    def load(path, digest):
        original = keep(path, digest)
        raw = read_noatime(path, 16*MIB, original)
        specification = importlib.util.spec_from_file_location('fullspace_'+path.stem, path)
        module = importlib.util.module_from_spec(specification)
        exec(compile(raw, str(path), 'exec', dont_inherit=True), module.__dict__)
        return module

    def observe(final=False):
        free = {path: shutil.disk_usage(path).free for path in ['/', '/mnt/development']}
        result['minimumFreeBytes'] = {path: min(value, result.get('minimumFreeBytes', {}).get(path, value))
                                      for path, value in free.items()}
        if free['/'] < ROOT_FLOOR: return 'unchanged root emergency floor'
        if free['/mnt/development'] < DEV_FLOOR: return 'unchanged development emergency floor'
        if not final and time.monotonic()-began >= 1200: return 'bounded Swift23 controller deadline'
        if owned_root and (root/'abort').exists(): return 'owned Swift23 abort'
        build_bytes = allocated(build, True) if owned_build else 0
        evidence_bytes = allocated(root, False) if owned_root else 0
        result['sampledBuildPeakBytes'] = max(build_bytes, result.get('sampledBuildPeakBytes', 0))
        result['sampledEvidencePeakBytes'] = max(evidence_bytes, result.get('sampledEvidencePeakBytes', 0))
        if build_bytes >= BUILD_CAP: return 'owned Swift23 build allocation cap'
        if evidence_bytes >= EVIDENCE_CAP: return 'owned Swift23 evidence allocation cap'
        return None

    def terminal_resources(reserve=0):
        source_checkpoint()
        require(type(reserve) is int and 0 <= reserve < 17*MIB,
                'bounded explicit final-write reservation')
        reason = observe(final=True)
        require(reason is None, reason or 'unchanged final Swift resource guard')
        evidence = allocated(root, False)
        free = {path: shutil.disk_usage(path).free for path in ['/', '/mnt/development']}
        require(evidence+reserve < EVIDENCE_CAP and free['/'] >= ROOT_FLOOR and
                free['/mnt/development'] > DEV_FLOOR+reserve,
                'complete final-write allocation and unchanged live disk floors')
        source_checkpoint()
        return {'evidenceBytes': evidence, 'freeBytes': free}

    def terminal_reservation(raw_bytes):
        require(type(raw_bytes) is int and 0 <= raw_bytes < 16*MIB,
                'unchanged bounded primary receipt size')
        fs = os.statvfs(root)
        block = max(fs.f_bsize, fs.f_frsize, 4096)
        require(block <= 65536, 'bounded receipt allocation granularity')
        rounded = lambda size: ((size+block-1)//block)*block
        return rounded(raw_bytes)+2*rounded(65536)+65536

    def terminal_exclusive(path, raw):
        source_checkpoint()
        require(owned_root and path.parent == root and
                path.name in {'terminal-candidate.json', 'terminal-failure.json'} and
                type(raw) is bytes and 0 < len(raw) <= 65536,
                'one bounded exclusive owned terminal artifact')
        descriptor = os.open(path, os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC, 0o600)
        try:
            opened = os.fstat(descriptor)
            require(stat.S_ISREG(opened.st_mode) and opened.st_nlink == 1 and
                    stat.S_IMODE(opened.st_mode) == 0o600 and opened.st_uid == os.geteuid(),
                    'new private terminal regular file')
            offset = 0
            while offset < len(raw):
                source_checkpoint()
                written = os.write(descriptor, raw[offset:])
                require(written > 0, 'progress writing complete terminal bytes')
                offset += written
            os.fsync(descriptor)
            after = os.fstat(descriptor)
            named = path.lstat()
            require((after.st_dev, after.st_ino, after.st_mode) ==
                    (opened.st_dev, opened.st_ino, opened.st_mode) and
                    after.st_size == len(raw) and metadata(after) == metadata(named),
                    'same fully written terminal inode and pathname')
        finally:
            os.close(descriptor)
        directory = os.open(root, os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NOATIME)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
        pin = {'path': str(path), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
        require(read_noatime(path, 65536, {key: pin[key] for key in ('bytes', 'sha256')}) == raw,
                'whole exact terminal artifact readback')
        return pin

    def persist_terminal():
        require(owned_root and root.is_dir(), 'one established Swift3 evidence root')
        computed = result['status']
        result['computedOutcome'] = computed
        result['status'] = 'PROVISIONAL_SWIFT23_REQUIRES_EXACT_FINAL_RETENTION_GATE'
        result['terminalReceiptQualified'] = False
        result['requiresQualifiedControllerStdoutAndTerminal'] = True
        terminal_resources()
        raw = (json.dumps(result, indent=2, sort_keys=True, allow_nan=False)+'\n').encode()
        reserve = terminal_reservation(len(raw))
        # This includes the complete simultaneous old-primary/new-staging
        # allocation plus two bounded terminal records and directory growth.
        # No mutable observations are added to the primary after this encoding.
        source_checkpoint()
        before = allocated(root, False)
        free = {path: shutil.disk_usage(path).free for path in ['/', '/mnt/development']}
        require(before+reserve < EVIDENCE_CAP and free['/'] >= ROOT_FLOOR and
                free['/mnt/development'] > DEV_FLOOR+reserve,
                'actual encoded primary plus terminal/failure reserve within original caps')
        save(root/'receipt.json', result)
        primary = {'path': str(root/'receipt.json'), 'bytes': len(raw),
                   'sha256': hashlib.sha256(raw).hexdigest()}
        require(read_noatime(root/'receipt.json', 16*MIB,
                            {key: primary[key] for key in ('bytes', 'sha256')}) == raw,
                'whole exact provisional primary readback')
        after_primary = terminal_resources(terminal_reservation(0))
        terminal_value = {'schema': 'pinkha-swift23-retention-terminal-candidate-v1',
            'status': 'TERMINAL_CANDIDATE_REQUIRES_SUCCESSFUL_CONTROLLER_STDOUT',
            'computedOutcome': computed, 'primary': primary,
            'terminalReceiptQualified': False, 'requiresQualifiedControllerStdout': True,
            'evidenceBytesAfterPrimary': after_primary['evidenceBytes'],
            'allOwnedGroupsPositivelyAbsent': result['allOwnedGroupsPositivelyAbsent'],
            'controller': result['immutableInputManifest'].get(str(Path(__file__))),
            'native11Qualification': result.get('native11ReadonlyQualification')}
        terminal_raw = (json.dumps(terminal_value, sort_keys=True, separators=(',', ':'),
                                   allow_nan=False)+'\n').encode()
        terminal = terminal_exclusive(root/'terminal-candidate.json', terminal_raw)
        after = terminal_resources()
        source_checkpoint()
        return {'status': computed, 'primary': primary, 'terminalCandidate': terminal,
                'terminalReceiptQualified': True,
                'evidenceBytesAfterFinalReceipts': after['evidenceBytes'],
                'freeBytesAfterFinalReceipts': after['freeBytes'],
                'encodedPrimaryAndTerminalReservationBytes': reserve,
                'swiftAcceptanceFromPrimaryOrTerminalAlone': False}

    def retain_terminal_failure(error):
        source_checkpoint()
        value = {'schema': 'pinkha-swift23-retention-failure-v1', 'status': 'FAIL',
                 'terminalReceiptQualified': False,
                 'primary': {'path': str(root/'receipt.json'), 'qualified': False},
                 'error': {'type': type(error).__name__, 'message': str(error)[:4096]}}
        raw = (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()
        terminal_resources(terminal_reservation(len(raw)))
        pin = terminal_exclusive(root/'terminal-failure.json', raw)
        terminal_resources()
        return pin

    def copy_file(origin, destination, expected):
        require(keep(origin) == expected, 'exact accepted source input')
        destination.parent.mkdir(parents=True, exist_ok=True)
        descriptor = os.open(origin, os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NOATIME)
        try:
            with os.fdopen(descriptor, 'rb', closefd=False) as incoming, destination.open('xb') as outgoing:
                shutil.copyfileobj(incoming, outgoing)
        finally:
            os.close(descriptor)
        require(row(destination) == expected, 'exact source copy')

    try:
        keep(Path(__file__))
        owned = load(SUPPORT/'owned_swift_commands.py', OWNED_SHA)
        owned.install_interrupt_handlers()
        require(build.parent.resolve() == build.parent and build.parent.is_dir(), 'physical owned compiler parent')
        require(not os.path.lexists(root) and not os.path.lexists(build), 'preserve every existing output')
        result['initialOutputAdmission'] = {path: shutil.disk_usage(path).free for path in ['/', '/mnt/development']}
        require(result['initialOutputAdmission']['/'] > result['resourcePolicy']['rootAdmissionBytes'] and
                result['initialOutputAdmission']['/mnt/development'] > result['resourcePolicy']['developmentAdmissionBytes'],
                'unchanged Swift23 allocation unavailable before output creation')
        # The helper is fully imported and its interrupt handlers are active before
        # the first mutation. A pending interruption is delivered inside this try
        # only after exclusive ownership and directory durability are recorded.
        previous_mask = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGTERM, signal.SIGINT})
        try:
            root.mkdir(mode=0o700, exist_ok=False)
            owned_root = True
            result['ownedOutputCreated'] = True
            with (root/'receipt.json').open('xb') as stream:
                stream.write(b'{}\n'); stream.flush(); os.fsync(stream.fileno())
            for directory in (root, root.parent):
                descriptor = os.open(directory, os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
                try:
                    os.fsync(descriptor)
                finally:
                    os.close(descriptor)
            build.mkdir(mode=0o700, exist_ok=False)
            owned_build = True
            result['ownedBuildCreated'] = True
            (build/'temporary').mkdir(mode=0o700)
            package.mkdir(mode=0o700)
            for directory in (build/'temporary', build, build.parent, package, root):
                descriptor = os.open(directory, os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
                try:
                    os.fsync(descriptor)
                finally:
                    os.close(descriptor)
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous_mask)
        life = json_input(RETAINED/'swift-lifecycle-controls1/result.json', LIFECYCLE_SHA)
        require(life['status'] == 'PASS_FIVE_ACTUAL_OWNED_PROCESS_LIFECYCLE_CONTROLS' and
                life['helperSHA256'] == OWNED_SHA and life['allOwnedGroupsPositivelyAbsent'] is True,
                'qualified original command ownership')
        reuse = load(DEPENDENCY_SUPPORT/'reuse_e5_swift_products.py', REUSE_SHA)
        keep(HERE/'predecessors/qualify_fullspace_swift_retained.py', OLD_E8_SHA)
        scope_manifest = json_input(PACKAGE/'qualification/final-swift23-inputs.json', SWIFT_SCOPE_SHA)
        require(scope_manifest['expectedMethods'] == 23 and scope_manifest['expectedSkippedMethods'] == 0 and
                {class_name+'.'+method for class_name, values in scope_manifest['scopeMethods'].items() for method in values} == METHODS,
                'exact final23 independently named Swift methods')
        def producer_guard():
            reason = observe()
            require(reason is None, reason or 'current producer admission resource guard')
        admission = reuse.qualify(producer_guard)
        save(root/'retained-e5-dependency-admission.json', admission)
        result['retainedProducerAdmission'] = row(root/'retained-e5-dependency-admission.json')
        result['currentC3CryptoProducerSHA256'] = admission['currentC3CryptoAdmission']['producer']['sha256']
        result['originalSeventeenMethodsClaimedAgainstNewC3Objects'] = False
        original_package = admission['packageFiles']
        require(inventory(reuse.E5/'package') == original_package, 'complete actual E5 package remains exact')
        index_generation = json_input(INDEX_GENERATION/'receipt.json', INDEX_GENERATION_SHA)
        index_handwritten = json_input(WIRE/'handwritten-inputs.json', HANDWRITTEN_SHA)
        require(index_generation['status'] == 'CANONICAL_FULLSPACE_WIRE_GENERATED_NOT_RUNTIME_ACCEPTANCE' and
                index_generation['handwrittenManifestSHA256'] == HANDWRITTEN_SHA and
                index_generation['allRecordedInputsUnchanged'] is True and index_generation['allOwnedGroupsPositivelyAbsent'] is True and
                index_generation['completionErrors'] == [] and 'error' not in index_generation and len(index_generation['commands']) == 10,
                'actual exact original index wire generation')
        require(index_generation['immutableInputManifest'][str(WIRE/'generate_fullspace_wire.py')]['sha256'] == GENERATOR_SHA,
                'reviewed original index generator')
        generation = json_input(GENERATION/'receipt.json', args.generation_sha)
        run_handwritten = json_input(PACKAGE/'handwritten-inputs.json', RUN_HANDWRITTEN_SHA)
        run_product = json_input(PACKAGE/'account-run-source.draft8.json', RUN_PRODUCT_SHA)
        require(generation['status'] == 'CANONICAL_NATIVE_RUN_WIRE_GENERATED_NOT_RUNTIME_ACCEPTANCE' and
                generation['handwrittenManifestSHA256'] == RUN_HANDWRITTEN_SHA and
                generation['allRecordedInputsUnchanged'] is True and generation['entire4933InputSourceUnchanged'] is True and
                generation['allOwnedGroupsPositivelyAbsent'] is True and generation['completionErrors'] == [] and
                len(generation['commands']) == 10 and
                all(command['exitCode'] == 0 and command['processGroupAbsent'] and not command['forcedCleanup'] and not command['cleanupErrors'] for command in generation['commands']),
                'actual coherent account/run canonical generation')
        keep(HERE/'generate_native_account_run_wire.py', RUN_GENERATOR_SHA)
        require(generation['immutableInputManifest'][str(HERE/'generate_native_account_run_wire.py')]['sha256'] == RUN_GENERATOR_SHA,
                'exact reviewed account/run generator')
        require(len(run_product['files']) == len(run_handwritten['files']) == 32,
                'exact frozen account/run product and generator input sets')
        for relative, entry in run_product['files'].items():
            expected_input = {key: entry[key] for key in ['bytes', 'sha256']}
            require(run_handwritten['files']['overlay/'+relative] == expected_input and
                    generation['immutableInputManifest'][str(PACKAGE/'overlay'/relative)] == expected_input and
                    keep(PACKAGE/'overlay'/relative) == expected_input, 'every canonical-generation handwritten input')
        native = json_input(args.native_receipt, args.native_sha)
        primary_pin = {'path': str(args.native_receipt), 'bytes': args.native_bytes, 'sha256': args.native_sha}
        terminal_pin = {'path': str(args.native_receipt.parent/'terminal-candidate.json'),
                        'bytes': args.native_terminal_bytes, 'sha256': args.native_terminal_sha}
        original_job_pin = {'path': str(NATIVE_PREP/'native11-original-job.json'),
                            'bytes': args.native_job_bytes, 'sha256': args.native_job_sha}
        origin_pin = {'path': str(NATIVE_PREP/'cache-origin-admission.json'),
                      'bytes': args.plain_cache_origin_bytes, 'sha256': args.plain_cache_origin_sha}
        failed_lower_receipt_pin = {
            'path': str(NATIVE_PREP/'failed-native10-plain-lower-admission.json'),
            'bytes': args.failed_native10_lower_receipt_bytes,
            'sha256': args.failed_native10_lower_receipt_sha}
        failed_lower_manifest_pin = {
            'path': str(NATIVE_PREP/'failed-native10-plain-lower-manifest.json'),
            'bytes': args.failed_native10_lower_manifest_bytes,
            'sha256': args.failed_native10_lower_manifest_sha}
        expected_job = {'id': args.native_job_id, 'timeoutSeconds': 3160,
                        'dispatcherSource': dict(NATIVE_DISPATCHER_PIN),
                        'sourceControls': {'main': dict(NATIVE_QUALIFIER_PIN),
                                           'originLibrary': dict(NATIVE_ORIGIN_LIBRARY_PIN),
                                           'failedLowerLibrary': dict(NATIVE_FAILED_LOWER_LIBRARY_PIN)}}
        require(keep(args.native_receipt, args.native_sha) ==
                {'bytes': args.native_bytes, 'sha256': args.native_sha},
                'independently supplied actual primary size and digest')
        native_adapter = load(NATIVE_ADAPTER, NATIVE_ADAPTER_SHA)
        require(keep(NATIVE_ADAPTER) == {'bytes': NATIVE_ADAPTER_BYTES, 'sha256': NATIVE_ADAPTER_SHA},
                'whole reviewed readonly Native11 adapter')
        native_readonly = native_adapter.qualify_native11(
            primary_pin, terminal_pin, original_job_pin, origin_pin,
            failed_lower_receipt_pin, failed_lower_manifest_pin, expected_job, source_checkpoint)
        require(native_readonly['native'] == native and
                native['status'] == 'PROVISIONAL_NATIVE117_REQUIRES_EXACT_FINAL_RETENTION_GATE',
                'original provisional Native11 body is retained without status rewriting')
        qualified_native = native_readonly['qualifiedOutcome']
        require(qualified_native['schema'] == 'pinkha-native11-original-job-qualified-outcome-v1' and
                qualified_native['originalJob'] == original_job_pin and
                qualified_native['primary'] == primary_pin and
                qualified_native['terminalCandidate'] == terminal_pin and
                qualified_native['originReceipt'] == origin_pin and
                qualified_native['failedLowerReceipt'] == failed_lower_receipt_pin and
                qualified_native['failedLowerManifest'] == failed_lower_manifest_pin and
                qualified_native['jobID'] == args.native_job_id and
                qualified_native['terminalReceiptQualified'] is True and
                qualified_native['qualifiedByOriginalSuccessfulJobAndLastStdout'] is True and
                qualified_native['nativeAcceptanceFromPrimaryOrTerminalAlone'] is False,
                'original successful job and final qualified stdout are mandatory')
        failed_lower_qualification = native_readonly['failedLowerQualification']
        require(failed_lower_qualification['schema'] ==
                    'pinkha-native11-recorded-failed-lower-qualification-v1' and
                failed_lower_qualification['receipt'] == failed_lower_receipt_pin and
                failed_lower_qualification['manifest'] == failed_lower_manifest_pin and
                failed_lower_qualification['librarySource'] == NATIVE_FAILED_LOWER_LIBRARY_PIN and
                failed_lower_qualification['root'] ==
                    '/var/lib/pinkha-e-failed-native10-plain-copy-20261129-attempt1' and
                failed_lower_qualification['rootOwner'] == native['failedNative10Lower']['rootOwner'] and
                failed_lower_qualification['sourceRoot'] ==
                    '/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt10-20261127/cache-upper' and
                failed_lower_qualification['sourceRootOwner'] == [2064, 185102, 16832, 0, 0] and
                failed_lower_qualification['sourceCensus'] == {
                    'bytes': 1425074,
                    'sha256': 'cca349f6349dafa6be46b23eb0d66262976ece94177ae0aeb3ae9119954c6e2a'} and
                failed_lower_qualification['tenCurrentControlArtifactsJoined'] is True and
                failed_lower_qualification['originalWholeByteAdmissionAndCompleteMetadataPairJoined'] is True and
                failed_lower_qualification['currentCacheMetadataOrPayloadReplayed'] is False and
                failed_lower_qualification['failedNative10AcceptanceOrTestCredit'] is False and
                failed_lower_qualification['cacheHitOrBuildFitClaim'] is False,
                'separate ordinary-copy admission, exact original failure and both-tree metadata pair')
        audit = native_readonly['readonlyAudit']
        require(audit['artifactCount'] == len(audit['controlPins']) == 104 and
                audit['allWholeHashesAndElevenFieldMetadataExact'] is True and
                audit['writes'] == audit['children'] == audit['processProbes'] == audit['cachePayloadBytesRead'] == 0,
                'complete bounded read-only control audit')
        for control in audit['controlPins']:
            path = Path(control['path'])
            require(keep(path, control['sha256']) ==
                    {'bytes': control['bytes'], 'sha256': control['sha256']} and
                    metadata(path.lstat()) == control['metadata'] and
                    str(path) not in native_control_metadata,
                    'every original adapter control remains byte- and metadata-exact')
            native_control_metadata[str(path)] = dict(control['metadata'])
        verified_commands = native_readonly['verifiedLogicalCommands']
        save(root/'native11-qualified-outcome.json',
             {key: value for key, value in native_readonly.items() if key != 'native'})
        result['native11ReadonlyQualification'] = row(root/'native11-qualified-outcome.json')
        result['native11OriginalPrimaryStatus'] = native['status']
        result['native11QualifiedOutcome'] = qualified_native
        require(args.native_receipt == PARENT/'runtime-attempt11/receipt.json' and
                qualified_native['status'] == 'PASS_ACTUAL_NATIVE117_POSITIVE_EMPTY_KV_FULLSPACE_ACCOUNT_RUN_CLIPBOARD_NOT_SWIFT_OR_APPLE' and
                native['actualTopLevelMethods'] == 56 and native['actualSubcases'] == 61 and
                native['sourceFileCount'] == 4952 and native['qualificationInventorySHA256'] == NATIVE_INVENTORY_SHA and
                native['completeNativeSourceUnchanged'] is True and native['completeClipboardProducerSourceUnchanged'] is True and
                native['completeEffectiveOverlaySourceUnchanged'] is True and native['allRecordedInputsUnchanged'] is True and
                native['allOwnedGroupsPositivelyAbsent'] is True and native['errors'] == native['completionErrors'] == [] and
                native['actualFreshAccountRoots'] == 4 and native['actualFreshQualifiedAccountCopies'] == 2 and
                native['retainedAccountOpens'] == 0 and native['completeAdmittedPublicModuleUnchanged'] is True,
                'separate actual Native117 qualification, including all seven fresh native obligations')
        def historical_custody_guard():
            reason = observe()
            require(reason is None, reason or 'unchanged Swift custody resource guard')
        custody_module = load(HISTORICAL_CUSTODY_HELPER, HISTORICAL_CUSTODY_HELPER_SHA)
        historical_custody = custody_module.HistoricalBinaryCustody(
            HISTORICAL_CUSTODY_RECEIPT, args.historical_custody_sha, historical_custody_guard)
        require(native['historicalBinaryCustody'] == historical_custody.summary() and
                native['historicalBinaryStorageIsExplicitCustody'] is True and
                native['historicalBinaryCustodyInputsUnchanged'] is True,
                'independent full historical-byte custody joins the exact actual Native producer')
        result['historicalBinaryCustody'] = historical_custody.summary()
        native_controller = NATIVE_CONTINUATION
        native_proof = load(native_controller, NATIVE_QUALIFIER_SHA)
        require(keep(native_controller) ==
                {key: NATIVE_QUALIFIER_PIN[key] for key in ('bytes', 'sha256')} and
                native_proof._cache_support is None,
                'whole current Native11 producer loaded without invoking main or a cache owner')
        native_support = load(NATIVE_SUPPORT, NATIVE_SUPPORT_SHA)
        require(keep(NATIVE_SUPPORT) == {'bytes': 57213, 'sha256': NATIVE_SUPPORT_SHA},
                'whole pinned bounded source-census support')
        native_support.configure_checkpoint(source_checkpoint)
        native_proof._cache_support = native_support
        require(native['immutableInputManifest'][str(native_controller)]['sha256'] == NATIVE_QUALIFIER_SHA,
                'exact source-reviewed Native117 producer')
        require(native['buildCacheOrigin'] == native_proof.CACHE_ORIGIN and
                native['buildCacheOwnerUnchanged'] is True and
                native['buildCacheOrigin']['physicalOwner'] == list(native_proof.CACHE_IDENTITY) and
                native['environment']['GOCACHE'] == str(native_proof.CACHE_VIEW) and
                native['goToolchain']['actualEnvironment']['GOCACHE'] == str(native_proof.HISTORICAL_CACHE),
                'actual native run uses the explicit new cache origin and preserves the separate historical metadata')
        result['nativeBuildCacheOrigin'] = native['buildCacheOrigin']
        predecessor_controller = KV_PACKAGE/'qualify_final_engine_native_empty_kv.py'
        predecessor_identity = keep(predecessor_controller,
            '7eb4f4a5c55ac62cee7dc1e17d9e5065c6d688d13cbdf33a5dca747b8db413a9')
        require(predecessor_identity['bytes'] == 148126 and
                native['immutableInputManifest'][str(predecessor_controller)] == predecessor_identity and
                native['ownedSetupPredecessor'] == {'path': str(predecessor_controller), 'identity': predecessor_identity,
                    'originalInstalledNineFilePacketUnmodified': True, 'ownedSetupLifecycleUnchanged': True} and
                native['ownedOutputCreated'] is True and native['ownedBuildCreated'] is True,
                'additive correction preserves the original installed controller and owned setup lifecycle')
        installed = json_input(KV_PACKAGE/'source-install/receipt.json', KV_INSTALL_SHA)
        require(installed['status'] == 'EXACT_NATIVE117_EMPTY_KV_OVERLAY_PACKET_INSTALLED_NOT_COMPILED_OR_RUN' and
                installed['errors'] == installed['completionErrors'] == [] and len(installed['files']) == 9,
                'exact actual nine-source installation remains a source-only prerequisite')
        for path, expected in installed['files'].items():
            physical_input = Path(path)
            require(physical_input.is_relative_to(KV_PACKAGE) and
                    keep(physical_input) == {key: expected[key] for key in ['bytes', 'sha256']} and
                    stat.S_IMODE(physical_input.lstat().st_mode) == expected['mode'],
                    'every installed native source/control remains exact')
        command_labels = ['unit-application',
            'unit-clipboard', 'unit-core', 'unit-indexer', 'unit-service', 'unit-spaceindex', 'unit-spaceloader',
            'compile-core-acceptance', 'compile-service-acceptance', 'fullspace-prepare', 'fullspace-cold',
            'fullspace-read-wire', 'fullspace-failed-index-wire', 'native-run-prepare', 'native-run-cold',
            'native-run-byte-copy']
        require(len(native['commands']) == len(command_labels) == len(verified_commands) == 16 and
                native_proof.normal_commands(native['commands']),
                'sixteen actual normally completed commands; two retained units and metadata stay separately bound without historical probes')
        for index, label in enumerate(command_labels):
            logical, original = verified_commands[index], native['commands'][index]
            kind = 'unit' if index < 7 else ('build' if index < 9 else 'native')
            require(logical['index'] == index and logical['label'] == label and logical['kind'] == kind and
                    logical['actualWrapperArgv'] == original['argv'] and
                    logical['cwd'] == original['cwd'] and logical['pid'] == original['pid'] and
                    logical['normalOriginalGroupClosure'] is True and
                    logical['unitV2Joined'] is (kind == 'unit'),
                    'exact readonly original-Go versus actual wrapper command correspondence')
        require(all(re.fullmatch('[0-9a-f]{64}', command['logSHA256'])
                    for command in native['commands']), 'every actual command records its original log identity')
        keep(Path('/mnt/development/projects/evidence/pinkha-e-mock-dependency-20261127/controls/qualify_final_engine_swift_spaceindex_bounded.py'),
             PREVIOUS_SWIFT_QUALIFIER_SHA)

        # These five producer attempts remain immutable historical evidence.
        # Their old reuse classifications are preserved, not attributed to
        # the new production delta. Current reuse is admitted separately below.
        retained = native['historicalCommandEvidence']
        require(retained['receipt'] == str(PARENT/'runtime-attempt1/receipt.json') and
                retained['receiptSHA256'] == PRIOR_NATIVE_SHA, 'exact original interrupted producer receipt')
        prior_native = json_input(PARENT/'runtime-attempt1/receipt.json', PRIOR_NATIVE_SHA)
        require(prior_native['status'] == 'FAIL' and prior_native['actualTestEvents'] == {} and
                prior_native['completeNativeSourceUnchanged'] and prior_native['allRecordedInputsUnchanged'] and
                prior_native['allOwnedGroupsPositivelyAbsent'] and prior_native['completionErrors'] == [] and
                prior_native['sourceManifest']['sha256'] == native['originalSourceQualification']['sourceManifestSHA256'] and
                native['completeOriginalProducerSourceUnchanged'] and
                len(prior_native['commands']) == 6 and retained['commands'][:5] == prior_native['commands'][:5] and
                retained['failedSetupCommand'] == prior_native['commands'][5] and
                retained['failedCommandIncludedAsPass'] is False and retained['historicalProcessActions'] == 0 and
                retained['acceptedTestEventsFromPriorAttempt'] == 0 and retained['recompiledOriginalBinaries'] is True and
                retained['recompiledOriginalPackageNames'] == ['spaceindex'] and retained['unaffectedOriginalBinariesRecompiled'] is False and
                retained['newCommandsRequired'] == 11 and len(retained['commands']) == 23 and
                all(command['exitCode'] == 0 and command['processGroupAbsent'] and not command['forcedCleanup'] and
                    not command['cleanupErrors'] and not command['signals'] and command['stopReason'] is None
                    for command in retained['commands']), 'twenty-three exact historical normal command attestations; only four torahops events may qualify current production')
        second_native = json_input(PARENT/'runtime-attempt2/receipt.json', SECOND_NATIVE_SHA)
        later = retained['laterProducer']
        require(later['receipt'] == str(PARENT/'runtime-attempt2/receipt.json') and later['receiptSHA256'] == SECOND_NATIVE_SHA and
                second_native['status'] == 'FAIL' and second_native['actualTestEvents'] == {} and
                second_native['completeNativeSourceUnchanged'] and second_native['completeAdmittedPublicModuleUnchanged'] and
                second_native['allRecordedInputsUnchanged'] and second_native['allOwnedGroupsPositivelyAbsent'] and
                second_native['completionErrors'] == [] and len(second_native['commands']) == 3 and
                second_native['sourceManifest'] == prior_native['sourceManifest'] and
                later['commands'] == second_native['commands'][:2] and
                later['failedCompileCommand'] == second_native['commands'][2] and later['failedCommandIncludedAsPass'] is False and
                retained['commands'][:7] == prior_native['commands'][:5]+second_native['commands'][:2],
                'both original failures retained; only seven original successful commands reused')
        third_native = json_input(PARENT/'runtime-attempt3/receipt.json', THIRD_NATIVE_SHA)
        third = retained['thirdProducer']
        require(third['receipt'] == str(PARENT/'runtime-attempt3/receipt.json') and third['receiptSHA256'] == THIRD_NATIVE_SHA and
                third_native['status'] == 'FAIL' and third_native['errors'] == [{'type': 'RuntimeError',
                    'message': 'owned command did not finish normally: unit-clipboard'}] and
                third_native['completionErrors'] == [] and third_native['allOwnedGroupsPositivelyAbsent'] and
                third_native['completeNativeSourceUnchanged'] and third_native['completeOriginalProducerSourceUnchanged'] and
                third_native['completeAdmittedPublicModuleUnchanged'] and third_native['allRecordedInputsUnchanged'] and
                len(third_native['commands']) == 8 and third['commands'] == third_native['commands'][:7] and
                third['failedClipboardCommand'] == third_native['commands'][7] and third['failedCommandIncludedAsPass'] is False and
                retained['commands'][7:14] == third_native['commands'][:7] and
                native['completePreviousProducerSourceUnchanged'] and retained['acceptedTestEventsFromThirdAttempt'] == 42,
                'third failure preserved, all seven additional successful command rows bound exactly')
        for label in ['unit-anystorage', 'unit-application']:
            require(native['historicalTestEvents'][label] == third_native['actualTestEvents'][label] and
                    native['historicalNativeNamespaceProofs'][label] == third_native['nativeNamespaceProofs'][label],
                    'unchanged complete-package passing events and actual old namespace evidence')
        failed_clipboard = native['retainedFailedClipboardEvidence']
        require(failed_clipboard['receiptSHA256'] == THIRD_NATIVE_SHA and failed_clipboard['packageStatus'] == 'FAIL' and
                failed_clipboard['command'] == third_native['commands'][7] and failed_clipboard['failedCommandIncludedAsPass'] is False and
                failed_clipboard['completeMethodHelperAndProductionInputEquivalence'] is True and failed_clipboard['historicalProcessActions'] == 0 and
                failed_clipboard['originalBinary'] == third_native['binaries']['clipboard'] and
                len(failed_clipboard['rawRunEvents']) == 15 and len(failed_clipboard['rawPassedEvents']) == 11 and
                len(failed_clipboard['rawFailedEvents']) == 4 and native['unqualifiedOriginalClipboardFailuresPreserved'] == 4,
                'eleven original passing clipboard events remain historical; its failed package stays failed')
        keep(PARENT/'runtime-attempt3/commands/unit-clipboard/original.log',
             '0fff7f24be6819783b92fa822dd2daa1f175649a580cce0ace581f85b4d1ce3a')
        partial = native['historicalTestEvents']['unit-clipboard-passed-six']
        require(partial['events']['run'] == partial['events']['pass'] == failed_clipboard['rawPassedEvents'] and
                len(partial['topLevelMethods']) == 6 and partial['failures'] == partial['skips'] == 0,
                'six earlier clipboard methods retain exactly eleven historical passing events')
        fourth_native = json_input(PARENT/'runtime-attempt4/receipt.json', FOURTH_NATIVE_SHA)
        fourth = retained['fourthProducer']
        require(fourth['receipt'] == str(PARENT/'runtime-attempt4/receipt.json') and fourth['receiptSHA256'] == FOURTH_NATIVE_SHA and
                fourth_native['status'] == 'FAIL' and fourth_native['errors'] == [{'type': 'RuntimeError',
                    'message': 'owned command did not finish normally: unit-spaceindex'}] and
                fourth_native['completionErrors'] == [] and fourth_native['allOwnedGroupsPositivelyAbsent'] and
                fourth_native['completeNativeSourceUnchanged'] and fourth_native['completeOriginalProducerSourceUnchanged'] and
                fourth_native['completePreviousProducerSourceUnchanged'] and fourth_native['completeAdmittedPublicModuleUnchanged'] and
                fourth_native['allRecordedInputsUnchanged'] and len(fourth_native['commands']) == 6 and
                fourth['commands'] == fourth_native['commands'][:5] and
                fourth['failedSpaceindexCommand'] == fourth_native['commands'][5] and fourth['failedCommandIncludedAsPass'] is False and
                retained['commands'][14:19] == fourth_native['commands'][:5] and retained['acceptedTestEventsFromFourthAttempt'] == 46,
                'fourth failure and five additional normal command rows preserved exactly')
        for label in ['unit-clipboard-cut-undo', 'unit-core', 'unit-indexer', 'unit-service']:
            require(native['historicalTestEvents'][label] == fourth_native['actualTestEvents'][label] and
                    native['historicalNativeNamespaceProofs'][label] == fourth_native['nativeNamespaceProofs'][label],
                    'four complete unchanged unit scopes retain actual passing and namespace evidence')
        for label, events in fourth_native['retainedTestEvents'].items():
            require(native['historicalTestEvents'][label] == events, 'all previous42 passing events remain exact')
        failed_spaceindex = native['retainedFailedSpaceindexEvidence']
        require(failed_spaceindex['receiptSHA256'] == FOURTH_NATIVE_SHA and failed_spaceindex['packageStatus'] == 'FAIL' and
                failed_spaceindex['command'] == fourth_native['commands'][5] and failed_spaceindex['failedCommandIncludedAsPass'] is False and
                failed_spaceindex['completeMethodHelperAndProductionInputEquivalence'] and failed_spaceindex['historicalProcessActions'] == 0 and
                failed_spaceindex['originalBinary'] == fourth_native['binaries']['spaceindex'] and
                len(failed_spaceindex['rawRunEvents']) == 3 and len(failed_spaceindex['rawPassedEvents']) == 2 and
                failed_spaceindex['rawFailedEvents'] == ['TestPinkhaCollectionBoundNeverSucceedsWithPrefix'] and
                native['unqualifiedOriginalSpaceindexTimeoutPreserved'] == 1,
                'two completed spaceindex methods remain historical; original timed-out command remains failed')
        keep(PARENT/'runtime-attempt4/commands/unit-spaceindex/original.log',
             'd840c23cb05838320abfedd5362ef5abb8b7e168c355db6d58bff95faa20a842')
        partial = native['historicalTestEvents']['unit-spaceindex-passed-two']
        require(partial['events']['run'] == partial['events']['pass'] == failed_spaceindex['rawPassedEvents'] and
                len(partial['topLevelMethods']) == 2 and partial['failures'] == partial['skips'] == 0 and
                native['originalFailedAttemptReceiptsPreserved'] == [PRIOR_NATIVE_SHA, SECOND_NATIVE_SHA, THIRD_NATIVE_SHA, FOURTH_NATIVE_SHA, FIFTH_NATIVE_SHA, SIXTH_NATIVE_SHA, SEVENTH_NATIVE_SHA],
                'two earlier historical methods and all seven failed receipt identities remain distinct')
        fifth_native = json_input(PARENT/'runtime-attempt5/receipt.json', FIFTH_NATIVE_SHA)
        fifth = retained['fifthProducer']
        require(fifth_native['status'] == 'FAIL' and fifth_native['completionErrors'] == [] and
                fifth_native['errors'] == [{'type': 'RuntimeError', 'message':
                    'owned command did not finish normally: fullspace-prepare'}] and
                fifth_native['allOwnedGroupsPositivelyAbsent'] is True and len(fifth_native['commands']) == 5 and
                native_proof.normal_commands(fifth_native['commands'][:4]) and
                fifth['receiptSHA256'] == FIFTH_NATIVE_SHA and
                fifth['successfulCommands'] == fifth_native['commands'][:4] and
                fifth['failedNativePreparation'] == fifth_native['commands'][4] and
                fifth['failedCommandIncludedAsPass'] is False and
                retained['commands'][19:] == fifth_native['commands'][:4] and
                fifth_native['reusedCommandEvidence']['commands'] == retained['commands'][:19],
                'fifth failure and its four normal command rows remain exact historical evidence')
        failed_prepare = fifth_native['commands'][4]
        require(failed_prepare['exitCode'] == 1 and failed_prepare['processGroupAbsent'] is True and
                failed_prepare['forcedCleanup'] is False and failed_prepare['cleanupErrors'] == failed_prepare['signals'] == [] and
                failed_prepare['stopReason'] is None and failed_prepare['unreapedLeaderDuringGroupCleanup'] is True and
                native['unqualifiedOriginalFreshPreparationFailurePreserved'] == 1,
                'the original failed fresh preparation supplies no successful native event')
        for flag in ['allRecordedInputsUnchanged', 'completeAdmittedPublicModuleUnchanged',
                     'completeOriginalProducerSourceUnchanged', 'completePreviousProducerSourceUnchanged',
                     'completeClipboardProducerSourceUnchanged', 'completeNativeSourceUnchanged',
                     'completeEffectiveOverlaySourceUnchanged']:
            require(fifth_native[flag] is True, 'fifth actual final source closure: '+flag)
        require(fifth_native['source'] == native['source'] and fifth_native['sourceManifest'] == native['sourceManifest'] and
                fifth_native['sourceReceiptSHA256'] == native['sourceReceiptSHA256'] and
                fifth_native['unitScopeActualPass'] == {'affectedOriginalLifecycleParents': 6, 'newPassingEvents': 8,
                    'passEvents': 96, 'productionBuildTags': [], 'retainedPassingEvents': 88, 'runEvents': 96,
                    'skips': 0, 'subcases': 51, 'topLevelMethods': 45},
                'source4 and all96 original unit events remain separately attributed history')
        for label, events in fifth_native['retainedTestEvents'].items():
            require(native['historicalTestEvents'][label] == events, 'all earlier88 historical events remain exact')
        for label, events in fifth_native['actualTestEvents'].items():
            require(label in ['unit-spaceindex-bound', 'unit-spaceloader', 'unit-torahops'] and
                    native['historicalTestEvents'][label] == events and
                    native['historicalNativeNamespaceProofs'][label] == fifth_native['nativeNamespaceProofs'][label],
                    'the eight later actual unit events and namespaces are preserved as history')
        require(set(fifth_native['actualTestEvents']) == {'unit-spaceindex-bound', 'unit-spaceloader', 'unit-torahops'} and
                native['historicalPassingTestEventCount'] == 96 and native['historicalIsolatedTestPIDCount'] == 11 and
                native['originalFailedAttemptReceiptsPreserved'] ==
                [PRIOR_NATIVE_SHA, SECOND_NATIVE_SHA, THIRD_NATIVE_SHA, FOURTH_NATIVE_SHA, FIFTH_NATIVE_SHA, SIXTH_NATIVE_SHA, SEVENTH_NATIVE_SHA],
                'seven original failed attempts remain distinct from the current producer')
        sixth_native = json_input(PARENT/'runtime-attempt6/receipt.json', SIXTH_NATIVE_SHA)
        require(sixth_native['status'] == 'FAIL' and sixth_native['errors'] == [
                    {'type': 'RuntimeError', 'message': 'owned command did not finish normally: unit-anystorage'}] and
                sixth_native['completionErrors'] == [] and sixth_native['allOwnedGroupsPositivelyAbsent'] is True and
                sixth_native['actualTestEvents'] == {} and sixth_native.get('actualFreshAccountRoots') is None and
                sixth_native.get('actualFreshQualifiedAccountCopies') is None and sixth_native['retainedAccountOpens'] == 0 and
                len(sixth_native['commands']) == 2 and native_proof.normal_commands(sixth_native['commands'][:1]),
                'sixth actual compile failure retains one successful metadata command and zero test/account acceptance')
        failed_upsert = sixth_native['commands'][1]
        require(failed_upsert['exitCode'] == 1 and failed_upsert['processGroupAbsent'] is True and
                failed_upsert['forcedCleanup'] is False and failed_upsert['cleanupErrors'] == failed_upsert['signals'] == [] and
                failed_upsert['stopReason'] is None and failed_upsert['unreapedLeaderDuringGroupCleanup'] is True and
                failed_upsert['logSHA256'] == '739b8c8ca0f543efa1d8e97cea5b551189b1025a5df462e8d95772148661b7a0',
                'exact failed compile remains failed, with its original normal group closure')
        for flag in ['allRecordedInputsUnchanged', 'completeAdmittedPublicModuleUnchanged',
                     'completeOriginalProducerSourceUnchanged', 'completePreviousProducerSourceUnchanged',
                     'completeClipboardProducerSourceUnchanged', 'completeNativeSourceUnchanged',
                     'completeEffectiveOverlaySourceUnchanged']:
            require(sixth_native[flag] is True, 'sixth actual final source closure: '+flag)
        require(keep(native_proof.SIXTH_CONTROLLER, native_proof.SIXTH_CONTROLLER_SHA) ==
                sixth_native['immutableInputManifest'][str(native_proof.SIXTH_CONTROLLER)] ==
                native['immutableInputManifest'][str(native_proof.SIXTH_CONTROLLER)] and
                native['retainedMetadataCommand'] == sixth_native['commands'][0] and
                native['goToolchain'] == sixth_native['goToolchain'] and
                native['explicitNativeCompilerEnvironment'] == sixth_native['explicitNativeCompilerEnvironment'],
                'exact completed sixth producer and compiler identities are preserved')
        for command_index, command_label in enumerate(['metadata-torahops-dependencies', 'unit-anystorage']):
            old_command_root = PARENT/'runtime-attempt6/commands'/command_label
            old_command = sixth_native['commands'][command_index]
            require(json_input(old_command_root/'result.json', keep(old_command_root/'result.json')['sha256']) == old_command,
                    'original completed command journal agrees with the caller-pinned sixth receipt')
            keep(old_command_root/'original.log', old_command['logSHA256'])
        upsert = native['upsertSourceCorrection']
        correction_manifest = json_input(native_proof.UPSERT_PACKAGE/'source-fixture-correction-v2.json', native_proof.UPSERT_MANIFEST_SHA)
        require(upsert == {'manifest': keep(native_proof.UPSERT_PACKAGE/'source-fixture-correction-v2.json'),
                'originalFailedReceipt': {'path': str(PARENT/'runtime-attempt6/receipt.json'), 'sha256': SIXTH_NATIVE_SHA},
                'originalEffectiveSourceManifest': sixth_native['effectiveSourceManifest'],
                'originalOverlayFile': sixth_native['effectiveSourceOverlay']['fileIdentity'],
                'originalControllerSHA256': native_proof.SIXTH_CONTROLLER_SHA,
                'testPath': native_proof.UPSERT_TEST, 'before': native_proof.KV_FILES[native_proof.UPSERT_TEST]['after'],
                'after': native_proof.UPSERT_FIXED, 'exactThreeByteInverse': True, 'otherEffectiveFilesUnchanged': 4953,
                'productionFilesChangedByCorrection': 0, 'originalFailedCompileCommand': failed_upsert,
                'failedCompileIncludedAsPass': False, 'testsAcceptedFromSixthAttempt': 0,
                'eventsRequiredAfterSixthAttempt': 113, 'newEventsStillRequired': 97, 'historicalProcessActions': 0} and
                correction_manifest['files'] == {native_proof.UPSERT_TEST: {'before': upsert['before'], 'after': upsert['after']}} and
                correction_manifest['actualNative6Failure']['sha256'] == SIXTH_NATIVE_SHA and
                correction_manifest['allFourMethodsTenSubcasesAndAssertionsUnchanged'] is True and
                correction_manifest['deletedBytes'] == 3 and correction_manifest['productionChanges'] == 0,
                'exact fixture-only arity correction and no failed-test acceptance')
        require(native['retainedTestEvents']['unit-torahops'] == fifth_native['actualTestEvents']['unit-torahops'] and
                native['retainedNativeNamespaceProofs']['unit-torahops'] == fifth_native['nativeNamespaceProofs']['unit-torahops'] and
                native['retainedCurrentProducerCommand'] == fifth_native['commands'][3] and
                native['retainedCurrentProducerBinary'] == {'torahops': fifth_native['binaries']['torahops']} and
                native_proof.normal_commands([native['retainedCurrentProducerCommand']]),
                'four Torahops events require the separate complete production and test dependency proof')
        retained_binary = native['retainedCurrentProducerBinary']['torahops']
        require(keep(Path(retained_binary['path'])) == retained_binary['file'] and retained_binary['acceptanceTags'] is False,
                'the one reused executable remains the exact original ordinary production test binary')
        original_torahops_log = PARENT/'runtime-attempt5/commands/unit-torahops/original.log'
        keep(original_torahops_log, fifth_native['commands'][3]['logSHA256'])
        require(native_proof.test_events(types.SimpleNamespace(read_text=lambda:
                    read_noatime(original_torahops_log, EVIDENCE_CAP, row(original_torahops_log)).decode('utf-8')),
                    native_proof.UNIT_METHODS['torahops'][1]) ==
                native['retainedTestEvents']['unit-torahops'], 'four original complete passing events re-read without execution')

        # Independently qualify the sixteen completed seventh-attempt events.
        # Its overall FAIL and interrupted application compile remain unchanged.
        seventh_root = PARENT/'runtime-attempt7'
        keep(native_proof.SEVENTH_CONTROLLER, native_proof.SEVENTH_CONTROLLER_SHA)
        keep(native_proof.SEVENTH_AUDIT_CONTROLLER, native_proof.SEVENTH_AUDIT_CONTROLLER_SHA)
        seventh_native = json.loads(native_proof.public_bytes(seventh_root/'receipt.json', 1024*1024))
        require(keep(seventh_root/'receipt.json') == {'bytes': 313517, 'sha256': SEVENTH_NATIVE_SHA} and
                seventh_native['status'] == 'FAIL' and seventh_native['errors'] == seventh_native['completionErrors'] ==
                [{'type': 'RuntimeError', 'message': 'owned native product and compiler temporary allocation cap'}] and
                seventh_native['allOwnedGroupsPositivelyAbsent'] is True and len(seventh_native['commands']) == 2 and
                seventh_native['binaries'] == {} and set(seventh_native['actualTestEvents']) == {'unit-anystorage'} and
                not seventh_native.get('actualFreshAccountRoots') and not seventh_native.get('actualFreshQualifiedAccountCopies'),
                'exact seventh FAIL contains one completed unit package and no fresh native acceptance')
        audit_root = native_proof.SEVENTH_AUDIT
        audit_identity = keep(audit_root/'receipt.json', SEVENTH_AUDIT_SHA)
        require(audit_identity == {'bytes': 2444, 'sha256': SEVENTH_AUDIT_SHA}, 'exact completed source audit receipt')
        saved_completion = json.loads(native_proof.public_bytes(audit_root/'receipt.json', 16384))
        require(saved_completion['status'] ==
                'PASS_NATIVE7_SOURCE_COMPLETION_AND_GENERATED_SCRATCH_INVENTORY_NOT_NATIVE117' and
                saved_completion['protocol'] == 'pinkha-native7-completion-audit-v1' and
                saved_completion['originalFailedReceipt'] ==
                    {'bytes': 313517, 'path': str(seventh_root/'receipt.json'), 'sha256': SEVENTH_NATIVE_SHA} and
                saved_completion['originalFailedReceiptUnmodified'] is True and
                saved_completion['allSourceAndHistoricalCustodyInputsUnchanged'] is True and
                saved_completion['retainedTorahopsFourSourceGraphRechecked'] is True and
                saved_completion['futureNative117OrSwiftAcceptance'] is False and
                saved_completion['errors'] == saved_completion['completionErrors'] == [] and
                all(saved_completion[name] == 0 for name in ['children', 'compilerInvocations', 'nativeInvocations',
                    'testInvocations', 'accountFilesRead', 'retirements', 'archiveOrRestoreOperations', 'historicalProcessActions']),
                'a separate completed full source audit, without promoting the original native FAIL')
        require(saved_completion['sourceCompletion'] ==
                {'physicalSourceFiles': {'1': 4952, '2': 4952, '3': 4952, '4': 4952},
                 'effectiveSourceFiles': 4954, 'effectiveSourceManifest': native['effectiveSourceManifest'],
                 'immutableInputCount': 409, 'installedModuleFiles': 181, 'historicalArchiveFiles': 12} and
                seventh_native['effectiveSourceManifest'] == native['effectiveSourceManifest'] and
                seventh_native['effectiveSourceOverlay']['replace'] == native['effectiveSourceOverlay']['replace'] and
                seventh_native['sourceReceiptSHA256'] == native['sourceReceiptSHA256'] and
                seventh_native['goToolchain'] == native['goToolchain'] and
                seventh_native['explicitNativeCompilerEnvironment'] == native['explicitNativeCompilerEnvironment'] and
                seventh_native['historicalBinaryCustody'] == historical_custody.summary() and
                seventh_native['torahopsDependencyProof'] == native['torahopsDependencyProof'],
                'the retained events use exactly the current full effective source, compiler and dependencies')
        continuation_build_root = Path('/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt11-20261127')
        require(native['buildRoot'] == str(continuation_build_root) and
                native['overlayBuildEnvironment'] == dict(seventh_native['overlayBuildEnvironment'],
                    GOCACHE=str(native_proof.CACHE_VIEW),
                    GOTMPDIR=str(continuation_build_root/'temporary'), TMPDIR=str(continuation_build_root/'temporary'),
                    PINKHA_CUTOVER_NATIVE_WORK=str(args.native_receipt.parent/'private')),
                'only the declared cache origin and new owned output roots differ in the effective compiler environment')
        audit_inputs_path = audit_root/'admitted-inputs.json'
        require(keep(audit_inputs_path) == saved_completion['admittedInputs'] ==
                {'bytes': 245222, 'sha256': '34cbcbc9cd80cb691e771cd8b794a9a5e0a6a415e0cdc4e3c9656fbcc4670416'},
                'exact completed audit source ledger')
        seventh_inputs = json.loads(native_proof.public_bytes(audit_inputs_path, 1024*1024))
        require(len(seventh_native['immutableInputManifest']) == 409, 'complete original input map')
        for retained_path, retained_input in seventh_native['immutableInputManifest'].items():
            actual_input = (historical_custody.row(Path(retained_path)) if retained_path in historical_custody.paths
                            else keep(Path(retained_path)))
            require(actual_input == retained_input == native['immutableInputManifest'][retained_path],
                    'every original executed source and evidence input remains exact')
            if retained_path not in historical_custody.paths:
                require({name: seventh_inputs[retained_path][name] for name in ['bytes', 'sha256']} == retained_input,
                        'completed audit covers the same actual physical input')
        seventh_started = None
        for command_index, command_label in enumerate(['unit-anystorage', 'unit-application']):
            original_command_root = seventh_root/'commands'/command_label
            original_command = seventh_native['commands'][command_index]
            original_terminal = json.loads(native_proof.public_bytes(original_command_root/'result.json', 16384))
            original_start = json.loads(native_proof.public_bytes(original_command_root/'started.json', 16384))
            require(original_terminal == original_command and original_start['pid'] == original_command['pid'] and
                    original_start['argv'] == original_command['argv'] and original_start['cwd'] == original_command['cwd'],
                    'original start and terminal journals remain correlated')
            for artifact_name in ['result.json', 'started.json', 'original.log']:
                keep(original_command_root/artifact_name)
            require(keep(original_command_root/'original.log')['sha256'] == original_command['logSHA256'],
                    'unchanged original raw unit stream')
            if command_index == 0:
                require(native_proof.normal_commands([original_command]), 'the retained anystorage group completed normally')
                seventh_started = keep(original_command_root/'started.json')
            else:
                require(original_command['exitCode'] == -15 and original_command['forcedCleanup'] is True and
                        original_command['signals'] == [15] and original_command['cleanupErrors'] == [] and
                        original_command['processGroupAbsent'] is True and
                        original_command['stopReason'] == 'owned native product and compiler temporary allocation cap' and
                        keep(original_command_root/'original.log')['bytes'] == 0,
                        'interrupted application compile remains failed and supplies no test event')
        anystorage_methods = list(native_proof.UNIT_METHODS['anystorage'][1])+list(native_proof.KV_METHODS)
        anystorage_selector = '^('+'|'.join(anystorage_methods)+')$'
        retained_anystorage_command = seventh_native['commands'][0]
        require(retained_anystorage_command['argv'] == [str(native_proof.GO), 'test', '-json', '-count=1', '-timeout=540s',
                '-run='+anystorage_selector, '-vet=off', '-mod=readonly', '-p', '1', '-tags=',
                '-overlay='+str(seventh_root/'source-overlay.json'),
                '-exec='+native['environment']['PINKHA_NATIVE_RUN_PYTHON']+' -B '+str(KV_PACKAGE/'go_unit_exec.py'),
                native_proof.UNIT_METHODS['anystorage'][0]] and
                retained_anystorage_command['cwd'] == str(native_proof.PREVIOUS_SOURCE/'heart'),
                'exact original unit selection and offline temporary-executor command')
        original_anystorage_log = seventh_root/'commands/unit-anystorage/original.log'
        require(keep(original_anystorage_log) == {'bytes': 18615,
                'sha256': '038d40dfaff67083f1c7ee08d4e3194d103340b6cf4af56cc24a57816c768c3f'},
                'the source-qualified raw sixteen-event stream')
        owned_retained_log = root/'retained-anystorage-original.log'
        with owned_retained_log.open('xb') as stream:
            stream.write(native_proof.public_bytes(original_anystorage_log, 128*1024)); stream.flush(); os.fsync(stream.fileno())
        require(keep(owned_retained_log) == keep(original_anystorage_log), 'exact owned NOATIME original-log copy')
        retained_anystorage = native_proof.test_events(types.SimpleNamespace(read_text=lambda:
            read_noatime(owned_retained_log, EVIDENCE_CAP, row(owned_retained_log)).decode('utf-8')), anystorage_methods)
        require(retained_anystorage == seventh_native['actualTestEvents']['unit-anystorage'] and
                native['retainedTestEvents'] == {
                    'unit-torahops': fifth_native['actualTestEvents']['unit-torahops'], 'unit-anystorage': retained_anystorage} and
                native['retainedNativeNamespaceProofs'] == {
                    'unit-torahops': fifth_native['nativeNamespaceProofs']['unit-torahops'],
                    'unit-anystorage': seventh_native['nativeNamespaceProofs']['unit-anystorage']} and
                native['retainedAnystorageCommand'] == retained_anystorage_command and
                native['retainedAnystorageExecution'] == seventh_native['temporaryUnitExecutions']['unit-anystorage'],
                'exact twenty retained events; no other historical unit event is promoted')
        execution_path = seventh_root/'private/unit-executions/unit-anystorage.json'
        namespace_path = seventh_root/'private/namespaces/unit-anystorage-namespace.json'
        retained_execution = json.loads(native_proof.public_bytes(execution_path, 16384))
        retained_namespace = json.loads(native_proof.public_bytes(namespace_path, 16384))
        require(keep(execution_path) == seventh_native['temporaryUnitExecutions']['unit-anystorage']['file'] and
                keep(namespace_path) == seventh_native['nativeNamespaceProofs']['unit-anystorage']['file'] and
                retained_execution == seventh_native['temporaryUnitExecutions']['unit-anystorage']['proof'] and
                retained_namespace == seventh_native['nativeNamespaceProofs']['unit-anystorage']['proof'] and
                retained_execution['protocol'] == 'pinkha-go-temporary-unit-exec-v1' and
                retained_execution['phase'] == 'unit-anystorage' and retained_execution['shimSHA256'] == native_proof.UNIT_EXEC_SHA and
                retained_execution['controllerOwnedGroup'] is True and
                retained_execution['descriptorRetainedThroughOriginalNamespaceRunner'] is True and
                retained_execution['signalsSent'] == 0 and retained_execution['ownerJournalSHA256'] == seventh_started['sha256'] and
                retained_execution['owner']['pid'] == retained_execution['owner']['pgid'] == retained_execution['owner']['sid'] ==
                    retained_anystorage_command['pid'] and
                retained_execution['self']['pgid'] == retained_execution['self']['sid'] == retained_anystorage_command['pid'] and
                retained_execution['executable']['bytes'] == 50174912 and retained_execution['executable']['sha256'] ==
                    'feea045624019005be5609c4f62b736ce2820d6aa50467a2cf503ba6fd692750' and
                retained_namespace['pid'] == retained_execution['pid'] and retained_namespace['interfaces'] == ['lo'] and
                retained_namespace['externalRoutes'] == 0 and retained_namespace['namespace'] != retained_namespace['parentNamespace'] and
                retained_namespace['parentNamespace'] == native['environment']['PINKHA_CUTOVER_PARENT_NET_NAMESPACE'],
                'same attested original executable, owner and isolated namespace; no historical process operation')
        audited_event_path = audit_root/'retained-anystorage-evidence.json'
        require(keep(audited_event_path) == saved_completion['retainedAnystorageEvidence'] ==
                {'bytes': 3086, 'sha256': '47a659f724e4a2147773862a73d9c704dd2278cc3b65962c6d853062553266b0'},
                'exact audited original event inventory')
        audited_event = json.loads(native_proof.public_bytes(audited_event_path, 16384))
        require(audited_event == {'events': retained_anystorage['events']['run'], 'parents': 6, 'subcases': 10,
                'runEvents': 16, 'passEvents': 16, 'skips': 0, 'failedApplicationCommandStillFailed': True,
                'ownedCommand': retained_anystorage_command, 'executionFile': keep(execution_path), 'namespaceFile': keep(namespace_path)} and
                native['seventhAttemptSourceCompletion'] == {
                    'originalFailedReceipt': {'path': str(seventh_root/'receipt.json'), **keep(seventh_root/'receipt.json')},
                    'auditReceipt': {'path': str(audit_root/'receipt.json'), **audit_identity},
                    'auditController': keep(native_proof.SEVENTH_AUDIT_CONTROLLER),
                    'auditInputLedger': keep(audit_inputs_path), 'auditedAnystorageEvidence': keep(audited_event_path),
                    'originalFailedApplicationCommand': seventh_native['commands'][1], 'originalFailurePromoted': False,
                    'completeEffectiveSourceAndToolchainEqual': True, 'sameExecutedProductionAndTestInputs': True,
                    'retainedEvents': 16, 'retainedParents': 6, 'retainedSubcases': 10,
                    'anystorageReplayed': False, 'historicalProcessActions': 0},
                'full source-completion and original executed-event linkage is independently reconstructed')
        require(native['resourcePolicy']['ownedBuildCapBytes'] == 800*MIB and
                native['resourcePolicy']['sharedCacheGrowthCapBytes'] == 64*MIB and
                native['resourcePolicy']['ownedEvidenceCapBytes'] == 128*MIB and
                native['resourcePolicy']['developmentAdmissionBytes'] == 1577058304 and
                native['resourcePolicy']['developmentLiveFloorBytes'] == 512*MIB and
                native['resourcePolicy']['rootLiveFloorBytes'] == 2*1024**3 and
                native['resourcePolicy']['rootAdmissionBytes'] == 2281701376 and
                native['resourcePolicy']['minimumAdmissionMemAvailableBytes'] == 3*1024**3 and
                native['resourcePolicy']['freshCacheBaselineRequired'] is True and
                native['resourcePolicy']['cacheHitOrSufficiencyAssumed'] is False and
                set(native['commandResourceObservations']) == set(command_labels) and
                all(entry['normalClosureObserved'] and entry['ownedCommandsRecorded'] == 1 and
                    entry['buildPeakBytes'] < 800*MIB and entry['sharedCacheGrowthPeakBytes'] < 64*MIB
                    for entry in native['commandResourceObservations'].values()),
                'actual current commands meet the explicit measured-link and stricter fresh-cache safety budget')

        native_manifest = json_input(Path(native['source']).parent/'source-before.json', native['sourceManifest']['sha256'])
        require(len(native_manifest) == 4952, 'whole canonical native source manifest')
        original_native_manifest = json_input(Path(prior_native['source']).parent/'source-before.json',
                                              prior_native['sourceManifest']['sha256'])
        previous_native_manifest = json_input(Path(third_native['source']).parent/'source-before.json',
                                              third_native['sourceManifest']['sha256'])
        clipboard_native_manifest = json_input(Path(fourth_native['source']).parent/'source-before.json',
                                               fourth_native['sourceManifest']['sha256'])
        require(len(original_native_manifest) == len(previous_native_manifest) == len(clipboard_native_manifest) == 4952 and
                set(native_manifest) == set(clipboard_native_manifest) == set(previous_native_manifest) == set(original_native_manifest) and
                [name for name in previous_native_manifest if previous_native_manifest[name] != original_native_manifest[name]] == [FIXED_TEST] and
                original_native_manifest[FIXED_TEST] == {'bytes': 6840,
                    'sha256': '8e291166166fc0c0dbfd2f3c1937984500be63ac9b1486f666d9ed2fbc4b0ebb'} and
                previous_native_manifest[FIXED_TEST] == clipboard_native_manifest[FIXED_TEST] == {'bytes': 6848,
                    'sha256': '6445606937897c46d27d815ab83495c2556a3ea81d2ed8863de1b7cae757c8d7'} and
                [name for name in clipboard_native_manifest if clipboard_native_manifest[name] != previous_native_manifest[name]] == [CLIPBOARD_TEST] and
                previous_native_manifest[CLIPBOARD_TEST] == {'bytes': 15380,
                    'sha256': 'c23402476830ffbd482461a74952eaf9170ce99eaa1cf36272404fb7fe69dc03'} and
                clipboard_native_manifest[CLIPBOARD_TEST] == native_manifest[CLIPBOARD_TEST] == {'bytes': 15815,
                    'sha256': '1dc1fc6e82f2430258a1648f16d7d47b5017406841b63c7cb04101493fd79559'} and
                [name for name in native_manifest if native_manifest[name] != clipboard_native_manifest[name]] == [FIXED_TEST] and
                native_manifest[FIXED_TEST] == {'bytes': 6961,
                    'sha256': '04d5534783e4c9a23b014ca41d81067933983c70a2725d7ca5237ef00aeaebde'} and
                native['sourceReceiptSHA256'] == 'e876995e703a76c7efa64da988f589e5403fd5d8d9f8ea025f54ceda42235b7a' and
                native['sourceManifest']['sha256'] == '0f7285da4ccba81c4e04bbb135374b82e24c516b051e4e4799fa0f2451d8ce4a' and
                native['originalSourceQualification']['changedTestFile'] == FIXED_TEST and
                native['clipboardSourceQualification']['changedTestFile'] == CLIPBOARD_TEST and
                native['clipboardSourceQualification']['completeExactInverseVerified'] is True and
                native['clipboardSourceQualification']['sharedHelperOrPassingMethodBodyChanged'] is False and
                native['spaceindexJSONSourceQualification']['changedTestFile'] == FIXED_TEST and
                native['spaceindexJSONSourceQualification']['completeExactInverseVerified'] is True and
                native['spaceindexJSONSourceQualification']['sharedHelperOrPassingMethodBodyChanged'] is False and
                native['historicalBinaryInputEquivalence']['productionFilesByteIdentical'] is True and
                native['historicalBinaryInputEquivalence']['tenUnaffectedBinaryBytesUnchanged'] is True and
                native['historicalSixBinaryInputEquivalence']['reusedBinariesWereBuiltFromCorrectedTestBytes'] is False,
                'four immutable physical baselines joined; production equivalence here concerns their three historical test corrections only')
        draft = json_input(KV_PACKAGE/'source-draft2.json', native_proof.KV_MANIFEST_SHA)
        require(draft['files'] == native_proof.KV_FILES and
                draft['baseSourceManifestSHA256'] == native['sourceManifest']['sha256'] and
                draft['gofmtReceiptSHA256'] == native_proof.KV_FORMAT_SHA and
                draft['actualDiagnosticSHA256'] == native_proof.KV_DIAGNOSTIC_SHA and
                (draft['newTestMethods'], draft['newTestChildren'], draft['newTestEvents']) == (4, 10, 14) and
                native['emptyDefaultKVSourceManifestSHA256'] == native_proof.KV_MANIFEST_SHA,
                'exact positively classified empty-protocol source delta, not a generic missing-root exclusion')
        keep(KV_PACKAGE/'gofmt-source-only-receipt.json', native_proof.KV_FORMAT_SHA)
        require(native['positiveEmptyDefaultKVSource'] == {
                'sourceManifestSHA256': native_proof.KV_MANIFEST_SHA,
                'formatReceiptSHA256': native_proof.KV_FORMAT_SHA,
                'actualDiagnosticSHA256': native_proof.KV_DIAGNOSTIC_SHA,
                'objectReadinessExclusionsWithoutPositiveProof': False, 'newTestParents': 4, 'newTestSubcases': 10,
                'publicReadinessWireSchemaChanged': False,
                'witnessRetainedInNativeSnapshotEqualityAndGeneration': True},
                'the native protocol witness remains explicit in equality and generation')
        overlay = native['effectiveSourceOverlay']
        expected_overlay = {str(Path(third_native['source'])/CLIPBOARD_TEST): str(Path(fourth_native['source'])/CLIPBOARD_TEST),
                            str(Path(third_native['source'])/FIXED_TEST): str(Path(native['source'])/FIXED_TEST)}
        effective = dict(previous_native_manifest)
        effective[CLIPBOARD_TEST] = clipboard_native_manifest[CLIPBOARD_TEST]
        effective[FIXED_TEST] = native_manifest[FIXED_TEST]
        require(effective == native_manifest, 'the two historical test overlays still exactly reconstruct source4')
        for relative, change in draft['files'].items():
            require(native_manifest.get(relative) == change['before'], 'exact positive-KV delta before-image')
            backing = KV_PACKAGE/'overlay'/relative
            require(keep(backing) == change['after'], 'exact canonical backing source')
            if change['before'] is None:
                require(not os.path.lexists(Path(third_native['source'])/relative) and
                        not os.path.lexists(Path(native['source'])/relative),
                        'both added virtual files remain absent in the immutable physical baselines')
            expected_overlay[str(Path(third_native['source'])/relative)] = str(backing)
            effective[relative] = change['after']
        original_effective_path = PARENT/'runtime-attempt6/effective-source-manifest.json'
        original_effective = json_input(original_effective_path, sixth_native['effectiveSourceManifest']['sha256'])
        original_overlay_path = PARENT/'runtime-attempt6/source-overlay.json'
        require(original_effective == effective and keep(original_effective_path) == sixth_native['effectiveSourceManifest'] and
                json_input(original_overlay_path, sixth_native['effectiveSourceOverlay']['fileIdentity']['sha256']) ==
                {'Replace': expected_overlay} and sixth_native['effectiveSourceOverlay']['replace'] == expected_overlay,
                'entire original effective4954 map and seven locators remain exact before the test correction')
        original_test = KV_PACKAGE/'overlay'/native_proof.UPSERT_TEST
        corrected_test = native_proof.UPSERT_PACKAGE/'overlay'/native_proof.UPSERT_TEST
        require(keep(corrected_test) == native_proof.UPSERT_FIXED and
                keep(original_test) == native_proof.KV_FILES[native_proof.UPSERT_TEST]['after'],
                'exact original and corrected test bodies retained separately')
        before_test, after_test = native_proof.public_bytes(original_test), native_proof.public_bytes(corrected_test)
        old_assignment = b'\t\t\t\t_, err := f.heads.UpsertOne('
        new_assignment = b'\t\t\t\terr := f.heads.UpsertOne('
        require(before_test.count(old_assignment) == after_test.count(new_assignment) == 1 and
                before_test.replace(old_assignment, new_assignment) == after_test and
                after_test.replace(new_assignment, old_assignment) == before_test,
                'only three declaration bytes differ; every original assertion remains exact')
        keep(Path('/root/go/pkg/mod/github.com/anyproto/any-store@v1.0.3/collection.go'),
             '31b49656d9ad9257df190874d01b6861de478b16e3db3b1c74771178275141c0')
        expected_overlay[str(Path(third_native['source'])/native_proof.UPSERT_TEST)] = str(corrected_test)
        effective[native_proof.UPSERT_TEST] = native_proof.UPSERT_FIXED
        require({relative for relative in effective if effective[relative] != original_effective[relative]} ==
                {native_proof.UPSERT_TEST}, 'all4953 other effective source members remain exact')
        require(len(expected_overlay) == 7 and len(effective) == 4954 and
                sum(value['bytes'] for value in effective.values()) == 141942208,
                'exact seven backings and complete effective4954 byte inventory')
        effective_path = args.native_receipt.parent/'effective-source-manifest.json'
        effective_native_manifest = json_input(effective_path, native['effectiveSourceManifest']['sha256'])
        require(keep(effective_path) == native['effectiveSourceManifest'] and effective_native_manifest == effective and
                overlay['replace'] == expected_overlay and
                overlay['file'] == str(args.native_receipt.parent/'source-overlay.json') and
                keep(Path(overlay['file'])) == overlay['fileIdentity'] and
                json_input(Path(overlay['file']), overlay['fileIdentity']['sha256']) == {'Replace': expected_overlay} and
                overlay['physicalBuildSource'] == third_native['source'] == str(native_proof.PREVIOUS_SOURCE) and
                overlay['physicalBuildSourceManifestSHA256'] == third_native['sourceManifest']['sha256'] and
                overlay['source3ManifestSHA256'] == fourth_native['sourceManifest']['sha256'] and
                overlay['source4ManifestSHA256'] == native['sourceManifest']['sha256'] and
                overlay['effectiveSourceManifest'] == native['effectiveSourceManifest'] and
                overlay['effectiveFiles'] == 4954 and overlay['effectiveBytes'] == 141942208 and
                overlay['newPhysicalWholeSourceCopy'] is False and overlay['productionSourceFilesOverlaid'] is True and
                overlay['moduleOrCgoInputsOverlaid'] is False and
                overlay['newGoFilesProvidedByOriginalReadDirOverlaySemantics'] == 2 and overlay['cacheHitAssumed'] is False and
                overlay['GoPrimarySourcePins'] == {**native_proof.GO_OVERLAY_PRIMARY, **native_proof.GO_EXEC_PRIMARY},
                'exact current native effective source and original Go build-only overlay semantics')
        for relative, digest in overlay['GoPrimarySourcePins'].items():
            keep(native_proof.GOROOT/relative, digest)
        require(native['goToolchain'] == fifth_native['goToolchain'] and
                native['explicitNativeCompilerEnvironment'] == fifth_native['explicitNativeCompilerEnvironment'] and
                native['goToolchainObservationReused'] == {'metadataReexecuted': False, 'originalReceiptSHA256': PRIOR_NATIVE_SHA},
                'current and historical producer tool identities agree without another compiler invocation')
        native_build = Path('/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt11-20261127')
        require(native['buildRoot'] == str(native_build) and
                native['overlayBuildEnvironment'] == dict(fifth_native['overlayBuildEnvironment'],
                    GOCACHE=str(native_proof.CACHE_VIEW),
                    GOTMPDIR=str(native_build/'temporary'), TMPDIR=str(native_build/'temporary'),
                    PINKHA_CUTOVER_NATIVE_WORK=str(args.native_receipt.parent/'private')),
                'only the declared cache origin and three owned native output paths differ in the selected Go build environment')
        graph_command = native['retainedMetadataCommand']
        graph_path = PARENT/'runtime-attempt6/commands/metadata-torahops-dependencies/original.log'
        require(graph_command['argv'] == [str(native_proof.GO), 'list', '-deps', '-test', '-json',
                    '-mod=readonly', '-tags=', '-overlay='+str(original_overlay_path), native_proof.UNIT_METHODS['torahops'][0]] and
                graph_command['cwd'] == str(native_proof.PREVIOUS_SOURCE/'heart'),
                'the retained graph used the exact predecessor overlay; only one excluded test differs in the current producer')
        keep(graph_path, graph_command['logSHA256'])
        # This is the pinned producer's pure bounded metadata parser only.
        # It starts no Go process and neither opens an account nor runs main().
        graph = native_proof.unaffected_torahops_graph(graph_path, effective_native_manifest)
        require(graph == native['torahopsDependencyProof'] == sixth_native['torahopsDependencyProof'] and
                native_proof.UPSERT_TEST not in graph['workspaceInputMembers'] and
                native['retainedMetadataProof'] == {'receipt': str(PARENT/'runtime-attempt6/receipt.json'),
                    'receiptSHA256': SIXTH_NATIVE_SHA, 'originalLog': {'path': str(graph_path), **keep(graph_path)},
                    'originalEffectiveSourceManifest': sixth_native['effectiveSourceManifest'],
                    'changedTestExcludedFromCompleteDependencyGraph': True, 'graphReexecuted': False,
                    'newProcesses': 0, 'historicalProcessActions': 0, 'currentWorkspaceInputsEqual': True},
                'independent exact full retained dependency proof; no fresh metadata command or omitted changed input')
        for relative, expected in graph['workspaceInputMembers'].items():
            require(previous_native_manifest[relative] == effective_native_manifest[relative] == expected and
                    keep(native_proof.PREVIOUS_SOURCE/relative) == expected,
                    'every compiler-selected retained workspace input stays byte-identical before and after Swift')
        impact = native['productionSourceImpact']
        require(set(impact['changedProductionPackages']) == set(graph['changedProductionPackages']) and
                impact['affectedPreviouslyPassingEventsToExecuteAgain'] == 90 and
                impact['affectedOldEventsRetainedFromSeventhAfterSourceCompletion'] == 2 and
                impact['historicalTorahopsEquivalenceNotYetProved'] is False and
                set(impact['affectedUnitImportChains']) == set(native_proof.UNIT_METHODS)-{'torahops'},
                'the other eight unit scopes cannot inherit production equivalence')
        for impact_package, chain in native_proof.IMPACT_CHAINS.items():
            expected_chain = []
            for relative, imported in chain:
                expected = previous_native_manifest[relative]
                require(native_manifest[relative] == expected and keep(native_proof.PREVIOUS_SOURCE/relative) == expected,
                        'exact original production import-edge input')
                expected_chain.append({'source': relative, 'file': expected, 'imports': imported})
            require(impact['affectedUnitImportChains'][impact_package] == expected_chain,
                    'explicit affected production dependency chain remains joined')

        qualification_inventory = json_input(HERE/'final-qualification-inventory.json', NATIVE_INVENTORY_SHA)
        original_events = [name for value in qualification_inventory['scopes'].values()
                           for key in ['parents', 'children'] for name in value[key]]
        kv_events = list(native_proof.KV_METHODS)+[parent+'/'+child for parent in native_proof.KV_METHODS
                                                 for child in native_proof.KV_SUBTESTS.get(parent, [])]
        old_events = [name for value in native['historicalTestEvents'].values() for name in value['events']['run']]
        retained_events = [name for value in native['retainedTestEvents'].values() for name in value['events']['run']]
        new_events = [name for value in native['actualTestEvents'].values() for name in value['events']['run']]
        require(len(original_events) == len(set(original_events)) == 103 and
                len(kv_events) == len(set(kv_events)) == 14 and not set(original_events)&set(kv_events) and
                len(old_events) == len(set(old_events)) == 96 and set(old_events) <= set(original_events) and
                len(retained_events) == len(set(retained_events)) == 20 and
                len(set(retained_events)&set(old_events)) == 6 and set(kv_events) <= set(retained_events) and
                len(new_events) == len(set(new_events)) == 97 and not set(retained_events)&set(new_events) and
                set(retained_events+new_events) == set(original_events+kv_events) and
                len(set(new_events)&set(old_events)) == 90 and
                all(value['events']['run'] == value['events']['pass'] and value['failures'] == value['skips'] == 0
                    for value in list(native['historicalTestEvents'].values())+
                    list(native['retainedTestEvents'].values())+list(native['actualTestEvents'].values())),
                'all117 exact obligations:96 older history,20 source-qualified retained,90 affected executions and seven fresh phases')
        selected_units = {name: (package, list(methods)) for name, (package, methods)
                          in native_proof.UNIT_METHODS.items() if name not in ('torahops', 'anystorage')}
        expected_phases = {'fullspace-'+phase: [method] for phase, method in native_proof.FULLSPACE_NATIVE_METHODS.items()}
        expected_phases.update({'native-run-'+phase: [method] for phase, method in native_proof.NATIVE_RUN_METHODS.items()})
        expected_methods = {'unit-'+name: methods for name, (_, methods) in selected_units.items()}
        expected_methods.update(expected_phases)
        require(set(native['actualTestEvents']) == set(expected_methods) and
                set(native['temporaryUnitExecutions']) == {'unit-'+name for name in selected_units} and
                set(native['nativeNamespaceProofs']) == set(expected_methods), 'exact seven temporary units and seven fresh native phases')
        for label, methods in expected_methods.items():
            value = native['actualTestEvents'][label]
            expected_events = sorted(methods+[parent+'/'+child for parent in methods
                                             for child in native_proof.SUBTESTS.get(parent, [])])
            require(value['topLevelMethods'] == methods and value['events']['run'] == value['events']['pass'] == expected_events,
                    'every current selected method and its actual subcases match the exact source inventory')
        require(native['unitScopeActualPass'] == {'topLevelMethods': 49, 'subcases': 61, 'runEvents': 110,
                    'passEvents': 110, 'skips': 0, 'affectedOriginalLifecycleParents': 6, 'productionBuildTags': [],
                    'retainedPassingEvents': 20, 'newPassingEvents': 90, 'historicalEventsRetainedSeparately': 96,
                    'affectedOldEventsRequalified': 92, 'affectedOldEventsRequalifiedInSeventhAttempt': 2,
                    'affectedOldEventsExecutedNow': 90, 'newEmptyDefaultKVEvents': 14,
                    'emptyDefaultKVEventsRetainedFromSeventh': 14, 'emptyDefaultKVEventsReplayed': 0} and
                native['actualNewCommandCount'] == 16 and native['retainedCurrentProducerCommandCount'] == 3 and
                native['qualifiedCurrentProducerCommandCount'] == 19 and native['historicalSuccessfulCommandCount'] == 25 and
                native['earlierFiveAttemptHistoricalCommandCount'] == 23 and native['retainedSixthMetadataCommandCount'] == 1 and
                native['retainedSeventhAnystorageCommandCount'] == 1 and
                native['actualNewTestEventCount'] == 97 and native['retainedPassingTestEventCount'] == 20 and
                native['actualIsolatedTestPIDCount'] == native['newIsolatedTestPIDCount'] == 14 and
                native['retainedIsolatedTestPIDCount'] == 2 and native['qualifiedNamespaceObservationCount'] == 16,
                'current native producer and historical evidence have distinct exact event/command/process counts')
        keep(HERE/'qualify_final_engine_swift.py', ORIGINAL_SWIFT_QUALIFIER_SHA)
        require({key: value['runEvents'] for key, value in native['actualScopePasses'].items()} ==
                {'fullSpace': 52, 'accountRun': 36, 'clipboard': 15, 'positiveEmptyDefaultKeyValue': 14} and
                all(value['runEvents'] == value['passEvents'] and value['skips'] == 0
                    for value in native['actualScopePasses'].values()),
                'every original52/account-run36/clipboard15 and new14 native obligation passed')
        for name, value in qualification_inventory['scopes'].items():
            actual = native['actualScopePasses'][name]
            require(actual['parentMethods'] == value['parents'] and actual['subcases'] == value['children'],
                    'complete named original scope inventory remains intact')
        require(native['actualScopePasses']['positiveEmptyDefaultKeyValue']['parentMethods'] == native_proof.KV_METHODS and
                native['actualScopePasses']['positiveEmptyDefaultKeyValue']['subcases'] ==
                [parent+'/'+child for parent in native_proof.KV_METHODS for child in native_proof.KV_SUBTESTS.get(parent, [])],
                'all exact positive and negative empty-KV cases are present')
        current_namespaces = set()
        for label, value in native['nativeNamespaceProofs'].items():
            proof = value['proof']
            path = args.native_receipt.parent/'private/namespaces'/(label+'-namespace.json')
            require(keep(path) == value['file'] and json_input(path, value['file']['sha256']) == proof and
                    proof['interfaces'] == ['lo'] and proof['externalRoutes'] == 0 and
                    proof['parentNamespace'] == native['environment']['PINKHA_CUTOVER_PARENT_NET_NAMESPACE'] and
                    proof['namespace'] != proof['parentNamespace'] and type(proof['pid']) is int and proof['pid'] > 1 and
                    proof['pid'] not in current_namespaces, 'fourteen actual distinct isolated native process records')
            current_namespaces.add(proof['pid'])
        for label, value in native['retainedNativeNamespaceProofs'].items():
            require(label in ['unit-torahops', 'unit-anystorage'], 'only two declared historical namespace records')
            prior_root = PARENT/('runtime-attempt5' if label == 'unit-torahops' else 'runtime-attempt7')
            path = prior_root/'private/namespaces'/(label+'-namespace.json')
            require(keep(path) == value['file'] and json_input(path, value['file']['sha256']) == value['proof'] and
                    value['proof']['pid'] not in current_namespaces,
                    'historical namespace evidence stays distinct and is never reprobed')
            current_namespaces.add(value['proof']['pid'])
        require(len(current_namespaces) == 16, 'all fourteen current and two retained namespace records are distinct')
        for index, (unit_name, (package_path, methods)) in enumerate(selected_units.items()):
            label, selector = 'unit-'+unit_name, '^('+'|'.join(methods)+')$'
            command = native['commands'][index]
            logical = verified_commands[index]
            execution_entry = native['temporaryUnitExecutions'][label]
            execution_path = args.native_receipt.parent/'private/unit-executions'/(label+'.json')
            execution = json_input(execution_path, execution_entry['file']['sha256'])
            require(keep(execution_path) == execution_entry['file'] and execution == execution_entry['proof'] and
                    execution['protocol'] == 'pinkha-go-temporary-unit-exec-private-cache-v2' and execution['phase'] == label and
                    execution['shimSHA256'] == native_proof.CACHE_UNIT_EXEC_SHA and execution['controllerOwnedGroup'] is True and
                    execution['owner']['pid'] == execution['owner']['pgid'] == execution['owner']['sid'] == command['pid'] and
                    execution['self']['pgid'] == execution['self']['sid'] == command['pid'] and
                    logical['unitV2Joined'] is True and
                    logical['ownerStartTicks'] == execution['owner']['startTicks'] and
                    logical['unitExecutionProof'] == {'path': str(execution_path), **execution_entry['file']} and
                    execution['pid'] == native['nativeNamespaceProofs'][label]['proof']['pid'] and
                    execution['signalsSent'] == 0 and execution['descriptorRetainedThroughOriginalNamespaceRunner'] is True and
                    execution['workingDirectory'] == str(native_proof.PREVIOUS_SOURCE/'heart'/package_path.removeprefix('./')),
                    'each temporary executable belongs to its actual owned Go process and isolated test PID')
            started = args.native_receipt.parent/'commands'/label/'started.json'
            keep(started, execution['ownerJournalSHA256'])
            require(execution_entry['GoManagesTemporaryExecutableLifetime'] is True and
                    execution_entry['retainedBinaryCopyCreated'] is False and execution_entry['testResultCacheDisabled'] is True and
                    execution_entry['goVetNotAddedToOriginalAcceptanceScope'] is True and
                    command['cwd'] == str(native_proof.PREVIOUS_SOURCE/'heart') and
                    logical['originalGoArgv'] == [str(native_proof.GO), 'test', '-json', '-count=1', '-timeout=540s', '-run='+selector,
                        '-vet=off', '-mod=readonly', '-p', '1', '-tags=', '-overlay='+overlay['file'],
                        '-exec='+' '.join([native['environment']['PINKHA_NATIVE_RUN_PYTHON'], '-B', str(native_proof.CACHE_UNIT_EXEC)]),
                        package_path], 'original ordinary production test scope with exact temporary-executor invocation')
        require(set(native['binaries']) == {'core-acceptance', 'service-acceptance'},
                'only the two new native acceptance executables are retained')
        for index, (binary_name, relative) in enumerate([('core-acceptance', './core'), ('service-acceptance', './clientlibrary/service')], 7):
            binary = native['binaries'][binary_name]
            require(binary['path'] == str(native_build/'binaries'/(binary_name+'.test')) and binary['acceptanceTags'] is True and
                    keep(Path(binary['path'])) == binary['file'] and
                    native['commands'][index]['cwd'] == str(native_proof.PREVIOUS_SOURCE/'heart') and
                    verified_commands[index]['originalGoArgv'] == [str(native_proof.GO), 'test', '-c', '-mod=readonly', '-p', '1',
                        '-tags='+native_proof.TAGS, '-overlay='+overlay['file'], '-o', binary['path'], relative],
                    'each fresh native executable was compiled from the exact effective overlay')
        for index, (label, methods) in enumerate(expected_phases.items(), 9):
            binary_name = 'service-acceptance' if label in ['fullspace-read-wire', 'fullspace-failed-index-wire', 'native-run-byte-copy'] else 'core-acceptance'
            command = native['commands'][index]
            require(command['cwd'] == str(Path(native['source'])/'heart') and verified_commands[index]['originalGoArgv'] ==
                [str(native_proof.GO), 'tool', 'test2json', '-t', '-p', 'final-engine-'+label,
                 native['environment']['PINKHA_NATIVE_RUN_UNSHARE'], '--net', '--', native['environment']['PINKHA_NATIVE_RUN_PYTHON'],
                 '-B', str(native_proof.OFFLINE), native['binaries'][binary_name]['path'], '-test.v', '-test.count=1',
                 '-test.timeout=540s', '-test.run=^('+'|'.join(methods)+')$'],
                 'all seven fresh native phases use the qualified current binary and original OS isolation')

        require(effective_native_manifest['heart/pb/indexpb/pinkha_torah_space_index.pb.go'] ==
                index_generation['generatedFiles']['pb/indexpb/pinkha_torah_space_index.pb.go'],
                'original standalone index message remains byte-identical')
        for relative in ['pb/runpb/pinkha_native_run.pb.go', 'pb/service/service.pb.go', 'clientlibrary/service/service.pb.go']:
            require(effective_native_manifest['heart/'+relative] == generation['generatedFiles'][relative],
                    'native and Swift account/run generations share the exact canonical boundary')
        result['nativeQualificationReused'] = {'path': str(args.native_receipt), 'sha256': args.native_sha,
            'originalPrimaryStatus': native['status'], 'qualifiedOutcome': qualified_native,
            'readonlyQualifiedSource': {'path': str(NATIVE_ADAPTER), **keep(NATIVE_ADAPTER, NATIVE_ADAPTER_SHA)},
            'verifiedLogicalCommandCount': len(verified_commands), 'originalWrapperCommandRowsUnchanged': True,
            'physicalSource4Manifest': native['sourceManifest'], 'effectiveSourceManifest': native['effectiveSourceManifest'],
            'nativeMethodsReplayed': False, 'newProcesses': 0, 'fullSpaceEvents': 52, 'accountRunEvents': 36,
            'clipboardEvents': 15, 'positiveEmptyDefaultKVEvents': 14, 'effectiveSourceFiles': 4954,
            'actualNewNativeCommands': 16, 'qualifiedCurrentProducerCommands': 19,
            'historicalNormalCommandRowsPreserved': 25, 'retainedMetadataCommandRows': 1, 'newNativePassingEvents': 97,
            'graphQualifiedRetainedNativePassingEvents': 4, 'sourceAuditedSeventhRetainedNativeEvents': 16,
            'historicalPassingEventsPreserved': 96,
            'affectedHistoricalEventsRequalifiedByNative': 92, 'newActualNamespaceProcesses': 14,
            'qualifiedRetainedNamespaceRecords': 2, 'historicalNamespaceRecordsPreserved': 11,
            'originalFailedAttemptReceiptsPreserved': native['originalFailedAttemptReceiptsPreserved'],
            'historicalFixtureCorrections': [FIXED_TEST, CLIPBOARD_TEST, FIXED_TEST],
            'positiveProtocolWitnessSource': native['positiveEmptyDefaultKVSource'],
            'upsertTestCorrection': upsert, 'retainedMetadataProof': native['retainedMetadataProof'],
            'seventhAttemptSourceCompletion': native['seventhAttemptSourceCompletion'],
            'effectiveNativeBuildOverlay': overlay['fileIdentity'], 'torahopsDependencyProof': graph,
            'publicWireSchemaChangedByKVDelta': False, 'actualNineSourceInstallationSHA256': KV_INSTALL_SHA}
        # Only frames from this newly executed synthetic native qualification
        # are read. No original retained-account material is admitted here.
        byte_frames = args.native_receipt.parent/'private/generated-byte-copy/frames'
        core_frames = args.native_receipt.parent/'private/fresh-accounts/frames'
        for folder, proof_key, count in [(byte_frames, 'generatedByteBindingProof', 30),
                                         (core_frames, 'freshNativeBindingProof', 8)]:
            require(folder.resolve() == folder and folder.is_dir() and not folder.is_symlink(), 'physical newly qualified frame directory')
            expected_frames = native[proof_key]['frames']
            frame_names = set()
            descriptor = os.open(folder, os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC)
            try:
                with os.scandir(descriptor) as entries:
                    for entry in entries:
                        source_checkpoint()
                        require(len(frame_names) < count and entry.name not in frame_names,
                                'bounded exact native frame discovery')
                        frame_names.add(entry.name)
            finally:
                os.close(descriptor)
            require(len(expected_frames) == count and frame_names == set(expected_frames),
                    'complete exact fresh-native frame set')
            for name, expected_frame in expected_frames.items():
                require(name == Path(name).name and name.endswith('.pb') and 0 < expected_frame['bytes'] <= 1024*1024 and
                        keep(folder/name) == expected_frame, 'actual native frame bytes retained unchanged')
        require(native['generatedByteBindingProof']['proof']['actualGeneratedByteActivations'] == 1 and
                native['generatedByteBindingProof']['proof']['actualGeneratedByteDispatches'] == 14 and
                native['generatedByteBindingProof']['proof']['priorProcessBindingsRefusedBeforeInvoke'] == 8,
                'actual native source of the interop corpus')
        result['actualNativeFrameCorpus'] = {'byteFrames': str(byte_frames), 'coreFrames': str(core_frames),
            'byteFrameCount': 30, 'coreFrameCount': 8, 'nativeReceiptSHA256': args.native_sha,
            'originalAccountInputs': False, 'appleInvocation': False}
        swift_sources = {relative: entry for relative, entry in run_product['files'].items()
                         if relative.startswith('Modules/ProtobufMessages/Sources/')}
        require(len(swift_sources) == 7, 'exact seven handwritten Swift product files')
        replacements = {'Sources/ProtobufMessages/PinkhaNativeReadLifetime.swift',
                        'Sources/ProtobufMessages/PinkhaHeartCutoverClient.swift'}
        for relative, expected in original_package.items():
            if relative.startswith('Sources/') and relative not in replacements:
                copy_file(reuse.E5/'package'/relative, package/relative, expected)
        for relative, entry in swift_sources.items():
            destination = 'Sources/ProtobufMessages/'+Path(relative).name
            if destination in replacements:
                require(destination in original_package and keep(reuse.E5/'package'/destination) == original_package[destination],
                        'exact original E5 replacement input')
                before_bytes = read_noatime(reuse.E5/'package'/destination, 16*MIB, original_package[destination])
                if destination.endswith('/PinkhaHeartCutoverClient.swift'):
                    require(hashlib.sha256(before_bytes).hexdigest() == 'ccc8251a38939f243873310a0ae757f8336a861da440bc370a7d34452e01a5de' and
                            before_bytes.endswith(b'\n\n') and
                            hashlib.sha256(before_bytes[:-1]).hexdigest() == entry['beforeSHA256'] ==
                            '8e1ada6f785e5a3286c46f2ab88329052c7354e6ba57483ed18f17c4f13739a8',
                            'explicit original E17 to published preimage: exactly one trailing newline removed')
                    result['originalCutoverPreimageBridge'] = {'oldQualifiedSHA256': original_package[destination]['sha256'],
                        'publishedBeforeSHA256': entry['beforeSHA256'], 'removedBytes': 1, 'sourceBodyUnchanged': True}
                else:
                    require(hashlib.sha256(before_bytes).hexdigest() == entry['beforeSHA256'], 'exact original lifetime before-image')
            else:
                require(destination not in original_package, 'new isolated source must not silently replace an original file')
            copy_file(PACKAGE/'overlay'/relative, package/destination, {key: entry[key] for key in ['bytes', 'sha256']})
        index_test = 'swift/PinkhaHeartSpaceIndexClientTests.swift'
        require(index_generation['immutableInputManifest'][str(WIRE/index_test)] == index_handwritten['files'][index_test] and
                scope_manifest['originalEightTests']['sha256'] == index_handwritten['files'][index_test]['sha256'],
                'all eight original index methods remain byte-for-byte unchanged')
        copy_file(WIRE/index_test, package/'Tests/ProtobufMessagesTests/PinkhaHeartSpaceIndexClientTests.swift',
                  index_handwritten['files'][index_test])
        run_test = 'Modules/ProtobufMessages/Tests/ProtobufMessagesTests/PinkhaHeartNativeRunClientTests.swift'
        run_test_expected = {key: run_product['files'][run_test][key] for key in ['bytes', 'sha256']}
        require(scope_manifest['fourteenOwnershipTests']['sha256'] == run_test_expected['sha256'], 'exact14 ownership methods')
        copy_file(PACKAGE/'overlay'/run_test, package/'Tests/ProtobufMessagesTests/PinkhaHeartNativeRunClientTests.swift', run_test_expected)
        interop = scope_manifest['interopSource']
        copy_file(PACKAGE/interop['path'], package/'Tests/ProtobufMessagesTests/PinkhaHeartNativeRunInteropTests.swift',
                  {key: interop[key] for key in ['bytes', 'sha256']})
        for generated_root, receipt, relative in [
            (INDEX_GENERATION, index_generation, 'swift/pinkha_torah_space_index.pb.swift'),
            (GENERATION, generation, 'swift/pinkha_native_run.pb.swift')]:
            copy_file(generated_root/'generated-overlay'/relative,
                      package/'Sources/ProtobufMessages/Protocol'/Path(relative).name, receipt['generatedFiles'][relative])
        # Preserve the original accepted package shape/import/link commands;
        # add only the new capability flag and isolated package display name.
        original_package_text = read_noatime(reuse.E5/'package/Package.swift', 16*MIB,
                                            original_package['Package.swift']).decode('utf-8')
        marker = '.define("PINKHA_NATIVE_T2_AUTHORIZED_READ_V1")'
        require(original_package_text.count(marker) == 2 and
                original_package_text.count('name: "CutoverClientQualification"') == 1,
                'exact original accepted package declaration')
        package_text = original_package_text.replace(marker, marker+', .define("PINKHA_NATIVE_HEART_SPACE_INDEX_V1"), .define("PINKHA_NATIVE_HEART_ACCOUNT_RUN_V1")')
        package_text = package_text.replace('name: "CutoverClientQualification"', 'name: "FinalHeartEngineClientQualification"')
        with (package/'Package.swift').open('x') as stream:
            stream.write(package_text)
        new_package = inventory(package)
        require(len(new_package) == 255 and sum(name.startswith('Sources/') for name in new_package) == 251 and
                sum(name.startswith('Tests/') for name in new_package) == 3, 'exact new client package, original seventeen tests excluded')
        save(root/'package-before.json', new_package)
        result['packageManifest'] = row(root/'package-before.json')
        result['resourceAdmission'] = {path: shutil.disk_usage(path).free for path in ['/', '/mnt/development']}
        require(result['resourceAdmission']['/'] > result['resourcePolicy']['rootAdmissionBytes'] and
                result['resourceAdmission']['/mnt/development'] > result['resourcePolicy']['developmentAdmissionBytes'],
                'fresh Swift23 allocation unavailable')
        reason = observe(); require(reason is None, reason or 'resource admission')
        environment = {key: value for key, value in os.environ.items()
            if not key.startswith(('PINKHA_', 'ANY_', 'SWIFT_', 'SWIFTPM_', 'CLANG_', 'DYLD_', 'LD_')) and key != 'PYTHONOPTIMIZE'}
        environment.update(GIT_OPTIONAL_LOCKS='0', TMPDIR=str(build/'temporary'),
            PINKHA_NATIVE_RUN_BYTE_FRAMES=str(byte_frames), PINKHA_NATIVE_RUN_CORE_FRAMES=str(core_frames),
            PINKHA_NATIVE_RUN_SOURCE_SHA256=native['effectiveSourceManifest']['sha256'],
            SWIFTPM_MODULECACHE_OVERRIDE=str(build/'module-cache'), CLANG_MODULE_CACHE_PATH=str(build/'clang-module-cache'),
            SWIFTCI_USE_LOCAL_DEPS='1', PROTOBUF_NO_PROTOC='1', PYTHONDONTWRITEBYTECODE='1')
        argv = [admission['swiftDriver'], 'test', '--package-path', str(package),
            '--scratch-path', str(build/'swift-build'), '--cache-path', str(build/'swiftpm-cache'),
            '--jobs', '1', '-Xswiftc', '-gnone', '--filter', '(PinkhaHeartSpaceIndexClientTests|PinkhaHeartNativeRunClientTests|PinkhaHeartNativeRunInteropTests)']
        log, _ = owned.run(root/'commands/actual-twentythree-swift-methods', argv, package, environment, 900,
                           observe, save, lambda path: row(path)['sha256'], result['commands'])
        matches = re.findall(r"Test Case '([^']+)' (started|passed|failed|skipped)",
                             read_noatime(log, EVIDENCE_CAP, row(log)).decode('utf-8'))
        starts = [name for name, state in matches if state == 'started']
        passes = [name for name, state in matches if state == 'passed']
        require(sorted(starts) == sorted(METHODS) and sorted(passes) == sorted(METHODS) and
                not any(state in ['failed', 'skipped'] for _, state in matches), 'all23 exact XCTest methods, zero skipped')
        result.update(status='PASS_TWENTYTHREE_ACTUAL_FINAL_SWIFT_OWNER_PROTOCOL_AND_NATIVE_FRAME_METHODS_NOT_APPLE',
                      methods=sorted(METHODS), skips=0, actualOriginalLog=row(log),
                      originalE5AcceptanceSHA256=reuse.E5_SHA, generatedWireReceiptSHA256=args.generation_sha,
                      originalIndexWireReceiptSHA256=INDEX_GENERATION_SHA, actualNativeFrameInterop=True,
                      methodScopes=scope_manifest['scopeMethods'], canonicalNativeQualificationSHA256=args.native_sha)
    except BaseException as error:
        result['errors'].append({'type': type(error).__name__, 'message': str(error)})
    finally:
        if owned is not None:
            try:
                owned.ignore_interrupts()
            except BaseException as error:
                result['completionErrors'].append({'type': type(error).__name__, 'message': 'final interrupt fence: '+str(error)})
        result['allOwnedGroupsPositivelyAbsent'] = all(process.get('processGroupAbsent') is True for process in result['commands'])
        final_began = time.monotonic()
        _lifecycle_deadline = min(began+1290, final_began+90)
        try:
            if historical_custody is not None:
                def historical_final_guard():
                    require(time.monotonic()-final_began < 90, 'bounded final historical custody verification')
                    reason = observe(final=True)
                    require(reason is None, reason or 'unchanged final Swift custody resource guard')
                result['historicalBinaryCustodyInputsUnchanged'] = historical_custody.validate_after(historical_final_guard)
            for path, expected in immutable.items():
                require(time.monotonic()-final_began < 90, 'bounded final immutable input verification')
                require(row(Path(path)) == expected, 'immutable input changed: '+path)
                if path in native_control_metadata:
                    require(metadata(Path(path).lstat()) == native_control_metadata[path],
                            'all eleven original Native11 control fields remain exact after Swift')
            if admission is not None:
                def final_producer_guard():
                    require(time.monotonic()-final_began < 90, 'bounded final dependency verification')
                    reason = observe(final=True)
                    require(reason is None, reason or 'final current producer resource guard')
                historical_after = reuse.validate_after(admission, final_producer_guard)
                save(root/'historical-build-planning-observations-after.json', historical_after)
                result['allActualDependencyInputsUnchanged'] = True
            if original_package is not None:
                require(inventory(reuse.E5/'package') == original_package, 'accepted original E5 package changed')
                result['originalE5SourcePackageUnchanged'] = True
            if new_package is not None:
                require(inventory(package) == new_package, 'new client source changed during qualification')
                result['newClientSourcePackageUnchanged'] = True
            require(time.monotonic()-final_began < 90, 'bounded final source and producer verification')
            reason = observe(final=True); require(reason is None, reason or 'final resource guard')
            if result['status'].startswith('PASS_'):
                require(len(result['commands']) == 1 and result['allOwnedGroupsPositivelyAbsent'] and
                        all(process['exitCode'] == 0 and not process['forcedCleanup'] and not process['cleanupErrors']
                            for process in result['commands']), 'one normally completed owned XCTest command')
            result['allRecordedInputsUnchanged'] = True
        except BaseException as error:
            result['completionErrors'].append({'type': type(error).__name__, 'message': str(error)})
        if result['errors'] or result['completionErrors']:
            result['status'] = 'FAIL'
        result['immutableInputManifest'] = immutable
        try:
            result['seconds'] = round(time.monotonic()-began, 3)
            result['completedUTC'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
            result['freeAfter'] = {path: shutil.disk_usage(path).free for path in ['/', '/mnt/development']}
        except BaseException as error:
            result['completionErrors'].append({'type': type(error).__name__, 'message': 'final observation: '+str(error)})
            result['status'] = 'FAIL'
        if owned_root:
            try:
                terminal_gate = persist_terminal()
                receipt_retained = True
            except BaseException as error:
                result['completionErrors'].append({'type': type(error).__name__,
                    'message': 'qualified terminal retention: '+str(error)})
                result['status'] = 'FAIL'
                terminal_gate = None
                try:
                    result['terminalRetentionFailure'] = retain_terminal_failure(error)
                except BaseException as secondary:
                    result['completionErrors'].append({'type': type(secondary).__name__,
                        'message': 'bounded terminal failure retention: '+str(secondary)})
    final_status = terminal_gate['status'] if terminal_gate is not None else 'FAIL'
    summary = {'schema': 'pinkha-swift23-native11-qualified-controller-stdout-v1',
        'status': final_status, 'receipt': str(root/'receipt.json') if receipt_retained else None,
        'errors': result['errors'], 'completionErrors': result['completionErrors'],
        'ownedOutputCreated': owned_root, 'ownedBuildCreated': owned_build,
        'allOwnedGroupsPositivelyAbsent': result['allOwnedGroupsPositivelyAbsent'],
        'terminalGate': terminal_gate, 'primaryReceiptAloneIsAcceptance': False,
        'terminalRetentionFailure': result.get('terminalRetentionFailure')}
    summary_raw = json.dumps(summary, sort_keys=True, allow_nan=False)
    require(len(summary_raw.encode()) <= 65536, 'bounded complete final Swift controller stdout')
    print(summary_raw, flush=True)
    return 0 if final_status.startswith('PASS_') and terminal_gate['terminalReceiptQualified'] is True else 1


if __name__ == '__main__':
    raise SystemExit(main())
