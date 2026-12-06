#!/usr/bin/env python3
"""Native original heading navigation acceptance; complete original PinkhaKit graph.
Uses the full original PinkhaKit package and one frozen product fixture.
The original module graph and dependency manifests are never rewritten.
"""
import argparse, datetime, fcntl, hashlib, json, os, pathlib, shutil, signal, subprocess, sys

ap = argparse.ArgumentParser()
ap.add_argument("--work-dir", required=True)
ap.add_argument("--source-root", required=True)
ap.add_argument("--developer-dir", required=True)
ap.add_argument("--cache-dir", required=True)
ap.add_argument("--source-sha", required=True)
ap.add_argument("--jobs", type=int, default=1)
ap.add_argument("--filter", default="PinkhaPDFOutlineNavigationTests")
ap.add_argument("--fixture-sha", required=True)
ap.add_argument("--witness-sha")
ap.add_argument("--structure-sha")
ap.add_argument("--precision-sha")
ap.add_argument("--leading-sha")
ap.add_argument("--timeout", type=int, default=480)
args = ap.parse_args()
if args.jobs < 1 or args.timeout < 1:
    ap.error("jobs and timeout must be positive")
repo = pathlib.Path(args.source_root).resolve()
owner = repo.parent
work = pathlib.Path(args.work_dir).resolve()
cache = pathlib.Path(args.cache_dir).resolve()
work.relative_to(owner)
if cache != pathlib.Path("/Users/m1/builds/pinkha-next-pdf-rows-255b921a/native-cache"):
    cache.relative_to(owner)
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
fixtures = [repo / "Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaPDFOutlineNavigationTests.swift"]
expected = [args.fixture_sha]
if args.witness_sha:
    fixtures.append(repo / "Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaPDFOutlineWitnessTests.swift")
    expected.append(args.witness_sha)
if args.structure_sha:
    fixtures.append(repo / "Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaPDFOutlineInteractionTests.swift")
    expected.append(args.structure_sha)
if args.precision_sha:
    fixtures.append(repo / "Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaPDFOutlinePrecisionProbeTests.swift")
    expected.append(args.precision_sha)
if args.leading_sha:
    fixtures.append(repo / "Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaPDFOutlineLeadingLineTests.swift")
    expected.append(args.leading_sha)
for source, digest in zip(fixtures, expected):
    if sha(source) != digest:
        raise SystemExit("Frozen product fixture bytes changed: " + str(source))
    shutil.copyfile(source, tests / source.name)
manifest = """// swift-tools-version: 6.0
import PackageDescription
let package = Package(
    name: "PinkhaOriginalOutlineAcceptance",
    platforms: [.macOS(.v14)],
    dependencies: [
        .package(path: KIT_PATH)
    ],
    targets: [.testTarget(name: "PinkhaOriginalOutlineAcceptanceTests",
        dependencies: [.product(name: "PinkhaKit", package: "PinkhaKit")],
        path: "Tests", swiftSettings: [.swiftLanguageMode(.v6)])]
)
""".replace("KIT_PATH", json.dumps(str(kit)))
(stage / "Package.swift").write_text(manifest)
developer = pathlib.Path(args.developer_dir).resolve()
swift = developer / "Toolchains/XcodeDefault.xctoolchain/usr/bin/swift"
if not swift.is_file():
    raise SystemExit("Explicit authorized Apple toolchain absent")
def inputs():
    result = {}
    for directory in [kit, stage]:
        for path in sorted(directory.rglob("*")):
            if path.is_file() and not {".git", ".build"}.intersection(path.relative_to(directory).parts):
                result[str(path)] = sha(path)
    for path in [pathlib.Path(__file__).resolve()] + fixtures:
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
    "scope": "Frozen genuine heading navigation fixture; full original PinkhaKit and exact Kitfc4; original CoreText, PDFKit and structure",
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
    CLANG_MODULE_CACHE_PATH=str(owner / "module-cache"),
    SWIFTPM_MODULECACHE_OVERRIDE=str(owner / "module-cache"))
argv = [str(swift), "test", "--package-path", str(stage),
    "--scratch-path", str(cache), "--cache-path", str(owner / "download-cache"),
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
pins_match = actual_pins.get("torahinspectorkit") == "fc4b0aca347e6ad9f9172231b3f06d0fba184fea"
clean_dependencies = all(d["head"]["exit"] == 0 and d["status"]["exit"] == 0 and not d["status"]["stdout"].strip() for d in dependencies)
result = {
    "sourceSHA": args.source_sha, "argv": argv, "exit": code,
    "nativeStarted": started, "timedOut": timed_out, "nativeError": native_error,
    "endUTC": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "inputCountBefore": len(before), "changedInputs": changed,
    "inputsStable": not changed, "dependencyPinsExact": pins_match,
    "dependenciesClean": clean_dependencies, "actualDependencyPins": actual_pins,
    "fixtureSHA256": {p.name: sha(p) for p in fixtures},
    "logSHA256": sha(work / "native.log"),
    "artifacts": {str(p.relative_to(work)): sha(p) for p in sorted(artifacts.rglob("*")) if p.is_file()},
    "limitations": ["The original strict heading navigation method is unchanged. Expected FitR diagnostic failures are not feature acceptance. Native named-point evidence must be unambiguous and preserve source/page/geometry. Full App, physical-device, colors and general mixed-copy acceptance are separate."]
}
(work / "result.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
print(json.dumps(result, indent=2, sort_keys=True), flush=True)
print((work / "native.log").read_text()[-18000:], flush=True)
fcntl.flock(lock_handle, fcntl.LOCK_UN)
sys.exit(code if not changed and pins_match and clean_dependencies and not timed_out and native_error is None else 125)
