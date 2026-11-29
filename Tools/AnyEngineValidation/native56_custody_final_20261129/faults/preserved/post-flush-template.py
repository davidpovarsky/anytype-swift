"""Bounded received-source custody faults; every descriptor operation is simulated."""
import sys
sys.dont_write_bytecode = True
import ast
import base64
import hashlib
import json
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

def pure_constant(node):
    if type(node) is ast.Constant:
        need(type(node.value) in (int, str, bool, type(None)), "closed pure literal")
        return node.value
    if type(node) in (ast.Tuple, ast.List, ast.Set):
        values = [pure_constant(x) for x in node.elts]
        return tuple(values) if type(node) is ast.Tuple else (
            set(values) if type(node) is ast.Set else values)
    if type(node) is ast.Attribute and type(node.value) is ast.Name:
        need(node.value.id == "signal" and node.attr in ("SIGINT", "SIGALRM", "SIGTERM"),
             "only fixed signal-number constant attributes")
        return {"SIGINT": 2, "SIGALRM": 14, "SIGTERM": 15}[node.attr]
    if type(node) is ast.Call:
        need(type(node.func) is ast.Name and node.func.id == "PurePosixPath"
             and len(node.args) == 1 and not node.keywords,
             "only inert literal PurePosixPath construction")
        value = pure_constant(node.args[0])
        need(type(value) is str, "literal fixed path")
        return PurePosixPath(value)
    raise RuntimeError("received custody faults: unsupported constant expression")

def assign_constant(target, value, result):
    if type(target) is ast.Name:
        need(target.id not in result, "unique selected constant")
        result[target.id] = value
        return
    need(type(target) in (ast.Tuple, ast.List) and type(value) in (tuple, list)
         and len(target.elts) == len(value), "closed parallel constant assignment")
    for left, right in zip(target.elts, value):
        assign_constant(left, right, result)

def plain_constant(value):
    if type(value) is set:
        return sorted(value)
    if isinstance(value, PurePosixPath):
        return str(value)
    return value

def initializer_value_is_inert(node):
    if type(node) is ast.Constant:
        return type(node.value) in (str, int, bool, type(None))
    if type(node) in (ast.Tuple, ast.List, ast.Set):
        return all(initializer_value_is_inert(x) for x in node.elts)
    if type(node) is ast.Dict:
        return all(k is not None and initializer_value_is_inert(k) and
                   initializer_value_is_inert(v) for k, v in zip(node.keys, node.values))
    if type(node) is ast.Name:
        return node.id in ("MAX_FDS", "preparation_fd")
    if type(node) is ast.BinOp:
        return (type(node.op) is ast.Mult and initializer_value_is_inert(node.left)
                and initializer_value_is_inert(node.right))
    # One exact source constructor uses frozenset(self.roots.values()).
    if type(node) is ast.Call and type(node.func) is ast.Name:
        if node.func.id != "frozenset" or len(node.args) != 1 or node.keywords:
            return False
        inner = node.args[0]
        return (type(inner) is ast.Call and not inner.args and not inner.keywords
                and type(inner.func) is ast.Attribute and inner.func.attr == "values"
                and type(inner.func.value) is ast.Attribute
                and inner.func.value.attr == "roots"
                and type(inner.func.value.value) is ast.Name
                and inner.func.value.value.id == "self")
    return False

def initializer_target_is_self(node):
    if type(node) in (ast.Tuple, ast.List):
        return all(initializer_target_is_self(x) for x in node.elts)
    return (type(node) is ast.Attribute and type(node.value) is ast.Name
            and node.value.id == "self" and not node.attr.startswith("__"))

PURE_BUILTINS = {
    "__build_class__": __build_class__, "object": object,
    "BaseException": BaseException, "RuntimeError": RuntimeError,
    "FileNotFoundError": FileNotFoundError, "int": int, "float": float,
    "bool": bool, "str": str, "dict": dict, "list": list, "tuple": tuple,
    "set": set, "frozenset": frozenset, "len": len, "type": type,
    "getattr": getattr, "all": all, "any": any, "callable": callable,
    "reversed": reversed, "max": max, "min": min, "range": range,
    "enumerate": enumerate, "zip": zip, "sorted": sorted,
}

