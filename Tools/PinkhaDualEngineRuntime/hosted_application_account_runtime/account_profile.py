"""Original selectors/assertions with an explicit current Application witness.

Legacy modules are loaded unchanged by the original Core22 loader. Separate
private profile namespaces replace only the receipt/source qualification seam.
No Swift source is copied, projected into a compiler input or rewritten.
"""
from __future__ import annotations
import ast
import copy
import hashlib
from pathlib import Path
import re
import sys
import types
from context import require, checked_source, source_module, sha, MIB
import compiler_witness
from account_lineage import TestSourceLineage

CORE = "Tools/CurrentAppleValidation/combined_heart_semantics/wave2/native-renderer-hosted/native_core_hosted_profile.py"
HOST = "Tools/CurrentAppleValidation/combined_heart_semantics/wave2/native-renderer-hosted/combined_host_acceptance_app15.py"
RTL = "Tools/CurrentAppleValidation/combined_heart_semantics/wave2/rtl-current-editor-profile/rtl_hosted_profile.py"
RENDERER_PROFILE = "Tools/PinkhaDualEngineRuntime/hosted_core24/profile.json"
RENDERER_BINDING = "Tools/PinkhaDualEngineRuntime/hosted_core24/profile_binding.py"

class OwnedSourceQuery:
    """Original RTL's single exact tracked-file query through the actual owner."""
    def __init__(self, commands, source):
        self.commands, self.source, self.count = commands, Path(source), 0
    def check_output(self, argv):
        require(list(argv) == ["git", "-C", str(self.source), "ls-files", "-z"],
                "Only the unchanged original RTL tracked-file query is permitted")
        self.count += 1
        log, _ = self.commands.run(list(argv), "rtl-source-tracked-" + str(self.count), 60)
        return Path(log).read_bytes()

class LaneValidators:
    """Keep the original validator instance and exact contract throughout a lane."""
    def __init__(self, bindings, lane):
        self.bindings, self.lane = bindings, lane
        self.contract = bindings.qualify(lane)
        self.initial = copy.deepcopy(self.contract)
        if bindings.kind in ("core13", "core24"):
            self.original = bindings.rtl if lane == "rtl-hosted" else bindings.profile.validators(lane)
        else:
            self.original = bindings.profile.validators(bindings.originals, lane,
                source_commit=bindings.current["receipt"]["sourceCommit"],
                native_compilation_proof=bindings.native_pin)
            require(type(self.original) is bindings.profile.CompilerQualifiedProfile
                    and self.original.contract == self.contract, "Same original component validator instance required")
        self.enumerated = False
    def check(self, contract=None):
        require(self.bindings.commands.is_open and self.contract == self.initial
                and (contract is None or contract is self.contract), "Same unchanged qualified lane contract required")
        require(self.bindings.qualify(self.lane) == self.initial, "Original selected source/compiler evidence changed")
    def invocation_selectors(self, selectors, contract):
        self.check(contract)
        if self.bindings.kind in ("core13", "core24"):
            module = self.bindings.rtl if self.lane == "rtl-hosted" else self.bindings.profile
            return module.invocation_selectors(selectors, contract)
        return self.original.invocation_selectors(selectors)
    def validate_enumeration(self, payload, contract):
        self.check(contract)
        require(not self.enumerated, "One actual enumeration per original validator instance")
        if self.bindings.kind in ("core13", "core24"):
            result = self.original.validate_enumeration(payload, contract)
        else:
            result = self.original.validate_enumeration(payload)
        self.enumerated = True
        return result
    def validate_results(self, summary, tree, udid):
        self.check()
        require(self.enumerated, "Actual same-instance enumeration must precede original result validation")
        return self.original.validate_results(summary, tree, udid)

