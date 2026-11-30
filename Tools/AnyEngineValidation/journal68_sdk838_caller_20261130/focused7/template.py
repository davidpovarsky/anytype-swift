"""Seven received-only Journal caller custody contexts; no physical I/O or runtime."""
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
    "str": str, "int": int, "bool": bool, "len": len, "tuple": tuple,
    "all": all, "reversed": reversed, "repr": repr,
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
    if type(node) is ast.ListComp:
        need(len(node.generators) == 1, "one original fixed record comprehension")
        gen = node.generators[0]
        need(type(gen.target) is ast.Name and gen.target.id == "_" and
             type(gen.iter) is ast.Call and type(gen.iter.func) is ast.Name and
             gen.iter.func.id == "range" and len(gen.iter.args) == 1 and
             type(gen.iter.args[0]) is ast.Constant and gen.iter.args[0].value == 64 and
             not gen.iter.keywords and not gen.ifs and gen.is_async == 0 and
             type(node.elt) is ast.List and
             [inert_value(x, fake_signal) for x in node.elt.elts] == [None, False, None],
             "only actual sixty-four independent empty custody records")
        return [[None, False, None] for unused in range(64)]
    need(type(node) is ast.Attribute and type(node.value) is ast.Name and
         node.value.id == "signal" and node.attr in ("SIGALRM", "SIGTERM", "SIGINT"),
         "only three fake signal constants in selected declarations")
    return getattr(fake_signal, node.attr)

def prepare_subject(raw, role, spec):
    exact(raw, spec["source"], role + " complete source")
    tree, lines = bounded_tree(raw, role)
    selected = []
    for wanted in spec["definitions"]:
        matches = [x for x in tree.body if type(x) is ast.FunctionDef and x.name == wanted["name"]]
        need(len(matches) == 1, "unique actual selected definition")
        selected.append(checked_function(lines, matches[0], wanted, role + "/" + wanted["name"]))
    need(not any(type(x) is ast.FunctionDef and x is not node
                 for node in selected for x in ast.walk(node)),
         "no undeclared nested selected definition")
    contexts = {}
    for wanted in spec["contexts"]:
        matches = [x for x in tree.body if type(x) is ast.FunctionDef and x.name == wanted["name"]]
        need(len(matches) == 1, "unique complete original caller context")
        contexts[wanted["name"]] = checked_function(
            lines, matches[0], wanted, role + "/context/" + wanted["name"])
    constants = []
    for wanted in spec["constants"]:
        matches = [x for x in tree.body if type(x) is ast.Assign and x.lineno == wanted["startLine"]]
        need(len(matches) == 1 and len(matches[0].targets) == 1 and
             type(matches[0].targets[0]) is ast.Name and
             matches[0].targets[0].id == wanted["name"], "one exact inert custody declaration")
        node = matches[0]
        span(lines, node, wanted, role + "/" + wanted["name"])
        constants.append((wanted["name"], node.value))
    guards = {}
    for wanted in spec["guards"]:
        context = wanted["contextFunction"]
        candidates = tree.body if context is None else list(ast.walk(contexts[context]))
        matches = [x for x in candidates if getattr(x, "lineno", None) == wanted["startLine"]
                   and type(x) is ast.Expr]
        need(len(matches) == 1, "unique original positive caller guard")
        node = matches[0]
        span(lines, node, wanted, role + "/" + wanted["name"])
        need(type(node.value) is ast.Call and type(node.value.func) is ast.Name and
             node.value.func.id == ("need" if role == "parent" else "require"),
             "actual positive custody call")
        guards[wanted["name"]] = compile(ast.Module(body=[node], type_ignores=[]),
            "<actual-journal-" + wanted["name"] + ">", "exec", dont_inherit=True)
    writer = None
    wanted = spec["writerFinally"]
    if wanted is not None:
        need(role == "parent" and wanted["contextFunction"] == "write_new",
             "only actual writer finally context")
        fn = contexts["write_new"]
        tries = [x for x in fn.body if type(x) is ast.Try and x.finalbody]
        need(len(tries) == 1 and len(tries[0].finalbody) == 1,
             "one actual writer finally statement")
        node = tries[0].finalbody[0]
        span(lines, node, wanted, "actual independent writer finally")
        need(type(node) is ast.Expr and type(node.value) is ast.Call and
             type(node.value.func) is ast.Name and node.value.func.id == "owned_cleanup" and
             len(node.value.args) == 1 and type(node.value.args[0]) is ast.Tuple and
             len(node.value.args[0].elts) == 2 and
             all(type(x) is ast.Name for x in node.value.args[0].elts) and
             [x.id for x in node.value.args[0].elts] == ["fd", "parent"] and
             not node.value.keywords, "unmodified exact two-descriptor finally call")
        writer = compile(ast.Module(body=[node], type_ignores=[]),
            "<actual-journal-writer-finally>", "exec", dont_inherit=True)
    code = compile(ast.Module(body=selected, type_ignores=[]),
                   "<actual-journal-" + role + "-definitions>", "exec", dont_inherit=True)
    return code, constants, guards, writer, {x.name for x in selected}

