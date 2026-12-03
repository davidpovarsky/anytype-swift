"""Exact current test source and original selected declaration views.

Restoration exists only in memory for the original parser. The original full
current Swift file is the sole compiled and enumerated input. All selected test
method bodies are byte-equal; current helper additions are explicitly retained.
"""
from pathlib import Path
from context import require, stable, sha, git_blob, decode, PREFIX, MIB

class TestSourceLineage:
    def __init__(self, controls, specification, pulse):
        self.pulse = pulse
        pin = specification["accountTestSourceLineage"]
        raw = stable(Path(controls)/"Tools/PinkhaDualEngineRuntime/hosted_application_account_runtime/test-source-lineage.json",pin,pulse,4*MIB)
        require(git_blob(raw)==pin["gitBlob"],"Whole current test-source lineage changed")
        self.spec = decode(raw)
        require(self.spec["schema"]=="pinkha-current-component-test-source-lineage-v1"
                and self.spec["compilerInputsRewritten"] is False
                and self.spec["runtimeTestsExecuted"]==0,"Exact source-only lineage required")
        self.rows = self.spec["rows"]
        self.observations = {}

    def current_hash(self, name, legacy):
        if name not in self.rows:
            return legacy
        row=self.rows[name]
        require(row["before"]["sha256"]==legacy,"Lineage does not restore the selected original input")
        return row["after"]["sha256"]

    def declaration_view(self, source, name, legacy):
        path=Path(source)/name
        if name not in self.rows:
            raw=path.read_bytes()
            require(sha(raw)==legacy,"Original whole declaration source differs")
            return raw
        row=self.rows[name]
        require(row["before"]["sha256"]==legacy,"Exact original declaration preimage required")
        raw=stable(path,row["after"],self.pulse,2*MIB)
        require(git_blob(raw)==row["after"]["gitBlob"],"Whole current test input Git body differs")
        previous=len(raw); restored=raw
        for op in reversed(row["operations"]):
            start,count=op["afterOffset"],op["afterBytes"]
            require(type(start) is int and type(count) is int and 0<=start<=start+count<=previous,
                    "Invalid/overlapping declaration-only inverse")
            before=op["beforeUTF8"].encode()
            require(sha(restored[start:start+count])==op["afterSHA256"] and sha(before)==op["beforeSHA256"],
                    "Whole exact source inverse span differs")
            restored=restored[:start]+before+restored[start+count:]
            previous=start
        require(len(restored)==row["before"]["bytes"] and sha(restored)==row["before"]["sha256"]
                and git_blob(restored)==row["before"]["gitBlob"],"Current input does not restore its complete original")
        for name_,span in row["selectedMethodSpans"].items():
            old=restored[span["beforeOffset"]:span["beforeOffset"]+span["bytes"]]
            actual=raw[span["afterOffset"]:span["afterOffset"]+span["bytes"]]
            require(old==actual and sha(old)==span["sha256"],"Original selected test body changed: "+name_)
        require(row["selectedMethodSpans"],"Complete selected method body preservation proof required")
        self.observations[name]={"before":row["before"],"after":row["after"],
            "selectedMethodBodies":row["selectedMethodSpans"],"explicitCurrentFixtureChanges":row["fixtureChanges"],
            "declarationViewOnly":True,"currentCompiledSourceUnchanged":True}
        return restored
