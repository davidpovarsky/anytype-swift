#!/usr/bin/env python3
"""One finite GNU metadata/dependency supervisor inside one unchanged f9 group.

No Go, C compilation, assembler, linker, test, source/cache mutation or runtime
qualification. The fixed packet still defines48 GCC diagnostic actions. This
continuation retains19 original successful action outputs and executes only the
missing34 actions; all five original loader lists remain independently labeled.
"""
import base64
import ctypes
import errno
import fcntl
import gzip
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import posixpath
import re
import resource
import selectors
import shlex
import signal
import socket
import stat
import struct
import subprocess
import sys
import time
import types
import zlib

START = time.monotonic()
PREP = Path("/var/lib/pinkha-c-journal68-gnu-seam-20261129-preparation8")
OUTPUT = Path("/var/lib/pinkha-c-journal68-gnu-seam-20261129-attempt8")
SELF = PREP/"gnu_boundary_probe.py"
CORE = PREP/"gnu_inputs.py"
PACKET = PREP/"gnu-packet.json"
RETAINED = PREP/"gnu-retained-attempt3.json"
TRANSITION = PREP/"gnu-current-transition.json"
REQUEST = OUTPUT/"request.json"
RECEIPT = OUTPUT/"boundary-ready.json"
OBSERVATION = OUTPUT/"gnu-observation.json.gz"
TEMPORARY = OUTPUT/"temporary"
CC = "/usr/bin/aarch64-linux-gnu-gcc-13"
LIBRARY = Path("/usr/lib/aarch64-linux-gnu/libseccomp.so.2.5.5")
LIBRARY_SHA256 = "3d128123b494ca9e88f3c237b0912397145af1754e86ea99f460af6857441f19"
CORE_BYTES = 148730
CORE_SHA256 = "0ee4b11ff0973504ddb6fd320eeb40cec1532d6d5105f78a2693ae82f1db0a45"
PACKET_BYTES = 152926
PACKET_SHA256 = "263075f5f9cadeda041751ed0e7253f87f3d818f12149feeb81e7195566d88b1"
RETAINED_BYTES = 205280
RETAINED_SHA256 = "baf551078c91df350acc807e89dbc641334725c8976fee33b81106213731c263"
TRANSITION_BYTES = 152191
TRANSITION_SHA256 = "059d91ff44566a29512915bb4305905475a544d4bbda8a033424b8626bad062e"
ROOT_FLOOR, DEV_FLOOR = 1073741824, 536870912
CLONE_NEWNS, CLONE_NEWNET = 0x00020000, 0x40000000
MS_RDONLY, MS_NOSUID, MS_NODEV, MS_NOEXEC = 1, 2, 4, 8
MS_REMOUNT, MS_NOATIME, MS_BIND, MS_REC, MS_PRIVATE = 32, 1024, 4096, 16384, 1 << 18
SECURE_BITS = 0xEF
NAMESPACE_BITS = [128,131072,33554432,67108864,134217728,268435456,536870912,1073741824]
DENY_SYSCALLS = ["setns","unshare","mount","umount2","move_mount","open_tree","fsopen","fsconfig","fsmount","fspick","mount_setattr","ptrace","process_vm_readv","process_vm_writev","pidfd_getfd","open_by_handle_at","bpf","io_uring_setup","io_uring_enter","io_uring_register","capset","setsid","setpgid"]
NETWORK_DENY_SYSCALLS = ["socket","socketpair","connect","bind","listen","accept","accept4","sendto","sendmsg","sendmmsg","recvfrom","recvmsg","recvmmsg","shutdown","getsockname","getpeername","setsockopt","getsockopt"]
RULE_COUNT = 50
RULE_SHA256 = "252544bde5cb70f0d11ae322100896c84a112bced086c627c4851cabe65b048c"
SETUP_SECONDS, WORK_SECONDS, FINAL_SECONDS = 10, 50, 58
MAX_PROC_BYTES, MAX_RECEIPT_BYTES, MOUNTINFO_CAP = 32768, 65536, 1048576
MAX_RAW, MAX_GZIP, MAX_ACTION_OUTPUT, MAX_ALL_ACTION_OUTPUT = 4194304, 4194304, 131072, 2097152
SIGNALS = {signal.SIGALRM, signal.SIGTERM, signal.SIGINT}
FDS, SOCKETS = [], []
DEADLINE = None
_last_resource = None
_resources = []
_attempts = []
_total_original_output = 0
_retained, _retained_dry_run = None, None
_retained_output_bytes = 0
_known_children = []
_child_launch_errors = 0
_live_child = None
_stage = "source-initialization"
_owned, _created, _input_indices = {}, [], {}
_environment = None
_final_deadline = None

def require(value, message):
    if not value:
        raise RuntimeError("GNU supervisor: " + message)

def check_time():
    require(DEADLINE is not None and time.monotonic() < DEADLINE, "finite current phase deadline")

def interrupted(number, _frame):
    raise RuntimeError("GNU supervisor interrupted by signal " + str(number))

guard = check_time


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

def status_fields():
    raw = proc_read('/proc/self/status')
    rows = dict(line.split(':', 1) for line in raw.splitlines() if ':' in line)
    return {name: rows[name].strip() for name in
            ('CapInh', 'CapPrm', 'CapEff', 'CapBnd', 'CapAmb',
             'NoNewPrivs', 'Seccomp', 'Seccomp_filters')}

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

def unescape_mount_field(value):
    # mountinfo escapes these four bytes. No path lookup or readlink occurs.
    for escaped, plain in (("\\040", " "), ("\\011", "\t"),
                           ("\\012", "\n"), ("\\134", "\\")):
        value = value.replace(escaped, plain)
    return value

