#!/usr/bin/env python3
"""Rebuild the app's exact native source with the source-link fix, and compile it.

  native_source.py prepare --assets DIR --output DIR
  native_source.py build --output DIR --slice simulator|device --go /path/to/bin/go

`prepare` runs on Linux and on the Mac. It stops unless the source matches the
manifest of the framework that the app uses today (49d16088...), applies the two
patches in this folder, and writes a new source-manifest.json. Its SHA-256 is
the runtime identity that the Swift code pins. `build` needs the Mac.
"""
import argparse
import base64
import hashlib
import json
import os
import plistlib
import shutil
import subprocess
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE_MANIFEST = HERE.parents[1] / "AnyEngineValidation/w3_current_heart_native_hosted_20261129/inputs/current-manifest.json"
BASE_SHA = "49d16088d17372efa88a26c6415013e65fdc6dd8932331bf42c606fa81d73b35"
PATCHES = ("heart-source-links.patch", "any-source-links.patch")
ASSETS = {  # release pinkha-current-native-49d16088-20261129-1
    "native-source.tar.gz": "c70592e4ae160cbb5cb8eda3cb1caed08f727476a5c9fac7c207593cd9315830",
    "e305-overlay.json": "38028c6869f6654989dd0033d7311241b29571928efcccca9f6231a64c5d6bf1",
    "current-delta.tar.gz": "a4ae3d6ea0e35c3e85d1a0cbfcd7492fea6d56e186fbd71eac6e09bcc6fb547c",
    "native-dependencies.tar.gz": "a20d84bcffa31bab35909ad0555142ec5b1f54f07c1482fb023675ad81309159",
}
BUILD_DATE = "2026-12-27"
MODULES = ("sync", "heart", "any", "any/.runtime-artifacts/sdk-source")


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inventory(source):
    return {str(p.relative_to(source)): {"bytes": p.stat().st_size, "sha256": digest(p)}
            for p in sorted(source.rglob("*")) if p.is_file() and p.name != "source-manifest.json"}


def require_same(actual, expected, what):
    changed = sorted(k for k in actual.keys() | expected.keys() if actual.get(k) != expected.get(k))
    if changed:
        raise SystemExit(f"{what}: {len(changed)} files differ, first: {changed[:5]}")


def unpack(archive, target):
    with tarfile.open(archive) as tar:
        tar.extractall(target, filter="data")


