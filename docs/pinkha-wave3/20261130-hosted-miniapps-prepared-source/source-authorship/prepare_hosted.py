#!/usr/bin/env python3
"""Source-only composition; never import any candidate controller."""
from pathlib import Path
import ast, hashlib, json, shutil, difflib

HERE = Path(__file__).resolve().parent
LANE = HERE.parent
OUT = HERE / "prepared1"
AFTER = OUT / "after/Tools/PinkhaHostedMiniApps"
PREFIX = "Tools/PinkhaHostedMiniApps"
PAIRS = []

def ident(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
            "gitBlob": hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()}

def write(name, data):
    p = AFTER / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data.encode() if isinstance(data,str) else data)
    return p

def derive(name, path, replacements):
    before = Path(path).read_text()
    body = before
    operations = []
    for old, new in replacements:
        assert body.count(old) == 1, (name, old[:130], body.count(old))
        pos = body.index(old)
        operations.append({"offset": len(body[:pos].encode()), "before": old, "after": new})
        body = body[:pos] + new + body[pos+len(old):]
    write(name, body)
    p = OUT / "before" / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(before)
    PAIRS.append({"afterPath": PREFIX+"/"+name, "beforePath": "before/"+name,
                  "before": ident(before.encode()), "after": ident(body.encode()),
                  "operations": operations})
    return body

def original(name, path):
    data = Path(path).read_bytes()
    write(name, data)
    return ident(data)

def declaration(body,name):
    node = next(n for n in ast.parse(body).body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name==name)
    lines=body.splitlines(True)
    return ''.join(lines[node.lineno-1:node.end_lineno])

AFTER.mkdir(parents=True, exist_ok=True)
CTX = HERE / "basis/hosted-editor/hosted_editor_context.py"
ctx_before=CTX.read_text()
context_environment = (HERE / "source-snippets/environment.py.txt").read_text()
context_request = (HERE / "source-snippets/request_input.py.txt").read_text()
derive("hosted_context.py",CTX,[
    ('WORKFLOW = ".github/workflows/pinkha-current-product-editor.yml"', 'WORKFLOW = ".github/workflows/pinkha-current-miniapps.yml"'),
    ('PREFIX = "Tools/PinkhaCurrentProductEditor"', 'PREFIX = "Tools/PinkhaHostedMiniApps"'),
    ('DEVELOPER = "/Applications/Xcode_27.app/Contents/Developer"\n', ''),
    (declaration(ctx_before,"environment"),context_environment.rstrip()),
    (declaration(ctx_before,"request_input"),context_request.rstrip()),
])

# The two original gates are whole copies, including all current-source,
# original compiler, Main56, native49d, split Swift and companion assertions.
original("current_mounted_admission.py",LANE/"engine-callback-selection/prepared2/followers/future_mounted_admission.py")
original("current_file_isolation_admission.py",LANE/"fresh-files-isolation/prepared2/after/Tools/MiniApps/current_file_isolation_admission.py")
for name in ["current_file_isolation_selection.py","current_file_isolation_results.py"]:
    original(name,LANE/"fresh-files-isolation/prepared2/after/Tools/MiniApps"/name)

