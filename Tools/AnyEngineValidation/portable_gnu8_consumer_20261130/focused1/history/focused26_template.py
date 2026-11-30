"""One bounded received-only check of exact GNU resolver custody methods."""
import sys
sys.dont_write_bytecode = True
import ast
import base64
import hashlib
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
    "__build_class__": __build_class__, "object": object, "type": type,
    "str": str, "int": int, "bool": bool, "bytes": bytes,
    "len": len, "list": list, "tuple": tuple, "dict": dict, "set": set,
    "range": range, "enumerate": enumerate, "reversed": reversed,
    "getattr": getattr, "any": any, "all": all, "ord": ord, "repr": repr,
    "RuntimeError": RuntimeError, "BaseException": BaseException,
}

def pure_expression(node, values, fake_os):
    if type(node) is ast.Constant:
        need(type(node.value) in (str, int, bool, type(None)), "inert actual constant")
        return node.value
    if type(node) in (ast.Tuple, ast.List):
        parts = [pure_expression(x, values, fake_os) for x in node.elts]
        return tuple(parts) if type(node) is ast.Tuple else parts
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
    raise RuntimeError("received resolver faults: non-inert constant expression")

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
    assignments = {}
    constant_names = {x["name"] for x in spec["constants"]}
    for node in tree.body:
        if (type(node) is ast.Assign and len(node.targets) == 1
                and type(node.targets[0]) is ast.Name and node.targets[0].id in constant_names):
            need(node.targets[0].id not in assignments, "unique selected constant name")
            assignments[node.targets[0].id] = node
    values = {}
    for wanted in spec["constants"]:
        need(wanted["name"] in assignments, "actual constant declaration exists")
        node = assignments[wanted["name"]]
        span(raw_lines, node, wanted, role + " constant " + wanted["name"])
        values[wanted["name"]] = pure_expression(node.value, values, fake_os)
    module_nodes, methods = [], []
    for wanted in spec["definitions"]:
        if wanted["scope"] == "module":
            node = top_functions[wanted["name"]]
            module_nodes.append(checked_function(raw_lines, node, wanted, role + "/" + wanted["name"]))
        else:
            need(role == "core" and wanted["scope"] == "Inputs" and "Inputs" in classes,
                 "one exact original resolver class")
            original = classes["Inputs"]
            need(not original.bases and not original.keywords and not original.decorator_list,
                 "plain original class declaration")
            selected = [x for x in original.body if type(x) is ast.FunctionDef and x.name == wanted["name"]]
            need(len(selected) == 1, "one exact original resolver method")
            methods.append(checked_function(raw_lines, selected[0], wanted, role + "/" + wanted["name"]))
    initializer = None
    if role == "core":
        original = classes["Inputs"]
        matches = [x for x in original.body if type(x) is ast.FunctionDef and x.name == "__init__"]
        need(len(matches) == 1, "one actual constructor witness")
        constructor = checked_function(raw_lines, matches[0], spec["constructor"],
                                       "original constructor witness only")
        assignments = []
        expected_targets = [("checkpoint",), ("files", "namespaces", "symlinks"),
                            ("aliases",), ("unadmitted_leaves",)]
        need(len(spec["initializerAssignments"]) == 4, "four actual inert fixture assignments")
        for index, wanted in enumerate(spec["initializerAssignments"]):
            matched = [x for x in constructor.body if type(x) is ast.Assign and x.lineno == wanted["startLine"]]
            need(len(matched) == 1 and len(matched[0].targets) == 1,
                 "one exact direct constructor state assignment")
            node = matched[0]
            span(raw_lines, node, wanted, "actual inert fixture assignment")
            target = node.targets[0]
            targets = target.elts if type(target) is ast.Tuple else [target]
            need(all(type(t) is ast.Attribute and type(t.value) is ast.Name and t.value.id == "self"
                     for t in targets) and tuple(t.attr for t in targets) == expected_targets[index],
                 "closed actual self-state targets")
            if index == 0:
                need(type(node.value) is ast.Name and node.value.id == "checkpoint",
                     "explicit synthetic checkpoint callback")
            else:
                values_to_check = node.value.elts if type(node.value) is ast.Tuple else [node.value]
                need(len(values_to_check) == len(targets) and
                     all(type(x) is ast.Dict and not x.keys and not x.values for x in values_to_check),
                     "only actual empty dictionaries are initialized")
            assignments.append(node)
        initializer = ast.FunctionDef(
            name="_received_fixture_init",
            args=ast.arguments(posonlyargs=[], args=[ast.arg(arg="self"), ast.arg(arg="checkpoint")],
                               vararg=None, kwonlyargs=[], kw_defaults=[], kwarg=None, defaults=[]),
            body=assignments + [ast.Return(value=ast.Constant(value=None))],
            decorator_list=[], returns=None, type_comment=None)
        if "type_params" in ast.FunctionDef._fields:
            initializer.type_params = []
        ast.copy_location(initializer, constructor)
        ast.copy_location(initializer.body[-1], constructor)
    else:
        need(spec["constructor"] is None and spec["initializerAssignments"] == [],
             "parent state is initialized only by the actual opened function")
    if methods:
        isolated_class = ast.ClassDef(name="Inputs", bases=[], keywords=[],
                                     body=methods, decorator_list=[])
        if "type_params" in ast.ClassDef._fields:
            isolated_class.type_params = []
        ast.copy_location(isolated_class, classes["Inputs"])
        module_nodes.append(isolated_class)
    if initializer is not None:
        module_nodes.append(initializer)
    code = ast.fix_missing_locations(ast.Module(body=module_nodes, type_ignores=[]))
    defined = {x["name"] for x in spec["definitions"] if x["scope"] == "module"}
    if methods:
        defined.add("Inputs")
    if initializer is not None:
        defined.add("_received_fixture_init")
    return (compile(code, "<selected-" + role + "-definitions>", "exec"), values, defined)