def mountinfo():
    guard()
    fd = os.open("/proc/%d/mountinfo" % os.getpid(),
                 os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        chunks, total = [], 0
        while True:
            guard()
            data = os.read(fd, min(65536, MOUNTINFO_CAP + 1 - total))
            if not data:
                break
            chunks.append(data)
            total += len(data)
            require(total <= MOUNTINFO_CAP, "bounded mountinfo")
        text = b"".join(chunks).decode("utf-8", "strict")
    finally:
        os.close(fd)
    result = []
    for line in text.splitlines():
        guard()
        fields = line.split(" ")
        require(fields.count("-") == 1, "mountinfo separator")
        separator = fields.index("-")
        require(separator >= 6 and len(fields) == separator + 4, "mountinfo fields")
        result.append({
            "mountID": int(fields[0]), "parentID": int(fields[1]),
            "majorMinor": fields[2],
            "root": unescape_mount_field(fields[3]),
            "mountPoint": unescape_mount_field(fields[4]),
            "options": sorted(fields[5].split(",")),
            "optionalFields": fields[6:separator],
            "fileSystemType": fields[separator + 1],
            "mountSource": unescape_mount_field(fields[separator + 2]),
            "superOptions": sorted(fields[separator + 3].split(",")),
            "raw": line,
        })
    return result

def below(path, parent):
    return path == parent or path.startswith(parent.rstrip("/") + "/")

def containing_mount(rows, path):
    candidates = [row for row in rows if below(path, row["mountPoint"])]
    require(bool(candidates), "containing physical mount")
    return max(candidates, key=lambda row: len(row["mountPoint"]))

def private_mount(row):
    return not any(field.startswith(("shared:", "master:", "propagate_from:"))
                   for field in row["optionalFields"])

def expected_bind_root(path, source_mount):
    relative = path[len(source_mount["mountPoint"].rstrip("/")):].lstrip("/")
    return source_mount["root"].rstrip("/") + "/" + relative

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
        for name in NETWORK_DENY_SYSCALLS:
            add(name)
        serialized = json.dumps(rules, sort_keys=True, separators=(',', ':')).encode('ascii')
        require(len(rules) == RULE_COUNT and hashlib.sha256(serialized).hexdigest() == RULE_SHA256,
                'complete fixed syscall policy before installation')
        require(library.seccomp_load(context) == 0, 'install inherited exact seccomp filter')
    finally:
        library.seccomp_release(context)
    return library, numbers, rules

def full_identity(st):
    return [st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid,
            st.st_nlink, st.st_size, st.st_blocks, st.st_atime_ns,
            st.st_mtime_ns, st.st_ctime_ns]

def unique(pairs):
    out = {}
    for key, value in pairs:
        require(key not in out, 'duplicate JSON key')
        out[key] = value
    return out

def parse(raw):
    def bad(value):
        raise RuntimeError('nonfinite JSON number '+value)
    return json.loads(raw.decode('utf-8'), object_pairs_hook=unique,
                      parse_constant=bad)

def read_control(path, count, sha, maximum=2097152):
    require(type(count) is int and 0 < count <= maximum and
            type(sha) is str and re.fullmatch('[0-9a-f]{64}', sha),
            'mandatory complete current control pin')
    fd = physical_open(path, os.O_RDONLY | os.O_NOATIME)
    before = os.fstat(fd)
    require(stat.S_ISREG(before.st_mode) and before.st_uid == before.st_gid == 0 and
            before.st_nlink == 1 and stat.S_IMODE(before.st_mode) == 0o600 and
            before.st_size == count, 'owned exact control file')
    raw = bytearray()
    while len(raw) <= count:
        check_time()
        part = os.read(fd, min(65536, count-len(raw)+1))
        if not part:
            break
        raw.extend(part)
    require(len(raw) == count and hashlib.sha256(raw).hexdigest() == sha and
            full_identity(os.fstat(fd)) == full_identity(before),
            'complete unchanged NOATIME control bytes')
    named = physical_open(path, os.O_PATH)
    try:
        require(full_identity(os.fstat(named)) == full_identity(before),
                'control named path still denotes same complete file')
    finally:
        close_fd(named)
    close_fd(fd)
    return bytes(raw), full_identity(before)

def namespace_ids():
    result = {}
    for name in ('net', 'user', 'mnt', 'pid', 'ipc', 'uts', 'cgroup'):
        fd = acquired_fd(lambda name=name: os.open('/proc/self/ns/'+name,
                         os.O_RDONLY | os.O_CLOEXEC))
        try:
            st = os.fstat(fd)
            result[name] = [st.st_dev, st.st_ino]
        finally:
            close_fd(fd)
    return result

def process_identity(pid):
    require(type(pid) is int and pid > 1, 'current process identifier')
    raw = proc_read('/proc/'+str(pid)+'/stat')
    end = raw.rfind(') ')
    require(end > 0, 'complete current proc stat')
    fields = raw[end+2:].split()
    require(len(fields) >= 22, 'complete process stat fields')
    return {'pid': pid, 'ppid': int(fields[1]), 'pgid': int(fields[2]),
            'sid': int(fields[3]), 'startTicks': int(fields[19])}

def ipv4_route_table_is_empty(value):
    """Accept only the two exact ASCII encodings of an empty IPv4 route table."""
    if type(value) is not str:
        return False
    header = (
        "Iface\tDestination\tGateway \tFlags\tRefCnt\tUse\tMetric\t"
        "Mask\t\tMTU\tWindow\tIRTT"
    )
    return value == "" or value == header.ljust(127) + "\n"

def closed_network_snapshot(query_flags=False):
    raw = proc_read('/proc/self/net/dev')
    names = [line.split(':', 1)[0].strip() for line in raw.splitlines()[2:]]
    require(names == ['lo'], 'fresh network namespace has only lo')
    flags = None
    if query_flags:
        control = owned_socket(socket.AF_INET, socket.SOCK_DGRAM)
        buffer = bytearray(struct.pack('16sH22x', b'lo', 0))
        require(len(buffer) == 40, 'fixed 64-bit ifreq')
        fcntl.ioctl(control.fileno(), 0x8913, buffer, True)
        flags = struct.unpack_from('H', buffer, 16)[0]
        require(flags & 8 and not(flags & 1), 'only-loopback device remains DOWN')
        close_sockets()
    v4 = proc_read('/proc/self/net/route')
    require(ipv4_route_table_is_empty(v4),
            'fresh namespace has no IPv4 route')
    v6 = proc_read('/proc/self/net/ipv6_route')
    stable = []
    for line in v6.splitlines():
        fields = line.split()
        require(len(fields) == 10 and fields[9] == 'lo' and
                all(int(fields[index], 16) == 0 for index in (0, 1, 2, 3, 4)) and
                int(fields[8], 16) & 0x200,
                'only kernel IPv6 unreachable sentinel, no usable route')
        stable.append([fields[index] for index in (0, 1, 2, 3, 4, 5, 8, 9)])
    addresses = proc_read('/proc/self/net/if_inet6')
    require(not addresses.strip(), 'down loopback has no IPv6 address')
    return {'interfaces': names, 'loopbackFlags': flags, 'ipv4Routes': v4,
            'ipv6Routes': v6, 'ipv6Addresses': addresses,
            'stableTopology': {'interfaces': names, 'ipv4': [],
                               'ipv6': sorted(stable), 'ipv6Addresses': []}}

def negative_controls(libc, numbers):
    results = []
    for name, family, kind in (
            ('ipv4-tcp', 2, 1), ('ipv4-udp', 2, 2),
            ('ipv6-tcp', 10, 1), ('ipv6-udp', 10, 2),
            ('unix', 1, 1), ('packet', 17, 3), ('vsock', 40, 1),
            ('netlink', 16, 3), ('raw-ipv4', 2, 3)):
        results.append(expect_errno('socket-'+name,
            lambda family=family, kind=kind: owned_socket(family, kind), errno.EPERM))
    results.append(native_errno('socketpair-invalid-result-pointer',
        lambda: libc.syscall(ctypes.c_long(numbers['socketpair']), ctypes.c_ulong(1),
            ctypes.c_ulong(2), ctypes.c_ulong(0), ctypes.c_ulong(0),
            ctypes.c_ulong(0), ctypes.c_ulong(0)), errno.EPERM))
    results.append(native_errno('setns-invalid-fd',
        lambda: libc.setns(-1, CLONE_NEWNET), errno.EPERM))
    results.append(native_errno('unshare-zero', lambda: libc.unshare(0), errno.EPERM))
    for name, wanted in (('clone3', errno.ENOSYS), ('io_uring_setup', errno.EPERM),
                         ('pidfd_getfd', errno.EPERM)):
        results.append(native_errno(name+'-invalid-arguments',
            lambda name=name: libc.syscall(ctypes.c_long(numbers[name]),
                ctypes.c_ulong(0), ctypes.c_ulong(0), ctypes.c_ulong(0),
                ctypes.c_ulong(0), ctypes.c_ulong(0), ctypes.c_ulong(0)), wanted))
    require(len(results) == 15, 'all fixed no-egress and escape controls')
    return results


# GNU-specific control and persistence helpers. The exact policy functions above
# are retained from corrected 3e688; this layer does not reuse its Go workload.
def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),
                      ensure_ascii=True,allow_nan=False).encode('ascii')

def strings(st):
    return [str(value) for value in full_identity(st)]

def owner(st):
    return strings(st)[:5]

def closed_pin(value, path=None):
    require(type(value) is dict and set(value) == {'path','bytes','sha256','metadata11'}
            and type(value['path']) is str and type(value['bytes']) is int
            and 0 < value['bytes'] <= 67108864
            and re.fullmatch('[0-9a-f]{64}',value['sha256']) is not None
            and type(value['metadata11']) is list and len(value['metadata11']) == 11
            and all(type(x) is str and x.isdecimal() and x == str(int(x))
                    for x in value['metadata11'])
            and int(value['metadata11'][6]) == value['bytes']
            and (path is None or value['path'] == str(path)), 'closed exact input pin')
    return value

def as_pin(record):
    return {key:record[key] for key in ('path','bytes','sha256','metadata11')}

def read_fixed(path, count, sha, limit=2097152):
    raw, meta = read_control(path,count,sha,limit)
    return raw, {'path':str(path),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
                 'metadata11':[str(value) for value in meta]}

def audit_control(pin):
    closed_pin(pin)
    raw, actual = read_fixed(pin['path'],pin['bytes'],pin['sha256'],2097152)
    require(actual == pin, 'complete source/control bytes and full11 unchanged')
    return raw

def owned_directory(path, expected=None):
    fd = physical_open(path,os.O_PATH | os.O_DIRECTORY)
    try:
        st = os.fstat(fd)
        require(stat.S_ISDIR(st.st_mode) and st.st_dev == 2049 and
                st.st_uid == st.st_gid == 0 and stat.S_IMODE(st.st_mode) == 0o700,
                'private owned directory')
        result = owner(st)
        require(expected is None or result == expected,'same actual directory owner')
        return result
    finally:
        close_fd(fd)

def allocation():
    count, charged = 0, 0
    for root in (PREP,OUTPUT):
        stack = [(str(root),0)]
        while stack:
            check_time()
            path, depth = stack.pop()
            fd = physical_open(path,os.O_RDONLY | os.O_DIRECTORY | os.O_NOATIME)
            try:
                st = os.fstat(fd)
                require(owner(st) == _owned[str(root)] if path == str(root) else
                        stat.S_ISDIR(st.st_mode) and st.st_dev == 2049 and
                        st.st_uid == st.st_gid == 0 and stat.S_IMODE(st.st_mode) == 0o700,
                        'only same owned private tree')
                count += 1
                require(count <= 128 and depth <= 5,'bounded owned census')
                charged += max(st.st_size,st.st_blocks*512)
                with os.scandir(fd) as iterator:
                    for item in iterator:
                        check_time()
                        require(count + len(stack) < 128,'owned discovery bound before growth')
                        s = item.stat(follow_symlinks=False)
                        require(s.st_dev == 2049 and s.st_uid == s.st_gid == 0
                                and (stat.S_ISDIR(s.st_mode) or stat.S_ISREG(s.st_mode)),
                                'no symlink/special/cross-device owned evidence')
                        child = path+'/'+item.name
                        if stat.S_ISDIR(s.st_mode):
                            require(depth < 5 and stat.S_IMODE(s.st_mode) == 0o700,
                                    'bounded private evidence directory')
                            stack.append((child,depth+1))
                        else:
                            require(s.st_nlink == 1 and stat.S_IMODE(s.st_mode) == 0o600,
                                    'one private ordinary evidence member')
                            count += 1
                            require(count + len(stack) <= 128,'complete owned member count')
                            charged += max(s.st_size,s.st_blocks*512)
                        require(charged <= 16777216,'complete owned preparation/evidence cap')
            finally:
                close_fd(fd)
    return {'entries':count,'chargedBytes':charged}

def resource_check(force=False, reserve=0):
    global _last_resource
    check_time()
    now = time.monotonic()
    require(type(reserve) is int and 0 <= reserve <= 8388608,'bounded write reservation')
    if not force and reserve == 0 and _last_resource is not None and now-_last_resource < .1:
        return
    rss = None
    for line in proc_read('/proc/self/status').splitlines():
        if line.startswith('VmRSS:'):
            words = line.split()
            require(len(words) == 3 and words[2] == 'kB','RSS unit')
            rss = int(words[1])*1024
    require(rss is not None and rss <= 268435456,'sampled supervisor RSS <=256MiB')
    root, dev = os.statvfs('/'), os.statvfs('/mnt/development')
    free_root, free_dev = root.f_bavail*root.f_frsize, dev.f_bavail*dev.f_frsize
    used = allocation()
    require(used['chargedBytes']+reserve <= 16777216 and
            free_root >= ROOT_FLOOR+reserve and free_dev >= DEV_FLOOR,
            'unchanged live floors and reserved owned output allocation')
    sample = {'seconds':now-START,'rssBytes':rss,'rootFreeBytes':free_root,
              'developmentFreeBytes':free_dev,**used,'reservedAdditionalBytes':reserve}
    require(len(_resources) < 2048,'bounded resource samples')
    _resources.append(sample)
    _last_resource = now

