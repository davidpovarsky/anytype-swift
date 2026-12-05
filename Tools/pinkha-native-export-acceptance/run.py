#!/usr/bin/env python3
"""Run actual original native DOCX adapter against the full PinkhaKit package.
The copied adapter is byte-identical to the repository file. No production
source/dependency substitutions, edited test bodies, or fabricated SDK modules.
"""
import argparse, datetime, fcntl, hashlib, json, os, pathlib, shutil, signal, subprocess, sys

parser = argparse.ArgumentParser()
parser.add_argument("--work-dir", required=True)
parser.add_argument("--jobs", type=int, default=2)
parser.add_argument("--filter", default="PinkhaNativeImageDOCXAcceptanceTests")
parser.add_argument("--scratch-path", help="Existing compatible cache exclusively owned by this acceptance run")
parser.add_argument("--timeout", type=int, default=420)
args = parser.parse_args()
if args.jobs < 1 or args.timeout < 1:
    parser.error("--jobs and --timeout must be positive")
repo = pathlib.Path(__file__).resolve().parents[2]
work = pathlib.Path(args.work_dir).resolve()
work.mkdir(parents=True, exist_ok=False)
cache = pathlib.Path(args.scratch_path).resolve() if args.scratch_path else work / "cache"
cache.mkdir(parents=True, exist_ok=True)
cache_lock = (cache / ".pinkha-native-export-acceptance.lock").open("a")
fcntl.flock(cache_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
stage = work / "component"
tests = stage / "Tests"
tests.mkdir(parents=True)
adapter = repo / "Anytype/Sources/Pinkha/Authoring/Export/PinkhaNativeDocumentExporter.swift"
kit = repo / "Modules/PinkhaKit"
fixture = pathlib.Path(__file__).with_name("PinkhaNativeImageDOCXAcceptanceTests.swift")
lock = json.loads((repo / "Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved").read_text())
zip_pin = next(pin for pin in lock["pins"] if pin["identity"].lower() == "zipfoundation")
expected_zip_revision = "02b6abe5f6eef7e3cbd5f247c5cc24e246efcfe0"
if zip_pin["state"]["revision"] != expected_zip_revision:
    raise SystemExit("Original app ZIPFoundation pin changed; review the exact native dependency before running.")
for source in (adapter, fixture):
    shutil.copyfile(source, tests / source.name)
manifest = """// swift-tools-version: 6.0
import PackageDescription
let package = Package(
    name: "PinkhaNativeExportAcceptance",
    platforms: [.macOS(.v14)],
    dependencies: [
        .package(path: KIT_PATH),
        .package(url: "https://github.com/weichsel/ZIPFoundation", revision: "ZIP_REVISION")
    ],
    targets: [.testTarget(name: "PinkhaNativeExportAcceptanceTests",
        dependencies: [.product(name: "PinkhaKit", package: "PinkhaKit"),
                       .product(name: "ZIPFoundation", package: "ZIPFoundation")],
        path: "Tests", swiftSettings: [.swiftLanguageMode(.v6)])]
)
""".replace("KIT_PATH", json.dumps(str(kit))).replace("ZIP_REVISION", expected_zip_revision)
(stage / "Package.swift").write_text(manifest)
(work / "tmp").mkdir()
(work / "artifacts").mkdir()

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def inputs():
    result = {}
    for directory in (kit, stage):
        for path in sorted(directory.rglob("*")):
            if path.is_file() and not set(path.relative_to(directory).parts).intersection({".git", ".build"}):
                result[str(path)] = digest(path)
    for path in (adapter, fixture, pathlib.Path(__file__).resolve()):
        result[str(path)] = digest(path)
    return result

def command(argv):
    result = subprocess.run(argv, capture_output=True, text=True, timeout=30)
    return {"command": argv, "exit": result.returncode, "stdout": result.stdout, "stderr": result.stderr}

plan = {"own_work_directory": str(work), "own_cache": str(cache),
    "jobs": args.jobs, "estimated_additional_bytes": 536870912 if args.scratch_path else 2000000000,
    "available_bytes": shutil.disk_usage(work).free,
    "scope": "Unchanged native export adapter; full original PinkhaKit; exact app ZIPFoundation pin; selected actual ZIP/failure/cancellation methods",
    "source_head": command(["git", "-C", str(repo), "rev-parse", "HEAD"]),
    "toolchain": command(["xcrun", "swift", "--version"]),
    "host": command(["hostname"])}
(work / "mac-storage-plan.json").write_text(json.dumps(plan, indent=2))
before = inputs()
(work / "inputs-before.json").write_text(json.dumps(before, indent=2, sort_keys=True))
env = dict(os.environ, TMPDIR=str(work / "tmp") + "/",
    PINKHA_NATIVE_EXPORT_ARTIFACTS=str(work / "artifacts"))
argv = ["xcrun", "swift", "test", "--package-path", str(stage),
    "--scratch-path", str(cache), "--jobs", str(args.jobs),
    "--filter", args.filter]
timed_out = False
with (work / "native.log").open("w") as log:
    process = subprocess.Popen(argv, stdout=log, stderr=subprocess.STDOUT, env=env, start_new_session=True)
    (work / "native-process.json").write_text(json.dumps({"pid": process.pid, "own_process_group": process.pid, "argv": argv}, indent=2))
    try:
        return_code = process.wait(timeout=args.timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        os.killpg(process.pid, signal.SIGTERM)
        try:
            process.wait(timeout=12)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait(timeout=12)
        return_code = 124
after = inputs()
(work / "inputs-after.json").write_text(json.dumps(after, indent=2, sort_keys=True))
changed = {name: [before.get(name), after.get(name)] for name in set(before) | set(after)
    if before.get(name) != after.get(name) and not (name == str(stage / "Package.resolved") and name not in before)}
dependencies = []
for checkout in sorted((cache / "checkouts").glob("*")):
    dependencies.append({"path": str(checkout),
        "head": command(["git", "-C", str(checkout), "rev-parse", "HEAD"]),
        "status": command(["git", "-C", str(checkout), "status", "--porcelain"]),
        "files": {str(p.relative_to(checkout)): digest(p) for p in checkout.rglob("*")
                  if p.is_file() and not set(p.relative_to(checkout).parts).intersection({".git", ".build"})}})
(work / "dependency-inputs.json").write_text(json.dumps(dependencies, indent=2, sort_keys=True))
pins = {pathlib.Path(d["path"]).name.lower(): d["head"]["stdout"].strip() for d in dependencies}
pins_match = pins.get("zipfoundation") == expected_zip_revision and pins.get("torahinspectorkit") == "fc4b0aca347e6ad9f9172231b3f06d0fba184fea"
dependencies_clean = all(d["head"]["exit"] == 0 and d["status"]["exit"] == 0 and not d["status"]["stdout"].strip() for d in dependencies)
result = {"command": argv, "exit": return_code, "timed_out": timed_out,
    "dependency_pins_exact": pins_match, "dependencies_clean": dependencies_clean,
    "finished_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "input_count": len(before), "changed_inputs": changed,
    "adapter_source_sha256": digest(adapter),
    "adapter_staged_sha256": digest(tests / adapter.name),
    "log_sha256": digest(work / "native.log"),
    "dependency_heads": [{"path": d["path"], "head": d["head"], "status": d["status"]} for d in dependencies],
    "artifacts": {str(p.relative_to(work)): digest(p) for p in (work / "artifacts").rglob("*") if p.is_file()},
    "limitations": ["This component run does not compile the original UIKit app or establish device capture or Word pagination."]}
(work / "result.json").write_text(json.dumps(result, indent=2, sort_keys=True))
print(json.dumps(result, indent=2))
print((work / "native.log").read_text()[-16000:])
fcntl.flock(cache_lock, fcntl.LOCK_UN)
sys.exit(return_code if not changed and pins_match and dependencies_clean else 2)