def load_subject(raw, role, spec, fake_os, fake_signal, tick):
    checkpoint()
    if role not in SUBJECT_PLANS:
        SUBJECT_PLANS[role] = prepare_subject(raw, role, spec, fake_os)
    code, values, defined = SUBJECT_PLANS[role]
    namespace = {"__builtins__": PURE_BUILTINS, "__name__": "received_resolver_" + role,
                 "os": fake_os, "signal": fake_signal, "stat": stat,
                 "base64": base64, "posixpath": posixpath, "Path": PurePosixPath, "tick": tick}
    namespace.update(values)
    # Definition-only code creates fresh functions; no constructor/main/import runs.
    exec(code, namespace)
    need(set(namespace) == {"__builtins__", "__name__", "os", "signal", "stat",
                           "base64", "posixpath", "Path", "tick", *values, *defined},
         "closed exact definition-only namespace")
    return namespace

def load_bundle(config):
    raw = BUNDLE_TEXT.encode("ascii")
    need(len(raw) <= 327680, "received bundle byte ceiling")
    exact(raw, config["bundle"], "bundle")
    value = harness_json(raw)
    need(set(value) == {"schema", "sources"} and
         value["schema"] == "pinkha-gnu-resolver-fault-source-bundle-v1"
         and type(value["sources"]) is list and len(value["sources"]) == 2,
         "closed two-source received bundle")
    result = {}
    for row, role in zip(value["sources"], ("core", "parent")):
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
    need(sum(len(x) for x in result.values()) == config["receivedBytes"] <= 196608,
         "exact aggregate received source bytes")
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

    def pthread_sigmask(self, how, values):
        fake_call("signal-mask")
        need(how in (self.SIG_BLOCK, self.SIG_SETMASK), "two simulated signal operations")
        old = self.blocked
        proposed = frozenset(values)
        self.blocked = old | proposed if how == self.SIG_BLOCK else proposed
        self.calls.append((how, tuple(sorted(proposed))))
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

class RejectAppend(list):
    def append(self, value):
        raise SyntheticFault("injected registration append failure")


CORE_CASES = [
    "resolve/normal-file-transfer", "recorded/normal-directory-transfer",
    "resolve/ancestor-close-before-release", "recorded/ancestor-close-before-release",
    "resolve/ancestor-close-after-release", "recorded/ancestor-close-after-release",
    "resolve/leaf-close-failure", "recorded/leaf-close-failure",
    "resolve/open-failure", "recorded/open-failure",
    "resolve/metadata-failure", "recorded/metadata-failure",
    "resolve/acquisition-mask-restoration-failure", "recorded/acquisition-mask-restoration-failure",
    "resolve/cleanup-mask-restoration-failure", "recorded/cleanup-mask-restoration-failure",
    "resolve/symlink-restart", "helper/pre-open-registration-failure",
]
PARENT_CASES = [
    "normal-root-transfer", "normal-file-transfer",
    "old-close-before-release", "old-close-after-release",
    "final-ancestor-close-failure", "final-leaf-close-failure",
    "acquisition-mask-restoration-failure", "cleanup-mask-restoration-failure",
]

