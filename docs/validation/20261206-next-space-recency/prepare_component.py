#!/usr/bin/env python3
"""Stage whole original SpaceRecency service/fixture for a downstream consumer.

No Swift execution occurs in this module. The original AnytypeCore, Logger and
AppTarget packages remain in their qualified source checkout with all manifests,
targets, resources and original dependencies intact.
"""
import hashlib
import json
import os
from pathlib import Path as P
import stat

AGENT = "agent-3f0aa566e5f5467cb3a39b8f30884658"
CONVERSATION = "conv-255b921ab603498188a57fe1ea49dfdb"
ROOT = P("/Users/m1/builds/pinkha-next-space-recency-255b921a")
PRODUCT = "Anytype/Sources/ServiceLayer/SpaceRecency/SpaceRecencyStorage.swift"
FIXTURE = "AnyTypeTests/Services/SpaceRecencyStorageTests.swift"
APP_PIN = "Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved"
DOC = "docs/validation/20261206-next-space-recency"
PRODUCT_BLOBS = {
    "baseline9": "767f5ea8a3c55d56d3a9cfde09540b5a53631e58",
    "candidate9": "89dabea641dca102a47b65be2d8cd15de37a925f",
}
FIXTURE_BLOB = "d684d6f7c3326057c81dacdd4e7a73321f4c1502"
EXPECTED_PINS = {
    "pulse": "c102aaa266ac69a26d08ee6861da710283988e3b",
    "swift-log": "96a2f8a0fa41e9e09af4585e2724c4e825410b91",
    "swift-protobuf": "c6fe6442e6a64250495669325044052e113e990c",
}

def blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def regular(path):
    path = P(path)
    s = path.lstat()
    assert stat.S_ISREG(s.st_mode) and s.st_uid == 501 and not path.is_symlink()
    assert path.resolve() == path and s.st_size <= 64*1024**2
    return path.read_bytes()

def original_modules(repo):
    repo = P(repo)
    assert repo == ROOT/"source" and repo.resolve() == repo
    identity = json.loads(regular(repo/DOC/"original-module-identity.json"))
    assert identity["schema"] == "pinkha-original-space-recency-modules/1"
    assert identity["trackedFileCount"] == len(identity["files"]) == 68
    assert {x["path"] for x in identity["modules"]} == {
        "Modules/AnytypeCore", "Modules/Logger", "Modules/AppTarget"}
    result = {}
    for rel, expected in identity["files"].items():
        path = P(rel)
        assert not path.is_absolute() and ".." not in path.parts
        assert any(rel.startswith(x["path"]+"/") for x in identity["modules"])
        raw = regular(repo/rel)
        assert len(raw) == expected["bytes"] and blob(raw) == expected["gitBlob"], rel
        assert expected["gitMode"] in ["100644", "100755"]
        assert bool((repo/rel).lstat().st_mode & 0o111) == (expected["gitMode"] == "100755")
        result[rel] = {**expected, "sha256": sha(raw)}
    for rel, expected in identity["manifests"].items():
        assert result[rel]["sha256"] == expected
    # Exact membership of every original Swift target tree. Extra ignored Swift
    # files cannot be silently discovered by SwiftPM. Non-target resolver
    # metadata is separate from the unchanged complete tracked source snapshot.
    assert identity["compiledRoots"] == [
        "Modules/AnytypeCore/AnytypeCore", "Modules/AnytypeCore/Tests",
        "Modules/Logger/Sources", "Modules/AppTarget/Sources"]
    for root in identity["compiledRoots"]:
        nodes = {root: "directory"}
        for rel in result:
            if rel.startswith(root+"/"):
                nodes[rel] = "file"
                for parent in P(rel).parents:
                    if parent.as_posix() == root or parent.as_posix().startswith(root+"/"):
                        nodes[parent.as_posix()] = "directory"
        seen = set()
        pending = [repo/root]
        while pending:
            path = pending.pop()
            attrs = path.lstat()
            assert attrs.st_uid == 501 and not path.is_symlink() and path.resolve() == path
            rel = path.relative_to(repo).as_posix()
            kind = "directory" if stat.S_ISDIR(attrs.st_mode) else "file"
            assert kind == "directory" or stat.S_ISREG(attrs.st_mode)
            assert nodes.get(rel) == kind and rel not in seen, ("Original target membership", rel)
            seen.add(rel)
            if kind == "directory":
                pending.extend(sorted(path.iterdir(), key=str))
        assert seen == set(nodes)
    return {"identitySHA256": sha(regular(repo/DOC/"original-module-identity.json")),
            "files": result, "trackedFileCount": len(result),
            "compiledTargetMembershipExact": True, "originalPackageManifestsUnchanged": True}

