"""Eleven new Journal adapter/caller/shim contexts; received definitions and fake I/O only."""
import sys
sys.dont_write_bytecode = True
import ast
import base64
import copy
import hashlib
import json
import posixpath
import re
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
    "__build_class__": __build_class__, "property": property,
    "str": str, "int": int, "bool": bool, "len": len, "tuple": tuple,
    "all": all, "any": any, "reversed": reversed, "repr": repr, "list": list,
    "sum": sum, "min": min, "max": max, "range": range, "type": type,
    "dict": dict, "set": set, "sorted": sorted, "next": next,
    "getattr": getattr, "callable": callable, "enumerate": enumerate, "bytes": bytes,
    "RuntimeError": RuntimeError, "BaseException": BaseException,
    "FileNotFoundError": FileNotFoundError, "SystemExit": SystemExit,
}
SUBJECT_PLANS = {}
EXPECTED_SELECTION = {
    "adapter": {
        "functions": ["require", "canonical", "digest", "full11", "only_pin",
                      "audit_sdk", "runtime_elf_names"],
        "classes": {
            "Reader": ["__init__", "tick", "_error", "_restore_mask", "_acquire",
                       "_core_custody", "_cleanup_cores", "release", "_cleanup_since",
                       "custody", "close"],
            "SDKDirectoryNames": ["__init__", "_release", "names", "close", "summary"],
            "JournalPrerequisites": ["__init__", "_failure_cleanup", "needs_after",
                                    "verify_before", "verify_after", "audit_controls", "close", "summary"],
        },
        "constants": ["SOURCE", "READ_LIMIT"],
    },
    "shim": {
        "functions": ["need", "tick", "acquired", "close", "cleanup", "owned_fds", "physical"],
        "classes": {}, "constants": ["DEADLINE", "SIGNALS", "SHIM_CUSTODY"],
    },
    "parent": {
        "functions": ["need", "canonical", "close_prerequisites", "failure_retention"],
        "classes": {}, "constants": [],
    },
}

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

def checked_definition(lines, node, wanted, label):
    if not wanted["property"]:
        need(wanted["spanStartLine"] == wanted["startLine"],
             label + " plain definition begins at its declared line")
        return checked_function(lines, node, wanted, label)
    need(type(node) is ast.FunctionDef and node.name == "needs_after" and
         node.name == wanted["name"] and node.returns is None and
         not getattr(node, "type_params", []) and node.type_comment is None and
         len(node.decorator_list) == 1 and type(node.decorator_list[0]) is ast.Name and
         node.decorator_list[0].id == "property" and
         node.decorator_list[0].lineno == wanted["spanStartLine"] == node.lineno - 1 and
         node.lineno == wanted["startLine"] and node.end_lineno == wanted["endLine"] and
         [arg.arg for arg in node.args.args] == ["self"] and
         not node.args.posonlyargs and not node.args.kwonlyargs and
         node.args.vararg is None and node.args.kwarg is None and
         not node.args.defaults and not node.args.kw_defaults and
         all(arg.annotation is None and arg.type_comment is None for arg in node.args.args),
         "only the actual inert needs_after property decorator")
    raw = b"".join(lines[wanted["spanStartLine"] - 1:node.end_lineno])
    need(len(raw) == wanted["bytes"] and hashlib.sha256(raw).hexdigest() == wanted["sha256"],
         label + " exact decorator-inclusive method")
    return node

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
        need(len(node.generators) == 1, "one actual fixed shim record comprehension")
        gen = node.generators[0]
        need(type(gen.target) is ast.Name and gen.target.id == "_" and
             type(gen.iter) is ast.Call and type(gen.iter.func) is ast.Name and
             gen.iter.func.id == "range" and len(gen.iter.args) == 1 and
             type(gen.iter.args[0]) is ast.Constant and gen.iter.args[0].value == 4 and
             not gen.iter.keywords and not gen.ifs and gen.is_async == 0 and
             type(node.elt) is ast.List and
             [inert_value(x, fake_signal) for x in node.elt.elts] == [None, False, None],
             "only four independent original empty shim records")
        return [[None, False, None] for unused in range(4)]
    need(type(node) is ast.Attribute and type(node.value) is ast.Name and
         node.value.id == "signal" and node.attr in ("SIGALRM", "SIGTERM", "SIGINT"),
         "only three fake signal constants in selected declarations")
    return getattr(fake_signal, node.attr)

def checked_fragment(lines, statements, wanted):
    need(statements and statements[0].lineno == wanted["startLine"] and
         statements[-1].end_lineno == wanted["endLine"], "exact original statement boundaries")
    raw = b"".join(lines[wanted["startLine"] - 1:wanted["endLine"]])
    need(len(raw) == wanted["bytes"] and hashlib.sha256(raw).hexdigest() == wanted["sha256"],
         "whole original fragment bytes")
    return compile(ast.Module(body=statements, type_ignores=[]),
                   "<actual-" + wanted["name"] + ">", "exec", dont_inherit=True)

def prepare_subject(raw, spec, role):
    exact(raw, spec["pin"], role + " received source")
    tree, lines = bounded_tree(raw, role)
    expected = EXPECTED_SELECTION[role]
    need([x["name"] for x in spec["functions"]] == expected["functions"] and
         {x["name"]: [m["name"] for m in x["methods"]] for x in spec["classes"]} ==
         expected["classes"] and
         [x["name"] for x in spec["constants"]] == expected["constants"],
         "closed actual definition and declaration selection")
    selected = []
    functions = []
    for wanted in spec["functions"]:
        matches = [x for x in tree.body if type(x) is ast.FunctionDef and x.name == wanted["name"]]
        need(len(matches) == 1, "one whole original top-level function")
        node = checked_definition(lines, matches[0], wanted, role + "/" + wanted["name"])
        selected.append(node)
        functions.append(node)
    for cls in spec["classes"]:
        matches = [x for x in tree.body if type(x) is ast.ClassDef and x.name == cls["name"]]
        need(len(matches) == 1 and not matches[0].bases and not matches[0].keywords and
             not matches[0].decorator_list and not getattr(matches[0], "type_params", []),
             "plain original class declaration")
        original = matches[0]
        methods = []
        for wanted in cls["methods"]:
            matches = [x for x in original.body if type(x) is ast.FunctionDef and x.name == wanted["name"]]
            need(len(matches) == 1, "one original selected method")
            node = checked_definition(lines, matches[0], wanted,
                                      role + "/" + cls["name"] + "." + wanted["name"])
            methods.append(node)
            functions.append(node)
        # The wrapper exposes only these whole original methods. No other class
        # body statement, module import, constructor call or original main runs.
        wrapper = ast.ClassDef(name=original.name, bases=[], keywords=[],
                               body=methods, decorator_list=[])
        ast.copy_location(wrapper, original)
        if hasattr(original, "type_params"):
            wrapper.type_params = []
        selected.append(wrapper)
    constants = []
    for wanted in spec["constants"]:
        matches = [x for x in tree.body if type(x) is ast.Assign and x.lineno == wanted["startLine"]]
        need(len(matches) == 1 and len(matches[0].targets) == 1 and
             type(matches[0].targets[0]) is ast.Name and
             matches[0].targets[0].id == wanted["name"], "one exact inert original declaration")
        span(lines, matches[0], wanted, role + "/" + wanted["name"])
        constants.append((wanted["name"], matches[0].value))
    fragments = {}
    if role == "shim":
        need([x["name"] for x in spec["fragments"]] ==
             ["writer-finally", "positive-exec-guard", "terminal-finally"],
             "only three exact caller statements")
        writer = next(x for x in tree.body if type(x) is ast.FunctionDef and x.name == "write_receipt")
        tries = [x for x in writer.body if type(x) is ast.Try and x.finalbody]
        need(len(tries) == 1 and len(tries[0].finalbody) == 1,
             "one actual receipt writer finally statement")
        fragments["writer-finally"] = checked_fragment(lines, tries[0].finalbody, spec["fragments"][0])
        main = next(x for x in tree.body if type(x) is ast.FunctionDef and x.name == "main")
        guards = [x for x in main.body if type(x) is ast.Expr and
                  type(x.value) is ast.Call and type(x.value.func) is ast.Name and
                  x.value.func.id == "need" and len(x.value.args) == 2 and
                  type(x.value.args[1]) is ast.Constant and
                  x.value.args[1].value == "only one positively owned CLOEXEC executable descriptor survives"]
        need(len(guards) == 1, "unique actual pre-exec ownership guard")
        fragments["positive-exec-guard"] = checked_fragment(lines, guards, spec["fragments"][1])
        mains = [x for x in tree.body if type(x) is ast.If and
                 type(x.test) is ast.Compare and type(x.test.left) is ast.Name and
                 x.test.left.id == "__name__" and len(x.test.ops) == 1 and
                 type(x.test.ops[0]) is ast.Eq and len(x.test.comparators) == 1 and
                 type(x.test.comparators[0]) is ast.Constant and
                 x.test.comparators[0].value == "__main__"]
        need(len(mains) == 1 and len(mains[0].body) == 1 and
             type(mains[0].body[0]) is ast.Try and mains[0].body[0].finalbody,
             "one original terminal finally owner")
        fragments["terminal-finally"] = checked_fragment(
            lines, mains[0].body[0].finalbody, spec["fragments"][2])
    if role == "parent":
        need(len(tree.body) == 4, "parent collection contains only its four exact functions")
    selected.sort(key=lambda node: node.lineno)
    code = compile(ast.Module(body=selected, type_ignores=[]),
                   "<actual-journal-" + role + ">", "exec", dont_inherit=True)
    return code, constants, {x.name for x in selected}, functions, fragments

