"""Read-only verifier for the one original copied Hanlin application snapshot.

Loaded only from exact hash-verified bytes by the reviewed collector/build caller.
No CLI, subprocess, Git, source writes, cache traversal, cleanup or build action.
A successful proof covers current bodies, modes, membership and original three
symlinks; supplierRevision is historical provenance, never a current Git HEAD.
"""
from pathlib import Path, PurePosixPath
import datetime
import hashlib
import json
import os
import platform
import pwd
import re
import stat
import time

CONTRACT_SHA256 = "ee17f604cbec9b93cad1a785d06281764a8ea0a935442f1dfb10a46190ee8ec1"
ROOT = Path("/Users/m1/builds/pro02-original-renderer-20261201/Dependencies/Hanlin")
BASE = Path("/Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor")
SOURCE = "c629be50c471258497f9f166a47d159beaf99486"
COUNTS = {"entries": 27164, "files": 24098, "directories": 3063, "symlinks": 3,
          "fileBytes": 938029588}
LIMIT_SECONDS = 160
MAX_METADATA_BYTES = 8 * 1024 * 1024
MAX_METADATA_TOTAL = 20 * 1024 * 1024
MAX_EXCLUSIONS = 256

class SnapshotRefusal(RuntimeError):
    pass

def need(value, reason):
    if not value:
        raise SnapshotRefusal(reason)

def tick(deadline):
    need(time.monotonic() < deadline, "hanlin-snapshot-read-deadline")

def identity(st):
    return (st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid,
            st.st_size, st.st_mtime_ns, st.st_ctime_ns)

def pairs_unique(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, "hanlin-duplicate-json-key")
        result[key] = value
    return result

def decode(body):
    return json.loads(body.decode("utf-8", "strict"), object_pairs_hook=pairs_unique)

def relative(name):
    need(isinstance(name, str) and 0 < len(name.encode("utf-8")) <= 4096 and
         "\0" not in name, "hanlin-relative-path-shape")
    p = PurePosixPath(name)
    need(not p.is_absolute() and str(p) == name and "." not in p.parts and
         ".." not in p.parts and len(p.parts) <= 64, "hanlin-relative-path-refused")
    return p

def read_metadata(path, row, deadline, maximum=MAX_METADATA_BYTES):
    tick(deadline)
    need(path.is_absolute() and path.resolve() == path, "hanlin-metadata-canonical-path")
    before = path.lstat()
    need(stat.S_ISREG(before.st_mode) and before.st_uid == 501 and
         before.st_size == row["bytes"] <= maximum, "hanlin-metadata-type-owner-size")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    chunks = []
    try:
        need(identity(os.fstat(fd)) == identity(before), "hanlin-metadata-open-race")
        count = 0
        while True:
            tick(deadline)
            chunk = os.read(fd, 1 << 20)
            if not chunk:
                break
            count += len(chunk)
            need(count <= maximum, "hanlin-metadata-read-bound")
            chunks.append(chunk)
        need(identity(os.fstat(fd)) == identity(before), "hanlin-metadata-fd-drift")
    finally:
        os.close(fd)
    need(identity(path.lstat()) == identity(before), "hanlin-metadata-path-drift")
    body = b"".join(chunks)
    need(len(body) == row["bytes"] and hashlib.sha256(body).hexdigest() == row["sha256"],
         "hanlin-metadata-hash-drift:" + path.name)
    return body, identity(before)