def prepare(args):
    source = args.output / "source"
    source.mkdir(parents=True)
    for name, expected in ASSETS.items():
        if digest(args.assets / name) != expected:
            raise SystemExit("asset differs: " + name)
    if digest(BASE_MANIFEST) != BASE_SHA:
        raise SystemExit("base manifest differs")
    unpack(args.assets / "native-source.tar.gz", source)
    for name, entry in json.loads((args.assets / "e305-overlay.json").read_text())["files"].items():
        path = source / name
        if not path.resolve().is_relative_to(source.resolve()):
            raise SystemExit("overlay path: " + name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(base64.b64decode(entry["base64"]))
    unpack(args.assets / "current-delta.tar.gz", source)
    manifest = json.loads(BASE_MANIFEST.read_text())
    require_same(inventory(source), manifest["files"], "source of the current framework")

    for name in PATCHES:
        subprocess.run(["git", "apply", "--whitespace=nowarn", str(HERE / name)], cwd=source, check=True,
                       env={**os.environ, "GIT_CEILING_DIRECTORIES": str(source.resolve().parent)})
    files = inventory(source)
    if files == manifest["files"]:
        raise SystemExit("the patches changed nothing")
    manifest.update(files=files, predecessorSourceManifestSHA256=BASE_SHA, runtimeBuildDate=BUILD_DATE,
                    sourceLinkPatches={name: digest(HERE / name) for name in PATCHES})
    (source / "source-manifest.json").write_text(json.dumps(manifest, sort_keys=True, indent=2, ensure_ascii=False) + "\n")

    with tarfile.open(args.assets / "native-dependencies.tar.gz") as tar:
        for platform in ("ios-arm64", "ios-arm64-sim"):
            target = source / "heart/deps/libs" / platform / "libtantivy_go.a"
            target.parent.mkdir(parents=True)
            with tar.extractfile(platform + "/libtantivy_go.a") as incoming, target.open("wb") as outgoing:
                shutil.copyfileobj(incoming, outgoing)
    print("runtime identity:", digest(source / "source-manifest.json"))


def build(args):
    output, go = args.output.resolve(), args.go.resolve()
    source = output / "source"
    manifest = json.loads((source / "source-manifest.json").read_text())
    identity = digest(source / "source-manifest.json")
    actual = {k: v for k, v in inventory(source).items() if not k.endswith("/libtantivy_go.a")}
    require_same(actual, manifest["files"], "prepared source")
    platform = {"simulator": "ios-arm64-sim", "device": "ios-arm64"}[args.slice]
    work = output / args.slice
    for name in ("tools", "tmp", "workspace"):
        (work / name).mkdir(parents=True)
    (work / "workspace/go.work").write_text(
        "go 1.27.4\n\nuse (\n" + "".join(f"\t{source / m}\n" for m in MODULES) + ")\n")
    shutil.copyfile(source / "go.work.sum", work / "workspace/go.work.sum")
    shutil.copyfile(HERE / "go_shim.sh", work / "tools/go")
    (work / "tools/go").chmod(0o755)
    env = {**os.environ, "GOROOT": str(go.parents[1]), "GOTOOLCHAIN": "local", "CGO_ENABLED": "1",
           "GOWORK": str(work / "workspace/go.work"), "GOBIN": str(work / "tools"), "GOFLAGS": f"-p={args.jobs}",
           "TMPDIR": str(work / "tmp"), "GOTMPDIR": str(work / "tmp"), "GOPATH": str(output / "go-state"),
           "GOMEMLIMIT": "2GiB", "SOURCE_LINKS_GO": str(go), "SOURCE_LINKS_WORKSPACE": str(work / "workspace"),
           "SOURCE_LINKS_MOBILE": manifest["gomobileVersion"],
           "PATH": f"{work / 'tools'}:{go.parent}:{os.environ['PATH']}"}
    env.setdefault("GOMODCACHE", str(output / "go-mod"))

    def run(*argv, **options):
        print("+", argv[0], *argv[1:3], flush=True)
        return subprocess.run([str(a) for a in argv], check=True, env=env, cwd=source / "heart", **options)

    run(go, "install", "golang.org/x/mobile/cmd/gomobile", "golang.org/x/mobile/cmd/gobind")
    run(work / "tools/gomobile", "init")
    heart, version = "github.com/anyproto/anytype-heart/util/vcs.", "github.com/anyproto/any/internal/version."
    pins = manifest["sourcePins"]
    flags = " ".join("-X " + pair for pair in (
        f"{heart}GitSummary=pinkha-dual-runtime-v1-{identity}", f"{heart}GitCommit={pins['heart']}",
        f"{version}Version=v0.5.0-pinkha.dual.1-{identity}", f"{version}Commit={pins['any']}",
        f"{version}BuildDate={BUILD_DATE}"))
    framework = work / "Lib.xcframework"
    run(work / "tools/gomobile", "bind", "-tags", " ".join(manifest["tags"]), "-ldflags", flags,
        "-target=" + {"simulator": "iossimulator/arm64", "device": "ios/arm64"}[args.slice],
        "-iosversion=" + manifest["deploymentTarget"], "-o", framework, *manifest["packages"])
    library, = plistlib.loads((framework / "Info.plist").read_bytes())["AvailableLibraries"]
    binary = framework / library["LibraryIdentifier"] / library["LibraryPath"] / "Lib"
    packed = work / "Lib-with-tantivy.a"
    run("xcrun", "libtool", "-static", "-o", packed, binary, source / "heart/deps/libs" / platform / "libtantivy_go.a")
    packed.replace(binary)
    symbols = run("xcrun", "nm", "--no-llvm-bc", "-gU", binary, capture_output=True, text=True).stdout.split()
    if symbols.count("_crosscall2") != 1:
        raise SystemExit("exactly one Go runtime is required")
    print("framework:", framework, "\nbinary SHA-256:", digest(binary), "\nruntime identity:", identity)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(required=True)
    command = commands.add_parser("prepare")
    command.add_argument("--assets", type=Path, required=True)
    command.set_defaults(run=prepare)
    command.add_argument("--output", type=Path, required=True)
    command = commands.add_parser("build")
    command.add_argument("--output", type=Path, required=True)
    command.add_argument("--slice", choices=("simulator", "device"), required=True)
    command.add_argument("--go", type=Path, required=True)
    command.add_argument("--jobs", type=int, default=4)
    command.set_defaults(run=build)
    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