def actual_namespace(raw, role, spec, kernel):
    if role not in SUBJECT_PLANS:
        SUBJECT_PLANS[role] = prepare_subject(raw, role, spec)
    code, constants, guards, writer, defined = SUBJECT_PLANS[role]
    namespace = {"__builtins__": PURE_BUILTINS, "__name__": "received_journal_" + role,
                 "os": kernel, "signal": kernel.signals}
    if role == "parent":
        namespace.update({"Path": PurePosixPath, "PurePosixPath": PurePosixPath,
                          "B": SimpleNamespace(self_fds=kernel.self_fds)})
    for name, node in constants:
        namespace[name] = inert_value(node, kernel.signals)
    before = set(namespace)
    exec(code, namespace)
    need(set(namespace) == before | defined, "definition-only closed namespace")
    return namespace, guards, writer

def load_bundle(config):
    raw = BUNDLE_TEXT.encode("ascii")
    need(len(raw) <= 131072, "received bundle byte ceiling")
    exact(raw, config["bundle"], "bundle")
    bundle = harness_json(raw)
    need(set(bundle) == {"schema", "sources"} and
         bundle["schema"] == "pinkha-journal838-caller-custody-source-bundle-v1" and
         type(bundle["sources"]) is list and len(bundle["sources"]) == 2,
         "closed two-source bundle")
    result = {}
    for row, role in zip(bundle["sources"], ("parent", "entry")):
        need(set(row) == {"role", "pin", "base64"} and row["role"] == role and
             row["pin"] == config["receivedSourcePins"][role], "fixed received source order and pin")
        need(type(row["base64"]) is str and len(row["base64"]) <= 174764,
             "bounded source base64 before decode")
        decoded = base64.b64decode(row["base64"], validate=True)
        need(base64.b64encode(decoded).decode("ascii") == row["base64"],
             "canonical exact source base64")
        exact(decoded, row["pin"], role)
        result[role] = decoded
    need(sum(map(len, result.values())) == config["receivedBytes"] == 87898,
         "complete aggregate received source bytes")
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

    def __init__(self, kernel):
        self.kernel = kernel
        self.blocked = frozenset()
        self.restore_after = None
        self.restore_triggered = False

    def pthread_sigmask(self, how, values):
        fake_call("simulated-mask")
        need(how in (self.SIG_BLOCK, self.SIG_SETMASK), "two fake mask operations")
        old = self.blocked
        if how == self.SIG_BLOCK:
            self.blocked = old | frozenset(values)
        else:
            self.blocked = frozenset(values)
            if self.restore_after == self.kernel.last_effect and not self.restore_triggered:
                self.restore_triggered = True
                raise SyntheticFault("injected restoration replacing open ENOENT")
        return old