def check_globals(functions, namespace):
    for node in functions:
        locals_ = set()
        global_names = set()
        loaded = set()
        for child in ast.walk(node):
            if type(child) is ast.Global:
                global_names.update(child.names)
            elif type(child) in (ast.FunctionDef, ast.AsyncFunctionDef):
                if child is not node:
                    locals_.add(child.name)
                args = child.args
                locals_.update(x.arg for x in [*args.posonlyargs, *args.args, *args.kwonlyargs])
                if args.vararg is not None:
                    locals_.add(args.vararg.arg)
                if args.kwarg is not None:
                    locals_.add(args.kwarg.arg)
            elif type(child) is ast.Lambda:
                args = child.args
                locals_.update(x.arg for x in [*args.posonlyargs, *args.args, *args.kwonlyargs])
                if args.vararg is not None:
                    locals_.add(args.vararg.arg)
                if args.kwarg is not None:
                    locals_.add(args.kwarg.arg)
            elif type(child) is ast.Name:
                if type(child.ctx) is ast.Store:
                    locals_.add(child.id)
                elif type(child.ctx) is ast.Load:
                    loaded.add(child.id)
            elif type(child) is ast.ExceptHandler and child.name is not None:
                locals_.add(child.name)
        locals_.difference_update(global_names)
        need(all(name in namespace or name in PURE_BUILTINS for name in loaded - locals_),
             "all selected actual free globals available: " + node.name)

def actual_namespace(sources, specs, role, kernel):
    if role not in SUBJECT_PLANS:
        SUBJECT_PLANS[role] = prepare_subject(sources[role], specs[role], role)
    code, constants, defined, functions, fragments = SUBJECT_PLANS[role]
    namespace = {
        "__builtins__": PURE_BUILTINS, "__name__": "received_journal_" + role,
        "os": kernel, "signal": kernel.signals,
        "stat": SimpleNamespace(S_IFDIR=stat.S_IFDIR, S_IFREG=stat.S_IFREG,
                                S_ISDIR=stat.S_ISDIR, S_ISREG=stat.S_ISREG),
        "time": SimpleNamespace(monotonic=kernel.monotonic),
        "json": SimpleNamespace(dumps=json.dumps),
        "copy": SimpleNamespace(deepcopy=copy.deepcopy),
        "hashlib": SimpleNamespace(sha256=hashlib.sha256),
        "base64": SimpleNamespace(b64decode=base64.b64decode),
        "re": SimpleNamespace(fullmatch=re.fullmatch), "Path": PurePosixPath,
    }
    for name, node in constants:
        namespace[name] = inert_value(node, kernel.signals)
    if role == "shim":
        namespace["DEADLINE"] = 100.0
        namespace["B"] = FakeBoundary(kernel)
    if role == "parent":
        namespace.update({
            "PR": None, "PR_CLOSE": None, "CALLER_FAILED": False,
            "PHASE": "synthetic constructor admission", "DEADLINE": 100.0, "ABSOLUTE": 100.0,
            "PAIR_FINAL_ATTEMPTED": False, "B": None, "BEFORE_PAIR": False,
            "LEDGER": [], "PEAKS": {}, "LAST_SAMPLE": None, "INPUT_AUDITS": [],
            "AUDIT": None, "PRIMARY": None, "TERMINAL": None, "CREATED": [],
            "OUTPUT_CREATED": True, "OUTPUT": PurePosixPath("/synthetic/output"),
            "START": 0.0, "write_new": kernel.write_new,
        })
    before = set(namespace)
    exec(code, namespace)
    need(set(namespace) == before | defined, "only selected definitions enter the actual namespace")
    check_globals(functions, namespace)
    if role == "shim":
        records = namespace["SHIM_CUSTODY"]["records"]
        need(len(records) == 4 and len({id(row) for row in records}) == 4,
             "four fresh independent actual shim records")
    return namespace

def load_bundle(config):
    raw = BUNDLE_TEXT.encode("ascii")
    need(len(raw) <= 131072, "received bundle byte ceiling")
    exact(raw, config["bundle"], "bundle")
    bundle = harness_json(raw)
    need(set(bundle) == {"schema", "sources"} and
         bundle["schema"] == "pinkha-journal838-prerequisite-context-source-bundle-v1" and
         type(bundle["sources"]) is list and
         [x["role"] for x in bundle["sources"]] == ["adapter", "shim", "parent"],
         "closed whole adapter/shim and exact parent collection")
    result = {}
    total = 0
    for row in bundle["sources"]:
        need(set(row) == {"role", "pin", "base64"} and
             row["pin"] == config["subjects"][row["role"]]["pin"],
             "fixed subject pin")
        need(type(row["base64"]) is str and len(row["base64"]) <= 174764,
             "bounded base64 before decode")
        decoded = base64.b64decode(row["base64"], validate=True)
        need(base64.b64encode(decoded).decode("ascii") == row["base64"],
             "canonical exact source base64")
        exact(decoded, row["pin"], row["role"])
        total += len(decoded)
        need(total <= 98304, "same cumulative received-source ceiling")
        result[row["role"]] = decoded
    need(total == config["receivedBytes"] == 95826 and len(result) == 3,
         "all whole sources and collection charged exactly")
    return result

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
    ITIMER_REAL = 0

    def __init__(self):
        self.mask = set()
        self.restores = 0
        self.fail_restore = None
        self.timer_calls = 0
        self.fail_timer = False

    def pthread_sigmask(self, how, value):
        fake_call("signal-mask")
        old = set(self.mask)
        if how == self.SIG_BLOCK:
            self.mask.update(value)
            return old
        fixture_need(how == self.SIG_SETMASK, "only the fixture mask operations")
        self.restores += 1
        if self.fail_restore == self.restores:
            raise SyntheticFault("synthetic mask restoration")
        self.mask = set(value)
        return old

    def setitimer(self, which, value):
        fake_call("cancel-shim-timer")
        fixture_need(which == self.ITIMER_REAL and value == 0, "only zero timer cancellation")
        self.timer_calls += 1
        if self.fail_timer:
            raise SyntheticFault("synthetic timer cancellation")
        return (0.0, 0.0)