class Fixture:
    def __init__(self, role, raw, spec, close_faults=None, open_fault=None,
                 metadata_fault=None, restore_after=None):
        self.role = role
        self.os = FakeOS(close_faults, open_fault, metadata_fault)
        self.signal = FakeSignal(self.os, restore_after)
        self.namespace = load_subject(raw, role, spec, self.os, self.signal, self.tick)
        self.object = None
        self.returned = False
        self.error = None
        if role == "core":
            self.object = self.namespace["Inputs"]()
            # Run only four exact inert assignments from the original constructor.
            # Its 23-source admission, calls and remaining body are never executed.
            self.namespace["_received_fixture_init"](self.object, self.tick)

    def tick(self):
        fake_call("checkpoint")
        return None

    def seed_directories(self):
        full = self.namespace["full11"]
        for path in ("/", "/usr", "/usr/bin"):
            self.object.namespaces[path] = full(self.os.nodes[path])

    def invoke(self, method, path):
        if self.role == "parent":
            return self.namespace["opened"](path, self.os.O_RDONLY)
        if method == "recorded":
            self.seed_directories()
            return self.object._recorded_directory(path)
        return self.object.resolve_open(path, self.os.O_RDONLY)

    def records(self):
        if self.role == "parent":
            return getattr(self.namespace["opened"], "_custody", {}).get("records", [])
        return getattr(self.object, "_resolver_handles", [])

    def failed(self):
        if self.role == "parent":
            return getattr(self.namespace["opened"], "_custody", {}).get("failed", False)
        return getattr(self.object, "_resolver_failed", False)

    def unchanged_borrower(self):
        need(self.os.active.get(900) == "/borrowed" and 900 not in self.os.close_counts,
             "borrowed descriptor excluded from every actual cleanup")

    def assert_every_owned_close_attempted_once(self):
        need(set(self.os.close_counts) == set(self.os.all_opened)
             and all(x == 1 for x in self.os.close_counts.values()),
             "every acquired descriptor independently closed exactly once or remains uncertain after its one attempt")
        self.unchanged_borrower()

    def assert_failure_state(self, expected_uncertain_paths, active_paths, sticky):
        need(self.error is not None and not self.returned, "failed actual method returns no descriptor")
        self.assert_every_owned_close_attempted_once()
        need({path for fd, path in self.os.active.items() if fd != 900} == set(active_paths),
             "exact actual simulated leftover descriptors")
        live = [entry for entry in self.records() if entry[0] is not None]
        need(all(entry[1] is True and entry[2] is False for entry in live),
             "every unresolved owned record is uncertain and not transferred")
        need({self.os.all_opened[entry[0]] for entry in live} == set(expected_uncertain_paths),
             "exact uncertainty retention even if the fake kernel released the descriptor")
        need(self.failed() is sticky, "exact sticky cleanup-failure state")
        need(self.signal.blocked == frozenset(), "previous simulated signal mask restored")

    def capture_failure(self, method, path):
        try:
            self.invoke(method, path)
            self.returned = True
        except BaseException as error:
            self.error = error

    def refuse_after_cleanup_failure(self, method, path):
        before = (len(self.os.open_attempts), len(self.os.close_attempts))
        if self.role == "core":
            try:
                self.object._resolver_cleanup(self.records())
            except BaseException:
                pass
            need((len(self.os.open_attempts), len(self.os.close_attempts)) == before,
                 "an immediate extra cleanup never retries uncertain numeric descriptors")
        try:
            self.invoke(method, path)
        except RuntimeError as error:
            need("no new" in str(error), "sticky failure guard reached before new opens")
        else:
            raise RuntimeError("received resolver faults: failed owner accepted another scope")
        need((len(self.os.open_attempts), len(self.os.close_attempts)) == before,
             "failed owner creates or closes no new descriptor")