def input_checkpoint():
    resource_check()
    return None

def reserve_encoding(raw):
    require(type(raw) is bytes and len(raw) <= 8388608,'bounded encoded owned file')
    # Fresh file allocation plus conservative new directory-entry allowance;
    # parent checks the actual allocation again after full persisted readback.
    reserve = ((len(raw)+4095)//4096)*4096+65536
    resource_check(True,reserve)

def exclusive_bytes(path, raw):
    require(path in (RECEIPT,OBSERVATION),'only two declared supervisor artifact writes')
    reserve_encoding(raw)
    rootfd = physical_open(OUTPUT,os.O_RDONLY | os.O_DIRECTORY | os.O_NOATIME)
    fd = None
    try:
        require(owner(os.fstat(rootfd)) == _owned[str(OUTPUT)],'same output before write')
        fd = acquired_fd(lambda: os.open(path.name,os.O_WRONLY | os.O_CREAT | os.O_EXCL |
                 os.O_NOFOLLOW | os.O_CLOEXEC,0o600,dir_fd=rootfd))
        _created.append(str(path))
        offset = 0
        while offset < len(raw):
            check_time()
            n = os.write(fd,raw[offset:offset+65536])
            require(n > 0,'complete exclusive file write')
            offset += n
        os.fsync(fd)
        os.fsync(rootfd)
        st = os.fstat(fd)
        require(owner(st)[0] == '2049' and stat.S_ISREG(st.st_mode) and
                st.st_uid == st.st_gid == 0 and st.st_nlink == 1 and
                stat.S_IMODE(st.st_mode) == 0o600 and st.st_size == len(raw),
                'exact private persisted ordinary file')
        meta = strings(st)
        close_fd(fd)
        fd = None
        reader = physical_open(path,os.O_RDONLY | os.O_NOATIME)
        try:
            require(strings(os.fstat(reader)) == meta,'written/read descriptor full11')
            got = bytearray()
            while len(got) <= len(raw):
                check_time()
                part = os.read(reader,min(65536,len(raw)-len(got)+1))
                if not part:
                    break
                got.extend(part)
            require(bytes(got) == raw and strings(os.fstat(reader)) == meta,
                    'whole persisted NOATIME bytes and full11')
            named = physical_open(path,os.O_PATH)
            try:
                require(strings(os.fstat(named)) == meta,'same final artifact name')
            finally:
                close_fd(named)
        finally:
            close_fd(reader)
        require(owner(os.fstat(rootfd)) == _owned[str(OUTPUT)],'same output after persistence')
        resource_check(True)
        return {'path':str(path),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
                'metadata11':meta}
    finally:
        if fd is not None:
            close_fd(fd)
        close_fd(rootfd)

def temporary_empty():
    fd = physical_open(TEMPORARY,os.O_RDONLY | os.O_DIRECTORY | os.O_NOATIME)
    try:
        require(owner(os.fstat(fd)) == _owned[str(TEMPORARY)],'same task temporary directory')
        with os.scandir(fd) as iterator:
            for _item in iterator:
                check_time()
                raise RuntimeError('GNU created an unexpected temporary entry; preserved, never removed')
    finally:
        close_fd(fd)

def limit_headroom():
    for which,soft,hard in ((resource.RLIMIT_AS,268435456,1073741824),
            (resource.RLIMIT_NOFILE,64,128),(resource.RLIMIT_FSIZE,8388608,8388608),
            (resource.RLIMIT_CORE,0,0)):
        require(resource.getrlimit(which) == (soft,hard),'exact parent-supplied supervisor limits')
    require(len(bounded_names('/proc/self/task',2)) == 1,'single-thread GNU supervisor')

def core_module(raw):
    module = types.ModuleType('pinkha_finite_gnu_inputs')
    module.__file__ = str(CORE)
    exec(compile(raw,str(CORE),'exec'),module.__dict__)
    require(module.SOURCE_COUNT == 23 and module.SOURCE_BYTES == 44029 and
            module.LIMITS['allReadBytes'] == 234881024,'exact reviewed finite input API')
    return module

def readonly_mounts(libc, inputs, before_rows):
    logical = ['/usr/bin','/bin','/usr/lib','/lib','/lib64','/usr/include',
               '/usr/libexec/gcc/aarch64-linux-gnu/13',
               '/mnt/development/toolchains/go1.27.4/go/src/net',
               '/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo']
    roots, optional_absent = {}, []
    for path in logical:
        check_time()
        try:
            fd, physical = inputs.resolve_open(path,os.O_PATH,directory=True)
        except FileNotFoundError:
            require(path in ('/bin','/lib','/lib64'),'required finite public namespace exists')
            optional_absent.append(path)
            continue
        try:
            st = os.fstat(fd)
            expected = strings(st)
            executable = physical.startswith('/usr/bin') or physical.startswith('/usr/lib')
            if physical in roots:
                require(roots[physical]['metadata11'] == expected and
                        roots[physical]['executable'] == executable,'same explicit namespace alias')
                roots[physical]['logicalPaths'].append(path)
            else:
                roots[physical] = {'path':physical,'metadata11':expected,
                                   'executable':executable,'logicalPaths':[path],'directory':True}
        finally:
            os.close(fd)
    prepfd = physical_open(PREP,os.O_PATH | os.O_DIRECTORY)
    try:
        require(owner(os.fstat(prepfd)) == _owned[str(PREP)],'same fixed source preparation')
        roots[str(PREP)] = {'path':str(PREP),'metadata11':strings(os.fstat(prepfd)),
                           'executable':False,'logicalPaths':[str(PREP)],'directory':True}
    finally:
        close_fd(prepfd)
    try:
        cache = inputs.admit('/etc/ld.so.cache','link-metadata')
    except FileNotFoundError:
        optional_absent.append('/etc/ld.so.cache')
    else:
        roots[cache['path']] = {'path':cache['path'],'metadata11':cache['metadata11'],
                               'executable':False,'logicalPaths':['/etc/ld.so.cache'],
                               'directory':False}
    require(len(roots) <= 10,'finite deduplicated readonly mount set')
    result = []
    for path in sorted(roots,key=lambda value:(value.count('/'),value)):
        check_time()
        spec = roots[path]
        require(not any(row['mountPoint'] != path and below(row['mountPoint'],path)
                        for row in before_rows),'no hidden nested public source mount')
        original = containing_mount(before_rows,path)
        flags = os.O_PATH | (os.O_DIRECTORY if spec['directory'] else 0)
        oldfd = physical_open(path,flags)
        mounted = None
        try:
            require(strings(os.fstat(oldfd)) == spec['metadata11'],'source identity before bind')
            checked_zero(libc.mount(path.encode(),path.encode(),None,MS_BIND,None),
                         'private same-source GNU bind')
            remount = MS_BIND | MS_REMOUNT | MS_RDONLY | MS_NOSUID | MS_NODEV | MS_NOATIME
            if not spec['executable']:
                remount |= MS_NOEXEC
            checked_zero(libc.mount(None,path.encode(),None,remount,None),
                         'private readonly/noatime public GNU mount')
            rows = [row for row in mountinfo() if row['mountPoint'] == path]
            require(len(rows) == 1,'one exact new readonly mount')
            current = rows[0]
            wanted = {'ro','nosuid','nodev','noatime'}
            if not spec['executable']:
                wanted.add('noexec')
            # Reopen through the FINAL mount, never certify the old descriptor.
            mounted = physical_open(path,flags)
            require(strings(os.fstat(mounted)) == spec['metadata11'] and
                    strings(os.fstat(oldfd)) == spec['metadata11'] and
                    os.fstatvfs(mounted).f_flag & os.ST_RDONLY and
                    wanted <= set(current['options']) and 'rw' not in current['options'] and
                    (not spec['executable'] or 'noexec' not in current['options']) and
                    current['majorMinor'] == original['majorMinor'] and
                    current['root'] == expected_bind_root(path,original) and
                    current['fileSystemType'] == original['fileSystemType'] and private_mount(current),
                    'fresh mounted-path identity and role permissions')
            result.append({**spec,'mount':current})
        finally:
            if mounted is not None:
                close_fd(mounted)
            close_fd(oldfd)
    return {'roots':result,'optionalAbsentPaths':optional_absent}

def enter_cwd(path, inputs):
    require(path in ('/var/lib','/mnt/development/toolchains/go1.27.4/go/src/net',
                     '/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo'),'fixed command CWD only')
    fd = physical_open(path,os.O_PATH | os.O_DIRECTORY)
    try:
        os.fchdir(fd)
        actual = physical_open(Path(os.getcwd()),os.O_PATH | os.O_DIRECTORY)
        try:
            require(os.getcwd() == path and strings(os.fstat(actual)) == strings(os.fstat(fd)),
                    'actual CWD reopened through current mounted path')
            if path != '/var/lib':
                require(os.fstatvfs(actual).f_flag & os.ST_RDONLY,'source CWD on readonly mount')
            else:
                require(owner(os.fstat(actual)) == ['2049','83657','16877','0','0'],
                        'fixed metadata-only CWD owner')
        finally:
            close_fd(actual)
    finally:
        close_fd(fd)

def child_limits(executable_fd):
    # These hard limits are already available before the supervisor drops caps.
    # No Python project code or shell runs in this child hook.
    resource.setrlimit(resource.RLIMIT_AS,(1073741824,1073741824))
    resource.setrlimit(resource.RLIMIT_NOFILE,(64,128))
    resource.setrlimit(resource.RLIMIT_CPU,(4,5))
    resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    for number in SIGNALS:
        signal.signal(number,signal.SIG_DFL)
    signal.pthread_sigmask(signal.SIG_UNBLOCK,SIGNALS)
    # Popen pass_fds keeps the fd until its exec. Re-arm CLOEXEC before that
    # ELF exec: the /proc/self/fd path is resolved by the kernel before closing
    # CLOEXEC descriptors, and no GNU program receives an extra input handle.
    os.set_inheritable(executable_fd,False)

def cleanup_identity(pid):
    # Used only while waitid proves our direct child is still unreaped. This
    # helper has its own bounded read and never reads another process payload.
    fd = os.open('/proc/%d/stat'%pid,os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        raw = os.read(fd,8193)
        require(len(raw) <= 8192,'bounded cleanup process identity')
    finally:
        os.close(fd)
    end = raw.rfind(b') ')
    require(end > 0,'cleanup proc syntax')
    fields = raw[end+2:].split()
    require(len(fields) >= 20,'cleanup proc fields')
    return {'pid':pid,'ppid':int(fields[1]),'pgid':int(fields[2]),
            'sid':int(fields[3]),'startTicks':int(fields[19])}

def cleanup_direct(process, row, identity):
    errors = []
    end = min(_final_deadline,time.monotonic()+2.0)
    try:
        observed = os.waitid(os.P_PID,process.pid,os.WEXITED | os.WNOHANG | os.WNOWAIT)
        if observed is None:
            require(identity is not None and cleanup_identity(process.pid) == identity and
                    identity['ppid'] == os.getpid() and
                    identity['pgid'] == identity['sid'] == os.getpgrp(),
                    'positive unreaped direct-child identity before any signal')
            row['forcedCleanup'] = True
            os.kill(process.pid,signal.SIGTERM)
            row['cleanupSignals'].append(int(signal.SIGTERM))
            term_end = min(end,time.monotonic()+.5)
            while time.monotonic() < term_end:
                observed = os.waitid(os.P_PID,process.pid,os.WEXITED | os.WNOHANG | os.WNOWAIT)
                if observed is not None:
                    break
                time.sleep(.01)
            if observed is None:
                require(cleanup_identity(process.pid) == identity,
                        'same unreaped owned direct child before KILL')
                os.kill(process.pid,signal.SIGKILL)
                row['cleanupSignals'].append(int(signal.SIGKILL))
        remaining = end-time.monotonic()
        require(remaining > 0,'bounded direct reap time remains')
        row['exitCode'] = process.wait(timeout=remaining)
        row['directReaped'] = True
    except BaseException as exc:
        errors.append({'type':type(exc).__name__,'message':str(exc)[:512]})
    row['cleanupErrors'].extend(errors)
    # The unchanged OUTER f9 still owns the whole group. An unresolved direct
    # child or descendant makes the supervisor fail; no unknown PID is signaled.

def run_action(spec, executable, inputs, kind=None):
    global _total_original_output, _live_child, _child_launch_errors
    check_time()
    require(len(_attempts) < 34 and type(spec) is dict and
            type(spec['argv']) is list and 1 <= len(spec['argv']) <= 64 and
            all(type(x) is str and 0 < len(x) <= 4096 and '\x00' not in x for x in spec['argv']),
            'finite explicit action vector')
    stdin = spec['stdinUTF8'].encode('utf-8')
    require(len(stdin) <= 65536 and len(stdin) == spec['stdin']['bytes'] and
            hashlib.sha256(stdin).hexdigest() == spec['stdin']['sha256'],
            'exact fixed action stdin')
    action_start = time.monotonic()
    action_end = min(DEADLINE,action_start+5.0)
    signal.setitimer(signal.ITIMER_REAL,max(.001,action_end-time.monotonic()))
    row = {'sequence':len(_attempts),'label':spec['label'],'kind':kind or spec['kind'],
           'argv':list(spec['argv']),'cwd':spec['cwd'],'stdin':dict(spec['stdin']),
           'stdinWrittenBytes':0,'stdout':None,'stderr':None,'exitCode':None,
           'pid':None,'processIdentity':None,'directReaped':False,'forcedCleanup':False,
           'cleanupSignals':[],'cleanupErrors':[],'pipeEOF':{'stdout':False,'stderr':False},
           'launchStarted':False,'launchReturnedHandle':False,'normalDirectCompletion':False,
           'executable':as_pin(executable)}
    _attempts.append(row)
    out, err = bytearray(), bytearray()
    process = None
    identity = None
    selector = None
    execfd = None
    original_error = None
    # This record exists before the executable can be returned by the resolver.
    # It stays owned through mask restoration; an uncertain numeric close is never retried.
    executable_custody = [None,False,None]

    def acquire_executable():
        previous = signal.pthread_sigmask(signal.SIG_BLOCK,SIGNALS)
        try:
            executable_custody[0] = inputs.open_executable(executable)
            return executable_custody[0]
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK,previous)

    def release_executable():
        fd = executable_custody[0]
        if fd is None:
            return
        if executable_custody[1]:
            failure = RuntimeError('GNU action: uncertain executable descriptor is not retried; ' +
                                   repr(executable_custody))
            failure.gnu_action_executable_custody = executable_custody
            raise failure from executable_custody[2]
        try:
            previous = signal.pthread_sigmask(signal.SIG_BLOCK,SIGNALS)
            try:
                executable_custody[1] = True
                os.close(fd)
                executable_custody[0] = None
                executable_custody[1] = False
            finally:
                signal.pthread_sigmask(signal.SIG_SETMASK,previous)
        except BaseException as error:
            if executable_custody[2] is None:
                executable_custody[2] = error
            failure = RuntimeError('GNU action: executable descriptor close failed; ' +
                                   repr(executable_custody))
            failure.gnu_action_executable_custody = executable_custody
            raise failure from error

    def cleanup_error(error):
        row['cleanupErrors'].append({'type':type(error).__name__,'message':str(error)[:512]})

    try:
        inputs.audit_preload_control()
        enter_cwd(spec['cwd'],inputs)
        temporary_empty()
        execfd = acquire_executable()
        require(not os.get_inheritable(execfd),'fresh readonly executable starts CLOEXEC')
        before_fds = self_fds()
        require(set(before_fds) <= {0,1,2,execfd},'no unrelated supervisor handles at fork')
        row['launchStarted'] = True
        previous_mask = signal.pthread_sigmask(signal.SIG_BLOCK,{signal.SIGTERM,signal.SIGINT})
        try:
            process = subprocess.Popen(spec['argv'],executable='/proc/self/fd/%d'%execfd,
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                cwd=spec['cwd'],env=_environment,close_fds=True,pass_fds=(execfd,),
                preexec_fn=lambda:child_limits(execfd),start_new_session=False)
            _live_child = process
            row['pid'] = process.pid
            row['launchReturnedHandle'] = True
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK,previous_mask)
        identity = cleanup_identity(process.pid)
        require(identity['ppid'] == os.getpid() and
                identity['pgid'] == identity['sid'] == os.getpgrp() and
                identity['startTicks'] > 0,'actual unreaped direct child in sole f9 group')
        row['processIdentity'] = identity
        _known_children.append(dict(identity))
        release_executable()
        execfd = None
        selector = selectors.DefaultSelector()
        for name,stream in (('stdout',process.stdout),('stderr',process.stderr)):
            os.set_blocking(stream.fileno(),False)
            selector.register(stream,selectors.EVENT_READ,name)
        if stdin:
            os.set_blocking(process.stdin.fileno(),False)
            selector.register(process.stdin,selectors.EVENT_WRITE,'stdin')
        else:
            process.stdin.close()
        while selector.get_map():
            resource_check()
            require(time.monotonic() < action_end,'five-second action and enclosing work deadline')
            events = selector.select(min(.05,max(0.0,action_end-time.monotonic())))
            for key,_mask in events:
                check_time()
                name, stream = key.data, key.fileobj
                if name == 'stdin':
                    at = row['stdinWrittenBytes']
                    try:
                        count = os.write(stream.fileno(),stdin[at:at+4096])
                    except BlockingIOError:
                        continue
                    require(count > 0,'bounded stdin pipe progress')
                    row['stdinWrittenBytes'] += count
                    if row['stdinWrittenBytes'] == len(stdin):
                        selector.unregister(stream)
                        stream.close()
                else:
                    destination = out if name == 'stdout' else err
                    remaining = min(MAX_ACTION_OUTPUT-len(destination),
                                    MAX_ALL_ACTION_OUTPUT-_total_original_output-_retained_output_bytes)
                    require(remaining > 0,'prospective pipe read/EOF allowance before syscall')
                    try:
                        data = os.read(stream.fileno(),min(65536,remaining))
                    except BlockingIOError:
                        continue
                    if not data:
                        row['pipeEOF'][name] = True
                        selector.unregister(stream)
                        stream.close()
                    else:
                        destination.extend(data)
                        _total_original_output += len(data)
                        require(len(destination) <= MAX_ACTION_OUTPUT and
                                _total_original_output+_retained_output_bytes <= MAX_ALL_ACTION_OUTPUT,
                                'actual original output counts within both caps')
        require(row['stdinWrittenBytes'] == len(stdin) and all(row['pipeEOF'].values()),
                'complete stdin and independent stdout/stderr EOF')
        while os.waitid(os.P_PID,process.pid,os.WEXITED | os.WNOHANG | os.WNOWAIT) is None:
            resource_check()
            require(time.monotonic() < action_end,'direct action exit before both deadlines')
            time.sleep(.01)
        require(cleanup_identity(process.pid) == identity,'same unreaped child before normal reap')
        remaining = min(action_end,DEADLINE)-time.monotonic()
        require(remaining > 0,'bounded normal direct reap')
        row['exitCode'] = process.wait(timeout=remaining)
        row['directReaped'] = True
        _live_child = None
        require(row['exitCode'] == 0,'original GNU/loader action succeeded with exit zero')
        require(time.monotonic() < action_end,'action complete inside five-second bound')
        temporary_empty()
        row['normalDirectCompletion'] = True
    except BaseException as exc:
        original_error = exc
        row['error'] = {'type':type(exc).__name__,'message':str(exc)[:2048]}
        if process is None and row['launchStarted']:
            _child_launch_errors += 1
            row['launchEffectUncertain'] = True
    finally:
        try:
            signal.setitimer(signal.ITIMER_REAL,max(.001,
                (_final_deadline if original_error is not None else DEADLINE)-time.monotonic()))
        except BaseException as exc:
            cleanup_error(exc)
        try:
            release_executable()
        except BaseException as exc:
            cleanup_error(exc)
        if selector is not None:
            try:
                selector.close()
            except BaseException as exc:
                cleanup_error(exc)
        if process is not None:
            for stream in (process.stdin,process.stdout,process.stderr):
                try:
                    if stream is not None:
                        stream.close()
                except BaseException as exc:
                    cleanup_error(exc)
            if not row['directReaped']:
                try:
                    cleanup_direct(process,row,identity)
                except BaseException as exc:
                    cleanup_error(exc)
            if row['directReaped']:
                _live_child = None
        for name,raw in (('stdout',out),('stderr',err)):
            row[name] = {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
                         'base64':base64.b64encode(raw).decode('ascii')}
        row['elapsedSeconds'] = time.monotonic()-action_start
        row['retainedOriginalOutputComplete'] = all(row['pipeEOF'].values())
    if original_error is not None:
        raise original_error
    require(executable_custody[0] is None and not executable_custody[1] and
            row['directReaped'] and row['exitCode'] == 0 and not row['forcedCleanup'] and
            not row['cleanupErrors'] and row['normalDirectCompletion'],
            'complete normally reaped action only')
    inputs.audit_preload_control()
    return bytes(out),bytes(err),row

