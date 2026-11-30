"""One bounded received-only check of corrected GNU entry, loader and action custody."""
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
    "str": str, "int": int, "bool": bool, "bytes": bytes, "bytearray": bytearray,
    "len": len, "list": list, "tuple": tuple, "dict": dict, "set": set,
    "range": range, "enumerate": enumerate, "reversed": reversed,
    "getattr": getattr, "any": any, "all": all, "repr": repr,
    "min": min, "max": max, "RuntimeError": RuntimeError,
    "BaseException": BaseException, "BlockingIOError": BlockingIOError,
    "AssertionError": AssertionError,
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
        need(type(node.value) in (str, int, bool, type(None)), "closed inert literal")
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
    need(type(node) is ast.Attribute and type(node.value) is ast.Name and
         node.value.id == "signal" and node.attr in ("SIGALRM", "SIGTERM", "SIGINT"),
         "only three fake signal constants in selected declarations")
    return getattr(fake_signal, node.attr)

def prepare_subject(raw, role, spec):
    exact(raw, spec["source"], role + " complete source")
    tree, raw_lines = bounded_tree(raw, role)
    selected = []
    for wanted in spec["definitions"]:
        matches = [x for x in tree.body if type(x) is ast.FunctionDef and x.name == wanted["name"]]
        need(len(matches) == 1, "unique selected actual module definition")
        selected.append(checked_function(raw_lines, matches[0], wanted, role + "/" + wanted["name"]))
    nested = []
    for node in selected:
        nested.extend(x for x in ast.walk(node) if type(x) is ast.FunctionDef and x is not node)
    need(len(nested) == len(spec["nested"]), "complete actual nested definition inventory")
    for wanted in spec["nested"]:
        matches = [x for x in nested if x.name == wanted["name"]]
        need(len(matches) == 1, "one actual nested definition")
        checked_function(raw_lines, matches[0], wanted, role + "/nested/" + wanted["name"])
    constants = []
    for wanted in spec["constants"]:
        matches = [x for x in tree.body if type(x) is ast.Assign and x.lineno == wanted["startLine"]]
        need(len(matches) == 1 and len(matches[0].targets) == 1,
             "unique selected actual constant declaration")
        node = matches[0]
        span(raw_lines, node, wanted, role + " constant")
        target = node.targets[0]
        if type(target) is ast.Name:
            need(target.id == wanted["name"], "exact single constant name")
            names = (target.id,)
        else:
            need(role == "supervisor" and wanted["name"] == "action-output-caps" and
                 type(target) is ast.Tuple and all(type(x) is ast.Name for x in target.elts),
                 "one actual four-cap declaration")
            names = tuple(x.id for x in target.elts)
            need(names == ("MAX_RAW", "MAX_GZIP", "MAX_ACTION_OUTPUT", "MAX_ALL_ACTION_OUTPUT"),
                 "exact unchanged output cap names")
        constants.append((names, node.value))
    guard = None
    if spec["guard"] is not None:
        wanted = spec["guard"]
        matches = [x for x in tree.body if x.lineno == wanted["startLine"]]
        need(len(matches) == 1 and type(matches[0]) in (ast.Expr, ast.Assert),
             "one original positive handoff guard")
        node = matches[0]
        span(raw_lines, node, wanted, role + " original positive handoff")
        if role == "entry":
            need(type(node) is ast.Expr and type(node.value) is ast.Call and
                 type(node.value.func) is ast.Name and node.value.func.id == "require",
                 "entry original require guard")
        else:
            need(role == "loader" and type(node) is ast.Assert, "loader original assert guard")
        guard = compile(ast.Module(body=[node], type_ignores=[]),
                        "<actual-" + role + "-positive-handoff>", "exec", dont_inherit=True)
    code = compile(ast.Module(body=selected, type_ignores=[]),
                   "<actual-" + role + "-definitions>", "exec", dont_inherit=True)
    return code, constants, guard, {x.name for x in selected}

def actual_namespace(raw, role, spec, kernel, extras=None):
    if role not in SUBJECT_PLANS:
        SUBJECT_PLANS[role] = prepare_subject(raw, role, spec)
    code, constants, guard, defined = SUBJECT_PLANS[role]
    namespace = {"__builtins__": PURE_BUILTINS, "__name__": "received_gnu_" + role,
                 "os": kernel, "signal": kernel.signals}
    for names, node in constants:
        value = inert_value(node, kernel.signals)
        if len(names) == 1:
            namespace[names[0]] = value
        else:
            need(type(value) is tuple and len(value) == len(names), "exact multi-cap tuple")
            namespace.update(zip(names, value))
    if extras is not None:
        need(not set(extras).intersection(namespace), "explicit fresh callback context")
        namespace.update(extras)
    before = set(namespace)
    exec(code, namespace)
    need(set(namespace) == before | defined, "definition-only closed namespace")
    return namespace, guard