def load_subject(raw, role, spec):
    global AST_NODES
    checkpoint()
    need(len(raw) <= 131072, "per-source bound before syntax construction")
    exact(raw, spec["source"], role)
    text = raw.decode("utf-8", "strict")
    raw_lines = raw.splitlines(keepends=True)
    tree = ast.parse(text, filename="<received-" + role + ">", mode="exec")
    for index, unused in enumerate(ast.walk(tree)):
        AST_NODES += 1
        need(AST_NODES <= 100000, "aggregate syntax-node ceiling")
        if index % 256 == 0:
            checkpoint()
    class_matches = [x for x in tree.body
                     if type(x) is ast.ClassDef and x.name == spec["className"]]
    need(len(class_matches) == 1, "unique exact original class")
    original_class = class_matches[0]
    need(not original_class.bases and not original_class.keywords
         and not original_class.decorator_list and
         not getattr(original_class, "type_params", []),
         "plain original class has no evaluated bases/decorators")
    top_functions = {x.name: x for x in tree.body if type(x) is ast.FunctionDef}
    methods = {x.name: x for x in original_class.body if type(x) is ast.FunctionDef}
    selected_globals = [checked_function(raw_lines, top_functions[w["name"]], w,
                        role + " global " + w["name"]) for w in spec["globals"]]
    selected_methods = [checked_function(raw_lines, methods[w["name"]], w,
                        role + " method " + w["name"]) for w in spec["methods"]]
    constructor = checked_function(raw_lines, methods["__init__"], spec["constructor"],
                                   role + " constructor witness")
    constants = {}
    for wanted in spec["constantDeclarations"]:
        matches = [x for x in tree.body if type(x) is ast.Assign and
                   x.lineno == wanted["startLine"]]
        need(len(matches) == 1, "one exact selected constant declaration")
        node = matches[0]
        span(raw_lines, node, wanted, role + " constant")
        need(len(node.targets) == 1, "one parallel constant target")
        assign_constant(node.targets[0], pure_constant(node.value), constants)
    need({k: plain_constant(v) for k, v in constants.items()} == spec["constants"],
         "actual source constants equal the closed fixture contract")
    assignments = []
    for wanted in spec["fixtureAssignments"]:
        matches = [x for x in constructor.body if type(x) is ast.Assign and
                   x.lineno == wanted["startLine"]]
        need(len(matches) == 1, "exact original constructor state assignment")
        node = matches[0]
        segment = span(raw_lines, node, wanted, role + " custody initial state")
        need(segment.decode("utf-8").lstrip().startswith(wanted["lhsPrefix"])
             and all(initializer_target_is_self(x) for x in node.targets)
             and initializer_value_is_inert(node.value),
             "only actual inert self-state assignments run in fixture initialization")
        assignments.append(node)
    fixture_init = ast.FunctionDef(
        name="_received_fixture_init",
        args=ast.arguments(posonlyargs=[], args=[ast.arg(arg="self")],
                           vararg=None, kwonlyargs=[], kw_defaults=[],
                           kwarg=None, defaults=[]),
        body=assignments + [ast.Return(value=ast.Constant(value=None))],
        decorator_list=[], returns=None, type_comment=None)
    isolated_class = ast.ClassDef(name=original_class.name, bases=[], keywords=[],
                                 body=selected_methods, decorator_list=[])
    if "type_params" in ast.FunctionDef._fields:
        fixture_init.type_params = []
    if "type_params" in ast.ClassDef._fields:
        isolated_class.type_params = []
    ast.copy_location(fixture_init, constructor)
    ast.copy_location(fixture_init.body[-1], constructor)
    ast.copy_location(isolated_class, original_class)
    module = ast.Module(body=selected_globals + [isolated_class, fixture_init],
                        type_ignores=[])
    namespace = {"__name__": "received_custody_" + role,
                 "__builtins__": PURE_BUILTINS, "stat": stat,
                 "preparation_fd": 101}
    namespace.update(constants)
    exec(compile(ast.fix_missing_locations(module),
                 "<actual-received-definitions-" + role + ">", "exec"),
         namespace, namespace)
    need(set(namespace) == {"__name__", "__builtins__", "stat", "preparation_fd",
                            "_received_fixture_init", spec["className"],
                            *constants, *[w["name"] for w in spec["globals"]]},
         "definition-only namespace has the exact closed dependency set")
    return {"class": namespace[spec["className"]], "globals": namespace,
            "initializer": namespace["_received_fixture_init"], "spec": spec}

