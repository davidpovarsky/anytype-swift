#!/usr/bin/env python3
"""Actual original PDF and ZIP adapter acceptance against current full PinkhaKit.
All three original PDF color methods and the cross-format fixture are copied
byte-for-byte. This runner does not edit tests, SDKs or production dependencies.
"""
import argparse, datetime, fcntl, hashlib, json, os, pathlib, shutil, signal, subprocess, sys

ap = argparse.ArgumentParser()
ap.add_argument("--work-dir", required=True)
ap.add_argument("--cache-dir", required=True)
ap.add_argument("--source-sha", required=True)
ap.add_argument("--jobs", type=int, default=2)
ap.add_argument("--filter", default="PinkhaPDFTextColorExportTests|PinkhaNativeTextColorCrossFormatTests")
ap.add_argument("--timeout", type=int, default=480)
args = ap.parse_args()
if args.jobs < 1 or args.timeout < 1:
    ap.error("jobs and timeout must be positive")
repo = pathlib.Path(__file__).resolve().parents[2]
owner = repo.parent
work = pathlib.Path(args.work_dir).resolve()
cache = pathlib.Path(args.cache_dir).resolve()
for path in [work, cache]:
    path.relative_to(owner)
work.mkdir(parents=True, exist_ok=False)
cache.mkdir(parents=True, exist_ok=True)
lock_handle = (cache / ".owner.lock").open("a")
fcntl.flock(lock_handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
stage = work / "component"
tests = stage / "Tests"
tests.mkdir(parents=True)
artifacts = work / "artifacts"
artifacts.mkdir()
tmp = work / "tmp"
tmp.mkdir()
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def command(argv, timeout=20):
    r = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
    return {"argv": argv, "exit": r.returncode, "stdout": r.stdout, "stderr": r.stderr}
source_head = command(["git", "-C", str(repo), "rev-parse", "HEAD"])
if source_head["exit"] or source_head["stdout"].strip() != args.source_sha:
    raise SystemExit("Exact frozen source HEAD mismatch")
kit = repo / "Modules/PinkhaKit"
adapter = repo / "Anytype/Sources/Pinkha/Authoring/Export/PinkhaNativeDocumentExporter.swift"
fixtures = [
    repo / "Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaPDFTextColorExportTests.swift",
    repo / "AnyTypeTests/Pinkha/Authoring/PinkhaNativeTextColorCrossFormatTests.swift"
]
expected = [
    "0688f20722ab2164f9eaf7e5649e1d3b275c4126524ad82563502a3813563dcb",
    "e9afb27ea0d2bf76f8054cb7780cce0a86d31b31a02832948fa6abe37bacdad4"
]
for source, digest in zip(fixtures, expected):
    if sha(source) != digest:
        raise SystemExit("Original fixture bytes changed: " + str(source))
app_lock = repo / "Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved"
pins = json.loads(app_lock.read_text())["pins"]
zip_revision = "02b6abe5f6eef7e3cbd5f247c5cc24e246efcfe0"
zip_pin = next(p for p in pins if p["identity"].lower() == "zipfoundation")
if zip_pin["state"]["revision"] != zip_revision:
    raise SystemExit("Original app ZIPFoundation pin changed")
for source in [adapter] + fixtures:
    shutil.copyfile(source, tests / source.name)
manifest = """// swift-tools-version: 6.0
import PackageDescription
let package = Package(
    name: "PinkhaOriginalPDFColorAcceptance",
    platforms: [.macOS(.v14)],
    dependencies: [
        .package(path: KIT_PATH),
        .package(url: "https://github.com/weichsel/ZIPFoundation", revision: "ZIP_REVISION")
    ],
    targets: [.testTarget(name: "PinkhaOriginalPDFColorAcceptanceTests",
        dependencies: [.product(name: "PinkhaKit", package: "PinkhaKit"),
                       .product(name: "ZIPFoundation", package: "ZIPFoundation")],
        path: "Tests", swiftSettings: [.swiftLanguageMode(.v6)])]
)
""".replace("KIT_PATH", json.dumps(str(kit))).replace("ZIP_REVISION", zip_revision)
(stage / "Package.swift").write_text(manifest)
developer = pathlib.Path("/Applications/Xcode.app/Contents/Developer")
swift = developer / "Toolchains/XcodeDefault.xctoolchain/usr/bin/swift"
if not swift.is_file():
    raise SystemExit("Verified explicit original Mac1 Apple toolchain absent")
def inputs():
    result = {}
    for directory in [kit, stage]:
        for path in sorted(directory.rglob("*")):
            if path.is_file() and not {".git", ".build"}.intersection(path.relative_to(directory).parts):
                result[str(path)] = sha(path)
    for path in [adapter, app_lock, pathlib.Path(__file__).resolve()] + fixtures:
        result[str(path)] = sha(path)
    return result
plan = {
    "sourceSHA": args.source_sha,
    "startUTC": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "host": os.uname().nodename,
    "load": os.getloadavg(),
    "freeBytes": shutil.disk_usage(owner).free,
    "estimatedAdditionalBytes": 2000000000,
    "jobs": args.jobs,
    "work": str(work),
    "cache": str(cache),
    "scope": "Unchanged original three PDF color methods and strict cross-format fixture; full original PinkhaKit; original native adapter and app ZIP pin",
    "toolchain": command([str(swift), "--version"]),
    "xcode": command([str(developer / "usr/bin/xcodebuild"), "-version"]),
    "memory": command(["/usr/bin/memory_pressure", "-Q"])
}
(work / "storage-plan.json").write_text(json.dumps(plan, indent=2) + "\n")
if plan["freeBytes"] < plan["estimatedAdditionalBytes"]:
    raise SystemExit("Actual free space cannot admit estimated owned allocation")
before = inputs()
(work / "inputs-before.json").write_text(json.dumps(before, indent=2, sort_keys=True) + "\n")
env = dict(os.environ, DEVELOPER_DIR=str(developer),
    TMPDIR=str(tmp) + "/", PINKHA_AUTHORING_ARTIFACTS=str(artifacts),
    PINKHA_NATIVE_EXPORT_ARTIFACTS=str(artifacts),
    CLANG_MODULE_CACHE_PATH=str(owner / "color-module-cache"),
    SWIFTPM_MODULECACHE_OVERRIDE=str(owner / "color-module-cache"))
argv = [str(swift), "test", "--package-path", str(stage),
    "--scratch-path", str(cache), "--cache-path", str(owner / "color-download-cache"),
    "--jobs", str(args.jobs), "--filter", args.filter]
started = False
timed_out = False
native_error = None
code = 125
with (work / "native.log").open("w") as log:
    try:
        process = subprocess.Popen(argv, stdout=log, stderr=subprocess.STDOUT, env=env, start_new_session=True)
        started = True
        (work / "native-process.json").write_text(json.dumps({"pid": process.pid, "ownProcessGroup": process.pid, "argv": argv}, indent=2) + "\n")
        try:
            code = process.wait(timeout=args.timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            os.killpg(process.pid, signal.SIGTERM)
            try:
                code = process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                code = process.wait()
    except Exception as error:
        native_error = repr(error)
after = inputs()
(work / "inputs-after.json").write_text(json.dumps(after, indent=2, sort_keys=True) + "\n")
changed = {p: [before.get(p), after.get(p)] for p in set(before) | set(after)
    if before.get(p) != after.get(p) and not (p == str(stage / "Package.resolved") and p not in before)}
dependencies = []
for checkout in sorted((cache / "checkouts").glob("*")):
    dependencies.append({
        "name": checkout.name,
        "head": command(["git", "-C", str(checkout), "rev-parse", "HEAD"]),
        "status": command(["git", "-C", str(checkout), "status", "--porcelain"]),
        "files": {str(p.relative_to(checkout)): sha(p) for p in sorted(checkout.rglob("*"))
            if p.is_file() and not {".git", ".build"}.intersection(p.relative_to(checkout).parts)}
    })
(work / "dependency-inputs.json").write_text(json.dumps(dependencies, indent=2, sort_keys=True) + "\n")
actual_pins = {d["name"].lower(): d["head"]["stdout"].strip() for d in dependencies}
pins_match = (actual_pins.get("torahinspectorkit") == "fc4b0aca347e6ad9f9172231b3f06d0fba184fea"
    and actual_pins.get("zipfoundation") == zip_revision)
clean_dependencies = all(d["head"]["exit"] == 0 and d["status"]["exit"] == 0 and not d["status"]["stdout"].strip() for d in dependencies)
result = {
    "sourceSHA": args.source_sha, "argv": argv, "exit": code,
    "nativeStarted": started, "timedOut": timed_out, "nativeError": native_error,
    "endUTC": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "inputCountBefore": len(before), "changedInputs": changed,
    "inputsStable": not changed, "dependencyPinsExact": pins_match,
    "dependenciesClean": clean_dependencies, "actualDependencyPins": actual_pins,
    "fixtureSHA256": {p.name: sha(p) for p in fixtures},
    "adapterSHA256": sha(adapter), "stagedAdapterSHA256": sha(tests / adapter.name),
    "logSHA256": sha(work / "native.log"),
    "artifacts": {str(p.relative_to(work)): sha(p) for p in sorted(artifacts.rglob("*")) if p.is_file()},
    "limitations": ["Original app/device capture, palette and Word acceptance are separate; existing PDFKit mixed-copy gate is not waived."]
}
(work / "result.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
print(json.dumps(result, indent=2, sort_keys=True), flush=True)
print((work / "native.log").read_text()[-18000:], flush=True)
fcntl.flock(lock_handle, fcntl.LOCK_UN)
sys.exit(code if not changed and pins_match and clean_dependencies and not timed_out and native_error is None else 125)