class ApplicationBindings:
    def __init__(self, originals, controls, specification, kind, current, commands, current_support, shared, binder):
        self.originals, self.controls, self.specification = originals, Path(controls), specification
        require(kind == "account-runtime", "Only original AccountRuntime4/5 is admitted")
        self.kind, self.current, self.commands = kind, current, commands
        self.scope = specification["profiles"][kind]
        self.HOSTED_LANES = frozenset(self.scope["lanes"])
        self.native_pin = current["receipt"]["compilerInputRetention"]["native"]
        self.current_support, self.instances = current_support, {}
        self.lineage = TestSourceLineage(controls, specification, current["pulse"])
        self.modules = []
        self.proof = {"schema": "pinkha-current-application-original-component-binding-v1", "cohort": kind,
            "legacyProfileModulesModified": False, "swiftCompilerInputsModified": False,
            "currentReceiptSchema": "pinkha-hosted-actual-compiler-input-originals-v1",
            "oldReceiptSchemaSynthesized": False, "originalValidatorMethodsChanged": False,
            "sourceDeclarationAdapter": "EXPLICIT_CURRENT_SUPPORT_AND_RETAINED_COMPILER_ORIGINALS",
            "testsExecuted": 0}
        if kind in ("core13", "core24"):
            self._core_profiles()
        else:
            path = self.scope["profileDirectory"] + "/profile.py"
            self.profile = self._module(path, "profile", {
                "declared_contract": self.component_declared,
                "source_contract": self.component_source_contract})
            self.original_fixed_contract = self.profile.fixed_contract
            self.profile.fixed_contract = self.current_fixed_contract
            self.rtl = None
        self.original_source_witnesses = {}
        for lane in self.scope["lanes"]:
            declared = self.declared(lane)
            for name, digest in declared["source_hashes"].items():
                require(name not in self.original_source_witnesses or self.original_source_witnesses[name] == digest,
                        "Overlapping original sources disagree")
                self.original_source_witnesses[name] = digest
        require(self.original_source_witnesses == current["contract"]["componentSourceWitnesses"],
                "The complete selected original source set differs from admitted products")
        self.proof["currentSourceLineage"] = copy.deepcopy(self.lineage.observations)
        self._host(shared, binder)

    def _module(self, path, suffix, replacements):
        name = "current_application_" + self.kind.replace("-", "_") + "_" + suffix
        module = source_module(self.controls, path, self.specification, name, self.current["pulse"], replacements)
        self.modules.append((name, module))
        return module

    def _core_profiles(self):
        self.profile = self._module(CORE, "core", {"declared_contract": self.core_declared,
                                                    "source_contract": self.core_source_contract})
        self.renderer_spec = __import__("json").loads(checked_source(self.controls, RENDERER_PROFILE, self.specification))
        require(self.renderer_spec["expectedMethods"] == 24 and self.renderer_spec["expectedCases"] == 28
                and self.renderer_spec["runtimeReady"] is False, "Original complete Renderer5 source proof required")
        self.profile.SUITES = copy.deepcopy(self.originals.native_core.SUITES)
        self.profile.PROFILES = copy.deepcopy(self.originals.native_core.PROFILES)
        renderer = "AnyNativeTextRendererTests"
        self.profile.SUITES[renderer]["source_sha256"] = self.lineage.current_hash(
            self.renderer_spec["sourcePath"], self.renderer_spec["source"]["sha256"])
        if self.kind == "core24":
            self.profile.SUITES[renderer]["methods"].update({name: self.profile.single() for name in self.renderer_spec["addedMethods"]})
            self.profile.PROFILES["native-renderer-hosted"] = {"suite": renderer, "methods": 5, "cases": 5}
        raw = checked_source(self.controls, RENDERER_BINDING, self.specification)
        tree = ast.parse(raw)
        cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "RuntimeBindings")
        method = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == "declared_contract")
        node = copy.deepcopy(method)
        namespace = {"__builtins__": __builtins__, "Path": Path, "hashlib": hashlib, "re": re, "require": require,
            "physical_raw": lambda p: self.lineage.declaration_view(self.originals.source,
                self.renderer_spec["sourcePath"],self.renderer_spec["source"]["sha256"])
                if Path(p)==self.originals.source/self.renderer_spec["sourcePath"] else checked_regular(p),
            "RENDERER_PATH": self.renderer_spec["sourcePath"],
            "RENDERER": renderer, "ORIGINAL_METHODS": tuple(self.renderer_spec["originalMethods"]),
            "ADDED_METHODS": tuple(self.renderer_spec["addedMethods"])}
        exec(compile(ast.fix_missing_locations(ast.Module(body=[node], type_ignores=[])), str(self.controls/RENDERER_BINDING), "exec"), namespace)
        self.renderer_declaration = namespace["declared_contract"]
        self.renderer_context = types.SimpleNamespace(originals=self.originals, specification=self.renderer_spec, profile=self.profile)
        self.rtl = self._module(RTL, "rtl", {"source_contract": self.rtl_source_contract})
        old = copy.deepcopy(self.rtl.PRODUCT_SOURCES)
        require(set(self.current_support) == set(old), "Every original RTL implementation dependency needs a current binding")
        self.rtl.PRODUCT_SOURCES = {k:v["sha256"] for k,v in self.current_support.items()}
        self.rtl.subprocess = OwnedSourceQuery(self.commands, self.originals.source)
        self.rtl_historical_support = old
        self.proof["rendererSourcePolicy"] = {"wholeCurrentSource": self.renderer_spec["source"],
            "originalPrefix": self.renderer_spec["originalSource"], "exactAppend": self.renderer_spec["append"],
            "selectedRendererMethods": self.profile.PROFILES["native-renderer-hosted"]["methods"],
            "wholeOriginalRenderer3Claimed": False}

    def core_declared(self, source, lane):
        require(Path(source) == self.originals.source, "Exact independent source checkout required")
        if lane != "native-renderer-hosted":
            return self.originals.native_core.declared_contract(source, lane)
        return self.renderer_declaration(self.renderer_context, source, lane)

    def current_fixed_contract(self, lane):
        value = self.original_fixed_contract(lane)
        return dict(value, source_hashes={name:self.lineage.current_hash(name,digest)
                                         for name,digest in value["source_hashes"].items()})

    def component_declared(self, originals, lane):
        require(originals is self.originals and lane in self.HOSTED_LANES, "Exact original loader/lane required")
        m = self.profile
        m._originals(originals)
        profile, inverse = m._profile()
        selected = profile["lanes"][lane]
        key, source = selected["source"], profile["sources"][selected["source"]]
        raw = self.lineage.declaration_view(originals.source,source["path"],source["sha256"])
        require(len(raw) == source["bytes"] and sha(raw) == source["sha256"], "Whole original test source changed")
        restored = m._reverse_source(raw, inverse["sources"][key], source)
        require(key == "account", "One original Account test source is required")
        complete, projection = m._account_declarations(originals, raw, source)
        require(complete == source["completeDeclarations"], "Complete original declaration inventory differs")
        methods = selected["methods"]
        require({n:complete[n] for n in methods} == methods and len(methods) == selected["expectedMethods"]
                and sum(v["case_count"] for v in methods.values()) == selected["declaredCases"],
                "Original methods and literal argument cases differ")
        support = compiler_witness.support(self.current, originals.source, self.current_support,
            profile.get("supportSources", {}), self.current["pulse"])
        originals.unchanged()
        return dict(m.fixed_contract(lane), phase="SOURCE_DECLARATIONS_ONLY", complete_declarations=len(complete),
            source_inverse=restored, declaration_projection=projection, currentApplicationSupport=support,
            currentTestSourceLineage=copy.deepcopy(self.lineage.observations.get(source["path"])))

    def declared(self, lane):
        require(self.commands.is_open, "Unresolved owner closes source/qualification admission")
        if self.kind in ("core13", "core24"):
            if lane == "rtl-hosted":
                value = self.rtl.declared_contract(self.originals.source)
                return dict(value, currentApplicationSupport=compiler_witness.support(self.current, self.originals.source,
                    self.current_support, self.rtl_historical_support, self.current["pulse"]))
            return self.core_declared(self.originals.source, lane)
        return self.component_declared(self.originals, lane)

    def qualify(self, lane):
        contract = self.declared(lane)
        proof = compiler_witness.verify(self.current, self.originals.source, contract["source_hashes"],
            self.current["receipt"]["sourceCommit"], self.native_pin, self.current["pulse"])
        result = dict(contract, source_commit=proof["source_commit"], native_compilation_proof=copy.deepcopy(self.native_pin),
            actual_native_compiler_witnesses=proof["actual_native_compiler_witnesses"],
            witness_validator_sha256=proof["witness_validator_sha256"], currentApplicationCompilerWitness=proof,
            hosted_original_source_directly_compiled=True, tests_executed=0)
        if self.kind not in ("core13", "core24"):
            result["phase"] = "SOURCE_AND_COMPILER_WITNESS_QUALIFIED"
        return result

    def core_source_contract(self, source, lane, *, source_commit, native_compilation_proof, rtl_profile_path):
        require(Path(source) == self.originals.source and source_commit == self.current["receipt"]["sourceCommit"]
                and native_compilation_proof == self.native_pin and Path(rtl_profile_path) == self.originals.source/RTL,
                "Exact authentic current compiler binding required")
        return self.qualify(lane)
    def rtl_source_contract(self, source, *, source_commit, native_compilation_proof):
        require(Path(source) == self.originals.source and source_commit == self.current["receipt"]["sourceCommit"]
                and native_compilation_proof == self.native_pin, "Exact current RTL compiler binding required")
        return self.qualify("rtl-hosted")
    def component_source_contract(self, originals, lane, *, source_commit, native_compilation_proof):
        require(originals is self.originals and source_commit == self.current["receipt"]["sourceCommit"]
                and native_compilation_proof == self.native_pin, "Exact current original component binding required")
        return self.qualify(lane)

    def source_contract(self, lane, *, source_commit, native_compilation_proof):
        require(lane in self.HOSTED_LANES and source_commit == self.current["receipt"]["sourceCommit"]
                and native_compilation_proof == self.native_pin, "An existing lane cannot adopt another compiler receipt")
        if lane not in self.instances:
            self.instances[lane] = LaneValidators(self, lane)
        else:
            self.instances[lane].check()
        return self.instances[lane].contract
    def validators(self, lane):
        require(lane in self.instances, "Current source/compiler qualification must precede callbacks")
        self.instances[lane].check()
        return self.instances[lane]
    def invocation_selectors(self, selectors, contract):
        require(contract.get("kind") in self.instances, "Exact admitted lane contract required")
        return self.instances[contract["kind"]].invocation_selectors(selectors, contract)

    def _host(self, shared, binder):
        bindings = {"shared": shared, "native_core": self, "NATIVE": "AnytypeTests",
                    "UI": "PinkhaStage1AcceptanceUITests", "SUPPORT": Path("Library/Application Support")}
        for name in ("require", "raw", "decode", "write", "write_bytes", "sha", "digest"):
            bindings[name] = getattr(self.originals.shared, name)
        self.host_functions = self.originals.selected("application_component_original_host_functions", HOST,
            ("invocation_selectors", "scoped_descriptor", "exact_enumeration", "host_validation_module"), bindings=bindings)
        bindings.update({n:getattr(self.host_functions,n) for n in
            ("invocation_selectors", "scoped_descriptor", "exact_enumeration", "host_validation_module")})
        self.host = self.originals.selected("application_component_original_consumer", HOST, ("Consumer",),
            methods=("__init__", "command", "container", "installed", "create", "appearance", "stage", "preserve"), bindings=bindings)
    def close(self):
        for name,module in reversed(self.modules):
            if sys.modules.get(name) is module:
                del sys.modules[name]

def checked_regular(path):
    path = Path(path)
    require(path.is_absolute() and path.resolve() == path and path.is_file() and not path.is_symlink(),
            "Original exact physical renderer input required")
    return path.read_bytes()