class FakeKernel:
    O_RDONLY, O_PATH, O_DIRECTORY, O_NOFOLLOW, O_CLOEXEC, O_NOATIME = 0, 2097152, 65536, 131072, 524288, 262144

    def __init__(self):
        self.signals = FakeSignal(self)
        self.next_fd = 100
        self.live = {}
        self.flags = {}
        self.last_effect = ("none", "none")
        self.opens = []
        self.returned = []
        self.closes = []
        self.setters = []
        self.missing_name = None
        self.missing_triggered = False
        self.setter_name = None
        self.setter_kind = None
        self.setter_triggered = False
        self.close_failures = {}
        self.close_triggered = []
        self.last_missing_error = None

    def masked(self):
        need({14, 15, 2} <= set(self.signals.blocked),
             "actual custody syscall under all three fake masks")

    def open(self, name, flags, mode=0o600, dir_fd=None):
        fake_call("simulated-open")
        self.masked()
        need(type(name) is str and type(flags) is int and type(mode) is int and
             (dir_fd is None or dir_fd in self.live), "explicit live fake parent")
        self.opens.append((name, flags, mode, dir_fd))
        if name == self.missing_name and not self.missing_triggered:
            self.missing_triggered = True
            self.last_effect = ("missing", name)
            self.last_missing_error = FileNotFoundError("injected direct os.open ENOENT")
            raise self.last_missing_error
        fd = self.next_fd
        self.next_fd += 1
        self.live[fd] = name
        self.flags[fd] = flags
        self.returned.append((fd, name))
        self.last_effect = ("open", name)
        return fd

    def set_inheritable(self, fd, value):
        fake_call("simulated-set-inheritable")
        self.masked()
        need(fd in self.live and value is False, "registered fake descriptor setter")
        name = self.live[fd]
        self.setters.append((fd, value))
        self.last_effect = ("set-inheritable", name)
        if name == self.setter_name and not self.setter_triggered:
            self.setter_triggered = True
            if self.setter_kind == "FileNotFoundError":
                raise FileNotFoundError("injected post-acquisition setter ENOENT")
            need(self.setter_kind == "SyntheticFault", "closed setter fault")
            raise SyntheticFault("injected post-acquisition setter failure")

    def close(self, fd):
        fake_call("simulated-close")
        self.masked()
        self.closes.append((fd, self.live.get(fd, "unowned")))
        need(fd in self.live, "only currently owned fake descriptor may close")
        name = self.live[fd]
        self.last_effect = ("close", name)
        mode = self.close_failures.get(name)
        if mode is not None and name not in self.close_triggered:
            self.close_triggered.append(name)
            if mode == "after":
                del self.live[fd]
            else:
                need(mode == "before", "two simulated close uncertainty states")
            raise SyntheticFault("injected " + mode + "-release close failure")
        del self.live[fd]

    def fstat(self, fd):
        fake_call("simulated-fstat")
        need(fd in self.live, "known live fake metadata descriptor")
        return SimpleNamespace(st_dev=1, st_ino=fd, st_mode=33152,
            st_uid=0, st_gid=0, st_nlink=1, st_size=0, st_blocks=0,
            st_atime_ns=1, st_mtime_ns=1, st_ctime_ns=1)

    def self_fds(self):
        fake_call("simulated-fd-census")
        return [0, 1, 2] + sorted(self.live)

def raised(callback):
    try:
        callback()
    except BaseException as error:
        return error
    return None

def record_for(state, fd):
    rows = [r for r in state["records"] if r[0] == fd]
    need(len(rows) == 1, "one explicit retained custody record")
    return rows[0]

def guard_results(namespace, guards, accepted):
    names = []
    for name, code in guards.items():
        error = raised(lambda: exec(code, namespace))
        need((error is None) is accepted, "actual positive guard agrees with sticky custody: " + name)
        if not accepted:
            need(type(error) is RuntimeError, "actual guard failed through its real require/need")
        names.append(name)
    return names