def one_line(raw, label):
    require(type(raw) is bytes and len(raw) <= MAX_ACTION_OUTPUT,'bounded original '+label)
    value = raw.decode('utf-8','strict')
    require('\x00' not in value and '\r' not in value and value.endswith('\n') and
            value.count('\n') == 1 and value[:-1] and len(value[:-1]) <= 4096,
            'one complete GNU metadata line '+label)
    return value[:-1]

def resolve_named_program(value, role, inputs, core):
    require(role in ('cc1','as','collect2','ld'),'four explicit GCC-reported tool roles')
    if value.startswith('/'):
        return inputs.admit(core.normalized(value),role)
    require(re.fullmatch('[A-Za-z0-9_.+\\-]{1,128}',value) is not None,
            'bare reported program name, no relative traversal')
    found = []
    for prefix in ('/usr/bin/','/bin/'):
        try:
            found.append(inputs.admit(prefix+value,role))
        except FileNotFoundError:
            pass
    require(found and len({(x['path'],x['sha256'],tuple(x['metadata11'])) for x in found}) == 1,
            'one unambiguous reported bare tool in the fixed PATH')
    return found[0]

def parse_search_directories(raw):
    text = raw.decode('utf-8','strict')
    require('\x00' not in text and '\r' not in text and text.endswith('\n'),
            'complete search-directory metadata')
    result = {}
    for line in text.splitlines():
        require(': ' in line,'named GCC search-directory row')
        name,value = line.split(': ',1)
        require(name in ('install','programs','libraries') and name not in result and
                len(value) <= 32768,'closed GCC search-directory fields')
        result[name] = value
    require(set(result) == {'install','programs','libraries'},'three complete metadata rows')
    return {'rawFields':result,'noDirectorySurvey':True}