def finish_normal(fixture, method, path, result, physical=None):
    fixture.returned = True
    fd = result[0] if fixture.role == "core" and method == "resolve" else result
    if physical is not None:
        need(type(result) is tuple and result == (fd, physical), "exact physical resolver result")
    need(type(fd) is int and fixture.os.active.get(fd) ==
         (physical if physical is not None else path), "normal transferred leaf is actually live")
    records = fixture.records()
    held = [entry for entry in records if entry[0] is not None]
    need(len(held) == 1 and held[0][0] == fd and held[0][1] is False
         and held[0][2] is True and not fixture.failed(),
         "only the normally returned descriptor is marked transferred")
    need(set(fixture.os.active) == {900, fd}, "all ancestors closed before normal transfer")
    need(fd not in fixture.os.close_counts, "owner has not closed the returned descriptor")
    fixture.os.close(fd)  # Simulated caller owns this normal-return descriptor now.
    fixture.assert_every_owned_close_attempted_once()
    need(set(fixture.os.active) == {900} and fixture.signal.blocked == frozenset(),
         "caller closes the normal transfer; borrowed FD and old signal mask remain")
    return fd

def core_case(raw, spec, name):
    method, short = name.split("/", 1)
    need(name in CORE_CASES, "closed core case")
    path = "/usr/bin" if method == "recorded" else "/usr/bin/tool"
    ancestor = "/usr" if method == "recorded" else "/usr/bin"
    close_faults = {}
    open_fault = metadata_fault = restore_after = None
    expected_uncertain = set()
    active = set()
    sticky = False
    if short.startswith("ancestor-close-"):
        timing = "before" if short == "ancestor-close-before-release" else "after"
        close_faults[ancestor] = timing
        expected_uncertain = {ancestor}
        active = {ancestor} if timing == "before" else set()
        sticky = True
    elif short == "leaf-close-failure":
        metadata_fault = path
        close_faults[path] = "before"
        expected_uncertain = active = {path}
        sticky = True
    elif short == "open-failure":
        open_fault = "/usr/bin"
    elif short == "metadata-failure":
        metadata_fault = path
    elif short == "acquisition-mask-restoration-failure":
        restore_after = ("open", "/")
    elif short == "cleanup-mask-restoration-failure":
        restore_after = ("close", ancestor)
        sticky = True
    fixture = Fixture("core", raw, spec, close_faults, open_fault, metadata_fault, restore_after)
    if short in ("normal-file-transfer", "normal-directory-transfer", "symlink-restart"):
        requested = "/usr/bin/link" if short == "symlink-restart" else path
        result = fixture.invoke(method, requested)
        finish_normal(fixture, method, requested, result,
                      "/usr/bin/tool" if method == "resolve" else None)
        if short == "symlink-restart":
            kinds = [(kind, p) for kind, unused, p in fixture.os.events[:7]]
            need(kinds == [("open", "/"), ("open", "/usr"), ("open", "/usr/bin"),
                           ("close", "/usr/bin"), ("close", "/usr"), ("close", "/"),
                           ("open", "/")],
                 "all old-hop descriptors close before restarting the actual symlink walk")
            need(set(fixture.object.symlinks) == {"/usr/bin/link"} and
                 fixture.object.aliases["/usr/bin/link"] == "/usr/bin/tool",
                 "actual unchanged symlink and alias observations remain")
    elif short == "pre-open-registration-failure":
        handles = RejectAppend()
        fixture.object._resolver_handles = handles
        try:
            fixture.object._resolver_acquire(handles, "/", fixture.namespace["DIR_FLAGS"])
        except SyntheticFault as error:
            need(str(error) == "injected registration append failure", "actual append fault reached")
        else:
            raise RuntimeError("received resolver faults: injected registration did not fail")
        need(not fixture.os.open_attempts and not fixture.os.close_attempts
             and not fixture.signal.calls and handles == [],
             "registration refusal precedes OS acquisition and masking")
        fixture.object._resolver_cleanup(handles)
        fixture.unchanged_borrower()
    else:
        fixture.capture_failure(method, path)
        if close_faults:
            need(fixture.os.injected_closes == set(close_faults), "every intended real-method close fault reached")
        if open_fault:
            need(fixture.os.injected_open, "intended real-method open fault reached")
        if metadata_fault:
            need(fixture.os.metadata_injected, "intended actual metadata comparison reached")
        if restore_after:
            need(fixture.signal.injected, "intended actual mask restoration reached")
        fixture.assert_failure_state(expected_uncertain, active, sticky)
        if sticky:
            fixture.refuse_after_cleanup_failure(method, path)
    checkpoint()
    return {"name": "core/" + name, "status": "PASS",
            "simulatedOpens": len(fixture.os.all_opened),
            "simulatedCloseAttempts": len(fixture.os.close_attempts),
            "uncertainRecords": sum(1 for e in fixture.records() if e[0] is not None and e[1]),
            "borrowedDescriptorUntouched": True, "actualHostFDOperations": 0}

