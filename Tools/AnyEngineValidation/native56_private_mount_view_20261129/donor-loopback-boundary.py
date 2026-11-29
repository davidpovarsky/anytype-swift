#!/usr/bin/env python3
"""One of four fixed native56 commands in a new only-loopback network namespace.

Source-only until its separate owner, metadata, inputs and runtime policy are
reviewed and admitted. The unchanged f9 caller owns the process group, resources,
whole source/tool/model identities, logs and final acceptance. This wrapper adds
no filesystem sandbox, cache release or native authority. The private source
copy and both original module contexts must be admitted by the parent first.
"""
import ctypes
import errno
import fcntl
import hashlib
import ipaddress
import json
import os
from pathlib import Path, PurePosixPath
import re
import signal
import socket
import stat
import struct
import sys
import time

OUTPUT = Path('/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-runtime1')
SOURCES = {'ANY': OUTPUT/'source', 'SDK': OUTPUT/'source'/'.runtime-artifacts'/'sdk-source'}
SOURCE = None
RECEIPT = None
LIBRARY = Path('/usr/lib/aarch64-linux-gnu/libseccomp.so.2.5.5')
LIBRARY_SHA256 = '3d128123b494ca9e88f3c237b0912397145af1754e86ea99f460af6857441f19'
CACHE = '/mnt/development/projects/caches/pinkha-w1-t2-go-cache-20261127'
COMMANDS = json.loads("{\"sdk-object34\":{\"moduleContext\":\"SDK\",\"package\":\"github.com/anyproto/any-sync-sdk/internal/object\",\"runRegexp\":\"^(TestStructuralEditorEpochSignedReservationAndCurrentProjection|TestStructuralEditorEpochLostAppendReplyRetainsFirstEnvelope|TestStructuralEditorEpochColdReaderUsesHistoricalAuthority|TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar|TestStructuralEditorEpochAndGroupsRefuseGenericMutationRoutes|TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch|TestStructuralEditorNativeGroupsKeepSemanticLineageThroughInverse|TestStructuralEditorNativeSemanticVetoRejectsWholeSignedGroup|TestStructuralEditorNativeHeaderBodyAndEpochMustAgree|TestStructuralEditorNativeCompressedGroupRefusesBeforeCodec|TestStructuralEditorNativePermanentDeleteStillWins|TestStructuralEditorNativeSnapshotGroupEnvelopeIsRefused|TestStructuralEditorNativeGroupNonrootSnapshotBaseIsRefused|TestStructuralEditorInverseSourceOwnsExactReceiptWithoutLocalWriter|TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects)$\",\"parents\":15,\"children\":19},\"sdk-crdt13\":{\"moduleContext\":\"SDK\",\"package\":\"github.com/anyproto/any-sync-sdk/internal/crdt\",\"runRegexp\":\"^(TestEditorReplayProjectionCannotAdoptReadAheadCachePosition|TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata|TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger|TestEditorReplayProjectionExactFloat64MetadataBoundary|TestEditorLifecycleRefusesUnsupportedHistoricalCounterDomain)$\",\"parents\":5,\"children\":8},\"any-editor6\":{\"moduleContext\":\"ANY\",\"package\":\"github.com/anyproto/any/internal/editor\",\"runRegexp\":\"^(TestStructuralLegacyReplayUsesActualStatelessEditor)$\",\"parents\":1,\"children\":5},\"any-migrationnative3\":{\"moduleContext\":\"ANY\",\"package\":\"github.com/anyproto/any/internal/pinkha/migrationnative\",\"runRegexp\":\"^(TestStructuralEditorInverseServiceBuildsDurableUndoRedoAcrossColdStore|TestStructuralEditorInverseServiceKeepsReceiptGuardsAndPreservesNewerField|TestStructuralEditorInverseServiceCannotRestorePermanentNativeTarget)$\",\"parents\":3,\"children\":0}}")
TAIL = None
CLONE_NEWNET = 0x40000000
SECURE_BITS = 0xEF  # NOROOT, NO_SETUID_FIXUP and NO_AMBIENT_RAISE, all locks; KEEP_CAPS off.
NAMESPACE_BITS = (0x80, 0x20000, 0x2000000, 0x4000000,
                  0x8000000, 0x10000000, 0x20000000, 0x40000000)
DENY_SYSCALLS = (
    'setns', 'unshare', 'mount', 'umount2', 'move_mount', 'open_tree',
    'fsopen', 'fsconfig', 'fsmount', 'fspick', 'mount_setattr',
    'ptrace', 'process_vm_readv', 'process_vm_writev', 'pidfd_getfd',
    'open_by_handle_at', 'bpf', 'io_uring_setup', 'io_uring_enter',
    'io_uring_register', 'capset', 'setsid', 'setpgid',
)
RULE_COUNT = 109
RULE_SHA256 = 'fd40bf0af597b39519f87243ca03767475e873e608354bb8058bd67a65c8b4a3'
SETUP_SECONDS = 10
MAX_PROC_BYTES = 32768
MAX_RECEIPT_BYTES = 32768
SIGNALS = {signal.SIGALRM, signal.SIGTERM, signal.SIGINT}
FDS = []
SOCKETS = []
DEADLINE = None