def dry_run_files(raw, inputs, tools, core, temporary_root):
    # A retained dry-run is parsed from its exact original bytes. Its printed
    # synthetic paths retain their old owner; they are never opened or executed.
    require(temporary_root in (str(TEMPORARY),core.RETAINED_OUTPUT+'/temporary'),
            'only the new owned temporary root or the exact retained original root')
    text = raw.decode('utf-8','strict')
    require('\x00' not in text and '\r' not in text and len(text.splitlines()) <= 256,
            'bounded complete GCC dry-run diagnostics')
    commands, files, synthetic, metadata_files = [], [], [], []
    wrapper_seen = False
    for line in text.splitlines():
        check_time()
        require(len(line) <= 32768,'finite dry-run diagnostic line')
        if line.startswith('COLLECT_LTO_WRAPPER='):
            value = line[len('COLLECT_LTO_WRAPPER='):]
            require(not wrapper_seen and value ==
                    core.GCC_METADATA_PATHS['gcc-lto-wrapper-metadata'],
                    'one exact explicitly printed LTO-wrapper metadata directive')
            wrapper_seen = True
            metadata_files.append(('gcc-lto-wrapper-metadata',value))
            continue
        if line.startswith('Reading specs from '):
            metadata_files.append(('link-metadata',line[len('Reading specs from '):]))
            continue
        if not line.startswith((' /',' "/',' as ',' collect2 ',' cc1 ',' ld ')):
            continue
        tokens = shlex.split(line,posix=True)
        require(1 <= len(tokens) <= 512 and all(len(x) <= 4096 for x in tokens),
                'finite printed stage argv')
        first = tokens[0]
        match = None
        for role in ('cc1','as','collect2','ld'):
            record = tools[role]
            if first in record['requestedPaths'] or first == record['path'] or first == role:
                match = role
                break
        if match is None and first.startswith('/'):
            candidate = inputs.admit(core.normalized(first),'link-metadata')
            for role in ('cc1','as','collect2','ld'):
                if all(candidate[k] == tools[role][k] for k in ('path','bytes','sha256','metadata11')):
                    match = role
                    break
        require(match is not None,'printed command is an already admitted explicit GNU stage')
        commands.append({'role':match,'argv':tokens,'dispatched':False})
        for index,token in enumerate(tokens[1:],1):
            if not token.startswith('/'):
                if token.startswith('-fplugin=') and token != '-fplugin=':
                    raise RuntimeError('unexpected GCC compiler plugin argument')
                if token.startswith('-plugin-opt=/'):
                    require(match == 'collect2' and token[len('-plugin-opt='):] ==
                            core.GCC_METADATA_PATHS['gcc-lto-wrapper-metadata'],
                            'only the exactly printed metadata wrapper option, never an executed stage')
                continue
            normalized = core.normalized(token)
            if normalized == '/dev/null':
                continue
            if normalized.startswith(temporary_root+'/'):
                require(len(synthetic) < 128,'bounded synthetic dry-run temporaries')
                synthetic.append(normalized)
                continue
            previous = tokens[index-1]
            if previous in ('-I','-L','-isystem','-iquote','-idirafter','--sysroot'):
                require(core.path_allowed(normalized) or normalized == '/',
                        'printed directory remains in fixed scope')
                continue
            require(len(files) < 64,'bounded explicitly printed file arguments')
            metadata_role = 'link-metadata'
            if previous == '-plugin':
                require(match == 'collect2' and normalized ==
                        core.GCC_METADATA_PATHS['gcc-link-plugin-metadata'],
                        'only the exact explicitly printed collect2 plugin metadata file')
                metadata_role = 'gcc-link-plugin-metadata'
            record = inputs.admit(normalized,metadata_role)
            files.append(as_pin(record))
    for role,value in metadata_files:
        require(len(files) < 64,'bounded explicit GCC metadata files')
        files.append(as_pin(inputs.admit(core.normalized(value),role)))
    require(commands and any(x['role'] == 'cc1' for x in commands) and
            any(x['role'] in ('collect2','ld') for x in commands),
            'dry run retains the expected frontend and link-selection diagnostics')
    return {'printedCommands':commands,'explicitFilePins':files,
            'syntheticTemporaryPaths':synthetic,'printedStagesDispatched':0,
            'futureCompileOrLinkAcceptance':False}

