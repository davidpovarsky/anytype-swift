"""One bounded received-only Native56 aggregate finalization caller witness."""
import sys
sys.dont_write_bytecode = True
import ast
import copy
import gzip
import math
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
# This caller witness has no separately received data lane.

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
    "str": str, "int": int, "float": float, "bool": bool, "bytes": bytes,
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
    class_name = "Native56Owner"
    need(role == "owner" and class_name in classes,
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
    need({node.name for node in methods} == {"failure_evidence", "close"} and
         len(methods) == 2 and all(node.name != "__init__" for node in methods),
         "only two actual owner finalization methods; physical constructor excluded")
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

def load_subject(raw, role, spec, fixture):
    checkpoint()
    if role not in SUBJECT_PLANS:
        SUBJECT_PLANS[role] = prepare_subject(raw,role,spec,None)
    code,values,defined = SUBJECT_PLANS[role]
    namespace = {"__builtins__":PURE_BUILTINS,
                 "__name__":"received_native56_owner_finalization",
                 "copy":copy,"gzip":gzip,"base64":base64,"hashlib":hashlib,
                 "json":json,"math":math,"time":fixture.clock,
                 "only_standard_descriptors":fixture.census}
    namespace.update(values)
    # Execute only seven exact definition roots. Original imports, constructor,
    # physical callbacks, source/module assignments and main are excluded.
    exec(code,namespace)
    need(set(namespace) == {"__builtins__","__name__","copy","gzip","base64",
                           "hashlib","json","math","time","only_standard_descriptors",
                           *values,*defined},
         "closed exact definition-only owner namespace")
    owner_type = namespace["Native56Owner"]
    fixture.prepare(owner_type,namespace)
    # Replace the one entry constructor reference with an explicit fake factory.
    # The original two methods remain on the selected plain class unchanged.
    namespace["Native56Owner"] = fixture.construct
    return namespace

def load_bundle(config):
    raw = BUNDLE_TEXT.encode("ascii")
    need(len(raw) <= 327680, "inherited received source-bundle byte ceiling")
    exact(raw,config["bundle"],"source bundle")
    value = harness_json(raw)
    need(set(value) == {"schema","sources"} and
         value["schema"] == "pinkha-native56-owner-finalization-source-bundle-v1" and
         type(value["sources"]) is list and len(value["sources"]) == 1,
         "one complete owner source, no separate received-data lane")
    row = value["sources"][0]
    need(set(row) == {"role","pin","base64"} and row["role"] == "owner" and
         row["pin"] == config["subjects"]["owner"]["source"],
         "fixed whole owner source pin")
    need(type(row["base64"]) is str and len(row["base64"]) <= 174764,
         "bounded source base64 before decode")
    decoded = base64.b64decode(row["base64"],validate=True)
    need(base64.b64encode(decoded).decode("ascii") == row["base64"],
         "canonical exact source base64")
    exact(decoded,row["pin"],"owner")
    need(len(decoded) == config["receivedSourceBytes"] == 110213 <= 131072 and
         len(decoded) <= 196608,
         "whole owner in unchanged per-source and aggregate source bounds")
    return decoded

# No additional-refresh loader is present in this separate owner caller witness.


def fake_call(name):
    global FAKE_CALLS
    checkpoint()
    FAKE_CALLS += 1
    need(FAKE_CALLS <= 4096, "bounded simulated owner callbacks")
    need(type(name) is str and len(name) <= 128, "bounded simulated callback label")

class SyntheticFault(RuntimeError):
    pass

CASE_NAMES = [
 "normal_order_and_pair",
 "uncertain_gnu_result_retained",
 "gnu_close_exception_retained",
 "failed_gnu_constructor_custody_retained",
 "failed_after_pass_retained",
 "incomplete_pair_cannot_succeed",
 "final_census_refusal_preserves_closures",
 "earlier_failure_survives_final_deadline",
]

def closed_gnu_report():
    return {
     "schema":"pinkha-gnu8-observation-reader-close-v1","closed":True,"failed":False,
     "completedPairs":1,"awaitingAfter":False,
     "descriptorCustody":{
      "schema":"pinkha-gnu8-reader-descriptor-custody-v2","closed":True,"allClosed":True,
      "failed":False,"ownedDescriptors":0,"pendingRegistration":False,
      "uncertainDescriptors":[],"closeErrors":[],
      "coreResolverCustody":{"allClosed":True,"failed":False,
                            "untransferredDescriptors":[]}}}

class Fixture:
    def __init__(self,name,source_pin):
        self.name = name
        self.source_pin = source_pin
        self.trace = []
        self.close_order = []
        self.construct_calls = 0
        self.perform_calls = 0
        self.census_calls = 0
        self.after_calls = 0
        self.gnu_close_calls = 0
        self.summary_calls = 0
        self.retention_calls = 0
        self.now = 100.0
        self.clock = SimpleNamespace(monotonic=self.monotonic)
        self.gnu_report = closed_gnu_report()
        if name == "uncertain_gnu_result_retained":
            self.gnu_report["closed"] = False
            self.gnu_report["failed"] = True
            custody = self.gnu_report["descriptorCustody"]
            custody.update(closed=False,allClosed=False,failed=True,ownedDescriptors=1,
                           pendingRegistration=True,uncertainDescriptors=[
                            {"fd":41,"path":"/synthetic/never-opened","uncertain":True}])
            custody["coreResolverCustody"].update(allClosed=False,failed=True,
                                                  untransferredDescriptors=[41])
        if name == "failed_after_pass_retained":
            self.gnu_report.update(failed=True,completedPairs=0,awaitingAfter=True)
            self.gnu_report["descriptorCustody"]["failed"] = True
            self.gnu_report["descriptorCustody"]["coreResolverCustody"]["failed"] = True
        if name == "incomplete_pair_cannot_succeed":
            self.gnu_report.update(completedPairs=0,awaitingAfter=True)
        self.expected_gnu = copy.deepcopy(self.gnu_report)
        self.constructor_custody = {
            "schema":"synthetic-constructor-custody-record","failed":True,
            "allClosed":False,"ownedDescriptors":1,
            "uncertainDescriptors":[{"fd":42,"path":"/synthetic/never-opened",
                                     "uncertain":True}]}
        self.failure = SyntheticFault("synthetic original perform failure")
        if name == "failed_gnu_constructor_custody_retained":
            self.failure.gnu_reader_custody = self.constructor_custody
        self.original_native = [{"synthetic":True,"role":"native-original-envelope"}]
        self.original_dependency = [{"synthetic":True,"role":"dependency-original-envelope"}]
        self.owner = None

    def record(self,label):
        fake_call(label)
        self.trace.append(label)

    def monotonic(self):
        self.record("clock")
        return self.now

    def deadline(self):
        self.record("owner.deadline")
        return None

    def census(self,deadline):
        self.record("census")
        self.census_calls += 1
        deadline()
        if self.name == "final_census_refusal_preserves_closures" and self.census_calls == 2:
            raise SyntheticFault("synthetic final census refusal")
        return {"onlyStandardDescriptorsRemain":True,"unknownDescriptorsClosed":0,
                "observedDescriptorEntries":4,"synthetic":True}

    def ordinary_close(self,name):
        self.record("close."+name)
        self.close_order.append(name)
        return {"component":name,"synthetic":True,"closed":True}

    def source_finish(self):
        return self.ordinary_close("source.finish")

    def source_abort(self):
        return self.ordinary_close("source.abort")

    def view_close(self):
        self.ordinary_close("view")
        return {"status":"CLOSED","allFDsClosed":True,"ownedDescriptors":0,
                "closeErrors":[],"unresolvedCustody":[],"synthetic":True}

    def files_close(self):
        result = self.ordinary_close("owner-files")
        if self.name == "earlier_failure_survives_final_deadline":
            self.now = 200.0
        return result

    def gnu_close(self):
        self.record("close.gnu")
        self.close_order.append("gnu")
        self.gnu_close_calls += 1
        need(self.gnu_close_calls == 1, "one simulated GNU close; no retry")
        if self.name == "gnu_close_exception_retained":
            raise SyntheticFault("synthetic GNU close failure")
        return self.gnu_report

    def gnu_after(self):
        self.record("gnu.verify_after")
        self.after_calls += 1
        need(self.after_calls == 1, "one simulated owed after-pass; no retry")
        raise SyntheticFault("synthetic GNU after-pass failure")

    def gnu_summary(self):
        self.record("gnu.summary")
        self.summary_calls += 1
        return {"completedPairs":self.gnu_report["completedPairs"]}

    def failure_retention(self,error,phase,native,dependency):
        self.record("resources.failure_retention")
        self.retention_calls += 1
        need(error is self.failure and native == self.original_native and
             dependency == self.original_dependency and phase == "SIMULATED_PERFORM",
             "same failed original and process envelopes reach retention")
        return {"synthetic":True,"retained":True,"phase":phase}

    def prepare(self,owner_type,namespace):
        self.record("prepare")
        self.namespace = namespace
        # The isolated class contains only two source-pinned methods and no
        # original __init__, physical main, staging or process implementation.
        owner = owner_type()
        self.owner = owner
        owner.closed = False
        owner.failed = False
        owner.phase = "SIMULATED_ENTRY"
        owner.cleanup_errors = []
        owner.cleanup_reports = []
        owner.reports = {}
        owner.processes = copy.deepcopy(self.original_native)
        owner.dependency_processes = copy.deepcopy(self.original_dependency)
        owner.source_pin = self.source_pin
        owner.public_passes = 3
        owner.deadline = self.deadline
        owner.perform = self.perform
        owner.osuser_inputs = SimpleNamespace(close=lambda:self.ordinary_close("osuser_inputs"))
        owner.public = SimpleNamespace(close=lambda:self.ordinary_close("public"))
        owner.owned = SimpleNamespace(close=lambda:self.ordinary_close("owned"))
        owner.source = SimpleNamespace(finish=self.source_finish,abort=self.source_abort)
        owner.resources = SimpleNamespace(output_fd=9,close=lambda:self.ordinary_close("resources"),
                                          failure_retention=self.failure_retention)
        owner.view = SimpleNamespace(close=self.view_close)
        owner.files = SimpleNamespace(close=self.files_close)
        owner.gnu = None if self.name == "failed_gnu_constructor_custody_retained" else \
                    SimpleNamespace(close=self.gnu_close,summary=self.gnu_summary,
                                    needs_after=self.name == "failed_after_pass_retained",
                                    verify_after=self.gnu_after)

    def construct(self,entry):
        self.record("construct")
        self.construct_calls += 1
        need(self.construct_calls == 1 and entry == {"mainDeadline":100.0,"synthetic":True},
             "one explicit fake entry constructor")
        return self.owner

    def perform():
    global ACTIVE
    need(sys.platform == "linux", "resource-counter units are Linux KiB")
    apply_limits()
    install_deadline()
    config_raw = CONFIG_TEXT.encode("ascii")
    need(len(config_raw) <= 32768, "inherited closed configuration byte ceiling")
    exact(config_raw,harness_json(CONFIG_PIN_TEXT),"configuration")
    config = harness_json(config_raw)
    need(set(config) == {
        "schema","bundle","sourceOrder","subjects","caseNames","receivedSourceRecords",
        "receivedSourceBytes","selectedDefinitionRoots","constantDeclarations","constantNames",
        "maxBundleBytes","maxConfigBytes","maxSourceBytes","maxAggregateSourceBytes",
        "maxASTNodes","maxFakeCalls","wallSeconds","outerSeconds","maxOutputBytes"},
         "closed one-source owner finalization witness configuration")
    need(config["schema"] == "pinkha-native56-owner-finalization-witness-config-v1" and
         config["sourceOrder"] == ["owner"] and set(config["subjects"]) == {"owner"} and
         (config["maxBundleBytes"],config["maxConfigBytes"],config["maxSourceBytes"],
          config["maxAggregateSourceBytes"],config["maxASTNodes"],config["maxFakeCalls"],
          config["wallSeconds"],config["outerSeconds"],config["maxOutputBytes"]) ==
         (327680,32768,131072,196608,100000,4096,15,25,16384),
         "unchanged inherited source, resource and original-output caps")
    spec = config["subjects"]["owner"]
    need(set(spec) == {"source","origin","definitions","constants"} and
         spec["origin"] == spec["source"] and config["caseNames"] == CASE_NAMES and
         len(CASE_NAMES) == 8,"one complete actual source and eight closed new caller cases")
    definitions = {(row["scope"],row["name"]) for row in spec["definitions"]}
    need(definitions == {
        ("module","need"),("module","plain"),("module","canonical"),
        ("module","whole_pin"),("module","run_installed_owner"),
        ("Native56Owner","failure_evidence"),("Native56Owner","close")} and
         len(spec["definitions"]) == config["selectedDefinitionRoots"] == 7 and
         [row["names"] for row in spec["constants"]] ==
         [["MIB","GIB"],["MAIN_SECONDS","FINAL_SECONDS"],["_OWNER_ENTERED"]] and
         config["constantDeclarations"] == 3 and config["constantNames"] == 5 and
         config["receivedSourceRecords"] == 1 and config["receivedSourceBytes"] == 110213,
         "exact seven definition roots and three inert original declarations")
    ACTIVE = "whole received owner source"
    raw = load_bundle(config)
    for name in CASE_NAMES:
        ACTIVE = name
        ROWS.append(owner_case(raw,spec,name))
    need(len(ROWS) == 8 and [row["name"] for row in ROWS] == CASE_NAMES and
         all(row["status"] == "PASS" for row in ROWS) and set(SUBJECT_PLANS) == {"owner"},
         "all eight new actual-caller checks returned")
    checkpoint()
    ACTIVE = "complete"
    return {
        "schema":"pinkha-native56-owner-finalization-witness-result-v1",
        "status":"PASS_RECEIVED_NATIVE56_OWNER_FINALIZATION_WITNESS_NOT_RUNTIME_ACCEPTANCE",
        "configuration":harness_json(CONFIG_PIN_TEXT),"bundle":config["bundle"],
        "source":spec["source"],"wholeSourceBytes":110213,
        "receivedDataRecords":0,"separateReceivedDataAllowance":False,
        "selectedDefinitionRoots":7,"constantDeclarations":3,"constantNames":5,
        "cases":ROWS,"passedCases":8,"syntheticCallerCases":8,
        "simulatedOperationCount":FAKE_CALLS,"astNodeVisits":AST_NODES,
        "sourceModuleImportsExecuted":0,"sourceMainExecuted":0,
        "originalPhysicalOwnerConstructorExecuted":0,
        "originalSelfDescriptorCensusExecuted":0,
        "targetFilesystemOperations":0,"realOwnedDescriptorOperations":0,
        "children":0,"namespaceChanges":0,"gnuActions":0,"goCommands":0,"nativeTestEvents":0,
        "prior16_64_26_30SuitesReplayed":False,
        "uncertainConstructorRecordInOneAdverseCase":True,
        "globalAllSyntheticCustodyClosedClaim":False,
        "originalFailedJobRelabeled":False,"runtimeAcceptance":False,
        "scope":"Only the actual aggregate failure/close/run wiring over explicit fake components; original constructor, process launch, staging, physical census and all input admission are excluded.",
    }

def decode_closure(result):
    frame = result["closures"]
    if frame is None:
        return None
    need(set(frame) == {"format","raw","gzip","body"} and
         frame["format"] == "deterministic-gzip-base64",
         "whole bounded actual caller closure frame")
    compressed = base64.b64decode(frame["body"],validate=True)
    need(base64.b64encode(compressed).decode("ascii") == frame["body"] and
         len(compressed) <= 48*1024, "canonical bounded caller gzip armour")
    exact(compressed,frame["gzip"],"original closure gzip")
    decoder = zlib.decompressobj(31)
    raw = decoder.decompress(compressed,2*1048576+1)
    need(len(raw) <= 2*1048576 and decoder.eof and not decoder.unused_data and
         not decoder.unconsumed_tail,"whole bounded caller gzip CRC/EOF")
    exact(raw,frame["raw"],"original closure raw")
    value = harness_json(raw)
    need(canonical(value) == raw,"canonical whole original closure bytes")
    return value

def owner_case(raw,spec,name):
    checkpoint()
    fixture = Fixture(name,spec["source"])
    namespace = load_subject(raw,"owner",spec,fixture)
    code,result = namespace["run_installed_owner"]({"mainDeadline":100.0,"synthetic":True})
    need(fixture.construct_calls == fixture.perform_calls == 1 and
         fixture.owner.closed is True and result["standaloneRuntimeAcceptance"] is False,
         "one actual caller path and no standalone admission")
    original_failure = name in ("failed_gnu_constructor_custody_retained",
                                "failed_after_pass_retained",
                                "earlier_failure_survives_final_deadline")
    expected_order = ["osuser_inputs"]
    if name != "failed_gnu_constructor_custody_retained":
        expected_order.append("gnu")
    expected_order += ["public","owned","source.abort" if original_failure else "source.finish",
                       "resources","view","owner-files"]
    need(fixture.close_order == expected_order,"all later borrowers/owners close in exact order")
    need(fixture.gnu_close_calls == (0 if name == "failed_gnu_constructor_custody_retained" else 1),
         "exact one GNU close when a constructor returned")
    need(fixture.after_calls == (1 if name == "failed_after_pass_retained" else 0),
         "only the one actually owed after-pass is attempted")
    need(fixture.retention_calls == (1 if original_failure else 0),
         "original failure retention is neither fabricated nor repeated")
    closure = decode_closure(result)
    records = fixture.owner.cleanup_reports
    gnu_rows = [row for row in records if row["component"] == "gnu"]
    if name not in ("gnu_close_exception_retained","failed_gnu_constructor_custody_retained"):
        need(len(gnu_rows) == 1 and gnu_rows[0]["report"] == fixture.expected_gnu and
             gnu_rows[0]["report"] is not fixture.gnu_report and
             gnu_rows[0]["report"]["descriptorCustody"] is not fixture.gnu_report["descriptorCustody"],
             "complete GNU report retained as owned JSON before positivity checks")
    else:
        need(gnu_rows == [],"no invented GNU close result when none returned")
    if closure is not None:
        need(closure["components"] == records,"frame retains every complete close result")
    if name == "normal_order_and_pair":
        need(code == 0 and result["status"] == "OWNER_CLOSED_ORIGINAL_PROVIDER_QUALIFICATION_REQUIRED"
             and result["GNUCompletedPairs"] == 1 and fixture.census_calls == 2
             and not fixture.owner.cleanup_errors and fixture.summary_calls == 1,
             "positive caller wiring only with complete pair and final census")
    else:
        need(code == 1 and result["status"] == "FAIL" and
             result["outputMayContainOnlyProvisionalReceipts"] is True,
             "every injected refusal remains a failed caller")
        need(fixture.summary_calls == 0,"failed caller does not manufacture a success summary")
        failure = result["failure"]
        if name in ("uncertain_gnu_result_retained","gnu_close_exception_retained",
                    "incomplete_pair_cannot_succeed"):
            need(failure["status"] == "FAIL_NATIVE56_CLOSURE" and
                 failure["earlierFailure"] is None and closure is not None and
                 closure["allComponentsClosed"] is False and
                 len(closure["cleanupErrors"]) == 1 and
                 closure["cleanupErrors"][0]["component"] == "gnu" and
                 fixture.census_calls == 1,"bad GNU closure retained; later cleanup continues")
        elif name == "failed_gnu_constructor_custody_retained":
            need(failure["status"] == "FAIL_NATIVE56_PRESERVED" and
                 failure["GNUConstructorCustody"] == fixture.constructor_custody and
                 failure["GNUConstructorCustody"] is not fixture.constructor_custody and
                 failure["GNUConstructorCustody"]["ownedDescriptors"] == 1 and
                 failure["originalNativeRows"] == fixture.original_native and
                 failure["originalDependencyRows"] == fixture.original_dependency and
                 fixture.census_calls == 1 and closure is not None,
                 "uncertain constructor record survives without admitting or retrying a consumer")
        elif name == "failed_after_pass_retained":
            need(failure["status"] == "FAIL_NATIVE56_PRESERVED" and
                 failure["GNUAfterError"]["type"] == "SyntheticFault" and
                 failure["GNUAfterError"]["message"] == "synthetic GNU after-pass failure" and
                 fixture.census_calls == 1 and closure is not None and
                 fixture.gnu_report["failed"] is True and not fixture.owner.cleanup_errors,
                 "physically closed failed consumer cannot erase the original/after failure")
        elif name == "final_census_refusal_preserves_closures":
            need(failure["status"] == "FAIL_NATIVE56_FINAL_FD_OR_DEADLINE" and
                 failure["earlierFailure"] is None and closure is not None and
                 fixture.census_calls == 2 and not fixture.owner.cleanup_errors,
                 "final census refusal is fatal while complete closure frame survives")
        elif name == "earlier_failure_survives_final_deadline":
            need(failure["status"] == "FAIL_NATIVE56_FINAL_FD_OR_DEADLINE" and
                 failure["earlierFailure"]["status"] == "FAIL_NATIVE56_PRESERVED" and
                 failure["earlierFailure"]["error"]["message"] == str(fixture.failure) and
                 closure is None and fixture.census_calls == 1 and
                 not fixture.owner.cleanup_errors,
                 "final deadline failure wraps rather than erases the earlier failure")
        else:
            raise RuntimeError("unknown closed owner case")
    need(fixture.owner.cleanup_errors == [] or all(row.get("component") == "gnu"
          for row in fixture.owner.cleanup_errors),"no unanticipated cleanup failure")
    checkpoint()
    return {"name":name,"status":"PASS","simulatedCallerExit":code,
            "completeCallerResultPin":pin(canonical(result)),
            "closeOrder":fixture.close_order,"gnuCloseCalls":fixture.gnu_close_calls,
            "gnuAfterCalls":fixture.after_calls,"censusCallbackCalls":fixture.census_calls,
            "retentionCalls":fixture.retention_calls,"closureFrameRetained":closure is not None,
            "constructorUncertaintyRecordRetained":name == "failed_gnu_constructor_custody_retained",
            "originalGNUCloseReportRetained":bool(gnu_rows),
            "actualFilesystemOrDescriptorOperations":0,"runtimeAcceptance":False}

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
        "schema": "pinkha-native56-owner-finalization-witness-result-v1",
        "status": "FAIL_RECEIVED_NATIVE56_OWNER_FINALIZATION_WITNESS",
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
    result["status"] = "FAIL_RECEIVED_NATIVE56_OWNER_FINALIZATION_WITNESS"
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
    result["status"] = "FAIL_RECEIVED_NATIVE56_OWNER_FINALIZATION_WITNESS"
    result["deadlineExceeded"] = True
wire = canonical(result) + b"\n"
if len(wire) > 16384:
    exit_code = 1
    wire = canonical({
        "schema": "pinkha-native56-owner-finalization-witness-result-v1",
        "status": "FAIL_RECEIVED_NATIVE56_OWNER_FINALIZATION_WITNESS",
        "error": "bounded original result exceeded16KiB; no partial PASS",
        "originalResultBytes": len(wire), "runtimeAcceptance": False,
    }) + b"\n"
sys.stdout.write(wire.decode("ascii"))
sys.stdout.flush()
checkpoint()
raise SystemExit(exit_code)