def parent_case(raw, spec, name):
    need(name in PARENT_CASES, "closed parent case")
    path = "/" if name == "normal-root-transfer" else "/usr/bin/tool"
    close_faults = {}
    restore_after = None
    expected_uncertain = set()
    active = set()
    sticky = False
    if name in ("old-close-before-release", "old-close-after-release"):
        timing = "before" if name.endswith("before-release") else "after"
        close_faults["/"] = timing
        expected_uncertain = {"/"}
        active = {"/"} if timing == "before" else set()
        sticky = True
    elif name == "final-ancestor-close-failure":
        close_faults["/usr/bin"] = "before"
        expected_uncertain = active = {"/usr/bin"}
        sticky = True
    elif name == "final-leaf-close-failure":
        close_faults = {"/usr/bin": "before", "/usr/bin/tool": "before"}
        expected_uncertain = active = set(close_faults)
        sticky = True
    elif name == "acquisition-mask-restoration-failure":
        restore_after = ("open", "/")
    elif name == "cleanup-mask-restoration-failure":
        restore_after = ("close", "/")
        sticky = True
    fixture = Fixture("parent", raw, spec, close_faults=close_faults, restore_after=restore_after)
    if name.startswith("normal-"):
        result = fixture.invoke("parent", path)
        finish_normal(fixture, "parent", path, result)
    else:
        fixture.capture_failure("parent", path)
        need(fixture.os.injected_closes == set(close_faults), "all intended parent close faults reached")
        if restore_after:
            need(fixture.signal.injected, "actual parent mask restoration reached")
        fixture.assert_failure_state(expected_uncertain, active, sticky)
        if sticky:
            fixture.refuse_after_cleanup_failure("parent", path)
    checkpoint()
    return {"name": "parent/" + name, "status": "PASS",
            "simulatedOpens": len(fixture.os.all_opened),
            "simulatedCloseAttempts": len(fixture.os.close_attempts),
            "uncertainRecords": sum(1 for e in fixture.records() if e[0] is not None and e[1]),
            "borrowedDescriptorUntouched": True, "actualHostFDOperations": 0}