def observe_commands(packet, inputs, core, driver):
    global _retained_dry_run
    require(_retained is not None and _retained_output_bytes == core.RETAINED_OUTPUT_BYTES
            and not _attempts and not _known_children,
            'one admitted original prefix before any genuinely missing action')
    prior = _retained['observation']['attempts']
    tools = {'driver':driver}
    results = {'metadata':[],'loaders':[],'dryRuns':[],'dependencies':[]}
    # Revalidate the exact received query outputs and original parsed fields.
    # No driver query or loader-list process is invoked again.
    for spec,row in zip(packet['metadataCommands'][:13],prior[:13]):
        out = base64.b64decode(row['stdout']['base64'],validate=True)
        err = base64.b64decode(row['stderr']['base64'],validate=True)
        require(not err,'retained successful metadata query stderr stays empty')
        index = spec['index']
        if index == 0:
            require(one_line(out,'target') == 'aarch64-linux-gnu','actual retained GNU target')
            value = {'target':'aarch64-linux-gnu'}
        elif index == 1:
            version = one_line(out,'version')
            require(re.fullmatch('13(?:\\.[0-9]+){1,3}',version),'actual retained configured GCC13 version')
            value = {'version':version}
        elif index == 2:
            value = parse_search_directories(out)
        elif index in (3,4,5,6):
            role = ('cc1','as','collect2','ld')[index-3]
            tools[role] = resolve_named_program(one_line(out,role),role,inputs,core)
            value = {'role':role,'input':as_pin(tools[role])}
        else:
            literal = one_line(out,'link-file')
            requested = spec['argv'][1].split('=',1)[1]
            if literal == requested:
                value = {'requested':requested,'reportedNotFound':True,'input':None}
            else:
                require(literal.startswith('/'),'absolute retained GCC-reported link metadata file')
                value = {'requested':requested,'reportedNotFound':False,
                         'input':as_pin(inputs.admit(core.normalized(literal),'link-metadata'))}
        require(value == core.current_retained_claim(row['parsed'],_retained),
                'retained original query bytes with separately qualified current full11 pins')
        results['metadata'].append(value)
    for role,row in zip(('driver','cc1','as','collect2','ld'),prior[13:18]):
        target = tools[role]
        interpreter_path = target['elf']['interpreter']
        require(interpreter_path is not None,'all five original targets have genuine loader observations')
        interpreter = inputs.admit(interpreter_path,'interpreter')
        require(not interpreter['elf']['interpreter'],'same original direct dynamic loader')
        out = base64.b64decode(row['stdout']['base64'],validate=True)
        require(row['stderr']['bytes'] == 0,'retained complete successful loader stderr')
        parsed = core.parse_loader_output(out)
        resolved = [as_pin(inputs.admit(path,'resolved-library')) for path in parsed['paths']]
        value = {'targetRole':role,'target':as_pin(target),'loader':as_pin(interpreter),
                 'resolution':parsed,'postProbeResolvedPins':resolved}
        require(value == core.current_retained_claim(row['parsed'],_retained),
                'retained loader output and separately qualified current physical library pins')
        results['loaders'].append(value)
    old_dry = prior[18]
    require(old_dry['stdout']['bytes'] == 0,'retained dry-run stdout remains empty')
    _retained_dry_run = dry_run_files(base64.b64decode(old_dry['stderr']['base64'],validate=True),
                                    inputs,tools,core,core.RETAINED_OUTPUT+'/temporary')
    results['dryRuns'].append(_retained_dry_run)
    # Exactly one unobserved dry run and the original 33 dependency-only inputs.
    spec = packet['metadataCommands'][14]
    out,err,row = run_action(spec,driver,inputs)
    require(not out,'fresh dry-run diagnostic stdout stays empty')
    value = dry_run_files(err,inputs,tools,core,str(TEMPORARY))
    row['parsed'] = value
    results['dryRuns'].append(value)
    for spec in packet['dependencyCommands']:
        out,err,row = run_action(spec,driver,inputs)
        require(not err,'dependency preprocessor stderr must be empty')
        parsed = core.parse_dependency_output(out,spec['target'],spec['cwd'])
        headers = [input_reference(inputs.admit(path,'header')) for path in parsed['paths']]
        value = {'label':spec['label'],'target':spec['target'],
                 'completeOriginalBytes':parsed['completeOriginalBytes'],
                 'originalSHA256':parsed['originalSHA256'],'stdinMarkers':parsed['stdinMarkers'],
                 'reportedDependencyCount':len(parsed['paths']),
                 'postProbeHeaderReferences':headers,'retroactiveConsumedByteClaim':False}
        row['parsed'] = value
        results['dependencies'].append(value)
    require(len(results['metadata']) == 13 and len(results['loaders']) == 5
            and len(results['dryRuns']) == 2 and len(results['dependencies']) == 33
            and len(_attempts) == 34 and
            [x['kind'] for x in _attempts] == ['gcc-metadata']+['dependency-preprocessor']*33
            and all(x['normalDirectCompletion'] for x in _attempts),
            'exact19 retained and34 fresh actions cover fixed48 GCC plus five original loader lists')
    return {'metadataActions':13,'loaderRoleRows':5,'retainedLoaderInvocations':5,
            'actualLoaderInvocations':0,'dryRunActions':2,'dependencyActions':33,
            'fixedGCCActions':48,'retainedTopLevelActions':19,'freshTopLevelActions':34,
            'combinedTopLevelActions':53,'actualTopLevelActions':34}

def input_reference(record):
    path = record['path']
    if path not in _input_indices:
        require(len(_input_indices) < 1175,'bounded physical input references')
        _input_indices[path] = len(_input_indices)
    return _input_indices[path]

def group_references():
    # A snapshot of bounded stat identities while our own leader is live.
    # No command lines, environments or foreign file payloads are retained.
    result, count = [], 0
    with os.scandir('/proc') as iterator:
        for item in iterator:
            check_time()
            if not item.name.isdecimal():
                continue
            count += 1
            require(count <= 8192,'bounded current process-group identity census')
            pid = int(item.name)
            if pid == os.getpid():
                continue
            try:
                value = cleanup_identity(pid)
            except (FileNotFoundError,ProcessLookupError):
                continue
            if value['pgid'] == os.getpgrp():
                require(value['sid'] == os.getsid(0) and len(result) < 128,
                        'bounded matching current group/session')
                result.append(value)
    return result

def validate_request(request):
    keys = {'schema','sources','parentProcess','parentNamespaces','parentMountinfoSHA256',
            'environment','ownedDirectories','driver','python','policyLibrary',
            'parentInputReadBytes','parentInputSummarySHA256','parentWorkDeadline',
            'retainedPrefixQualification','currentTransitionQualification','currentRefreshQualification',
            'additionalRefreshQualification'}
    require(type(request) is dict and set(request) == keys and
            request['schema'] == 'pinkha-journal68-gnu-continuation-boundary-request-v4',
            'closed original supervisor request')
    require(type(request['sources']) is dict and
            set(request['sources']) == {'parent','supervisor','core','packet','retained','currentTransition'},
            'six independently pinned controls, with historical and current originals separate')
    for role,path in (('parent',PREP/'gnu_seam.py'),('supervisor',SELF),
                      ('core',CORE),('packet',PACKET),('retained',RETAINED),
                      ('currentTransition',TRANSITION)):
        closed_pin(request['sources'][role],path)
    require(request['sources']['core']['bytes'] == CORE_BYTES and
            request['sources']['core']['sha256'] == CORE_SHA256 and
            request['sources']['packet']['bytes'] == PACKET_BYTES and
            request['sources']['packet']['sha256'] == PACKET_SHA256 and
            request['sources']['retained']['bytes'] == RETAINED_BYTES and
            request['sources']['retained']['sha256'] == RETAINED_SHA256 and
            request['sources']['currentTransition']['bytes'] == TRANSITION_BYTES and
            request['sources']['currentTransition']['sha256'] == TRANSITION_SHA256,
            'fixed whole reviewed library, packet, original19 and current transition capsules')
    for name in ('driver','python','policyLibrary'):
        closed_pin(request[name])
    require(request['policyLibrary']['path'] == str(LIBRARY) and
            request['policyLibrary']['sha256'] == LIBRARY_SHA256,
            'same pinned separate seccomp policy library')
    require(type(request['parentInputReadBytes']) is int and
            0 <= request['parentInputReadBytes'] < 234881024 and
            re.fullmatch('[0-9a-f]{64}',request['parentInputSummarySHA256']) is not None,
            'explicit prior original input-read accounting')
    require(type(request['parentWorkDeadline']) in (int,float) and
            START < request['parentWorkDeadline'] <= START+60,
            'remaining unchanged outer work interval')
    require(type(request['ownedDirectories']) is dict and
            set(request['ownedDirectories']) == {str(PREP),str(OUTPUT),str(TEMPORARY)},
            'exact fresh preparation/output/temporary ownership')
    for path,pin in request['ownedDirectories'].items():
        require(type(pin) is list and len(pin) == 5 and
                all(type(x) is str and x.isdecimal() for x in pin),
                'actual complete five-field owner')
        owned_directory(path,pin)
    env = request['environment']
    required = {'PATH':'/usr/bin:/bin','LC_ALL':'C','LANG':'C','TZ':'UTC','CC':CC,
                'TMPDIR':str(TEMPORARY)}
    require(type(env) is dict and set(env) in (set(required),set(required)|{'HOME'})
            and all(type(k) is str and type(v) is str and len(k)+len(v) <= 8192
                    and '\x00' not in k+v for k,v in env.items())
            and all(env.get(k) == value for k,value in required.items())
            and dict(os.environ) == env,'exact closed environment without loader/compiler injection')
    parent = process_identity(os.getppid())
    require(parent == request['parentProcess'] and parent['startTicks'] > 0,
            'same actual live parent identity')
    require(namespace_ids() == request['parentNamespaces'],'same inherited parent namespaces')
    current = process_identity(os.getpid())
    require(current['pid'] == current['pgid'] == current['sid'] == os.getpid()
            and current['ppid'] == parent['pid'] and current['startTicks'] > 0,
            'same actual f9 group leader')
    return parent,current