def require(value, message):
    if not value:
        raise RuntimeError(message)


def check_time():
    require(DEADLINE is not None and time.monotonic() < DEADLINE,
            'loopback policy setup deadline')


def interrupted(number, _frame):
    raise RuntimeError('loopback setup interrupted by signal '+str(number))


def acquired_fd(operation):
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, SIGNALS)
    try:
        fd = operation()
        FDS.append(fd)
        os.set_inheritable(fd, False)
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)
    return fd


def close_fd(fd):
    if fd in FDS:
        try:
            os.close(fd)
        finally:
            FDS.remove(fd)


def owned_socket(family, kind, protocol=0):
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, SIGNALS)
    try:
        value = socket.socket(family, kind, protocol)
        SOCKETS.append(value)
        value.set_inheritable(False)
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)
    value.settimeout(0.5)
    return value


def close_sockets():
    errors = []
    for value in reversed(SOCKETS):
        try:
            value.close()
        except Exception as exc:
            errors.append(type(exc).__name__)
    SOCKETS.clear()
    require(not errors, 'owned policy socket close: '+','.join(errors))


def close_fds(keep=()):
    errors = []
    for fd in list(reversed(FDS)):
        if fd in keep:
            continue
        try:
            close_fd(fd)
        except Exception as exc:
            errors.append(type(exc).__name__)
    require(not errors, 'owned policy descriptor close: '+','.join(errors))


def bounded_names(path, maximum):
    result = []
    with os.scandir(path) as iterator:
        for item in iterator:
            check_time()
            require(len(result) < maximum, 'bounded self metadata membership')
            result.append(item.name)
    return result


def self_fds():
    values = []
    for name in bounded_names('/proc/self/fd', 64):
        require(name.isdecimal(), 'numeric self descriptor')
        fd = int(name)
        try:
            os.fstat(fd)
        except OSError as exc:
            require(exc.errno == errno.EBADF, 'self descriptor lookup')
        else:
            values.append(fd)
    return sorted(values)


def no_inherited_descriptors():
    observed = self_fds()
    for fd in observed:
        if fd > 2:
            os.close(fd)
    require(self_fds() == [0, 1, 2], 'only stdin/stdout/stderr inherited')
    standard = []
    for fd in (0, 1, 2):
        st = os.fstat(fd)
        target = os.readlink('/proc/self/fd/'+str(fd))
        require(len(target) <= 4096, 'bounded standard descriptor target')
        null_device = stat.S_ISCHR(st.st_mode) and st.st_rdev == os.makedev(1, 3) and target == '/dev/null'
        if fd == 0:
            require(null_device, 'f9 stdin is exactly the null device')
        else:
            require(stat.S_ISREG(st.st_mode) and st.st_uid == 0 and st.st_nlink == 1 and
                    target.startswith(str(OUTPUT)+'/') and target.endswith('/original.log'),
                    'f9 stdout/stderr are its owned regular original.log, never a socket/namespace/device handle')
        standard.append({'fd': fd, 'mode': st.st_mode, 'target': target})
    first, second = os.fstat(1), os.fstat(2)
    require((first.st_dev, first.st_ino) == (second.st_dev, second.st_ino),
            'f9 stderr is the same owned log as stdout')
    return {'observedDescriptorCount': len(observed),
            'closedAboveStderr': len([fd for fd in observed if fd > 2]),
            'remaining': standard, 'noInheritedNetworkOrNamespaceDescriptors': True}


def physical_open(path, leaf_flags, mode=0o600):
    path = Path(path)
    require(path.is_absolute() and str(PurePosixPath(str(path))) == str(path) and
            '..' not in path.parts and '\\' not in str(path),
            'closed absolute physical path')
    directory = acquired_fd(lambda: os.open('/', os.O_PATH | os.O_DIRECTORY | os.O_CLOEXEC))
    try:
        for component in path.parts[1:-1]:
            next_fd = acquired_fd(lambda component=component:
                os.open(component, os.O_PATH | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
                        dir_fd=directory))
            close_fd(directory)
            directory = next_fd
        return acquired_fd(lambda: os.open(path.name, leaf_flags | os.O_NOFOLLOW |
                                          os.O_CLOEXEC, mode, dir_fd=directory))
    finally:
        close_fd(directory)


def identity(st):
    return [st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid, st.st_nlink,
            st.st_size, st.st_mtime_ns, st.st_ctime_ns]