def load_bundle(config):
    raw = BUNDLE_TEXT.encode("ascii")
    need(len(raw) <= 327680, "received bundle byte ceiling")
    exact(raw, config["bundle"], "bundle")
    bundle = harness_json(raw)
    need(set(bundle) == {"schema", "sources"} and
         bundle["schema"] == "pinkha-gnu7-entry-action-loader-source-bundle-v1" and
         type(bundle["sources"]) is list and len(bundle["sources"]) == 3,
         "closed three-source bundle")
    result = {}
    for row, role in zip(bundle["sources"], ("entry", "supervisor", "parent")):
        need(set(row) == {"role", "pin", "base64"} and row["role"] == role and
             row["pin"] == config["receivedSourcePins"][role],
             "fixed received source order and pin")
        need(type(row["base64"]) is str and len(row["base64"]) <= 174764,
             "bounded source base64 before decode")
        decoded = base64.b64decode(row["base64"], validate=True)
        need(base64.b64encode(decoded).decode("ascii") == row["base64"],
             "canonical exact source base64")
        exact(decoded, row["pin"], role)
        result[role] = decoded
    need(sum(map(len, result.values())) == config["receivedBytes"] == 167020,
         "complete aggregate received source bytes")
    tree, lines = bounded_tree(result["parent"], "parent-loader-literal-only")
    matches = [x for x in tree.body if type(x) is ast.Assign and len(x.targets) == 1
               and type(x.targets[0]) is ast.Name and x.targets[0].id == "SUPERVISOR_LOADER"]
    need(len(matches) == 1 and type(matches[0].value) is ast.Constant and
         type(matches[0].value.value) is str, "one inert original embedded loader string")
    span(lines, matches[0], config["parentLoaderDeclaration"], "whole original loader declaration")
    result["loader"] = matches[0].value.value.encode("utf-8")
    exact(result["loader"], config["subjects"]["loader"]["source"], "decoded whole loader")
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
    SIG_BLOCK, SIG_SETMASK = 0, 2
    SIGALRM, SIGTERM, SIGINT = 14, 15, 2
    ITIMER_REAL = 0

    def __init__(self, kernel):
        self.kernel = kernel
        self.blocked = frozenset()
        self.blocks = 0
        self.restore_after = None
        self.block_failure = None
        self.restore_triggered = False
        self.block_triggered = False
        self.timer_calls = 0
        self.timer_failure = None
        self.timer_triggered = False

    def pthread_sigmask(self, how, values):
        fake_call("simulated-mask")
        need(how in (self.SIG_BLOCK, self.SIG_SETMASK), "two fake mask operations")
        old = self.blocked
        if how == self.SIG_BLOCK:
            self.blocks += 1
            if self.block_failure == self.blocks and not self.block_triggered:
                self.block_triggered = True
                raise SyntheticFault("injected mask block failure")
            self.blocked = old | frozenset(values)
        else:
            self.blocked = frozenset(values)
            if self.restore_after == self.kernel.last_effect and not self.restore_triggered:
                self.restore_triggered = True
                raise SyntheticFault("injected mask restoration after " + str(self.kernel.last_effect))
        return old

    def setitimer(self, which, value):
        fake_call("simulated-action-timer")
        need(which == self.ITIMER_REAL and type(value) in (int, float) and value > 0,
             "fixed fake action timer")
        self.timer_calls += 1
        if self.timer_failure == self.timer_calls and not self.timer_triggered:
            self.timer_triggered = True
            raise SyntheticFault("injected final timer failure")
        return (0.0, 0.0)

class FakeKernel:
    O_RDONLY, O_PATH, O_DIRECTORY, O_NOFOLLOW, O_CLOEXEC, O_NOATIME = 0, 2097152, 65536, 131072, 524288, 262144
    P_PID, WEXITED, WNOHANG, WNOWAIT = 1, 4, 1, 16777216

    def __init__(self):
        self.signals = FakeSignal(self)
        self.next_fd = 100
        self.live = {900: "borrowed"}
        self.last_effect = ("none", "none")
        self.opens = []
        self.closes = []
        self.open_failure = None
        self.open_triggered = False
        self.close_failures = {}
        self.close_triggered = []
        self.reads = []
        self.writes = []
        self.process = None
        self.foreign_fd = False

    def masked(self):
        need({14, 15, 2} <= set(self.signals.blocked), "actual custody syscall under all three fake masks")

    def open(self, name, flags, dir_fd=None):
        fake_call("simulated-open")
        self.masked()
        need(type(name) is str and type(flags) is int and
             (dir_fd is None or dir_fd in self.live), "explicit live fake parent")
        self.opens.append((name, flags, dir_fd))
        if name == self.open_failure and not self.open_triggered:
            self.open_triggered = True
            raise SyntheticFault("injected open failure")
        fd = self.next_fd
        self.next_fd += 1
        self.live[fd] = name
        self.last_effect = ("open", name)
        return fd

    def close(self, fd):
        fake_call("simulated-close")
        self.masked()
        self.closes.append((fd, self.live.get(fd, "unowned")))
        need(fd != 900 and fd in self.live, "only certain owned fake descriptor may close")
        name = self.live[fd]
        mode = self.close_failures.get(name)
        self.last_effect = ("close", name)
        if mode is not None and name not in self.close_triggered:
            self.close_triggered.append(name)
            if mode == "after":
                del self.live[fd]
            else:
                need(mode == "before", "two injected close uncertainties")
            raise SyntheticFault("injected " + mode + "-release close failure")
        del self.live[fd]

    def get_inheritable(self, fd):
        fake_call("simulated-inheritable")
        need(fd in self.live and fd != 900, "known fake executable")
        return False

    def getpid(self):
        fake_call("simulated-getpid")
        return 42

    def getpgrp(self):
        fake_call("simulated-getpgrp")
        return 42

    def set_blocking(self, fd, value):
        fake_call("simulated-set-blocking")
        need(fd in self.live and value is False, "actual pipe mode request")

    def read(self, fd, size):
        fake_call("simulated-pipe-read")
        need(self.process is not None and 0 < size <= 65536, "bounded fake pipe read")
        stream = self.process.by_fd[fd]
        need(stream.name in ("stdout", "stderr") and not stream.closed, "known open output stream")
        self.reads.append((fd, size))
        data = stream.pending[:size]
        stream.pending = stream.pending[size:]
        return data

    def write(self, fd, data):
        fake_call("simulated-pipe-write")
        need(self.process is not None and fd == self.process.stdin.fd and
             type(data) is bytes and 0 < len(data) <= 4096, "bounded fake stdin")
        self.writes.append(data)
        return len(data)

    def waitid(self, kind, pid, flags):
        fake_call("simulated-waitid")
        need(self.process is not None and kind == self.P_PID and pid == self.process.pid,
             "same owned synthetic child")
        return SimpleNamespace(si_pid=pid)