def row_counts(rows):
    need(isinstance(rows, dict) and len(rows) <= 27194, "hanlin-inventory-row-count-bound")
    result = {"entries": len(rows), "files": 0, "directories": 0, "symlinks": 0,
              "fileBytes": 0}
    for name, row in rows.items():
        p = relative(name)
        need(not (p.parts[0] in (".git", ".hanlin-sdk") or
                  any(x in (".build", ".swiftpm") for x in p.parts)),
             "hanlin-original-source-behind-exclusion")
        need(isinstance(row, dict) and type(row.get("mode")) is int and
             0 <= row["mode"] <= 0o7777, "hanlin-inventory-row-mode")
        kind = row.get("kind")
        need(kind in ("file", "directory", "symlink"), "hanlin-inventory-kind")
        needed = {"kind", "mode"}
        if kind != "directory":
            needed |= {"bytes", "sha256"}
            need(type(row.get("bytes")) is int and 0 <= row["bytes"] <= 1 << 30 and
                 isinstance(row.get("sha256"), str) and
                 re.fullmatch("[0-9a-f]{64}", row["sha256"]) is not None,
                 "hanlin-inventory-file-bound")
        if kind == "symlink":
            needed.add("target")
            need(isinstance(row.get("target"), str) and row["target"] and
                 not os.path.isabs(row["target"]) and
                 len(os.fsencode(row["target"])) == row["bytes"] and
                 hashlib.sha256(os.fsencode(row["target"])).hexdigest() == row["sha256"],
                 "hanlin-inventory-link-data")
        need(needed <= set(row) <= needed | {"originalSource"}, "hanlin-inventory-row-fields")
        if "originalSource" in row:
            original = row["originalSource"]
            need(isinstance(original, dict) and set(original) == {"mode", "gitBlob"} and
                 original["mode"] in ("100644", "100755", "120000") and
                 re.fullmatch("[0-9a-f]{40}", original["gitBlob"]) is not None,
                 "hanlin-original-source-witness")
        result[{"file": "files", "directory": "directories", "symlink": "symlinks"}[kind]] += 1
        if kind == "file":
            result["fileBytes"] += row["bytes"]
        for parent in p.parents:
            if str(parent) != ".":
                need(str(parent) in rows and rows[str(parent)]["kind"] == "directory",
                     "hanlin-inventory-parent-not-directory")
    return result

def physical_row(row):
    return {k: row[k] for k in ("kind", "mode", "bytes", "sha256", "target") if k in row}