def directory_identity(fd):
    st = os.fstat(fd)
    require(stat.S_ISDIR(st.st_mode) and st.st_uid == 0 and
            stat.S_IMODE(st.st_mode) == 0o700, 'owned private directory')
    return [st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid]


def hash_file(path, count, wanted, maximum):
    require(type(count) is int and 0 < count <= maximum and
            re.fullmatch('[0-9a-f]{64}', wanted) is not None, 'mandatory exact input pin')
    fd = physical_open(path, os.O_RDONLY | os.O_NOATIME)
    before = os.fstat(fd)
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and
            before.st_size == count and not (stat.S_IMODE(before.st_mode) & 0o6022),
            'regular exact nonwritable pinned executable/library')
    digest = hashlib.sha256()
    size = 0
    first = b''
    while True:
        check_time()
        part = os.read(fd, min(65536, count-size+1))
        if not part:
            break
        if not first:
            first = part[:4]
        size += len(part)
        require(size <= count, 'exact whole input length')
        digest.update(part)
    after = os.fstat(fd)
    require(size == count and digest.hexdigest() == wanted and first == b'\x7fELF' and
            identity(after) == identity(before) and after.st_atime_ns == before.st_atime_ns,
            'fresh whole ELF hash and unchanged descriptor identity')
    return fd, {'path': str(path), 'bytes': size, 'sha256': wanted,
                'identity': identity(after), 'atimeNSBeforeLoad': after.st_atime_ns}


def proc_read(path):
    fd = acquired_fd(lambda: os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC))
    try:
        value = bytearray()
        while True:
            check_time()
            part = os.read(fd, min(4096, MAX_PROC_BYTES-len(value)+1))
            if not part:
                break
            value.extend(part)
            require(len(value) <= MAX_PROC_BYTES, 'bounded self proc metadata')
        return value.decode('ascii')
    finally:
        close_fd(fd)


def namespace_ids():
    return {name: [os.stat('/proc/self/ns/'+name).st_dev,
                   os.stat('/proc/self/ns/'+name).st_ino]
            for name in ('net', 'user', 'mnt', 'pid', 'ipc', 'uts', 'cgroup')}


def status_fields():
    raw = proc_read('/proc/self/status')
    rows = dict(line.split(':', 1) for line in raw.splitlines() if ':' in line)
    return {name: rows[name].strip() for name in
            ('CapInh', 'CapPrm', 'CapEff', 'CapBnd', 'CapAmb',
             'NoNewPrivs', 'Seccomp', 'Seccomp_filters')}


def network_snapshot():
    require(socket.if_nameindex() == [(1, 'lo')], 'fresh namespace has exactly loopback')
    control = owned_socket(socket.AF_INET, socket.SOCK_DGRAM)
    buffer = bytearray(struct.pack('16sH22x', b'lo', 0))
    require(len(buffer) == 40 and struct.calcsize('P') == 8, '64-bit Linux ifreq layout')
    fcntl.ioctl(control.fileno(), 0x8913, buffer, True)  # SIOCGIFFLAGS
    flags = struct.unpack_from('H', buffer, 16)[0]
    require(flags & 1 and flags & 8, 'loopback is up and is a loopback device')
    control.close()
    stable_v4, stable_v6 = [], []
    v4 = proc_read('/proc/self/net/route')
    for line in v4.splitlines()[1:]:
        fields = line.split()
        require(len(fields) == 11 and fields[0] == 'lo' and int(fields[2], 16) == 0,
                'IPv4 routes are local and have no gateway')
        destination = ipaddress.IPv4Address(int(fields[1], 16).to_bytes(4, 'little'))
        mask = ipaddress.IPv4Address(int(fields[7], 16).to_bytes(4, 'little'))
        route = ipaddress.IPv4Network((str(destination), str(mask)), strict=False)
        require(route.subnet_of(ipaddress.IPv4Network('127.0.0.0/8')),
                'no non-loopback IPv4 route')
        stable_v4.append([fields[i] for i in (0, 1, 2, 3, 6, 7, 8, 9, 10)])
    v6 = proc_read('/proc/self/net/ipv6_route')
    for line in v6.splitlines():
        fields = line.split()
        require(len(fields) == 10 and fields[9] == 'lo' and
                int(fields[2], 16) == int(fields[3], 16) == int(fields[4], 16) == 0,
                'IPv6 routes are local, without source-specific route or gateway')
        destination, prefix, route_flags = int(fields[0], 16), int(fields[1], 16), int(fields[8], 16)
        require((destination == 1 and prefix == 128) or
                (destination == 0 and prefix == 0 and route_flags & 0x200),
                'only IPv6 loopback or kernel unreachable sentinel route')
        stable_v6.append([fields[i] for i in (0, 1, 2, 3, 4, 5, 8, 9)])
    addresses = proc_read('/proc/self/net/if_inet6')
    for line in addresses.splitlines():
        fields = line.split()
        require(len(fields) == 6 and int(fields[0], 16) == 1 and fields[5] == 'lo' and
                int(fields[2], 16) == 128, 'only the IPv6 loopback address')
    return {'interfaces': [[1, 'lo']], 'flags': flags,
            'ipv4RoutesRaw': v4, 'ipv6RoutesRaw': v6, 'ipv6Addresses': addresses,
            'stableTopology': {'ipv4': sorted(stable_v4), 'ipv6': sorted(stable_v6),
                               'ipv6Addresses': sorted(addresses.splitlines())}}