def read_inputs(repo, cohort):
    repo = P(repo)
    assert repo == ROOT/"source" and repo.resolve() == repo
    product, fixture, pin = (regular(repo/x) for x in (PRODUCT, FIXTURE, APP_PIN))
    assert blob(product) == PRODUCT_BLOBS[cohort]
    assert blob(fixture) == FIXTURE_BLOB
    original_pins = {x["identity"]: x for x in json.loads(pin)["pins"]}
    assert all(original_pins[k]["state"]["revision"] == v for k, v in EXPECTED_PINS.items())
    modules = original_modules(repo)
    manifest = regular(repo/DOC/"ComponentPackage.swift")
    assert b'.package(name: "AnytypeCore", path: "../source/Modules/AnytypeCore")' in manifest
    return {
        "Package.swift": manifest,
        "Sources/OriginalSpaceRecencyComponent/SpaceRecencyStorage.swift": product,
        "Tests/OriginalSpaceRecencyComponentTests/SpaceRecencyStorageTests.swift": fixture,
    }, {"product": {"originalPath": PRODUCT, "gitBlob": blob(product), "sha256": sha(product)},
        "fixture": {"originalPath": FIXTURE, "gitBlob": blob(fixture), "sha256": sha(fixture)},
        "originalAppPin": {"path": APP_PIN, "gitBlob": blob(pin), "sha256": sha(pin),
                           "consumedPins": {k: original_pins[k] for k in EXPECTED_PINS}},
        "originalModules": modules,
        "entireOriginalFilesCopiedWithoutAdaptation": True,
        "originalLocalPackagesConsumedInPlace": True,
        "newPackageResolved": "Produced by the actual original Xcode resolver; all three original revisions verified before native test."}

def checked_existing(component, expected):
    component = P(component)
    target_roots = {"Sources", "Tests"}
    expected_nodes = {name: "directory" for name in target_roots}
    for rel in expected:
        relative = P(rel)
        assert not relative.is_absolute() and relative.as_posix() == rel
        assert ".." not in relative.parts
        if relative.parts[0] in target_roots:
            expected_nodes[rel] = "file"
            for parent in relative.parents:
                if parent != P("."):
                    expected_nodes[parent.as_posix()] = "directory"
        else:
            assert rel == "Package.swift", rel
    observed = set()
    pending = [component/name for name in sorted(target_roots)]
    while pending:
        path = pending.pop()
        attributes = path.lstat()
        assert attributes.st_uid == 501 and not path.is_symlink()
        assert path.resolve() == path
        relative = path.relative_to(component).as_posix()
        if stat.S_ISDIR(attributes.st_mode):
            kind = "directory"
        else:
            assert stat.S_ISREG(attributes.st_mode), relative
            kind = "file"
        assert expected_nodes.get(relative) == kind, ("Unexpected target input", relative, kind)
        assert relative not in observed
        observed.add(relative)
        if kind == "directory":
            pending.extend(sorted(path.iterdir(), key=str))
    assert observed == set(expected_nodes), ("Target input membership differs", observed)
    for rel, item in expected.items():
        raw = regular(component/rel)
        assert len(raw) == item["bytes"] and sha(raw) == item["sha256"], rel

def stage(repo, cohort, source, previous):
    component = ROOT/"component"
    files, provenance = read_inputs(repo, cohort)
    if os.path.lexists(component):
        st = component.lstat()
        assert stat.S_ISDIR(st.st_mode) and st.st_uid == 501 and not component.is_symlink()
        assert component.resolve() == component
        marker = json.loads(regular(component/".original-component-owner.json"))
        assert marker["agent_id"] == AGENT and marker["conversation_id"] == CONVERSATION
        assert marker["root"] == str(component)
        assert previous and previous["cache_reuse_safe"] is True
        assert previous["all_owned_processes_closed"] is True
        assert previous["component_input_manifest"] == marker["files"]
        checked_existing(component, marker["files"])
        if previous.get("resolved_pin"):
            resolved = regular(component/"Package.resolved")
            assert sha(resolved) == previous["resolved_pin"]["sha256"]
    else:
        assert previous is None
        component.mkdir(mode=0o700)
    for rel, raw in files.items():
        path = component/rel
        path.parent.mkdir(parents=True, exist_ok=True)
        assert path.parent.resolve() == path.parent
        if path.exists():
            assert not path.is_symlink() and stat.S_ISREG(path.lstat().st_mode)
            temp = path.with_name(path.name + ".next-" + str(os.getpid()))
            with temp.open("xb") as f:
                f.write(raw); f.flush(); os.fsync(f.fileno())
            os.replace(temp, path)
        else:
            with path.open("xb") as f:
                f.write(raw); f.flush(); os.fsync(f.fileno())
        assert regular(path) == raw, rel
    inventory = {rel: {"bytes": len(raw), "sha256": sha(raw), "gitBlob": blob(raw)}
                 for rel, raw in files.items()}
    owner = {"schema": "pinkha-original-space-recency-component/1", "agent_id": AGENT,
             "conversation_id": CONVERSATION, "root": str(component), "source": source,
             "cohort": cohort, "files": inventory}
    path = component/".original-component-owner.json"
    tmp = path.with_name(path.name + ".next-" + str(os.getpid()))
    with tmp.open("x") as f:
        json.dump(owner, f, indent=2, sort_keys=True); f.write("\n"); f.flush(); os.fsync(f.fileno())
    os.replace(tmp, path)
    checked_existing(component, inventory)
    return component, inventory, provenance