class FakeClock:
    def __init__(self):
        self.value = 100.0

    def monotonic(self):
        fake_call("simulated-monotonic")
        self.value += 0.001
        return self.value

    def sleep(self, seconds):
        raise RuntimeError("unexpected simulated child wait; normal fixture is immediately waitable")

class FakeStream:
    def __init__(self, kernel, name, fd, pending=b""):
        self.kernel, self.name, self.fd, self.pending = kernel, name, fd, pending
        self.closed = False
        self.close_calls = 0
        self.fail_close = False
        self.close_triggered = False
        kernel.live[fd] = "pipe/" + name

    def fileno(self):
        fake_call("simulated-stream-fileno")
        need(not self.closed, "open synthetic pipe")
        return self.fd

    def close(self):
        fake_call("simulated-stream-close")
        self.close_calls += 1
        if self.fail_close and not self.close_triggered:
            self.close_triggered = True
            raise SyntheticFault("injected " + self.name + " cleanup failure")
        if not self.closed:
            need(self.fd in self.kernel.live, "known synthetic pipe before close")
            del self.kernel.live[self.fd]
            self.closed = True

class FakeProcess:
    def __init__(self, kernel):
        self.pid = 77
        self.stdin = FakeStream(kernel, "stdin", 201)
        self.stdout = FakeStream(kernel, "stdout", 202, b"out\n")
        self.stderr = FakeStream(kernel, "stderr", 203, b"err\n")
        self.by_fd = {x.fd: x for x in (self.stdin, self.stdout, self.stderr)}
        self.normal_waits = 0
        self.reaped = False

    def wait(self, timeout):
        fake_call("simulated-process-wait")
        need(timeout > 0 and not self.reaped, "one normal bounded fake reap")
        self.normal_waits += 1
        self.reaped = True
        return 0

class FakeSelector:
    def __init__(self, fixture):
        self.fixture = fixture
        self.entries = {}
        self.closed = False
        self.close_calls = 0
        self.close_triggered = False

    def register(self, stream, events, name):
        fake_call("simulated-selector-register")
        need(stream.fd not in self.entries and name in ("stdin", "stdout", "stderr"),
             "one synthetic registration")
        self.entries[stream.fd] = SimpleNamespace(fileobj=stream, data=name)

    def unregister(self, stream):
        fake_call("simulated-selector-unregister")
        need(stream.fd in self.entries, "existing fake registration")
        del self.entries[stream.fd]

    def get_map(self):
        fake_call("simulated-selector-map")
        return dict(self.entries)

    def select(self, seconds):
        fake_call("simulated-selector-select")
        need(0 <= seconds <= 0.05, "original bounded select interval")
        return [(key, 1) for key in list(self.entries.values())]

    def close(self):
        fake_call("simulated-selector-close")
        self.close_calls += 1
        if self.fixture.selector_failure and not self.close_triggered:
            self.close_triggered = True
            raise SyntheticFault("injected selector cleanup failure")
        self.closed = True
        self.entries.clear()

