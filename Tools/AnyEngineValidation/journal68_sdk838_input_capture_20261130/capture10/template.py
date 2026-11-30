"""Ten exact capture custody/output contexts under a bounded in-memory fixture."""
import sys
sys.dont_write_bytecode = True
import ast
import base64
import hashlib
import gzip
import json
import posixpath
import resource
import signal
import stat
import time
from pathlib import PurePosixPath
from types import SimpleNamespace

CONFIG_PIN_TEXT = r'''__CONFIG_PIN_TEXT__'''
CONFIG_TEXT = r'''__CONFIG_TEXT__'''
BUNDLE_TEXT = r'''__BUNDLE_TEXT__'''

START = time.monotonic()
DEADLINE = START + 15.0
INITIAL_LIFETIME_RSS_KIB = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
ROWS = []
ACTIVE = "initialization"
LIMIT_ROWS = []
RESTORATION_ERRORS = []
OLD_HANDLER = None
OLD_TIMER = None
TIMER_INSTALLED = False
FAKE_CALLS = 0
AST_NODES = 0

def need(value, message):
    if not value:
        raise RuntimeError("received custody faults: " + message)

def checkpoint():
    need(time.monotonic() < DEADLINE, "fixed fifteen-second deadline")

def deadline_signal(signum, frame):
    raise RuntimeError("received custody faults: fixed fifteen-second deadline")

def reject_constant(value):
    raise RuntimeError("received custody faults: non-finite harness JSON value")

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")

def pin(raw):
    return {"gitBlob": hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest(),
            "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def exact(raw, expected, label):
    need(type(raw) is bytes and set(expected) == {"gitBlob", "bytes", "sha256"},
         label + " closed received pin")
    need(pin(raw) == expected, label + " exact bytes/SHA256/Git")

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, "duplicate harness JSON field")
        result[key] = value
    return result

def harness_json(raw):
    return json.loads(raw, object_pairs_hook=unique_object, parse_constant=reject_constant)

def finite_min(value, ceiling):
    return ceiling if value == resource.RLIM_INFINITY else min(value, ceiling)

def apply_limits():
    specs = [
        ("CPU", resource.RLIMIT_CPU, 10, 12),
        ("AS", resource.RLIMIT_AS, 268435456, 268435456),
        ("FSIZE", resource.RLIMIT_FSIZE, 0, 0),
        ("CORE", resource.RLIMIT_CORE, 0, 0),
        ("NOFILE", resource.RLIMIT_NOFILE, 32, 32),
    ]
    for name, key, soft_ceiling, hard_ceiling in specs:
        checkpoint()
        before = resource.getrlimit(key)
        hard = finite_min(before[1], hard_ceiling)
        soft = min(finite_min(before[0], soft_ceiling), hard)
        target = (soft, hard)
        resource.setrlimit(key, target)
        actual = resource.getrlimit(key)
        need(actual == target, "exact non-raising " + name + " limits")
        LIMIT_ROWS.append({"name": name, "before": list(before), "applied": list(actual)})
    # Existing tighter soft or hard limits are retained. There is no fresh-process
    # CPU/RSS claim and no reset of cumulative resource counters.

def install_deadline():
    global OLD_HANDLER, OLD_TIMER, TIMER_INSTALLED
    OLD_HANDLER = signal.getsignal(signal.SIGALRM)
    OLD_TIMER = signal.getitimer(signal.ITIMER_REAL)
    need(OLD_TIMER == (0.0, 0.0), "no borrowed alarm is replaced")
    signal.signal(signal.SIGALRM, deadline_signal)
    TIMER_INSTALLED = True
    signal.setitimer(signal.ITIMER_REAL, max(0.000001, DEADLINE - time.monotonic()))

def span(raw_lines, node, wanted, label):
    need(node.lineno == wanted["startLine"] and node.end_lineno == wanted["endLine"],
         label + " complete original span")
    segment = b"".join(raw_lines[node.lineno - 1:node.end_lineno])
    need(len(segment) == wanted["bytes"] and
         hashlib.sha256(segment).hexdigest() == wanted["sha256"],
         label + " complete original bytes")
    return segment

def checked_function(raw_lines, node, wanted, label):
    need(type(node) is ast.FunctionDef and node.name == wanted["name"]
         and not node.decorator_list and node.returns is None
         and not getattr(node, "type_params", []) and node.type_comment is None,
         label + " plain exact function definition")
    args = node.args
    all_args = [*args.posonlyargs, *args.args, *args.kwonlyargs]
    if args.vararg is not None:
        all_args.append(args.vararg)
    if args.kwarg is not None:
        all_args.append(args.kwarg)
    need(all(arg.annotation is None and arg.type_comment is None for arg in all_args),
         label + " no annotation evaluation")
    for default in [*args.defaults, *args.kw_defaults]:
        need(default is None or (type(default) is ast.Constant and
             type(default.value) in (type(None), bool, int, str)),
             label + " only literal inert defaults")
    span(raw_lines, node, wanted, label)
    return node


PURE_BUILTINS = {
    "str": str, "int": int, "bool": bool, "len": len, "tuple": tuple,
    "all": all, "reversed": reversed, "repr": repr, "list": list,
    "sum": sum, "min": min, "max": max, "range": range, "type": type,
    "RuntimeError": RuntimeError, "BaseException": BaseException,
    "FileNotFoundError": FileNotFoundError,
}
SUBJECT_PLANS = {}

def bounded_tree(raw, role):
    global AST_NODES
    need(type(raw) is bytes and len(raw) <= 131072 and
         raw.decode("utf-8").encode("utf-8") == raw, "bounded whole UTF-8 subject")
    tree = ast.parse(raw.decode("utf-8"), filename="<received-" + role + ">")
    for index, unused in enumerate(ast.walk(tree)):
        AST_NODES += 1
        need(AST_NODES <= 100000, "bounded cumulative AST node visits")
        if index % 256 == 0:
            checkpoint()
    return tree, raw.splitlines(keepends=True)

