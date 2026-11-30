#!/usr/bin/env python3
"""Explicit original HanlinApplication installation and full App graph admission.

The historical four-package importer, Main56 evidence and product receipts are
not application-v1 inputs. This module calls the original selected-product
installer and retains its complete physical inventory and original receipts.
The original current App owner still owns compilation and its resource budget.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import signal
import stat
import sys
import time

GIB = 1024 ** 3
INPUT_PATH = "Tools/PinkhaHostedAcceptance/application-inputs.json"
CONTRACT_PATH = "Tools/Hanlin/application-source.json"
MARKER_PATH = ".hanlin-sdk/pinkha-application-source.json"
INSTALLATION_PATH = ".hanlin-sdk/installation.json"
NATIVE_INSTALLATION_PATH = ".hanlin-sdk/native-artifacts-installed.json"
GENERATED = ("Package.swift", "docs/agent-sdk/unified-package-manifest.json")
STAGES = ("before", "after-resolve", "after-app", "after-ui")
OWNER_PATH = "Tools/PinkhaHostedAcceptance/application_installer_owner.py"
MONITOR_PATH = "Tools/PinkhaHostedAcceptance/application_descendants.py"
PHASE_LABELS = ("original-application-install",) + tuple("original-application-check-" + s for s in STAGES)
INSTALL_SECONDS = 1800
CHECK_SECONDS = 300
INSTALL_ALLOWANCE = 5 * GIB
CHECK_ALLOWANCE = 512 * 1024 ** 2
RECORD_LIMIT = 64 * 1024 ** 2
INVENTORY_LIMIT = 100_000


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def git_blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def decode(raw):
    def unique(items):
        result = {}
        for key, value in items:
            require(key not in result, "Duplicate application evidence key")
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=unique,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError("Nonfinite evidence")))


def relative(name):
    require(isinstance(name, str) and name and "\\" not in name
            and not PurePosixPath(name).is_absolute()
            and all(part not in ("", ".", "..") for part in name.split("/")),
            "Noncanonical application evidence/source path")
    return name


def full_pin(raw, row):
    require(isinstance(row, dict) and type(row.get("bytes")) is int
            and len(raw) == row["bytes"] and digest(raw) == row.get("sha256")
            and git_blob(raw) == row.get("gitBlob"), "Whole application input pin differs")
    return raw


def graph_rows(raw, approved):
    """Require the complete explicitly selected graph, never an extra-pin waiver."""
    require(isinstance(approved, dict) and 0 < len(approved) <= 128,
            "A complete reviewed Application graph must be selected")
    value = decode(raw)
    require(value.get("version") == 3 and type(value.get("version")) is int
            and isinstance(value.get("originHash"), str)
            and re.fullmatch(r"[0-9a-f]{64}", value["originHash"]),
            "Full genuine resolver schema and original originHash required")
    pins = value.get("pins")
    require(isinstance(pins, list) and all(isinstance(row, dict) for row in pins),
            "Full Application pin rows are absent")
    rows = {row.get("identity"): row for row in pins}
    require(len(rows) == len(pins) == len(approved) and set(rows) == set(approved),
            "Complete Application dependency identity set differs")
    for name, row in rows.items():
        expected = approved[name]
        require(set(row) == {"identity", "kind", "location", "state"}
                and row["kind"] == "remoteSourceControl"
                and row["location"] in expected["locations"]
                and row["state"] == expected["state"],
                "Application dependency location/state differs: " + name)
        require(re.fullmatch(r"[0-9a-f]{40}", row["state"].get("revision", "")),
                "Complete immutable remote revision required")
    return value, rows


def authored_seed(original, specification):
    """A whole reviewed authored input is not a genuine resolved output."""
    full_pin(original, specification["originalSeed"])
    value = original
    operations = specification["seedOperations"]
    require(isinstance(operations, list) and 0 < len(operations) <= 128,
            "Finite explicit original-to-authored seed operations required")
    for op in operations:
        require(set(op) == {"offset", "before", "after"} and type(op["offset"]) is int,
                "Closed sequential byte-splice schema required")
        offset, before, after = op["offset"], op["before"].encode(), op["after"].encode()
        require(0 <= offset <= len(value) and value[offset:offset + len(before)] == before,
                "Original authored seed span differs")
        value = value[:offset] + after + value[offset + len(before):]
    full_pin(value, specification["authoredInputSeed"])
    old = decode(original)
    new, rows = graph_rows(value, specification["approvedPins"])
    require({k: v for k, v in old.items() if k != "pins"}
            == {k: v for k, v in new.items() if k != "pins"},
            "Authored input must preserve the original version/originHash and all non-pin metadata")
    old_rows = {row["identity"]: row for row in old["pins"]}
    require(len(old_rows) == len(old["pins"]), "Duplicate original seed identities")
    changes = [{"identity": name, "before": old_rows.get(name), "after": rows.get(name)}
               for name in sorted(set(old_rows) | set(rows)) if old_rows.get(name) != rows.get(name)]
    require(changes == specification["seedPinChanges"],
            "Authored input exceeded the exact reviewed full-row pin differences")
    return value, changes


def validate_application_record(marker, contract, installation, metadata, native):
    """Pure complete-record checks also used by the future product receiver."""
    require(contract.get("ready") is True and re.fullmatch(r"[0-9a-f]{40}", contract.get("revision") or ""),
            "The original Application contract is not activated")
    require(marker.get("schema") == "pinkha-hanlin-original-application-source-v1"
            and marker.get("mode") == "application-v1"
            and marker.get("repository") == contract["repository"]
            and marker.get("revision") == contract["revision"]
            and marker.get("packageName") == "HanlinSDK"
            and marker.get("products") == contract["products"]
            and len(contract["products"]) == 13 and "HanlinApplication" in contract["products"]
            and marker.get("acceptance") == "ORIGINAL_INSTALLATION_AND_PHYSICAL_SOURCE_INVENTORY_ONLY",
            "A historical package marker is not an Application installation")
    require(installation.get("state") == "installed"
            and installation.get("revision") == contract["revision"]
            and installation.get("repository") == contract["repository"]
            and installation.get("products") == contract["products"]
            and installation.get("packageName") == "HanlinSDK"
            and installation.get("hostRelativePath") == "Dependencies/Hanlin",
            "Genuine original selected13 installation required")
    require(metadata.get("applicationModule") == "AI_Hanlin"
            and metadata.get("selectedProducts") == contract["products"]
            and metadata.get("inputs") == contract["manifestInputs"]
            and len(metadata["inputs"]) == 20 and metadata.get("localPackageEdgesRemaining") == 0
            and type(metadata.get("applicationSourceCount")) is int
            and metadata["applicationSourceCount"] > 0
            and marker.get("applicationSourceCount") == metadata["applicationSourceCount"],
            "Genuine selected13 profile must consume all nineteen original manifests")
    require(isinstance(installation.get("sourcePaths"), list) and installation["sourcePaths"]
            and isinstance(installation.get("managedNativeTargets"), list),
            "Original source/native target selection is absent")
    require((native is not None) == bool(installation["managedNativeTargets"]),
            "Managed native installation receipt scope differs")
    if native is not None:
        require(isinstance(native.get("paths"), dict) and native["paths"],
                "Actual original native installation paths are absent")
        for path in native["paths"]:
            relative(path)
    rows = marker.get("inventory")
    require(isinstance(rows, dict) and 0 < len(rows) < INVENTORY_LIMIT
            and len({name.casefold() for name in rows}) == len(rows)
            and "AI_HLY/Downstream/SDK/HanlinApplicationContext.swift" in rows
            and "AI_HLY/Downstream/SDK/HanlinApplicationHostModel.swift" in rows,
            "Complete original application source/resources inventory is absent or colliding")
    for name, row in rows.items():
        relative(name)
        require(name.split("/")[0] not in (".git", ".hanlin-sdk")
                and not any(part in (".build", ".swiftpm") for part in name.split("/"))
                and row.get("kind") in ("directory", "file", "symlink")
                and type(row.get("mode")) is int, "Invalid complete installed inventory row")
        if row["kind"] != "directory":
            require(type(row.get("bytes")) is int and row["bytes"] >= 0
                    and re.fullmatch(r"[0-9a-f]{64}", row.get("sha256", "")),
                    "Installed file/link has no whole identity")
    require(marker.get("excludedInstallationMetadata") == [".git", ".hanlin-sdk", "**/.build", "**/.swiftpm"],
            "Installation metadata exclusions changed")
    return rows


def same_inventory(before, after):
    require(before == after, "Application physical files/resources/native inventory changed")
    return {"rows": len(before), "files": sum(r["kind"] == "file" for r in before.values()),
            "directories": sum(r["kind"] == "directory" for r in before.values()),
            "symlinks": sum(r["kind"] == "symlink" for r in before.values())}


class ApplicationInputs:
    def __init__(self, host, request):
        self.h = host
        self.source, self.root, self.evidence = (host[k] for k in ("SOURCE", "ROOT", "EVIDENCE"))
        self.request = request
        self.spec_raw = host["read_regular"](self.source / INPUT_PATH)
        require(digest(self.spec_raw) == request["applicationInputsSHA256"], "Exact Application input specification required")
        self.spec = decode(self.spec_raw)
        require(self.spec.get("schema") == "pinkha-hosted-application-inputs-v1" and self.spec.get("ready") is True,
                "Application build inputs are not activated")
        require(self.spec.get("sourceMode") == "application-v1"
                and self.spec.get("installationBudgetSeconds") == INSTALL_SECONDS
                and self.spec.get("checkBudgetSeconds") == CHECK_SECONDS
                and self.spec.get("installationAllowanceBytes") == INSTALL_ALLOWANCE
                and self.spec.get("checkAllowanceBytes") == CHECK_ALLOWANCE
                and self.spec.get("runtimeAcceptance") is False, "Explicit Application budgets/scope differ")
        self.contract_raw = full_pin(host["read_regular"](self.source / CONTRACT_PATH), self.spec["sourceContract"])
        self.contract = decode(self.contract_raw)
        require(self.contract.get("ready") is True
                and self.contract.get("revision") == self.spec["sdkSourceCommit"] == request["sdkRevision"]
                and re.fullmatch(r"[0-9a-f]{40}", self.spec["sdkSourceCommit"] or "")
                and self.contract.get("destination") == "Dependencies/Hanlin"
                and self.contract.get("packageName") == "HanlinSDK", "Bound original Application source contract required")
        require(self.spec.get("normalGeneration", {}).get("status") == "ROOT_QUALIFIED_AND_COMMITTED"
                and self.spec["normalGeneration"].get("sourceCommit") == self.spec["sdkSourceCommit"]
                and self.spec["normalGeneration"].get("installerProfileClaimed") is False,
                "Original full generation and committed adoption must precede selected13 installation")
        require(isinstance(self.spec.get("approvedPins"), dict) and self.spec["approvedPins"]
                and len(self.spec["approvedPins"]) == self.spec["expectedRemoteIdentities"],
                "Complete approved Application remote dependency table is absent")
        local = self.spec.get("expectedLocalPackages")
        require(isinstance(local, dict) and 0 < len(local) <= 128
                and list(local.values()).count("Dependencies/Hanlin") == 1
                and all(not relative(path).startswith("Dependencies/Hanlin/") for path in local.values()),
                "One canonical original Application local package graph required")
        require(isinstance(self.spec.get("nativeCatalog"), dict)
                and set(self.spec["nativeCatalog"]) == {"gitBlob", "bytes", "sha256"}
                and self.spec.get("expectedApplicationSourceCount") == 533,
                "Qualified native catalog and complete original App enumeration must be bound before installation")
        self.originals = self.evidence / "application-originals"
        self.originals.mkdir()
        self.marker_raw = self.marker = self.materialization = None
        self.resolved_lock_sha = None
        self.owner = None
        self.checks = {}
        self.source_rows = {}

    def graph(self, raw):
        return graph_rows(raw, self.spec["approvedPins"])

    def retain(self, name, raw):
        require(re.fullmatch(r"[a-z0-9.-]+", name) and isinstance(raw, bytes) and len(raw) <= RECORD_LIMIT,
                "Bounded whole Application original required")
        path = self.originals / name
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "wb") as stream:
            require(stream.write(raw) == len(raw), "Short Application original write")
            stream.flush()
            os.fsync(stream.fileno())
        require(self.h["read_regular"](path, RECORD_LIMIT) == raw, "Application original readback differs")
        return self.ref(path)

    def ref(self, path):
        raw = self.h["read_regular"](path, RECORD_LIMIT)
        return {"path": str(path), "bytes": len(raw), "sha256": digest(raw)}

    def recheck_controls(self):
        require(self.h["read_regular"](self.source / INPUT_PATH) == self.spec_raw
                and self.h["read_regular"](self.source / CONTRACT_PATH) == self.contract_raw,
                "Activated Application inputs changed during the build")
        for path, pin in {**self.spec["sourceControls"], **self.spec["consumerManifests"],
                          OWNER_PATH: self.spec["owner"], MONITOR_PATH: self.spec["monitor"]}.items():
            full_pin(self.h["read_regular"](self.source / relative(path)), pin)

    def load_code(self, path, pin, name):
        raw = full_pin(self.h["read_regular"](self.source / path), pin)
        specification = importlib.util.spec_from_file_location(name, self.source / path)
        module = importlib.util.module_from_spec(specification)
        # No Python bytecode writes, including original inner installer imports.
        sys.dont_write_bytecode = True
        exec(compile(raw, str(self.source / path), "exec"), module.__dict__)
        return module

    def verify_source(self):
        for path, pin in self.spec["sourceControls"].items():
            relative(path)
            full_pin(self.h["read_regular"](self.source / path), pin)
        for path, pin in self.spec["consumerManifests"].items():
            relative(path)
            full_pin(self.h["read_regular"](self.source / path), pin)
        # The reviewed consumer manifests/PBX have one canonical package root.
        require(set(self.spec["consumerManifests"]) == {
            "Anytype.xcodeproj/project.pbxproj", "Modules/PinkhaAnyNative/Package.swift",
            "Modules/PinkhaAnyHanlin/Package.swift", "Modules/PinkhaAnyUI/Package.swift",
            "Modules/Logger/Package.swift"},
            "Complete original Application consumer package identity must be explicit")
        generation = self.spec["normalGeneration"]
        raw = full_pin(self.h["read_regular"](self.source / relative(generation["originalReceipt"]["repositoryPath"]), RECORD_LIMIT),
                       generation["originalReceipt"])
        receipt = decode(raw)
        require(receipt.get("schema") == "hanlin-h6-hosted-original-generation-actual-v1"
                and receipt.get("status") == "PASS_ORIGINAL_H6_HOSTED_GENERATION_AND_ACTUAL_METADATA_ONLY"
                and receipt.get("sourceCommit") == generation["generationSourceCommit"]
                and receipt.get("sourceTree") == generation["generationSourceTree"]
                and receipt.get("generatorInvocations") == 1 and receipt.get("allOriginalGroupsClosed") is True
                and not receipt.get("cleanupErrors") and receipt.get("testsRun") == 0
                and receipt.get("productBuilds") == 0 and receipt.get("runtimeAcceptance") is False,
                "Literal actual original full-profile generation is absent")
        original = receipt["originalGenerator"]
        command = original["command"]
        require(command["status"] == "PASS_COMMAND" and command["exitCode"] == 0
                and command["ownedGroupObservationStatus"] == "ABSENT_ESRCH"
                and command["witnessedDescendantClosure"]["closed"] is True
                and original["originalLoopExpectedCalls"] == 19 and original["originalLoopWorkers"] == 2
                and original["printedReceipt"]["targets"] == 121
                and len(original["printedReceipt"]["products"]) == 52,
                "Original full nineteen-manifest generation/closure differs")
        self.generation_receipt = self.retain("normal-generation.original.json", raw)
        return self.contract

    def join_committed_generation(self, bare):
        # Root's adopted commit is a different identity from the provider source.
        # Read the committed bodies from the actual fetched canonical Git source.
        adopted = self.spec["normalGeneration"]["committedOutputs"]
        require(set(adopted) == set(GENERATED), "Both genuine full-profile outputs must be committed")
        for index, name in enumerate(GENERATED):
            log = self.h["run"]("application-committed-output-" + str(index),
                ["git", "--no-replace-objects", "-C", str(bare), "show", self.contract["revision"] + ":" + name])
            raw = full_pin(self.h["read_regular"](log), adopted[name])
            self.retain("committed-full-profile-" + str(index) + ".original", raw)
        require(adopted["Package.swift"]["sha256"] == decode(self.h["read_regular"](Path(self.generation_receipt["path"]), RECORD_LIMIT))["actualGeneratedPackage"]["sha256"],
                "Committed root package is not the actual full-profile output")
        require(adopted[GENERATED[1]]["sha256"] == decode(self.h["read_regular"](Path(self.generation_receipt["path"]), RECORD_LIMIT))["originalGenerator"]["storedMetadataOriginal"]["sha256"],
                "Committed metadata is not the actual full-profile output")
        catalog_log = self.h["run"]("application-committed-native-catalog", ["git", "--no-replace-objects", "-C", str(bare),
            "show", self.contract["revision"] + ":docs/native-artifacts.json"])
        catalog = full_pin(self.h["read_regular"](catalog_log), self.spec["nativeCatalog"])
        require(decode(catalog).get("state") == "published", "Original published native catalog required")
        self.retain("committed-native-catalog.original.json", catalog)

    def run_original(self, label, argv, timeout, allowance):
        self.recheck_controls()
        require(label in PHASE_LABELS and timeout in (INSTALL_SECONDS, CHECK_SECONDS), "Fixed original installation/check role required")
        remaining = self.h["remaining"]("application-owned-admission:" + label)
        require(remaining > 120 and shutil.disk_usage(self.root).free >= self.h["FLOOR"] + self.h["RESERVE"] + allowance,
                "Original Application phase capacity/cleanup admission refused")
        if self.owner is None:
            owner = self.load_code(OWNER_PATH, self.spec["owner"], "pinkha_application_original_owner")
            monitor = self.load_code(MONITOR_PATH, self.spec["monitor"], "pinkha_application_descendants")
            self.owner = owner.Commands(self.evidence / "application-owned", self.source)
            self.owner.environment = dict(self.h["ENV"], PYTHONDONTWRITEBYTECODE="1")
            temporary = self.root / "application-tmp"
            temporary.mkdir(mode=0o700)
            self.owner.environment["TMPDIR"] = str(temporary)
            def live():
                self.h["remaining"]("application-owned-live")
                free = shutil.disk_usage(self.root).free
                require(free >= self.h["FLOOR"] and self.h["INITIAL_FREE"] - free <= self.h["COLD_ALLOWANCE"],
                        "Original shared cold workspace/floor admission failed")
            self.owner.descendant_monitor_factory = lambda path: monitor.DescendantMonitor(path, live=live)
        # Same process owner: no outer wrapper can kill this original cleanup
        # while its separately grouped SwiftPM descendants are being closed.
        previous = {sig: signal.getsignal(sig) for sig in (signal.SIGTERM, signal.SIGINT)}
        def interrupt(signum, frame):
            raise InterruptedError("Owned Application phase interrupted: " + str(signum))
        for sig in previous:
            signal.signal(sig, interrupt)
        started = time.monotonic()
        try:
            log, outcome = self.owner.run(argv, label, min(timeout, remaining - 120))
        finally:
            for sig, handler in previous.items():
                signal.signal(sig, handler)
            path = self.owner.root / label / "result.json"
            if path.is_file():
                raw = self.h["read_regular"](path, RECORD_LIMIT)
                original = decode(raw)
                self.h["COMMANDS"].append({"name": label, "ownerSchema": "original-73bb-Commands.run",
                    "originalResult": self.ref(path), "status": original["status"],
                    "elapsedSeconds": time.monotonic() - started, "phaseAllowanceBytes": allowance})
        require(outcome["status"] == "PASS_COMMAND" and outcome["exitCode"] == 0
                and outcome["ownedGroupObservationStatus"] == "ABSENT_ESRCH"
                and outcome.get("witnessedDescendantObservationRequested") is True
                and outcome.get("witnessedDescendantClosure", {}).get("closed") is True
                and not outcome["cleanupErrors"], "Original installation/descendant closure required")
        return {"result": self.ref(self.owner.root / label / "result.json"),
                "log": self.ref(log),
                "processExit": self.ref(self.owner.root / label / "process-exit.json"),
                "descendantTrace": self.ref(self.owner.root / label / "descendants.original.jsonl"),
                "descendantClosure": self.ref(self.owner.root / label / "witnessed-descendant-closure.json")}

    def physical_inventory(self, marker, installation, native):
        root = self.source / "Dependencies/Hanlin"
        # Invoke only the original pure inventory routine; original --check
        # already ran as a separately owned, observed command immediately before.
        helper = self.load_code("Tools/Hanlin/application_source.py", self.spec["sourceControls"]["Tools/Hanlin/application_source.py"],
                                "pinkha_application_inventory")
        actual = helper.installed_inventory(root)
        same_inventory(marker["inventory"], actual)
        prepared = (native or {}).get("preparedSourceSHA256", {})
        source_rows = {}
        for name, row in actual.items():
            self.h["remaining"]("application-source-join")
            origin = row.get("originalSource")
            if origin is None:
                continue
            path = root / name
            require(row["kind"] != "directory", "Unexpected Git source directory")
            if row["kind"] == "symlink":
                body = os.fsencode(os.readlink(path))
                observed_git = git_blob(body)
                require(origin["mode"] == "120000", "Git source link mode differs")
            else:
                before = helper.identity(path)
                checksum = hashlib.sha1(b"blob " + str(row["bytes"]).encode() + b"\0")
                with path.open("rb") as stream:
                    while chunk := stream.read(1024 * 1024):
                        self.h["remaining"]("application-source-hash")
                        checksum.update(chunk)
                require(helper.identity(path) == before, "Physical source changed during Git identity join")
                observed_git = checksum.hexdigest()
                require(origin["mode"] in ("100644", "100755") and row["mode"] == int(origin["mode"], 8) & 0o777,
                        "Physical original source Git mode differs")
            if observed_git != origin["gitBlob"]:
                expected = installation["generatedSHA256"].get(name) if name in GENERATED else prepared.get(name)
                require(expected == row["sha256"], "Unreviewed original source afterimage: " + name)
            source_rows[name] = {"gitBefore": origin, "physicalGitBlob": observed_git,
                                 "bytes": row["bytes"], "sha256": row["sha256"], "mode": row["mode"]}
        require(source_rows, "Complete physical original source join absent")
        return actual, source_rows

    def capture(self, stage):
        checkout = self.source / "Dependencies/Hanlin"
        marker_raw = self.h["read_regular"](checkout / MARKER_PATH, RECORD_LIMIT)
        marker = decode(marker_raw)
        installation_raw = self.h["read_regular"](checkout / INSTALLATION_PATH, RECORD_LIMIT)
        installation = decode(installation_raw)
        metadata_raw = self.h["read_regular"](checkout / GENERATED[1])
        metadata = decode(metadata_raw)
        native_raw = self.h["read_regular"](checkout / NATIVE_INSTALLATION_PATH, RECORD_LIMIT) if installation.get("managedNativeTargets") else None
        native = decode(native_raw) if native_raw is not None else None
        validate_application_record(marker, self.contract, installation, metadata, native)
        require(metadata["applicationSourceCount"] == self.spec["expectedApplicationSourceCount"],
                "Complete original Application enumeration differs")
        full_pin(self.h["read_regular"](checkout / "docs/native-artifacts.json"), self.spec["nativeCatalog"])
        require(marker["contractSHA256"] == digest(self.contract_raw), "Application marker original contract differs")
        for key, name, raw in (("originalInstallation", INSTALLATION_PATH, installation_raw),
                               ("originalNativeInstallation", NATIVE_INSTALLATION_PATH, native_raw)):
            row = marker[key]
            require((row is None) == (raw is None), "Original installation reference scope differs")
            if raw is not None:
                require(row == {"path": str(checkout / name), "bytes": len(raw), "sha256": digest(raw)},
                        "Marker does not bind the complete original installation receipt")
        actual, source_rows = self.physical_inventory(marker, installation, native)
        for name in GENERATED:
            raw = self.h["read_regular"](checkout / name)
            require(marker["generated"][name] == {"path": str(checkout / name), "bytes": len(raw), "sha256": digest(raw)}
                    and digest(raw) == installation["generatedSHA256"][name],
                    "Original generated Application profile differs")
        if self.marker is not None:
            require(marker_raw == self.marker_raw, "Original Application marker changed")
            same_inventory(self.marker["inventory"], actual)
            require(source_rows == self.source_rows, "Whole original SDK source before/after join changed")
        else:
            self.marker_raw, self.marker, self.source_rows = marker_raw, marker, source_rows
        original_refs = {"marker": self.retain(stage + ".marker.json", marker_raw),
                         "installation": self.retain(stage + ".installation.json", installation_raw),
                         "metadata": self.retain(stage + ".metadata.json", metadata_raw),
                         "package": self.retain(stage + ".package.swift", self.h["read_regular"](checkout / GENERATED[0])),
                         "nativeInstallation": self.retain(stage + ".native-installation.json", native_raw) if native_raw is not None else None}
        physical_ref = self.h["write"](self.evidence / ("application-source-" + stage + ".json"),
            {"schema": "pinkha-application-physical-source-v1", "revision": self.contract["revision"],
             "inventory": actual, "trackedSourceJoin": source_rows, "stage": stage,
             "originalReferences": original_refs, "legacy1025ScopeClaimed": False})
        return {"originals": original_refs, "physicalSource": physical_ref,
                "counts": same_inventory(actual, actual)}

    def install(self, bare):
        self.join_committed_generation(bare)
        cache = self.root / "application-native-cache"
        command = self.run_original("original-application-install", [sys.executable,
            str(self.source / "Tools/Hanlin/prepare_sdk.py"), "--mode", "application-v1", "--source", str(bare),
            "--application-contract", str(self.source / CONTRACT_PATH), "--application-cache", str(cache)],
            INSTALL_SECONDS, INSTALL_ALLOWANCE)
        original = self.capture("installed")
        self.materialization = {"schema": "pinkha-hosted-original-application-materialization-v1",
            "status": "PASS_ORIGINAL_SELECTED13_INSTALLATION_PENDING_COMPILER",
            "sourceMode": "application-v1", "revision": self.contract["revision"],
            "products": self.contract["products"], "markerSHA256": digest(self.marker_raw),
            "sourceContract": self.retain("source-contract.json", self.contract_raw),
            "inputSpecification": self.retain("input-specification.json", self.spec_raw),
            "normalGeneration": self.spec["normalGeneration"], "originalCommand": command,
            "normalGenerationOriginal": self.generation_receipt,
            "installed": original, "checks": {}, "sdkProductAcceptanceClaimed": False,
            "legacy1025ScopeClaimed": False, "testsExecuted": 0}
        self.h["write"](self.evidence / "application-materialization-before-compiler.json", self.materialization)

    def verify(self, stage):
        require(stage in STAGES and stage not in self.checks, "Fixed unique original Application check stage required")
        command = self.run_original("original-application-check-" + stage, [sys.executable,
            str(self.source / "Tools/Hanlin/prepare_sdk.py"), "--mode", "application-v1", "--check",
            "--application-contract", str(self.source / CONTRACT_PATH)], CHECK_SECONDS, CHECK_ALLOWANCE)
        record = self.capture(stage)
        self.checks[stage] = dict(record, originalCommand=command)
        return self.checks[stage]

    def finish_materialization(self):
        require(set(self.checks) == set(STAGES), "All four actual full Application checks required")
        self.materialization.update(status="PASS_ORIGINAL_SELECTED13_INSTALLATION_AND_UNCHANGED_COMPILER_INPUTS",
                                    checks=self.checks)
        return self.h["write"](self.evidence / "application-materialization.json", self.materialization)

    def stage_seed(self):
        lock = self.source / self.h["MAIN56_LOCK_PATH"]
        original = self.h["read_regular"](lock)
        require(digest(original) == self.h["LOCK_SHA"], "Whole original App lock seed changed")
        authored, changes = authored_seed(original, self.spec)
        result = {"originalSeed": self.retain("original-app-seed.json", original),
                  "authoredInputSeed": self.retain("authored-application-seed.json", authored),
                  "approvedInputSpecification": self.retain("approved-application-graph.json", self.spec_raw),
                  "changedPins": changes, "changedPinIdentities": [row["identity"] for row in changes],
                  "authoredSeedIsResolverOutput": False, "authoredOriginHashRecomputed": False,
                  "expectedRemoteIdentities": self.spec["expectedRemoteIdentities"]}
        metadata = lock.lstat()
        require(stat.S_ISREG(metadata.st_mode) and stat.S_IMODE(metadata.st_mode) == 0o644
                and self.h["read_regular"](lock) == original, "Whole physical original lock mode/input required")
        fd = os.open(lock, os.O_WRONLY | os.O_TRUNC | os.O_NOFOLLOW)
        with os.fdopen(fd, "wb") as stream:
            require(stream.write(authored) == len(authored), "Short authored Application seed write")
            stream.flush()
            os.fsync(stream.fileno())
        require(self.h["read_regular"](lock) == authored and stat.S_IMODE(lock.lstat().st_mode) == 0o644,
                "Authored Application seed readback/mode differs")
        self.h["write"](self.evidence / "application-seed-staging.json", result)
        return result

    def finish_resolution(self, seed, original_source):
        raw = self.h["read_regular"](self.source / self.h["MAIN56_LOCK_PATH"])
        value, rows = graph_rows(raw, self.spec["approvedPins"])
        self.resolved_lock_sha = digest(raw)
        self.h["RESOLVED_LOCK_SHA"] = self.resolved_lock_sha
        effective = self.h["source_state"]("after-resolve", resolved_lock=self.resolved_lock_sha)
        lock_path = self.h["MAIN56_LOCK_PATH"]
        require(original_source["commit"] == effective["commit"] and original_source["tree"] == effective["tree"]
                and original_source["status"] == "" and effective["status"] == " M " + lock_path + "\n"
                and set(original_source["files"]) == set(effective["files"]),
                "Only genuine full resolver lock may change the clean App checkout")
        delta = sorted(path for path in original_source["files"] if original_source["files"][path] != effective["files"][path])
        require(delta == [lock_path] and effective["files"][lock_path] == {"bytes": len(raw), "sha256": self.resolved_lock_sha},
                "Application resolver changed another compiler source")
        command = [row for row in self.h["COMMANDS"] if row["name"] == "resolve-original-application-graph"]
        require(len(command) == 1 and command[0]["status"] == "PASS_EXIT_0" and command[0]["exitCode"] == 0
                and command[0]["ownedGroupAbsent"] is True, "One genuine closed full App resolver required")
        result = dict(seed, schema="pinkha-hosted-genuine-application-resolution-v1",
            status="PASS_GENUINE_FULL_APPLICATION_RESOLUTION_PENDING_COMPILER",
            generatedLock=self.retain("genuine-application-lock.json", raw), actualGeneratedOriginHash=value["originHash"],
            resolverCommand=self.h["file_ref"](self.evidence / "commands/resolve-original-application-graph/result.json"),
            resolverLog=self.h["file_ref"](self.evidence / "commands/resolve-original-application-graph/original.log"),
            sourceBefore=self.h["file_ref"](self.evidence / "source-before.json"),
            sourceAfterResolve=self.h["file_ref"](self.evidence / "source-after-resolve.json"),
            changedSourcePaths=delta, genuineResolverInvocations=1, compiledWithAuthoredSeedClaimed=False,
            sourceFilesOtherThanLockUnchanged=True, checkoutProofs={}, historicalMain56Claimed=False)
        self.h["write"](self.evidence / "application-resolution-before-compiler.json", result)
        return effective, result

    def checkouts(self, stage):
        lock_path = self.source / self.h["MAIN56_LOCK_PATH"]
        raw = self.h["read_regular"](lock_path)
        require(self.resolved_lock_sha is not None and digest(raw) == self.resolved_lock_sha,
                "Actual full Application lock changed")
        _, expected = graph_rows(raw, self.spec["approvedPins"])
        state_path = self.h["APP_DERIVED"] / "SourcePackages/workspace-state.json"
        state_raw = self.h["read_regular"](state_path)
        state = decode(state_raw)
        dependencies = state.get("object", {}).get("dependencies")
        require(isinstance(dependencies, list), "Actual full Xcode workspace state absent")
        found, local = {}, {}
        for index, dep in enumerate(dependencies):
            package = dep.get("packageRef", {})
            name = package.get("identity")
            if name not in expected:
                location = package.get("location")
                require(isinstance(location, str) and Path(location).is_absolute()
                        and Path(location).is_relative_to(self.source) and Path(location) != self.source
                        and package.get("kind") in ("fileSystem", "localSourceControl"),
                        "Unexpected remote dependency outside the complete Application graph")
                self.h["physical"](Path(location), directory=True)
                path = Path(location).relative_to(self.source).as_posix()
                require(not path.startswith("Dependencies/Hanlin/") and name not in local,
                        "Duplicated nested Hanlin package identity is forbidden")
                local[name] = path
                continue
            require(name not in found and package.get("location") in self.spec["approvedPins"][name]["locations"],
                    "Duplicate or relocated remote checkout")
            subpath = dep.get("subpath")
            require(isinstance(subpath, str) and Path(subpath).name == subpath and subpath not in ("", ".", ".."),
                    "Noncanonical actual checkout subpath")
            location = self.h["APP_DERIVED"] / "SourcePackages/checkouts" / subpath
            self.h["physical"](location, directory=True)
            argv = ["git", "-c", "core.fsmonitor=false", "-c", "core.trustctime=true", "--no-replace-objects", "-C", str(location)]
            label = "application-" + stage + "-" + str(index)
            head = self.h["text_command"](label + "-head", argv + ["rev-parse", "HEAD"]).strip()
            require(head == expected[name]["state"]["revision"]
                    and dep.get("state", {}).get("checkoutState", {}).get("revision") == head,
                    "Actual Application checkout state/revision differs")
            require(self.h["text_command"](label + "-status", argv + ["status", "--porcelain=v1", "--untracked-files=all"]) == "",
                    "Actual Application dependency checkout is dirty")
            found[name] = {"path": str(location), "revision": head, "packageRef": package}
        require(set(found) == set(expected) and local == self.spec["expectedLocalPackages"],
                "Complete remote/local Application graph differs")
        require(stage in ("after-resolve", "after-app", "after-ui"),
                "Fixed original compiler checkout stage required")
        workspace_origin, lock_origin = self.h["file_ref"](state_path), self.h["file_ref"](lock_path)
        require(workspace_origin["bytes"] == len(state_raw) and workspace_origin["sha256"] == digest(state_raw)
                and lock_origin["bytes"] == len(raw) and lock_origin["sha256"] == digest(raw),
                "Actual original workspace/lock changed before stage custody")
        workspace_original = self.retain(stage + ".workspace-state.original.json", state_raw)
        lock_original = self.retain(stage + ".resolved-lock.original.json", raw)
        result = {"stage": stage, "workspaceState": workspace_origin, "checkouts": found, "localPackages": local,
                  "actualResolvedLock": lock_origin, "historicalMain56Claimed": False,
                  "workspaceStateOriginal": workspace_original, "actualResolvedLockOriginal": lock_original}
        self.h["write"](self.evidence / ("application-checkouts-" + stage + ".json"), result)
        return result


def admit_application_product_inputs(receipt, read_original, specification_raw, contract_raw):
    """Verify only the Application-specific seam in a full product receiver.

    read_original must retrieve the already authenticated producer original for
    a file_ref; it must not resolve that historical path on the current machine.
    The caller still admits the real App/archive/signatures/complete64+10 compiler
    custody, source/module trees, native49d and split Swift with their original
    validators. This function confers none of those independent acceptances.
    """
    def body(row):
        require(isinstance(row, dict) and set(row) == {"path", "bytes", "sha256"},
                "Whole actual producer original reference required")
        raw = read_original(row)
        require(isinstance(raw, bytes) and len(raw) == row["bytes"] <= RECORD_LIMIT
                and digest(raw) == row["sha256"], "Whole actual producer original differs")
        return raw

    spec, contract = decode(specification_raw), decode(contract_raw)
    require(spec.get("ready") is True and spec.get("sourceMode") == "application-v1"
            and receipt.get("sourceMode") == "application-v1"
            and receipt.get("status") == "PASS_HOSTED_ORIGINAL_APPLICATION_AND_COMPLETE_UI_BUILD_NOT_ACCEPTANCE"
            and receipt.get("sdkRevision") == spec["sdkSourceCommit"] == contract.get("revision")
            and receipt.get("legacy1025ScopeClaimed") is False
            and receipt.get("historicalMain56Claimed") is False
            and receipt.get("testsExecuted") == 0 and receipt.get("runtimeAcceptance") is False,
            "A historical packages-v1 product is not the original Application build")
    full_pin(contract_raw, spec["sourceContract"])
    materialization = decode(body(receipt["currentApplicationMaterialization"]))
    require(materialization.get("schema") == "pinkha-hosted-original-application-materialization-v1"
            and materialization.get("status") == "PASS_ORIGINAL_SELECTED13_INSTALLATION_AND_UNCHANGED_COMPILER_INPUTS"
            and materialization.get("sourceMode") == "application-v1"
            and materialization.get("revision") == contract["revision"]
            and materialization.get("products") == contract["products"]
            and materialization.get("legacy1025ScopeClaimed") is False
            and body(materialization["sourceContract"]) == contract_raw
            and body(materialization["inputSpecification"]) == specification_raw
            and materialization["normalGeneration"] == spec["normalGeneration"],
            "Original Application materialization/source binding differs")
    stages = {"installed": materialization["installed"], **materialization["checks"]}
    require(set(stages) == {"installed", *STAGES}, "All actual original SDK checks and initial installation required")
    baseline = None
    source_baseline = None
    for stage, value in stages.items():
        references = value["originals"]
        marker_raw = body(references["marker"])
        marker = decode(marker_raw)
        installation_raw = body(references["installation"])
        installation = decode(installation_raw)
        metadata_raw = body(references["metadata"])
        metadata = decode(metadata_raw)
        native_raw = body(references["nativeInstallation"]) if references["nativeInstallation"] else None
        native = decode(native_raw) if native_raw is not None else None
        rows = validate_application_record(marker, contract, installation, metadata, native)
        require(marker["contractSHA256"] == digest(contract_raw)
                and digest(marker_raw) == materialization["markerSHA256"] == receipt["sdkMarkerSHA256"],
                "All compiler stages must retain the same whole actual Application marker")
        for key, raw in (("originalInstallation", installation_raw), ("originalNativeInstallation", native_raw)):
            reference = marker[key]
            require((reference is None) == (raw is None), "Original native receipt scope differs")
            if raw is not None:
                require(len(raw) == reference["bytes"] and digest(raw) == reference["sha256"],
                        "Marker original installation receipt differs")
        package_raw = body(references["package"])
        for name, raw in ((GENERATED[0], package_raw), (GENERATED[1], metadata_raw)):
            require(digest(raw) == marker["generated"][name]["sha256"] == installation["generatedSHA256"][name]
                    and len(raw) == marker["generated"][name]["bytes"], "Genuine selected13 profile differs")
        physical = decode(body(value["physicalSource"]))
        require(physical["revision"] == contract["revision"] and physical["stage"] == stage
                and physical["inventory"] == rows and physical["originalReferences"] == references
                and physical["legacy1025ScopeClaimed"] is False, "Physical source original linkage differs")
        if baseline is None:
            baseline, source_baseline = rows, physical["trackedSourceJoin"]
        else:
            same_inventory(baseline, rows)
            require(source_baseline == physical["trackedSourceJoin"], "Compiled SDK source rows changed")
        original = materialization["originalCommand"] if stage == "installed" else value["originalCommand"]
        command = decode(body(original["result"]))
        require(command["status"] == "PASS_COMMAND" and command["exitCode"] == 0
                and command["ownedGroupObservationStatus"] == "ABSENT_ESRCH"
                and command["witnessedDescendantClosure"]["closed"] is True and not command["cleanupErrors"],
                "Actual installation/check and descendant closure required")
        require(command["logBytes"] == len(body(original["log"]))
                and command["logSHA256"] == digest(body(original["log"])), "Original installer/check log differs")
        body(original["processExit"])
        body(original["descendantTrace"])
        require(decode(body(original["descendantClosure"])) == command["witnessedDescendantClosure"],
                "Original separate descendant closure differs")
    resolution = decode(body(receipt["applicationResolution"]))
    require(resolution.get("schema") == "pinkha-hosted-genuine-application-resolution-v1"
            and resolution.get("status") == "PASS_GENUINE_FULL_APPLICATION_RESOLUTION_AND_UNCHANGED_COMPILER_INPUTS"
            and resolution.get("historicalMain56Claimed") is False
            and resolution.get("genuineResolverInvocations") == 1
            and resolution.get("authoredSeedIsResolverOutput") is False
            and resolution.get("authoredOriginHashRecomputed") is False
            and resolution.get("compiledWithAuthoredSeedClaimed") is False,
            "One genuine complete Application resolution required")
    original_seed = body(resolution["originalSeed"])
    seed, changes = authored_seed(original_seed, spec)
    require(body(resolution["authoredInputSeed"]) == seed and resolution["changedPins"] == changes
            and body(resolution["approvedInputSpecification"]) == specification_raw,
            "Whole authored seed scope differs")
    genuine_lock = body(resolution["generatedLock"])
    _, expected = graph_rows(genuine_lock, spec["approvedPins"])
    require(digest(genuine_lock) == receipt["lockSHA256"], "Actual compiled full resolver lock differs")
    resolver = decode(body(resolution["resolverCommand"]))
    require(resolver["name"] == "resolve-original-application-graph" and resolver["status"] == "PASS_EXIT_0"
            and resolver["exitCode"] == 0 and resolver["ownedGroupAbsent"] is True, "Actual resolver did not close successfully")
    require(resolver["logSHA256"] == digest(body(resolution["resolverLog"])), "Actual resolver log differs")
    require(set(resolution["checkoutProofs"]) == {"after-resolve", "after-app", "after-ui"},
            "Complete original checkout stages required")
    for stage, reference in resolution["checkoutProofs"].items():
        proof = decode(body(reference))
        require(proof.get("stage") == stage, "Actual checkout evidence stage differs")
        originals = {}
        for key, copied_key, suffix in (("workspaceState", "workspaceStateOriginal", ".workspace-state.original.json"),
                                        ("actualResolvedLock", "actualResolvedLockOriginal", ".resolved-lock.original.json")):
            origin, copied = proof[key], proof[copied_key]
            raw = body(copied)
            require(isinstance(origin, dict) and set(origin) == {"path", "bytes", "sha256"}
                    and isinstance(origin["path"], str) and Path(origin["path"]).is_absolute()
                    and origin["path"] != copied["path"] and Path(copied["path"]).name == stage + suffix
                    and origin["bytes"] == len(raw) and origin["sha256"] == digest(raw),
                    "Copied stage original differs from its literal live-origin reference")
            originals[key] = raw
        require(originals["actualResolvedLock"] == genuine_lock
                and set(proof["checkouts"]) == set(expected) and proof["localPackages"] == spec["expectedLocalPackages"],
                "Actual complete compiler checkout identity set differs")
        for name, checkout in proof["checkouts"].items():
            require(checkout["revision"] == expected[name]["state"]["revision"]
                    and checkout["packageRef"]["identity"] == name
                    and checkout["packageRef"]["location"] in spec["approvedPins"][name]["locations"],
                    "Actual compiler checkout identity differs")
    before = decode(body(receipt["sourceBefore"]))
    effective = decode(body(receipt["sourceAfterResolve"]))
    after = decode(body(receipt["sourceAfter"]))
    require(after == effective and before["commit"] == effective["commit"] == receipt["sourceCommit"]
            and before["tree"] == effective["tree"] == receipt["sourceTree"] and before["status"] == ""
            and set(before["files"]) == set(effective["files"]), "Effective compiled App source changed")
    changed = [name for name in before["files"] if before["files"][name] != effective["files"][name]]
    require(changed == [spec["originalSeed"]["repositoryPath"]]
            and effective["files"][changed[0]] == {"bytes": len(genuine_lock), "sha256": digest(genuine_lock)},
            "Only the genuine full resolution may change the clean source")
    return {"schema": "pinkha-original-application-product-input-join-v1",
            "status": "PASS_APPLICATION_INPUT_JOIN_ONLY", "sdkRevision": contract["revision"],
            "products": contract["products"], "physicalInventory": same_inventory(baseline, baseline),
            "remoteIdentities": len(expected), "actualMarkerSHA256": receipt["sdkMarkerSHA256"],
            "legacy1025ScopeClaimed": False, "historicalMain56Claimed": False,
            "fullProductAdmissionPerformed": False, "runtimeAcceptance": False}
