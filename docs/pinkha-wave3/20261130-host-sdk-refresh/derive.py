import ast
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
splices = []


def change(name, body, old, new):
    assert body.count(old) == 1, (name, old[:160], body.count(old))
    at = body.index(old)
    splices.append({"file": name, "byteOffset": len(body[:at].encode()), "before": old, "after": new})
    return body[:at] + new + body[at + len(old):]


controller = (ROOT / "before/controller.py").read_text()
controller = change("controller.py", controller,
    'FAILED_COMPANION_TREE = "3b9d810aa94619e679911d0cf54eee212a8d1ec5"\n',
    'FAILED_COMPANION_TREE = "3b9d810aa94619e679911d0cf54eee212a8d1ec5"\n'
    'FAILED_HOST_REFRESH = "48a0f040c6fa9c63c6c81946dee8586da55b3339"\n'
    'FAILED_HOST_REFRESH_TREE = "61b2df3697b4445570d6b6a6b5222be0d71e257f"\n')
controller = change("controller.py", controller,
    'require(os.environ.get("HOST_PROOF_MODE") == HOST_REUSE_MODE\n'
    '            and os.environ.get("HOST_PROOF_RUN_ID") == HOST_REUSE_RUN',
    'require(os.environ.get("HOST_PROOF_MODE") == "host191-composition-v1"\n'
    '            and not os.environ.get("HOST_PROOF_RUN_ID")')
controller = change("controller.py", controller,
    '"Only explicit original Host191/preparation and unmodified-five reuse is allowed; paired requires current execution"',
    '"Fresh original Host191 is required; only unchanged foreground/unmodified-five evidence may be reused"')
controller = change("controller.py", controller,
    '    return value\n\n\ndef fixed_sources(',
    '    refresh = original.module(ROOT / PREPARATION_REUSE_HELPER, "current_host_refresh_policy")\n'
    '    refresh.host_refresh_policy(value)\n'
    '    return value\n\n\ndef fixed_sources(')

start = controller.index('def head_scope(')
end = controller.index('\n\ndef current_inputs(', start)
head = controller[start:end]
tree = ast.parse(head)
call = next(x for x in ast.walk(tree) if isinstance(x, ast.Call) and isinstance(x.func, ast.Attribute)
            and x.func.attr == 'run' and x.args and isinstance(x.args[0], ast.List))
old_args = ast.literal_eval(call.args[0])
assert old_args[:2] == ['git', 'rev-parse'] and len(old_args) == 36
new_args = old_args[:2] + ['HEAD', 'HEAD^{tree}'] + ['HEAD^1' + x[4:] for x in old_args[2:]]
lines = head.splitlines(keepends=True)
arg = call.args[0]
a = sum(map(len, lines[:arg.lineno - 1])) + arg.col_offset
b = sum(map(len, lines[:arg.end_lineno - 1])) + arg.end_col_offset
new_head = head[:a] + repr(new_args) + head[b:]
new_head = new_head.replace('require(len(identities) == 34, "The current validator child and all sixteen exact ancestor generations are required")',
    'require(len(identities) == 36, "The current Host child and all seventeen exact ancestor generations are required")\n'
    '    refresh_head, identities = identities[:2], identities[2:]\n'
    '    require(refresh_head[0] == os.environ["GITHUB_SHA"]\n'
    '            and identities[:2] == [FAILED_HOST_REFRESH, FAILED_HOST_REFRESH_TREE],\n'
    '            "The actual fresh Host source must be the exact direct child of failed48")')
new_head = new_head.replace('shared_head[0] == os.environ["GITHUB_SHA"]', 'shared_head[0] == FAILED_HOST_REFRESH')
new_head = new_head.replace('identities[16], shared_head[0]', 'identities[16], refresh_head[0]')
needle = '    require(not owner.run(["git", "status", "--porcelain", "--untracked-files=normal"],'
new_head = new_head.replace(needle,
    '    refresh_child = owner.run(["git", "diff", "--no-renames", "--name-status",\n'
    '                               FAILED_HOST_REFRESH, refresh_head[0]],\n'
    '                              "composition-exact-host-refresh-child", 30).read_text().splitlines()\n'
    '    require(len(refresh_child) == 4 and set(refresh_child) == {\n'
    '        "M\\t.github/workflows/validate-app-split.yml",\n'
    '        "M\\tScripts/ProductSplit/sdk_mini_composition.py",\n'
    '        "M\\tScripts/ProductSplit/sdk_mini_composition_inputs.json",\n'
    '        "M\\tScripts/Runtime/current_preparation_reuse.py"},\n'
    '        "Only the exact four control files may change in the direct48 Host refresh")\n' + needle)
