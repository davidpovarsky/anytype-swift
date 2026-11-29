#!/usr/bin/env python3
"""Create a provenance envelope from eight approved immutable native originals.

This tool starts no child, performs no network access, and never compiles,
assembles, installs, signs or runs a test. Publication is a separate Root action.
"""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import sys
import time

sys.dont_write_bytecode = True
MIB = 1024 ** 2
MANIFEST_SHA = "e30582913f15cecee4732b9cc41ad23662c8d38832b97389ea991ad17d01fb07"
HELPER_SHA = "780bf72cf3c3671351261e25f8f7325f1853aea60e4d1e714e86bf925579aa48"
BUILD_DATE = "2026-11-28"
MAX_ORIGINAL = 4 * MIB
MAX_ENVELOPE = 16 * MIB
ROLES = (
    "assembly.receipt", "assembly.inventory",
    "simulator.receipt", "simulator.command", "simulator.log",
    "device.receipt", "device.command", "device.log",
)
OUTPUT_PARENT = Path("/var/lib/pinkha-hosted-native-provenance-20261129-prepared1")
DEADLINE = None
FORBIDDEN_KEYS = re.compile(r"(?i)^(authorization|password|passwd|token|secret|cookie|client_secret|private_key|access_token|refresh_token|github_token|gh_token)$")
SECRET_TEXT = (
    re.compile(rb"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(rb"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(rb"https?://[^/\s:@]+:[^/\s@]+@"),
)


def require(value, reason):
    if not value:
        raise ValueError(reason)


def remaining():
    require(DEADLINE is not None and time.monotonic() < DEADLINE,
            "Finite provenance preparation deadline exceeded")


def physical(path):
    path = Path(path)
    require(path.is_absolute() and str(path) == os.path.normpath(str(path)),
            "Canonical absolute retained-original path required")
    for parent in [*list(path.parents)[::-1], path]:
        if os.path.lexists(parent):
            require(not parent.is_symlink(), "Symlinked provenance input refused")
    return path


def read_whole(path, limit):
    remaining()
    path = physical(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME)
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and 0 <= before.st_size <= limit,
                "Bounded regular retained original required")
        parts = []
        total = 0
        while True:
            remaining()
            block = os.read(fd, min(MIB, limit + 1 - total))
            if not block:
                break
            total += len(block)
            require(total <= limit, "Retained original exceeded bound")
            parts.append(block)
        after = os.fstat(fd)
        named = path.lstat()
        fields = ("st_dev", "st_ino", "st_size", "st_mode", "st_uid", "st_gid",
                  "st_mtime_ns", "st_ctime_ns", "st_nlink", "st_atime_ns")
        require(total == before.st_size and all(
            getattr(before, key) == getattr(after, key) == getattr(named, key) for key in fields),
            "Retained original metadata changed during read")
        return b"".join(parts)
    finally:
        os.close(fd)


def read_bound(row, limit=MAX_ORIGINAL):
    require(isinstance(row, dict) and set(row) == {"path", "bytes", "sha256"},
            "Exact closed original reference required")
    require(type(row["bytes"]) is int and 0 <= row["bytes"] <= limit
            and re.fullmatch(r"[0-9a-f]{64}", row["sha256"]) is not None,
            "Exact original length and digest required")
    body = read_whole(row["path"], limit)
    require(len(body) == row["bytes"] and hashlib.sha256(body).hexdigest() == row["sha256"],
            "Retained original differs from its approved whole identity")
    return body


def privacy_check(role, body):
    # These checks supplement the explicit eight-body allowlist and Root review.
    # They are not a substitute for inspecting newly bound device/assembly data.
    require(not any(pattern.search(body) for pattern in SECRET_TEXT),
            "Sensitive credential/private-key pattern refused in " + role)
    if role.endswith(".log"):
        return
    value = json.loads(body)
    def visit(node):
        if isinstance(node, dict):
            for key, child in node.items():
                require(FORBIDDEN_KEYS.fullmatch(key) is None,
                        "Sensitive credential field refused in " + role)
                visit(child)
        elif isinstance(node, list):
            for child in node:
                visit(child)
    visit(value)


def original_record(body):
    return {"bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(),
            "base64": base64.b64encode(body).decode("ascii")}


