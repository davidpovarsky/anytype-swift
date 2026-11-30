"""One bounded received-only GNU8 transfer/retirement and additional-refresh witness."""
import sys
sys.dont_write_bytecode = True
import ast
import base64
import hashlib
import json
import posixpath
import re
import struct
import zlib
import resource
import signal
import stat
import time
from pathlib import PurePosixPath
from types import SimpleNamespace

CONFIG_PIN_TEXT = r'''__CONFIG_PIN_TEXT__'''
CONFIG_TEXT = r'''__CONFIG_TEXT__'''
BUNDLE_TEXT = r'''__BUNDLE_TEXT__'''
DATA_TEXT = r'''__DATA_TEXT__'''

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
    "__build_class__": __build_class__, "object": object, "type": type,
    "str": str, "int": int, "bool": bool, "bytes": bytes,
    "len": len, "list": list, "tuple": tuple, "dict": dict, "set": set,
    "range": range, "enumerate": enumerate, "reversed": reversed,
    "getattr": getattr, "hasattr": hasattr, "callable": callable,
    "any": any, "all": all, "ord": ord, "repr": repr, "sum": sum,
    "zip": zip, "next": next, "sorted": sorted, "min": min, "max": max,
    "RuntimeError": RuntimeError, "BaseException": BaseException,
    "FileNotFoundError": FileNotFoundError,
}

def pure_expression(node, values, fake_os):
    if type(node) is ast.Constant:
        need(type(node.value) in (str, int, bool, type(None)), "inert actual constant")
        return node.value
    if type(node) in (ast.Tuple, ast.List, ast.Set):
        parts = [pure_expression(x, values, fake_os) for x in node.elts]
        return tuple(parts) if type(node) is ast.Tuple else (
               set(parts) if type(node) is ast.Set else parts)
    if type(node) is ast.Dict:
        need(all(x is not None for x in node.keys), "no constant dictionary expansion")
        keys = [pure_expression(x, values, fake_os) for x in node.keys]
        vals = [pure_expression(x, values, fake_os) for x in node.values]
        need(len(set(keys)) == len(keys), "unique constant dictionary keys")
        return dict(zip(keys, vals))
    if type(node) is ast.Name:
        need(node.id in values, "only prior admitted constant names")
        return values[node.id]
    if type(node) is ast.Attribute:
        need(type(node.value) is ast.Name and node.value.id == "os"
             and node.attr in FakeOS.CONSTANTS, "only fixed simulated OS flag constants")
        return FakeOS.CONSTANTS[node.attr]
    if type(node) is ast.BinOp:
        left = pure_expression(node.left, values, fake_os)
        right = pure_expression(node.right, values, fake_os)
        if type(node.op) is ast.Add:
            need(type(left) is type(right) and type(left) in (str, int),
                 "pure constant addition")
            return left + right
        need(type(node.op) is ast.BitOr and type(left) is type(right) is int,
             "pure constant bitwise flags")
        return left | right
    if type(node) is ast.DictComp:
        need(len(node.generators) == 1, "one actual constant dictionary generator")
        gen = node.generators[0]
        need(type(gen.target) is ast.Name and gen.target.id == "role"
             and not gen.ifs and not gen.is_async, "fixed inert role binding")
        choices = pure_expression(gen.iter, values, fake_os)
        need(type(choices) is tuple and choices == ("cc1", "as", "collect2", "ld"),
             "four exact actual GNU role strings")
        result = {}
        for choice in choices:
            scope = dict(values)
            scope["role"] = choice
            key = pure_expression(node.key, scope, fake_os)
            value = pure_expression(node.value, scope, fake_os)
            need(type(key) is type(value) is str and key not in result,
                 "unique pure GNU role mapping")
            result[key] = value
        return result
    raise RuntimeError("received portable faults: non-inert constant expression")

SUBJECT_PLANS = {}