new_head = new_head.replace('    return {**failed_companion, "commit": shared_head[0], "tree": shared_head[1],\n'
                           '            "parent": companion_head[0], "sharedAssistantPredecessor": failed_companion}',
    '    host_predecessor = {**failed_companion, "commit": shared_head[0], "tree": shared_head[1],\n'
    '                        "parent": companion_head[0], "sharedAssistantPredecessor": failed_companion}\n'
    '    return {**host_predecessor, "commit": refresh_head[0], "tree": refresh_head[1],\n'
    '            "parent": shared_head[0], "hostRefreshPredecessor": host_predecessor}')
controller = change("controller.py", controller, head, new_head)
controller = change("controller.py", controller, 'def restore_preparation(',
                    (ROOT / 'new/controller_functions.py').read_text() + 'def restore_preparation(')
controller = change("controller.py", controller,
    '    """Reinstall the exact published 5fa inputs, then admit its closed evidence."""',
    '    """Retain native19, generate original current Host199, then admit unrelated closed evidence."""')
controller = change("controller.py", controller,
    '    for name in ("RuntimeHostResources.zip", "host-metadata.json", "runtime-host.sha256"):\n'
    '        source = helper.original_path("runtime-host/" + name)\n'
    '        copy_original_file(original, owner, source, ROOT / "build/runtime-host" / name, 128 * 1024**2)\n'
    '    held_documents = []\n'
    '    with zipfile.ZipFile(ROOT / "build/runtime-host/RuntimeHostResources.zip") as host:',
    '    held_documents = []\n'
    '    # Historical packed Host bytes stay in original custody, never installed as current.\n'
    '    with zipfile.ZipFile(helper.original_path("runtime-host/RuntimeHostResources.zip")) as host:')
controller = change("controller.py", controller,
    '    for engine in ("expo", "nativescript"):\n'
    '        owner.run(["node", "Scripts/MiniApps/install-tooling.mjs", "--engine=" + engine, "--ignore-scripts"],\n'
    '                  "current-adoption-" + engine + "-tooling", 600)\n',
    '    # The original fresh Host producer below runs both exact tooling installs itself.\n')
controller = change("controller.py", controller,
    '    owner.run(["python3", "Scripts/SDK/native_artifacts.py", "install", "--catalog", str(catalog_path),\n'
    '               "--root", str(ROOT), "--cache", str(cache)], "original-current-catalog-install", 1200)',
    '    donor_catalog = catalog\n'
    '    catalog, host_refresh = refresh_host_support(\n'
    '        original, native, value, owner, evidence, private, donor_catalog, assets, cache)\n'
    '    owner.run(["python3", "Scripts/SDK/native_artifacts.py", "install", "--catalog", str(catalog_path),\n'
    '               "--root", str(ROOT), "--cache", str(cache)], "original-current-catalog-install", 1200)')
controller = change("controller.py", controller,
    '                cfg["originalMemberPins"]["runtime-host/RuntimeHostResources.zip"]["sha256"],\n'
    '            "Installed actual Host differs from the whole admitted preparation")',
    '                host_refresh["retainedExportCopy"]["sha256"],\n'
    '            "Installed actual Host differs from its fresh original generated/exported bytes")')
controller = change("controller.py", controller,
    '                    cfg["generatedSourceOutputs"][name] for name in generated_outputs),\n'
    '            "Every genuine generated/native input must exactly match the closed5fa preparation")',
    '                    cfg["generatedSourceOutputs"][name] for name in generated_outputs\n'
    '                    if name not in GENERATED_DOCUMENTS),\n'
    '            "Every non-document generated/native input must exactly match the closed5fa preparation")\n'
    '    current_documents = {name: {key: generated_outputs[name][key] for key in helper.IDENTITY_KEYS}\n'
    '                         for name in GENERATED_DOCUMENTS}')