class ActionFixture:
    def __init__(self, kernel):
        self.kernel = kernel
        self.clock = FakeClock()
        self.namespace = None
        self.selector = None
        self.launch_calls = 0
        self.launch_failure = False
        self.launch_triggered = False
        self.operation_failure = False
        self.operation_triggered = False
        self.selector_failure = False
        self.direct_failure = False
        self.direct_triggered = False
        self.direct_calls = 0
        self.preload_calls = 0
        self.temporary_calls = 0
        self.cwd_calls = 0
        self.fail_pipe_names = ()

    def open_executable(self, executable):
        need(executable["path"] == "/synthetic/compiler", "fixed synthetic executable")
        return self.kernel.open("compiler", self.kernel.O_RDONLY | self.kernel.O_CLOEXEC)

    def audit_preload_control(self):
        fake_call("simulated-preload-audit")
        self.preload_calls += 1

    def popen(self, argv, **kwargs):
        fake_call("simulated-Popen-no-child")
        need({15, 2} <= set(self.kernel.signals.blocked), "original launch signal mask")
        self.launch_calls += 1
        need(set(kwargs) == {"executable", "stdin", "stdout", "stderr", "cwd", "env",
                             "close_fds", "pass_fds", "preexec_fn", "start_new_session"} and
             callable(kwargs["preexec_fn"]) and argv == ["/synthetic/compiler", "-E", "-"] and
             kwargs["stdin"] == kwargs["stdout"] == kwargs["stderr"] == -1 and
             kwargs["cwd"] == "/synthetic/cwd" and kwargs["env"] == {"LC_ALL": "C"} and
             kwargs["close_fds"] is True and kwargs["start_new_session"] is False and
             len(kwargs["pass_fds"]) == 1 and
             kwargs["executable"] == "/proc/self/fd/" + str(kwargs["pass_fds"][0]),
             "original exact Popen callback interface")
        if self.launch_failure:
            self.launch_triggered = True
            raise SyntheticFault("injected Popen failure without a returned handle")
        self.kernel.process = FakeProcess(self.kernel)
        for name in self.fail_pipe_names:
            getattr(self.kernel.process, name).fail_close = True
        self.kernel.last_effect = ("popen", "child")
        return self.kernel.process

    def selector_factory(self):
        fake_call("simulated-selector-create")
        need(self.selector is None, "one synthetic selector")
        self.selector = FakeSelector(self)
        return self.selector

    def check_time(self):
        fake_call("simulated-source-checkpoint")

    def resource_check(self):
        fake_call("simulated-source-resource-check")
        if self.operation_failure and not self.operation_triggered:
            self.operation_triggered = True
            raise SyntheticFault("injected action operation failure")

    def enter_cwd(self, cwd, inputs):
        fake_call("simulated-cwd-admission")
        need(cwd == "/synthetic/cwd" and inputs is self, "same fake input owner")
        self.cwd_calls += 1

    def temporary_empty(self):
        fake_call("simulated-empty-temporary")
        self.temporary_calls += 1

    def self_fds(self):
        fake_call("simulated-descriptor-census")
        owned = [fd for fd, name in self.kernel.live.items() if name == "compiler"]
        return [0, 1, 2, *owned]

    def identity(self, pid):
        fake_call("simulated-child-identity")
        need(self.kernel.process is not None and pid == self.kernel.process.pid,
             "one synthetic direct child")
        return {"pid": 77, "ppid": 42, "pgid": 42, "sid": 42, "startTicks": 99}

    def cleanup_direct(self, process, row, identity):
        fake_call("simulated-direct-child-cleanup")
        self.direct_calls += 1
        need(process is self.kernel.process and not row["directReaped"],
             "only the retained unreaped synthetic handle")
        if self.direct_failure:
            self.direct_triggered = True
            raise SyntheticFault("injected direct-child cleanup failure")
        process.reaped = True
        row["directReaped"] = True
        row["forcedCleanup"] = True
        row["exitCode"] = -15

    def child_limits(self, fd):
        raise RuntimeError("fake Popen must never execute an actual preexec callback")

    def extras(self):
        return {
            "hashlib": hashlib, "base64": base64, "time": self.clock,
            "subprocess": SimpleNamespace(Popen=self.popen, PIPE=-1),
            "selectors": SimpleNamespace(DefaultSelector=self.selector_factory, EVENT_READ=1, EVENT_WRITE=2),
            "check_time": self.check_time, "enter_cwd": self.enter_cwd,
            "temporary_empty": self.temporary_empty, "self_fds": self.self_fds,
            "cleanup_identity": self.identity, "resource_check": self.resource_check,
            "cleanup_direct": self.cleanup_direct, "child_limits": self.child_limits,
            "DEADLINE": 110.0, "_final_deadline": 115.0, "_environment": {"LC_ALL": "C"},
            "_attempts": [], "_known_children": [], "_total_original_output": 0,
            "_retained_output_bytes": 0, "_live_child": None, "_child_launch_errors": 0,
        }

def raised(call, message):
    try:
        call()
    except (RuntimeError, AssertionError) as error:
        need(message in str(error), "exact focused refusal was reached")
        return error
    raise RuntimeError("focused refusal did not occur: " + message)


SLOT_CASES = [
    "normal-two-slot-transfer",
    "predecessor-close-before-release",
    "predecessor-close-after-release",
    "leaf-close-failure-independent-ancestor",
    "acquire-mask-restore-failure",
    "close-mask-restore-failure",
    "open-failure",
    "cleanup-mask-block-failure",
]
ACTION_CASES = [
    "normal-success",
    "executable-acquisition-failure",
    "acquisition-mask-restore-failure",
    "close-before-release",
    "close-after-release",
    "close-mask-restore-failure",
    "launch-mask-restore-failure",
    "launch-failure",
    "final-timer-failure-with-operation-error",
    "selector-failure-with-operation-error",
    "pipe-failure-with-operation-error",
    "direct-cleanup-failure",
    "final-cleanup-refuses-success",
    "combined-independent-cleanup-failures",
]