def runner(name, path):
    b=Path(path).read_text()
    # No acceptance-method body or descriptor binding is changed.
    old_start=b[b.index('def main():'):b.index('    contract_raw = raw(args.contract)',b.index('def main():'))]
    new_start='''def run_hosted(args, hosted):
    global gate
    require(hosted.context["executionEnvironment"] == "GitHub-Actions-owned-current-miniapps"
            and args.root == hosted.root and args.root.is_dir(),
            "One actual hosted owner/materialization root is required")
'''
    old_tool='''        require(raw(xcode_log).decode().strip() == receipt["toolchain"]["xcode"].strip()
                == "Xcode 27.0\\nBuild version 27A266a"
                and raw(swift_log).decode() == receipt["toolchain"]["swift"],
                "Installed original Mac toolchain differs from the actual App/Swift producer")'''
    old_runtime='''        require(runtime == {"identifier": "com.apple.CoreSimulator.SimRuntime.iOS-27-0",
                "version": "27.0", "build": "24A434", "architecture": "arm64", "family": "ipad",
                "deviceType": "com.apple.CoreSimulator.SimDeviceType.iPad-Pro-13-inch-M5-12GB"},
                "Original exact iPad runtime profile differs")'''
    replacements=[
      (old_start,new_start),
      ('    locks = lock_pair()','    locks = []  # Hosted ephemeral owner; original Scaleway locks are not impersonated.'),
      ('    budget = None','    budget = hosted.budget'),
      ('    admitted = calls = None','    admitted, calls = None, hosted.calls'),
      ('"executionOrigin": "local-mac", "githubRunID": None, "builds": 0,',
       '"executionOrigin": "github-actions-hosted", "githubRunID": hosted.context["runID"],\n        "hostedContext": hosted.context, "builds": 0,'),
      ('        budget = Budget(root, contract["resources"])','        require(budget.policy == contract["resources"], "One unchanged whole-job budget required")'),
      ('        root.mkdir(mode=0o700)\n        evidence.mkdir(mode=0o700)',
       '        require(root.is_dir() and evidence.is_dir() and hosted.admitted_root == root,\n                "Exclusive hosted materialization root differs")'),
      ('        calls = Calls(owner, root, budget)','        require(calls is hosted.calls, "The original command owner must span extraction and runtime")'),
      (old_tool,'''        hosted.verify_toolchain(raw(xcode_log), raw(swift_log), receipt)
        hosted.verify_checkout(admitted, "before-runtime")'''),
      ('        require(0 < len(binary_paths) <= 80, "Actual consumer binary count exceeds the reviewed finite route")',
       '        require(0 < len(binary_paths) <= 80, "Actual consumer binary count exceeds the reviewed finite route")\n        hosted.verify_binaries(app, binary_paths, owner.inventory(app))'),
      (old_runtime,'        hosted.verify_runtime(runtime)'),
      ('        name = "PinkhaCurrentMounted-" + str(uuid.uuid4())',
       '        name = "PinkhaHostedMini-" + hosted.context["runID"] + "-" + str(uuid.uuid4())'),
      ('        udid = observed_udid\n        device_root',
       '        hosted.verify_new_device(calls, observed_udid, name, runtime, prior_devices)\n        udid = observed_udid\n        device_root'),
      ('        run_id = "local-" + str(uuid.uuid4())','        run_id = hosted.context["runID"]'),
      ('"GITHUB_SHA": receipt["sourceCommit"], "GITHUB_RUN_ID": run_id, "GITHUB_RUN_ATTEMPT": "1",',
       '"GITHUB_SHA": receipt["sourceCommit"], "GITHUB_RUN_ID": run_id,\n            "GITHUB_RUN_ATTEMPT": hosted.context["runAttempt"],'),
      ('        outcome.update(localExecutionID=run_id, ownedSimulator=udid,',
       '        outcome.update(hostedExecutionID=run_id, ownedSimulator=udid,'),
      ('    finally:\n        if calls is not None and udid is not None:',
       '    finally:\n        hosted.begin_cleanup()\n        if calls is not None and udid is not None:'),
      ('                outcome["sourceAndOriginalProductsUnchanged"] = True',
       '                outcome["sourceAndOriginalProductsUnchanged"] = True\n                hosted.verify_checkout(admitted, "after-runtime")'),
      ('                outcome["ownedSimulatorRetention"] = "SHUTDOWN_NOT_DELETED"',
       '                outcome["ownedSimulatorRetention"] = "SHUTDOWN_ON_EPHEMERAL_HOST_NOT_DELETED_BY_CONTROLLER"'),
      ('if __name__ == "__main__":\n    main()',
       'if __name__ == "__main__":\n    raise SystemExit("Use the exact reviewed hosted entry; direct execution is inactive")'),
    ]
    # The file/isolation runner deliberately names its fresh device separately.
    replacements=[('        name = "PinkhaFreshFiles-" + profile + "-" + str(uuid.uuid4())',new)
                  if old=='        name = "PinkhaCurrentMounted-" + str(uuid.uuid4())' and 'PinkhaFreshFiles-' in b else (old,new)
                  for old,new in replacements]
    return derive(name,path,replacements)

runner("run_hosted_mounted.py",LANE/"fresh-files-isolation/prepared2/before/Tools/MiniApps/run_current_mounted_acceptance.py")
runner("run_hosted_files.py",LANE/"fresh-files-isolation/prepared2/after/Tools/MiniApps/run_current_file_isolation_acceptance.py")

for name in ("hosted_runtime.py","run_hosted_miniapps.py"):
    original(name,HERE/"authored"/name)
original("tests/test_hosted_miniapps_boundaries.py",HERE/"authored/test_hosted_miniapps_boundaries.py")

# Materializer source is composed independently, preserving unchanged helpers
# and the complete original tar extraction declaration verbatim.
materializer_original=(HERE/"basis/hosted-editor/hosted_editor_inputs.py").read_text()
materializer_changes=json.loads((HERE/"materializer-replacements.json").read_text())
derive("hosted_inputs.py",HERE/"basis/hosted-editor/hosted_editor_inputs.py",materializer_changes)

(OUT/"whole-source-inverse.json").write_text(json.dumps({"schema":"pinkha-hosted-miniapps-whole-source-inverse-v1","pairs":PAIRS},indent=2)+'\n')
print(json.dumps({"status":"SOURCE_COMPOSED_ONLY","pairs":len(PAIRS),"splices":sum(len(x['operations']) for x in PAIRS)}))