controller = change("controller.py", controller,
    '        helper.original_json("app-split-evidence/composition-after-whole-source.json", cfg), cfg)\n'
    '    changes = owner.run(',
    '        helper.original_json("app-split-evidence/composition-after-whole-source.json", cfg), cfg,\n'
    '        generated_documents=current_documents)\n'
    '    changes = owner.run(')
controller = change("controller.py", controller,
    '         "originalCustody": custody, "sourceBeforeJoin": before_join, "sourceAfterJoin": after_join})',
    '         "originalCustody": custody, "sourceBeforeJoin": before_join, "sourceAfterJoin": after_join,\n'
    '         "currentHostRefresh": host_refresh, "currentPreparedDocuments": current_documents})')
controller = change("controller.py", controller,
    '    require(host_proof["status"] == "REUSED_VERIFIED_PASS" and\n'
    '            host_proof["preparationOrigin"] == origin and\n'
    '            host_proof["currentSourceCommit"] == identity["commit"] and\n'
    '            host_proof["executedCurrentHostTests"] is False,\n'
    '            "Current adoption did not qualify the original Host proof")',
    '    require(host_proof["status"] == "EXECUTED_PASS" and\n'
    '            host_proof["preparationOrigin"] == origin and\n'
    '            host_proof["currentSourceCommit"] == identity["commit"] and\n'
    '            host_proof["origin"]["runID"] == os.environ["GITHUB_RUN_ID"] and\n'
    '            host_proof["executedCurrentHostTests"] is True,\n'
    '            "Current admission did not qualify the genuine original fresh Host proof")')
controller = change("controller.py", controller,
    '    signatures = original.verify_native_signatures(owner, ROOT, catalog, "current-adopted-native-signatures")',
    '    require(sorted(row["target"] for row in catalog["artifacts"]\n'
    '            if (ROOT / row["installPath"] / "_CodeSignature/CodeResources").is_file()) ==\n'
    '            host_refresh["signedTargets"], "Exact original signed-root membership changed before verification")\n'
    '    signatures = original.verify_native_signatures(owner, ROOT, catalog, "current-adopted-native-signatures")')
controller = change("controller.py", controller,
    'admission["status"] == helper.STATUS and admission["currentSource"] == identity',
    'admission["status"] == "VERIFIED_CURRENT_HOST_REFRESH_AND_NATIVE_REUSE" and admission["currentSource"] == identity')
controller = change("controller.py", controller,
    '{"status": "VERIFIED_EXISTING_PUBLICATION_CURRENT_INSTALLATION",\n',
    '{"status": "VERIFIED_CURRENT_HOST_PUBLICATION_AND_NATIVE19_REUSE",\n')
controller = change("controller.py", controller,
    '         "frameworkConstructionRequested": False, "publicationExecutedHere": False,\n'
    '         "nativeCasesExecutedHere": 0, "currentPreparationAdmission": original.record(admission_path)})',
    '         "frameworkConstructionRequested": False, "publicationExecutedHere": True,\n'
    '         "currentHostRefresh": host_refresh,\n'
    '         "nativeCasesExecutedHere": 0, "currentPreparationAdmission": original.record(admission_path)})')
controller = change("controller.py", controller,
    '            "hostTests": admission["host"], "hostTestsExecutedHere": False,',
    '            "hostTests": admission["host"], "hostTestsExecutedHere": True,\n'
    '            "currentHostRefresh": host_refresh,')
controller = change("controller.py", controller,
    '            "completedAcceptanceReplayed": False, "hostMetadata": original.record(ROOT / "build/runtime-host/host-metadata.json"),',
    '            "unrelatedAcceptedSuitesReplayed": False, "currentSDKHostAcceptanceExecuted": True,\n'
    '            "hostMetadata": original.record(ROOT / "build/runtime-host/host-metadata.json"),')
controller = change("controller.py", controller,
    '            and producer["hostTests"]["status"] == "REUSED_VERIFIED_PASS"\n'
    '            and producer["hostTests"]["executedCurrentHostTests"] is False\n'
    '            and producer["hostTests"]["origin"]["runID"] == HOST_REUSE_RUN\n'
    '            and producer["hostTests"]["origin"]["sourceCommit"] == FAILED_PREPARATION',
    '            and producer["hostTests"]["status"] == "EXECUTED_PASS"\n'
    '            and producer["hostTests"]["executedCurrentHostTests"] is True\n'
    '            and producer["hostTests"]["origin"]["runID"] == os.environ["GITHUB_RUN_ID"]\n'
    '            and producer["hostTests"]["origin"]["sourceCommit"] == os.environ["GITHUB_SHA"]')
