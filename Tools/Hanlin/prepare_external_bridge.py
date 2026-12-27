"""Stage the external engine without replacing Ktavim's verified Hanlin host or UI."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from application_source import CACHE_NAMES, digest, git, physical_inventory, regular_bytes, require

HOST = "9828bc009c6bd3d1de4ddbec4f30b329d64e1bf8"
BRIDGE = "c1e953e679d2ddfccf1612c713bb90f27c55651a"
SOURCES = Path("Packages/HanlinExternalBridge/Sources/HanlinExternalBridge")
HOST_TREE = "b9aa9e1352a00bb2effc5ada13b63724aa0144d0"
BRIDGE_TREE = "7e68d561c774dee4e9ff7efc26ff30600c765ef9"
MARKER = ".ktavim-bridge"
STAMP = f"{HOST}\n{BRIDGE}\n{BRIDGE_TREE}\n".encode()


def inputs(repo: Path, revision: str, tree: str) -> dict[str, bytes]:
    require(git(repo, "rev-parse", f"{revision}:{SOURCES}").decode().strip() == tree,
            "Unexpected external bridge source tree")
    result = {}
    for name in git(repo, "ls-tree", "--name-only", tree).decode().splitlines():
        require(Path(name).name == name and name.endswith(".swift"), "Invalid engine source")
        result[name] = git(repo, "show", f"{tree}:{name}")
    return result


def clone_host(base: Path, target: Path) -> None:
    target.mkdir()
    for item in base.iterdir():
        if item.name in CACHE_NAMES or item.name in (".git", ".hanlin-sdk"):
            continue
        # Copy-on-write keeps Apple's native artifacts isolated without duplicating their storage.
        if sys.platform == "darwin":
            subprocess.run(["cp", "-cpR", item, target], check=True)
        elif item.is_symlink() or not item.is_dir():
            shutil.copy2(item, target, follow_symlinks=False)
        else:
            shutil.copytree(item, target / item.name, symlinks=True)


def prepare(root: Path, repo: Path, record: dict, *, check: bool) -> None:
    """Called only after the original installer and its full inventory check pass."""
    require(record["revision"] == HOST, "Wrong host SDK revision")
    base = root / "Dependencies/Hanlin"
    target = root / "Dependencies/Agents/Hanlin"
    require(target.resolve() == target, "Invalid derived SDK path")
    original = inputs(repo, HOST, HOST_TREE)
    engine = inputs(repo, BRIDGE, BRIDGE_TREE)
    require(original.keys() == engine.keys(), "The reviewed engine source set changed")
    expected = {name: {k: v for k, v in row.items() if k != "originalSource"}
                for name, row in record["inventory"].items()}
    for name, body in engine.items():
        row = expected[(SOURCES / name).as_posix()]
        require(row["kind"] == "file" and row["sha256"] == digest(original[name]),
                "Installed external bridge differs from the original host")
        row.update(bytes=len(body), sha256=digest(body))

    def verify(path: Path) -> None:
        actual = physical_inventory(path, {})
        actual.pop(MARKER)
        require(actual == expected, "Unexpected changes outside the verified engine replacement")

    if target.exists():
        require(regular_bytes(target / MARKER) == STAMP, "Unmanaged derived SDK")
    if check:
        require(target.exists(), "Prepare the derived SDK before checking it")
        verify(target)
    else:
        target.parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
            stage = Path(tmp) / "Hanlin"
            clone_host(base, stage)
            folder = stage / SOURCES
            require(folder.resolve() == folder, "Invalid staged engine path")
            for name, body in engine.items():
                path = folder / name
                require(regular_bytes(path) == original[name], "Unexpected staged engine source")
                path.write_bytes(body)
            with (stage / MARKER).open("xb") as marker:
                marker.write(STAMP)
            verify(stage)
            previous = Path(tmp) / "previous"
            if target.exists():
                target.rename(previous)
            try:
                stage.rename(target)
            except OSError:
                if previous.exists():
                    previous.rename(target)
                raise
    print(f"Verified Ktavim engine {BRIDGE} at {target}")
