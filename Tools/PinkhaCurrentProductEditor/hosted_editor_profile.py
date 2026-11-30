"""Current hosted App origin binding for the unchanged original editor four.

This is a new admission view over exact current App receipts. Historical warm
receipts and old native acceptance are not translated or promoted.
"""
from pathlib import Path
import hashlib
from hosted_editor_originals import require

LANES = ("editor",)

class UnselectedRoute:
    """An unreachable original non-editor dependency cannot start another lane."""
    def __getattr__(self, name):
        raise ValueError("This finite consumer does not select the original non-editor helper: " + name)


class BoundSourceQueries:
    """Only the originals' two exact read-only Git shapes, under owned60s custody.

    This object is scoped to the two newly loaded original profile namespaces.
    It does not monkeypatch the process-global subprocess module. Original
    focus/startup validator bodies and returned source contracts remain exact.
    """
    def __init__(self, source, commands, originals):
        self.source, self.commands, self.originals = Path(source), commands, originals
        self.sequence = 0

    def check_output(self, argv, **kwargs):
        require(self.commands.is_open, "Unresolved original ownership blocks source witness queries")
        self.originals.unchanged()
        allowed = (["git", "-C", str(self.source), "ls-files", "-z"],
                   ["git", "-C", str(self.source), "rev-parse", "HEAD"])
        require(list(argv) in allowed and set(kwargs) <= {"timeout"}
                and (not kwargs or kwargs["timeout"] == 60),
                "Only the two original finite source query shapes are admitted")
        self.sequence += 1
        path, _ = self.commands.run(list(argv), "original-source-query-" + str(self.sequence), 60)
        return self.originals.shared.raw(path)


class RuntimeBindings:
    def __init__(self, originals, commands, current, selection, hosted_context, products):
        self.originals, self.commands, self.current = originals, commands, current
        self.selection = selection
        self.hosted_context = dict(hosted_context)
        self.source_bytes = {}
        self.command_gate()
        originals.install_runtime(commands, products)
        source_mode = current["contract"]["app"].get("sourceMode", "packages-v1")
        require(source_mode in ("packages-v1", "application-v1")
                and hosted_context["sourceMode"] == source_mode,
                "Startup source mode must match the already admitted product")
        if source_mode == "application-v1":
            originals.startup_profile.bind_application_source(current["receipt"]["sourceCommit"])
        self.host = originals.host
        for pin in selection["sources"]:
            self._source(pin)
        editor = originals.wave15.LANES["editor"]
        methods = [editor["suite"] + "/" + name for name in editor["methods"]]
        methods.append("PinkhaStage1AcceptanceUITests/testUnifiedEngineSwitchRetainsHeartDocumentAndColdReopen")
        require(["PinkhaStage1AcceptanceUITests/" + name for name in methods] == selection["selectors"]
                and "AnytypeTests/" + editor["preparation"] + "()" == selection["preparationSelector"]
                and editor["fixture"] == selection["fixture"],
                "Original editor preparation/fixture/first-three-plus-switch differs")
        budget = originals.carriers.selection_time_budget("PinkhaStage1AcceptanceUITests", methods)
        require(selection["uiTimeBudget"] == {"default_seconds": 300, "maximum_seconds": 300, "total_method_seconds": 1200}
                and all(budget[key] == value for key, value in selection["uiTimeBudget"].items())
                and budget["default_seconds"] == budget["maximum_seconds"] == 300
                and budget["total_method_seconds"] == 1200, "Original editor time allowance differs")
        self.proof = {
            "schema": "pinkha-current-hosted-editor-original-runtime-binding-v1",
            "actualAppReceipt": current["contract"]["app"]["receipt"],
            "actualCompilerInputs": current["receipt"]["compilerInputRetention"],
            "sourceCommit": current["receipt"]["sourceCommit"],
            "sourceTree": current["receipt"]["sourceTree"],
            "currentAppInputAdmission": current["proof"],
            "requiredCompilerSources": {role: current["proof"]["compilerInputs"][role]["requiredSources"]
                                        for role in ("native", "ui")},
            "editorPreparationMethods": 1, "editorUIMethods": 4,
            "originalMacStartupProfileSHA256": "6960a4f74aa6b582e783addf358cc1806728dffd520483336c877e473b63aeb9",
            "hostedStartupProfileSHA256": "e45c8403a4d6e473aea674f2c35d6037bec8f7f34707ee04640f136bbee86601",
            "startupConsumerSHA256": "1cd58739742768bb8863c49797c1035292796c1cf7ab6de0e928a90be5bf95a6",
            "UIBudget": budget, "visualReview": "PENDING",
            "historicalWarmReceiptAdapted": False, "historicalFixtureReused": False,
            "testsExecutedByBinding": 0}

    def command_gate(self):
        require(self.commands.is_open, "Unresolved original ownership blocks editor admission")
        self.originals.unchanged()

    def _source(self, pin):
        relative = pin["path"]
        path = self.originals.source / relative
        require(path.is_file() and not path.is_symlink() and path.resolve() == path,
                "Exact physical original editor source required")
        data = path.read_bytes()
        expected = {"bytes": pin["bytes"], "sha256": pin["sha256"]}
        require(len(data) == pin["bytes"] and hashlib.sha256(data).hexdigest() == pin["sha256"]
                and self.current["before"]["files"].get(relative) == expected
                and self.current["effective"]["files"].get(relative) == expected,
                "Original editor source differs from actual current compiler source")
        self.source_bytes[relative] = data

    def unchanged(self):
        self.originals.unchanged()
        for relative, before in self.source_bytes.items():
            path = self.originals.source / relative
            require(path.resolve() == path and not path.is_symlink() and path.read_bytes() == before,
                    "An actual compiled editor source changed: " + relative)
        self.current["custody"].recheck()

    def startup_admission(self, settings, binding, contract_ref):
        self.command_gate()
        require(binding["sourceSHA"] == self.current["receipt"]["sourceCommit"]
                and settings["sourceRoot"] == str(self.originals.source),
                "Startup source differs from the admitted current product")
        return {
            "schema": "pinkha-combined-host-acceptance-admission-v1",
            "executionEnvironment": "GitHub-Actions-owned-current-product",
            "hostedOwner": self.hosted_context,
            "hostedOwnerSHA256": hashlib.sha256(__import__("json").dumps(self.hosted_context, sort_keys=True,
                separators=(",", ":")).encode()).hexdigest(),
            "sourceCommit": binding["sourceSHA"], **settings,
            "admissionScope": "CURRENT_HOSTED_PRODUCT_AND_HOSTED_EDITOR_ORIGINAL_STARTUP_VIEW",
            "actualCurrentProductContract": contract_ref,
            "actualAppReceipt": self.current["contract"]["app"]["receipt"],
            "actualCurrentProductAdmission": self.current["proof"],
            "nativeSourceManifestSHA256": "49d16088d17372efa88a26c6415013e65fdc6dd8932331bf42c606fa81d73b35",
            "historicalWarmReceiptAdapted": False, "historicalFixtureReused": False,
            "preparationAcceptedByThisView": False, "visualReview": "PENDING"}