def slot_case(raw, role, spec, name):
    before_calls = FAKE_CALLS
    kernel = FakeKernel()
    namespace, guard = actual_namespace(raw, role, spec, kernel)
    acquire = namespace[role + "_acquire"]
    cleanup = namespace[role + "_cleanup"]
    custody = namespace[role.upper() + "_CUSTODY"]
    need(custody == {"failed": False, "records": [[None, False, None], [None, False, None]]},
         "fresh actual inert custody state for each case")
    parent = acquire("parent", kernel.O_PATH | kernel.O_DIRECTORY, parent=900)
    leaf = None
    if name == "open-failure":
        kernel.open_failure = "leaf"
        raised(lambda: acquire("leaf", kernel.O_RDONLY, parent=parent), "injected open failure")
        need(kernel.open_triggered and len(kernel.opens) == 2 and custody["failed"],
             "actual failed acquisition reached before any fake leaf")
        cleanup()
        need(kernel.closes == [(parent, "parent")], "certain parent cleaned after open failure")
    elif name == "acquire-mask-restore-failure":
        kernel.signals.restore_after = ("open", "leaf")
        raised(lambda: acquire("leaf", kernel.O_RDONLY, parent=parent), "injected mask restoration")
        owned = [r[0] for r in custody["records"] if r[0] is not None]
        need(kernel.signals.restore_triggered and len(owned) == 2 and custody["failed"],
             "returned descriptor stays registered when restoration raises")
        cleanup()
        need(len(kernel.closes) == 2 and len(set(fd for fd, unused in kernel.closes)) == 2,
             "both certain acquisitions closed once")
    else:
        leaf = acquire("leaf", kernel.O_RDONLY, parent=parent)
        if name == "normal-two-slot-transfer":
            cleanup(keep=leaf)
            need(kernel.closes == [(parent, "parent")] and leaf in kernel.live,
                 "ancestor closed before new descriptor remains in caller custody")
            source = acquire("source", kernel.O_RDONLY, parent=leaf)
            need(source != leaf and len([r for r in custody["records"] if r[0] is not None]) == 2,
                 "closed slot safely reused for final source")
            cleanup()
            need(len(kernel.closes) == 3 and len(set(fd for fd, unused in kernel.closes)) == 3,
                 "all actual successful acquisitions closed once")
        elif name in ("predecessor-close-before-release", "predecessor-close-after-release"):
            mode = "before" if name == "predecessor-close-before-release" else "after"
            kernel.close_failures["parent"] = mode
            error = raised(lambda: cleanup(keep=leaf), "descriptor cleanup failed")
            need(getattr(error, "gnu_" + role + "_custody", None) is custody and
                 kernel.close_triggered == ["parent"], "actual uncertain ancestor record exposed")
            record = next(r for r in custody["records"] if r[0] == parent)
            need(record[1] and record[2] is not None and
                 (parent in kernel.live) == (mode == "before"),
                 "before/after-release uncertainty remains distinct from observed fake closure")
            raised(cleanup, "descriptor cleanup failed")
            raised(cleanup, "descriptor cleanup failed")
            need(kernel.closes.count((parent, "parent")) == 1 and
                 kernel.closes.count((leaf, "leaf")) == 1 and len(kernel.closes) == 2,
                 "immediate and repeated finally cannot retry uncertain number; leaf closes")
        elif name == "leaf-close-failure-independent-ancestor":
            kernel.close_failures["leaf"] = "before"
            raised(cleanup, "descriptor cleanup failed")
            raised(cleanup, "descriptor cleanup failed")
            need(kernel.close_triggered == ["leaf"] and
                 kernel.closes == [(leaf, "leaf"), (parent, "parent")] and
                 leaf in kernel.live and parent not in kernel.live,
                 "failing leaf never suppresses independent ancestor cleanup or gets retried")
        elif name == "close-mask-restore-failure":
            kernel.signals.restore_after = ("close", "parent")
            raised(lambda: cleanup(keep=leaf), "descriptor cleanup failed")
            need(kernel.signals.restore_triggered and parent not in kernel.live and
                 all(r[0] != parent for r in custody["records"]), "positive close remains published")
            cleanup()
            need(kernel.closes == [(parent, "parent"), (leaf, "leaf")],
                 "restoration error does not repeat a completed close")
        elif name == "cleanup-mask-block-failure":
            kernel.signals.block_failure = kernel.signals.blocks + 1
            raised(cleanup, "descriptor cleanup failed")
            need(kernel.signals.block_triggered and kernel.closes == [(parent, "parent")] and
                 leaf in kernel.live, "failed mask before syscall leaves certain leaf owned")
            cleanup()
            need(kernel.closes == [(parent, "parent"), (leaf, "leaf")],
                 "later finally may close a still-certain unattempted leaf once")
        else:
            raise RuntimeError("unknown focused slot case")
    need(kernel.live.get(900) == "borrowed" and all(fd != 900 for fd, unused in kernel.closes),
         "borrowed descriptor excluded from all closes")
    if name == "normal-two-slot-transfer":
        need(not custody["failed"] and all(r[0] is None for r in custody["records"]) and
             kernel.live == {900: "borrowed"}, "actual positive complete closure state")
        exec(guard, namespace)
        guard_refused = False
    else:
        need(custody["failed"], "failure state remains sticky after cleanup")
        open_count = len(kernel.opens)
        raised(lambda: acquire("forbidden-after-failure", kernel.O_RDONLY, parent=900),
               "no acquisition after")
        need(len(kernel.opens) == open_count, "sticky failure rejects before a syscall")
        error = raised(lambda: exec(guard, namespace), "")
        need((role == "loader" and type(error) is AssertionError) or
             (role == "entry" and type(error) is RuntimeError),
             "the exact original handoff guard rejects the failed state")
        guard_refused = True
    return {
        "name": role + "/" + name, "status": "PASS",
        "actualDefinitions": [role + "_acquire", role + "_cleanup"],
        "simulatedOperations": FAKE_CALLS - before_calls,
        "closeSyscalls": len(kernel.closes),
        "uncertainRecords": sum(r[0] is not None and r[1] for r in custody["records"]),
        "knownLiveOwnedFakeDescriptors": len(kernel.live) - 1,
        "actualHandoffGuardRefused": guard_refused, "borrowedDescriptorUntouched": True,
    }