def assert_no_retry(kernel, state):
    counts = {}
    for fd, name in kernel.closes:
        counts[fd] = counts.get(fd, 0) + 1
    need(all(n == 1 for n in counts.values()), "every actual fake close was attempted at most once")
    need(kernel.signals.blocked == frozenset(), "original fake signal mask restored")
    retained = [r for r in state["records"] if r[0] is not None]
    need(all(r[1] is True and r[2] is not None for r in retained),
         "remaining custody is explicitly uncertain with first error")
    need(set(kernel.live) <= {r[0] for r in retained},
         "no independent certain fake descriptor lost by cleanup")
    return {"closeCalls": len(kernel.closes), "returnedFDs": len(kernel.returned),
            "retainedUncertain": len(retained), "syntheticStillLive": len(kernel.live),
            "stickyFailure": state["failed"], "noNumericRetry": True}

CASE_NAMES = [
    "direct-open-ENOENT-through-physical-and-absent",
    "open-ENOENT-with-mask-restoration-failure",
    "parent-post-acquisition-FileNotFoundError",
    "entry-post-acquisition-set_inheritable-failure",
    "global-registry-cancelled-leaf-return-with-borrowed-handle",
    "write-new-two-descriptor-finally",
    "caught-after-release-error-final-gate",
]