class CapHeader(ctypes.Structure):
    _fields_ = [('version', ctypes.c_uint32), ('pid', ctypes.c_int)]


class CapData(ctypes.Structure):
    _fields_ = [('effective', ctypes.c_uint32), ('permitted', ctypes.c_uint32),
                ('inheritable', ctypes.c_uint32)]


class Comparison(ctypes.Structure):
    _fields_ = [('arg', ctypes.c_uint), ('op', ctypes.c_int),
                ('datum_a', ctypes.c_uint64), ('datum_b', ctypes.c_uint64)]


class SeccompVersion(ctypes.Structure):
    _fields_ = [('major', ctypes.c_uint), ('minor', ctypes.c_uint), ('micro', ctypes.c_uint)]


def checked_zero(value, label):
    require(value == 0, label+' errno='+str(ctypes.get_errno()))


def libc_interface():
    value = ctypes.CDLL(None, use_errno=True)
    value.unshare.argtypes = [ctypes.c_int]
    value.unshare.restype = ctypes.c_int
    value.setns.argtypes = [ctypes.c_int, ctypes.c_int]
    value.setns.restype = ctypes.c_int
    value.prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong,
                           ctypes.c_ulong, ctypes.c_ulong]
    value.prctl.restype = ctypes.c_int
    value.capset.argtypes = [ctypes.POINTER(CapHeader), ctypes.POINTER(CapData)]
    value.capset.restype = ctypes.c_int
    value.capget.argtypes = [ctypes.POINTER(CapHeader), ctypes.POINTER(CapData)]
    value.capget.restype = ctypes.c_int
    value.syscall.restype = ctypes.c_long
    return value


def restrict_capabilities(libc):
    checked_zero(libc.prctl(38, 1, 0, 0, 0), 'set no_new_privs')
    checked_zero(libc.prctl(47, 4, 0, 0, 0), 'clear ambient capabilities')
    checked_zero(libc.prctl(28, SECURE_BITS, 0, 0, 0), 'lock root/UID/ambient securebits')
    supported = []
    unsupported_seen = False
    for capability in range(65):
        check_time()
        ctypes.set_errno(0)
        present = libc.prctl(23, capability, 0, 0, 0)
        if present == -1:
            require(ctypes.get_errno() == errno.EINVAL, 'capability bounding query')
            unsupported_seen = True
            continue
        require(not unsupported_seen and capability < 64 and present in (0, 1),
                'known contiguous 64-bit capability ABI')
        supported.append(capability)
        checked_zero(libc.prctl(24, capability, 0, 0, 0), 'drop capability bounding bit')
    require(supported and unsupported_seen, 'complete bounded capability enumeration')
    header = CapHeader(0x20080522, 0)
    data = (CapData*2)()
    checked_zero(libc.capset(ctypes.byref(header), data), 'clear all three capability sets')
    checked_zero(libc.capget(ctypes.byref(header), data), 'read cleared capability sets')
    require(all(row.effective == row.permitted == row.inheritable == 0 for row in data) and
            libc.prctl(27, 0, 0, 0, 0) == SECURE_BITS and
            libc.prctl(39, 0, 0, 0, 0) == 1, 'irreversible capability and privilege constraints')
    return supported