controller = change("controller.py", controller,
    'publication["status"] == "VERIFIED_EXISTING_PUBLICATION_CURRENT_INSTALLATION"',
    'publication["status"] == "VERIFIED_CURRENT_HOST_PUBLICATION_AND_NATIVE19_REUSE"')
controller = change("controller.py", controller,
    '            and publication["publicationExecutedHere"] is False\n',
    '            and publication["publicationExecutedHere"] is True\n'
    '            and publication["currentHostRefresh"]["regeneratedArchiveTargets"] == ["HanlinNodeHostSupport"]\n'
    '            and len(publication["currentHostRefresh"]["reusedArchiveTargets"]) == 19\n')
controller = change("controller.py", controller,
    '        if args.phase == "paired":\n'
    '            owner = observed_owner(original, value, evidence, "composition-paired", started)',
    '        if args.phase in ("restore", "paired"):\n'
    '            owner = observed_owner(original, value, evidence, "composition-" + args.phase, started)')
controller = change("controller.py", controller,
    '            result["status"] = "PASS_CURRENT_PREPARATION_REUSE"\n',
    '            result["status"] = "PASS_CURRENT_HOST_REFRESH_AND_PREPARATION"\n')
controller = change("controller.py", controller,
    'require(prior["status"] == "PASS_CURRENT_PREPARATION_REUSE" and prior["allKnownGroupsClosed"]',
    'require(prior["status"] == "PASS_CURRENT_HOST_REFRESH_AND_PREPARATION" and prior["allKnownGroupsClosed"]\n'
    '                    and prior["witnessedDescendantsClosed"] is True')
controller = change("controller.py", controller,
    '        result["witnessedDescendantsClosed"] = (args.phase != "paired" or (len(observed) == 2 and\n'
    '            all(row["closed"] is True and row["failures"] == [] for row in observed)))',
    '        expected_observed = {"restore": 1, "lifetime-reuse": 0, "paired": 2}[args.phase]\n'
    '        result["witnessedDescendantsClosed"] = (len(observed) == expected_observed and\n'
    '            all(row["closed"] is True and row["failures"] == [] for row in observed))')
(ROOT / 'after/controller.py').write_text(controller)

helper = (ROOT / 'before/helper.py').read_text()
helper = change('helper.py', helper, '    shared_assistant_source_selection(value)\n    return value, cfg',
    '    shared_assistant_source_selection(value)\n'
    '    if "hostRefresh" in cfg:\n'
    '        host_refresh_policy(value)\n'
    '    return value, cfg')
helper = change('helper.py', helper,
    'def compare_census(current, predecessor, cfg):\n',
    'def compare_census(current, predecessor, cfg, *, generated_documents=None):\n')
helper = change('helper.py', helper,
    '    unchanged = []\n    for name, row in predecessor["rows"].items():',
    '    generated = generated_documents or {}\n'
    '    if generated:\n'
    '        require("hostRefresh" in cfg and set(generated) == {\n'
    '            "docs/miniapp-sdk/source-inventory.json", "docs/miniapp-sdk/MANIFEST_REFERENCE.md",\n'
    '            "docs/miniapp-sdk/extension-reachability.json", "docs/miniapp-sdk/extension-reachability.md"},\n'
    '            "Only four actual original fresh-Host documentation outputs may differ")\n'
    '        for name, pin in generated.items():\n'
    '            require(set(pin) == set(IDENTITY_KEYS)\n'
    '                    and {key: predecessor["rows"][name][key] for key in IDENTITY_KEYS} == cfg["generatedSourceOutputs"][name]\n'
    '                    and {key: current["rows"][name][key] for key in IDENTITY_KEYS} == pin\n'
    '                    and pin["mode"] == cfg["generatedSourceOutputs"][name]["mode"],\n'
    '                    "Both whole original/current generated documentation rows must join")\n'
    '    unchanged = []\n    for name, row in predecessor["rows"].items():')
helper = change('helper.py', helper,
    'if name not in allowed and name not in (fixture["path"], diagnostic["path"]) and name not in relocated:',
    'if name not in allowed and name not in (fixture["path"], diagnostic["path"]) and name not in relocated and name not in generated:')
