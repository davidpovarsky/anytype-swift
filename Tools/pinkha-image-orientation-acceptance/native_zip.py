#!/usr/bin/env python3
"""Run actual original native DOCX adapter against the full PinkhaKit package.
The copied adapter is byte-identical to the repository file. No production
source/dependency substitutions, edited test bodies, or fabricated SDK modules.
"""
import argparse, datetime, fcntl, hashlib, json, os, pathlib, shutil, signal, subprocess, sys

parser = argparse.ArgumentParser()
parser.add_argument("--work-dir", required=True)
parser.add_argument("--jobs", type=int, default=1)
parser.add_argument("--filter", default="PinkhaNativeImageOrientationDOCXAcceptanceTests|PinkhaImageDOCXExportTests.testIncompleteAndUnsupportedImagesFailWithoutTransformingBytes")
parser.add_argument("--scratch-path", help="Existing compatible cache exclusively owned by this acceptance run")
parser.add_argument("--timeout", type=int, default=420)
parser.add_argument("--source-sha", required=True)
parser.add_argument("--developer-dir", required=True)
parser.add_argument("--image-inputs", required=True)
parser.add_argument("--image-manifest", required=True)
parser.add_argument("--image-manifest-sha", required=True)
parser.add_argument("--baseline-controls", required=True)
parser.add_argument("--baseline-controls-sha", required=True)
args = parser.parse_args()
if args.jobs < 1 or args.timeout < 1:
    parser.error("--jobs and --timeout must be positive")
repo = pathlib.Path(__file__).resolve().parents[2]
work = pathlib.Path(args.work_dir).resolve()
work.relative_to(repo.parent)
work.mkdir(parents=True, exist_ok=False)
cache = pathlib.Path(args.scratch_path).resolve() if args.scratch_path else work / "cache"
if cache != pathlib.Path("/Users/m1/builds/pinkha-next-pdf-rows-255b921a/native-cache"):
    cache.relative_to(repo.parent)