def prepare_subject(raw, role, spec, fake_os):
    global AST_NODES
    checkpoint()
    exact(raw, spec["source"], role + " received source")
    need(len(raw) <= 131072 and raw.decode("utf-8").encode("utf-8") == raw,
         "bounded exact UTF-8 source")
    tree = ast.parse(raw.decode("utf-8"), filename="<received-" + role + ">")
    for index, unused in enumerate(ast.walk(tree)):
        AST_NODES += 1
        need(AST_NODES <= 100000, "bounded cumulative AST node visits")
        if index % 256 == 0:
            checkpoint()
    raw_lines = raw.splitlines(keepends=True)
    top_functions = {node.name: node for node in tree.body if type(node) is ast.FunctionDef}
    classes = {node.name: node for node in tree.body if type(node) is ast.ClassDef}
    constant_groups = {tuple(x["names"]) for x in spec["constants"]}
    need(len(constant_groups) == len(spec["constants"]), "unique selected constant groups")
    assignments = {}
    for node in tree.body:
        if type(node) is not ast.Assign or len(node.targets) != 1:
            continue
        target = node.targets[0]
        if type(target) is ast.Name:
            names = (target.id,)
        elif type(target) is ast.Tuple and all(type(x) is ast.Name for x in target.elts):
            names = tuple(x.id for x in target.elts)
        else:
            continue
        if names in constant_groups:
            need(names not in assignments, "unique selected constant declaration")
            assignments[names] = node
    values = {}
    for wanted in spec["constants"]:
        names = tuple(wanted["names"])
        need(names in assignments and not any(name in values for name in names),
             "actual constant declaration exists once")
        node = assignments[names]
        span(raw_lines, node, wanted, role + " constants " + ",".join(names))
        value = pure_expression(node.value, values, fake_os)
        if type(node.targets[0]) is ast.Tuple:
            need(type(value) is tuple and len(value) == len(names),
                 "exact inert actual tuple unpack")
            values.update(zip(names, value))
        else:
            need(len(names) == 1, "one plain inert constant target")
            values[names[0]] = value
    class_name = "Inputs" if role == "core" else "Reader"
    need(role in ("core", "consumer") and class_name in classes,
         "one fixed original source class")
    original = classes[class_name]
    need(not original.bases and not original.keywords and not original.decorator_list,
         "plain exact original class declaration")
    module_nodes, methods, selected = [], [], set()
    for wanted in spec["definitions"]:
        key = (wanted["scope"], wanted["name"])
        need(key not in selected, "one exact selected definition")
        selected.add(key)
        if wanted["scope"] == "module":
            need(wanted["name"] in top_functions, "named actual module definition exists")
            node = top_functions[wanted["name"]]
            module_nodes.append(checked_function(raw_lines, node, wanted, role + "/" + wanted["name"]))
        else:
            need(wanted["scope"] == class_name, "closed exact class method scope")
            candidates = [x for x in original.body if type(x) is ast.FunctionDef
                          and x.name == wanted["name"]]
            need(len(candidates) == 1, "one exact actual class method")
            methods.append(checked_function(raw_lines, candidates[0], wanted,
                                            role + "/" + wanted["name"]))
    need(sum(node.name == "__init__" for node in methods) == 1,
         "complete original pure constructor selected once")
    isolated_class = ast.ClassDef(name=class_name, bases=[], keywords=[],
                                 body=methods, decorator_list=[])
    if "type_params" in ast.ClassDef._fields:
        isolated_class.type_params = []
    ast.copy_location(isolated_class, original)
    module_nodes.append(isolated_class)
    code = ast.fix_missing_locations(ast.Module(body=module_nodes, type_ignores=[]))
    defined = {x["name"] for x in spec["definitions"] if x["scope"] == "module"}
    defined.add(class_name)
    return (compile(code, "<selected-" + role + "-definitions>", "exec"), values, defined)

def load_subject(raw, role, spec, fake_os, fake_signal):
    checkpoint()
    if role not in SUBJECT_PLANS:
        SUBJECT_PLANS[role] = prepare_subject(raw, role, spec, fake_os)
    code, values, defined = SUBJECT_PLANS[role]
    namespace = {"__builtins__": PURE_BUILTINS, "__name__": "received_portable_" + role,
                 "os": fake_os, "signal": fake_signal, "stat": stat,
                 "base64": base64, "posixpath": posixpath, "Path": PurePosixPath,
                 "hashlib": hashlib, "json": json, "re": re, "struct": struct, "zlib": zlib}
    namespace.update(values)
    # Only source-pinned definitions are executed. Source imports, assignments,
    # main, restoration, admission, payload methods and module calls are excluded.
    exec(code, namespace)
    need(set(namespace) == {"__builtins__", "__name__", "os", "signal", "stat",
                           "base64", "posixpath", "Path", "hashlib", "json", "re",
                           "struct", "zlib", *values, *defined},
         "closed exact definition-only namespace")
    return namespace

def load_bundle(config):
    raw = BUNDLE_TEXT.encode("ascii")
    need(len(raw) <= 327680, "inherited received source-bundle byte ceiling")
    exact(raw, config["bundle"], "source bundle")
    value = harness_json(raw)
    need(set(value) == {"schema", "sources"} and
         value["schema"] == "pinkha-gnu8-portable-fault-source-bundle-v1"
         and type(value["sources"]) is list and len(value["sources"]) == 2,
         "closed two-source received bundle")
    result = {}
    for row, role in zip(value["sources"], ("core", "consumer")):
        need(set(row) == {"role", "pin", "base64"} and row["role"] == role
             and row["pin"] == config["subjects"][role]["source"],
             "fixed received source order and pin")
        need(type(row["base64"]) is str and len(row["base64"]) <= 174764,
             "bounded source base64 before decode")
        decoded = base64.b64decode(row["base64"], validate=True)
        need(base64.b64encode(decoded).decode("ascii") == row["base64"],
             "canonical exact source base64")
        exact(decoded, row["pin"], role)
        result[role] = decoded
    need(sum(len(x) for x in result.values()) == config["receivedSourceBytes"] <= 196608,
         "exact aggregate received source bytes")
    return result

