#!/usr/bin/env python3
"""One journal68 command with GNU5 roots: private inputs/cache lowers, no sockets.

This setup stays inside the unchanged f9 group and execs the one admitted Go
command in the same PID. The parent owns fresh input/GNU/cache admission,
physical fixture and tmpfs budgets, original events and terminal qualification.
READY is pre-exec policy evidence only; it cannot qualify a test or a job.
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
import resource
import signal
import socket
import stat
import struct
import sys
import time

OUTPUT = Path("/mnt/development/projects/evidence/pinkha-c-journal68-sdk827-component-20261129-shm-attempt1")
SOURCE = Path("/var/lib/pinkha-w1-structural-sdk827-20261129-metadata1/candidate")
PREP = Path("/mnt/development/projects/evidence/pinkha-c-journal68-sdk827-component-20261129-shm-preparation1")
BUILD = Path("/dev/shm/pinkha-c-journal68-sdk827-component-20261129-attempt1")
SELF = PREP/'journal_boundary.py'
REQUEST = OUTPUT/'request.json'
RECEIPT = OUTPUT/'boundary-ready.json'
LIBRARY = Path('/usr/lib/aarch64-linux-gnu/libseccomp.so.2.5.5')
LIBRARY_SHA256 = '3d128123b494ca9e88f3c237b0912397145af1754e86ea99f460af6857441f19'
GO = '/mnt/development/toolchains/go1.27.4/go/bin/go'
GO_BYTES = 15863091
GO_SHA256 = '59c65090beeda377c09007eb8fae1c6aadf0a7b551e65ee13d461092d29e8005'
BASE_TAIL = ['test','-json','-x','-work','-count=1','-p=1','-parallel=1',
             '-timeout=120s','-run',"^(TestStructuralEditorGroupJournalFirstEnvelopeAndColdRead|TestStructuralEditorGroupJournalDurabilityFailureKeepsFirst|TestStructuralEditorGroupJournalImmutableCollisions|TestStructuralEditorGroupJournalOwnTransactionAndCancellation|TestStructuralEditorGroupJournalBindingAndValueRefusals|TestStructuralEditorGroupJournalCanonicalStoredBody|TestStructuralEditorGroupJournalInclusiveLimits|TestStructuralEditorGroupJournalOperationNamespaceAndForeignStore)$"]
REQUIRED_ENV = json.loads("{\"CC\":\"/usr/bin/aarch64-linux-gnu-gcc-13\",\"CGO_ENABLED\":\"1\",\"CXX\":\"/usr/bin/aarch64-linux-gnu-g++-13\",\"GOARCH\":\"arm64\",\"GOCACHE\":\"/dev/shm/pinkha-c-journal68-sdk827-component-20261129-attempt1/cache-view\",\"GOENV\":\"off\",\"GOFLAGS\":\"-mod=readonly\",\"GOMAXPROCS\":\"2\",\"GOMEMLIMIT\":\"256MiB\",\"GOMODCACHE\":\"/root/go/pkg/mod\",\"GOOS\":\"linux\",\"GOPROXY\":\"off\",\"GOROOT\":\"/mnt/development/toolchains/go1.27.4/go\",\"GOSUMDB\":\"off\",\"GOTMPDIR\":\"/dev/shm/pinkha-c-journal68-sdk827-component-20261129-attempt1/temporary\",\"GOTOOLCHAIN\":\"local\",\"GOWORK\":\"off\",\"LANG\":\"C.UTF-8\",\"LC_ALL\":\"C.UTF-8\",\"PATH\":\"/mnt/development/toolchains/go1.27.4/go/bin:/usr/bin:/bin\",\"PYTHONDONTWRITEBYTECODE\":\"1\",\"TMPDIR\":\"/dev/shm/pinkha-c-journal68-sdk827-component-20261129-attempt1/compiler-tmp\",\"TZ\":\"UTC\",\"XDG_CACHE_HOME\":\"/dev/shm/pinkha-c-journal68-sdk827-component-20261129-attempt1/xdg-cache\",\"XDG_CONFIG_HOME\":\"/dev/shm/pinkha-c-journal68-sdk827-component-20261129-attempt1/xdg-config\",\"GOPATH\":\"/dev/shm/pinkha-c-journal68-sdk827-component-20261129-attempt1/gopath\"}")
READONLY_ROOTS = json.loads("[{\"name\":\"sdk\",\"path\":\"/var/lib/pinkha-w1-structural-sdk827-20261129-metadata1/candidate\",\"executable\":false},{\"name\":\"module\",\"path\":\"/root/go/pkg/mod\",\"executable\":false},{\"name\":\"goroot\",\"path\":\"/mnt/development/toolchains/go1.27.4/go\",\"executable\":true},{\"name\":\"controls\",\"path\":\"/mnt/development/projects/evidence/pinkha-c-journal68-sdk827-component-20261129-shm-preparation1\",\"executable\":false},{\"name\":\"queue-candidate\",\"path\":\"/mnt/development/projects/evidence/pinkha-w1-generated-ram-custody-20261128-attempt2/queue-candidate\",\"executable\":false},{\"name\":\"structural-candidate\",\"path\":\"/mnt/development/projects/evidence/pinkha-w1-generated-ram-custody-20261128-attempt2/structural/cache-upper/candidate\",\"executable\":false},{\"name\":\"structural-baseline\",\"path\":\"/mnt/development/projects/evidence/pinkha-w1-generated-ram-custody-20261128-attempt2/structural/cache-upper/baseline\",\"executable\":false}]")
LOWER_SPECS = json.loads("[{\"name\":\"queue-candidate\",\"path\":\"/mnt/development/projects/evidence/pinkha-w1-generated-ram-custody-20261128-attempt2/queue-candidate\",\"owner\":[2064,1055931,16832,0,0]},{\"name\":\"structural-candidate\",\"path\":\"/mnt/development/projects/evidence/pinkha-w1-generated-ram-custody-20261128-attempt2/structural/cache-upper/candidate\",\"owner\":[2064,964797,16832,0,0]},{\"name\":\"structural-baseline\",\"path\":\"/mnt/development/projects/evidence/pinkha-w1-generated-ram-custody-20261128-attempt2/structural/cache-upper/baseline\",\"owner\":[2064,964796,16832,0,0]}]")
LOWER_PATHS = [row['path'] for row in LOWER_SPECS]
LOWER_OPTION = ':'.join(LOWER_PATHS)
TEST_REQUEST = OUTPUT/'test-entry-request.json'
TEST_SHIM = PREP/'journal_test_exec.py'
FIXTURES = OUTPUT/'fixtures'
CLONE_NEWNS = 0x00020000
CLONE_NEWNET = 0x40000000
MS_RDONLY, MS_NOSUID, MS_NODEV, MS_NOEXEC = 1, 2, 4, 8
MS_REMOUNT, MS_NOATIME, MS_BIND, MS_REC, MS_PRIVATE = 32, 1024, 4096, 16384, 1 << 18
SECURE_BITS = 0xEF
NAMESPACE_BITS = [128,131072,33554432,67108864,134217728,268435456,536870912,1073741824]
DENY_SYSCALLS = ["setns","unshare","mount","umount2","move_mount","open_tree","fsopen","fsconfig","fsmount","fspick","mount_setattr","ptrace","process_vm_readv","process_vm_writev","pidfd_getfd","open_by_handle_at","bpf","io_uring_setup","io_uring_enter","io_uring_register","capset","setsid","setpgid"]
NETWORK_DENY_SYSCALLS = ["socket","socketpair","connect","bind","listen","accept","accept4","sendto","sendmsg","sendmmsg","recvfrom","recvmsg","recvmmsg","shutdown","getsockname","getpeername","setsockopt","getsockopt"]
RULE_COUNT = 50
RULE_SHA256 = "252544bde5cb70f0d11ae322100896c84a112bced086c627c4851cabe65b048c"
SETUP_SECONDS = 10
MAX_PROC_BYTES = 32768
MAX_RECEIPT_BYTES = 131072
MOUNTINFO_CAP = 1048576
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

def directory_identity(fd):
    st = os.fstat(fd)
    require(stat.S_ISDIR(st.st_mode) and st.st_uid == 0 and
            stat.S_IMODE(st.st_mode) == 0o700, 'owned private directory')
    return [st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid]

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

guard = check_time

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


def exact_pin(value, metadata=False):
    wanted = {'path','bytes','sha256'} | ({'metadata'} if metadata else set())
    require(type(value) is dict and set(value) == wanted and
            type(value['path']) is str and Path(value['path']).is_absolute() and
            type(value['bytes']) is int and value['bytes'] > 0 and
            type(value['sha256']) is str and re.fullmatch('[0-9a-f]{64}',value['sha256']),
            'closed complete artifact pin')
    if metadata:
        without_atime(value['metadata'])
    return value


def without_atime(meta):
    require(type(meta) is list and len(meta) == 11 and
            all(type(item) is int for item in meta), 'exact eleven-field identity')
    return meta[:8] + meta[9:]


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


def hash_elf(path, count, sha, maximum):
    require(type(count) is int and 0 < count <= maximum and
            type(sha) is str and re.fullmatch('[0-9a-f]{64}', sha),
            'mandatory bounded ELF pin')
    fd = physical_open(path, os.O_RDONLY | os.O_NOATIME)
    before = os.fstat(fd)
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and
            before.st_size == count and not(stat.S_IMODE(before.st_mode) & 0o6022),
            'ordinary immutable ELF input')
    digest, total, magic = hashlib.sha256(), 0, b''
    while total <= count:
        check_time()
        part = os.read(fd, min(65536, count-total+1))
        if not part:
            break
        if not magic:
            magic = part[:4]
        digest.update(part)
        total += len(part)
    require(total == count and magic == b'\x7fELF' and digest.hexdigest() == sha and
            full_identity(os.fstat(fd)) == full_identity(before),
            'whole exact ELF hash and all eleven metadata fields')
    named = physical_open(path, os.O_PATH)
    try:
        require(full_identity(os.fstat(named)) == full_identity(before),
                'same named executable/library')
    finally:
        close_fd(named)
    return fd, {'path': str(path), 'bytes': count, 'sha256': sha,
                'metadata': full_identity(before)}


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


def source_mounts(libc, expected, before_rows):
    result = []
    for spec in READONLY_ROOTS:
        path = spec['path']
        wanted = expected[spec['name']]
        fd = physical_open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOATIME)
        require(full_identity(os.fstat(fd)) == wanted, 'exact source root before self-bind')
        original = containing_mount(before_rows, path)
        require(not any(row['mountPoint'] != path and below(row['mountPoint'], path)
                        for row in before_rows), 'no nested source mount')
        checked_zero(libc.mount(path.encode(), path.encode(), None, MS_BIND, None),
                     'same-process private source bind')
        flags = MS_BIND | MS_REMOUNT | MS_RDONLY | MS_NOSUID | MS_NODEV | MS_NOATIME
        if not spec['executable']:
            flags |= MS_NOEXEC
        checked_zero(libc.mount(None, path.encode(), None, flags, None),
                     'role-specific read-only source remount')
        rows = [row for row in mountinfo() if row['mountPoint'] == path]
        require(len(rows) == 1, 'one exact readonly source self-bind')
        row = rows[0]
        options = {'ro', 'nosuid', 'nodev', 'noatime'}
        if not spec['executable']:
            options.add('noexec')
        # A descriptor opened before bind/remount still denotes the previous
        # mount. Reopen through the final mounted path before checking readonly.
        mounted_fd = physical_open(path,os.O_RDONLY | os.O_DIRECTORY | os.O_NOATIME)
        require(options <= set(row['options']) and 'rw' not in row['options'] and
                (not spec['executable'] or 'noexec' not in row['options']) and
                private_mount(row) and row['majorMinor'] == original['majorMinor'] and
                row['fileSystemType'] == original['fileSystemType'] and
                row['root'] == expected_bind_root(path, original) and
                full_identity(os.fstat(fd)) == wanted and
                full_identity(os.fstat(mounted_fd)) == wanted and
                os.fstatvfs(mounted_fd).f_flag & os.ST_RDONLY,
                'physical identity and exact readonly mounted-path correspondence')
        if spec['name'] == 'sdk':
            # Relative Go reads must start on the new readonly bind, never the
            # original CWD reference inherited from f9 before namespace setup.
            os.fchdir(mounted_fd)
            cwd_fd = acquired_fd(lambda: os.open('.',os.O_RDONLY | os.O_DIRECTORY |
                                      os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NOATIME))
            require(os.getcwd() == path and full_identity(os.fstat(cwd_fd)) == wanted and
                    os.fstatvfs(cwd_fd).f_flag & os.ST_RDONLY,
                    'actual current working directory uses the readonly SDK bind')
            close_fd(cwd_fd)
        close_fd(mounted_fd)
        close_fd(fd)
        result.append({'name': spec['name'], 'path': path, 'metadata': wanted,
                       'executable': spec['executable'], 'mount': row})
    return result


def journal_logical_argv(request):
    value=request['testEntryRequest']
    exact_pin(value)
    require(value['path']==str(TEST_REQUEST) and value['bytes']<=65536,
            'fixed independent test-entry request')
    python=request['python']['path']
    require(type(python) is str and re.fullmatch(r'/usr/bin/python3(?:\.[0-9]+)?',python),
            'one actual admitted Python executable for Go -exec')
    parts=[python,'-I','-B',str(TEST_SHIM),str(value['bytes']),value['sha256']]
    require(all(re.fullmatch(r'[A-Za-z0-9_./:+-]+',x) for x in parts),
            'literal no-shell Go StringsFlag words')
    return [GO,*BASE_TAIL,'-exec',' '.join(parts),'./internal/migrationintent']

def system_mounts(libc, specs, before_rows):
    require(type(specs) is list and 2<=len(specs)<=6,'finite observed GNU5 physical roots')
    allowed={'/usr/bin':True,'/usr/lib':True,'/usr/lib64':True,
             '/usr/libexec/gcc/aarch64-linux-gnu/13':True,
             '/usr/include':False,'/etc/ld.so.cache':False}
    require(len({x['path'] for x in specs})==len(specs) and
            {'/usr/bin','/usr/lib','/usr/include','/usr/libexec/gcc/aarch64-linux-gnu/13'}
            <={x['path'] for x in specs},
            'required deduplicated physical GNU roots, no filesystem discovery')
    result=[]
    for spec in sorted(specs,key=lambda x:(x['path'].count('/'),x['path'])):
        check_time()
        require(type(spec) is dict and set(spec)=={'path','metadata11','executable','directory'} and
                spec['path'] in allowed and type(spec['executable']) is bool and
                spec['executable']==allowed[spec['path']] and
                type(spec['directory']) is bool and
                spec['directory']==(spec['path']!='/etc/ld.so.cache'),
                'closed actual GNU mount role')
        wanted=spec['metadata11']
        require(type(wanted) is list and len(wanted)==11 and
                all(type(x) is str and x.isdecimal() and x==str(int(x)) for x in wanted),
                'actual GNU full11 strings')
        wanted=[int(x) for x in wanted]
        path=spec['path']
        flags=os.O_PATH|(os.O_DIRECTORY if spec['directory'] else 0)
        old=physical_open(path,flags)
        mounted=None
        try:
            require(full_identity(os.fstat(old))==wanted,'same observed GNU physical root')
            original=containing_mount(before_rows,path)
            require(not any(row['mountPoint']!=path and below(row['mountPoint'],path)
                            for row in before_rows),'no hidden GNU nested mount')
            checked_zero(libc.mount(path.encode(),path.encode(),None,MS_BIND,None),
                         'private same-source GNU bind')
            permissions=MS_BIND|MS_REMOUNT|MS_RDONLY|MS_NOSUID|MS_NODEV|MS_NOATIME
            if not spec['executable']:
                permissions|=MS_NOEXEC
            checked_zero(libc.mount(None,path.encode(),None,permissions,None),
                         'exact GNU readonly/noatime role')
            selected=[r for r in mountinfo() if r['mountPoint']==path]
            require(len(selected)==1,'one actual GNU role mount')
            row=selected[0]
            expected={'ro','nosuid','nodev','noatime'}|(
                set() if spec['executable'] else {'noexec'})
            mounted=physical_open(path,flags)
            require(full_identity(os.fstat(mounted))==wanted and
                    full_identity(os.fstat(old))==wanted and
                    os.fstatvfs(mounted).f_flag&os.ST_RDONLY and expected<=set(row['options']) and
                    'rw' not in row['options'] and
                    (not spec['executable'] or 'noexec' not in row['options']) and
                    private_mount(row) and row['majorMinor']==original['majorMinor'] and
                    row['fileSystemType']==original['fileSystemType'] and
                    row['root']==expected_bind_root(path,original),
                    'actual final GNU mounted descriptor and original source identity')
            result.append({**spec,'mount':row})
        finally:
            if mounted is not None:
                close_fd(mounted)
            close_fd(old)
    return result

def writable_bind(libc,path,wanted,before_rows,filesystem,executable):
    require(path in (str(OUTPUT),str(BUILD)),'only the two fresh owner roots')
    fd=physical_open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOATIME)
    try:
        require(directory_identity(fd)==wanted,'actual fresh writable root owner')
        original=containing_mount(before_rows,path)
        require(original['fileSystemType']==filesystem and
                not any(below(r['mountPoint'],path) for r in before_rows),
                'no previous or hidden writable root mount')
        checked_zero(libc.mount(path.encode(),path.encode(),None,MS_BIND,None),
                     'private fresh owned writable bind')
        flags=MS_BIND|MS_REMOUNT|MS_NOSUID|MS_NODEV|MS_NOATIME
        if not executable:
            flags|=MS_NOEXEC
        checked_zero(libc.mount(None,path.encode(),None,flags,None),
                     'role-specific owned writable remount')
        rows=[r for r in mountinfo() if r['mountPoint']==path]
        require(len(rows)==1,'one exact owned writable mount')
        row=rows[0]
        mounted=physical_open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOATIME)
        try:
            require(directory_identity(mounted)==wanted and
                    not os.fstatvfs(mounted).f_flag&os.ST_RDONLY and
                    {'rw','nosuid','nodev','noatime'}<=set(row['options']) and
                    ('noexec' not in row['options'] if executable else 'noexec' in row['options']) and
                    private_mount(row) and row['fileSystemType']==filesystem and
                    row['majorMinor']==original['majorMinor'] and
                    row['root']==expected_bind_root(path,original),
                    'final mounted-path identity and exact writable role')
        finally:
            close_fd(mounted)
        return row
    finally:
        close_fd(fd)

def cache_overlay(libc,owned):
    paths=[str(BUILD/name) for name in ('cache-upper','cache-work','cache-view')]
    for path in paths:
        fd=physical_open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOATIME)
        try:
            require(directory_identity(fd)==owned[path] and owned[path][0]==31,
                    'same fresh tmpfs cache directory')
            with os.scandir(fd) as entries:
                check_time()
                require(next(entries,None) is None,'one initially empty private cache role')
        finally:
            close_fd(fd)
    upper,work,view=paths
    options='lowerdir='+LOWER_OPTION+',upperdir='+upper+',workdir='+work+(
            ',index=off,metacopy=off,redirect_dir=nofollow')
    require(len(options.encode('ascii'))<=4096,'bounded explicit ordered overlay options')
    checked_zero(libc.mount(b'overlay',view.encode(),b'overlay',
                 MS_NOSUID|MS_NODEV|MS_NOEXEC|MS_NOATIME,
                 ctypes.c_char_p(options.encode('ascii'))),'private three-lower cache overlay')
    return verify_cache_overlay(owned,options)

def verify_cache_overlay(owned,options):
    upper,work,view=[str(BUILD/name) for name in ('cache-upper','cache-work','cache-view')]
    rows=mountinfo()
    selected=[r for r in rows if r['mountPoint']==view]
    require(len(selected)==1,'one exact cache overlay')
    row=selected[0]
    require(row['fileSystemType']=='overlay' and row['mountSource']=='overlay' and row['root']=='/' and
            {'rw','nosuid','nodev','noexec','noatime'}<=set(row['options']) and
            'ro' not in row['options'] and private_mount(row) and
            not any(r['mountPoint']!=view and below(r['mountPoint'],view) for r in rows),
            'private writable nonexecutable cache view only')
    values={}
    for value in row['superOptions']:
        if '=' in value:
            key,item=value.split('=',1)
            require(key not in values,'unique overlay option')
            values[key]=unescape_mount_field(item)
    require(values.get('lowerdir')==LOWER_OPTION and values.get('upperdir')==upper and
            values.get('workdir')==work,'exact three ordinary lower roots and fresh tmpfs upper/work')
    for key,value in (('index','off'),('metacopy','off'),('redirect_dir','nofollow')):
        require(key not in values or values[key]==value,'no contradictory kernel overlay option')
    for path in (upper,work):
        fd=physical_open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOATIME)
        try:
            require(directory_identity(fd)==owned[path] and
                    not any(below(r['mountPoint'],path) for r in rows),
                    'upper/work remain the original fresh tmpfs objects')
            parent=containing_mount(rows,path)
            require(parent['mountPoint']==str(BUILD) and parent['fileSystemType']=='tmpfs' and
                    private_mount(parent),'upper/work belong to the private owned tmpfs bind')
        finally:
            close_fd(fd)
    fd=physical_open(view,os.O_RDONLY|os.O_DIRECTORY|os.O_NOATIME)
    try:
        st=os.fstat(fd)
        require(stat.S_ISDIR(st.st_mode) and st.st_uid==st.st_gid==0 and
                stat.S_IMODE(st.st_mode)==0o700 and not os.fstatvfs(fd).f_flag&os.ST_RDONLY and
                row['majorMinor']==str(os.major(st.st_dev))+':'+str(os.minor(st.st_dev)),
                'actual private merged-cache descriptor')
        view_owner=full_identity(st)[:5]
    finally:
        close_fd(fd)
    return {'mount':row,'viewOwner':view_owner,'lowers':LOWER_PATHS,'upper':upper,
            'work':work,'requestedOptions':options,'noLowerPayloadCopy':True}

def write_ready(parent_fd, parent_owner, value):
    raw = (json.dumps(value, sort_keys=True, separators=(',', ':'))+'\n').encode()
    require(len(raw) <= MAX_RECEIPT_BYTES, 'bounded boundary READY')
    # Evidence is physical DEV and charged to the parent's unchanged16MiB cap.
    root_stats = os.statvfs('/')
    dev_stats = os.fstatvfs(parent_fd)
    require(root_stats.f_bavail * root_stats.f_frsize >= 1073741824 and
            dev_stats.f_bavail * dev_stats.f_frsize >= 536870912 + 2*MAX_RECEIPT_BYTES,
            'unchanged ROOT/DEV floors plus bounded READY allocation')
    require(directory_identity(parent_fd) == parent_owner, 'same owned receipt parent')
    fd = acquired_fd(lambda: os.open(RECEIPT.name, os.O_WRONLY | os.O_CREAT |
         os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600, dir_fd=parent_fd))
    offset = 0
    while offset < len(raw):
        check_time()
        written = os.write(fd, raw[offset:])
        require(written > 0, 'positive READY write')
        offset += written
    os.fsync(fd)
    require(os.fstat(fd).st_size == len(raw), 'complete READY size')
    close_fd(fd)
    os.fsync(parent_fd)
    actual, meta = read_control(RECEIPT, len(raw), hashlib.sha256(raw).hexdigest(),
                                MAX_RECEIPT_BYTES)
    require(actual == raw, 'complete durable READY readback')
    root_stats,dev_stats = os.statvfs('/'),os.fstatvfs(parent_fd)
    require(root_stats.f_bavail*root_stats.f_frsize>=1073741824 and
            dev_stats.f_bavail*dev_stats.f_frsize>=536870912,
            'unchanged physical live floors after READY')
    return {'path': str(RECEIPT), 'bytes': len(raw),
            'sha256': hashlib.sha256(raw).hexdigest(), 'metadata': meta}


def main():
    global DEADLINE
    require(sys.platform == 'linux' and os.uname().machine == 'aarch64' and
            os.uname().nodename == 'torah-social' and sys.flags.optimize == 0 and
            sys.byteorder == 'little' and struct.calcsize('P') == 8 and
            sys.flags.isolated == 1 and sys.dont_write_bytecode,
            'fixed isolated aarch64 Python boundary')
    require(len(sys.argv) == 4 and sys.argv[0] == str(SELF) and
            sys.argv[1] == str(REQUEST) and re.fullmatch('[1-9][0-9]{0,5}', sys.argv[2]) and
            re.fullmatch('[0-9a-f]{64}', sys.argv[3]), 'one closed pinned request')
    require(os.getcwd() == str(SOURCE) and os.getuid() == os.geteuid() == 0 and
            os.getpid() == os.getpgrp() == os.getsid(0), 'actual f9 child group and source CWD')
    require(os.execve in os.supports_fd and signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0) and
            not signal.pthread_sigmask(signal.SIG_BLOCK, []), 'descriptor exec and clean setup signals')
    DEADLINE = time.monotonic()+SETUP_SECONDS
    previous = {number: signal.getsignal(number) for number in SIGNALS}
    for number in SIGNALS:
        signal.signal(number, interrupted)
    signal.setitimer(signal.ITIMER_REAL, SETUP_SECONDS)
    try:
        inherited = no_inherited_descriptors()
        require(os.readlink('/proc/self/fd/1') == str(OUTPUT/'command'/'original.log') and
                os.readlink('/proc/self/fd/2') == str(OUTPUT/'command'/'original.log'),
                'one fixed original f9 log')
        require(bounded_names('/proc/self/task', 2) == [str(os.getpid())], 'single-thread setup')
        raw, request_meta = read_control(REQUEST, int(sys.argv[2]), sys.argv[3], 65536)
        request = parse(raw)
        expected_keys = {'schema','wrapperSource','logicalArgv','environment','parentNamespaces',
                         'parentProcess','sourceRoots','ownedDirectories','driver','python',
                         'library','capturePrimary','captureOriginalTool','captureQualification',
                         'tmpfsParent','parentMountinfoSHA256','testEntryRequest','testShim',
                         'systemReadonlyRoots','gnuObservation','originReceipt','selection'}
        require(type(request) is dict and set(request) == expected_keys and
                request['schema'] == 'pinkha-journal68-no-egress-request-v1',
                'closed sole journal68 logical request')
        logical_argv=journal_logical_argv(request)
        require(request['logicalArgv']==logical_argv,'exact unchanged journal selection plus explicit trace/exec')
        own_pin = exact_pin(request['wrapperSource'])
        for name in ('driver','python','library'):
            exact_pin(request[name], True)
        for name in ('capturePrimary','captureOriginalTool','captureQualification',
                     'testEntryRequest','testShim','gnuObservation','originReceipt','selection'):
            exact_pin(request[name])
        require(request['testShim']['path']==str(TEST_SHIM) and
                request['testShim']['bytes']<=131072,'one exact test-entry source')
        read_control(TEST_SHIM,request['testShim']['bytes'],request['testShim']['sha256'],131072)
        test_raw,_=read_control(TEST_REQUEST,request['testEntryRequest']['bytes'],
                    request['testEntryRequest']['sha256'],65536)
        test_request=parse(test_raw)
        require(test_request['shimSource']==request['testShim'] and
                test_request['boundarySource']==request['wrapperSource'] and
                test_request['parentProcess']==request['parentProcess'] and
                test_request['selection']==request['selection'],
                'whole independent test-entry source/request/owner selection join')
        require(set(own_pin) == {'path','bytes','sha256'} and own_pin['path'] == str(SELF),
                'exact wrapper source request binding')
        _, own_meta = read_control(SELF, own_pin['bytes'], own_pin['sha256'])
        require(request['driver']['path'] == GO and request['driver']['bytes'] == GO_BYTES and
                request['driver']['sha256'] == GO_SHA256, 'fixed admitted Go driver')
        require(dict(os.environ) == request['environment'] and len(os.environ) <= 64 and
                sum(len(k)+len(v) for k,v in os.environ.items()) <= 32768 and
                all(os.environ.get(k) == v for k,v in REQUIRED_ENV.items()) and
                set(os.environ) <= set(REQUIRED_ENV) | {'HOME'} and
                not any(k.startswith(('LD_', 'DYLD_', 'PYTHONPATH', 'PYTHONHOME')) or
                        k.lower().endswith('_proxy') for k in os.environ),
                'exact task environment with no loader/proxy injection or HOME repurposing')
        before_ns = namespace_ids()
        require(before_ns == request['parentNamespaces'], 'same inherited parent namespaces')
        parent = process_identity(os.getppid())
        require(parent['pid'] == request['parentProcess']['pid'] and
                parent['startTicks'] == request['parentProcess']['startTicks'],
                'actual live controller is the current parent')
        owner = process_identity(os.getpid())
        require(owner['ppid'] == parent['pid'] and owner['pid'] == owner['pgid'] == owner['sid'],
                'exact current f9 leader identity')
        before_status = status_fields()
        driver_fd, driver = hash_elf(GO, GO_BYTES, GO_SHA256, 67108864)
        require(driver['metadata'] == request['driver']['metadata'],
                'same captured full eleven-field Go driver')
        library_pin = request['library']
        require(library_pin['path'] == str(LIBRARY) and library_pin['sha256'] == LIBRARY_SHA256,
                'pinned policy library, separate from Go compiler closure')
        library_fd, library = hash_elf(LIBRARY, library_pin['bytes'], LIBRARY_SHA256, 8388608)
        require(without_atime(library['metadata']) == without_atime(library_pin['metadata']),
                'same policy library all non-atime fields before normal loading')
        python_pin = request['python']
        require(set(python_pin) == {'path','bytes','sha256','metadata'} and
                os.readlink('/proc/self/exe') == python_pin['path'],
                'same admitted Python executable')
        python_fd, python_observed = hash_elf(python_pin['path'], python_pin['bytes'],
                                            python_pin['sha256'], 67108864)
        require(without_atime(python_observed['metadata']) == without_atime(python_pin['metadata']),
                'executed Python bytes and all non-atime identity fields')
        close_fd(python_fd)
        output_fd = physical_open(OUTPUT, os.O_RDONLY | os.O_DIRECTORY | os.O_NOATIME)
        output_owner = directory_identity(output_fd)
        require(output_owner == request['ownedDirectories'][str(OUTPUT)], 'parent-owned output')
        require(set(request['sourceRoots']) == {item['name'] for item in READONLY_ROOTS},
                'exact seven readonly source/control/cache roots')
        required_directories = {str(OUTPUT),str(OUTPUT/'evidence'),str(FIXTURES),str(BUILD),
                                *{str(BUILD/name) for name in ('cache-upper','cache-work','cache-view',
                                  'temporary','compiler-tmp','xdg-cache','xdg-config','gopath')}}
        require(set(request['ownedDirectories']) == required_directories,
                'exact freshly owned twelve-directory request')
        for meta in request['sourceRoots'].values():
            without_atime(meta)
        for path, wanted in request['ownedDirectories'].items():
            require(path in (str(OUTPUT),str(OUTPUT/'evidence'),str(FIXTURES)) or
                    path == str(BUILD) or path.startswith(str(BUILD)+'/'),
                    'fixed owned directory scope')
            fd = physical_open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOATIME)
            require(directory_identity(fd) == wanted, 'same fresh owned directory')
            close_fd(fd)
        for lower in LOWER_SPECS:
            fd=physical_open(lower['path'],os.O_PATH|os.O_DIRECTORY)
            try:
                require(directory_identity(fd)==lower['owner'] and
                        full_identity(os.fstat(fd))==request['sourceRoots'][lower['name']],
                        'actual previously qualified ordinary cache lower owner/full11')
            finally:
                close_fd(fd)
        libc = libc_interface()
        libc.mount.argtypes = [ctypes.c_char_p,ctypes.c_char_p,ctypes.c_char_p,
                               ctypes.c_ulong,ctypes.c_void_p]
        libc.mount.restype = ctypes.c_int
        before_mounts = mountinfo()
        require(hashlib.sha256(('\n'.join(row['raw'] for row in before_mounts)+'\n').encode()).hexdigest()
                == request['parentMountinfoSHA256'], 'same parent mount table before isolation')
        shm = request['tmpfsParent']
        require(type(shm) is dict and set(shm) == {'path','owner','mount'} and
                shm['path'] == '/dev/shm' and shm['owner'] == [31,1,17407,0,0] and
                containing_mount(before_mounts,str(BUILD)) == shm['mount'] and
                shm['mount']['mountPoint'] == '/dev/shm' and
                shm['mount']['fileSystemType'] == 'tmpfs' and
                'rw' in shm['mount']['options'] and 'noexec' not in shm['mount']['options'],
                'exact current executable shared tmpfs identity before private bind')
        shmfd = physical_open('/dev/shm',os.O_PATH | os.O_DIRECTORY)
        require(full_identity(os.fstat(shmfd))[:5] == shm['owner'], 'same observed tmpfs parent')
        close_fd(shmfd)
        require(not any(row['mountPoint'] == str(BUILD) or below(row['mountPoint'],str(BUILD))
                        for row in before_mounts), 'fresh build has no prior or nested mount')
        checked_zero(libc.unshare(CLONE_NEWNS | CLONE_NEWNET), 'fresh child mount and network namespaces')
        after_ns = namespace_ids()
        require(after_ns['mnt'] != before_ns['mnt'] and after_ns['net'] != before_ns['net'] and
                all(after_ns[k] == before_ns[k] for k in before_ns if k not in ('mnt','net')),
                'only new mount and network namespaces')
        checked_zero(libc.mount(None,b'/',None,MS_REC | MS_PRIVATE,None), 'private propagation')
        mounts = source_mounts(libc, request['sourceRoots'], before_mounts)
        system = system_mounts(libc,request['systemReadonlyRoots'],before_mounts)
        readonly_library_fd=physical_open(LIBRARY,os.O_RDONLY|os.O_NOATIME)
        require(full_identity(os.fstat(readonly_library_fd))==library['metadata'] and
                os.fstatvfs(readonly_library_fd).f_flag&os.ST_RDONLY,
                'same whole-hashed policy library on final readonly GNU bind')
        close_fd(library_fd)
        library_fd=readonly_library_fd
        # Execute the same already whole-hashed inode through its new readonly
        # GOROOT mount; discard the descriptor that referenced the old mount.
        readonly_driver_fd = physical_open(GO,os.O_RDONLY | os.O_NOATIME)
        require(full_identity(os.fstat(readonly_driver_fd)) == driver['metadata'] and
                os.fstatvfs(readonly_driver_fd).f_flag & os.ST_RDONLY,
                'verified Go descriptor belongs to the final readonly GOROOT bind')
        close_fd(driver_fd)
        driver_fd = readonly_driver_fd
        output_mount=writable_bind(libc,str(OUTPUT),output_owner,before_mounts,'ext4',False)
        build_mount=writable_bind(libc,str(BUILD),request['ownedDirectories'][str(BUILD)],
                                  before_mounts,'tmpfs',True)
        # READY writes must also use a descriptor reopened on the final private bind.
        mounted_output=physical_open(OUTPUT,os.O_RDONLY|os.O_DIRECTORY|os.O_NOATIME)
        require(directory_identity(mounted_output)==output_owner and
                not os.fstatvfs(mounted_output).f_flag&os.ST_RDONLY,
                'actual final physical output descriptor')
        close_fd(output_fd)
        output_fd=mounted_output
        cache=cache_overlay(libc,request['ownedDirectories'])
        first_net = closed_network_snapshot(True)
        capabilities = restrict_capabilities(libc)
        library_object, numbers, rules = load_filter(library_fd)
        restricted = status_fields()
        require(all(int(restricted[k],16) == 0 for k in
                    ('CapInh','CapPrm','CapEff','CapBnd','CapAmb')) and
                restricted['NoNewPrivs'] == '1' and restricted['Seccomp'] == '2' and
                int(restricted['Seccomp_filters']) == int(before_status['Seccomp_filters'])+1,
                'all capabilities removed and exact inherited filter installed')
        negatives = negative_controls(libc,numbers)
        last_net = closed_network_snapshot(False)
        require(first_net['stableTopology'] == last_net['stableTopology'] and
                namespace_ids() == after_ns and status_fields() == restricted,
                'no usable network route or namespace escape after actual negatives')
        require(full_identity(os.fstat(driver_fd)) == driver['metadata'] and
                without_atime(full_identity(os.fstat(library_fd))) == without_atime(library['metadata']),
                'driver all eleven and loaded library non-atime identity exact')
        library['metadataAfterLoad'] = full_identity(os.fstat(library_fd))
        resource.setrlimit(resource.RLIMIT_AS,(4294967296,4294967296))
        resource.setrlimit(resource.RLIMIT_NOFILE,(256,256))
        resource.setrlimit(resource.RLIMIT_FSIZE,(67108864,67108864))
        resource.setrlimit(resource.RLIMIT_CORE,(0,0))
        record = {
            'schema':'pinkha-journal68-no-egress-ready-v1',
            'status':'READY_NO_EGRESS_READONLY_INPUTS_BEFORE_GO_EXEC_NOT_TEST_ACCEPTANCE',
            'request':{'path':str(REQUEST),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
                       'metadata':request_meta},
            'wrapperSource':{**own_pin,'metadata':own_meta},
            'owner':owner,'parentProcess':parent,'logicalArgv':logical_argv,
            'environmentSHA256':hashlib.sha256(json.dumps(request['environment'],
                sort_keys=True,separators=(',',':')).encode()).hexdigest(),
            'beforeNamespaces':before_ns,'afterNamespaces':after_ns,
            'standardDescriptors':inherited,'sourceMounts':mounts,'buildMount':build_mount,
            'physicalOutputMount':output_mount,'systemMounts':system,'cacheOverlay':cache,
            'tmpfsParent':shm,'parentMountinfoSHA256':request['parentMountinfoSHA256'],
            'driver':driver,'python':python_observed,'policyLibrary':library,
            'networkBefore':first_net,'networkAfter':last_net,'negativeControls':negatives,
            'capabilitiesDropped':capabilities,'restrictedStatus':restricted,
            'syscallRuleCount':RULE_COUNT,'syscallRulesSHA256':RULE_SHA256,
            'socketPolicy':'Every socket family and socketpair denied; no TCP/UDP/UNIX/vsock/packet/netlink exception.',
            'namespaceCloneBitsDenied':NAMESPACE_BITS,
            'allNamespaceHandlesClosedBeforeGo':True,
            'samePIDExecOnly':True,'execCountAtReceipt':0,
            'remainingFinalFD':'verified Go CLOEXEC descriptor only',
            'capturePrimary':request['capturePrimary'],'captureQualification':request['captureQualification'],
            'captureOriginalTool':request['captureOriginalTool'],
            'testEntryRequest':request['testEntryRequest'],'testShim':request['testShim'],
            'gnuObservation':request['gnuObservation'],'originReceipt':request['originReceipt'],
            'selection':request['selection'],'fixturePath':str(FIXTURES),'fixtureDevice':2064,
            'scope':'One journal68 command with actual GNU inputs. No test/native/account/cloud/Apple acceptance.',
            'setupSecondsBeforeReceipt':time.monotonic()-(DEADLINE-SETUP_SECONDS)}
        write_ready(output_fd,output_owner,record)
        require(verify_cache_overlay(request['ownedDirectories'],cache['requestedOptions'])==cache,
                'same exact private three-lower cache after READY')
        close_fds(keep=(driver_fd,))
        require(self_fds() == sorted([0,1,2,driver_fd]) and not os.get_inheritable(driver_fd) and
                full_identity(os.fstat(driver_fd)) == driver['metadata'] and
                process_identity(os.getpid()) == owner and namespace_ids() == after_ns and
                status_fields() == restricted, 'final owner, policy and no inherited handles')
        check_time()
        signal.setitimer(signal.ITIMER_REAL,0)
        for number, handler in previous.items():
            signal.signal(number,handler)
        os.execve(driver_fd,logical_argv,dict(os.environ))
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)
        close_sockets()
        close_fds()


if __name__ == '__main__':
    try:
        main()
    except BaseException as error:
        try:
            os.write(2,('JOURNAL68_BOUNDARY_REFUSED '+type(error).__name__+': '+str(error))[:2048].encode()+b'\n')
        finally:
            raise SystemExit(78)