def closure_digest(rows):
    value = hashlib.sha256()
    for name in sorted(rows):
        body = json.dumps({"path": name, **physical_row(rows[name])},
                          sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode()
        value.update(len(body).to_bytes(8, "big"))
        value.update(body)
    return value.hexdigest()

def load_original_contract(path, deadline):
    path = Path(path)
    tick(deadline)
    need(path.name == "hanlin-snapshot-inputs.json" and path.resolve() == path and
         path.is_absolute(), "hanlin-contract-file-name")
    before = path.lstat()
    need(stat.S_ISREG(before.st_mode) and before.st_uid == 501 and
         0 < before.st_size <= 65536, "hanlin-contract-file-bound")
    row = {"bytes": before.st_size, "sha256": CONTRACT_SHA256}
    body, contract_state = read_metadata(path, row, deadline, maximum=65536)
    contract = decode(body)
    need(contract["schema"] == "pro02-original-renderer-hanlin-copied-snapshot-contract/1" and
         contract["sourceCommit"] == SOURCE and contract["root"] == str(ROOT) and
         contract["gitRevisionOfCurrentSnapshot"] is None and contract["exactCounts"] == COUNTS,
         "hanlin-fixed-snapshot-contract")
    need(contract["originalExclusions"] ==
         {"rootNames": [".git", ".hanlin-sdk"], "anyDirectoryNames": [".build", ".swiftpm"]} and
         contract["bounds"] == {"maxMetadataFileBytes": MAX_METADATA_BYTES,
         "maxMetadataTotalBytes": MAX_METADATA_TOTAL, "maxExcludedDirectories": MAX_EXCLUSIONS,
         "maxPathUTF8Bytes": 4096, "maxDepth": 64, "maxFileBytes": 1 << 30,
         "maxVerificationSeconds": LIMIT_SECONDS}, "hanlin-fixed-snapshot-bounds")
    inputs = contract["inputs"]
    need(len(inputs) == 9 and sum(x["bytes"] for x in inputs.values()) <= MAX_METADATA_TOTAL,
         "hanlin-metadata-total-bound")
    loaded, states, input_rows = {}, {str(path): contract_state}, []
    for role, item in sorted(inputs.items()):
        tick(deadline)
        p = Path(item["path"])
        need(p.is_relative_to(BASE / "original-framework-r1-input") or
             p.is_relative_to(ROOT.parent.parent / "Tools/Hanlin"), "hanlin-original-input-scope")
        raw, states[str(p)] = read_metadata(p, item, deadline)
        loaded[role] = raw if role in ("copier", "originalInventorySource") else decode(raw)
        input_rows.append({"role": role, **item})
    original = loaded["originalInventory"]
    expected = loaded["expectedInventory"]
    application = loaded["applicationContract"]
    need(original["schema"] == "pinkha-hanlin-original-application-source-v1" and
         original["mode"] == "application-v1" and original["revision"] == contract["supplierRevision"] and
         original["contractSHA256"] == inputs["applicationContract"]["sha256"] and
         original["excludedInstallationMetadata"] == [".git", ".hanlin-sdk", "**/.build", "**/.swiftpm"] and
         original["products"] == application["products"] and
         application["revision"] == contract["supplierRevision"] and
         application["destination"] == "Dependencies/Hanlin", "hanlin-original-installation-provenance")
    original_rows = original["inventory"]
    oc = row_counts(original_rows)
    need({k: oc[k] for k in contract["originalCounts"]} == contract["originalCounts"],
         "hanlin-original-inventory-counts")
    ec = row_counts(expected)
    need({k: ec[k] for k in COUNTS if k != "fileBytes"} ==
         {k: COUNTS[k] for k in COUNTS if k != "fileBytes"}, "hanlin-copy-inventory-counts")
    copy = loaded["copyReceipt"]
    need(copy["exitCode"] == 0 and copy["newNativeBinaryBuilt"] is False and
         copy["sourceCommit"] == contract["originalSourceCommit"] and
         copy["supplierRevision"] == contract["supplierRevision"] and
         copy["source"] == contract["copySource"] and copy["destination"] == str(ROOT) and
         copy["inventorySHA256"] == inputs["originalInventory"]["sha256"] and
         copy["copiedFileCount"] == COUNTS["files"] and copy["copiedBytes"] == COUNTS["fileBytes"] and
         copy["sameSourceExpoReplacements"] == ["ExpoUI", "ExpoAsset"], "hanlin-copy-receipt")
    expo = loaded["expo"]
    need(isinstance(expo, list) and [x["artifact"] for x in expo] == ["ExpoUI", "ExpoAsset"],
         "hanlin-expo-replacement-set")
    prefixes = tuple("Packages/HanlinExpoRuntime/Artifacts/" + x["artifact"] + ".xcframework" for x in expo)
    outside = lambda name: not any(name == p or name.startswith(p + "/") for p in prefixes)
    need({k: v for k, v in expected.items() if outside(k)} ==
         {k: v for k, v in original_rows.items() if outside(k)},
         "hanlin-copy-delta-outside-original-expo")
    for replacement, prefix in zip(expo, prefixes):
        source_receipt = replacement["sourceReceipt"]
        need(source_receipt["inputSHA256"] == "71ac47dfa9c31a56ee999e58ff7b0fbff017ccb9382c863730227fe729be3dd9" and
             source_receipt["xcode"] == "Xcode 27.0\nBuild version 27A266a" and
             source_receipt["podLockSHA256"] == "a0601f630a059be7a392408ff0bed39c9c03ad6fd3eb7526cd527050e5bb9b6c",
             "hanlin-original-expo-toolchain-lock")
        files = replacement["files"]
        need(len(files) == replacement["priorReplacementTree"]["fileCount"] and
             sum(x["bytes"] for x in files) == replacement["priorReplacementTree"]["bytes"],
             "hanlin-expo-replacement-counts")
        mapped = {}
        for row in files:
            name = prefix + "/" + str(relative(row["path"]))
            need(name not in mapped and row["kind"] == "file", "hanlin-expo-member")
            mapped[name] = {k: v for k, v in row.items() if k != "path"}
        actual = {k: v for k, v in expected.items()
                  if k.startswith(prefix + "/") and v["kind"] == "file"}
        need(actual == mapped and expected[prefix] == {"kind": "directory", "mode": 0o755} and
             all(v["kind"] in ("file", "directory") for k, v in expected.items()
                 if k == prefix or k.startswith(prefix + "/")), "hanlin-expo-copy-inventory")
    effective = {name: dict(row) for name, row in expected.items()}
    patches = {}
    for overlay in contract["overlays"]:
        name = str(relative(overlay["path"]))
        receipt = loaded[overlay["receipt"]]
        need(receipt["schema"] == "pinkha-hanlin-consumer-source-overlay-v1" and
             receipt["supplierRevision"] == contract["supplierRevision"] and
             receipt["source"] == contract["copySource"] + "/" + name and
             receipt["originalSHA256"] == overlay["originalSHA256"] and
             receipt["patchedSHA256"] == overlay["sha256"] and
             expected[name]["kind"] == "file" and expected[name]["sha256"] == overlay["originalSHA256"] and
             expected[name]["mode"] == overlay["mode"], "hanlin-consumer-overlay-provenance")
        patches[name] = [overlay["originalSHA256"], overlay["sha256"]]
        effective[name].update(bytes=overlay["bytes"], sha256=overlay["sha256"])
    need(len(patches) == 2 and copy["consumerPatches"] == patches and row_counts(effective) == COUNTS,
         "hanlin-exact-two-overlay-byte-closure")
    for name, row in contract["generated"].items():
        need(effective[name]["kind"] == "file" and
             all(effective[name][key] == value for key, value in row.items()) and
             all(original["generated"][name][key] == value for key, value in row.items()),
             "hanlin-original-generated-profile")
    for name, checksum in application["manifestInputs"].items():
        need(effective[name]["kind"] == "file" and effective[name]["sha256"] == checksum,
             "hanlin-original-manifest-input")
    need(closure_digest(original_rows) == contract["originalPhysicalSnapshotSHA256"] and
         closure_digest(expected) == contract["expectedPhysicalSnapshotSHA256"] and
         closure_digest(effective) == contract["effectiveSnapshotSHA256"],
         "hanlin-pinned-metadata-derivation-drift")
    need([{"path": name, **effective[name]} for name in sorted(effective)
          if effective[name]["kind"] == "symlink"] == contract["symlinks"],
         "hanlin-three-original-literal-links")
    return contract, effective, states, input_rows

def scan_current(expected, deadline, *, hash_files):
    tick(deadline)
    need(ROOT.resolve() == ROOT, "hanlin-root-not-canonical")
    before_root = ROOT.lstat()
    need(stat.S_ISDIR(before_root.st_mode) and before_root.st_uid == 501, "hanlin-root-owner")
    root_fd = os.open(ROOT, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    states, rows, excluded = {}, {}, {}
    total = 0
    try:
        need(identity(os.fstat(root_fd)) == identity(before_root), "hanlin-root-open-race")
        def walk(fd, prefix, depth):
            nonlocal total
            tick(deadline)
            need(depth <= 64, "hanlin-tree-depth-bound")
            start = os.fstat(fd)
            need(stat.S_ISDIR(start.st_mode) and start.st_uid == 501, "hanlin-directory-owner")
            states[prefix] = identity(start)
            names = []
            with os.scandir(fd) as entries:
                for entry in entries:
                    tick(deadline)
                    need(len(names) < COUNTS["entries"] + MAX_EXCLUSIONS,
                         "hanlin-directory-count-bound")
                    names.append(entry.name)
            names.sort()
            for name in names:
                tick(deadline)
                rel = name if not prefix else prefix + "/" + name
                relative(rel)
                st = os.stat(name, dir_fd=fd, follow_symlinks=False)
                need(st.st_uid == 501, "hanlin-member-owner:" + rel)
                ignored = name in (".build", ".swiftpm") or (not prefix and name in (".git", ".hanlin-sdk"))
                if ignored:
                    need(rel not in expected and stat.S_ISDIR(st.st_mode) and
                         not stat.S_ISLNK(st.st_mode), "hanlin-excluded-metadata-type:" + rel)
                    need(len(excluded) < MAX_EXCLUSIONS, "hanlin-exclusion-count-bound")
                    excluded[rel] = {"kind": "directory", "mode": stat.S_IMODE(st.st_mode), "uid": st.st_uid}
                    states[rel] = identity(st)
                    continue  # Original exact exclusion; no child enumeration or body claim.
                need(rel in expected, "hanlin-unexpected-snapshot-member:" + rel)
                row = expected[rel]
                need(rel not in rows and stat.S_IMODE(st.st_mode) == row["mode"],
                     "hanlin-member-mode-or-duplicate:" + rel)
                kind = row["kind"]
                if kind == "directory":
                    need(stat.S_ISDIR(st.st_mode), "hanlin-member-not-directory:" + rel)
                    child = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
                    try:
                        need(identity(os.fstat(child)) == identity(st), "hanlin-directory-open-race:" + rel)
                        rows[rel] = {"kind": kind, "mode": row["mode"]}
                        walk(child, rel, depth + 1)
                    finally:
                        os.close(child)
                elif kind == "symlink":
                    need(stat.S_ISLNK(st.st_mode), "hanlin-member-not-link:" + rel)
                    target = os.readlink(name, dir_fd=fd)
                    raw = os.fsencode(target)
                    need(target == row["target"] and len(raw) == row["bytes"] and
                         hashlib.sha256(raw).hexdigest() == row["sha256"] and
                         not os.path.isabs(target) and
                         (ROOT / rel).resolve().is_relative_to(ROOT), "hanlin-original-link-drift:" + rel)
                    rows[rel] = {"kind": kind, "mode": row["mode"], "bytes": len(raw),
                                 "sha256": hashlib.sha256(raw).hexdigest(), "target": target}
                else:
                    need(stat.S_ISREG(st.st_mode) and st.st_size == row["bytes"],
                         "hanlin-member-file-type-or-size:" + rel)
                    total += st.st_size
                    need(total <= COUNTS["fileBytes"], "hanlin-current-byte-bound")
                    checksum = row["sha256"]
                    if hash_files:
                        file_fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=fd)
                        try:
                            need(identity(os.fstat(file_fd)) == identity(st), "hanlin-file-open-race:" + rel)
                            h, read = hashlib.sha256(), 0
                            while True:
                                tick(deadline)
                                chunk = os.read(file_fd, 1 << 20)
                                if not chunk:
                                    break
                                read += len(chunk)
                                need(read <= row["bytes"], "hanlin-file-read-bound:" + rel)
                                h.update(chunk)
                            need(read == row["bytes"] and identity(os.fstat(file_fd)) == identity(st),
                                 "hanlin-file-changed-during-read:" + rel)
                            checksum = h.hexdigest()
                        finally:
                            os.close(file_fd)
                        need(checksum == row["sha256"], "hanlin-current-body-drift:" + rel)
                    rows[rel] = {"kind": kind, "mode": row["mode"], "bytes": st.st_size,
                                 "sha256": checksum}
                need(identity(os.stat(name, dir_fd=fd, follow_symlinks=False)) == identity(st),
                     "hanlin-path-changed-during-read:" + rel)
                states[rel] = identity(st)
            need(identity(os.fstat(fd)) == identity(start), "hanlin-directory-membership-drift:" + prefix)
        walk(root_fd, "", 0)
        need(identity(os.fstat(root_fd)) == identity(before_root), "hanlin-root-fd-drift")
    finally:
        os.close(root_fd)
    need(identity(ROOT.lstat()) == identity(before_root), "hanlin-root-path-drift")
    need(set(rows) == set(expected) and total == COUNTS["fileBytes"], "hanlin-incomplete-snapshot-membership")
    return rows, states, excluded

class SnapshotVerification:
    """In-memory stability handle for one caller invocation; never persisted as authority."""
    def __init__(self, contract_path, deadline, phase):
        need(platform.system() == "Darwin" and os.getuid() == os.geteuid() == 501 and
             pwd.getpwuid(501).pw_name == "m1", "hanlin-original-normal-m1-required")
        began = time.monotonic()
        self.deadline = min(deadline, began + LIMIT_SECONDS)
        tick(self.deadline)
        self.contract, self.expected, self.metadata_states, input_rows = load_original_contract(
            contract_path, self.deadline)
        observed, self.states, self.excluded = scan_current(self.expected, self.deadline, hash_files=True)
        expected_digest = closure_digest(self.expected)
        observed_digest = closure_digest(observed)
        need(observed_digest == expected_digest, "hanlin-full-body-closure-drift")
        self.proof = {"schema": "pro02-original-renderer-hanlin-current-snapshot-proof/1",
            "state": "CURRENT_SNAPSHOT_VERIFIED_NO_BUILD_ACCEPTANCE", "phase": phase,
            "root": str(ROOT), "observerUID": 501, "sourceCommit": SOURCE,
            "supplierRevision": self.contract["supplierRevision"], "currentGitRevision": None,
            "sourceKind": self.contract["sourceKind"], "contractSHA256": CONTRACT_SHA256,
            "counts": dict(COUNTS), "effectiveSnapshotSHA256": expected_digest,
            "observedSnapshotSHA256": observed_digest, "digestEncoding":
            "SHA256 of sorted relative-path rows; each canonical ASCII JSON row is preceded by its 8-byte big-endian length; originalSource Git labels are provenance only.",
            "originalInputFiles": input_rows, "overlays": self.contract["overlays"],
            "excludedMetadata": self.excluded, "excludedContentsReadOrQualified": False,
            "actualBuildAccepted": False, "fileBodiesRehashedThisInvocation": COUNTS["files"],
            "observedUTC": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "seconds": time.monotonic() - began}
        self.check_unchanged(self.deadline)

    def check_unchanged(self, deadline):
        # No cached body acceptance in another invocation. This only brackets one
        # completed body scan while its caller still holds the original two flocks.
        deadline = min(deadline, self.deadline)
        tick(deadline)
        _, states, excluded = scan_current(self.expected, deadline, hash_files=False)
        need(states == self.states and excluded == self.excluded, "hanlin-snapshot-changed-within-observation")
        for path, before in self.metadata_states.items():
            tick(deadline)
            need(identity(Path(path).lstat()) == before, "hanlin-provenance-changed-within-observation")
        self.proof["metadataAndMembershipRechecked"] = True
        self.proof["stabilityCheckedUTC"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        return self.proof

def verify_snapshot(contract_path, *, deadline, phase):
    return SnapshotVerification(contract_path, deadline, phase)