def load_data_bundle(config):
    raw = DATA_TEXT.encode("ascii")
    need(len(raw) <= 704512, "new finite received-data armour ceiling")
    exact(raw, config["dataBundle"], "genuine data bundle")
    value = harness_json(raw)
    need(set(value) == {"schema", "data"} and
         value["schema"] == "pinkha-gnu8-portable-genuine-data-bundle-v1"
         and type(value["data"]) is list and len(value["data"]) == 3,
         "closed new three-original received-data lane")
    result = {}
    total = 0
    for row, role in zip(value["data"], ("retained", "packet", "additional")):
        need(set(row) == {"role", "pin", "base64"} and row["role"] == role
             and row["pin"] == config["dataPins"][role],
             "fixed genuine data order and whole pin")
        expected_size = row["pin"]["bytes"]
        need(type(expected_size) is int and 0 < expected_size <= 205280
             and total + expected_size <= 524288,
             "prospective new received-data cap separate from source allowance")
        need(type(row["base64"]) is str and
             len(row["base64"]) == 4 * ((expected_size + 2) // 3),
             "exact finite data armour before decode")
        decoded = base64.b64decode(row["base64"], validate=True)
        need(base64.b64encode(decoded).decode("ascii") == row["base64"],
             "canonical whole genuine data base64")
        exact(decoded, row["pin"], role)
        total += len(decoded)
        result[role] = decoded
    need(total == config["receivedDataBytes"] == 510397 <= 524288,
         "exact three-original total in newly declared received-data lane")
    return result

def fake_call(name):
    global FAKE_CALLS
    checkpoint()
    FAKE_CALLS += 1
    need(FAKE_CALLS <= 4096, "bounded simulated operations")
    need(type(name) is str and len(name) <= 128, "bounded simulated operation label")

class SyntheticFault(RuntimeError):
    pass

class FakeSignal:
    SIG_BLOCK = 0
    SIG_SETMASK = 2
    SIGALRM = 14
    SIGTERM = 15
    SIGINT = 2

    def __init__(self, fake_os, restore_after=None):
        self.os = fake_os
        self.blocked = frozenset()
        self.restore_after = restore_after
        self.injected = False
        self.calls = []
        self.reader = None
        self.fail_outer_restore = False

    def pthread_sigmask(self, how, values):
        fake_call("signal-mask")
        need(how in (self.SIG_BLOCK, self.SIG_SETMASK), "two simulated signal operations")
        old = self.blocked
        proposed = frozenset(values)
        self.blocked = old | proposed if how == self.SIG_BLOCK else proposed
        self.calls.append((how, tuple(sorted(proposed))))
        if (how == self.SIG_SETMASK and not proposed and self.fail_outer_restore
                and self.reader is not None and self.reader._owned and not self.injected):
            self.injected = True
            raise SyntheticFault("injected outer restoration after actual return registration")
        if how == self.SIG_SETMASK and self.restore_after and not self.injected:
            kind, path = self.restore_after
            if self.os.last_effect == (kind, path):
                self.injected = True
                raise SyntheticFault("injected signal restoration after " + kind)
        return old

class FakeOS:
    CONSTANTS = {
        "O_RDONLY": 0, "O_WRONLY": 1, "O_RDWR": 2, "O_CREAT": 64, "O_EXCL": 128,
        "O_NONBLOCK": 2048, "O_DIRECTORY": 65536, "O_NOFOLLOW": 131072,
        "O_NOATIME": 262144, "O_CLOEXEC": 524288, "O_PATH": 2097152,
    }

    def __init__(self, close_faults=None, open_fault=None, metadata_fault=None):
        for name, value in self.CONSTANTS.items():
            setattr(self, name, value)
        self.nodes = {}
        for number, path in enumerate(("/", "/usr", "/usr/bin", "/usr/bin/tool", "/usr/bin/link"), 1):
            mode = stat.S_IFREG | 0o644 if path.endswith("/tool") else (
                   stat.S_IFLNK | 0o777 if path.endswith("/link") else stat.S_IFDIR | 0o755)
            self.nodes[path] = SimpleNamespace(
                st_dev=1, st_ino=number, st_mode=mode, st_uid=0, st_gid=0,
                st_nlink=2 if stat.S_ISDIR(mode) else 1, st_size=64, st_blocks=8,
                st_atime_ns=100, st_mtime_ns=100, st_ctime_ns=100)
        self.active = {900: "/borrowed"}
        self.all_opened = {}
        self.open_attempts = []
        self.close_attempts = []
        self.close_counts = {}
        self.close_faults = dict(close_faults or {})
        self.open_fault = open_fault
        self.metadata_fault = metadata_fault
        self.metadata_injected = False
        self.injected_closes = set()
        self.injected_open = False
        self.next_fd = 100
        self.peak_owned = 0
        self.last_effect = None
        self.events = []

    def fsencode(self, value):
        fake_call("fsencode")
        return str(value).encode("utf-8")

    def path(self, value, dir_fd):
        value = str(value)
        if value.startswith("/"):
            return posixpath.normpath(value)
        need(dir_fd in self.active and dir_fd != 900, "known owned directory descriptor")
        return posixpath.normpath(posixpath.join(self.active[dir_fd], value))

    def open(self, value, flags, mode=0o777, dir_fd=None):
        fake_call("open")
        path = self.path(value, dir_fd)
        self.open_attempts.append(path)
        need(path in self.nodes, "closed synthetic filesystem")
        need(type(flags) is int and flags & self.O_CLOEXEC, "actual CLOEXEC open flag")
        if dir_fd is not None:
            need(flags & self.O_NOFOLLOW, "actual relative NOFOLLOW open flag")
        if self.open_fault == path and not self.injected_open:
            self.injected_open = True
            raise SyntheticFault("injected open failure")
        fd = self.next_fd
        self.next_fd += 1
        self.active[fd] = path
        self.all_opened[fd] = path
        self.peak_owned = max(self.peak_owned, len(self.active) - 1)
        need(self.peak_owned <= 8, "bounded simulated owned descriptors")
        self.last_effect = ("open", path)
        self.events.append(("open", fd, path))
        return fd

    def close(self, fd):
        fake_call("close")
        need(type(fd) is int and fd in self.all_opened and fd != 900,
             "only a newly owned synthetic descriptor may close")
        self.close_counts[fd] = self.close_counts.get(fd, 0) + 1
        need(self.close_counts[fd] == 1, "no second close attempt for any numeric descriptor")
        path = self.all_opened[fd]
        self.close_attempts.append((fd, path))
        self.events.append(("close", fd, path))
        need(fd in self.active, "only a still-active fake close is first attempted")
        fault = self.close_faults.get(path)
        if fault and path not in self.injected_closes:
            self.injected_closes.add(path)
            if fault == "after":
                del self.active[fd]
            else:
                need(fault == "before", "fixed fake close error timing")
            self.last_effect = ("close", path)
            raise SyntheticFault("injected close failure " + fault)
        del self.active[fd]
        self.last_effect = ("close", path)

    def fstat(self, fd):
        fake_call("fstat")
        need(fd in self.active and fd != 900, "owned synthetic fstat")
        path = self.active[fd]
        value = self.nodes[path]
        if path == self.metadata_fault and not self.metadata_injected:
            self.metadata_injected = True
            return SimpleNamespace(**{**vars(value), "st_ino": value.st_ino + 100})
        return value

    def stat(self, value, dir_fd=None, follow_symlinks=False):
        fake_call("stat")
        need(follow_symlinks is False, "actual no-follow metadata")
        path = self.path(value, dir_fd)
        need(path in self.nodes, "closed synthetic stat path")
        return self.nodes[path]

    def readlink(self, value, dir_fd=None):
        fake_call("readlink")
        need(self.path(value, dir_fd) == "/usr/bin/link", "one declared synthetic link")
        return "tool"

class RejectRegistration(dict):
    def __init__(self, after_insert):
        dict.__init__(self)
        self.after_insert = after_insert
        self.injected = False

    def __setitem__(self, key, value):
        if not self.injected:
            self.injected = True
            if self.after_insert:
                dict.__setitem__(self, key, value)
            raise SyntheticFault("injected returned-descriptor registration")
        dict.__setitem__(self, key, value)

class RejectRemoval(dict):
    def __init__(self):
        dict.__init__(self)
        self.injected = False

    def __delitem__(self, key):
        if not self.injected:
            self.injected = True
            raise SyntheticFault("injected post-close registration removal")
        dict.__delitem__(self, key)

def expected_failure(operation, fragment=None):
    try:
        operation()
    except BaseException as error:
        need(isinstance(error, RuntimeError), "expected bounded actual-method refusal type")
        if fragment is not None:
            need(fragment in str(error), "expected refusal reaches the declared layer")
        return {"type": type(error).__name__, "message": str(error)[:180]}
    raise RuntimeError("received portable faults: intended adverse call returned")

class Fixture:
    def __init__(self, sources, specs, selected_sources, close_faults=None):
        self.os = FakeOS(close_faults=close_faults)
        self.signal = FakeSignal(self.os)
        self.core = load_subject(sources["core"], "core", specs["core"], self.os, self.signal)
        self.consumer = load_subject(sources["consumer"], "consumer", specs["consumer"],
                                     self.os, self.signal)
        self.reader = self.consumer["Reader"](checkpoint)
        self.signal.reader = self.reader
        self.owned_type = self.consumer["owned_input_type"](
            self.reader, SimpleNamespace(**self.core))
        self.selected_sources = selected_sources
        self.original = self.owned_type(selected_sources, checkpoint)
        need(self.reader._core_owners[0][0] is self.original
             and len(self.reader._core_owners) == 7,
             "actual first restored-owner position and unchanged seven slots")
        self.peak_owners = 1

    def temporary(self):
        value = self.owned_type(self.selected_sources, checkpoint)
        self.peak_owners = max(self.peak_owners,
            sum(row is not None for row in self.reader._core_owners))
        return value

    def resolve(self, owner=None):
        target = self.original if owner is None else owner
        answer = target.resolve_open("/usr/bin/tool", self.os.O_PATH)
        need(type(answer) is tuple and len(answer) == 2 and answer[1] == "/usr/bin/tool"
             and answer[0] in self.reader._owned
             and self.reader._owned[answer[0]]["uncertainClose"] is False,
             "actual resolved answer is owned by the existing Reader")
        return answer[0]

    def report(self):
        return self.reader.custody()

    def finish(self, expected_failed, expected_closed, expected_active):
        before = dict(self.os.close_counts)
        report = self.reader.close()
        need(report["closed"] is True and report["failed"] is expected_failed
             and report["allClosed"] is expected_closed,
             "expected final sticky failure and positive descriptor closure")
        need(len(self.os.active) - 1 == expected_active and self.os.active[900] == "/borrowed",
             "expected residual uncertainty and untouched borrowed descriptor")
        held = {row["fd"] for row in self.reader._owned.values()}
        if self.reader._pending is not None:
            held.add(self.reader._pending["fd"])
        held.update(row["fd"] for row in
                    report["coreResolverCustody"]["untransferredDescriptors"])
        need(set(self.os.active) - {900} <= held,
             "every still-active synthetic handle has retained actual ownership")
        need(all(self.os.close_counts.get(fd) == 1 for fd in self.os.all_opened)
             and all(fd != 900 for fd, unused in self.os.close_attempts),
             "one close attempt per acquired numeric descriptor and no borrowed close")
        need(self.signal.blocked == frozenset(), "outer synthetic signal mask restored")
        after = dict(self.os.close_counts)
        again = self.reader.close()
        need(self.os.close_counts == after and again == report,
             "repeated bounded owner cleanup never retries uncertainty")
        need(self.reader._core_owners[0][0] is self.original
             and len(self.reader._core_owners) == 7,
             "permanent owner position and original fixed registry retained")
        return report

CUSTODY_CASES = [
    "returned-file-transfer",
    "recorded-directory-transfer",
    "registration-before-insert",
    "registration-after-insert",
    "registration-cleanup-close-before-effect",
    "registration-cleanup-close-after-effect",
    "outer-mask-restore-after-registration",
    "unreturned-core-ancestor-close",
    "uncertain-return-plus-independent-return",
    "post-close-bookkeeping-failure",
    "original-owner-cannot-retire",
    "temporary-owner-with-return-cannot-retire",
    "uncertain-core-owner-cannot-retire",
    "failed-empty-core-owner-cannot-retire",
    "forty-four-positive-temporary-retirements",
]
GENUINE_CASE = "genuine-additional-refresh-originals"

def custody_case(sources, specs, selected_sources, name):
    checkpoint()
    close_faults = None
    if name == "registration-cleanup-close-before-effect":
        close_faults = {"/usr/bin/tool": "before"}
    elif name == "registration-cleanup-close-after-effect":
        close_faults = {"/usr/bin/tool": "after"}
    elif name == "unreturned-core-ancestor-close":
        close_faults = {"/usr/bin": "before"}
    elif name == "uncertain-return-plus-independent-return":
        close_faults = {"/usr/bin/tool": "before"}
    fixture = Fixture(sources, specs, selected_sources, close_faults)
    reader = fixture.reader
    expected_failed, expected_closed, expected_active = False, True, 0
    refusals = []
    retirements = 0
    if name == "returned-file-transfer":
        fd = fixture.resolve()
        need(fixture.report()["ownedDescriptors"] == 1 and reader._pending is None,
             "returned leaf transferred exactly once")
        reader.release(fd)
        # Invoke the current copied audit through its actual Reader close routes.
        result = fixture.original.audit()
        need(result["unadmittedLeaves"] == 1 and result["files"] == 0
             and result["allCurrentNamesAndFull11Equal"] is True,
             "metadata-only actual audit leaves byte admission absent")
    elif name == "recorded-directory-transfer":
        fixture.original.namespaces = {
            path: fixture.core["full11"](fixture.os.nodes[path])
            for path in ("/", "/usr", "/usr/bin")}
        fd = fixture.original._recorded_directory("/usr/bin")
        need(fd in reader._owned and fixture.os.active[fd] == "/usr/bin",
             "recorded-directory return joined the same Reader")
        reader.release(fd)
    elif name in ("registration-before-insert", "registration-after-insert",
                  "registration-cleanup-close-before-effect",
                  "registration-cleanup-close-after-effect"):
        after_insert = name == "registration-after-insert"
        reader._owned = RejectRegistration(after_insert)
        refusals.append(expected_failure(lambda: fixture.resolve(),
                                         "returned-descriptor registration"))
        need(reader._owned.injected, "actual returned registration reached fault")
        expected_failed = True
        expected_closed = name == "registration-before-insert"
        expected_active = 1 if name == "registration-cleanup-close-before-effect" else 0
        need(reader._pending is None if expected_closed or after_insert else
             reader._pending is not None, "actual pending registration ownership state")
        if after_insert:
            need(len(reader._owned) == 1 and
                 next(iter(reader._owned.values()))["uncertainClose"] is True,
                 "partial insertion remains uncertain after its single cleanup close")
    elif name == "outer-mask-restore-after-registration":
        fixture.signal.fail_outer_restore = True
        refusals.append(expected_failure(lambda: fixture.resolve(),
                                         "outer restoration"))
        need(fixture.signal.injected and len(reader._owned) == 1
             and reader._pending is None,
             "failed outer restoration cannot escape or lose registered return")
        expected_failed, expected_closed = True, False
    elif name == "unreturned-core-ancestor-close":
        refusals.append(expected_failure(lambda: fixture.resolve(),
                                         "failed resolver cleanup"))
        report = fixture.report()
        need(not reader._owned and reader._pending is None and
             len(report["coreResolverCustody"]["untransferredDescriptors"]) == 1
             and report["coreResolverCustody"]["failed"] is True,
             "core retains failed ancestor while unreturned leaf closes once")
        expected_failed, expected_closed, expected_active = True, False, 1
    elif name == "uncertain-return-plus-independent-return":
        first = fixture.resolve()
        second = fixture.resolve()
        refusals.append(expected_failure(lambda: reader.release(first),
                                         "injected close failure"))
        need(first in reader._owned and reader._owned[first]["uncertainClose"] is True
             and second in reader._owned and reader._owned[second]["uncertainClose"] is False,
             "first uncertain return cannot replace independent certain ownership")
        expected_failed, expected_closed, expected_active = True, False, 1
    elif name == "post-close-bookkeeping-failure":
        reader._owned = RejectRemoval()
        fd = fixture.resolve()
        refusals.append(expected_failure(lambda: reader.release(fd),
                                         "post-close registration removal"))
        need(reader._owned.injected and fd in reader._owned and
             reader._owned[fd]["uncertainClose"] is True and fd not in fixture.os.active,
             "positive OS close with failed removal remains non-retryable")
        expected_failed, expected_closed = True, False
    elif name == "original-owner-cannot-retire":
        refusals.append(expected_failure(lambda: reader.release_core(fixture.original),
                                         "retain the original restored owner"))
        expected_failed = True
    elif name == "temporary-owner-with-return-cannot-retire":
        temporary = fixture.temporary()
        fixture.resolve(temporary)
        refusals.append(expected_failure(lambda: reader.release_core(temporary),
                                         "positive whole Reader/core closure"))
        need(reader._core_owners[1][0] is temporary and len(reader._owned) == 1,
             "temporary owner remains registered until its returned handle closes")
        expected_failed = True
    elif name in ("uncertain-core-owner-cannot-retire", "failed-empty-core-owner-cannot-retire"):
        temporary = fixture.temporary()
        # This list is the exact private scope passed to the real resolver methods.
        # No constructor, resolver-return predicate or cleanup body is replaced.
        handles = []
        temporary._resolver_handles = handles
        temporary._resolver_acquire(handles, "/", fixture.core["DIR_FLAGS"])
        if name == "uncertain-core-owner-cannot-retire":
            fixture.os.close_faults["/"] = "before"
        else:
            fixture.signal.restore_after = ("close", "/")
        refusals.append(expected_failure(lambda: temporary._resolver_cleanup(handles),
                                         "failed resolver cleanup"))
        need(reader._failed is False and temporary._resolver_failed is True,
             "the core failure is independently visible before Reader retirement")
        refusals.append(expected_failure(lambda: reader.release_core(temporary),
                                         "positive whole Reader/core closure"))
        need(reader._core_owners[1][0] is temporary,
             "failed temporary core is never positively retired")
        expected_failed = True
        if name == "uncertain-core-owner-cannot-retire":
            expected_closed, expected_active = False, 1
        else:
            need(all(row[0] is None for row in handles),
                 "empty physical core custody does not erase its failed status")
    elif name == "forty-four-positive-temporary-retirements":
        for index in range(44):
            checkpoint()
            temporary = fixture.temporary()
            need(reader._core_owners[1][0] is temporary,
                 "serial temporary checker reuses only a positively vacant slot")
            fd = fixture.resolve(temporary)
            reader.release(fd)
            reader.release_core(temporary)
            retirements += 1
            need(sum(row is not None for row in reader._core_owners) == 1
                 and reader._core_owners[0][0] is fixture.original,
                 "each successful checker releases its exact nonzero owner slot")
        need(retirements == 44 and fixture.peak_owners == 2,
             "four explicit eleven-checker phases fit without adding live slots")
    else:
        raise RuntimeError("unknown closed custody case")
    if expected_failed:
        opens = len(fixture.os.open_attempts)
        refusals.append(expected_failure(lambda: fixture.resolve(),
                                         "live unfailed GNU reader"))
        need(len(fixture.os.open_attempts) == opens,
             "sticky failure prevents new synthetic descriptor work")
    report = fixture.finish(expected_failed, expected_closed, expected_active)
    return {"name": "custody/" + name, "status": "PASS",
            "kind": "SYNTHETIC_ACTUAL_METHOD_FAULT_OR_TRANSFER",
            "acquiredDescriptors": len(fixture.os.all_opened),
            "closeAttempts": len(fixture.os.close_attempts),
            "remainingActiveSyntheticDescriptors": expected_active,
            "retainedReaderDescriptors": report["ownedDescriptors"],
            "retainedCoreDescriptors": len(report["coreResolverCustody"]["untransferredDescriptors"]),
            "stickyFailed": report["failed"], "positiveAllClosed": report["allClosed"],
            "maximumLiveCoreOwners": fixture.peak_owners,
            "successfulTemporaryRetirements": retirements,
            "observedRefusals": len(refusals),
            "borrowedDescriptorUntouched": True, "secondCloseAttempts": 0,
            "actualTargetIO": 0}

def genuine_case(sources, specs, data, config):
    checkpoint()
    fake_os = FakeOS()
    fake_signal = FakeSignal(fake_os)
    core = load_subject(sources["core"], "core", specs["core"], fake_os, fake_signal)
    before_calls = FAKE_CALLS
    before = {name: pin(raw) for name, raw in data.items()}
    retained = core["qualify_retained_prefix"](data["retained"], data["packet"])
    additional = core["qualify_additional_refresh"](data["additional"], retained)
    summary = additional["summary"]
    require_keys = {"summary", "priorRefresh", "currentLedger"}
    need(set(additional) == require_keys
         and retained["summary"]["originalJobStatus"] == "failed"
         and retained["summary"]["originalExitCode"] == 1
         and retained["summary"]["originalAggregateQualified"] is False
         and retained["summary"]["retainedSuccessfulActions"] == 19,
         "genuine original failed aggregate and original nineteen remain unchanged")
    need(summary["currentLedgerSHA256"] == config["expectedCurrentLedgerSHA256"]
         and hashlib.sha256(canonical(additional["currentLedger"])).hexdigest() ==
             config["expectedCurrentLedgerSHA256"]
         and summary["priorRefreshedLedgerSHA256"] == config["expectedPriorLedgerSHA256"]
         and additional["priorRefresh"]["summary"]["currentLedgerSHA256"] ==
             config["expectedPriorLedgerSHA256"],
         "actual new qualifier returns exact separate historical and current projections")
    need((summary["files"], summary["namespaces"], summary["symlinks"], summary["logicalAliases"])
             == (50, 23, 16, 77)
         and len(summary["fileTransitions"]) == 9
         and len(summary["symlinkTransitions"]) == 4
         and len(summary["namespaceTransitions"]) == 0
         and summary["retainedAdditionalRefreshFileBytes"] == 39813936
         and summary["retainedAdditionalRefreshTargetBytes"] == 50
         and summary["retainedAdditionalRefreshPayloadBytes"] == 39813986
         and summary["chargedBeforeFreshReads"] == 106553615,
         "genuine nine-file/four-link accounting under unchanged global bounds")
    need(summary["priorRefreshCapsule"] == core["CURRENT_REFRESH_CAPSULE_PIN"]
         and summary["priorRefreshGzip"] == core["ADDITIONAL_REFRESH_PRIOR_GZIP_PIN"]
         and summary["priorRefreshWholeBytesRetained"] is True
         and summary["oldRefreshNotRelabeled"] is True
         and summary["currentObservationIsNotGNUOrRuntimeAcceptance"] is True,
         "exact old compressed member and honest metadata-only authority")
    need(before == config["dataPins"] == {name: pin(raw) for name, raw in data.items()}
         and FAKE_CALLS == before_calls and not fake_os.open_attempts
         and not fake_os.close_attempts and fake_os.active == {900: "/borrowed"}
         and fake_signal.calls == [],
         "pure actual qualifiers perform zero real or synthetic target operations")
    checkpoint()
    return {"name": "genuine/" + GENUINE_CASE, "status": "PASS",
            "kind": "GENUINE_RECEIVED_DATA_EXACT_NEW_QUALIFIER",
            "decodedOriginalBytes": sum(len(raw) for raw in data.values()),
            "currentLedgerSHA256": summary["currentLedgerSHA256"],
            "priorRefreshedLedgerSHA256": summary["priorRefreshedLedgerSHA256"],
            "priorRefreshGzip": summary["priorRefreshGzip"],
            "retainedSuccessfulActions": 19, "originalAggregateQualified": False,
            "newFileTransitions": 9, "newSymlinkTransitions": 4,
            "additionalChargedBytes": 39813986, "totalBeforeFreshReads": 106553615,
            "simulatedTargetOperations": 0, "actualTargetIO": 0,
            "runtimeAcceptance": False}

def perform():
    global ACTIVE
    need(sys.platform == "linux", "resource-counter units are Linux KiB")
    apply_limits()
    install_deadline()
    config_raw = CONFIG_TEXT.encode("ascii")
    need(len(config_raw) <= 32768, "inherited closed configuration byte ceiling")
    exact(config_raw, harness_json(CONFIG_PIN_TEXT), "configuration")
    config = harness_json(config_raw)
    need(set(config) == {
        "schema", "bundle", "dataBundle", "sourceOrder", "subjects", "dataPins",
        "custodyCaseNames", "genuineCaseName", "expectedCaseNames",
        "receivedSourceRecords", "receivedSourceBytes", "receivedDataRecords",
        "receivedDataBytes", "selectedDefinitionRoots", "constantDeclarations",
        "constantNames", "maxBundleBytes", "maxConfigBytes", "maxSourceBytes",
        "maxAggregateSourceBytes", "maxDataArmourBytes", "maxDataBytes",
        "maxASTNodes", "maxFakeCalls", "wallSeconds", "outerSeconds", "maxOutputBytes",
        "expectedCurrentLedgerSHA256", "expectedPriorLedgerSHA256"
    }, "closed received-only configuration")
    need(config["schema"] == "pinkha-gnu8-portable-received-witness-config-v1"
         and config["sourceOrder"] == ["core", "consumer"]
         and set(config["subjects"]) == {"core", "consumer"}
         and set(config["dataPins"]) == {"retained", "packet", "additional"}
         and (config["maxBundleBytes"], config["maxConfigBytes"], config["maxSourceBytes"],
              config["maxAggregateSourceBytes"], config["maxASTNodes"], config["maxFakeCalls"],
              config["wallSeconds"], config["outerSeconds"], config["maxOutputBytes"]) ==
             (327680, 32768, 131072, 196608, 100000, 4096, 15, 25, 16384)
         and (config["maxDataArmourBytes"], config["maxDataBytes"]) == (704512, 524288),
         "inherited source/resource caps and separate newly bounded data lane")
    for role in ("core", "consumer"):
        spec = config["subjects"][role]
        need(set(spec) == {"source", "origin", "definitions", "constants"},
             "closed exact source subject with defining whole origin")
    need(config["custodyCaseNames"] == CUSTODY_CASES
         and config["genuineCaseName"] == GENUINE_CASE and len(CUSTODY_CASES) == 15
         and config["expectedCaseNames"] ==
             ["custody/" + name for name in CUSTODY_CASES] + ["genuine/" + GENUINE_CASE],
         "exact fifteen custody cases plus one genuine positive")
    need(config["receivedSourceRecords"] == 2
         and config["receivedSourceBytes"] == 143917
         and config["receivedDataRecords"] == 3 and config["receivedDataBytes"] == 510397
         and config["selectedDefinitionRoots"] ==
             sum(len(s["definitions"]) for s in config["subjects"].values()) == 63
         and config["constantDeclarations"] ==
             sum(len(s["constants"]) for s in config["subjects"].values()) == 45
         and config["constantNames"] ==
             sum(len(x["names"]) for s in config["subjects"].values()
                 for x in s["constants"]) == 46,
         "whole exact source/data and complete actual-definition inventory")
    ACTIVE = "whole received source and original data bytes"
    sources = load_bundle(config)
    data = load_data_bundle(config)
    selected_sources = harness_json(data["packet"])["selectedSources"]
    need(type(selected_sources) is list and len(selected_sources) == 23,
         "actual original fixed source selection for the pure constructors")
    for name in CUSTODY_CASES:
        ACTIVE = "custody/" + name
        ROWS.append(custody_case(sources, config["subjects"], selected_sources, name))
    ACTIVE = "genuine/" + GENUINE_CASE
    ROWS.append(genuine_case(sources, config["subjects"], data, config))
    need(len(ROWS) == 16 and [row["name"] for row in ROWS] == config["expectedCaseNames"]
         and all(row["status"] == "PASS" for row in ROWS)
         and set(SUBJECT_PLANS) == {"core", "consumer"},
         "all sixteen exact new checks completed")
    checkpoint()
    ACTIVE = "complete"
    return {
        "schema": "pinkha-gnu8-portable-received-witness-result-v1",
        "status": "PASS_RECEIVED_GNU8_PORTABLE_WITNESS_NOT_RUNTIME_ACCEPTANCE",
        "configuration": harness_json(CONFIG_PIN_TEXT), "bundle": config["bundle"],
        "dataBundle": config["dataBundle"],
        "sources": [{"role": role, "pin": config["subjects"][role]["source"],
                     "origin": config["subjects"][role]["origin"]}
                    for role in config["sourceOrder"]],
        "genuineOriginals": config["dataPins"],
        "receivedSourceRecords": 2, "receivedSourceBytes": 143917,
        "newReceivedDataLane": {"records": 3, "decodedBytes": 510397,
                                "decodedCap": 524288, "armourCap": 704512,
                                "inheritedSourceAllowanceChanged": False},
        "selectedDefinitionRoots": 63, "constantDeclarations": 45, "constantNames": 46,
        "cases": ROWS, "passedCases": 16, "syntheticCustodyCases": 15,
        "genuineAdditionalQualifierPositives": 1,
        "simulatedOperationCount": FAKE_CALLS, "astNodeVisits": AST_NODES,
        "sourceModuleImportsExecuted": 0, "sourceMainExecuted": 0,
        "targetFilesystemOperations": 0, "children": 0, "namespaceChanges": 0,
        "gnuActions": 0, "goCommands": 0, "nativeTestEvents": 0,
        "previous64Or26Or30SuitesReplayed": False,
        "genuineOriginalFailureRelabeled": False, "runtimeAcceptance": False,
        "scope": "Exact new transfer/retirement methods with simulated OS/signal faults, plus the genuine received additional-refresh qualifier; no physical input or GNU/native acceptance.",
    }

result = None
exit_code = 1
try:
    result = perform()
    exit_code = 0
except BaseException as exc:
    result = {
        "schema": "pinkha-gnu8-portable-received-witness-result-v1",
        "status": "FAIL_RECEIVED_GNU8_PORTABLE_WITNESS",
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
    result["status"] = "FAIL_RECEIVED_GNU8_PORTABLE_WITNESS"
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
    result["status"] = "FAIL_RECEIVED_GNU8_PORTABLE_WITNESS"
    result["deadlineExceeded"] = True
wire = canonical(result) + b"\n"
if len(wire) > 16384:
    exit_code = 1
    wire = canonical({
        "schema": "pinkha-gnu8-portable-received-witness-result-v1",
        "status": "FAIL_RECEIVED_GNU8_PORTABLE_WITNESS",
        "error": "bounded original result exceeded16KiB; no partial PASS",
        "originalResultBytes": len(wire), "runtimeAcceptance": False,
    }) + b"\n"
sys.stdout.write(wire.decode("ascii"))
sys.stdout.flush()
checkpoint()
raise SystemExit(exit_code)