def load_filter(library_fd):
    library = ctypes.CDLL('/proc/self/fd/'+str(library_fd), use_errno=True)
    library.seccomp_version.restype = ctypes.POINTER(SeccompVersion)
    version = library.seccomp_version().contents
    require((version.major, version.minor, version.micro) == (2, 5, 5), 'pinned libseccomp version')
    library.seccomp_arch_native.restype = ctypes.c_uint32
    require(library.seccomp_arch_native() == 0xC00000B7, 'native aarch64 seccomp architecture')
    library.seccomp_init.argtypes = [ctypes.c_uint32]
    library.seccomp_init.restype = ctypes.c_void_p
    library.seccomp_attr_set.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint32]
    library.seccomp_attr_set.restype = ctypes.c_int
    library.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
    library.seccomp_syscall_resolve_name.restype = ctypes.c_int
    library.seccomp_rule_add_exact_array.argtypes = [ctypes.c_void_p, ctypes.c_uint32,
        ctypes.c_int, ctypes.c_uint, ctypes.POINTER(Comparison)]
    library.seccomp_rule_add_exact_array.restype = ctypes.c_int
    library.seccomp_load.argtypes = [ctypes.c_void_p]
    library.seccomp_load.restype = ctypes.c_int
    library.seccomp_release.argtypes = [ctypes.c_void_p]
    library.seccomp_release.restype = None
    context = library.seccomp_init(0x7FFF0000)
    require(context, 'new seccomp filter context')
    numbers, rules = {}, []
    try:
        for attribute, value in ((2, 0x80000000), (3, 1), (4, 1)):
            require(library.seccomp_attr_set(context, attribute, value) == 0,
                    'exact fail-closed seccomp attributes')
        def add(name, error=errno.EPERM, comparisons=()):
            number = library.seccomp_syscall_resolve_name(name.encode('ascii'))
            require(number >= 0, 'required native syscall is named by pinned libseccomp: '+name)
            numbers[name] = number
            array = (Comparison*len(comparisons))(*(Comparison(*row) for row in comparisons))
            require(library.seccomp_rule_add_exact_array(context, 0x00050000 | error,
                    number, len(comparisons), array) == 0, 'exact syscall restriction '+name)
            rules.append({'syscall': name, 'errno': error, 'comparisons': list(comparisons)})
        for name in DENY_SYSCALLS:
            add(name)
        add('clone3', errno.ENOSYS)  # Old clone remains usable without namespace flags.
        for bit in NAMESPACE_BITS:
            add('clone', comparisons=((0, 7, bit, bit),))
        # socket() admits only INET, INET6 and ROUTE netlink in this new namespace.
        for family in range(17):
            if family not in (socket.AF_INET, socket.AF_INET6, socket.AF_NETLINK):
                add('socket', comparisons=((0, 4, family, 0),))
        add('socket', comparisons=((0, 5, 17, 0),))
        for family in (socket.AF_INET, socket.AF_INET6):
            for kind in range(16):
                if kind not in (socket.SOCK_STREAM, socket.SOCK_DGRAM):
                    add('socket', comparisons=((0, 4, family, 0), (1, 7, 0xF, kind)))
            for protocol in range(18):
                if protocol not in (0, socket.IPPROTO_TCP, socket.IPPROTO_UDP):
                    add('socket', comparisons=((0, 4, family, 0), (2, 4, protocol, 0)))
            add('socket', comparisons=((0, 4, family, 0), (2, 5, 18, 0)))
        add('socket', comparisons=((0, 4, socket.AF_NETLINK, 0), (2, 1, 0, 0)))
        # A UNIX datagram pair could reconnect to a host pathname. Deny it too.
        add('socketpair')
        serialized = json.dumps(rules, sort_keys=True, separators=(',', ':')).encode('ascii')
        require(len(rules) == RULE_COUNT and hashlib.sha256(serialized).hexdigest() == RULE_SHA256,
                'complete fixed syscall policy before installation')
        require(library.seccomp_load(context) == 0, 'install inherited exact seccomp filter')
    finally:
        library.seccomp_release(context)
    return library, numbers, rules


def expect_errno(label, action, wanted):
    check_time()
    try:
        value = action()
    except OSError as exc:
        require(exc.errno == wanted, label+' unexpected errno '+str(exc.errno))
        return {'control': label, 'errno': exc.errno, 'passed': True}
    if isinstance(value, socket.socket):
        value.close()
    raise RuntimeError(label+' unexpectedly permitted')


def native_errno(label, action, wanted):
    check_time()
    ctypes.set_errno(0)
    result = action()
    require(result == -1 and ctypes.get_errno() == wanted,
            label+' native negative control rc='+str(result)+' errno='+str(ctypes.get_errno()))
    return {'control': label, 'errno': wanted, 'passed': True}


def receive_exact(value, count):
    result = bytearray()
    while len(result) < count:
        check_time()
        part = value.recv(count-len(result))
        require(part, 'loopback TCP did not close before exact bytes')
        result.extend(part)
    return bytes(result)


def loopback_controls():
    results = []
    for family, address in ((socket.AF_INET, '127.0.0.1'), (socket.AF_INET6, '::1')):
        tcp = owned_socket(family, socket.SOCK_STREAM)
        tcp.bind((address, 0))
        tcp.listen(1)
        client = owned_socket(family, socket.SOCK_STREAM)
        client.connect(tcp.getsockname())
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, SIGNALS)
        try:
            accepted, _ = tcp.accept()
            SOCKETS.append(accepted)
            accepted.set_inheritable(False)
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
        accepted.settimeout(0.5)
        client.sendall(b'C16')
        require(receive_exact(accepted, 3) == b'C16', 'positive loopback TCP bytes')
        accepted.sendall(b'ACK')
        require(receive_exact(client, 3) == b'ACK', 'positive loopback TCP acknowledgment')
        udp = owned_socket(family, socket.SOCK_DGRAM)
        udp.bind((address, 0))
        sender = owned_socket(family, socket.SOCK_DGRAM)
        require(sender.sendto(b'C16', udp.getsockname()) == 3 and
                udp.recvfrom(4)[0] == b'C16', 'positive loopback UDP bytes')
        results.append({'family': family, 'tcpRoundTrip': True, 'udpReceived': True})
        close_sockets()
    return results