def packet_shape(packet):
    require(type(packet) is dict and packet['selectedSourceCounts'] ==
            {'total':23,'bytes':44029,'cgoGo':6,'c':12,'header':4,'gnuAssembly':1}
            and len(packet['metadataCommands']) == 15 and
            len(packet['dependencyCommands']) == 33 and
            packet['counts'] == {'gccMetadataAndDryRun':15,'dependencyOnlyPreprocessors':33,
                'totalFixedGCCInvocations':48,'maximumLoaderListInvocations':5,
                'maximumTopLevelSerialInvocations':53},
            'exact complete frozen packet counts')
    for commands in (packet['metadataCommands'],packet['dependencyCommands']):
        for index,spec in enumerate(commands):
            require(spec['index'] == index and spec['argv'][0] == CC and
                    spec['cwd'] in ('/var/lib',
                        '/mnt/development/toolchains/go1.27.4/go/src/net',
                        '/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo'),
                    'ordered fixed command packet')
            raw = spec['stdinUTF8'].encode('utf-8')
            require(len(raw) == spec['stdin']['bytes'] and
                    hashlib.sha256(raw).hexdigest() == spec['stdin']['sha256'] and
                    hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
                        == spec['stdin']['gitBlob'],'whole fixed stdin SHA256 and Git blob')
    require(sum(x['stdin']['bytes'] for x in
                packet['metadataCommands']+packet['dependencyCommands']) == 49818,
            'complete fixed stdin byte count')

def admit_parent_pin(inputs, logical, role, pin):
    closed_pin(pin)
    # The expected bytes/full11 are unchanged; only the explicit logical alias
    # is passed to the reviewed resolver, then the physical path rejoins.
    record = inputs.admit(logical,role,{**pin,'path':logical})
    require(as_pin(record) == pin,'parent-to-child whole physical input join')
    return record

def complete_observation(inputs, controls, ready_pin, command_summary, error):
    final_inputs = None
    checks = {'inputAudit':False,'sourceControls':False,'temporaryEmpty':False,
              'noResidualGroupMembers':False,'samePolicy':False,
              'postWriteInputAudit':False,'postWriteSources':False,'postWriteResources':False}
    if inputs is not None:
        try:
            inputs.audit()
            checks['inputAudit'] = True
            for pin in controls:
                audit_control(pin)
            checks['sourceControls'] = True
            temporary_empty()
            checks['temporaryEmpty'] = True
            require(not group_references(),'no GNU descendant remains before final observation')
            checks['noResidualGroupMembers'] = True
            require(namespace_ids() == _policy['afterNamespaces'] and
                    status_fields() == _policy['restrictedStatus'] and
                    closed_network_snapshot(False)['stableTopology'] ==
                        _policy['networkAfter']['stableTopology'],
                    'same final namespaces, capabilities and no-egress topology')
            checks['samePolicy'] = True
            final_inputs = inputs.summary()
        except BaseException as exc:
            if error is None:
                error = {'type':type(exc).__name__,'message':str(exc)[:2048]}
            else:
                _final_errors.append({'type':type(exc).__name__,'message':str(exc)[:2048]})
            if final_inputs is None:
                final_inputs = inputs.summary()
    observation = {'schema':'pinkha-journal68-gnu-continuation-observation-v4',
        'status':'PROVISIONAL_GNU_OBSERVATION_CANDIDATE_NOT_JOB_ACCEPTANCE',
        'completed':error is None,'error':error,'finalErrors':list(_final_errors),
        'sourceControls':controls,'boundaryReady':ready_pin,'policy':_policy,
        'commandSummary':command_summary,'attempts':_attempts,
        'retainedPrefixQualification':None if _retained is None else _retained['summary'],
        'currentTransitionQualification':None if _retained is None else _retained['currentTransition'],
        'currentRefreshQualification':None if _retained is None else _retained['currentRefresh'],
        'additionalRefreshQualification':None if _retained is None else _retained['additionalRefresh'],
        'retainedAttempts':[] if _retained is None else _retained['observation']['attempts'],
        'retainedDryRunNetParsed':_retained_dry_run,
        'retainedOriginalOutputBytes':_retained_output_bytes,
        'combinedOriginalActionOutputBytes':_retained_output_bytes+_total_original_output,
        'declaredFixedGCCActions':48,'declaredMaximumLoaderActions':5,
        'actualDirectChildrenWithHandles':len(_known_children),
        'childLaunchEffectUncertainCount':_child_launch_errors,
        'observedDirectChildIdentities':_known_children,
        'allDirectChildrenReaped':all(x['directReaped'] for x in _attempts
                                     if x['launchReturnedHandle']),
        'actualOriginalActionOutputBytes':_total_original_output,
        'inputLedger':final_inputs,
        'inputReferencePaths':[path for path,_index in sorted(_input_indices.items(),
                                                            key=lambda item:item[1])],
        'parentInputReadBytesIncluded':_parent_input_read_bytes,
        'parentInputSummarySHA256':_parent_input_sha,
        'finalChecksBeforePersistence':dict(checks),'resourceSamples':list(_resources),
        'createdArtifacts':list(_created),'elapsedBeforePersistenceSeconds':time.monotonic()-START,
        'limits':{'workSeconds':50,'perActionSeconds':5,'finalSeconds':58,
                  'rawBytes':MAX_RAW,'gzipBytes':MAX_GZIP,'allOriginalOutputBytes':MAX_ALL_ACTION_OUTPUT,
                  'gnuFSIZEBytes':0,'supervisorFSIZEBytes':8388608,'ownedAllocationBytes':16777216},
        'scope':{'gnuMetadataAndDependencyActionsOnly':True,'goInvocations':0,
                 'cCompilations':0,'assemblerOrLinkerEntries':0,'testEvents':0,
                 'sourceOrCacheMutationAuthorized':False,'futureBuildAcceptance':False,
                 'reportedNewBytesArePostProbeWitnesses':True}}
    raw = canonical(observation)+b'\n'
    require(len(raw) <= MAX_RAW,'complete original observation fits fixed raw cap')
    compressed = gzip.compress(raw,compresslevel=6,mtime=0)
    require(len(compressed) <= MAX_GZIP,'complete gzip fits fixed cap')
    require(gzip.decompress(compressed) == raw and
            struct.unpack('<II',compressed[-8:]) == (zlib.crc32(raw)&0xffffffff,len(raw)),
            'complete bounded own gzip raw/CRC/ISIZE')
    pin = exclusive_bytes(OBSERVATION,compressed)
    if inputs is not None:
        inputs.audit()
        checks['postWriteInputAudit'] = True
    for control in controls:
        audit_control(control)
    checks['postWriteSources'] = True
    temporary_empty()
    require(not group_references(),'no remaining GNU descendants after persistence')
    resource_check(True)
    checks['postWriteResources'] = True
    require(not FDS and not SOCKETS and self_fds() == [0,1,2],'all explicit supervisor FDs closed')
    qualified = (error is None and not _final_errors and all(checks.values()) and
                 all(x['normalDirectCompletion'] for x in _attempts) and
                 _child_launch_errors == 0 and _live_child is None)
    return {'schema':'pinkha-journal68-gnu-supervisor-continuation-terminal-v4',
            'status':'SUPERVISOR_OBSERVATION_COMPLETE_REQUIRES_ORIGINAL_F9_AND_JOB'
                     if qualified else 'FAIL_UNQUALIFIED_GNU_OBSERVATION',
            'qualifiedSupervisorOnly':qualified,'observation':pin,
            'rawBytes':len(raw),'rawSHA256':hashlib.sha256(raw).hexdigest(),
            'gzipCRC32':zlib.crc32(raw)&0xffffffff,'gzipISIZE':len(raw),
            'boundaryReady':ready_pin,'actualAttempts':len(_attempts),
            'actualDirectChildren':len(_known_children),'originalOutputBytes':_total_original_output,
            'retainedSuccessfulActions':0 if _retained is None else 19,
            'currentTransitionCapsule':None if _retained is None else
                _retained['currentTransition']['capsule'],
            'retainedTransitionPayloadBytes':0 if _retained is None else
                _retained['currentTransition']['retainedTransitionPayloadBytes'],
            'currentRefreshCapsule':None if _retained is None else _retained['currentRefresh']['capsule'],
            'retainedRefreshPayloadBytes':0 if _retained is None else
                _retained['currentRefresh']['retainedRefreshPayloadBytes'],
            'additionalRefreshCapsule':None if _retained is None else _retained['additionalRefresh']['capsule'],
            'retainedAdditionalRefreshPayloadBytes':0 if _retained is None else
                _retained['additionalRefresh']['retainedAdditionalRefreshPayloadBytes'],
            'retainedOriginalOutputBytes':_retained_output_bytes,
            'combinedOriginalOutputBytes':_retained_output_bytes+_total_original_output,
            'finalChecks':checks,'allExplicitFDsClosed':True,
            'createdArtifacts':list(_created),'elapsedSeconds':time.monotonic()-START,
            'error':error,'requiresOriginalGroupAndJob':True}

