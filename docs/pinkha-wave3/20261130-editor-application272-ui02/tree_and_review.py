"""Create a finite source-only namespace inverse and review; never create refs."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parent
PREFIX = "Tools/PinkhaCurrentProductEditor"
base = json.loads((ROOT / "primary-namespace.json").read_text())
selected = json.loads((ROOT / "selected-tree-elements.json").read_text())
inverse = json.loads((ROOT / "full-source-inverse.json").read_text())
old = {row["path"]: {"mode": row["mode"], "type": row["type"], "sha": row["sha"]}
       for row in base["tree"]["tree"] if row["type"] != "tree"}
assert len(old) == 41 and base["tree"]["truncated"] is False
new = {key: dict(value) for key, value in old.items()}
for pair in inverse["pairs"]:
    path = pair["path"].removeprefix(PREFIX + "/")
    assert old[path] == {"mode": pair["modeBefore"], "type": "blob", "sha": pair["before"]["gitBlob"]}
    new[path] = {"mode": pair["modeAfter"], "type": "blob", "sha": pair["after"]["gitBlob"]}

def tree(rows):
    nested = {}
    for path, row in rows.items():
        node = nested
        parts = path.split("/")
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        assert parts[-1] not in node
        node[parts[-1]] = row
    def encode(node):
        rows = []
        for name, value in node.items():
            is_tree = "sha" not in value
            row = {"mode": "40000", "sha": encode(value)} if is_tree else value
            rows.append((name + ("/" if is_tree else ""), name, row))
        raw = b"".join(row["mode"].encode() + b" " + name.encode() + b"\0" + bytes.fromhex(row["sha"])
                       for _, name, row in sorted(rows))
        return hashlib.sha1(b"tree " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    return encode(nested)

assert tree(old) == base["tree"]["sha"]
candidate = tree(new)
restored = {key: dict(value) for key, value in new.items()}
for pair in inverse["pairs"]:
    restored[pair["path"].removeprefix(PREFIX + "/")] = {"mode": pair["modeBefore"], "type": "blob", "sha": pair["before"]["gitBlob"]}
assert restored == old and tree(restored) == base["tree"]["sha"]
proof = {"schema": "pinkha-editor-application272-namespace-inverse-v1",
    "baseCommit": base["sourceCommit"], "baseRootTree": "d090555d7cd6676398b79932ce00470add554691",
    "namespace": PREFIX, "beforeTree": tree(old), "afterComputedTree": candidate,
    "inverseTree": tree(restored), "treeObjectCreated": False, "refsChanged": False,
    "beforeLeaves": len(old), "afterLeaves": len(new), "modifiedLeaves": len(selected),
    "unchangedLeaves": len(old) - len(selected), "allModesRetained": True,
    "wholeNamespaceForwardAndInverse": True, "sourceRows": selected}
(ROOT / "namespace-inverse-proof.json").write_text(json.dumps(proof, indent=2) + "\n")

review = {
    "schema": "pinkha-editor-application272-source-review-v1",
    "status": "SOURCE_PREPARED_NOT_EXECUTED", "baseCommit": base["sourceCommit"],
    "selectedOperationalPaths": 10, "wholeInverseSpans": inverse["spliceCount"],
    "sourcePurpose": "Consume one future genuine full Application 27.2 App/UI product with the original editor four; preserve the separate packages-v1 route",
    "findingsAndChanges": [
        {"finding": "Environment selected the historical Xcode_27.app before authenticating the Application request",
         "change": "Keep host/account/workflow admission first, defer only the physical developer path, authenticate the exact request and sixteen controls, then bind either original packages-v1 Xcode27.0 or explicit Application27.2 before root creation/download/children",
         "paths": [PREFIX + "/hosted_editor_context.py", PREFIX + "/run_hosted_current_editor.py"]},
        {"finding": "Owned command environment and actual_toolchain were restricted to historical 27A266a App provenance",
         "change": "Use only the authenticated mode-specific physical developer path; Application probes match literal currentToolchain originals, actual App Info.plist and live SDK build. Keep all original queries, timeouts and the complete simulator inventory/selection tail",
         "path": PREFIX + "/hosted_editor_runtime.py"},
        {"finding": "The generated Swift source-provenance gate equated its original 27.0 compiler to the new full-App compiler",
         "change": "Copy Apple's exact reviewed Application-only native_and_generated branch 55d350; retain historical 27.0 source/typecheck origins and require current same-run 27.2 toolchain evidence. The original legacy equality remains under else",
         "path": PREFIX + "/current_editor_admission.py"},
        {"finding": "Original Consumer.wave calls Torah before_ui, which invokes hosted startup's whole Stage1 old-hash and append inverse. UI02's current source would therefore be rejected after initial product admission",
         "change": "Bind an isolated startup namespace once to the actual admitted Application commit. Authenticate whole current Stage1 8f1c, reverse only its exact eleven reviewed spans in memory, then apply all old whole/prefix/suffix preservation checks. Current fixture bytes are never rewritten. Legacy witness map and default path remain exact",
         "paths": [PREFIX + "/hosted_editor_startup.py", PREFIX + "/hosted_editor_profile.py"],
         "originalConsumer": "6ba7474ccfb62bbae01b4a27a5dd39338ff7660d",
         "originalTorahStartupConsumer": "f899a549f68dfdfde0263484c44f0e18e48d6390",
         "originalUI02Inverse": "64b299fd2377e9051277e9e2e3c1ad9f7a89fc4c"},
        {"finding": "Startup is also an exact five-row external loader input",
         "change": "Follow only its bytes/SHA/Git row, the single external-manifest digest in Originals.__init__, and actual startup digest in RuntimeBindings. Preserve four external original rows, all loaders/projections and every original Consumer method",
         "paths": [PREFIX + "/external_sources.json", PREFIX + "/hosted_editor_originals.py"]},
    ],
    "sharedDependencies": {
        "applicationAdmission": "9612e8076847075914d1ba6332e3f8afff5680b0",
        "stageCustody": "db690e00c67ff5a4275223c3de84f25710710cfd",
        "nativeBranch": "55d3502b8123edc468e6fa32d05e131295dd6416",
        "producerCaller": "6dfcc96ff0ceeb2650a96f664fd60695f04e81c9",
        "producerGeneratedSourceReader": "ff2a763cb5380af894a8e3543e4a09522388c17e",
        "producerApplicationInputReader": "d82f216013eabf51c275fa38e5ecde51e914f0c3",
        "producerAndSharedOwner": "/root/apple_release; Root integrates; no edits here",
        "currentApplicationPhysicalSourceFullGraphAndSixStageCopiesMandatory": True,
    },
    "unchangedScope": {
        "editorSelectors": json.loads((ROOT / "after" / PREFIX / "requests/current-editor.application.inactive.json").read_text())["selection"],
        "families": ["iphone", "ipad"], "languages": ["en", "he"], "appearances": ["light", "dark"],
        "perFamily": "Two sequential jobs, each two cells; one original preparation plus four UI methods per cell",
        "phaseSecondsPerJob": 14400, "cleanupSecondsPerJob": 600, "aggregateSecondsPerFamily": 30000,
        "maximumCommandsPerJob": 128, "maximumCommandsPerFamily": 256,
        "originalTimeBudgets": {"allOriginalChildTimeoutsUnchanged": True, "UIMethod": 300, "fourUIMethodTotal": 1200},
        "runtime": "The original explicit available iOS27.0 runtime supporting ordinary iPhone and iPad; independent of the new SDK version",
        "productMaterializer": "308fefe28e252aa80f571f12550d987c4f5b977f; whole unchanged",
        "descriptorBinder": "ce0971472c24c526eb2bc3a0920c5045c09827b9; whole unchanged",
        "originalCommandOwner": "84d83377bf23fa25e7b4cd598bcf3a6fd9159187; whole unchanged",
        "workflow": "a8406be38d2d9512faed8c56dc8cd21e8dba6cfc; inactive registration file unchanged",
        "compiledSourceCounts": {"native": 64, "ui": 10},
        "sharedCommonNativeUIAndMiniAppsSourcesEdited": False,
    },
    "activationPrerequisites": [
        "Root installs all ten exact paths together with Apple's shared9612/stagedb690 pair; no mixed control hashes",
        "Root binds a genuine successful full Application6df/ff2a/d82f App and complete UI artifact pair, whole original provider/command/source/native/SDK/fullgraph/compiler/product custody and all six distinct stage copies",
        "Actual compiled fixture source includes exact current UI02 Stage1 and required29 module roots; original64native/10UI membership and both real descriptors stay mandatory",
        "Actual currentToolchain and live probes match; original iOS27.0 simulator must actually exist and support both ordinary families, without installing or aliasing a runtime",
        "Actual artifact and allocated-product sizes plus explicit simulator/result/private-witness budgets satisfy unchanged fresh memory/disk/time admission",
        "Root alone registers the inactive workflow and separately binds one family/window; every request remains ready=false here",
    ],
    "claimLimits": {
        "mechanicalWholeSourceAndStage1Inverse": "PASS",
        "candidateImports": "NOT_RUN", "AST": "NOT_RUN", "newBoundaryTests": "NOT_AUTHORED_OR_EXECUTED",
        "actualEditorUI": "NOT_RUN", "AppProduct": None, "UIProduct": None,
        "originalEditor11AndApplication5Replayed": False, "current27_2TestAcceptanceClaimed": False,
        "historical27_0TypecheckRecredited": False,
        "MiniAppsCompanionOrACKOrAnyCRUDClaimed": False,
        "physicalDeviceCloudPerformanceOrVisualReviewClaimed": False,
    },
}
(ROOT / "source-review.json").write_text(json.dumps(review, indent=2) + "\n")
print(json.dumps({"beforeTree": proof["beforeTree"], "afterComputedTree": candidate,
                  "inverseTree": proof["inverseTree"], "unchangedLeaves": proof["unchangedLeaves"]}))