def action_case(raw, spec, name):
    before_calls = FAKE_CALLS
    kernel = FakeKernel()
    fixture = ActionFixture(kernel)
    if name == "executable-acquisition-failure":
        kernel.open_failure = "compiler"
    elif name == "acquisition-mask-restore-failure":
        kernel.signals.restore_after = ("open", "compiler")
    elif name == "close-before-release":
        kernel.close_failures["compiler"] = "before"
    elif name == "close-after-release":
        kernel.close_failures["compiler"] = "after"
    elif name == "close-mask-restore-failure":
        kernel.signals.restore_after = ("close", "compiler")
    elif name == "launch-mask-restore-failure":
        kernel.signals.restore_after = ("popen", "child")
    elif name == "launch-failure":
        fixture.launch_failure = True
    elif name == "final-cleanup-refuses-success":
        fixture.selector_failure = True
    elif name == "normal-success":
        pass
    elif name in ("final-timer-failure-with-operation-error",
                  "selector-failure-with-operation-error",
                  "pipe-failure-with-operation-error",
                  "direct-cleanup-failure",
                  "combined-independent-cleanup-failures"):
        fixture.operation_failure = True
        if name in ("final-timer-failure-with-operation-error",
                    "combined-independent-cleanup-failures"):
            kernel.signals.timer_failure = 2
        if name in ("selector-failure-with-operation-error",
                    "combined-independent-cleanup-failures"):
            fixture.selector_failure = True
        if name in ("pipe-failure-with-operation-error",
                    "combined-independent-cleanup-failures"):
            fixture.fail_pipe_names = ("stdin", "stdout")
        if name in ("direct-cleanup-failure", "combined-independent-cleanup-failures"):
            fixture.direct_failure = True
    else:
        raise RuntimeError("unknown focused action case")
    namespace, unused_guard = actual_namespace(raw, "supervisor", spec, kernel, fixture.extras())
    fixture.namespace = namespace
    stdin = b"x\n"
    action = {"argv": ["/synthetic/compiler", "-E", "-"], "cwd": "/synthetic/cwd",
              "stdinUTF8": stdin.decode("ascii"),
              "stdin": {"bytes": len(stdin), "sha256": hashlib.sha256(stdin).hexdigest()},
              "label": "received-only-action", "kind": "received-only-fake"}
    executable = {"path": "/synthetic/compiler", "bytes": 1, "sha256": "0" * 64,
                  "metadata11": ["0"] * 11}
    returned = None
    error = None
    try:
        returned = namespace["run_action"](action, executable, fixture)
    except (RuntimeError, AssertionError) as caught:
        error = caught
    need(len(namespace["_attempts"]) == 1, "one actual action invocation and original row")
    row = namespace["_attempts"][0]
    need(row["sequence"] == 0 and row["argv"] == action["argv"] and row["stdin"] == action["stdin"],
         "actual original row shape remains bound to supplied fake vector")
    need(kernel.live.get(900) == "borrowed" and all(fd != 900 for fd, unused in kernel.closes),
         "no borrowed descriptor closed")
    need(len(kernel.closes) == (0 if name == "executable-acquisition-failure" else 1),
         "at most one executable close syscall even after an immediate finally")
    need(row["stdout"] is not None and row["stderr"] is not None and
         type(row["elapsedSeconds"]) is float, "failure still retains bounded original-output fields")
    if name == "normal-success":
        need(error is None and returned is not None and returned[:2] == (b"out\n", b"err\n") and
             returned[2] is row and row["normalDirectCompletion"] and row["directReaped"] and
             row["exitCode"] == 0 and not row["cleanupErrors"] and not row["forcedCleanup"] and
             row["pipeEOF"] == {"stdout": True, "stderr": True} and
             row["stdinWrittenBytes"] == len(stdin) and b"".join(kernel.writes) == stdin and
             fixture.preload_calls == 2 and fixture.direct_calls == 0 and
             namespace["_live_child"] is None and kernel.live == {900: "borrowed"},
             "whole actual successful action path with only fake I/O")
    else:
        need(error is not None and returned is None, "changed error path never returns accepted action")
        if name == "executable-acquisition-failure":
            need(kernel.open_triggered and fixture.launch_calls == 0, "actual resolver failure reached")
        elif name == "acquisition-mask-restore-failure":
            need(kernel.signals.restore_triggered and fixture.launch_calls == 0 and
                 kernel.live == {900: "borrowed"}, "failed return restoration retains then closes executable")
        elif name in ("close-before-release", "close-after-release"):
            custody = getattr(error, "gnu_action_executable_custody", None)
            need(type(custody) is list and len(custody) == 3 and custody[0] == 100 and
                 custody[1] is True and custody[2] is not None and
                 kernel.close_triggered == ["compiler"] and
                 (100 in kernel.live) == (name == "close-before-release") and
                 len(row["cleanupErrors"]) == 1 and fixture.direct_calls == 1,
                 "uncertain executable is retained, final retry refused, independent child cleanup reached")
        elif name == "close-mask-restore-failure":
            custody = getattr(error, "gnu_action_executable_custody", None)
            need(kernel.signals.restore_triggered and type(custody) is list and
                 custody[0] is None and custody[1] is False and fixture.direct_calls == 1,
                 "completed close retained despite restoration failure")
        elif name == "launch-mask-restore-failure":
            need(kernel.signals.restore_triggered and row["launchReturnedHandle"] and
                 fixture.direct_calls == 1 and row["processIdentity"] is None,
                 "returned process handle survives launch-mask restoration error")
        elif name == "launch-failure":
            need(fixture.launch_triggered and namespace["_child_launch_errors"] == 1 and
                 row["launchEffectUncertain"] and kernel.process is None and fixture.direct_calls == 0,
                 "uncertain launch is preserved without an invented child handle")
        elif name == "final-cleanup-refuses-success":
            need(fixture.selector is not None and fixture.selector.close_triggered and
                 row["normalDirectCompletion"] and row["directReaped"] and
                 row["exitCode"] == 0 and len(row["cleanupErrors"]) == 1 and
                 "complete normally reaped action only" in str(error) and fixture.direct_calls == 0,
                 "cleanup error cannot turn normal output into successful action acceptance")
        else:
            need(fixture.operation_triggered and type(error) is SyntheticFault and
                 str(error) == "injected action operation failure",
                 "original operation failure preserved through independent cleanup failures")
            need(fixture.selector is not None and fixture.selector.close_calls == 1 and
                 fixture.direct_calls == 1, "selector and direct-child cleanup were both attempted")
            if kernel.signals.timer_failure:
                need(kernel.signals.timer_triggered, "actual final timer failure reached")
            if fixture.selector_failure:
                need(fixture.selector.close_triggered, "actual selector cleanup failure reached")
            if fixture.fail_pipe_names:
                need(all(getattr(kernel.process, n).close_triggered for n in fixture.fail_pipe_names) and
                     kernel.process.stderr.closed, "both failing pipes and remaining independent pipe attempted")
            if fixture.direct_failure:
                need(fixture.direct_triggered and not row["directReaped"] and
                     namespace["_live_child"] is kernel.process,
                     "failed direct cleanup retains live handle and never claims reap")
            wanted_errors = (int(bool(kernel.signals.timer_failure)) +
                             int(fixture.selector_failure) + len(fixture.fail_pipe_names) +
                             int(fixture.direct_failure))
            need(len(row["cleanupErrors"]) == wanted_errors, "every independent cleanup error retained")
        if kernel.process is not None:
            need(all(x.close_calls >= 1 for x in kernel.process.by_fd.values()),
                 "all three retained streams received independent cleanup")
            if not fixture.direct_failure:
                need(row["directReaped"] and namespace["_live_child"] is None,
                     "positive synthetic direct reap clears only its retained handle")
    need(kernel.signals.timer_calls == 2, "original action and final timer paths both reached")
    return {
        "name": "action/" + name, "status": "PASS", "actualDefinition": "run_action",
        "simulatedOperations": FAKE_CALLS - before_calls,
        "executableCloseSyscalls": len(kernel.closes),
        "cleanupErrorsRetained": len(row["cleanupErrors"]),
        "directCleanupCalls": fixture.direct_calls,
        "syntheticDirectReaped": row["directReaped"],
        "acceptedReturn": returned is not None,
        "borrowedDescriptorUntouched": True,
    }