def inert_value(node, fake_signal):
    if type(node) is ast.Constant:
        need((type(node.value) in (str, int, bool, type(None)) or
              (type(node.value) is float and node.value == 0.0)), "closed inert literal")
        return node.value
    if type(node) in (ast.Tuple, ast.List, ast.Set):
        values = [inert_value(x, fake_signal) for x in node.elts]
        return tuple(values) if type(node) is ast.Tuple else set(values) if type(node) is ast.Set else values
    if type(node) is ast.Dict:
        need(all(x is not None for x in node.keys), "no dictionary expansion")
        keys = [inert_value(x, fake_signal) for x in node.keys]
        values = [inert_value(x, fake_signal) for x in node.values]
        need(len(set(keys)) == len(keys), "unique inert dictionary fields")
        return dict(zip(keys, values))
    if type(node) is ast.BinOp:
        need(type(node.op) is ast.Mult, "only fixed integer multiplication in constants")
        left = inert_value(node.left, fake_signal)
        right = inert_value(node.right, fake_signal)
        need(type(left) is int and type(right) is int and 0 <= left <= 2147483648
             and 0 <= right <= 2147483648 and left * right <= 2147483648,
             "bounded nonnegative integer constant product")
        return left * right
    if type(node) is ast.ListComp:
        need(len(node.generators) == 1, "one original fixed record comprehension")
        gen = node.generators[0]
        need(type(gen.target) is ast.Name and gen.target.id == "_" and
             type(gen.iter) is ast.Call and type(gen.iter.func) is ast.Name and
             gen.iter.func.id == "range" and len(gen.iter.args) == 1 and
             type(gen.iter.args[0]) is ast.Constant and gen.iter.args[0].value == 24 and
             not gen.iter.keywords and not gen.ifs and gen.is_async == 0 and
             type(node.elt) is ast.List and
             [inert_value(x, fake_signal) for x in node.elt.elts] == [None, False, None],
             "only actual twenty-four independent empty custody records")
        return [[None, False, None] for unused in range(24)]
    need(type(node) is ast.Attribute and type(node.value) is ast.Name and
         node.value.id == "signal" and node.attr in ("SIGALRM", "SIGTERM", "SIGINT"),
         "only three fake signal constants in selected declarations")
    return getattr(fake_signal, node.attr)