helper = change('helper.py', helper,
    '    return {"unchangedPaths": unchanged, "reviewedControlPaths": sorted(allowed),',
    '    result = {"unchangedPaths": unchanged, "reviewedControlPaths": sorted(allowed),')
helper = change('helper.py', helper,
    '            "predecessorCount": predecessor["count"], "currentCount": current["count"]}\n\n\ndef join_current_preparation_source(',
    '            "predecessorCount": predecessor["count"], "currentCount": current["count"]}\n'
    '    if generated:\n'
    '        result["originalGeneratedDocumentationDifferences"] = [\n'
    '            {"path": name, "before": cfg["generatedSourceOutputs"][name], "after": generated[name]}\n'
    '            for name in sorted(generated)]\n'
    '    return result\n\n\ndef join_current_preparation_source(')
helper = change('helper.py', helper,
    '    if "sharedAssistantPredecessor" in current:\n',
    '    if "hostRefreshPredecessor" in current:\n'
    '        join_host_refresh_preparation_source(current, historical, value, head)\n'
    '        return\n'
    '    if "sharedAssistantPredecessor" in current:\n')
helper = change('helper.py', helper, 'def verify(*, write):',
    (ROOT / 'new/helper_functions.py').read_text() + 'def verify(*, write):')
helper = change('helper.py', helper,
    '    census = compare_census(current_after, previous_after, cfg)\n'
    '    for name, pin in cfg["generatedSourceOutputs"].items():',
    '    refreshed = "hostRefresh" in cfg\n'
    '    host = (fresh_host_admission(value, cfg, context["source"], write=write) if refreshed\n'
    '            else host_admission(value, cfg, context["source"]))\n'
    '    generated_documents = host["preparedDocumentOutputs"] if refreshed else None\n'
    '    if refreshed:\n'
    '        require(context["currentPreparedDocuments"] == generated_documents,\n'
    '                "Current census documents differ from the actual generated packed SDK")\n'
    '    census = compare_census(current_after, previous_after, cfg, generated_documents=generated_documents)\n'
    '    outputs = {**cfg["generatedSourceOutputs"], **(generated_documents or {})}\n'
    '    for name, pin in outputs.items():')
helper = change('helper.py', helper,
    '    proof = {"schemaVersion": 1, "status": STATUS, "origin": cfg["origin"],',
    '    proof = {"schemaVersion": 1, "status": ("VERIFIED_CURRENT_HOST_REFRESH_AND_NATIVE_REUSE" if refreshed else STATUS), "origin": cfg["origin"],')
helper = change('helper.py', helper,
    '"sourceCensus": census, "host": host_admission(value, cfg, context["source"]),',
    '"sourceCensus": census, "host": host,')
helper = change('helper.py', helper,
    '             "completedAcceptanceReplayed": False, "currentAppOrDeviceAcceptance": "NOT_RUN"}',
    '             "completedAcceptanceReplayed": refreshed, "currentAppOrDeviceAcceptance": "NOT_RUN"}\n'
    '    if refreshed:\n'
    '        proof["currentHostSDKInputsChanged"] = True\n'
    '        proof["unrelatedAcceptedSuitesReplayed"] = False\n'
    '        proof["currentHostRefresh"] = context["currentHostRefresh"]')
helper = change('helper.py', helper,
    '            and source["parent"] == cfg["sharedAssistantSourceCorrection"]["source"]["commit"]',
    '            and source["parent"] == (cfg["hostRefresh"]["source"]["commit"] if "hostRefresh" in cfg\n'
    '                                      else cfg["sharedAssistantSourceCorrection"]["source"]["commit"])')
(ROOT / 'after/helper.py').write_text(helper)

workflow = (ROOT / 'before/workflow.yml').read_text()
start = workflow.index('\n  sdk-mini-composition:\n')
part = workflow[start:]
assert part.count('fetch-depth: 16') == 1
part = part.replace('fetch-depth: 16', 'fetch-depth: 17', 1)
part = part.replace("HOST_PROOF_RUN_ID: '46291525373'", "HOST_PROOF_RUN_ID: ''", 1)
part = part.replace('HOST_PROOF_MODE: host191-verified-reuse-v1', 'HOST_PROOF_MODE: host191-composition-v1', 1)
part = part.replace('name: Qualified unmodified five, current paired3 and genuine companion export',
    'name: Fresh original Host SDK, qualified five and genuine companion export', 1)