def main():
    global DEADLINE,_owned,_environment,_final_deadline,_stage,_policy
    global _parent_input_read_bytes,_parent_input_sha,_final_errors
    global _retained,_retained_dry_run,_retained_output_bytes
    require(sys.platform == 'linux' and os.uname().machine == 'aarch64' and
            os.uname().nodename == 'torah-social' and sys.byteorder == 'little' and
            struct.calcsize('P') == 8 and sys.flags.isolated == 1 and
            sys.flags.optimize == 0 and sys.dont_write_bytecode,
            'fixed unoptimized isolated torah-social aarch64 Python')
    require(os.getuid() == os.geteuid() == 0 and os.getpid() == os.getpgrp() == os.getsid(0)
            and os.getcwd() == '/var/lib','one actual f9 group and fixed starting CWD')
    require(len(sys.argv) == 4 and sys.argv[0] == str(SELF) and
            sys.argv[1] == str(REQUEST) and re.fullmatch('[1-9][0-9]{0,5}',sys.argv[2]) and
            re.fullmatch('[0-9a-f]{64}',sys.argv[3]),'fixed bounded original request CLI')
    require(signal.getitimer(signal.ITIMER_REAL) == (0.0,0.0) and
            not signal.pthread_sigmask(signal.SIG_BLOCK,[]),'clean inherited setup signals')
    _policy,_final_errors = {},[]
    _parent_input_read_bytes,_parent_input_sha = 0,None
    _retained,_retained_dry_run,_retained_output_bytes = None,None,0
    _final_deadline = START+FINAL_SECONDS
    DEADLINE = START+SETUP_SECONDS
    for number in SIGNALS:
        signal.signal(number,interrupted)
    signal.setitimer(signal.ITIMER_REAL,max(.001,DEADLINE-time.monotonic()))
    inputs, controls, ready_pin, command_summary, error = None,[],None,None,None
    try:
        _stage = 'source-request-admission'
        inherited = no_inherited_descriptors()
        require(os.readlink('/proc/self/fd/1') ==
                str(OUTPUT/'commands'/'gnu-metadata'/'original.log'),
                'exact unchanged f9 original log basename')
        limit_headroom()
        request_raw,request_pin = read_fixed(REQUEST,int(sys.argv[2]),sys.argv[3],65536)
        request = parse(request_raw)
        parent,leader = validate_request(request)
        _owned = dict(request['ownedDirectories'])
        _environment = dict(request['environment'])
        _final_deadline = min(START+FINAL_SECONDS,request['parentWorkDeadline'])
        require(time.monotonic()+8 < _final_deadline,'finite finalization reserve remains')
        DEADLINE = min(START+SETUP_SECONDS,_final_deadline-8)
        signal.setitimer(signal.ITIMER_REAL,max(.001,DEADLINE-time.monotonic()))
        resource_check(True)
        controls = [request_pin,*request['sources'].values()]
        source_bytes = {role:audit_control(pin) for role,pin in request['sources'].items()}
        core = core_module(source_bytes['core'])
        packet = parse(source_bytes['packet'])
        packet_shape(packet)
        inputs = core.Inputs(packet['selectedSources'],input_checkpoint)
        _retained = inputs.restore_retained_prefix(source_bytes['retained'],source_bytes['packet'],
                                                   source_bytes['currentTransition'])
        require(request['retainedPrefixQualification'] == _retained['summary'] and
                request['currentTransitionQualification'] == _retained['currentTransition'] and
                request['currentRefreshQualification'] == _retained['currentRefresh'] and
                request['additionalRefreshQualification'] == _retained['additionalRefresh'],
                'parent and child independently join original19 and separate current observations')
        _retained_output_bytes = core.RETAINED_OUTPUT_BYTES
        _parent_input_read_bytes = request['parentInputReadBytes']
        _parent_input_sha = request['parentInputSummarySHA256']
        inputs.charge(_parent_input_read_bytes)
        for row in packet['selectedSources']:
            inputs.admit(row['path'],'source')
        driver = admit_parent_pin(inputs,CC,'driver',request['driver'])
        python = admit_parent_pin(inputs,request['python']['path'],'python',request['python'])
        require(os.readlink('/proc/self/exe') == python['path'],'same actual admitted Python executable')
        library = admit_parent_pin(inputs,str(LIBRARY),'policy-library',request['policyLibrary'])
        before_ns = namespace_ids()
        before_status = status_fields()
        before_mounts = mountinfo()
        require(hashlib.sha256(('\n'.join(row['raw'] for row in before_mounts)+'\n').encode()).hexdigest()
                == request['parentMountinfoSHA256'],'same actual parent mount table')
        libc = libc_interface()
        libc.mount.argtypes = [ctypes.c_char_p,ctypes.c_char_p,ctypes.c_char_p,
                               ctypes.c_ulong,ctypes.c_void_p]
        libc.mount.restype = ctypes.c_int
        _stage = 'private-readonly-no-egress-setup'
        checked_zero(libc.unshare(CLONE_NEWNS | CLONE_NEWNET),'new child-only mount/network namespaces')
        after_ns = namespace_ids()
        require(after_ns['mnt'] != before_ns['mnt'] and after_ns['net'] != before_ns['net']
                and all(after_ns[k] == before_ns[k] for k in before_ns if k not in ('mnt','net')),
                'only the two declared new namespaces')
        checked_zero(libc.mount(None,b'/',None,MS_REC | MS_PRIVATE,None),'private mount propagation')
        mounts = readonly_mounts(libc,inputs,before_mounts)
        # Reopen through the final mounted path, never an old mount descriptor.
        library_fd,library_physical = inputs.resolve_open(str(LIBRARY),os.O_RDONLY | os.O_NOATIME)
        try:
            require(library_physical == library['path'] and
                    strings(os.fstat(library_fd)) == library['metadata11'] and
                    os.fstatvfs(library_fd).f_flag & os.ST_RDONLY,'actual final readonly policy library')
            first_net = closed_network_snapshot(True)
            capabilities = restrict_capabilities(libc)
            library_object,numbers,rules = load_filter(library_fd)
            require(strings(os.fstat(library_fd)) == library['metadata11'],
                    'strict loaded policy-library full11 including atime')
        finally:
            os.close(library_fd)
        restricted = status_fields()
        require(all(int(restricted[k],16) == 0 for k in
                    ('CapInh','CapPrm','CapEff','CapBnd','CapAmb')) and
                restricted['NoNewPrivs'] == '1' and restricted['Seccomp'] == '2' and
                int(restricted['Seccomp_filters']) == int(before_status['Seccomp_filters'])+1,
                'all capability sets zero and exactly one additional filter')
        negatives = negative_controls(libc,numbers)
        last_net = closed_network_snapshot(False)
        require(first_net['stableTopology'] == last_net['stableTopology'] and
                namespace_ids() == after_ns and status_fields() == restricted,
                'stable denied-network policy after all fifteen negative controls')
        inputs.audit()
        for pin in controls:
            audit_control(pin)
        temporary_empty()
        close_fds()
        require(not FDS and not SOCKETS and self_fds() == [0,1,2],
                'no namespace/library/source/foreign descriptors remain before first action')
        _policy = {'schema':'pinkha-journal68-gnu-readonly-no-egress-policy-v1',
                   'parentProcess':parent,'leader':leader,'standardDescriptors':inherited,
                   'beforeNamespaces':before_ns,'afterNamespaces':after_ns,
                   'restrictedStatus':restricted,'readonlyMounts':mounts,
                   'networkBefore':first_net,'networkAfter':last_net,'negativeControls':negatives,
                   'capabilitiesDropped':capabilities,'syscallRuleCount':RULE_COUNT,
                   'syscallRulesSHA256':RULE_SHA256,'driver':as_pin(driver),
                   'python':as_pin(python),'policyLibrary':as_pin(library),
                   'sourceControls':controls,'samePrivateGroupRequired':True,
                   'GNUEntryCountAtPolicyReceipt':0,'noCompileOrTestAcceptance':True}
        ready_raw = canonical({'schema':'pinkha-journal68-gnu-boundary-ready-v1',
            'status':'POLICY_ARMED_BEFORE_GNU_NOT_ACTION_OR_JOB_ACCEPTANCE',
            'request':request_pin,'policy':_policy})+b'\n'
        require(len(ready_raw) <= MAX_RECEIPT_BYTES,'bounded original policy receipt')
        ready_pin = exclusive_bytes(RECEIPT,ready_raw)
        _stage = 'fixed-GNU-actions'
        DEADLINE = min(START+WORK_SECONDS,_final_deadline-8)
        check_time()
        signal.setitimer(signal.ITIMER_REAL,max(.001,DEADLINE-time.monotonic()))
        command_summary = observe_commands(packet,inputs,core,driver)
        require(not inputs.unadmitted_leaves,
                'successful fixed sequence has no observed but unadmitted leaf')
        require(not group_references(),'all GNU descendants gone while supervisor stays live')
    except BaseException as exc:
        error = {'type':type(exc).__name__,'message':str(exc)[:2048],'stage':_stage}
    finally:
        _stage = 'bounded-finalization'
        DEADLINE = _final_deadline
        signal.setitimer(signal.ITIMER_REAL,max(.001,DEADLINE-time.monotonic()))
        try:
            close_sockets()
            close_fds()
            require(_live_child is None,'no unreaped direct GNU child at finalization')
            if _owned:
                terminal = complete_observation(inputs,controls,ready_pin,command_summary,error)
            else:
                terminal = {'schema':'pinkha-journal68-gnu-supervisor-continuation-terminal-v4',
                            'status':'FAIL_UNQUALIFIED_GNU_OBSERVATION','qualifiedSupervisorOnly':False,
                            'error':error,'createdArtifacts':list(_created),'actualAttempts':len(_attempts)}
            wire = canonical(terminal)+b'\n'
            require(len(wire) <= 16384,'bounded supervisor terminal record')
            check_time()
            sys.stdout.buffer.write(wire)
            sys.stdout.buffer.flush()
            check_time()
            signal.setitimer(signal.ITIMER_REAL,0)
            raise SystemExit(0 if terminal['qualifiedSupervisorOnly'] else 1)
        except SystemExit:
            raise
        except BaseException as final_error:
            try:
                message = canonical({'schema':'pinkha-journal68-gnu-supervisor-final-failure-v1',
                    'status':'FAIL','error':{'type':type(final_error).__name__,
                    'message':str(final_error)[:2048]},'priorError':error,
                    'createdArtifacts':list(_created),'attempts':len(_attempts),
                    'payloadOutputsRetainedCompletely':False})+b'\n'
                if len(message) <= 8192:
                    os.write(2,message)
            finally:
                raise SystemExit(1)

if __name__ == '__main__':
    main()