def caller_case(sources, specs, name):
    checkpoint()
    kernel = FakeKernel()
    role = "entry" if name == CASE_NAMES[3] else "parent"
    namespace, guards, writer = actual_namespace(sources[role], role, specs[role], kernel)
    state = namespace["ENTRY_CUSTODY" if role == "entry" else "PARENT_CUSTODY"]
    need(state["failed"] is False and all(r == [None, False, None] for r in state["records"]) and
         len({id(r) for r in state["records"]}) == (2 if role == "entry" else 64),
         "fresh independent actual inert records per case")
    details = {}
    if name == CASE_NAMES[0]:
        borrowed = namespace["owned_open"]("caller-owned", kernel.O_RDONLY)
        kernel.missing_name = "missing"
        absent = namespace["absent"]("/owned/missing")
        need(absent is True and kernel.missing_triggered and not state["failed"],
             "only genuine direct-open ENOENT remains recoverable")
        need(borrowed in kernel.live and not any(fd == borrowed for fd, unused in kernel.closes),
             "walk-local absence cleanup preserves existing caller custody")
        need(namespace["absent"]("/owned/present") is False and not state["failed"],
             "subsequent actual physical/metadata path remains usable")
        namespace["owned_close"](borrowed)
        namespace["owned_cleanup"]()
        details["absenceResult"] = True
        details["laterPresentMetadataResult"] = True
        details["borrowedHandlePreservedUntilCallerClose"] = True
        details["guardNames"] = guard_results(namespace, guards, True)
    elif name == CASE_NAMES[1]:
        kernel.missing_name = "missing"
        kernel.signals.restore_after = ("missing", "missing")
        error = raised(lambda: namespace["absent"]("/owned/missing"))
        need(type(error) is SyntheticFault and kernel.missing_triggered and
             kernel.signals.restore_triggered and state["failed"],
             "mask-restoration error replaces expected absence and stays fatal")
        before = len(kernel.opens)
        need(type(raised(lambda: namespace["owned_open"]("forbidden", 0))) is RuntimeError and
             len(kernel.opens) == before, "sticky restoration failure prohibits later open effects")
        details["restorationReplacedENOENT"] = True
        details["guardNames"] = guard_results(namespace, guards, False)
    elif name == CASE_NAMES[2]:
        kernel.setter_name = "returned"
        kernel.setter_kind = "FileNotFoundError"
        absent = namespace["absent"]("/owned/returned")
        need(absent is True and kernel.setter_triggered and not kernel.missing_triggered and
             state["failed"], "broad absent boolean does not erase post-acquisition sticky failure")
        returned = [fd for fd, path in kernel.returned if path == "returned"]
        need(len(returned) == 1 and sum(fd == returned[0] for fd, unused in kernel.closes) == 1 and
             not kernel.live, "returned descriptor retained until exactly one cleanup")
        before = len(kernel.opens)
        need(type(raised(lambda: namespace["owned_open"]("forbidden", 0))) is RuntimeError and
             len(kernel.opens) == before, "post-acquisition ENOENT prohibits subsequent open effects")
        details["absenceBooleanMayBeTrue"] = True
        details["postAcquisitionFailureRemainsFatal"] = True
        details["guardNames"] = guard_results(namespace, guards, False)
    elif name == CASE_NAMES[3]:
        kernel.setter_name = "entry-source"
        kernel.setter_kind = "SyntheticFault"
        error = raised(lambda: namespace["entry_acquire"]("entry-source", kernel.O_RDONLY))
        need(type(error) is SyntheticFault and kernel.setter_triggered and state["failed"] and
             len(kernel.returned) == 1, "actual entry setter failed after one returned descriptor")
        fd = kernel.returned[0][0]
        need(record_for(state, fd)[1] is False and fd in kernel.live,
             "returned entry descriptor remains certain registered custody before cleanup")
        namespace["entry_cleanup"]()
        need(sum(item == fd for item, unused in kernel.closes) == 1 and not kernel.live,
             "actual entry cleanup closes returned descriptor once")
        before = len(kernel.opens)
        need(type(raised(lambda: namespace["entry_acquire"]("forbidden", 0))) is RuntimeError and
             len(kernel.opens) == before, "entry sticky failure blocks further acquisition")
        details["actualAddedSetterCallCovered"] = True
        details["guardNames"] = guard_results(namespace, guards, False)
    elif name == CASE_NAMES[4]:
        borrowed = namespace["owned_open"]("caller-owned", kernel.O_RDONLY)
        kernel.close_failures["owned"] = "before"
        returned = None
        try:
            returned = namespace["physical"]("/owned/leaf", kernel.O_RDONLY)
        except BaseException as error:
            failure = error
        else:
            failure = None
        need(type(failure) is RuntimeError and returned is None and state["failed"] and
             kernel.close_triggered == ["owned"], "ancestor close cancels actual leaf return")
        owned_fd = next(fd for fd, path in kernel.returned if path == "owned")
        leaf_fd = next(fd for fd, path in kernel.returned if path == "leaf")
        need(record_for(state, owned_fd)[1] is True and
             sum(fd == owned_fd for fd, unused in kernel.closes) == 1 and
             sum(fd == leaf_fd for fd, unused in kernel.closes) == 1,
             "certain leaf closed while uncertain ancestor is never retried")
        need(borrowed in kernel.live and not any(fd == borrowed for fd, unused in kernel.closes),
             "actual scope excludes pre-existing caller handle")
        namespace["owned_close"](borrowed)
        before = len(kernel.closes)
        need(type(raised(namespace["owned_cleanup"])) is RuntimeError and
             len(kernel.closes) == before, "later cleanup never retries uncertain ancestor")
        details["leafReturnCancelled"] = True
        details["borrowedHandlePreservedUntilCallerClose"] = True
        details["guardNames"] = guard_results(namespace, guards, False)
    elif name == CASE_NAMES[5]:
        parent = namespace["owned_open"]("writer-parent", kernel.O_DIRECTORY)
        fd = namespace["owned_open"]("writer-leaf", kernel.O_RDONLY, dir_fd=parent)
        kernel.close_failures["writer-leaf"] = "before"
        namespace["fd"], namespace["parent"] = fd, parent
        need(writer is not None, "exact original writer finally compiled")
        error = raised(lambda: exec(writer, namespace))
        need(type(error) is RuntimeError and state["failed"] and
             kernel.close_triggered == ["writer-leaf"] and
             sum(item == fd for item, unused in kernel.closes) == 1 and
             sum(item == parent for item, unused in kernel.closes) == 1 and
             parent not in kernel.live, "exact finally closes independent parent after leaf failure")
        need(record_for(state, fd)[1] is True, "writer leaf uncertainty retained")
        before = len(kernel.closes)
        need(type(raised(namespace["owned_cleanup"])) is RuntimeError and
             len(kernel.closes) == before, "writer uncertainty is never blindly retried")
        details["actualWriterFinallyExecuted"] = True
        details["wholeWriterPayloadPathExecuted"] = False
        details["guardNames"] = guard_results(namespace, guards, False)
    else:
        need(name == CASE_NAMES[6], "one closed final remaining context")
        uncertain = namespace["owned_open"]("released-before-error", kernel.O_RDONLY)
        other = namespace["owned_open"]("independent", kernel.O_RDONLY)
        kernel.close_failures["released-before-error"] = "after"
        error = raised(lambda: namespace["owned_close"](uncertain))
        need(type(error) is RuntimeError and uncertain not in kernel.live and
             record_for(state, uncertain)[1] is True and state["failed"],
             "after-release close error is ambiguous custody even though fake fd disappeared")
        need(type(raised(namespace["owned_cleanup"])) is RuntimeError and
             not kernel.live and sum(fd == other for fd, unused in kernel.closes) == 1,
             "independent cleanup completes without erasing sticky failure")
        need(kernel.self_fds() == [0, 1, 2], "clean fake OS census intentionally insufficient")
        details["kernelCensusCleanButCustodyUncertain"] = True
        details["guardNames"] = guard_results(namespace, guards, False)
    details.update(assert_no_retry(kernel, state))
    return {"name": name, "status": "PASS", "actualSourceRole": role, **details}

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
        "schema", "bundle", "sourceOrder", "receivedSourcePins", "subjects", "expectedCaseNames",
        "receivedRecords", "receivedBytes", "actualDefinitionRoots", "contextDefinitions",
        "constantDeclarations", "positiveHandoffGuards", "writerFinallyStatements",
        "maxBundleBytes", "maxConfigBytes", "maxSourceBytes", "maxAggregateSourceBytes",
        "maxASTNodes", "maxFakeCalls", "wallSeconds", "outerSeconds", "maxOutputBytes"
    }, "closed seven-case configuration")
    need(config["schema"] == "pinkha-journal838-caller-custody-fault-config-v1" and
         config["sourceOrder"] == ["parent", "entry"] and
         set(config["receivedSourcePins"]) == set(config["sourceOrder"]) and
         set(config["subjects"]) == {"parent", "entry"} and
         (config["maxBundleBytes"], config["maxConfigBytes"], config["maxSourceBytes"],
          config["maxAggregateSourceBytes"], config["maxASTNodes"], config["maxFakeCalls"],
          config["wallSeconds"], config["outerSeconds"], config["maxOutputBytes"]) ==
         (131072, 16384, 131072, 98304, 100000, 4096, 15, 25, 16384),
         "fixed received-byte and unchanged donor lifetime ceilings")
    for role, spec in config["subjects"].items():
        need(set(spec) == {"source", "definitions", "constants", "contexts", "guards", "writerFinally"} and
             spec["source"] == config["receivedSourcePins"][role],
             "closed actual subject plan and whole pin")
    need(config["expectedCaseNames"] == CASE_NAMES and len(CASE_NAMES) == 7 and
         (config["receivedRecords"], config["receivedBytes"], config["actualDefinitionRoots"],
          config["contextDefinitions"], config["constantDeclarations"],
          config["positiveHandoffGuards"], config["writerFinallyStatements"]) ==
         (2, 87898, 11, 3, 4, 3, 1),
         "exact new seven caller contexts and complete extraction inventory")
    subjects = config["subjects"]
    need([x["name"] for x in subjects["parent"]["definitions"]] ==
         ["need", "identity", "owned_open", "owned_close", "owned_cleanup", "physical", "metadata", "absent"] and
         [x["name"] for x in subjects["entry"]["definitions"]] ==
         ["require", "entry_acquire", "entry_cleanup"] and
         [x["name"] for x in subjects["parent"]["contexts"]] ==
         ["write_new", "main", "final_retention"] and subjects["entry"]["contexts"] == [] and
         [x["name"] for x in subjects["parent"]["constants"]] ==
         ["PARENT_CUSTODY", "PARENT_SIGNALS"] and
         [x["name"] for x in subjects["entry"]["constants"]] ==
         ["ENTRY_CUSTODY", "ENTRY_SIGNALS"] and
         [x["name"] for x in subjects["parent"]["guards"]] ==
         ["initial-positive-custody", "final-positive-custody"] and
         [x["name"] for x in subjects["entry"]["guards"]] == ["entry-positive-custody"] and
         subjects["entry"]["writerFinally"] is None,
         "closed actual definition, caller, declaration and guard names")
    ACTIVE = "whole received bound Journal sources"
    sources = load_bundle(config)
    need(sum(map(len, sources.values())) <= 98304, "all received source bytes charged")
    for name in CASE_NAMES:
        ACTIVE = name
        ROWS.append(caller_case(sources, subjects, name))
    need(len(ROWS) == 7 and [x["name"] for x in ROWS] == CASE_NAMES and
         all(x["status"] == "PASS" for x in ROWS) and
         set(SUBJECT_PLANS) == {"parent", "entry"}, "all exact new actual caller contexts completed")
    checkpoint()
    ACTIVE = "complete"
    return {
        "schema": "pinkha-journal838-caller-custody-fault-result-v1",
        "status": "PASS_RECEIVED_JOURNAL_CALLER_CUSTODY_NOT_RUNTIME_ACCEPTANCE",
        "configuration": harness_json(CONFIG_PIN_TEXT), "bundle": config["bundle"],
        "receivedSources": [{"role": role, "pin": config["receivedSourcePins"][role]}
                            for role in config["sourceOrder"]],
        "receivedRecords": 2, "receivedBytes": 87898, "actualDefinitionRoots": 11,
        "completeContextDefinitionsNotExecuted": 3, "actualConstantDeclarations": 4,
        "actualPositiveHandoffGuards": 3, "actualWriterFinallyStatements": 1,
        "syntheticCases": 7, "cases": ROWS,
        "syntaxNodesVisited": AST_NODES, "simulatedOperationCount": FAKE_CALLS,
        "scope": {
            "completeReceivedSourcesPinned": True, "originalModuleTopLevelExecuted": False,
            "actualSelectedDefinitionsExecuted": True, "actualCallerGuardStatementsExecuted": True,
            "actualWriterFinallyStatementExecuted": True, "wholeWriterPayloadPathExecuted": False,
            "freshFunctionsAndCustodyRecordsPerCase": True,
            "absenceBooleanDoesNotEraseStickyFailure": True,
            "noNumericUncertainCloseRetry": True,
            "failedCleanupDoesNotClaimPositiveClosure": True,
            "kernelBehaviorProven": False, "currentHostInputQualification": False,
            "old64Or26Or30Or19Or8Replayed": False,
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
        "schema": "pinkha-journal838-caller-custody-fault-result-v1",
        "status": "FAIL_RECEIVED_JOURNAL_CALLER_CUSTODY",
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
    result["status"] = "FAIL_RECEIVED_JOURNAL_CALLER_CUSTODY"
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
    result["status"] = "FAIL_RECEIVED_JOURNAL_CALLER_CUSTODY"
    result["deadlineExceeded"] = True
wire = canonical(result) + b"\n"
if len(wire) > 16384:
    exit_code = 1
    wire = canonical({
        "schema": "pinkha-journal838-caller-custody-fault-result-v1",
        "status": "FAIL_RECEIVED_JOURNAL_CALLER_CUSTODY",
        "error": "bounded original result exceeded16KiB; no partial PASS",
        "originalResultBytes": len(wire), "runtimeAcceptance": False,
    }) + b"\n"
sys.stdout.write(wire.decode("ascii"))
sys.stdout.flush()
checkpoint()
raise SystemExit(exit_code)