part = part.replace('name: Reinstall the exact current catalog and admit closed preparation without acceptance replay',
    'name: Retain native19, refresh original Host199 and publish its genuine catalog', 1)
part = part.replace("if os.environ.get('HOST_PROOF_MODE') == 'host191-verified-reuse-v1':", "if os.environ.get('HOST_PROOF_MODE') == 'host191-composition-v1':", 1)
part = part.replace("assert host_tests['status'] == 'REUSED_VERIFIED_PASS'\n"
    "              assert host_tests['executedCurrentHostTests'] is False\n"
    "              assert host_tests['origin']['runID'] == '46291525373'",
    "assert host_tests['status'] == 'EXECUTED_PASS'\n"
    "              assert host_tests['executedCurrentHostTests'] is True\n"
    "              assert host_tests['origin']['runID'] == os.environ['GITHUB_RUN_ID']\n"
    "              assert host_tests['origin']['sourceCommit'] == os.environ['GITHUB_SHA']", 1)
part = part.replace("raise RuntimeError('This continuation requires the exact original Host and closed5fa preparation proof')",
    "raise RuntimeError('This continuation requires genuine original current Host199 and unchanged closed5fa evidence scopes')", 1)
part = part.replace("'nativeReuse': 'Read composition-current-native-adoption.json: the exact actual5fa current20 archives are reinstalled by the unchanged original installer. The original publication, source16 and fullICU provenance remain literal; no native preparation/export/publication is replayed.'",
    "'nativeReuse': 'Read composition-current-native-adoption.json: all15 native plus four non-Node support archives retain exact5fa bytes, source16 and fullICU provenance. Only current Node Host support is regenerated; original export/publish/full install and signatures remain mandatory. No new App binary compatibility claim.'",1)
part = part.replace("'hostAndForeground': 'Read composition-preparation-reuse-admission.json and preparation-original-46312010544. Host191/lifecycle7/CLI1 keep their original2ae execution; foreground53 keeps actual5fa portable execution. Both require unchanged full source/runtime/archive inputs and are not replayed here.'",
    "'hostAndForeground': 'Read composition-preparation-reuse-admission.json: original Host191/lifecycle7/CLI1 and packed Jitless execute for the actual changed404-input SDK. Historical2ae/5fa Host evidence remains literal. Only unchanged44-source foreground53 and accepted five use exact original source/runtime eligibility without replay.'",1)
part = part.replace("'nativePreparation': 'The exact actual5fa preparation is restored with immutable catalog20/inputs16, original source/archive/signature validators, exact1024 unchanged SDK rows plus one family-corrected test fixture and fresh runtime admission. Original failed lifetime receipt remains unchanged. Only deterministic widget fixture regeneration reconstructs effective sources; no completed acceptance replay or framework construction.'",
    "'nativePreparation': 'Actual original stage-sdk and fresh Host199 regenerate the changed fingerprint and four generated documents. Original full catalog20 is exported/published with19 whole archives unchanged. All source/archive/signature guards, exact1024+1 SDK boundary, native16, original failures and fresh physical prerequisites remain explicit; no framework construction.'",1)
workflow = change('workflow.yml', workflow, workflow[start:], part)
(ROOT / 'after/workflow.yml').write_text(workflow)

for name in ('controller.py', 'helper.py'):
    ast.parse((ROOT / 'after' / name).read_text())
for name in ('controller.py', 'helper.py', 'workflow.yml'):
    data = (ROOT / 'before' / name).read_bytes()
    for row in (x for x in splices if x['file'] == name):
        at = row['byteOffset']; old = row['before'].encode(); new = row['after'].encode()
        assert data[at:at+len(old)] == old
        data = data[:at] + new + data[at+len(old):]
    assert data == (ROOT / 'after' / name).read_bytes()
    for row in reversed([x for x in splices if x['file'] == name]):
        at=row['byteOffset'];old=row['before'].encode();new=row['after'].encode()
        assert data[at:at+len(new)] == new
        data=data[:at]+old+data[at+len(new):]
    assert data == (ROOT / 'before' / name).read_bytes()
(ROOT / 'source-splices.json').write_text(json.dumps(splices,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'splices':len(splices),'sourceAST':'PASS_LOCAL_PARSE_ONLY','runtime':'NOT_RUN'}))