cache.mkdir(parents=True, exist_ok=True)
cache_lock = (cache / ".owner.lock").open("a")
fcntl.flock(cache_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
stage = work / "component"
tests = stage / "Tests"
tests.mkdir(parents=True)
adapter = repo / "Anytype/Sources/Pinkha/Authoring/Export/PinkhaNativeDocumentExporter.swift"
kit = repo / "Modules/PinkhaKit"
fixture = pathlib.Path(__file__).with_name("PinkhaNativeImageOrientationDOCXAcceptanceTests.swift")
corruption_fixture = repo / "Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaImageDOCXExportTests.swift"
developer = pathlib.Path(args.developer_dir).resolve()
swift = developer / "Toolchains/XcodeDefault.xctoolchain/usr/bin/swift"
if not swift.is_file():
    raise SystemExit("Explicit authorized native toolchain missing")
head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
if head != args.source_sha:
    raise SystemExit("Frozen source HEAD mismatch")
if hashlib.sha256(adapter.read_bytes()).hexdigest() != "1fccffb1bcbd7f7667868656168903b846591317b68174616ebbaf026f63b9b8":
    raise SystemExit("Original native adapter must remain byte-exact")
image_manifest = pathlib.Path(args.image_manifest).resolve()
if hashlib.sha256(image_manifest.read_bytes()).hexdigest() != args.image_manifest_sha:
    raise SystemExit("Sealed actual ImageIO input manifest changed")
image_root = pathlib.Path(args.image_inputs).resolve()
image_root.relative_to(repo.parent)
image_manifest.relative_to(repo.parent)
image_files = json.loads(image_manifest.read_text())
expected_names = {f"{kind}-{orientation}-96x48.{ext}" for kind, ext in [("public.png", "png"), ("public.jpeg", "jpg")] for orientation in range(1, 9)}
if set(image_files) != expected_names:
    raise SystemExit("Exact 16 originally encoded PNG/JPEG inputs required")
for name, digest_value in image_files.items():
    if hashlib.sha256((image_root / name).read_bytes()).hexdigest() != digest_value:
        raise SystemExit("Native encoded input changed: " + name)
app_pin = repo / "Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved"
lock = json.loads(app_pin.read_text())
zip_pin = next(pin for pin in lock["pins"] if pin["identity"].lower() == "zipfoundation")
expected_zip_revision = "02b6abe5f6eef7e3cbd5f247c5cc24e246efcfe0"
if zip_pin["state"]["revision"] != expected_zip_revision:
    raise SystemExit("Original app ZIPFoundation pin changed; review the exact native dependency before running.")
control_fixture = repo / "Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaImageOrientationExportTests.swift"
baseline_controls = pathlib.Path(args.baseline_controls).resolve()
if hashlib.sha256(baseline_controls.read_bytes()).hexdigest() != args.baseline_controls_sha:
    raise SystemExit("Original complete upright/no-image controls changed")
for source in (adapter, fixture, corruption_fixture, control_fixture):
    shutil.copyfile(source, tests / source.name)
manifest = """// swift-tools-version: 6.0
import PackageDescription
let package = Package(
    name: "PinkhaNativeImageOrientationZIPAcceptance",
    platforms: [.macOS(.v14)],
    dependencies: [
        .package(path: KIT_PATH),
        .package(url: "https://github.com/weichsel/ZIPFoundation", revision: "ZIP_REVISION")
    ],
    targets: [.testTarget(name: "PinkhaNativeImageOrientationZIPAcceptanceTests",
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
    for path in (adapter, fixture, corruption_fixture, control_fixture, baseline_controls, app_pin, image_manifest, pathlib.Path(__file__).resolve(), *(image_root / name for name in image_files)):
        result[str(path)] = digest(path)
    return result

def command(argv):
    result = subprocess.run(argv, capture_output=True, text=True, timeout=30)
    return {"command": argv, "exit": result.returncode, "stdout": result.stdout, "stderr": result.stderr}

plan = {"own_work_directory": str(work), "own_cache": str(cache),
    "jobs": args.jobs, "estimated_additional_bytes": 536870912 if args.scratch_path else 2000000000,
    "available_bytes": shutil.disk_usage(work).free,
    "scope": "Unchanged original native adapter; full original PinkhaKit/fc4 and exact app ZIPFoundation02b6; original media plus separately-labelled native display parts, original controls/corruption",
    "source_head": command(["git", "-C", str(repo), "rev-parse", "HEAD"]),
    "toolchain": command([str(swift), "--version"]),
    "xcode": command([str(developer / "usr/bin/xcodebuild"), "-version"]),
    "host": command(["hostname"])}
(work / "mac-storage-plan.json").write_text(json.dumps(plan, indent=2))
before = inputs()
(work / "inputs-before.json").write_text(json.dumps(before, indent=2, sort_keys=True))
env = dict(os.environ, DEVELOPER_DIR=str(developer), TMPDIR=str(work / "tmp") + "/",
    PINKHA_NATIVE_EXPORT_ARTIFACTS=str(work / "artifacts"),
    PINKHA_AUTHORING_ARTIFACTS=str(work / "artifacts"),
    PINKHA_ORIENTATION_ENCODED_INPUTS=str(image_root),
    PINKHA_ORIENTATION_PHASE="candidate", PINKHA_ORIENTATION_BASELINE_CONTROLS=str(baseline_controls))
argv = [str(swift), "test", "--package-path", str(stage),
    "--scratch-path", str(cache), "--cache-path", str(repo.parent / "download-cache"), "--jobs", str(args.jobs),
    "--filter", args.filter]
timed_out = False
with (work / "native.log").open("w") as log:
    process = subprocess.Popen(argv, stdout=log, stderr=subprocess.STDOUT, env=env, start_new_session=True)
    (work / "native-process.json").write_text(json.dumps({"pid": process.pid, "ownProcessGroup": process.pid, "argv": argv}, indent=2))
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
result = {"sourceSHA": args.source_sha, "command": argv, "exit": return_code, "timed_out": timed_out,
    "dependency_pins_exact": pins_match, "dependencies_clean": dependencies_clean,
    "finished_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "input_count": len(before), "changed_inputs": changed,
    "adapter_source_sha256": digest(adapter),
    "adapter_staged_sha256": digest(tests / adapter.name),
    "log_sha256": digest(work / "native.log"),
    "dependency_heads": [{"path": d["path"], "head": d["head"], "status": d["status"]} for d in dependencies],
    "artifacts": {str(p.relative_to(work)): digest(p) for p in (work / "artifacts").rglob("*") if p.is_file()},
    "limitations": ["Actual ZIP integrity and whole-parts equality do not establish a DOCX reader orientation result; original UIKit App11, device, Word/QuickLook, text-color, mixed-copy and CoreText default effort gates remain separate."]}
(work / "result.json").write_text(json.dumps(result, indent=2, sort_keys=True))
print(json.dumps(result, indent=2))
print((work / "native.log").read_text()[-16000:])
fcntl.flock(cache_lock, fcntl.LOCK_UN)
sys.exit(return_code if not changed and pins_match and dependencies_clean else 2)