def load_bundle(config):
    raw = BUNDLE_TEXT.encode("ascii")
    need(len(raw) <= 524288, "received bundle ceiling")
    exact(raw, config["bundle"], "whole received bundle")
    bundle = harness_json(raw)
    need(set(bundle) == {"schema", "records"} and
         bundle["schema"] == "pinkha-native56-custody-fault-received-sources-v1"
         and type(bundle["records"]) is list and len(bundle["records"]) == 6,
         "closed six-source bundle")
    subjects, total = {}, 0
    for role, member in zip(config["sourceOrder"], bundle["records"]):
        checkpoint()
        spec = config["subjects"][role]
        need(set(member) == {"role", "pin", "sourceBase64"} and
             member["role"] == role and member["pin"] == spec["source"]
             and role not in subjects, "exact ordered source record")
        encoded = member["sourceBase64"]
        need(type(encoded) is str and
             len(encoded) == ((spec["source"]["bytes"] + 2) // 3) * 4,
             "exact base64 length before allocation")
        body = base64.b64decode(encoded, validate=True)
        need(base64.b64encode(body).decode("ascii") == encoded,
             "canonical whole-source base64")
        total += len(body)
        need(total <= 393216, "complete received-source bound")
        subjects[role] = load_subject(body, role, spec)
    need(total == config["receivedBytes"] == 330007 and
         config["receivedRecords"] == 6, "exact six complete source bodies")
    return subjects



def fake_call(name):
    global FAKE_CALLS
    checkpoint()
    FAKE_CALLS += 1
    need(FAKE_CALLS <= 4096, "one finite aggregate simulated-operation budget")

class FakeSignal:
    SIG_BLOCK, SIG_SETMASK = 0, 2
    SIGINT, SIGALRM, SIGTERM = 2, 14, 15
    def __init__(self):
        self.initial = frozenset({3})
        self.mask = set(self.initial)
    def pthread_sigmask(self, operation, values):
        fake_call("simulated signal mask")
        old = set(self.mask)
        if operation == self.SIG_BLOCK:
            self.mask.update(values)
        elif operation == self.SIG_SETMASK:
            self.mask = set(values)
        else:
            raise RuntimeError("received custody faults: unexpected mask operation")
        return old

class FaultDict(dict):
    def __init__(self, initial=None, insert_error=None, delete_error=None, commit_insert=False):
        super().__init__({} if initial is None else initial)
        self.insert_error, self.delete_error = insert_error, delete_error
        self.commit_insert = commit_insert
    def __setitem__(self, key, value):
        error, self.insert_error = self.insert_error, None
        if error is not None:
            if self.commit_insert:
                super().__setitem__(key, value)
            raise error
        super().__setitem__(key, value)
    def __delitem__(self, key):
        error, self.delete_error = self.delete_error, None
        if error is not None:
            raise error
        super().__delitem__(key)

class FaultList(list):
    def __init__(self, initial=(), append_error=None, remove_error=None, commit_append=False):
        super().__init__(initial)
        self.append_error, self.remove_error = append_error, remove_error
        self.commit_append = commit_append
    def append(self, value):
        error, self.append_error = self.append_error, None
        if error is not None:
            if self.commit_append:
                super().append(value)
            raise error
        super().append(value)
    def remove(self, value):
        error, self.remove_error = self.remove_error, None
        if error is not None:
            raise error
        super().remove(value)

class FakeOS:
    O_RDONLY, O_DIRECTORY, O_NOFOLLOW = 0, 65536, 131072
    O_NOATIME, O_CLOEXEC = 262144, 524288
    def __init__(self, signals):
        self.signals = signals
        self.live = {}
        self.next_fd = 201
        self.acquisitions, self.close_calls, self.log = [], [], []
        self.operation_error = None
        self.close_errors = {}
        self.directory = None
        self.output_name = None
        self.parent_fd = 103
        self.change_inode = False
        self.fchown_error = None
        for fd in range(101, 105):
            self.live[fd] = {"tag": "borrowed", "metadata": self.new_metadata(fd)}
        self.borrowed_owners = {fd: self.owner_tuple(row["metadata"])
                                for fd, row in self.live.items()}
    @staticmethod
    def new_metadata(inode, mode=0o40700, gid=0):
        return dict(st_dev=7, st_ino=inode, st_mode=mode, st_uid=0, st_gid=gid,
                    st_nlink=2, st_size=4096, st_blocks=8,
                    st_atime_ns=1000000, st_mtime_ns=2000000, st_ctime_ns=3000000)
    @staticmethod
    def owner_tuple(row):
        return tuple(row[key] for key in ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid"))
    def masked(self):
        need({2, 14, 15} <= self.signals.mask,
             "every simulated acquire/close/creation occurs under the actual mask")
    def allocate(self):
        fake_call("simulated acquisition")
        self.masked()
        error, self.operation_error = self.operation_error, None
        if error is not None:
            raise error
        fd = self.next_fd
        self.next_fd += 1
        need(fd not in self.live, "synthetic descriptor is initially distinct")
        self.live[fd] = {"tag": "owned", "metadata": self.new_metadata(fd)}
        self.acquisitions.append(fd)
        self.log.append(("open", fd))
        return fd
    def close(self, fd):
        fake_call("simulated close")
        self.masked()
        self.close_calls.append(fd)
        self.log.append(("close", fd))
        need(fd in self.live and self.live[fd]["tag"] != "borrowed",
             "actual method never closes absent or borrowed fake FD")
        planned = self.close_errors.pop(fd, None)
        if planned is not None:
            error, remove_before_error = planned
            if remove_before_error:
                del self.live[fd]
            raise error
        del self.live[fd]
    def fstat(self, fd):
        fake_call("simulated fstat")
        need(fd in self.live, "fstat sees one live simulated descriptor")
        return SimpleNamespace(**dict(self.live[fd]["metadata"]))
    def get_inheritable(self, fd):
        fake_call("simulated get_inheritable")
        need(fd in self.live, "inheritable query uses a live simulated descriptor")
        return False
    def set_inheritable(self, fd, value):
        fake_call("simulated set_inheritable")
        need(fd in self.live and value is False, "fixed noninheritability operation")
    def reuse_as_unrelated(self, fd):
        need(fd not in self.live, "reuse is injected only after a simulated release")
        self.live[fd] = {"tag": "unrelated-reused", "metadata": self.new_metadata(fd + 10000)}
    def stat(self, name, *, dir_fd, follow_symlinks):
        fake_call("simulated fixed-name stat")
        need(name == self.output_name and dir_fd == self.parent_fd and
             follow_symlinks is False, "exact synthetic relative root-name query")
        if self.directory is None:
            raise FileNotFoundError("synthetic missing fresh output")
        return SimpleNamespace(**dict(self.directory))
    def mkdir(self, name, *, mode, dir_fd):
        fake_call("simulated exclusive mkdir")
        self.masked()
        need(name == self.output_name and mode == 0o700 and dir_fd == self.parent_fd,
             "exact synthetic exclusive output creation")
        if self.directory is not None:
            raise FileExistsError("synthetic existing output")
        self.directory = self.new_metadata(7001, mode=0o42700, gid=1002)
        self.log.append(("mkdir", name))
    def open(self, name, flags, *, dir_fd):
        fake_call("simulated fixed-root open")
        need(name == self.output_name and dir_fd == self.parent_fd and
             flags == (self.O_RDONLY | self.O_DIRECTORY | self.O_NOFOLLOW |
                       self.O_NOATIME | self.O_CLOEXEC) and self.directory is not None,
             "actual output method uses the closed descriptor-relative flags")
        fd = self.allocate()
        self.live[fd] = {"tag": "owned-output", "metadata": self.directory}
        return fd
    def fchown(self, fd, uid, gid):
        fake_call("simulated fchown")
        self.masked()
        need(fd in self.live and self.live[fd]["tag"] == "owned-output" and
             uid == gid == 0, "normalization is restricted to the newly owned root")
        self.log.append(("fchown", fd, uid, gid))
        error, self.fchown_error = self.fchown_error, None
        if error is not None:
            raise error
        self.directory["st_uid"] = uid
        self.directory["st_gid"] = gid
        self.directory["st_ctime_ns"] += 1
    def fchmod(self, fd, mode):
        fake_call("simulated fchmod")
        self.masked()
        need(fd in self.live and self.live[fd]["tag"] == "owned-output" and mode == 0o700,
             "only the newly owned output mode is normalized")
        self.log.append(("fchmod", fd, mode))
        self.directory["st_mode"] = stat.S_IFDIR | mode
        self.directory["st_ctime_ns"] += 1
        if self.change_inode:
            self.directory["st_ino"] += 1
    def fsync(self, fd):
        fake_call("simulated fsync")
        need(fd in self.live, "fsync uses a live simulated descriptor")
        self.log.append(("fsync", fd))
    def assert_borrowed_unchanged(self):
        need(all(fd in self.live and self.live[fd]["tag"] == "borrowed"
                 and self.owner_tuple(self.live[fd]["metadata"]) == before
                 for fd, before in self.borrowed_owners.items()),
             "all simulated borrowed owners remain untouched")
        need(not (set(self.close_calls) & set(self.borrowed_owners)),
             "no borrowed descriptor reached simulated close")

class Fixture:
    def __init__(self, role, loaded):
        self.role, self.loaded = role, loaded
        self.signals = FakeSignal()
        self.os = FakeOS(self.signals)
        namespace = loaded["globals"]
        namespace.update(os=self.os, signal=self.signals,
                         time=SimpleNamespace(monotonic=lambda: 100.0))
        self.namespace = namespace
        self.guards = []
        cls = loaded["class"]
        if role == "aggregate":
            self.obj = cls(checkpoint)
        else:
            self.obj = object.__new__(cls)
            obj = self.obj
            if role == "source":
                obj.roots = {"ANY": 101, "SDK": 102, "STAGED": 103}
            loaded["initializer"](obj)
            if role == "source":
                obj.anchors = {name: namespace["full11"](self.os.fstat(fd))
                               for name, fd in obj.roots.items()}
                obj.deadline = checkpoint
                obj.resource_guard = checkpoint
                obj.phase = "STAGED"
            elif role == "resources":
                obj.roots = {"root": 101, "development": 102, "parent": 103, "cache": 104}
                obj.borrowed = frozenset(obj.roots.values())
                obj.main_deadline, obj.final_deadline = 1000.0, None
                obj.phase = "OWNED"
                obj.guard = self.resource_guard
                self.os.output_name = namespace["OUTPUT"].name
            elif role == "models":
                obj.preparation_fd = 101
                obj.preparation_identity = namespace["full11"](self.os.fstat(101))
                obj.deadline = checkpoint
                obj.resource_guard = checkpoint
            elif role == "osuserInputs":
                obj.root_fd = 101
                obj.root_owner = namespace["metadata11"](self.os.fstat(101))[:5]
                obj.deadline, obj.checkpoint = 1000.0, checkpoint
            elif role == "owned":
                obj.roots = {"output": 101, "source": 102, "cache": 103}
                obj.borrowed = frozenset(obj.roots.values())
                obj.identities = {name: namespace["metadata"](self.os.fstat(fd))
                                  for name, fd in obj.roots.items()}
                obj.deadline, obj.checkpoint = 1000.0, checkpoint
                obj.requested_bytes, obj.read_budget = 0, 1048576
            else:
                raise RuntimeError("received custody faults: unknown role")
    def resource_guard(self, **kwargs):
        fake_call("synthetic resource-context callback")
        need(kwargs in ({"admission": True, "force": True}, {"force": True}),
             "exact create_output guard interface")
        self.guards.append(dict(kwargs))
    def acquire(self):
        if self.role == "aggregate":
            return self.obj.acquire(self.os.allocate, "synthetic-owned")
        return self.obj.acquire(self.os.allocate)
    def release(self, fd):
        if self.role == "source":
            return self.obj.close(fd)
        return self.obj.close_fd(fd)
    def finish(self):
        if self.role in ("source", "models"):
            return self.obj.abort()
        return self.obj.close()
    def registry(self):
        return self.obj.fds if self.role == "aggregate" else self.obj.opened
    def set_registry(self, value):
        if self.role == "aggregate":
            self.obj.fds = value
        else:
            self.obj.opened = value
    def registration_fault(self, error, commit=False):
        current = self.registry()
        replacement = (FaultList(current, append_error=error, commit_append=commit)
                       if self.role == "owned" else
                       FaultDict(current, insert_error=error, commit_insert=commit))
        self.set_registry(replacement)
    def removal_fault(self, error):
        current = self.registry()
        replacement = (FaultList(current, remove_error=error) if self.role == "owned"
                       else FaultDict(current, delete_error=error))
        self.set_registry(replacement)
    def diagnostics_fault(self, error):
        if self.role in ("owned", "aggregate"):
            self.obj.close_errors = FaultList(self.obj.close_errors, append_error=error)
        else:
            self.obj._fd_errors = FaultList(self.obj._fd_errors, append_error=error)
    def held(self):
        obj = self.obj
        if self.role == "aggregate":
            result = set(obj.fds) | set(obj.uncertain)
            if obj.pending_fd is not None:
                result.add(obj.pending_fd)
            return result
        if self.role == "owned":
            result = set(obj.opened) | {fd for fd in obj.uncertain_fds if fd is not None}
            if obj.unregistered is not None:
                result.add(obj.unregistered)
            return result
        result = set(obj.opened)
        if obj._fd_pending is not None:
            result.add(obj._fd_pending["fd"])
        return result
    def failed(self):
        return self.obj.failed if self.role in ("owned", "aggregate") else self.obj._fd_failed
    def assert_restored(self):
        need(self.signals.mask == set(self.signals.initial), "original simulated signal mask restored")
        self.os.assert_borrowed_unchanged()

GUARD_TEXT = {
    "source": {
        "release": "never retry an uncertain close",
        "borrowed": "never close the caller-owned borrowed root",
        "final": "complete child-FD failure closure",
        "cap": "prospective owned descriptor bound",
        "sticky": "live source-custody component without descriptor failure"},
    "resources": {
        "release": "never retry an uncertain close",
        "borrowed": "never close the caller-owned borrowed root",
        "final": "all component descriptors closed",
        "cap": "prospective owned descriptor bound",
        "sticky": "original main/final deadline"},
    "models": {
        "release": "never retry an uncertain close",
        "borrowed": "never close the caller-owned borrowed root",
        "final": "complete owned-FD abort closure",
        "cap": "prospective owned descriptor bound",
        "sticky": "same preparation identity throughout fixed reads"},
    "osuserInputs": {
        "release": "never retry an uncertain close",
        "borrowed": "never close the caller-owned borrowed root",
        "final": "all owned current-input descriptors closed",
        "cap": "prospective owned descriptor bound",
        "sticky": "one original owner deadline and live input reader"},
    "owned": {
        "release": "close one owned child FD with no previous uncertain close",
        "borrowed": "close one owned child FD with no previous uncertain close",
        "final": "all owned build-file descriptors positively closed",
        "cap": "prospective owned descriptor bound",
        "sticky": "live original owner deadline and no sticky custody failure"},
    "aggregate": {
        "release": "only an owned descriptor with no prior uncertain close",
        "borrowed": "only an owned descriptor with no prior uncertain close",
        "final": "all owner descriptors positively closed",
        "cap": "prospective owned and uncertain descriptor allowance",
        "sticky": "live unfailed owner file custodian"},
}

def exact_error(operation, expected, label):
    checkpoint()
    try:
        operation()
    except BaseException as error:
        need(error is expected, label + " raised the exact injected exception object")
        return
    raise RuntimeError("received custody faults: " + label + " did not raise")

def guard_refusal(operation, text, label):
    checkpoint()
    try:
        operation()
    except RuntimeError as error:
        need(type(error) is RuntimeError and text in str(error),
             label + " reached the exact source guard")
        return
    raise RuntimeError("received custody faults: " + label + " did not reach its refusal")

def assert_no_second_close(fixture, fd, pending=False):
    before = list(fixture.os.close_calls)
    if pending and fixture.role not in ("owned", "aggregate") and fd not in fixture.registry():
        fixture.release(fd)
    else:
        guard_refusal(lambda: fixture.release(fd), GUARD_TEXT[fixture.role]["release"],
                      "immediate finally")
    need(fixture.os.close_calls == before and fd in fixture.held(),
         "immediate finally retains custody without a second simulated close")
    fixture.assert_restored()

def failed_final(fixture):
    guard_refusal(fixture.finish, GUARD_TEXT[fixture.role]["final"], "uncertain final closure")
    fixture.assert_restored()
    need(fixture.held(), "failed final closure still exposes descriptor custody")



def common_case(role, loaded, name):
    fixture = Fixture(role, loaded)
    obj, fake = fixture.obj, fixture.os
    final_kind = None
    details = None
    if name == "normal-registration-and-close":
        fd = fixture.acquire()
        need(fd == 201 and fd in fixture.held(), "actual acquisition registers the returned FD")
        fixture.release(fd)
        need(fake.close_calls == [fd] and not fixture.held(), "normal close clears custody once")
        fixture.finish()
        final_kind = "positive-descriptor-closure"
    elif name == "operation-failure-before-fd":
        planned = OSError("synthetic operation failed before returning a descriptor")
        fake.operation_error = planned
        exact_error(fixture.acquire, planned, "operation failure")
        need(not fake.acquisitions and not fake.close_calls and not fixture.held(),
             "no invented descriptor or cleanup on pre-return failure")
        fixture.finish()
        final_kind = "positive-descriptor-closure"
    elif name == "registration-failure-cleanup":
        planned = MemoryError("synthetic registration error after insertion committed")
        fixture.registration_fault(planned, commit=True)
        exact_error(fixture.acquire, planned, "partially committed registration")
        need(fake.acquisitions == [201] and fake.close_calls == [201] and
             201 not in fake.live and fixture.failed(),
             "one positive emergency close after partially committed registration")
        if role in ("owned", "aggregate"):
            need(not fixture.held(), "positive emergency close removes committed ownership")
            fixture.finish()
            final_kind = "positive-descriptor-closure-with-prior-failure"
        else:
            need(201 in fixture.held(), "conservative marked record remains visible")
            assert_no_second_close(fixture, 201)
            failed_final(fixture)
            final_kind = "refused-with-retained-custody"
        details = "registration-commits-before-injected-error"
    elif name == "registration-failure-uncertain-cleanup":
        registration = MemoryError("synthetic registration failed before insertion")
        close_error = OSError("synthetic emergency close released then raised")
        fixture.registration_fault(registration)
        fake.close_errors[201] = (close_error, True)
        exact_error(fixture.acquire, registration, "registration plus uncertain emergency close")
        need(fake.acquisitions == [201] and fake.close_calls == [201] and
             fixture.failed() and 201 in fixture.held(), "emergency slot retains uncertain custody")
        fake.reuse_as_unrelated(201)
        assert_no_second_close(fixture, 201, pending=True)
        failed_final(fixture)
        need(fake.live[201]["tag"] == "unrelated-reused" and fake.close_calls == [201],
             "uncertain emergency close never retries the reused number")
        final_kind = "refused-with-retained-custody"
    elif name == "uncertain-close-immediate-finally":
        fd = fixture.acquire()
        planned = OSError("synthetic close released then raised")
        fake.close_errors[fd] = (planned, True)
        exact_error(lambda: fixture.release(fd), planned, "uncertain registered close")
        need(fixture.failed() and fd in fixture.held(), "uncertainty is sticky before diagnostics")
        fake.reuse_as_unrelated(fd)
        assert_no_second_close(fixture, fd)
        failed_final(fixture)
        need(fake.close_calls == [fd] and fake.live[fd]["tag"] == "unrelated-reused",
             "registered uncertain FD is not closed twice")
        final_kind = "refused-with-retained-custody"
    elif name == "foreign-or-borrowed-fd-exclusion":
        guard_refusal(lambda: fixture.release(101), GUARD_TEXT[role]["borrowed"],
                      "borrowed or nonowned descriptor")
        need(not fake.close_calls and not fixture.held(), "rejection precedes every close syscall")
        fixture.finish()
        final_kind = "positive-descriptor-closure"
    elif name == "bookkeeping-failure-after-close":
        fd = fixture.acquire()
        planned = MemoryError("synthetic ownership removal failed after positive close")
        fixture.removal_fault(planned)
        exact_error(lambda: fixture.release(fd), planned, "post-close bookkeeping")
        need(fake.close_calls == [fd] and fd not in fake.live and
             fixture.failed() and fd in fixture.held(),
             "positive close followed by bookkeeping failure keeps marked custody")
        fake.reuse_as_unrelated(fd)
        assert_no_second_close(fixture, fd)
        failed_final(fixture)
        need(fake.close_calls == [fd] and fake.live[fd]["tag"] == "unrelated-reused",
             "post-close bookkeeping cannot cause a second close")
        final_kind = "refused-with-retained-custody"
    elif name == "other-cleanup-keeps-uncertain-custody":
        first = fixture.acquire()
        registration = MemoryError("synthetic second registration failed")
        close_error = OSError("synthetic second emergency close released then raised")
        fixture.registration_fault(registration)
        fake.close_errors[202] = (close_error, True)
        exact_error(fixture.acquire, registration, "second emergency custody")
        need(first == 201 and 202 in fixture.held() and fixture.failed(),
             "pending second descriptor coexists with an earlier registered descriptor")
        fake.reuse_as_unrelated(202)
        assert_no_second_close(fixture, 202, pending=True)
        failed_final(fixture)
        need(fake.close_calls == [202, first] and first not in fake.live
             and 202 in fixture.held() and fake.live[202]["tag"] == "unrelated-reused",
             "normal cleanup of the first FD cannot erase or retry pending second custody")
        final_kind = "refused-with-retained-custody"
    elif name == "diagnostic-allocation-keeps-custody":
        fd = fixture.acquire()
        close_error = OSError("synthetic close released then raised before diagnostics")
        diagnostic_error = MemoryError("synthetic diagnostic append failed")
        fake.close_errors[fd] = (close_error, True)
        fixture.diagnostics_fault(diagnostic_error)
        exact_error(lambda: fixture.release(fd), diagnostic_error, "diagnostic allocation")
        need(fixture.failed() and fd in fixture.held() and fake.close_calls == [fd],
             "preexisting custody survives diagnostic allocation failure")
        fake.reuse_as_unrelated(fd)
        assert_no_second_close(fixture, fd)
        failed_final(fixture)
        need(fake.close_calls == [fd] and fake.live[fd]["tag"] == "unrelated-reused",
             "missing diagnostic append does not allow retry")
        final_kind = "refused-with-retained-custody"
    elif name == "prospective-fd-ceiling":
        count = loaded["spec"]["fdCap"]
        acquired = [fixture.acquire() for unused in range(count)]
        need(len(set(acquired)) == count and len(fixture.held()) == count,
             "all original descriptor slots are reached through actual acquire")
        guard_refusal(fixture.acquire, GUARD_TEXT[role]["cap"], "prospective FD ceiling")
        need(fake.acquisitions == acquired, "ceiling refusal precedes another acquisition")
        fixture.finish()
        need(sorted(fake.close_calls) == acquired and len(fake.close_calls) == count,
             "bounded final cleanup closes each admitted descriptor once")
        final_kind = "positive-descriptor-closure"
    else:
        raise RuntimeError("received custody faults: unknown common case")
    fixture.assert_restored()
    if final_kind.startswith("positive"):
        need(not fixture.held() and not any(row["tag"].startswith("owned")
                 for row in fake.live.values()), "positive final descriptor closure is truthful")
    else:
        need(fixture.held() and fixture.failed(), "failed final retains sticky custody")
    return {"name": role + "/" + name, "status": "PASS",
            "acquired": len(fake.acquisitions), "closeCalls": len(fake.close_calls),
            "retained": len(fixture.held()), "final": final_kind,
            **({"detail": details} if details is not None else {})}

def resource_case(loaded, name):
    fixture = Fixture("resources", loaded)
    obj, fake = fixture.obj, fixture.os
    obj.phase = "ADMITTED"
    details = None
    if name == "new-exclusive-sgid-normalization":
        returned = obj.create_output()
        record = obj.output_root_ownership
        need(set(returned) == {"path", "full11AtCreation"}
             and returned["path"] == str(fixture.namespace["OUTPUT"])
             and returned["full11AtCreation"] == record["privateOpenedFull11"],
             "actual create_output retains its exact two-key return")
        need(record["normalizationCompleted"] is True
             and record["exclusiveMkdirCompleted"] is True
             and record["borrowedRootsChownedOrChmodded"] is False
             and record["initialNamedFull11"][4] == "1002"
             and record["initialNamedFull11"][2] == str(0o42700)
             and record["privateOpenedFull11"] == record["privateNamedFull11"]
             and record["privateOpenedFull11"][2:5] == [str(0o40700), "0", "0"],
             "actual root record proves SGID/group normalization on the same fresh name")
        operations = [row[0] for row in fake.log]
        need(operations == ["mkdir", "open", "fchown", "fchmod", "fsync", "fsync"]
             and fake.log[2][1] == fake.log[3][1] == fake.log[4][1] == 201
             and fake.log[5][1] == obj.roots["parent"],
             "exclusive create/open/chown/chmod precedes both actual fsync requests")
        need(fixture.guards == [{"admission": True, "force": True}, {"force": True}]
             and obj.phase == "OWNED", "both original resource-guard callback sites execute")
        details = "exact-new-root-operation-order"
    elif name == "changed-inode-refuses-normalization":
        fake.change_inode = True
        guard_refusal(obj.create_output,
                      "same exclusive inode/name; only owner/mode/ctime may normalize",
                      "post-normalization identity mismatch")
        need(obj.output_root_ownership["normalizationCompleted"] is False
             and obj.output_fd == 201 and fixture.held() == {201}
             and not any(row[0] == "fsync" for row in fake.log),
             "identity failure retains the created root FD and cannot publish success")
        details = "actual-inode-continuity-guard"
    elif name == "preexisting-output-refused":
        fake.directory = fake.new_metadata(8001)
        guard_refusal(obj.create_output, "fixed output already exists",
                      "preexisting fixed output")
        need(not fake.log and not fake.acquisitions and obj.output_root_ownership is None
             and not obj.created and not fixture.held(),
             "existing output is neither opened for mutation nor normalized")
        details = "no-existing-root-mutation"
    elif name == "fchown-failure-preserves-custody":
        planned = OSError("synthetic new-root fchown failed")
        fake.fchown_error = planned
        exact_error(obj.create_output, planned, "new-root ownership normalization")
        need([row[0] for row in fake.log] == ["mkdir", "open", "fchown"]
             and obj.output_root_ownership["normalizationCompleted"] is False
             and obj.output_fd == 201 and fixture.held() == {201}
             and fake.directory["st_gid"] == 1002,
             "failed fchown does not reach chmod or lose the exclusive root descriptor")
        details = "partial-root-custody-retained"
    else:
        raise RuntimeError("received custody faults: unknown resource case")
    fixture.assert_restored()
    fixture.finish()
    fixture.assert_restored()
    need(not fixture.held() and not any(row["tag"].startswith("owned")
             for row in fake.live.values()), "actual final descriptor cleanup is complete")
    need(fake.close_calls == ([] if not fake.acquisitions else [201]),
         "created root closes once; preexisting root never closes")
    return {"name": "resources/" + name, "status": "PASS",
            "acquired": len(fake.acquisitions), "closeCalls": len(fake.close_calls),
            "retained": 0, "final": "positive-descriptor-closure", "detail": details}



def perform():
    global ACTIVE
    need(sys.platform == "linux", "resource-counter units are Linux KiB")
    apply_limits()
    install_deadline()
    config_raw = CONFIG_TEXT.encode("ascii")
    need(len(config_raw) <= 65536, "closed config byte ceiling")
    exact(config_raw, harness_json(CONFIG_PIN_TEXT), "configuration")
    config = harness_json(config_raw)
    need(set(config) == {
        "schema", "bundle", "sourceOrder", "subjects", "expectedCaseNames", "caseNames",
        "resourceCaseNames", "receivedRecords", "receivedBytes", "selectedDefinitions",
        "constantDeclarations", "maxBundleBytes", "maxConfigBytes", "maxSourceBytes",
        "maxAggregateSourceBytes", "maxASTNodes", "maxFakeCalls", "wallSeconds",
        "outerSeconds", "maxOutputBytes", "fixtureAssignmentCount",
        "syntheticInitialStatePolicy"}, "closed received configuration fields")
    need(config["schema"] == "pinkha-native56-custody-fault-received-config-v1"
         and config["sourceOrder"] == ["source", "resources", "models",
                                      "osuserInputs", "owned", "aggregate"]
         and set(config["subjects"]) == set(config["sourceOrder"])
         and (config["maxBundleBytes"], config["maxConfigBytes"], config["maxSourceBytes"],
              config["maxAggregateSourceBytes"], config["maxASTNodes"],
              config["maxFakeCalls"], config["wallSeconds"], config["outerSeconds"],
              config["maxOutputBytes"]) ==
             (524288, 65536, 131072, 393216, 100000, 4096, 15, 25, 16384),
         "fixed received-only subjects and numerical bounds")
    need(sum(len(s["globals"]) + len(s["methods"]) for s in config["subjects"].values())
             == config["selectedDefinitions"] == 51
         and sum(len(s["constantDeclarations"]) for s in config["subjects"].values())
             == config["constantDeclarations"] == 13
         and sum(len(s["fixtureAssignments"]) for s in config["subjects"].values())
             == config["fixtureAssignmentCount"] == 22,
         "exact complete definition/constant/constructor-state inventory")
    ACTIVE = "exact source definitions and inert fixture state"
    subjects = load_bundle(config)
    need(len(config["caseNames"]) == 10 and len(set(config["caseNames"])) == 10
         and len(config["resourceCaseNames"]) == 4
         and len(set(config["resourceCaseNames"])) == 4,
         "closed finite shared case matrix")
    for role in config["sourceOrder"]:
        for name in config["caseNames"]:
            ACTIVE = role + "/" + name
            checkpoint()
            ROWS.append(common_case(role, subjects[role], name))
    for name in config["resourceCaseNames"]:
        ACTIVE = "resources/" + name
        checkpoint()
        ROWS.append(resource_case(subjects["resources"], name))
    need(len(ROWS) == 64 and [row["name"] for row in ROWS] == config["expectedCaseNames"]
         and all(row["status"] == "PASS" for row in ROWS),
         "every exact named synthetic case completed")
    checkpoint()
    ACTIVE = "complete"
    return {
        "schema": "pinkha-native56-received-custody-fault-result-v1",
        "status": "PASS_RECEIVED_CUSTODY_FAULTS_NOT_NATIVE_ACCEPTANCE",
        "configuration": harness_json(CONFIG_PIN_TEXT), "bundle": config["bundle"],
        "sources": [{"role": role, "pin": config["subjects"][role]["source"]}
                    for role in config["sourceOrder"]],
        "receivedRecords": 6, "receivedBytes": 330007,
        "actualFunctionDefinitions": 51, "actualConstantDeclarations": 13,
        "actualConstructorStateAssignments": 22,
        "syntheticCases": 64, "cases": ROWS,
        "syntaxNodesVisited": AST_NODES, "simulatedOperationCount": FAKE_CALLS,
        "scope": {
            "completeSourceBodiesPinned": True, "originalModuleTopLevelExecuted": False,
            "actualSelectedDefinitionsExecuted": True,
            "actualSelectedConstructorStateExecuted": True,
            "onePureAggregateConstructorExecuted": True,
            "descriptorOperationsUseOnlyFakeOS": True, "signalMasksUseOnlyFakeSignal": True,
            "capacityGuardsAreSyntheticCallbacks": True,
            "newRootCasesExerciseActualCreateOutput": True,
            "kernelCloseOrSGIDBehaviorProven": False,
            "actualFilesystemPermissionsProven": False,
            "allNativeEventsStillPending": True,
            "priorFailureIsNotOverriddenByPositiveDescriptorClosure": True,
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
        "schema": "pinkha-native56-received-custody-fault-result-v1",
        "status": "FAIL_RECEIVED_CUSTODY_FAULTS",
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
    result["status"] = "FAIL_RECEIVED_CUSTODY_FAULTS"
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
    result["status"] = "FAIL_RECEIVED_CUSTODY_FAULTS"
    result["deadlineExceeded"] = True
wire = canonical(result) + b"\n"
if len(wire) > 16384:
    exit_code = 1
    wire = canonical({
        "schema": "pinkha-native56-received-custody-fault-result-v1",
        "status": "FAIL_RECEIVED_CUSTODY_FAULTS",
        "error": "bounded original result exceeded16KiB; no partial PASS",
        "originalResultBytes": len(wire), "runtimeAcceptance": False,
    }) + b"\n"
sys.stdout.write(wire.decode("ascii"))
sys.stdout.flush()
checkpoint()
raise SystemExit(exit_code)
