"""Compare actual MVS and source metadata against the qualified four-module graph."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path

GRAPH_SHA = "a2c518a3053d2c27ba77d9bcd792d27dcc8eb7621dac20c1e2e260c9da630be9"
WORKSPACE_SUM_SHA = "161b3540da802c569e9a71805c179abebe2e258c9e93f5ba46dadd643c666023"
NATIVE_PREFIXES = {
    "github.com/anyproto/any": "any",
    "github.com/anyproto/any-sync": "sync",
    "github.com/anyproto/any-sync-sdk": "any/.runtime-artifacts/sdk-source",
    "github.com/anyproto/anytype-heart": "heart",
}

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def stream_json(raw):
    decoder, offset, values = json.JSONDecoder(), 0, []
    while offset < len(raw):
        while offset < len(raw) and raw[offset].isspace():
            offset += 1
        if offset == len(raw):
            break
        value, offset = decoder.raw_decode(raw, offset)
        values.append(value)
    return values

def checksum_authority(source, qualified_sum):
    require(digest(qualified_sum) == WORKSPACE_SUM_SHA, "qualified_workspace_checksums_changed")
    rows = set()
    for path in [qualified_sum, source / "go.work.sum"] + [
            source / prefix / "go.sum" for prefix in NATIVE_PREFIXES.values()]:
        for line in path.read_text().splitlines():
            columns = line.split()
            require(len(columns) == 3 and columns[2].startswith("h1:"), "invalid_original_checksum_line")
            rows.add(tuple(columns))
    return rows

def qualify(graph_path, observed_raw, source, qualified_sum, generated=None):
    require(digest(graph_path) == GRAPH_SHA, "qualified_native_graph_changed")
    pinned = json.loads(Path(graph_path).read_bytes())
    expected = {m["Path"]: m for m in pinned["modules"]}
    actual_rows = stream_json(observed_raw)
    actual = {m["Path"]: m for m in actual_rows}
    require(len(actual) == len(actual_rows), "duplicate_actual_module")
    require(len(expected) == pinned["moduleCount"] == 764, "qualified_native_graph_inventory")
    require(set(actual) == set(expected) | ({"gobind"} if generated else set()),
            "actual_module_inventory_changed")
    if generated:
        bridge = actual["gobind"]
        require(bridge.get("Main") is True and bridge.get("Dir") == str(generated)
                and bridge.get("Version") is None and bridge.get("Replace") is None,
                "generated_module_not_owned_main")
    authority = checksum_authority(source, qualified_sum)
    omissions = []
    for name, row in expected.items():
        seen = actual[name]
        for key in ("Path", "Version", "Main"):
            require(row.get(key) == seen.get(key), "actual_module_identity_changed:" + name + ":" + key)
        require(("Replace" in row) == ("Replace" in seen), "actual_replacement_set_changed:" + name)
        if name in NATIVE_PREFIXES:
            require(seen.get("Dir") == str(source / NATIVE_PREFIXES[name])
                    and seen.get("Main") is True, "native_main_source_changed:" + name)
        wanted = row.get("Replace", row)
        found = seen.get("Replace", seen)
        for key in ("Path", "Version", "GoVersion"):
            require(wanted.get(key) == found.get(key), "actual_effective_module_changed:" + name + ":" + key)
        require(found.get("GoMod") and digest(found["GoMod"]) == wanted["GoModSHA256"],
                "actual_module_declaration_bytes_changed:" + name)
        # JSON metadata is lazy. Missing metadata is not a new dependency choice:
        # exact go.mod bytes, versions, replacements and original h1 checksums
        # remain mandatory. The real Go compiler still verifies module downloads.
        # No GOSUMDB/Go checksum guard is disabled or patched.
        for key, suffix in (("Sum", ""), ("GoModSum", "/go.mod")):
            if key not in wanted:
                continue
            checksum = wanted[key]
            identity = (wanted["Path"], wanted["Version"] + suffix, checksum)
            require(identity in authority, "checksum_missing_from_original_authority:" + name + ":" + key)
            value = found.get(key)
            require(value is None or value == checksum, "actual_module_checksum_changed:" + name + ":" + key)
            if value is None:
                omissions.append({"path": name, "effectivePath": wanted["Path"],
                                 "version": wanted["Version"], "field": key,
                                 "originalChecksum": checksum, "goModSHA256": wanted["GoModSHA256"]})
    return {"status": "EXACT_ORIGINAL_MVS_AND_MODULE_DECLARATIONS",
            "nativeModuleCount": len(expected), "mainSourceModules": 4,
            "ownedGeneratedBridgeModules": 1 if generated else 0,
            "qualifiedGraphSHA256": GRAPH_SHA, "qualifiedWorkspaceChecksumSHA256": WORKSPACE_SUM_SHA,
            "metadataOmissionsBoundToOriginalChecksums": omissions,
            "sourceMetadataComparedWithoutMutation": True, "checksumVerificationDisabled": False}
