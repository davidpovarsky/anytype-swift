"""Stage the external engine without replacing Ktavim's verified Hanlin host or UI."""
from pathlib import Path
import tempfile

from application_source import digest, git, physical_inventory, regular_bytes, require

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


def project(base: Path, target: Path, changes: dict[str, bytes], *, check=False) -> None:
    """Keep exactly one physical definition of every shared module, including nested packages."""
    base = base.resolve(strict=True)
    source, folder = base, target
    for child in (*SOURCES.parts, None):
        if not check:
            folder.mkdir()
        if folder.is_symlink() or not folder.is_dir():
            raise ValueError("Unexpected changes in the bridge projection")
        names = set()
        for original in source.iterdir():
            name = original.name
            if source == base and name not in {"Package.swift", "Packages", "AI_HLY", "Vendor"}:
                continue
            names.add(name)
            if name == child:
                continue
            path = folder / name
            if child is None and name in changes:
                if not check:
                    path.write_bytes(changes[name])
                if path.is_symlink() or path.read_bytes() != changes[name]:
                    raise ValueError("Unexpected changes to the pinned bridge")
            else:
                if not check:
                    path.symlink_to(original, target_is_directory=original.is_dir())
                if not path.is_symlink() or path.readlink() != original:
                    raise ValueError("Unexpected changes to shared Hanlin modules")
        if source == base and check:
            names.add(MARKER)
        if check and names != {entry.name for entry in folder.iterdir()}:
            raise ValueError("Unexpected changes in the bridge projection")
        if child is None:
            if not changes.keys() <= names:
                raise ValueError("Missing original bridge source")
        else:
            source, folder = source / child, folder / child


def prepare(root: Path, repo: Path, record: dict, *, check: bool) -> None:
    """Called only after the original installer and its full inventory check pass."""
    require(record["revision"] == HOST, "Wrong host SDK revision")
    base = root / "Dependencies/Hanlin"
    target = root / "Dependencies/Agents/Hanlin"
    require(target.resolve() == target, "Invalid derived SDK path")
    original = inputs(repo, HOST, HOST_TREE)
    engine = inputs(repo, BRIDGE, BRIDGE_TREE)
    require(original.keys() == engine.keys(), "The reviewed engine source set changed")
    changes = {}
    for name, body in engine.items():
        row = record["inventory"][(SOURCES / name).as_posix()]
        require(row["kind"] == "file" and row["sha256"] == digest(original[name])
                and regular_bytes(base / SOURCES / name) == original[name],
                "Installed external bridge differs from the original host")
        if original[name] != body:
            changes[name] = body

    def verify(path: Path) -> None:
        require(regular_bytes(path / MARKER) == STAMP, "Unmanaged derived SDK")
        project(base, path, changes, check=True)
        tracked = {name: row["originalSource"] for name, row in record["inventory"].items()
                   if "originalSource" in row}
        require(physical_inventory(base, tracked) == record["inventory"],
                "Unexpected changes to the original application SDK")

    if target.exists():
        require(regular_bytes(target / MARKER) == STAMP, "Unmanaged derived SDK")
    if check:
        require(target.exists(), "Prepare the derived SDK before checking it")
        verify(target)
    else:
        target.parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
            stage = Path(tmp) / "Hanlin"
            project(base, stage, changes)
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