def negative_controls(libc, numbers):
    results = []
    for family, address in ((socket.AF_INET, '198.51.100.1'),
                            (socket.AF_INET6, '2001:db8::1')):
        tcp = owned_socket(family, socket.SOCK_STREAM)
        results.append(expect_errno('non-loopback-tcp-'+str(family),
            lambda: tcp.connect((address, 9)), errno.ENETUNREACH))
        udp = owned_socket(family, socket.SOCK_DGRAM)
        results.append(expect_errno('non-loopback-udp-'+str(family),
            lambda: udp.sendto(b'C16', (address, 9)), errno.ENETUNREACH))
        close_sockets()
    for name, family, kind in (('unix', 1, socket.SOCK_STREAM),
                              ('packet', 17, socket.SOCK_RAW),
                              ('vsock', 40, socket.SOCK_STREAM),
                              ('raw-ipv4', 2, socket.SOCK_RAW)):
        results.append(expect_errno('socket-'+name,
            lambda family=family, kind=kind: owned_socket(family, kind), errno.EPERM))
    results.append(native_errno('socketpair-invalid-result-pointer',
        lambda: libc.syscall(ctypes.c_long(numbers['socketpair']), ctypes.c_ulong(1),
            ctypes.c_ulong(2), ctypes.c_ulong(0), ctypes.c_ulong(0),
            ctypes.c_ulong(0), ctypes.c_ulong(0)), errno.EPERM))
    results.append(native_errno('setns-invalid-fd',
        lambda: libc.setns(-1, CLONE_NEWNET), errno.EPERM))
    results.append(native_errno('unshare-zero',
        lambda: libc.unshare(0), errno.EPERM))
    for name, wanted in (('clone3', errno.ENOSYS), ('io_uring_setup', errno.EPERM),
                         ('pidfd_getfd', errno.EPERM)):
        results.append(native_errno(name+'-invalid-arguments',
            lambda name=name: libc.syscall(ctypes.c_long(numbers[name]),
                ctypes.c_ulong(0), ctypes.c_ulong(0), ctypes.c_ulong(0),
                ctypes.c_ulong(0), ctypes.c_ulong(0), ctypes.c_ulong(0)), wanted))
    return results


def write_receipt(parent_fd, expected_parent, value):
    raw = (json.dumps(value, sort_keys=True, indent=2)+'\n').encode('utf-8')
    require(len(raw) <= MAX_RECEIPT_BYTES, 'bounded immutable policy receipt')
    require(directory_identity(parent_fd) == expected_parent, 'retained output directory identity')
    named_parent = physical_open(OUTPUT, os.O_PATH | os.O_DIRECTORY)
    try:
        require(directory_identity(named_parent) == expected_parent,
                'same nofollow named output directory before receipt creation')
    finally:
        close_fd(named_parent)
    fd = None
    try:
        fd = acquired_fd(lambda: os.open(RECEIPT.name, os.O_WRONLY | os.O_CREAT |
            os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600, dir_fd=parent_fd))
        st = os.fstat(fd)
        require(stat.S_ISREG(st.st_mode) and st.st_uid == 0 and st.st_nlink == 1 and
                stat.S_IMODE(st.st_mode) == 0o600, 'new owned policy receipt')
        position = 0
        while position < len(raw):
            check_time()
            count = os.write(fd, raw[position:])
            require(count > 0, 'receipt write progress')
            position += count
        os.fsync(fd)
        os.fsync(parent_fd)
        require(os.fstat(fd).st_size == len(raw) and
                identity(os.stat(RECEIPT.name, dir_fd=parent_fd, follow_symlinks=False)) ==
                identity(os.fstat(fd)), 'named exact policy receipt')
    finally:
        if fd is not None:
            close_fd(fd)