def write_new(path, body):
    remaining()
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        for offset in range(0, len(body), MIB):
            remaining()
            stream.write(body[offset:offset + MIB])
        stream.flush()
        os.fsync(stream.fileno())
    reread = read_whole(path, MAX_ENVELOPE)
    require(reread == body, "Create-only provenance readback differs")
    return {"path": str(path), "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}


def main():
    global DEADLINE
    DEADLINE = time.monotonic() + 30
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument("--plan-sha256", required=True)
    args = parser.parse_args()
    require(sys.platform.startswith("linux") and hasattr(os, "O_NOATIME"),
            "Original-preserving Oracle preparation required")
    raw = read_whole(args.plan, MIB)
    require(hashlib.sha256(raw).hexdigest() == args.plan_sha256, "Bound plan changed")
    plan = json.loads(raw)
    require(set(plan) == {"schema", "readyToBuildProvenance", "privacyReviewApproved",
                          "builderSHA256", "manifest", "runtimeHelper", "buildDate",
                          "originals", "privacyAllowlist", "frameworkIdentity",
                          "outputDirectory"}, "Closed provenance plan required")
    require(plan["schema"] == "pinkha-hosted-native-provenance-plan-v1"
            and plan["readyToBuildProvenance"] is True
            and plan["privacyReviewApproved"] is True,
            "Inactive/unreviewed provenance plan cannot create an envelope")
    require(hashlib.sha256(read_whole(Path(__file__), MIB)).hexdigest() == plan["builderSHA256"],
            "Exact selected builder required")
    require(plan["buildDate"] == BUILD_DATE
            and plan["manifest"]["sha256"] == MANIFEST_SHA
            and plan["runtimeHelper"]["sha256"] == HELPER_SHA,
            "Exact e305/780/build-date binding required")
    require(set(plan["originals"]) == set(ROLES)
            and set(plan["privacyAllowlist"]) == set(ROLES),
            "Exactly eight reviewed original roles required")
    for role in ROLES:
        require(plan["privacyAllowlist"][role] == plan["originals"][role]
                and plan["originals"][role] is not None,
                "Original lacks exact Root-reviewed privacy allowlist entry: " + role)
    framework = plan["frameworkIdentity"]
    require(isinstance(framework, dict) and set(framework) == {"bytes", "sha256"}
            and type(framework["bytes"]) is int and 0 < framework["bytes"] <= 512 * MIB
            and re.fullmatch(r"[0-9a-f]{64}", framework["sha256"]) is not None,
            "Actual complete framework ZIP identity required")
    output = physical(plan["outputDirectory"])
    require(output.parent == OUTPUT_PARENT and not os.path.lexists(output)
            and output.name.startswith("actual-"), "Fresh exact owned output namespace required")
    require(shutil.disk_usage(OUTPUT_PARENT).free >= 640 * MIB + 2 * MAX_ENVELOPE,
            "Root maintenance floor and finite output allowance required")
    manifest = read_bound(plan["manifest"])
    helper = read_bound(plan["runtimeHelper"])
    originals = {role: read_bound(plan["originals"][role]) for role in ROLES}
    for role, body in originals.items():
        privacy_check(role, body)
    namespace = {"__name__": "exact_native_identity_for_provenance",
                 "__file__": plan["runtimeHelper"]["path"]}
    exec(compile(helper, plan["runtimeHelper"]["path"], "exec"), namespace)
    identity = namespace["identity"](manifest, BUILD_DATE)
    assembly = json.loads(originals["assembly.receipt"])
    inventory = json.loads(originals["assembly.inventory"])
    require(assembly["status"] == "PASS_ASSEMBLED_TWO_QUALIFIED_SLICES_NOT_APP_ACCEPTANCE"
            and assembly["sourceManifestSHA256"] == MANIFEST_SHA
            and assembly["allKnownGroupsClosed"] is True
            and not assembly.get("failure")
            and assembly["inputFrameworksUnchangedAfter"] is True
            and assembly["originalRetention"] == assembly["originalRetentionAfter"],
            "Actual closed two-slice assembly required")
    require(assembly["runtimeIdentity"] == identity
            and assembly["archiveBytes"] == framework["bytes"]
            and assembly["archiveSHA256"] == framework["sha256"]
            and assembly["frameworkInventorySHA256"] == hashlib.sha256(originals["assembly.inventory"]).hexdigest(),
            "Actual complete assembly/archive/inventory binding differs")
    require(isinstance(inventory, dict) and inventory, "Complete original framework inventory required")
    for relative, row in inventory.items():
        p = PurePosixPath(relative)
        require(not p.is_absolute() and ".." not in p.parts and str(p) == relative
                and set(row) == {"bytes", "sha256"} and type(row["bytes"]) is int
                and row["bytes"] >= 0 and re.fullmatch(r"[0-9a-f]{64}", row["sha256"]) is not None,
                "Noncanonical original framework inventory row")
    require(sum(row["bytes"] for row in inventory.values()) <= 2 * 1024 ** 3,
            "Original hosted framework size cap exceeded")
    for kind, identifier in (("simulator", "ios-arm64-simulator"), ("device", "ios-arm64")):
        receipt = json.loads(originals[kind + ".receipt"])
        command = json.loads(originals[kind + ".command"])
        require(receipt["allKnownGroupsClosed"] is True and receipt["firstFailure"] is None
                and not receipt.get("failure") and receipt["sourceFilesVerified"] == 4930
                and receipt["slicePhase"] == kind,
                "Actual current native producer must remain qualified")
        require([row for row in receipt["commands"] if row["name"] == "combined-gomobile-bind"] == [command]
                and command["ownedGroupObservationStatus"] == "ABSENT_ESRCH",
                "Exact original closed bind command required")
        proof = namespace["qualify_slice"](
            originals[kind + ".receipt"], originals[kind + ".command"],
            originals[kind + ".log"], manifest, identity, kind)
        require(assembly["inputs"][kind]["originalReceiptSHA256"] == proof["receiptSHA256"],
                "Assembly references another original slice")
        for key in ("binaryBytes", "binarySHA256"):
            require(assembly["inputs"][kind][key] == proof[key], "Assembled slice identity differs")
        require(inventory[identifier + "/Lib.framework/Lib"] == {
            "bytes": proof["binaryBytes"], "sha256": proof["binarySHA256"]},
            "Complete assembly inventory differs from actual native binary")
    envelope = {
        "schema": "pinkha-hosted-native-provenance-v1",
        "sourceManifestSHA256": MANIFEST_SHA, "runtimeHelperSHA256": HELPER_SHA,
        "buildDate": BUILD_DATE,
        "assembly": {name: original_record(originals["assembly." + name])
                     for name in ("receipt", "inventory")},
        "slices": {kind: {name: original_record(originals[kind + "." + name])
                          for name in ("receipt", "command", "log")}
                   for kind in ("simulator", "device")},
    }
    body = (json.dumps(envelope, indent=2, sort_keys=True) + "\n").encode()
    require(len(body) <= MAX_ENVELOPE, "Hosted provenance envelope size cap exceeded")
    for role in ROLES:
        require(read_bound(plan["originals"][role]) == originals[role],
                "Approved original changed during envelope preparation")
    require(read_bound(plan["manifest"]) == manifest and read_bound(plan["runtimeHelper"]) == helper,
            "Original identity sources changed")
    output.mkdir(mode=0o700)
    result = write_new(output / "native-provenance.json", body)
    receipt = {
        "schema": "pinkha-native-provenance-preparation-receipt-v1",
        "status": "PASS_EXACT_EIGHT_ORIGINAL_ENVELOPE_NOT_PUBLISHED_OR_APP_ACCEPTED",
        "provenance": result, "originals": plan["originals"],
        "frameworkIdentity": framework, "frameworkContentHashedHere": False,
        "frameworkIdentitySource": "Actual closed assembly receipt; hosted download rehashes complete ZIP",
        "manifestSHA256": MANIFEST_SHA, "runtimeHelperSHA256": HELPER_SHA,
        "buildDate": BUILD_DATE, "planSHA256": args.plan_sha256,
        "originalsUnchanged": True, "childrenStarted": 0, "networkCalls": 0,
        "nativeBuilds": 0, "applicationBuilds": 0, "testsExecuted": 0,
        "publicationPerformed": False, "runtimeAcceptance": False,
    }
    receipt_ref = write_new(output / "receipt.json",
                            (json.dumps(receipt, indent=2, sort_keys=True) + "\n").encode())
    print(json.dumps({"status": receipt["status"], "receipt": receipt_ref,
                      "provenance": result, "childrenStarted": 0}), flush=True)


if __name__ == "__main__":
    try:
        main()
    except BaseException as error:
        print(json.dumps({"status": "FAIL_PROVENANCE_PREPARATION",
                          "type": type(error).__name__, "error": str(error),
                          "childrenStarted": 0, "networkCalls": 0,
                          "nativeBuilds": 0, "applicationBuilds": 0,
                          "testsExecuted": 0, "publicationPerformed": False}), flush=True)
        raise
