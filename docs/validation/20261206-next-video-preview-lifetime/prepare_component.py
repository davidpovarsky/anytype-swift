#!/usr/bin/env python3
"""Stage exact whole original VideoPreview files; this module never invokes Swift.

Called by the reviewed native controller only after ownership/resource admission.
The generated manifest is an explicitly separate downstream test harness.
No original App project, package, SDK, cache implementation or generator is edited.
"""
import hashlib
import json
import os
from pathlib import Path as P
import stat

AGENT = "agent-3f0aa566e5f5467cb3a39b8f30884658"
CONVERSATION = "conv-255b921ab603498188a57fe1ea49dfdb"
ROOT = P("/Users/m1/builds/pinkha-next-video-preview-255b921a")
PRODUCT = "Anytype/Sources/ServiceLayer/VideoPreviewStorage/VideoPreviewStorage.swift"
FIXTURE = "AnyTypeTests/Services/VideoPreviewStorageLifetimeTests.swift"
APP_PIN = "Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved"
DOC = "docs/validation/20261206-next-video-preview-lifetime"
PRODUCT_BLOBS = {
    "baseline10": "63ca768c8b4a6eabff0ecc85730c4e22ed4875a9",
    "candidate10": "7375dca619d5c552eb9ad7c8cb1d2c8aa9ef8e6a",
}
FIXTURE_BLOB = "4256d8eff9f490c5d9a859f5ce903c9ad65126ef"
CACHE = {"identity": "cache", "kind": "remoteSourceControl",
         "location": "https://github.com/hyperoslo/Cache.git",
         "state": {"revision": "24e47109e31b2031cb26e25cc1b81b607496066c", "version": "7.4.0"}}

def blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def regular(path):
    path = P(path)
    s = path.lstat()
    assert stat.S_ISREG(s.st_mode) and s.st_uid == 501 and not path.is_symlink()
    assert path.resolve() == path
    return path.read_bytes()

def read_inputs(repo, cohort):
    repo = P(repo)
    assert repo == ROOT/"source" and repo.resolve() == repo
    product, fixture, pin = (regular(repo/x) for x in (PRODUCT, FIXTURE, APP_PIN))
    assert blob(product) == PRODUCT_BLOBS[cohort]
    assert blob(fixture) == FIXTURE_BLOB
    actual = [x for x in json.loads(pin)["pins"] if x.get("identity") == "cache"]
    assert actual == [CACHE], "Original App Cache pin differs"
    manifest = regular(repo/DOC/"ComponentPackage.swift")
    assert b'24e47109e31b2031cb26e25cc1b81b607496066c' in manifest
    return {
        "Package.swift": manifest,
        "Sources/OriginalVideoPreviewComponent/VideoPreviewStorage.swift": product,
        "Tests/OriginalVideoPreviewComponentTests/VideoPreviewStorageLifetimeTests.swift": fixture,
    }, {"product": {"originalPath": PRODUCT, "gitBlob": blob(product), "sha256": sha(product)},
        "fixture": {"originalPath": FIXTURE, "gitBlob": blob(fixture), "sha256": sha(fixture)},
        "originalAppPin": {"path": APP_PIN, "gitBlob": blob(pin), "sha256": sha(pin), "cache": CACHE},
        "entireOriginalFilesCopiedWithoutAdaptation": True,
        "newPackageResolved": "Must be produced by the actual original Xcode resolver, then pinned and verified before native test."}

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
    owner = {"schema": "pinkha-original-video-component/1", "agent_id": AGENT,
             "conversation_id": CONVERSATION, "root": str(component), "source": source,
             "cohort": cohort, "files": inventory}
    path = component/".original-component-owner.json"
    tmp = path.with_name(path.name + ".next-" + str(os.getpid()))
    with tmp.open("x") as f:
        json.dump(owner, f, indent=2, sort_keys=True); f.write("\n"); f.flush(); os.fsync(f.fileno())
    os.replace(tmp, path)
    checked_existing(component, inventory)
    return component, inventory, provenance