def main():
    global DEADLINE, SOURCE, RECEIPT, TAIL
    require(sys.platform == 'linux' and os.uname().machine == 'aarch64' and
            sys.byteorder == 'little' and struct.calcsize('P') == 8 and sys.flags.isolated == 1 and
            sys.dont_write_bytecode and
            (socket.AF_INET, socket.AF_INET6, socket.AF_NETLINK, socket.SOCK_STREAM,
             socket.SOCK_DGRAM, socket.SOCK_RAW, socket.IPPROTO_TCP, socket.IPPROTO_UDP) ==
            (2, 10, 16, 1, 2, 3, 6, 17), 'pinned isolated aarch64 Python invocation and socket ABI')
    require(len(sys.argv) == 23 and sys.argv[1] == '--driver-bytes' and
            sys.argv[3] == '--driver-sha256' and sys.argv[5] == '--command' and
            sys.argv[6] in COMMANDS and sys.argv[7] == '--receipt' and
            sys.argv[9] == '--exec',
            'mandatory closed driver pin, current command, receipt and exec interface')
    command_id = sys.argv[6]
    spec = COMMANDS[command_id]
    SOURCE = SOURCES[spec['moduleContext']]
    RECEIPT = OUTPUT/('loopback-'+command_id+'.json')
    TAIL = ['test', '-json', '-x', '-work', '-count=1', '-p', '2', '-parallel=1',
            '-timeout=420s', '-run', spec['runRegexp'], spec['package']]
    count_text, wanted, driver = sys.argv[2], sys.argv[4], sys.argv[10]
    require(re.fullmatch('[1-9][0-9]{0,8}', count_text) is not None and
            Path(driver).is_absolute() and Path(driver).name == 'go' and
            sys.argv[8] == str(RECEIPT) and sys.argv[11:] == TAIL,
            'one exact admitted Go driver and native56 command argv')
    driver_count = int(count_text)
    require(os.getcwd() == str(SOURCE) and os.geteuid() == os.getuid() == 0 and
            os.getpid() == os.getpgrp() == os.getsid(0), 'existing sole f9 child group and source CWD')
    required_environment = {
        'GOTOOLCHAIN': 'local', 'GOPROXY': 'off', 'GOSUMDB': 'off', 'GOWORK': 'off',
        'GOFLAGS': '-mod=readonly', 'GOCACHE': CACHE, 'GOMODCACHE': '/root/go/pkg/mod',
        'TMPDIR': str(OUTPUT/'fixtures'), 'GOTMPDIR': str(OUTPUT/'temporary'),
        'CGO_ENABLED': '1', 'GOMAXPROCS': '2', 'GOMEMLIMIT': '1GiB',
        'PINKHA_FRESH_FILES_FIXTURE_ROOT': str(OUTPUT/'fixtures')}
    require(len(os.environ) <= 256 and sum(len(key)+len(value) for key, value in os.environ.items()) <= 65536 and
            all(os.environ.get(key) == value for key, value in required_environment.items()) and
            not any(key.startswith(('LD_', 'DYLD_', 'PYTHONPATH', 'PYTHONHOME')) or
                    key.lower().endswith('_proxy') for key in os.environ),
            'closed no-download fixture environment without loader/proxy injection')
    require(os.execve in os.supports_fd and signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0) and
            not signal.pthread_sigmask(signal.SIG_BLOCK, []), 'fd exec and unmasked fresh setup timer')
    DEADLINE = time.monotonic()+SETUP_SECONDS
    previous_handlers = {number: signal.getsignal(number) for number in SIGNALS}
    for number in SIGNALS:
        signal.signal(number, interrupted)
    signal.setitimer(signal.ITIMER_REAL, SETUP_SECONDS)
    try:
        inherited = no_inherited_descriptors()
        require(bounded_names('/proc/self/task', 2) == [str(os.getpid())], 'single-thread setup')
        driver_fd, driver_pin = hash_file(driver, driver_count, wanted, 128*1024**2)
        library_fd = physical_open(LIBRARY, os.O_RDONLY | os.O_NOATIME)
        library_size = os.fstat(library_fd).st_size
        close_fd(library_fd)
        library_fd, library_pin = hash_file(LIBRARY, library_size, LIBRARY_SHA256, 8*1024**2)
        output_fd = physical_open(OUTPUT, os.O_RDONLY | os.O_DIRECTORY | os.O_NOATIME)
        output_identity = directory_identity(output_fd)
        for path in (SOURCE, OUTPUT/'fixtures', OUTPUT/'temporary'):
            fd = physical_open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOATIME)
            directory_identity(fd)
            close_fd(fd)
        try:
            os.stat(RECEIPT.name, dir_fd=output_fd, follow_symlinks=False)
        except FileNotFoundError:
            pass
        else:
            raise RuntimeError('immutable policy receipt already exists')
        before_namespaces = namespace_ids()
        before_status = status_fields()
        libc = libc_interface()
        checked_zero(libc.unshare(CLONE_NEWNET), 'create child-only network namespace')
        after_namespaces = namespace_ids()
        require(after_namespaces['net'] != before_namespaces['net'] and
                all(after_namespaces[name] == before_namespaces[name]
                    for name in before_namespaces if name != 'net'),
                'fresh netns only; parent namespace handles were never retained')
        require(socket.if_nameindex() == [(1, 'lo')], 'new namespace begins with only lo')
        control = owned_socket(socket.AF_INET, socket.SOCK_DGRAM)
        buffer = bytearray(struct.pack('16sH22x', b'lo', 0))
        fcntl.ioctl(control.fileno(), 0x8913, buffer, True)
        flags = struct.unpack_from('H', buffer, 16)[0]
        require(flags & 8, 'new only device is loopback')
        struct.pack_into('H', buffer, 16, flags | 1)
        fcntl.ioctl(control.fileno(), 0x8914, buffer, True)  # SIOCSIFFLAGS
        close_sockets()
        first_network = network_snapshot()
        capabilities = restrict_capabilities(libc)
        library, numbers, rules = load_filter(library_fd)
        restricted = status_fields()
        require(all(int(restricted[name], 16) == 0 for name in
                    ('CapInh', 'CapPrm', 'CapEff', 'CapBnd', 'CapAmb')) and
                restricted['NoNewPrivs'] == '1' and restricted['Seccomp'] == '2' and
                int(restricted['Seccomp_filters']) == int(before_status['Seccomp_filters'])+1,
                'all capabilities zero and new inherited filter actually installed')
        positive = loopback_controls()
        negative = negative_controls(libc, numbers)
        final_network = network_snapshot()
        close_sockets()
        require(namespace_ids() == after_namespaces and status_fields() == restricted and
                all(final_network[key] == first_network[key]
                    for key in ('interfaces', 'flags', 'stableTopology')),
                'policy and route topology remain exact; live route-use counters are retained separately')
        require(identity(os.fstat(driver_fd)) == driver_pin['identity'] and
                identity(os.fstat(library_fd)) == library_pin['identity'],
                'same pinned executable and policy library data identities')
        library_pin['atimeNSAfterLoad'] = os.fstat(library_fd).st_atime_ns
        observed_fds = self_fds()
        require(set(observed_fds) == {0, 1, 2, driver_fd, library_fd, output_fd} and
                all(not os.get_inheritable(fd) for fd in (driver_fd, library_fd, output_fd)),
                'only owned CLOEXEC inputs/output descriptor remain')
        record = {
            'schema': 'pinkha-native56-loopback-policy-v1',
            'command': command_id, 'moduleContext': spec['moduleContext'],
            'selectedParents': spec['parents'], 'selectedChildren': spec['children'],
            'status': 'POLICY_ARMED_BEFORE_EXEC_NOT_RUNTIME_ACCEPTANCE',
            'pid': os.getpid(), 'pgid': os.getpgrp(), 'sid': os.getsid(0),
            'driverFromRequiredParentPin': driver_pin, 'policyLibrary': library_pin,
            'argv': [driver, *TAIL], 'environment': required_environment,
            'beforeNamespaces': before_namespaces, 'afterNamespaces': after_namespaces,
            'onlyNetworkNamespaceChanged': True, 'inheritedDescriptors': inherited,
            'networkBeforeControls': first_network, 'networkAfterControls': final_network,
            'capabilityNumbersDropped': capabilities,
            'securebits': SECURE_BITS, 'restrictedStatus': restricted,
            'positiveLoopbackControls': positive, 'negativeControls': negative,
            'syscallRuleCount': RULE_COUNT, 'syscallRulesSHA256': RULE_SHA256,
            'deniedSyscalls': list(DENY_SYSCALLS)+['socketpair'], 'namespaceCloneBitsDenied': list(NAMESPACE_BITS),
            'socketPolicy': 'INET/INET6 stream/dgram TCP/UDP and ROUTE netlink in this netns. UNIX/vsock/packet/raw IP socket creation and all socketpair calls denied.',
            'setupSecondsBeforeReceipt': time.monotonic()-(DEADLINE-SETUP_SECONDS),
            'receiptParentIdentity': output_identity,
            'descriptorPolicy': 'Owned descriptors are CLOEXEC; all except the verified executable fd are closed after this receipt and before fd exec.',
            'execCountAtReceipt': 0,
            'scope': 'Only this one frozen native56 command in the admitted private source copy. No filesystem sandbox, cache release, retained account, cloud or native-product acceptance.',
            'parentMustQualify': 'Exact required driver tuple/argv, receipt bytes, normal child/group closure, logs, selected events and all unchanged source/resource/runtime gates.'}
        write_receipt(output_fd, output_identity, record)
        close_fds(keep=(driver_fd,))
        require(self_fds() == sorted([0, 1, 2, driver_fd]) and not os.get_inheritable(driver_fd) and
                identity(os.fstat(driver_fd)) == driver_pin['identity'],
                'only the verified CLOEXEC executable descriptor reaches the exec boundary')
        check_time()
        signal.setitimer(signal.ITIMER_REAL, 0)
        for number, handler in previous_handlers.items():
            signal.signal(number, handler)
        os.execve(driver_fd, [driver, *TAIL], dict(os.environ))
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        close_sockets()
        close_fds()


if __name__ == '__main__':
    try:
        main()
    except BaseException as exc:
        message = ('NATIVE56_LOOPBACK_POLICY_REFUSED '+type(exc).__name__+': '+str(exc)).encode('utf-8')[:2048]+b'\n'
        try:
            os.write(2, message)
        finally:
            raise SystemExit(78)