def prepare_subject(raw, spec):
    exact(raw, spec["collection"], "received exact declaration collection")
    tree, lines = bounded_tree(raw, "capture-declarations")
    need(len(tree.body) == len(spec["definitions"]) + len(spec["constants"]),
         "only selected actual definitions and inert declarations")
    selected = []
    for wanted in spec["definitions"]:
        matches = [x for x in tree.body if type(x) is ast.FunctionDef and x.name == wanted["name"]]
        need(len(matches) == 1, "unique complete selected capture definition")
        node = checked_function(lines, matches[0], wanted, "capture/" + wanted["name"])
        need(not any(type(x) in (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
                     and x is not node for x in ast.walk(node)),
             "no undeclared nested definitions")
        selected.append(node)
    constants = []
    for wanted in spec["constants"]:
        matches = [x for x in tree.body if type(x) is ast.Assign and x.lineno == wanted["startLine"]]
        need(len(matches) == 1 and len(matches[0].targets) == 1 and
             type(matches[0].targets[0]) is ast.Name and
             matches[0].targets[0].id == wanted["name"], "one exact inert capture declaration")
        node = matches[0]
        span(lines, node, wanted, "capture/" + wanted["name"])
        constants.append((wanted["name"], node.value))
    need(len({x.name for x in selected}) == len(selected) and
         len({name for name, value in constants}) == len(constants),
         "unique selected names")
    code = compile(ast.Module(body=selected, type_ignores=[]),
                   "<actual-capture-declarations>", "exec", dont_inherit=True)
    return code, constants, {x.name for x in selected}, selected

def actual_namespace(raw, spec, kernel):
    if "capture" not in SUBJECT_PLANS:
        SUBJECT_PLANS["capture"] = prepare_subject(raw, spec)
    code, constants, defined, selected = SUBJECT_PLANS["capture"]
    namespace = {
        "__builtins__": PURE_BUILTINS, "__name__": "received_capture_contexts",
        "os": kernel, "signal": kernel.signals,
        "stat": SimpleNamespace(S_IFDIR=stat.S_IFDIR, S_IFREG=stat.S_IFREG,
                                S_ISDIR=stat.S_ISDIR, S_ISREG=stat.S_ISREG),
        "time": SimpleNamespace(monotonic=kernel.monotonic),
        "resource": SimpleNamespace(RUSAGE_SELF=0, getrusage=kernel.getrusage),
        "json": SimpleNamespace(dumps=json.dumps),
        "hashlib": SimpleNamespace(sha256=hashlib.sha256),
        "gzip": SimpleNamespace(compress=gzip.compress),
    }
    for name, node in constants:
        namespace[name] = inert_value(node, kernel.signals)
    before = set(namespace)
    exec(code, namespace)
    need(set(namespace) == before | defined, "definition-only closed capture namespace")
    # These are the synthetic caller's explicit initialization values, not
    # historical source metadata or a replacement input packet.
    namespace["DEADLINE"] = 100.0
    namespace["EXPECTED_NAMESPACES"] = {
        path: namespace["identity"](kernel.snapshot(node))[:5]
        for path, node in kernel.nodes.items()
    }
    kernel.namespace = namespace
    for node in selected:
        args = node.args
        locals_ = {x.arg for x in [*args.posonlyargs, *args.args, *args.kwonlyargs]}
        if args.vararg is not None:
            locals_.add(args.vararg.arg)
        if args.kwarg is not None:
            locals_.add(args.kwarg.arg)
        global_names = set()
        loaded = set()
        for child in ast.walk(node):
            if type(child) is ast.Global:
                global_names.update(child.names)
            elif type(child) is ast.Name:
                if type(child.ctx) is ast.Store:
                    locals_.add(child.id)
                elif type(child.ctx) is ast.Load:
                    loaded.add(child.id)
            elif type(child) is ast.ExceptHandler and child.name is not None:
                locals_.add(child.name)
        locals_.difference_update(global_names)
        need(all(name in namespace or name in PURE_BUILTINS
                 for name in loaded - locals_), "all actual free globals bound: " + node.name)
    need(len(namespace["CAPTURE_CUSTODY"]["records"]) == 24 and
         len({id(x) for x in namespace["CAPTURE_CUSTODY"]["records"]}) == 24 and
         namespace["SCANNER"] is None,
         "fresh independent actual fixed custody records")
    return namespace

def load_bundle(config):
    raw = BUNDLE_TEXT.encode("ascii")
    need(len(raw) <= 131072, "received bundle byte ceiling")
    exact(raw, config["bundle"], "bundle")
    bundle = harness_json(raw)
    need(set(bundle) == {"schema", "sources"} and
         bundle["schema"] == "pinkha-journal838-capture-context-source-bundle-v1" and
         type(bundle["sources"]) is list and len(bundle["sources"]) == 1,
         "closed one-collection bundle")
    row = bundle["sources"][0]
    need(set(row) == {"role", "pin", "base64"} and row["role"] == "capture-declarations" and
         row["pin"] == config["receivedCollection"], "fixed received collection pin")
    need(type(row["base64"]) is str and len(row["base64"]) <= 174764,
         "bounded collection base64 before decode")
    decoded = base64.b64decode(row["base64"], validate=True)
    need(base64.b64encode(decoded).decode("ascii") == row["base64"],
         "canonical exact collection base64")
    exact(decoded, row["pin"], "capture declaration collection")
    need(len(decoded) == config["receivedBytes"] == 20559,
         "complete aggregate received declaration bytes")
    return decoded

def fake_call(name):
    global FAKE_CALLS
    checkpoint()
    FAKE_CALLS += 1
    need(FAKE_CALLS <= 4096, "bounded simulated operations")
    need(type(name) is str and len(name) <= 128, "bounded simulated operation label")


class SyntheticFault(Exception):
    pass

class FixtureViolation(Exception):
    pass

def fixture_need(value, message):
    if not value:
        raise FixtureViolation(message)

class FakeSignal:
    SIGALRM = 14
    SIGTERM = 15
    SIGINT = 2
    SIG_BLOCK = 0
    SIG_SETMASK = 2

    def __init__(self, kernel):
        self.kernel = kernel
        self.mask = set()
        self.fail_initial_block = False
        self.fail_returned_scanner_restore = False
        self.injections = []

    def pthread_sigmask(self, how, values):
        fake_call("pthread_sigmask")
        values = set(values)
        fixture_need(how in (self.SIG_BLOCK, self.SIG_SETMASK), "closed fake mask operation")
        if how == self.SIG_BLOCK and self.fail_initial_block:
            self.fail_initial_block = False
            self.injections.append("cleanup-mask-before-change")
            raise SyntheticFault("injected initial cleanup mask failure")
        previous = set(self.mask)
        self.mask = self.mask | values if how == self.SIG_BLOCK else values
        scanner = None if self.kernel.namespace is None else self.kernel.namespace["SCANNER"]
        if (how == self.SIG_SETMASK and self.fail_returned_scanner_restore
                and scanner is not None and scanner["iterator"] is not None):
            self.fail_returned_scanner_restore = False
            self.injections.append("returned-scanner-mask-restore")
            raise SyntheticFault("injected returned scanner mask restoration failure")
        return previous

class FakeScanner:
    def __init__(self, kernel, path, names):
        self.kernel = kernel
        self.path = path
        self.names = list(names)
        self.index = 0
        self.closed = False
        self.close_attempts = 0

    def __iter__(self):
        return self

    def __next__(self):
        fake_call("scanner-next")
        fixture_need(not self.closed, "iterator cannot run after fake release")
        if self.kernel.scan_hook is not None:
            hook = self.kernel.scan_hook
            self.kernel.scan_hook = None
            hook()
        if self.index >= len(self.names):
            raise StopIteration
        name = self.names[self.index]
        self.index += 1
        return SimpleNamespace(name=name)

    def close(self):
        self.kernel.event("scanner-close", self.path)
        self.close_attempts += 1
        fixture_need(self.close_attempts == 1, "no repeated iterator close in actual subject")
        fixture_need(self.kernel.owned_signals() <= self.kernel.signals.mask,
                     "scanner close occurs while owned signals are masked")
        record = self.kernel.namespace["SCANNER"]
        fixture_need(record is not None and record["iterator"] is self and record["uncertainClose"],
                     "actual scanner record is marked before close")
        fault = self.kernel.scanner_close_fault
        self.kernel.scanner_close_fault = None
        if fault == "before":
            self.kernel.injections.append("scanner-close-before-release")
            raise SyntheticFault("injected scanner close before release")
        self.closed = True
        if fault == "after":
            self.kernel.injections.append("scanner-close-after-release")
            raise SyntheticFault("injected scanner close after release")


class FakeKernel:
    O_RDONLY = 0
    O_WRONLY = 1
    O_CREAT = 64
    O_EXCL = 128
    O_DIRECTORY = 65536
    O_NOFOLLOW = 131072
    O_NOATIME = 262144
    O_CLOEXEC = 524288

    def __init__(self):
        self.namespace = None
        self.signals = FakeSignal(self)
        self.clock = 0.0
        self.next_fd = 40
        self.next_inode = 900000
        self.tick = 1000
        self.nodes = {}
        self.handles = {}
        self.close_attempts = {}
        self.events = []
        self.scanners = []
        self.injections = []
        self.close_faults = {}
        self.scanner_close_fault = None
        self.scan_hook = None
        self.replace_on_directory_open = False
        self.replace_after_directory_normalization = False
        self.open_calls = 0
        self.scandir_calls = 0
        self.mkdir_calls = 0
        self.create_calls = 0
        self.bytes_written = 0
        self.bytes_read = 0
        self.nodes["/"] = self.new_node(100, stat.S_IFDIR | 0o755, 2)
        self.nodes["/var"] = self.new_node(200, stat.S_IFDIR | 0o755, 2)
        self.nodes["/var/lib"] = self.new_node(83657, stat.S_IFDIR | 0o755, 2)

    def new_node(self, inode, mode, nlink):
        is_dir = stat.S_ISDIR(mode)
        return {
            "dev": 2049, "ino": inode, "mode": mode, "uid": 0, "gid": 0,
            "nlink": nlink, "size": 4096 if is_dir else 0, "blocks": 8 if is_dir else 0,
            "atime": 100, "mtime": 200, "ctime": 300, "data": bytearray(),
        }

    def snapshot(self, node):
        return SimpleNamespace(
            st_dev=node["dev"], st_ino=node["ino"], st_mode=node["mode"],
            st_uid=node["uid"], st_gid=node["gid"], st_nlink=node["nlink"],
            st_size=node["size"], st_blocks=node["blocks"],
            st_atime_ns=node["atime"], st_mtime_ns=node["mtime"], st_ctime_ns=node["ctime"])

    def bump(self, node):
        self.tick += 1
        node["mtime"] = self.tick
        node["ctime"] = self.tick

    def event(self, name, path=None, fd=None, detail=None):
        fake_call(name)
        self.events.append((name, path, fd, detail))
        fixture_need(len(self.events) <= 1024, "finite per-fixture event inventory")

    def owned_signals(self):
        return {self.signals.SIGALRM, self.signals.SIGTERM, self.signals.SIGINT}

    def monotonic(self):
        return self.clock

    def getrusage(self, who):
        fixture_need(who == 0, "only synthetic self resource observation")
        return SimpleNamespace(ru_maxrss=1024)

    def handle(self, fd):
        fixture_need(type(fd) is int and fd in self.handles, "only live synthetic descriptor")
        return self.handles[fd]

    def path(self, path, dir_fd=None):
        fixture_need(type(path) is str and path and "//" not in path and
                     all(x not in (".", "..") for x in path.split("/")),
                     "closed synthetic path spelling")
        if path.startswith("/"):
            fixture_need(dir_fd is None, "absolute synthetic path without a borrowed base")
            return path
        fixture_need(dir_fd is not None and "/" not in path, "one physical synthetic child")
        parent = self.handle(dir_fd)
        fixture_need(stat.S_ISDIR(parent["node"]["mode"]), "synthetic parent is a directory")
        return ("/" if parent["path"] == "/" else parent["path"] + "/") + path

    def stat(self, path, *, dir_fd=None, follow_symlinks=True):
        fixed = self.path(path, dir_fd)
        self.event("stat", fixed)
        fixture_need(follow_symlinks is False, "actual subject always requests no-follow metadata")
        if fixed not in self.nodes:
            raise FileNotFoundError("synthetic exact absent name")
        return self.snapshot(self.nodes[fixed])

    def fstat(self, fd):
        item = self.handle(fd)
        self.event("fstat", item["path"], fd)
        return self.snapshot(item["node"])

    def open(self, path, flags, mode=0o777, *, dir_fd=None):
        fixed = self.path(path, dir_fd)
        self.event("open", fixed, detail=flags)
        self.open_calls += 1
        fixture_need(self.owned_signals() <= self.signals.mask,
                     "actual descriptor acquisition is masked")
        fixture_need(flags & self.O_CLOEXEC and flags & self.O_NOFOLLOW and flags & self.O_NOATIME,
                     "fixed no-follow/noatime/CLOEXEC fake acquisition")
        if flags & self.O_CREAT:
            fixture_need(flags & self.O_EXCL and flags & self.O_WRONLY and mode == 0o600,
                         "only exclusive fixed synthetic evidence file")
            fixture_need(fixed == self.namespace["OUTPUT_ROOT"] + "/" + self.namespace["OUTPUT_FILE"],
                         "only declared evidence leaf is created")
            if fixed in self.nodes:
                raise FileExistsError("synthetic O_EXCL collision")
            self.next_inode += 1
            self.nodes[fixed] = self.new_node(self.next_inode, stat.S_IFREG | mode, 1)
            self.bump(self.nodes[posixpath.dirname(fixed)])
            self.create_calls += 1
        elif fixed not in self.nodes:
            raise FileNotFoundError("synthetic exact missing open")
        if self.replace_on_directory_open and fixed == self.namespace["OUTPUT_ROOT"]:
            self.replace_on_directory_open = False
            self.next_inode += 1
            self.nodes[fixed] = self.new_node(self.next_inode, stat.S_IFDIR | 0o700, 2)
            self.injections.append("named-open-directory-replacement")
        node = self.nodes[fixed]
        if flags & self.O_DIRECTORY:
            fixture_need(stat.S_ISDIR(node["mode"]), "directory acquisition type")
        fd = self.next_fd
        self.next_fd += 1
        self.handles[fd] = {"path": fixed, "node": node, "offset": 0, "flags": flags}
        return fd

    def set_inheritable(self, fd, inheritable):
        item = self.handle(fd)
        self.event("set-inheritable", item["path"], fd)
        fixture_need(inheritable is False and self.owned_signals() <= self.signals.mask,
                     "fixed setter within acquisition ownership mask")
        records = self.namespace["CAPTURE_CUSTODY"]["records"]
        fixture_need(sum(x[0] == fd for x in records) == 1,
                     "returned descriptor registered before setter")

    def close(self, fd):
        item = self.handle(fd)
        self.event("close", item["path"], fd)
        self.close_attempts[fd] = self.close_attempts.get(fd, 0) + 1
        fixture_need(self.close_attempts[fd] == 1, "no uncertain numeric descriptor retry")
        fixture_need(self.owned_signals() <= self.signals.mask, "descriptor close is masked")
        records = self.namespace["CAPTURE_CUSTODY"]["records"]
        fixture_need(sum(x[0] == fd and x[1] for x in records) == 1,
                     "actual record is uncertain before close")
        fault = self.close_faults.pop(fd, None)
        if fault == "before":
            self.injections.append("fd-close-before-release:" + str(fd))
            raise SyntheticFault("injected descriptor close before release")
        del self.handles[fd]
        if fault == "after":
            self.injections.append("fd-close-after-release:" + str(fd))
            raise SyntheticFault("injected descriptor close after release")

    def scandir(self, fd):
        item = self.handle(fd)
        self.event("scandir", item["path"], fd)
        self.scandir_calls += 1
        fixture_need(stat.S_ISDIR(item["node"]["mode"]) and
                     self.owned_signals() <= self.signals.mask,
                     "one masked directory scanner acquisition")
        record = self.namespace["SCANNER"]
        fixture_need(record is not None and record["iterator"] is None,
                     "preallocated scanner record precedes acquisition")
        prefix = "/" if item["path"] == "/" else item["path"] + "/"
        names = sorted(path[len(prefix):] for path in self.nodes
                       if path.startswith(prefix) and path != item["path"]
                       and path[len(prefix):] and "/" not in path[len(prefix):])
        iterator = FakeScanner(self, item["path"], names)
        self.scanners.append(iterator)
        return iterator

    def mkdir(self, path, mode=0o777, *, dir_fd=None):
        fixed = self.path(path, dir_fd)
        self.event("mkdir", fixed)
        fixture_need(fixed == self.namespace["OUTPUT_ROOT"] and mode == 0o700
                     and self.owned_signals() <= self.signals.mask,
                     "one fixed masked exclusive synthetic directory")
        if fixed in self.nodes:
            raise FileExistsError("synthetic exclusive directory exists")
        self.mkdir_calls += 1
        self.next_inode += 1
        self.nodes[fixed] = self.new_node(self.next_inode, stat.S_IFDIR | mode, 2)
        self.bump(self.nodes[posixpath.dirname(fixed)])

    def fchown(self, fd, uid, gid):
        item = self.handle(fd)
        self.event("fchown", item["path"], fd)
        fixture_need(uid == 0 and gid == 0, "fixed synthetic owner normalization")
        item["node"]["uid"], item["node"]["gid"] = uid, gid
        self.tick += 1
        item["node"]["ctime"] = self.tick

    def fchmod(self, fd, mode):
        item = self.handle(fd)
        self.event("fchmod", item["path"], fd)
        kind = stat.S_IFMT(item["node"]["mode"])
        fixture_need((kind, mode) in ((stat.S_IFDIR, 0o700), (stat.S_IFREG, 0o600)),
                     "fixed synthetic evidence modes")
        item["node"]["mode"] = kind | mode
        self.tick += 1
        item["node"]["ctime"] = self.tick
        if (self.replace_after_directory_normalization and kind == stat.S_IFDIR
                and item["path"] == self.namespace["OUTPUT_ROOT"]):
            self.replace_after_directory_normalization = False
            self.next_inode += 1
            self.nodes[item["path"]] = self.new_node(self.next_inode, stat.S_IFDIR | mode, 2)
            self.injections.append("post-normalization-directory-replacement")

    def fsync(self, fd):
        item = self.handle(fd)
        self.event("fsync", item["path"], fd)

    def statvfs(self, path):
        self.event("statvfs", path)
        fixture_need(path == "/", "only synthetic ROOT capacity")
        return SimpleNamespace(f_bavail=524288, f_frsize=4096)

    def write(self, fd, data):
        item = self.handle(fd)
        self.event("write", item["path"], fd, len(data))
        fixture_need(type(data) is bytes and item["flags"] & self.O_WRONLY
                     and len(data) <= 65536 and stat.S_ISREG(item["node"]["mode"]),
                     "bounded synthetic evidence write")
        item["node"]["data"].extend(data)
        fixture_need(len(item["node"]["data"]) <= 65536, "small fixed fixture payload")
        item["node"]["size"] = len(item["node"]["data"])
        item["node"]["blocks"] = ((item["node"]["size"] + 4095) // 4096) * 8
        self.bump(item["node"])
        self.bytes_written += len(data)
        return len(data)

    def read(self, fd, requested):
        item = self.handle(fd)
        self.event("read", item["path"], fd, requested)
        fixture_need(type(requested) is int and 1 <= requested <= 65536
                     and not item["flags"] & self.O_WRONLY
                     and stat.S_ISREG(item["node"]["mode"]), "bounded synthetic readback")
        data = bytes(item["node"]["data"][item["offset"]:item["offset"] + requested])
        item["offset"] += len(data)
        self.bytes_read += len(data)
        return data


def caught(call, message):
    try:
        call()
    except BaseException as error:
        node = error
        visited = set()
        for unused in range(16):
            if node is None or id(node) in visited:
                break
            if isinstance(node, FixtureViolation):
                raise node
            visited.add(id(node))
            node = node.__cause__ if node.__cause__ is not None else node.__context__
        need(message in str(error), "reached the intended actual refusal: " + message)
        return type(error).__name__
    raise RuntimeError("expected actual capture refusal was not reached: " + message)

def cleanup_after_fault(namespace):
    try:
        namespace["cleanup_owned"]()
    except BaseException as error:
        node = error
        visited = set()
        for unused in range(16):
            if node is None or id(node) in visited:
                break
            if isinstance(node, FixtureViolation):
                raise node
            visited.add(id(node))
            node = node.__cause__ if node.__cause__ is not None else node.__context__
        need("capture cleanup failed" in str(error), "only actual sticky cleanup refusal")

def fresh_fixture(raw, spec):
    kernel = FakeKernel()
    namespace = actual_namespace(raw, spec, kernel)
    return kernel, namespace

def assert_certain_closed(kernel, namespace, allow_live=()):
    report = namespace["custody"]()
    need(set(kernel.handles) == set(allow_live), "exact remaining simulated handles")
    need(all(value == 1 for value in kernel.close_attempts.values()),
         "each simulated numeric descriptor is closed at most once")
    need(all(item.close_attempts <= 1 for item in kernel.scanners),
         "each simulated iterator is closed at most once")
    return report

CASE_NAMES = [
    "capture-normal-fixed24-and-combined-scanner-bound",
    "capture-returned-scanner-mask-restore-failure",
    "capture-uncertain-scanner-close-before-release",
    "capture-uncertain-scanner-close-after-release",
    "capture-walker-cancelled-return-preserves-existing-handles",
    "capture-output-root-mismatch-before-normalization",
    "capture-output-root-mismatch-after-normalization",
    "capture-empty-directory-source-epoch-single-file-order",
    "capture-output-epoch-drift-before-file-create",
    "capture-cleanup-mask-failure-retains-positive-accounting"
]

def capture_case(raw, spec, name):
    before_ops = FAKE_CALLS
    fixtures = []
    checks = []
    def fresh():
        value = fresh_fixture(raw, spec)
        fixtures.append(value)
        return value

    if name == CASE_NAMES[0]:
        kernel, namespace = fresh()
        fd = namespace["open_owned"]("/", namespace["directory_flags"]())
        need(namespace["scan_names"](fd, 8) == ["var"], "normal actual scanner return")
        namespace["close_owned"](fd)
        need(assert_certain_closed(kernel, namespace)["allClosed"],
             "normal acquisition/scanner/closure is positive")
        checks.append("normal-registered-acquisition-and-positive-close")

        kernel, namespace = fresh()
        fds = [namespace["open_owned"]("/", namespace["directory_flags"]()) for unused in range(24)]
        counts = (kernel.open_calls, kernel.scandir_calls)
        caught(lambda: namespace["scan_names"](fds[0], 8), "one scanner within")
        caught(lambda: namespace["open_owned"]("/", namespace["directory_flags"]()),
               "owned descriptor and scanner bound")
        need((kernel.open_calls, kernel.scandir_calls) == counts and
             namespace["custody"]()["ownedDescriptors"] == 24,
             "twenty-four occupied records refuse both operations before their syscall")
        namespace["cleanup_owned"]()
        report = assert_certain_closed(kernel, namespace)
        need(report["failed"] and not report["allClosed"],
             "overflow cannot erase sticky acquisition refusal")
        checks.append("twenty-four-handles-refuse-open-and-scanner-before-syscalls")

        kernel, namespace = fresh()
        fds = [namespace["open_owned"]("/", namespace["directory_flags"]()) for unused in range(23)]
        hook_result = []
        def combined_bound():
            old_open = kernel.open_calls
            need(namespace["SCANNER"] is not None and namespace["custody"]()["ownedDescriptors"] == 23,
                 "the actual returned scanner occupies the twenty-fourth handle")
            hook_result.append(caught(
                lambda: namespace["open_owned"]("/", namespace["directory_flags"]()),
                "owned descriptor and scanner bound"))
            need(kernel.open_calls == old_open, "combined overflow performs no open")
        kernel.scan_hook = combined_bound
        need(namespace["scan_names"](fds[0], 8) == ["var"] and len(hook_result) == 1,
             "combined scanner-bound injection was reached once")
        namespace["cleanup_owned"]()
        report = assert_certain_closed(kernel, namespace)
        need(report["failed"] and report["ownedScanners"] == 0,
             "independent cleanup closes all certain combined resources")
        checks.append("twenty-three-descriptors-plus-returned-scanner-is-full")

    elif name == CASE_NAMES[1]:
        kernel, namespace = fresh()
        fds = [namespace["open_owned"]("/", namespace["directory_flags"]()) for unused in range(2)]
        kernel.signals.fail_returned_scanner_restore = True
        caught(lambda: namespace["scan_names"](fds[0], 8), "returned scanner mask restoration")
        need(kernel.signals.injections == ["returned-scanner-mask-restore"] and
             namespace["SCANNER"] is not None and namespace["SCANNER"]["iterator"] is kernel.scanners[0]
             and kernel.scanners[0].close_attempts == 0,
             "actual returned iterator remains registered after failed mask restore")
        namespace["cleanup_owned"]()
        report = assert_certain_closed(kernel, namespace)
        need(kernel.scanners[0].closed and kernel.scanners[0].close_attempts == 1
             and report["failed"] and not report["allClosed"], "sticky failure after certain cleanup")
        old_open = kernel.open_calls
        caught(lambda: namespace["open_owned"]("/", namespace["directory_flags"]()),
               "no acquisition after capture custody failure")
        need(kernel.open_calls == old_open, "sticky state prevents subsequent acquisition")
        checks.extend(["returned-iterator-remains-reachable", "scanner-and-independent-fds-close-once",
                       "failure-remains-sticky-after-release"])

    elif name in (CASE_NAMES[2], CASE_NAMES[3]):
        kernel, namespace = fresh()
        fds = [namespace["open_owned"]("/", namespace["directory_flags"]()) for unused in range(2)]
        phase = "before" if name == CASE_NAMES[2] else "after"
        kernel.scanner_close_fault = phase
        caught(lambda: namespace["scan_names"](fds[0], 8), "scanner close " + phase + " release")
        scanner = kernel.scanners[0]
        need(kernel.injections == ["scanner-close-" + phase + "-release"] and
             namespace["SCANNER"]["iterator"] is scanner and namespace["SCANNER"]["uncertainClose"],
             "actual iterator custody remains uncertain")
        cleanup_after_fault(namespace)
        report = assert_certain_closed(kernel, namespace)
        need(scanner.close_attempts == 1 and scanner.closed == (phase == "after")
             and report["failed"] and report["uncertainScannerClose"] and not report["allClosed"],
             "neither before-release nor after-release ambiguity is retried or cleared")
        checks.extend(["injected-" + phase + "-release-close-reached",
                       "uncertain-scanner-retained-without-retry", "independent-descriptors-closed"])

    elif name == CASE_NAMES[4]:
        for walker in ("parent_fd", "output_parent"):
            kernel, namespace = fresh()
            borrowed = namespace["open_owned"]("/", namespace["directory_flags"]())
            old = kernel.next_fd
            kernel.close_faults[old] = "before"
            call = (lambda: namespace["parent_fd"]("/var/lib/fixed-leaf")) if walker == "parent_fd" \
                   else (lambda: namespace["output_parent"]())
            caught(call, "capture cleanup failed")
            next_fd = old + 1
            report = assert_certain_closed(kernel, namespace, (borrowed, old))
            need(kernel.injections == ["fd-close-before-release:" + str(old)] and
                 kernel.close_attempts.get(old) == 1 and kernel.close_attempts.get(next_fd) == 1
                 and borrowed not in kernel.close_attempts and report["uncertainDescriptors"] == [old],
                 walker + " cancelled return retains old uncertainty and closes only new certain scope")
            namespace["close_owned"](borrowed)
            report = assert_certain_closed(kernel, namespace, (old,))
            need(report["failed"] and not report["allClosed"],
                 "the caller alone releases its pre-existing handle")
            checks.append(walker + "-cancelled-return-protects-caller-handle")

    elif name == CASE_NAMES[5]:
        kernel, namespace = fresh()
        kernel.replace_on_directory_open = True
        caught(lambda: namespace["output_preflight"](), "before normalization")
        need(kernel.injections == ["named-open-directory-replacement"] and kernel.mkdir_calls == 1
             and not any(event[0] in ("fchown", "fchmod") for event in kernel.events)
             and namespace["OUTPUT_ADMITTED"] is False and namespace["OUTPUT_ROOT_OWNER"] is None,
             "named/open mismatch refuses before all normalization and source-epoch admission")
        need(namespace["OUTPUT_CREATED"] == [namespace["OUTPUT_ROOT"]]
             and namespace["OUTPUT_CREATION_ATTEMPTS"] == [namespace["OUTPUT_ROOT"]]
             and kernel.create_calls == 0 and kernel.bytes_read == kernel.bytes_written == 0,
             "failed exclusive directory creation remains honestly recorded")
        need(assert_certain_closed(kernel, namespace)["allClosed"], "all certain preflight handles close")
        checks.extend(["before-normalization-mismatch-reached", "no-normalization-or-payload",
                       "created-directory-preserved-and-certain-cleanup-complete"])

    elif name == CASE_NAMES[6]:
        kernel, namespace = fresh()
        kernel.replace_after_directory_normalization = True
        caught(lambda: namespace["output_preflight"](), "after normalization")
        need(kernel.injections == ["post-normalization-directory-replacement"] and
             [event[0] for event in kernel.events if event[0] in ("fchown", "fchmod")] ==
             ["fchown", "fchmod"] and namespace["OUTPUT_ADMITTED"] is False
             and namespace["OUTPUT_ROOT_OWNER"] is None,
             "post-normalization named inode replacement refuses before epoch return")
        need(namespace["OUTPUT_CREATION_ATTEMPTS"] == [namespace["OUTPUT_ROOT"]]
             and namespace["OUTPUT_CREATED"] == [namespace["OUTPUT_ROOT"]]
             and kernel.create_calls == 0 and kernel.bytes_read == kernel.bytes_written == 0,
             "post-normalization failure retains creation evidence without payload")
        need(assert_certain_closed(kernel, namespace)["allClosed"], "certain normalized-root handles close")
        checks.extend(["post-normalization-inode-mismatch-reached", "no-source-epoch-or-payload",
                       "creation-evidence-and-independent-cleanup-retained"])

    elif name == CASE_NAMES[7]:
        kernel, namespace = fresh()
        placement = namespace["output_preflight"]()
        epoch_index = len(kernel.events)
        root = namespace["OUTPUT_ROOT"]
        before, after = placement["parentMetadata11BeforeCreation"], placement["parentMetadata11AtSourceEpoch"]
        need(before != after and before[:5] == after[:5] == namespace["OUTPUT_PARENT_OWNER"]
             and after == namespace["identity"](kernel.snapshot(kernel.nodes["/var/lib"])),
             "the new post-creation parent epoch is distinct and actually returned")
        pre = kernel.events[:epoch_index]
        mkdir_index = next(i for i, event in enumerate(pre) if event[0] == "mkdir")
        normalize_index = next(i for i, event in enumerate(pre) if event[0] == "fchown")
        need(sum(event[0] == "stat" and event[1] == root
                 for event in pre[mkdir_index + 1:normalize_index]) == 2 and
             any(event[0] == "fstat" and event[1] == root
                 for event in pre[mkdir_index + 1:normalize_index]),
             "named-before/open/name observations precede normalization")
        scan_index = next(i for i, event in enumerate(pre) if event[0] == "scandir" and event[1] == root)
        sync_root = next(i for i, event in enumerate(pre) if event[0] == "fsync" and event[1] == root)
        sync_parent = next(i for i, event in enumerate(pre) if event[0] == "fsync" and event[1] == "/var/lib")
        need(mkdir_index < normalize_index < scan_index < sync_root < sync_parent < epoch_index
             and namespace["OUTPUT_ADMITTED"] and kernel.mkdir_calls == 1
             and kernel.create_calls == 0 and kernel.bytes_written == 0
             and assert_certain_closed(kernel, namespace)["allClosed"],
             "empty census and both fsyncs complete before a source epoch or payload")
        namespace["remember_directory"]("/var/lib", after)
        fixture_body = {"schema": "synthetic-capture-persistence-fixture",
                        "scope": "no-current-input-or-runtime-authority", "values": [1, 2, 3]}
        capture = namespace["persist_capture"](fixture_body)
        namespace["final_capture"](capture)
        target = root + "/" + namespace["OUTPUT_FILE"]
        zipped = bytes(kernel.nodes[target]["data"])
        raw_body = namespace["canonical"](fixture_body)
        need(gzip.decompress(zipped) == raw_body and capture["bytes"] == len(zipped)
             and capture["sha256"] == hashlib.sha256(zipped).hexdigest()
             and capture["rawBytes"] == len(raw_body)
             and capture["rawSHA256"] == hashlib.sha256(raw_body).hexdigest()
             and capture["readbackBytes"] == kernel.bytes_read == kernel.bytes_written == len(zipped),
             "actual whole write/readback and exact compressed/raw hashes")
        need(kernel.mkdir_calls == kernel.create_calls == 1
             and namespace["OUTPUT_CREATED"] == [root, target]
             and namespace["OUTPUT_CREATION_ATTEMPTS"] == [root, target]
             and namespace["NAMESPACES"]["/var/lib"] ==
                 namespace["identity"](kernel.snapshot(kernel.nodes["/var/lib"]))
             and assert_certain_closed(kernel, namespace)["allClosed"],
             "one original directory and one fixed file; positive final exact custody")
        create_index = next(i for i, event in enumerate(kernel.events)
                            if event[0] == "open" and event[1] == target and event[3] & kernel.O_CREAT)
        need(create_index >= epoch_index and
             any(event[0] == "fsync" and event[1] == target for event in kernel.events[create_index:]),
             "file creation and durable write occur only after the source epoch")
        checks.extend(["new-parent-epoch-follows-empty-directory-fsyncs",
                       "one-fixed-file-reuses-admitted-directory",
                       "actual-complete-gzip-write-readback-and-final-capture",
                       "positive-custody-and-original-epoch-retained"])

    elif name == CASE_NAMES[8]:
        kernel, namespace = fresh()
        namespace["output_preflight"]()
        root = namespace["OUTPUT_ROOT"]
        kernel.bump(kernel.nodes[root])
        old_create, old_write = kernel.create_calls, kernel.bytes_written
        caught(lambda: namespace["persist_capture"]({"synthetic": True}),
               "same empty output directory at persistence")
        need(kernel.create_calls == old_create == 0 and kernel.bytes_written == old_write == 0
             and kernel.bytes_read == 0 and kernel.mkdir_calls == 1
             and namespace["OUTPUT_CREATION_ATTEMPTS"] == [root]
             and not any(event[0] == "open" and event[3] & kernel.O_CREAT for event in kernel.events),
             "empty-root epoch drift refuses before O_CREAT or output payload")
        need(assert_certain_closed(kernel, namespace)["allClosed"], "drift refusal closes certain handles")
        checks.extend(["actual-empty-root-full11-drift-reached",
                       "refused-before-file-create-and-write", "independent-cleanup-complete"])

    elif name == CASE_NAMES[9]:
        kernel, namespace = fresh()
        fd = namespace["open_owned"]("/", namespace["directory_flags"]())
        kernel.signals.fail_initial_block = True
        caught(lambda: namespace["cleanup_owned"](), "capture cleanup failed")
        report = assert_certain_closed(kernel, namespace, (fd,))
        need(kernel.signals.injections == ["cleanup-mask-before-change"] and
             kernel.close_attempts == {} and report["ownedDescriptors"] == 1
             and report["failed"] and report["uncertainDescriptors"] == [] and not report["allClosed"],
             "failed cleanup mask attempts no unsafe close and retains positive accounting")
        old_open = kernel.open_calls
        caught(lambda: namespace["open_owned"]("/", namespace["directory_flags"]()),
               "no acquisition after capture custody failure")
        need(kernel.open_calls == old_open, "mask failure is sticky before subsequent acquisition")
        checks.extend(["initial-cleanup-mask-failure-reached",
                       "no-close-and-all-records-retained", "sticky-state-refuses-new-work"])

    else:
        raise RuntimeError("unknown fixed capture context")

    need(fixtures and checks, "case has actual fixture reachability and assertions")
    summaries = []
    for kernel, namespace in fixtures:
        report = namespace["custody"]()
        need(all(value == 1 for value in kernel.close_attempts.values()) and
             all(item.close_attempts <= 1 for item in kernel.scanners),
             "no simulated descriptor or scanner retry in any fixture")
        need(not report["allClosed"] or
             (not kernel.handles and all(item.closed for item in kernel.scanners)),
             "positive actual custody implies complete simulated closure")
        summaries.append({
            "ownedDescriptors": report["ownedDescriptors"], "ownedScanners": report["ownedScanners"],
            "uncertainDescriptors": report["uncertainDescriptors"],
            "uncertainScannerClose": report["uncertainScannerClose"], "failed": report["failed"],
            "allClosed": report["allClosed"], "simulatedLiveDescriptors": len(kernel.handles),
            "simulatedLiveScanners": sum(not item.closed for item in kernel.scanners),
            "injectedPaths": kernel.injections + kernel.signals.injections,
        })
    return {"name": name, "status": "PASS", "checks": checks,
            "fixtureCount": len(fixtures), "syntheticCustody": summaries,
            "simulatedOperations": FAKE_CALLS - before_ops}


def perform():
    global ACTIVE
    need(sys.platform == "linux" and sys.flags.optimize == 0,
         "Linux resource units and enabled exact caller assertions")
    apply_limits()
    install_deadline()
    raw = CONFIG_TEXT.encode("ascii")
    need(len(raw) <= 16384, "closed configuration byte ceiling")
    exact(raw, harness_json(CONFIG_PIN_TEXT), "configuration")
    config = harness_json(raw)
    need(set(config) == {
        "schema", "bundle", "originalWholeSource", "extractionProof", "receivedCollection",
        "subject", "expectedCaseNames", "receivedRecords", "receivedBytes",
        "actualDefinitionRoots", "constantDeclarations", "syntheticContextGroups",
        "syntheticFixtureCount", "maxBundleBytes", "maxConfigBytes", "maxSourceBytes",
        "maxAggregateSourceBytes", "maxASTNodes", "maxFakeCalls", "wallSeconds",
        "outerSeconds", "maxOutputBytes"
    }, "closed ten-context configuration")
    need(config["schema"] == "pinkha-journal838-capture-context-fault-config-v1" and
         (config["maxBundleBytes"], config["maxConfigBytes"], config["maxSourceBytes"],
          config["maxAggregateSourceBytes"], config["maxASTNodes"], config["maxFakeCalls"],
          config["wallSeconds"], config["outerSeconds"], config["maxOutputBytes"]) ==
         (131072, 16384, 131072, 98304, 100000, 4096, 15, 25, 16384),
         "unchanged received-byte and donor lifetime ceilings")
    need(config["originalWholeSource"] == {"gitBlob":"163da324af78a0132620d3d7e4d991328b511091","bytes":978819,"sha256":"4efeca6955178927fcde89b1fce25873c89dbfaab9d5bd50b89df7731e57cd91"} and
         config["receivedCollection"] == {"gitBlob":"edb8ec3e98e2cc97ec9906a787a13452b29a38bd","bytes":20559,"sha256":"f4c2924fe48aa2ed50e7638549324214560f4b3e3174b23276cd7d782af52eae"} and
         config["extractionProof"] == {"gitBlob":"7d99d205c850cdfbe3e35cd08efb57eda4703296","bytes":16709,"sha256":"e278879748ca73cbb2605742bf065ff9e0cce19a0fc6b774c98ff6419836e4bd"},
         "exact reviewed original and separately received declaration provenance")
    spec = config["subject"]
    need(set(spec) == {"collection", "definitions", "constants"} and
         spec["collection"] == config["receivedCollection"] and
         [row["name"] for row in spec["definitions"]] == ["demand","canonical","identity","check","custody_error","custody","open_owned","close_owned","close_scanner","cleanup_owned","scan_names","remember_directory","directory_flags","parent_fd","root_output_guard","output_parent","output_absent","output_preflight","owned_output_state","persist_capture","final_capture"] and
         [row["name"] for row in spec["constants"]] == ["MAX_RSS","MAX_RAW","MAX_NAMESPACES","DEADLINE","CAPTURE_CUSTODY","OWNED_SIGNALS","SCANNER","NAMESPACES","ANCHOR_META","ANCHORS","EXPECTED_NAMESPACES","SDK_ROOT","CLOSE_ERRORS","OUTPUT_ROOT","OUTPUT_NAME","OUTPUT_FILE","OUTPUT_PARENT_OWNER","ROOT_LIVE_FLOOR","OUTPUT_RESERVE","MAX_GZIP","OUTPUT_ADMITTED","OUTPUT_LAST_GUARD","OUTPUT_ANCESTORS","OUTPUT_CREATED","OUTPUT_ROOT_OWNER","OUTPUT_ROOT_BEFORE_CONTENT","OUTPUT_CREATION_ATTEMPTS"],
         "closed actual definition and inert-state selections")
    need(config["expectedCaseNames"] == CASE_NAMES and len(CASE_NAMES) == 10 and
         (config["receivedRecords"], config["receivedBytes"], config["actualDefinitionRoots"],
          config["constantDeclarations"], config["syntheticContextGroups"],
          config["syntheticFixtureCount"]) == (1, 20559, 21, 27, 10, 13),
         "only the ten newly assigned capture context groups")
    ACTIVE = "exact received declaration collection"
    source = load_bundle(config)
    need(len(source) <= 98304, "all received declaration bytes charged")
    for name in CASE_NAMES:
        ACTIVE = name
        ROWS.append(capture_case(source, spec, name))
    need(len(ROWS) == 10 and [row["name"] for row in ROWS] == CASE_NAMES and
         all(row["status"] == "PASS" for row in ROWS) and
         sum(row["fixtureCount"] for row in ROWS) == 13 and
         set(SUBJECT_PLANS) == {"capture"} and FAKE_CALLS <= 4096,
         "all new actual-function capture contexts completed")
    checkpoint()
    ACTIVE = "complete"
    return {
        "schema": "pinkha-journal838-capture-context-fault-result-v1",
        "status": "PASS_RECEIVED_CAPTURE_CONTEXTS_NOT_INPUT_OR_RUNTIME_ACCEPTANCE",
        "configuration": harness_json(CONFIG_PIN_TEXT), "bundle": config["bundle"],
        "originalWholeSourceReference": config["originalWholeSource"],
        "extractionProofReference": config["extractionProof"],
        "receivedCollection": config["receivedCollection"],
        "receivedRecords": 1, "receivedBytes": 20559,
        "actualDefinitionRoots": 21, "actualInertDeclarations": 27,
        "syntheticContextGroups": 10, "syntheticFixtureCount": 13, "cases": ROWS,
        "syntaxNodesVisited": AST_NODES, "simulatedOperationCount": FAKE_CALLS,
        "scope": {
            "completeReceivedCollectionPinned": True, "originalWholeSourceReadByWorker": False,
            "originalWholeSourceQualifiedBySeparateSourcePeers": True,
            "originalModuleTopLevelExecuted": False, "originalPacketOrMainExecuted": False,
            "actualSelectedDefinitionsExecuted": True, "freshStatePerFixture": True,
            "actualPersistenceFunctionsUseOnlyInMemoryFilesystem": True,
            "noNumericUncertainCloseRetry": True, "uncertainScannerNeverRetried": True,
            "failedCleanupDoesNotClaimPositiveClosure": True,
            "kernelBehaviorProven": False, "currentHostInputQualification": False,
            "sourceIdentityOrPayloadMembershipQualifiedByWorker": False,
            "old7Or10Or26Or30Or64Or19Or8Replayed": False,
        },
        "activity": {
            "targetReads": 0, "targetWrites": 0, "realDescriptorOperations": 0,
            "children": 0, "network": 0, "GNU": 0, "Go": 0, "nativeEvents": 0,
            "installation": False, "runtimeAcceptance": False,
        },
    }


result = None
exit_code = 1
try:
    result = perform()
    exit_code = 0
except BaseException as exc:
    result = {
        "schema": "pinkha-journal838-capture-context-fault-result-v1",
        "status": "FAIL_RECEIVED_CAPTURE_CONTEXTS",
        "phase": ACTIVE, "error": {"type": type(exc).__name__, "message": str(exc)[:800]},
        "completedCases": ROWS,
        "simulatedOperationCount": FAKE_CALLS,
        "runtimeAcceptance": False,
    }
finally:
    if TIMER_INSTALLED:
        try:
            signal.setitimer(signal.ITIMER_REAL, 0.0)
        except BaseException as exc:
            RESTORATION_ERRORS.append("cancel alarm: " + type(exc).__name__)
        try:
            signal.signal(signal.SIGALRM, OLD_HANDLER)
        except BaseException as exc:
            RESTORATION_ERRORS.append("restore handler: " + type(exc).__name__)

if RESTORATION_ERRORS:
    exit_code = 1
    result["status"] = "FAIL_RECEIVED_CAPTURE_CONTEXTS"
result["alarmRestorationErrors"] = RESTORATION_ERRORS
result["appliedLimits"] = LIMIT_ROWS
result["elapsedSeconds"] = time.monotonic() - START
result["providerProcessLifetimeMaxRSSKiBBefore"] = INITIAL_LIFETIME_RSS_KIB
result["providerProcessLifetimeMaxRSSKiBAfter"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
result["rssCounterScope"] = "Inherited process-lifetime high-water mark; not a fresh-worker peak and never reset."
result["pythonFlags"] = {
    "isolated": sys.flags.isolated, "noSite": sys.flags.no_site,
    "dontWriteBytecode": sys.dont_write_bytecode, "optimize": sys.flags.optimize,
}
if result["elapsedSeconds"] >= 15.0:
    exit_code = 1
    result["status"] = "FAIL_RECEIVED_CAPTURE_CONTEXTS"
    result["deadlineExceeded"] = True
wire = canonical(result) + b"\n"
if len(wire) > 16384:
    exit_code = 1
    wire = canonical({
        "schema": "pinkha-journal838-capture-context-fault-result-v1",
        "status": "FAIL_RECEIVED_CAPTURE_CONTEXTS",
        "error": "bounded original result exceeded16KiB; no partial PASS",
        "originalResultBytes": len(wire), "runtimeAcceptance": False,
    }) + b"\n"
sys.stdout.write(wire.decode("ascii"))
sys.stdout.flush()
checkpoint()
raise SystemExit(exit_code)