def perform():
    global ACTIVE
    need(sys.platform == "linux" and sys.flags.optimize == 0,
         "Linux resource units and enabled exact assert handoff guards")
    apply_limits()
    install_deadline()
    raw = CONFIG_TEXT.encode("ascii")
    need(len(raw) <= 32768, "closed configuration byte ceiling")
    exact(raw, harness_json(CONFIG_PIN_TEXT), "configuration")
    config = harness_json(raw)
    need(set(config) == {
        "schema", "bundle", "sourceOrder", "receivedSourcePins", "subjects",
        "parentLoaderDeclaration", "slotCaseNames", "actionCaseNames", "expectedCaseNames",
        "receivedRecords", "receivedBytes", "decodedLoaderBytes", "selectedDefinitionRoots",
        "nestedActualHelpers", "constantDeclarations", "positiveHandoffGuards",
        "embeddedLiteralDeclarations", "maxBundleBytes", "maxConfigBytes",
        "maxSourceBytes", "maxAggregateSourceBytes", "maxASTNodes", "maxFakeCalls",
        "wallSeconds", "outerSeconds", "maxOutputBytes"
    }, "closed received-only configuration")
    need(config["schema"] == "pinkha-gnu7-entry-action-loader-fault-config-v1" and
         config["sourceOrder"] == ["entry", "supervisor", "parent"] and
         set(config["receivedSourcePins"]) == set(config["sourceOrder"]) and
         set(config["subjects"]) == {"entry", "supervisor", "loader"} and
         (config["maxBundleBytes"], config["maxConfigBytes"], config["maxSourceBytes"],
          config["maxAggregateSourceBytes"], config["maxASTNodes"], config["maxFakeCalls"],
          config["wallSeconds"], config["outerSeconds"], config["maxOutputBytes"]) ==
         (327680, 32768, 131072, 196608, 100000, 4096, 15, 25, 16384),
         "fixed received-byte and inherited worker bounds")
    for role in ("entry", "supervisor", "loader"):
        spec = config["subjects"][role]
        need(set(spec) == {"source", "definitions", "nested", "constants", "guard"},
             "closed actual subject plan")
    need(config["slotCaseNames"] == SLOT_CASES and config["actionCaseNames"] == ACTION_CASES
         and len(SLOT_CASES) == 8 and len(ACTION_CASES) == 14 and
         config["expectedCaseNames"] ==
             ["entry/" + x for x in SLOT_CASES] + ["loader/" + x for x in SLOT_CASES] +
             ["action/" + x for x in ACTION_CASES],
         "exact thirty focused new cases")
    need((config["receivedRecords"], config["receivedBytes"], config["decodedLoaderBytes"],
          config["selectedDefinitionRoots"], config["nestedActualHelpers"],
          config["constantDeclarations"], config["positiveHandoffGuards"],
          config["embeddedLiteralDeclarations"]) ==
         (3, 167020, 3707, 9, 3, 6, 2, 1) and
         sum(len(x["definitions"]) for x in config["subjects"].values()) == 9 and
         sum(len(x["nested"]) for x in config["subjects"].values()) == 3 and
         sum(len(x["constants"]) for x in config["subjects"].values()) == 6 and
         sum(x["guard"] is not None for x in config["subjects"].values()) == 2,
         "exact complete extraction inventory")
    ACTIVE = "whole received sources and inert embedded loader"
    sources = load_bundle(config)
    need(len(sources["loader"]) == 3707 and sum(map(len, sources.values())) <= 196608,
         "derived loader also charged to fixed source allowance")
    for role in ("entry", "loader"):
        for name in SLOT_CASES:
            ACTIVE = role + "/" + name
            ROWS.append(slot_case(sources[role], role, config["subjects"][role], name))
    for name in ACTION_CASES:
        ACTIVE = "action/" + name
        ROWS.append(action_case(sources["supervisor"], config["subjects"]["supervisor"], name))
    need(len(ROWS) == 30 and [x["name"] for x in ROWS] == config["expectedCaseNames"] and
         all(x["status"] == "PASS" for x in ROWS) and
         set(SUBJECT_PLANS) == {"entry", "loader", "supervisor"},
         "all exact new actual-method cases completed")
    checkpoint()
    ACTIVE = "complete"
    return {
        "schema": "pinkha-gnu7-entry-action-loader-fault-result-v1",
        "status": "PASS_RECEIVED_ENTRY_ACTION_LOADER_FAULTS_NOT_GNU_ACCEPTANCE",
        "configuration": harness_json(CONFIG_PIN_TEXT), "bundle": config["bundle"],
        "receivedSources": [{"role": role, "pin": config["receivedSourcePins"][role]}
                            for role in config["sourceOrder"]],
        "decodedLoader": config["subjects"]["loader"]["source"],
        "receivedRecords": 3, "receivedBytes": 167020, "decodedLoaderBytes": 3707,
        "actualDefinitionRoots": 9, "nestedActualHelpers": 3,
        "actualConstantDeclarations": 6, "actualPositiveHandoffGuards": 2,
        "originalEmbeddedLiteralDeclarations": 1,
        "syntheticCases": 30, "cases": ROWS,
        "syntaxNodesVisited": AST_NODES, "simulatedOperationCount": FAKE_CALLS,
        "scope": {
            "completeReceivedSourcesPinned": True, "originalModuleTopLevelExecuted": False,
            "actualSelectedDefinitionsExecuted": True, "actualHandoffGuardStatementsExecuted": True,
            "freshFunctionAndMutableCustodyObjectsPerCase": True,
            "wholeActualRunActionExecuted": True, "PopenIsInertFakeOnly": True,
            "actualPreexecCallbackExecuted": False, "noNumericUncertainCloseRetry": True,
            "failedCleanupDoesNotClaimPositiveClosure": True,
            "kernelBehaviorProven": False, "currentHostInputQualification": False,
            "original26Or64Or19Or8Replayed": False,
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
        "schema": "pinkha-gnu7-entry-action-loader-fault-result-v1",
        "status": "FAIL_RECEIVED_ENTRY_ACTION_LOADER_FAULTS",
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
    result["status"] = "FAIL_RECEIVED_ENTRY_ACTION_LOADER_FAULTS"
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
    result["status"] = "FAIL_RECEIVED_ENTRY_ACTION_LOADER_FAULTS"
    result["deadlineExceeded"] = True
wire = canonical(result) + b"\n"
if len(wire) > 16384:
    exit_code = 1
    wire = canonical({
        "schema": "pinkha-gnu7-entry-action-loader-fault-result-v1",
        "status": "FAIL_RECEIVED_ENTRY_ACTION_LOADER_FAULTS",
        "error": "bounded original result exceeded16KiB; no partial PASS",
        "originalResultBytes": len(wire), "runtimeAcceptance": False,
    }) + b"\n"
sys.stdout.write(wire.decode("ascii"))
sys.stdout.flush()
checkpoint()
raise SystemExit(exit_code)