class FakeScanner:
    def __init__(self, names, iteration_error=None, close_fault=None):
        self.names = list(names)
        self.index = 0
        self.iteration_error = iteration_error
        self.close_fault = close_fault
        self.close_calls = 0
        self.active = True

    def __iter__(self):
        fake_call("iterator-start")
        return self

    def __next__(self):
        fake_call("iterator-next")
        fixture_need(self.active, "iteration uses an active simulated iterator")
        if self.iteration_error == self.index:
            self.iteration_error = None
            raise SyntheticFault("synthetic iteration error")
        if self.index >= len(self.names):
            raise StopIteration
        value = SimpleNamespace(name=self.names[self.index])
        self.index += 1
        return value

    def close(self):
        fake_call("iterator-close")
        self.close_calls += 1
        fixture_need(self.close_calls == 1 and self.active, "never retry a simulated iterator close")
        if self.close_fault == "before":
            raise SyntheticFault("synthetic iterator close before release")
        self.active = False
        if self.close_fault == "after":
            raise SyntheticFault("synthetic iterator close after release")

class FakeKernel:
    O_RDONLY = 0
    O_PATH = 2097152
    O_DIRECTORY = 65536
    O_NOFOLLOW = 131072
    O_CLOEXEC = 524288
    O_NOATIME = 262144
    O_NONBLOCK = 2048

    def __init__(self):
        self.signals = FakeSignal()
        self.nodes = {}
        self.active = {}
        self.history = {}
        self.close_calls = {}
        self.close_faults = {}
        self.next_fd = 100
        self.peak = 0
        self.opens = 0
        self.inheritable_fault = False
        self.fstat_fault = None
        self.scan_names = ["one", "two"]
        self.scan_iteration_error = None
        self.scan_close_fault = None
        self.scan_acquisition_fault = False
        self.scanners = []
        self.events = []
        self.saved = []
        self.add("/", True)

    def add(self, path, directory=False):
        fixture_need(type(path) is str and path.startswith("/") and path not in self.nodes,
                     "new finite synthetic path")
        mode = 16832 if directory else 33152
        self.nodes[path] = SimpleNamespace(
            st_dev=2049, st_ino=1000 + len(self.nodes), st_mode=mode,
            st_uid=0, st_gid=0, st_nlink=2 if directory else 1,
            st_size=4096 if directory else 16, st_blocks=8,
            st_atime_ns=1000000001, st_mtime_ns=1000000002, st_ctime_ns=1000000003)
        return self.nodes[path]

    def resolve(self, path, dir_fd=None):
        text = str(path)
        if text.startswith("/"):
            fixture_need(dir_fd is None, "absolute simulated open without directory base")
            return text
        fixture_need(dir_fd in self.active, "relative operation uses a live simulated base")
        return posixpath.join(self.active[dir_fd]["path"], text)

    def open(self, path, flags, mode=0, dir_fd=None):
        fake_call("descriptor-open")
        resolved = self.resolve(path, dir_fd)
        fixture_need(resolved in self.nodes and type(flags) is int and mode == 0,
                     "only declared metadata fixture paths, no create")
        if flags & self.O_DIRECTORY:
            fixture_need(stat.S_ISDIR(self.nodes[resolved].st_mode), "directory flag matches fixture")
        fd = self.next_fd
        self.next_fd += 1
        self.opens += 1
        row = {"path": resolved, "inheritable": not bool(flags & self.O_CLOEXEC)}
        self.active[fd] = row
        self.history[fd] = dict(row)
        self.peak = max(self.peak, len(self.active))
        return fd

    def close(self, fd):
        fake_call("descriptor-close")
        self.close_calls[fd] = self.close_calls.get(fd, 0) + 1
        fixture_need(self.close_calls[fd] == 1 and fd in self.active,
                     "one attempted close per actual simulated descriptor")
        fault = self.close_faults.get(fd)
        if fault == "before":
            raise SyntheticFault("synthetic descriptor close before release")
        del self.active[fd]
        if fault == "after":
            raise SyntheticFault("synthetic descriptor close after release")

    def set_inheritable(self, fd, value):
        fake_call("set-inheritable")
        fixture_need(fd in self.active and value is False, "only clear an owned fake CLOEXEC flag")
        if self.inheritable_fault:
            self.inheritable_fault = False
            raise SyntheticFault("synthetic returned-descriptor inheritable failure")
        self.active[fd]["inheritable"] = False

    def get_inheritable(self, fd):
        fake_call("get-inheritable")
        fixture_need(fd in self.active, "only inspect a live simulated descriptor")
        return self.active[fd]["inheritable"]

    def fstat(self, fd):
        fake_call("descriptor-stat")
        fixture_need(fd in self.active, "stat on a live simulated descriptor")
        path = self.active[fd]["path"]
        if self.fstat_fault == path:
            self.fstat_fault = None
            raise SyntheticFault("synthetic post-open fstat failure")
        return copy.deepcopy(self.nodes[path])

    def stat(self, path, dir_fd=None, follow_symlinks=False):
        fake_call("named-stat")
        fixture_need(follow_symlinks is False, "no synthetic link following")
        resolved = self.resolve(path, dir_fd)
        fixture_need(resolved in self.nodes, "declared named synthetic metadata")
        return copy.deepcopy(self.nodes[resolved])

    def scandir(self, fd):
        fake_call("iterator-acquire")
        fixture_need(fd in self.active and stat.S_ISDIR(self.nodes[self.active[fd]["path"]].st_mode),
                     "iterator borrows a live simulated directory")
        if self.scan_acquisition_fault:
            raise SyntheticFault("synthetic iterator acquisition failure")
        scanner = FakeScanner(self.scan_names, self.scan_iteration_error, self.scan_close_fault)
        self.scanners.append(scanner)
        return scanner

    def monotonic(self):
        fake_call("caller-clock")
        return 1.0

    def checkpoint(self):
        fake_call("caller-checkpoint")
        return None

    def write_new(self, path, raw, maximum, failure=False):
        fake_call("parent-failure-retention")
        fixture_need(str(path) == "/synthetic/output/terminal-failure.json" and
                     type(raw) is bytes and len(raw) <= maximum == 262144 and failure is True,
                     "only bounded in-memory failure evidence")
        self.saved.append(raw)
        return {"path": str(path), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

    def report(self):
        fixture_need(all(count == 1 for count in self.close_calls.values()),
                     "no simulated numeric descriptor close retry")
        fixture_need(all(row.close_calls <= 1 for row in self.scanners),
                     "no simulated uncertain iterator close retry")
        return {
            "activeSimulatedDescriptors": len(self.active),
            "attemptedDescriptorCloses": len(self.close_calls),
            "activeSimulatedScanners": sum(int(row.active) for row in self.scanners),
            "attemptedScannerCloses": sum(row.close_calls for row in self.scanners),
            "peakSimulatedDescriptors": self.peak,
        }

class FakeBoundary:
    def __init__(self, kernel):
        self.kernel = kernel
        self.close_calls = 0
        self.fail_close = False

    def close_fds(self):
        fake_call("boundary-cleanup")
        self.close_calls += 1
        if self.fail_close:
            raise SyntheticFault("synthetic boundary cleanup failure")

    def self_fds(self):
        fake_call("kernel-descriptor-census")
        return sorted([0, 1, 2] + list(self.kernel.active))

def caught(operation, expected=BaseException):
    try:
        operation()
    except FixtureViolation:
        raise
    except BaseException as error:
        fixture_need(isinstance(error, expected), "expected exact failure class: " + repr(error))
        return error
    raise FixtureViolation("required refusal did not occur")

def reader_fixture(sources, specs, kernel):
    namespace = actual_namespace(sources, specs, "adapter", kernel)
    reader = namespace["Reader"](kernel.checkpoint)
    def opened(path, flags):
        return reader._acquire(str(path), flags)
    def meta(path, directory=False):
        fake_call("caller-metadata")
        row = kernel.nodes[str(path)]
        fixture_need(not directory or stat.S_ISDIR(row.st_mode), "declared synthetic directory metadata")
        return namespace["full11"](row)
    reader.opened = opened
    reader.meta = meta
    return namespace, reader

def plain_scan_fixture(sources, specs):
    kernel = FakeKernel()
    kernel.add("/sdk", True)
    namespace, reader = reader_fixture(sources, specs, kernel)
    fd = reader.opened("/sdk", kernel.O_RDONLY | kernel.O_DIRECTORY)
    scanner = namespace["SDKDirectoryNames"](reader)
    return kernel, namespace, reader, fd, scanner

def finish_reader(reader, scanner=None):
    if scanner is not None:
        scanner.close()
    return reader.close()

class FakeCache:
    def __init__(self, kernel, faults):
        self.kernel = kernel
        self.faults = faults
        self.active = False
        self.completed = 0
        self.failed = False

    def verify_before(self):
        fake_call("cache-before")
        self.kernel.events.append("cache-before")
        if "cache-before" in self.faults:
            self.failed = True
            raise self.faults["cache-before"]
        fixture_need(not self.active and self.completed == 0, "single synthetic cache before")
        self.active = True
        return {"phase": "before", "synthetic": True}

    def verify_after(self):
        fake_call("cache-after")
        self.kernel.events.append("cache-after")
        fixture_need(self.active and self.completed == 0, "single synthetic cache after")
        self.active = False
        if "cache-after" in self.faults:
            self.failed = True
            raise self.faults["cache-after"]
        self.completed = 1
        return {"phase": "after", "synthetic": True}

    def summary(self):
        fake_call("cache-summary")
        return {"completedPairs": self.completed, "beforeAwaitingAfter": self.active,
                "failed": self.failed, "syntheticOnly": True}

def journal_fixture(sources, specs, faults=None, constructor_mode=False):
    kernel = FakeKernel()
    namespace = actual_namespace(sources, specs, "adapter", kernel)
    faults = {} if faults is None else faults
    retained = {}
    class Subject(namespace["JournalPrerequisites"]):
        def _admit(self, unused):
            retained["owner"] = self
            self.cache = FakeCache(kernel, faults)
            self._public_calls = 0
            self._control_calls = 0
            def control():
                fake_call("delegated-control-audit")
                self._control_calls += 1
                name = "controls-before" if self._control_calls == 1 else "controls-after"
                kernel.events.append(name)
                self.reader.tick()
                if name in faults:
                    raise faults[name]
                return {"phase": name, "synthetic": True}
            self.reader.audit = control
            if constructor_mode:
                kernel.add("/constructor", True)
                fd = self.reader._acquire("/constructor", kernel.O_RDONLY | kernel.O_DIRECTORY)
                iterator = FakeScanner([], close_fault="before")
                kernel.scanners.append(iterator)
                self.scanner.record = {"iterator": iterator, "uncertainClose": False}
                retained["fd"] = fd
                retained["iterator"] = iterator
                original_close = self.scanner.close
                def scanner_close():
                    fake_call("constructor-scanner-close-callback")
                    original_close()
                    raise SyntheticFault("synthetic scanner caller failure after actual close attempt")
                self.scanner.close = scanner_close
                retained["admission_error"] = SyntheticFault("synthetic failed admission")
                raise retained["admission_error"]
        def _audit_public(self):
            fake_call("delegated-public-audit")
            self._public_calls += 1
            name = "public-before" if self._public_calls == 1 else "public-after"
            kernel.events.append(name)
            if name in faults:
                raise faults[name]
            return {"phase": name, "synthetic": True}
    if constructor_mode:
        error = caught(lambda: Subject(None, kernel.checkpoint), RuntimeError)
        return kernel, namespace, retained["owner"], error, retained
    owner = Subject(None, kernel.checkpoint)
    return kernel, namespace, owner

def shim_fixture(sources, specs):
    kernel = FakeKernel()
    namespace = actual_namespace(sources, specs, "shim", kernel)
    return kernel, namespace

def shim_open(kernel, namespace, path, directory=False):
    if path not in kernel.nodes:
        kernel.add(path, directory)
    return namespace["acquired"](lambda: kernel.open(path,
        kernel.O_RDONLY | kernel.O_CLOEXEC | (kernel.O_DIRECTORY if directory else 0)))

def shim_cleanup(namespace):
    try:
        namespace["cleanup"]()
    except FixtureViolation:
        raise
    except BaseException:
        pass
    return [row for row in namespace["SHIM_CUSTODY"]["records"] if row[0] is not None]

def execute_fragment(role, name, namespace):
    fake_call("selected-original-statement")
    exec(SUBJECT_PLANS[role][4][name], namespace)

CASE_NAMES = [
    "sdk-normal-and-bound",
    "sdk-returned-iterator-restoration",
    "sdk-close-and-iteration-failure",
    "sdk-elf-caller-release",
    "constructor-failed-admission",
    "journal-pair-phase-order",
    "final-control-and-close-gates",
    "shim-four-record-context",
    "shim-borrowed-leaf-cancellation",
    "shim-independent-finally-context",
    "shim-positive-exec-gate",
]
FIXTURE_NAMES = [
    ["normal-borrowed-scan", "one-extra-name-refused", "second-reader-handle-refused"],
    ["iterator-not-returned", "registered-iterator-mask-restore-failure"],
    ["iteration-error", "iterator-close-before-release", "iterator-close-after-release"],
    ["sdk-post-open-body-failure", "elf-post-open-body-failure", "elf-release-failure"],
    ["constructor-combined-cleanup-and-parent-report"],
    ["positive-pair-and-parent-close", "before-first-error", "after-all-three-errors"],
    ["control-audit-error", "early-close-no-after-credit", "post-close-audit-refusal"],
    ["four-record-peak-and-fifth-refusal", "returned-set-inheritable-error", "returned-mask-error"],
    ["borrowed-binary-ancestor-close-before", "borrowed-binary-ancestor-close-after"],
    ["writer-paired-finally", "terminal-independent-cleanup"],
    ["one-certain-binary", "extra-descriptor", "uncertain-binary", "sticky-failed-binary"],
]

def fixture_report(name, kernel, reader=None, scanner=None, shim=None, owner=None):
    result = {"name": name, **kernel.report()}
    if reader is not None:
        custody = reader.custody()
        result.update({
            "retainedDescriptorRecords": custody["ownedDescriptors"],
            "uncertainDescriptorRecords": len(custody["uncertainDescriptors"]),
            "stickyFailed": custody["failed"] or (owner.failed if owner is not None else False),
        })
        if scanner is not None:
            state = scanner.summary()
            result["retainedScannerRecords"] = state["ownedScanners"]
            result["uncertainScannerRecords"] = int(state["uncertainClose"])
    if shim is not None:
        records = [row for row in shim["SHIM_CUSTODY"]["records"] if row[0] is not None]
        result.update({
            "retainedDescriptorRecords": len(records),
            "uncertainDescriptorRecords": sum(int(row[1]) for row in records),
            "stickyFailed": shim["SHIM_CUSTODY"]["failed"],
        })
    return result

def context_case(sources, specs, name):
    index = CASE_NAMES.index(name)
    labels = FIXTURE_NAMES[index]
    reports = []
    if name == "sdk-normal-and-bound":
        kernel, ns, reader, fd, scanner = plain_scan_fixture(sources, specs)
        result = scanner.names(fd, 2)
        fixture_need(result == ["one", "two"] and scanner.record is None and
                     kernel.scanners[0].close_calls == 1 and fd in kernel.active and
                     fd not in kernel.close_calls, "normal iterator borrows rather than closes the Reader FD")
        reader.release(fd)
        final = reader.close()
        fixture_need(final["allClosed"] and not final["failed"] and not kernel.active,
                     "normal caller positively releases its own descriptor")
        reports.append(fixture_report(labels[0], kernel, reader, scanner))

        kernel, ns, reader, fd, scanner = plain_scan_fixture(sources, specs)
        kernel.scan_names = ["one", "two", "extra"]
        error = caught(lambda: scanner.names(fd, 2), RuntimeError)
        fixture_need("fixed SDK name bound before collection" in str(error) and
                     kernel.scanners[0].index == 3 and scanner.record is None and
                     kernel.scanners[0].close_calls == 1 and fd in kernel.active,
                     "first extra name is refused with iterator cleanup and borrowed FD intact")
        reader.release(fd)
        reader.close()
        fixture_need(not kernel.active, "extra-entry caller still releases its descriptor")
        reports.append(fixture_report(labels[1], kernel, reader, scanner))

        kernel, ns, reader, fd, scanner = plain_scan_fixture(sources, specs)
        kernel.add("/second", True)
        second = reader.opened("/second", kernel.O_RDONLY | kernel.O_DIRECTORY)
        error = caught(lambda: scanner.names(fd, 2), RuntimeError)
        fixture_need("sole current Reader descriptor" in str(error) and not kernel.scanners and
                     scanner.record is None and set(kernel.active) == {fd, second},
                     "invalid two-owner scan refuses before iterator acquisition")
        final = reader.close()
        fixture_need(final["allClosed"] and not kernel.active, "independent certain descriptors close")
        reports.append(fixture_report(labels[2], kernel, reader, scanner))

    elif name == "sdk-returned-iterator-restoration":
        kernel, ns, reader, fd, scanner = plain_scan_fixture(sources, specs)
        kernel.scan_acquisition_fault = True
        error = caught(lambda: scanner.names(fd, 2), SyntheticFault)
        fixture_need("iterator acquisition" in str(error) and scanner.record is None and
                     not kernel.scanners and reader._failed and fd in kernel.active,
                     "failed acquisition never invents an iterator")
        final = finish_reader(reader, scanner)
        fixture_need(not kernel.active and final["failed"] and not final["allClosed"],
                     "certain FD cleanup does not erase the acquisition error")
        reports.append(fixture_report(labels[0], kernel, reader, scanner))

        kernel, ns, reader, fd, scanner = plain_scan_fixture(sources, specs)
        kernel.signals.fail_restore = kernel.signals.restores + 1
        error = caught(lambda: scanner.names(fd, 2), SyntheticFault)
        fixture_need("mask restoration" in str(error) and scanner.record is not None and
                     not scanner.record["uncertainClose"] and reader._failed and
                     kernel.scanners[0].active and kernel.scanners[0].close_calls == 0,
                     "returned iterator remains registered after restoration fails")
        final = finish_reader(reader, scanner)
        fixture_need(scanner.record is None and kernel.scanners[0].close_calls == 1 and
                     not kernel.scanners[0].active and not kernel.active and final["failed"] and
                     not final["allClosed"], "bounded combined cleanup preserves the original failure")
        reports.append(fixture_report(labels[1], kernel, reader, scanner))

    elif name == "sdk-close-and-iteration-failure":
        kernel, ns, reader, fd, scanner = plain_scan_fixture(sources, specs)
        kernel.scan_iteration_error = 1
        error = caught(lambda: scanner.names(fd, 2), SyntheticFault)
        fixture_need("iteration error" in str(error) and scanner.record is None and
                     kernel.scanners[0].close_calls == 1 and fd in kernel.active,
                     "iteration exception still reaches the actual iterator finally")
        reader.release(fd)
        reader.close()
        fixture_need(not kernel.active and not kernel.scanners[0].active,
                     "iteration failure leaves no simulated certain ownership")
        reports.append(fixture_report(labels[0], kernel, reader, scanner))
        for offset, fault in enumerate(("before", "after"), 1):
            kernel, ns, reader, fd, scanner = plain_scan_fixture(sources, specs)
            kernel.scan_close_fault = fault
            error = caught(lambda: scanner.names(fd, 2), SyntheticFault)
            fixture_need("iterator close " + fault in str(error) and reader._failed and
                         scanner.record is not None and scanner.record["uncertainClose"] and
                         kernel.scanners[0].close_calls == 1 and fd in kernel.active,
                         "ambiguous iterator close retains exact uncertainty")
            reader.release(fd)
            final = finish_reader(reader, scanner)
            scanner.close()
            fixture_need(not kernel.active and final["failed"] and not final["allClosed"] and
                         scanner.summary()["allClosed"] is False and
                         kernel.scanners[0].close_calls == 1 and
                         kernel.scanners[0].active is (fault == "before"),
                         "uncertain iterator is not retried; borrowed descriptor is independently released")
            reports.append(fixture_report(labels[offset], kernel, reader, scanner))

    elif name == "sdk-elf-caller-release":
        kernel = FakeKernel()
        ns, reader = reader_fixture(sources, specs, kernel)
        root = ns["SOURCE"]
        kernel.add(root, True)
        rows = []
        metas = [[root, ns["full11"](kernel.nodes[root])]]
        for number in range(56):
            path = root + "/d" + str(number).zfill(2)
            kernel.add(path, True)
            rows.append([path + "/f", "sdk"])
            metas.append([path, ns["full11"](kernel.nodes[path])])
        scanner = ns["SDKDirectoryNames"](reader)
        kernel.fstat_fault = root
        error = caught(lambda: ns["audit_sdk"](
            reader, {"rows": rows},
            {"directoryMetadata11": metas, "directoryNamesSHA256": "unused-after-injected-body-failure"},
            scanner), SyntheticFault)
        fixture_need("post-open fstat" in str(error) and kernel.opens == 1 and
                     len(kernel.close_calls) == 1 and not kernel.active and not reader._owned,
                     "actual audit_sdk post-open finally calls Reader.release")
        reader.close()
        reports.append(fixture_report(labels[0], kernel, reader, scanner))

        for offset, release_error in enumerate((False, True), 1):
            kernel = FakeKernel()
            kernel.add("/synthetic-link")
            ns, reader = reader_fixture(sources, specs, kernel)
            expected = ns["full11"](kernel.nodes["/synthetic-link"])
            value = {"inputLedger": {"files": [{
                "path": "/synthetic-link", "roles": ["link-metadata"], "elf": None,
                "first16BytesBase64": base64.b64encode(b"\x7fELF" + b"\0" * 12).decode("ascii"),
                "metadata11": expected, "bytes": 16,
            }]}}
            def fail_elf(fd, size, callback, charge, reserve):
                fake_call("received-elf-caller-body")
                fixture_need(fd in kernel.active and fd in reader._owned and size == 16,
                             "actual ELF caller reached with its registered descriptor")
                raise SyntheticFault("synthetic ELF body refusal")
            core = SimpleNamespace(elf_metadata=fail_elf)
            if release_error:
                kernel.close_faults[kernel.next_fd] = "before"
            error = caught(lambda: ns["runtime_elf_names"](reader, value, core, {}, {}), SyntheticFault)
            fixture_need(kernel.opens == 1 and len(kernel.close_calls) == 1,
                         "actual ELF finally makes exactly one Reader release attempt")
            if release_error:
                fixture_need("descriptor close before" in str(error) and reader._failed and
                             len(reader.custody()["uncertainDescriptors"]) == 1,
                             "Reader retains the ELF caller's ambiguous release")
            else:
                fixture_need("ELF body refusal" in str(error) and not reader._owned and
                             not kernel.active, "ELF body failure still releases the borrowed return")
            final = reader.close()
            fixture_need(len(kernel.close_calls) == 1 and
                         (not final["allClosed"] if release_error else final["allClosed"]),
                         "final cleanup does not retry an uncertain ELF descriptor")
            reports.append(fixture_report(labels[offset], kernel, reader))

    elif name == "constructor-failed-admission":
        kernel, ns, owner, error, retained = journal_fixture(sources, specs, constructor_mode=True)
        fixture_need(error.__cause__ is retained["admission_error"] and
                     getattr(error, "journal_prerequisite_custody", None) == owner.close_report and
                     owner.failed and owner.closed and not owner.close_report["allClosed"] and
                     owner.close_report["sdkIteratorCustody"]["uncertainClose"] and
                     owner.close_report["closeErrors"] and
                     retained["fd"] not in kernel.active and
                     kernel.close_calls.get(retained["fd"]) == 1 and
                     retained["iterator"].close_calls == 1 and retained["iterator"].active,
                     "failed constructor attempts Reader closure despite SDK callback error and carries complete custody")
        parent = actual_namespace(sources, specs, "parent", kernel)
        fixture_need(parent["PR"] is None and parent["PR_CLOSE"] is None,
                     "parent constructor assignment did not happen")
        answer = parent["failure_retention"](error)
        fixture_need(len(kernel.saved) == 1 and parent["CALLER_FAILED"] and
                     answer["status"] == "FAIL_UNQUALIFIED" and answer["futureNativeGrant"] is False,
                     "actual parent retains bounded failure-only evidence")
        saved = harness_json(kernel.saved[0])
        report = error.journal_prerequisite_custody
        fixture_need(saved["prerequisiteExceptionCustody"] == report ==
                     answer["prerequisiteExceptionCustody"] and
                     answer["prerequisiteExceptionCustody"] is not report and
                     saved["prerequisiteClose"] is None and answer["prerequisiteClose"] is None and
                     saved["prerequisites"] is None and len(kernel.saved[0]) <= 262144 and
                     "SDK scanner cleanup" in saved["prerequisiteExceptionCustody"]["closeErrors"][0],
                     "full constructor exception report survives saved and returned parent failure with PR unset")
        owner.close()
        fixture_need(retained["iterator"].close_calls == 1 and
                     kernel.close_calls.get(retained["fd"]) == 1 and
                     owner.summary()["status"] == "UNQUALIFIED",
                     "uncertain constructor cleanup is retained without repeated closes")
        reports.append(fixture_report(labels[0], kernel, owner.reader, owner.scanner, owner=owner))

    elif name == "journal-pair-phase-order":
        kernel, ns, owner = journal_fixture(sources, specs)
        before = owner.verify_before()
        after = owner.verify_after()
        fixture_need(before["phase"] == "before" and after["phase"] == "after" and
                     kernel.events == ["public-before", "controls-before", "cache-before",
                                       "public-after", "controls-after", "cache-after"] and
                     owner.completed == 1 and not owner.needs_after and
                     owner.summary()["status"] == "UNQUALIFIED",
                     "actual pair orders all callbacks and stays unqualified before close")
        parent = actual_namespace(sources, specs, "parent", kernel)
        parent["PR"] = owner
        report = parent["close_prerequisites"](True)
        fixture_need(report["allClosed"] and not report["failed"] and report["cachePairComplete"] and
                     report == parent["PR_CLOSE"] and report is not parent["PR_CLOSE"] and
                     owner.summary()["status"] == "PAIRED_CURRENT_INPUT_AND_CACHE_METADATA_COMPLETE" and
                     not parent["CALLER_FAILED"], "actual parent positive close requires the completed pair")
        reports.append(fixture_report(labels[0], kernel, owner.reader, owner.scanner, owner=owner))

        first = SyntheticFault("first before public failure")
        kernel, ns, owner = journal_fixture(sources, specs, {"public-before": first})
        error = caught(owner.verify_before, SyntheticFault)
        fixture_need(error is first and kernel.events == ["public-before"] and
                     owner.failed and owner.closed and owner.completed == 0 and
                     not owner.active and owner.summary()["status"] == "UNQUALIFIED",
                     "before failure stops all later before callbacks and performs cleanup")
        reports.append(fixture_report(labels[1], kernel, owner.reader, owner.scanner, owner=owner))

        first = SyntheticFault("first after public failure")
        kernel, ns, owner = journal_fixture(sources, specs, {
            "public-after": first, "controls-after": SyntheticFault("later control failure"),
            "cache-after": SyntheticFault("later cache failure"),
        })
        owner.verify_before()
        error = caught(owner.verify_after, SyntheticFault)
        fixture_need(error is first and kernel.events ==
                     ["public-before", "controls-before", "cache-before",
                      "public-after", "controls-after", "cache-after"] and
                     owner.failed and owner.closed and owner.completed == 0 and not owner.active and
                     owner.after == {"phase": "after", "public": None, "controls": None, "cache": None} and
                     owner.cache.failed and owner.summary()["status"] == "UNQUALIFIED",
                     "all three final callbacks are attempted and the first failure remains authoritative")
        reports.append(fixture_report(labels[2], kernel, owner.reader, owner.scanner, owner=owner))

    elif name == "final-control-and-close-gates":
        first = SyntheticFault("delegated final control refusal")
        kernel, ns, owner = journal_fixture(sources, specs, {"controls-before": first})
        error = caught(owner.audit_controls, SyntheticFault)
        fixture_need(error is first and kernel.events == ["controls-before"] and
                     owner.failed and owner.closed and owner.reader._closed and
                     owner.summary()["status"] == "UNQUALIFIED",
                     "delegated control failure reaches mandatory combined cleanup")
        reports.append(fixture_report(labels[0], kernel, owner.reader, owner.scanner, owner=owner))

        kernel, ns, owner = journal_fixture(sources, specs)
        owner.verify_before()
        early = owner.close()
        fixture_need(early["allClosed"] and early["failed"] and early["awaitingAfter"] and
                     not early["cachePairComplete"] and owner.completed == 0 and
                     owner.cache.active and kernel.events == ["public-before", "controls-before", "cache-before"],
                     "early close cannot create the missing after-pass")
        parent = actual_namespace(sources, specs, "parent", kernel)
        parent["PR"] = owner
        caught(lambda: parent["close_prerequisites"](True), RuntimeError)
        fixture_need(parent["CALLER_FAILED"] and owner.summary()["status"] == "UNQUALIFIED",
                     "parent positive gate rejects a closed but incomplete pair")
        reports.append(fixture_report(labels[1], kernel, owner.reader, owner.scanner, owner=owner))

        kernel, ns, owner = journal_fixture(sources, specs)
        owner.verify_before()
        owner.verify_after()
        owner.close()
        fixture_need(owner.summary()["status"] == "PAIRED_CURRENT_INPUT_AND_CACHE_METADATA_COMPLETE",
                     "positive completed pair initially closes")
        error = caught(owner.audit_controls, RuntimeError)
        fixture_need("no whole-control audit after prerequisite close" in str(error) and
                     owner.failed and owner.closed and owner.summary()["status"] == "UNQUALIFIED" and
                     len(kernel.events) == 6, "post-close audit cannot resume work or restore success")
        reports.append(fixture_report(labels[2], kernel, owner.reader, owner.scanner, owner=owner))

    elif name == "shim-four-record-context":
        kernel, shim = shim_fixture(sources, specs)
        handles = [shim_open(kernel, shim, "/peak" + str(i)) for i in range(4)]
        fixture_need(len(shim["owned_fds"]()) == 4 and kernel.peak == 4, "actual four-record peak")
        before = kernel.opens
        error = caught(lambda: shim["acquired"](lambda: kernel.open("/", kernel.O_RDONLY)), RuntimeError)
        fixture_need("bounded four-descriptor" in str(error) and kernel.opens == before and
                     shim["SHIM_CUSTODY"]["failed"], "fifth record refuses before simulated open")
        shim_cleanup(shim)
        fixture_need(not kernel.active and not shim["owned_fds"]() and
                     all(kernel.close_calls.get(fd) == 1 for fd in handles),
                     "all four certain records close despite sticky admission refusal")
        reports.append(fixture_report(labels[0], kernel, shim=shim))

        for offset, mode in enumerate(("inheritable", "mask"), 1):
            kernel, shim = shim_fixture(sources, specs)
            if mode == "inheritable":
                kernel.inheritable_fault = True
            else:
                kernel.signals.fail_restore = 1
            error = caught(lambda: shim_open(kernel, shim, "/returned"), SyntheticFault)
            fixture_need(len(shim["owned_fds"]()) == 1 and shim["SHIM_CUSTODY"]["failed"] and
                         len(kernel.active) == 1, "returned handle survives acquisition-tail failure in custody")
            opened = kernel.opens
            caught(lambda: shim["acquired"](lambda: kernel.open("/", kernel.O_RDONLY)), RuntimeError)
            fixture_need(kernel.opens == opened, "sticky shim refuses subsequent acquisitions")
            shim_cleanup(shim)
            fixture_need(not kernel.active and not shim["owned_fds"]() and
                         len(kernel.close_calls) == 1, "returned certain handle is independently closed once")
            reports.append(fixture_report(labels[offset], kernel, shim=shim))

    elif name == "shim-borrowed-leaf-cancellation":
        for offset, fault in enumerate(("before", "after")):
            kernel, shim = shim_fixture(sources, specs)
            binary = shim_open(kernel, shim, "/binary")
            kernel.add("/owned", True)
            kernel.add("/owned/leaf")
            ancestor = kernel.next_fd + 1
            kernel.close_faults[ancestor] = fault
            error = caught(lambda: shim["physical"]("/owned/leaf", kernel.O_RDONLY), RuntimeError)
            fixture_need(kernel.history[ancestor]["path"] == "/owned" and
                         kernel.close_calls.get(ancestor) == 1 and binary in kernel.active and
                         binary not in kernel.close_calls and
                         any(row[0] == ancestor and row[1] for row in shim["SHIM_CUSTODY"]["records"]) and
                         all(kernel.close_calls.get(fd) == 1 for fd, row in kernel.history.items()
                             if row["path"] in ("/", "/owned/leaf")),
                         "cancelled leaf handoff cleans all other new records and preserves borrowed binary")
            fixture_need(not any(row["path"] == "/owned/leaf" for row in kernel.active.values()) and
                         shim["SHIM_CUSTODY"]["failed"], "no leaf escapes the failed ancestor cleanup")
            shim_cleanup(shim)
            fixture_need(kernel.close_calls.get(binary) == 1 and kernel.close_calls.get(ancestor) == 1 and
                         set(kernel.active) == ({ancestor} if fault == "before" else set()) and
                         shim["owned_fds"]() == [ancestor],
                         "uncertain old descriptor remains recorded even after simulated physical release")
            reports.append(fixture_report(labels[offset], kernel, shim=shim))

    elif name == "shim-independent-finally-context":
        kernel, shim = shim_fixture(sources, specs)
        parent = shim_open(kernel, shim, "/writer", True)
        fd = shim_open(kernel, shim, "/writer/receipt")
        kernel.close_faults[fd] = "before"
        shim.update({"parent": parent, "fd": fd})
        caught(lambda: execute_fragment("shim", "writer-finally", shim), RuntimeError)
        fixture_need(kernel.close_calls.get(fd) == kernel.close_calls.get(parent) == 1 and
                     parent not in kernel.active and fd in kernel.active and
                     shim["SHIM_CUSTODY"]["failed"], "exact writer finally attempts its independent parent")
        shim_cleanup(shim)
        fixture_need(kernel.close_calls.get(fd) == 1, "writer uncertainty is not retried")
        reports.append(fixture_report(labels[0], kernel, shim=shim))

        kernel, shim = shim_fixture(sources, specs)
        handles = [shim_open(kernel, shim, "/terminal" + str(i)) for i in range(3)]
        kernel.close_faults[handles[1]] = "before"
        shim["B"].fail_close = True
        kernel.signals.fail_timer = True
        error = caught(lambda: execute_fragment("shim", "terminal-finally", shim), SystemExit)
        fixture_need(error.code == 79 and kernel.signals.timer_calls == 1 and
                     shim["B"].close_calls == 1 and
                     all(kernel.close_calls.get(fd) == 1 for fd in handles) and
                     set(kernel.active) == {handles[1]} and shim["SHIM_CUSTODY"]["failed"],
                     "terminal refusal survives independent timer, boundary and descriptor failures")
        shim_cleanup(shim)
        fixture_need(all(kernel.close_calls.get(fd) == 1 for fd in handles),
                     "terminal housekeeping never retries uncertain numeric descriptors")
        reports.append(fixture_report(labels[1], kernel, shim=shim))

    elif name == "shim-positive-exec-gate":
        for offset, mode in enumerate(("positive", "extra", "uncertain", "failed")):
            kernel, shim = shim_fixture(sources, specs)
            binary = shim_open(kernel, shim, "/binary")
            shim["binary_fd"] = binary
            if mode == "extra":
                shim_open(kernel, shim, "/extra")
            elif mode == "uncertain":
                # An explicit adversarial guard-only state, not a claim that a
                # physical close occurred or that its outcome is known.
                next(row for row in shim["SHIM_CUSTODY"]["records"] if row[0] == binary)[1] = True
            elif mode == "failed":
                shim["SHIM_CUSTODY"]["failed"] = True
            if mode == "positive":
                execute_fragment("shim", "positive-exec-guard", shim)
                fixture_need(shim["owned_fds"]() == [binary] and not shim["SHIM_CUSTODY"]["failed"],
                             "one certain CLOEXEC binary passes only the pre-exec ownership statement")
            else:
                error = caught(lambda: execute_fragment("shim", "positive-exec-guard", shim), RuntimeError)
                fixture_need("positively owned CLOEXEC" in str(error), "exact pre-exec guard refuses adverse custody")
            shim_cleanup(shim)
            fixture_need((set(kernel.active) == {binary} and shim["owned_fds"]() == [binary]
                          if mode == "uncertain" else not kernel.active and not shim["owned_fds"]()),
                         "guard-only uncertainty is retained; all certain fixture handles close")
            reports.append(fixture_report(labels[offset], kernel, shim=shim))
    else:
        raise FixtureViolation("unknown fixed context group")
    fixture_need([row["name"] for row in reports] == labels, "all fixed group fixtures ran in order")
    return {"name": name, "status": "PASS", "fixtureCount": len(reports), "fixtures": reports}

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
        "schema", "bundle", "subjects", "parentWholeSource", "extractionProof",
        "expectedCaseNames", "expectedFixtureNames", "receivedRecords", "receivedBytes",
        "actualDefinitionRoots", "constantDeclarations", "statementFragments",
        "syntheticContextGroups", "syntheticFixtureCount", "maxBundleBytes",
        "maxConfigBytes", "maxSourceBytes", "maxAggregateSourceBytes", "maxASTNodes",
        "maxFakeCalls", "wallSeconds", "outerSeconds", "maxOutputBytes"
    }, "closed eleven-context configuration")
    need(config["schema"] == "pinkha-journal838-prerequisite-context-fault-config-v1" and
         (config["maxBundleBytes"], config["maxConfigBytes"], config["maxSourceBytes"],
          config["maxAggregateSourceBytes"], config["maxASTNodes"], config["maxFakeCalls"],
          config["wallSeconds"], config["outerSeconds"], config["maxOutputBytes"]) ==
         (131072, 16384, 131072, 98304, 100000, 4096, 15, 25, 16384),
         "unchanged donor received-byte and lifetime ceilings")
    need(set(config["subjects"]) == {"adapter", "shim", "parent"} and
         config["subjects"]["adapter"]["pin"] == {
             "gitBlob": "652116b7cbc9e8fda72ee962e879a2de4b4a279b", "bytes": 68920,
             "sha256": "9cc2530133850e7ef04e1101cae01892d9adf214a9895a7d2765ee27d4088bcc"} and
         config["subjects"]["shim"]["pin"] == {
             "gitBlob": "c53d5e35df710d6c87a28ec18635431977d41caf", "bytes": 22177,
             "sha256": "f2f8d5d627e36855bce2c35885063ec633c9d46b2d9218aab29bf2a1b442d5ad"} and
         config["subjects"]["parent"]["pin"] == {
             "gitBlob": "a036b48a51cda791674586924af89a9423a969b9", "bytes": 4729,
             "sha256": "28b2adb0b2693a2208a4354aedd93b51815267569b17b7fc4d13aa28b98b1c78"} and
         config["parentWholeSource"] == {
             "gitBlob": "c44d2b1da373720daa6bbb7836fc7227f3d7159a", "bytes": 83393,
             "sha256": "1e85399c3a568a4f74751f878bb08d94d0dfc8ebb8e9fff3a51aa4de53cc4a08"} and
         config["subjects"]["parent"]["originalSource"] == config["parentWholeSource"],
         "exact current production bodies and separately received parent collection")
    need(config["expectedCaseNames"] == CASE_NAMES and
         config["expectedFixtureNames"] == FIXTURE_NAMES and len(CASE_NAMES) == 11 and
         sum(len(row) for row in FIXTURE_NAMES) == 29 and
         (config["receivedRecords"], config["receivedBytes"], config["actualDefinitionRoots"],
          config["constantDeclarations"], config["statementFragments"],
          config["syntheticContextGroups"], config["syntheticFixtureCount"]) ==
         (3, 95826, 42, 5, 3, 11, 29),
         "only the eleven newly assigned groups and twenty-nine finite fixtures")
    ACTIVE = "exact received source definitions"
    sources = load_bundle(config)
    for name in CASE_NAMES:
        ACTIVE = name
        ROWS.append(context_case(sources, config["subjects"], name))
    need(len(ROWS) == 11 and [row["name"] for row in ROWS] == CASE_NAMES and
         all(row["status"] == "PASS" for row in ROWS) and
         sum(row["fixtureCount"] for row in ROWS) == 29 and
         set(SUBJECT_PLANS) == {"adapter", "shim", "parent"} and FAKE_CALLS <= 4096,
         "all new actual-function context groups completed")
    checkpoint()
    ACTIVE = "complete"
    return {
        "schema": "pinkha-journal838-prerequisite-context-fault-result-v1",
        "status": "PASS_RECEIVED_PREREQUISITE_CONTEXTS_NOT_RUNTIME_ACCEPTANCE",
        "configuration": harness_json(CONFIG_PIN_TEXT), "bundle": config["bundle"],
        "subjects": {role: spec["pin"] for role, spec in config["subjects"].items()},
        "parentWholeSourceReference": config["parentWholeSource"],
        "extractionProofReference": config["extractionProof"],
        "receivedRecords": 3, "receivedBytes": 95826, "actualDefinitionRoots": 42,
        "actualInertDeclarations": 5, "originalCallerFragments": 3,
        "syntheticContextGroups": 11, "syntheticFixtureCount": 29, "cases": ROWS,
        "syntaxNodesVisited": AST_NODES, "simulatedOperationCount": FAKE_CALLS,
        "scope": {
            "wholeAdapterAndShimReceived": True, "parentOnlyExactFourFunctionCollectionReceived": True,
            "parentWholeSourceQualifiedBySeparateSourcePeer": True,
            "originalModuleTopLevelExecuted": False, "originalAdmissionOrMainExecuted": False,
            "partialClassWrappersContainOnlyCompleteOriginalMethods": True,
            "actualSelectedDefinitionsExecuted": True, "freshStatePerFixture": True,
            "callerMetadataCacheAndIOCallbacksAreSynthetic": True,
            "actualParentExceptionReportRetainedInBothFailureOutputs": True,
            "noNumericUncertainCloseRetry": True, "uncertainScannerNeverRetried": True,
            "failedCleanupDoesNotClaimPositiveClosure": True,
            "guardOnlyUncertaintyIsExplicitFixtureState": True,
            "kernelBehaviorProven": False, "currentHostInputQualification": False,
            "oldSuitesOrAcceptedGNUActionsReplayed": False,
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
        "schema": "pinkha-journal838-prerequisite-context-fault-result-v1",
        "status": "FAIL_RECEIVED_PREREQUISITE_CONTEXTS",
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
    result["status"] = "FAIL_RECEIVED_PREREQUISITE_CONTEXTS"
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
    result["status"] = "FAIL_RECEIVED_PREREQUISITE_CONTEXTS"
    result["deadlineExceeded"] = True
wire = canonical(result) + b"\n"
if len(wire) > 16384:
    exit_code = 1
    wire = canonical({
        "schema": "pinkha-journal838-prerequisite-context-fault-result-v1",
        "status": "FAIL_RECEIVED_PREREQUISITE_CONTEXTS",
        "error": "bounded original result exceeded16KiB; no partial PASS",
        "originalResultBytes": len(wire), "runtimeAcceptance": False,
    }) + b"\n"
sys.stdout.write(wire.decode("ascii"))
sys.stdout.flush()
checkpoint()
raise SystemExit(exit_code)