def perform():
    global ACTIVE
    need(sys.platform == "linux", "resource-counter units are Linux KiB")
    apply_limits()
    install_deadline()
    config_raw = CONFIG_TEXT.encode("ascii")
    need(len(config_raw) <= 32768, "closed configuration byte ceiling")
    exact(config_raw, harness_json(CONFIG_PIN_TEXT), "configuration")
    config = harness_json(config_raw)
    need(set(config) == {
        "schema", "bundle", "sourceOrder", "subjects", "coreCaseNames",
        "parentCaseNames", "expectedCaseNames", "receivedRecords", "receivedBytes",
        "selectedDefinitionRoots", "constantDeclarations", "constructorAssignments",
        "maxBundleBytes", "maxConfigBytes", "maxSourceBytes", "maxAggregateSourceBytes",
        "maxASTNodes", "maxFakeCalls", "wallSeconds", "outerSeconds", "maxOutputBytes"
    }, "closed received-only configuration")
    need(config["schema"] == "pinkha-gnu7-resolver-received-fault-config-v1"
         and config["sourceOrder"] == ["core", "parent"]
         and set(config["subjects"]) == {"core", "parent"}
         and (config["maxBundleBytes"], config["maxConfigBytes"], config["maxSourceBytes"],
              config["maxAggregateSourceBytes"], config["maxASTNodes"], config["maxFakeCalls"],
              config["wallSeconds"], config["outerSeconds"], config["maxOutputBytes"]) ==
             (327680, 32768, 131072, 196608, 100000, 4096, 15, 25, 16384),
         "fixed two-source, received-byte and worker bounds")
    for role in ("core", "parent"):
        spec = config["subjects"][role]
        need(set(spec) == {"source", "definitions", "constants", "constructor", "initializerAssignments"},
             "closed exact source subject")
    need(config["coreCaseNames"] == CORE_CASES and config["parentCaseNames"] == PARENT_CASES
         and len(CORE_CASES) == 18 and len(PARENT_CASES) == 8
         and config["expectedCaseNames"] ==
             ["core/" + name for name in CORE_CASES] + ["parent/" + name for name in PARENT_CASES],
         "exact26 finite new-case names")
    need(config["receivedRecords"] == 2 and config["receivedBytes"] == 187498
         and config["selectedDefinitionRoots"] ==
             sum(len(s["definitions"]) for s in config["subjects"].values()) == 17
         and config["constantDeclarations"] ==
             sum(len(s["constants"]) for s in config["subjects"].values()) == 8
         and config["constructorAssignments"] ==
             sum(len(s["initializerAssignments"]) for s in config["subjects"].values()) == 4,
         "exact whole source and actual-definition inventory")
    ACTIVE = "whole received source bodies"
    sources = load_bundle(config)
    for name in CORE_CASES:
        ACTIVE = "core/" + name
        ROWS.append(core_case(sources["core"], config["subjects"]["core"], name))
    for name in PARENT_CASES:
        ACTIVE = "parent/" + name
        ROWS.append(parent_case(sources["parent"], config["subjects"]["parent"], name))
    need(len(ROWS) == 26 and [row["name"] for row in ROWS] == config["expectedCaseNames"]
         and all(row["status"] == "PASS" for row in ROWS) and set(SUBJECT_PLANS) == {"core", "parent"},
         "all26 exact actual-method synthetic cases completed")
    checkpoint()
    ACTIVE = "complete"
    return {
        "schema": "pinkha-gnu7-resolver-received-fault-result-v1",
        "status": "PASS_RECEIVED_GNU_RESOLVER_FAULTS_NOT_GNU_ACCEPTANCE",
        "configuration": harness_json(CONFIG_PIN_TEXT), "bundle": config["bundle"],
        "sources": [{"role": role, "pin": config["subjects"][role]["source"]}
                    for role in config["sourceOrder"]],
        "receivedRecords": 2, "receivedBytes": 187498,
        "selectedActualDefinitionRoots": 17,
        "nestedActualHelpersWithinParentOpened": 2,
        "actualConstantDeclarations": 8,
        "actualInertConstructorAssignments": 4,
        "syntheticCases": 26, "cases": ROWS,
        "syntaxNodesVisited": AST_NODES, "simulatedOperationCount": FAKE_CALLS,
        "scope": {
            "completeSourceBodiesPinned": True, "originalModuleTopLevelExecuted": False,
            "actualSelectedDefinitionsExecuted": True, "freshDefinitionObjectsPerCase": True,
            "wholeOriginalConstructorExecuted": False,
            "descriptorOperationsUseOnlyFakeOS": True, "signalMasksUseOnlyFakeSignal": True,
            "ancestorCleanupCancelsFailedTransfer": True,
            "uncertainCloseNeverReportedAsPositiveClosure": True,
            "kernelCloseBehaviorProven": False, "actualFilesystemIdentityProven": False,
            "prior64Or19Or8Or37Replayed": False,
        },
        "activity": {
            "realTargetReads": 0, "realTargetWrites": 0, "realTargetDescriptorOperations": 0,
            "children": 0, "networkOperations": 0, "GoCommands": 0, "GNUCommands": 0,
            "nativeEvents": 0, "installation": False, "runtimeAcceptance": False,
        },
    }

result = None
exit_code = 1
try:
    result = perform()
    exit_code = 0
except BaseException as exc:
    result = {
        "schema": "pinkha-gnu7-resolver-received-fault-result-v1",
        "status": "FAIL_RECEIVED_GNU_RESOLVER_FAULTS",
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
    result["status"] = "FAIL_RECEIVED_GNU_RESOLVER_FAULTS"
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
    result["status"] = "FAIL_RECEIVED_GNU_RESOLVER_FAULTS"
    result["deadlineExceeded"] = True
wire = canonical(result) + b"\n"
if len(wire) > 16384:
    exit_code = 1
    wire = canonical({
        "schema": "pinkha-gnu7-resolver-received-fault-result-v1",
        "status": "FAIL_RECEIVED_GNU_RESOLVER_FAULTS",
        "error": "bounded original result exceeded16KiB; no partial PASS",
        "originalResultBytes": len(wire), "runtimeAcceptance": False,
    }) + b"\n"
sys.stdout.write(wire.decode("ascii"))
sys.stdout.flush()
checkpoint()
raise SystemExit(exit_code)
