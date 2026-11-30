"""Join genuine Any FileWorkshop UI observations to their original file receipts.

This reader performs no UI, engine, account, registry or Bridge mutations. The
caller must first qualify the exact original XCTest method and actual process
result. Native HTTP reads remain the actual compiled UI method's observations.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import re
import uuid

MIB = 1024 ** 2
APP_ID = "org.itorah.miniapps.fileworkshop"


def require(value, message):
    if not value:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def request_id(value):
    require(isinstance(value, str), "Actual request identifier must be text")
    result = str(uuid.UUID(value))
    require(value.lower() == result, "Original UUID spelling differs")
    return result


def scope(request, bundle):
    source = request["source"]
    metadata = source["metadata"]
    values = (metadata["anytype.accountID"], metadata["anytype.spaceID"], source["documentID"])
    require(source["appID"] == bundle and metadata["pinkha.engine"] == "any"
            and all(isinstance(value, str) and value for value in values),
            "Actual file request lost its exact Any account/Space/document")
    return values


def journal_path(source_data, request, bundle):
    owner = ["any", *scope(request, bundle)]
    # Preserve the same JSONEncoder-array scope spelling as the original Any
    # journal and the unchanged isolation_acceptance.py verifier.
    raw = json.dumps(owner, ensure_ascii=False, separators=(",", ":")).replace("/", "\\/").encode()
    return (Path(source_data) / "Library/Application Support/MiniAppsReceipts/any"
            / sha(raw) / (request_id(request["id"]) + ".json"))


def verify_any_files(stage, source_data, fixture, source_bundle, evidence,
                     read_original, write_original, write_json):
    """Retain whole original report/Bridge/files/journals and check their joins."""
    bridge, source_data, evidence = map(Path, (stage["bridge"], source_data, evidence))
    originals = evidence / "private-any-file-originals"
    references = {}

    def retain(name, path, maximum=8 * MIB):
        data = read_original(path, maximum)
        reference = write_original(originals / name, data)
        references[name] = {"originalPath": str(path), "retained": reference}
        return data

    report_raw = retain("ui-report.json", bridge / "miniapps-any-file-workshop-report.json")
    report = json.loads(report_raw)
    require(report["status"] == "REAL_ANY_FILE_WORKSHOP_UI_PASS"
            and report["sourceSHA"] == fixture["sourceSHA"] and report["runID"] == fixture["runID"]
            and report["manualOriginalAccountAndSpaceReopen"] is True
            and report["actualColdCompanionReturn"] is True
            and report["replayedCallbacks"] == 2
            and report["syntheticRequests"] == report["syntheticResults"] == report["directNativeTestMutations"] == 0,
            "Actual Any file scope/source/authentication observations differ")
    success_ids = [request_id(report[key]) for key in ("warmRequestID", "coldRequestID")]
    foreign_ids = [request_id(value) for value in report["foreignReadRequestIDs"]]
    cancel_ids = [request_id(value) for value in report["cancelledRequests"]]
    require(len(foreign_ids) == 2 and len(cancel_ids) == 4
            and len(set(success_ids + foreign_ids + cancel_ids)) == 8,
            "Two actual saves, four original file read/cancels and two foreign probes required")
    hashes = [report["firstSHA256"], report["secondSHA256"]]
    require(len(set(hashes)) == 2 and all(isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value)
                                         for value in hashes), "Distinct original file byte identities required")
    records = {}
    for identifier in success_ids + foreign_ids + cancel_ids:
        row = json.loads(retain("request-" + identifier + ".json", bridge / "requests" / (identifier + ".json")))
        request, result = row["request"], row["result"]
        require(request_id(request["id"]) == request_id(result["requestID"]) == identifier
                and request["appID"] == APP_ID and row["acknowledged"] is True,
                "Actual request/result/final ACK identity differs")
        scope(request, source_bundle)
        records[identifier] = row
    warm, cold = (records[identifier] for identifier in success_ids)
    before, after = (records[identifier] for identifier in foreign_ids)
    owner = scope(warm["request"], source_bundle)
    foreign = scope(before["request"], source_bundle)
    require(owner == scope(cold["request"], source_bundle)
            and foreign == scope(after["request"], source_bundle) and owner[0] != foreign[0],
            "Owner and foreign account identities are not independent and stable")

    attachment_refs = {}
    def attachment(item):
        identifier = request_id(item["attachmentID"])
        require(item["kind"] == "file" and item.get("text") is None,
                "The actual file payload became text")
        if identifier not in attachment_refs:
            body = retain("attachment-" + identifier + ".original", bridge / "attachments" / identifier, MIB)
            attachment_refs[identifier] = {"bytes": len(body), "sha256": sha(body)}
        return attachment_refs[identifier]

    expected_files = []
    require(len(report["nativeReceipts"]) == 2, "Both original native commit receipts are required")
    for index, identifier in enumerate(success_ids):
        row = records[identifier]
        request, result = row["request"], row["result"]
        require(result["status"] == "success" and result["operation"] == "insert"
                and len(result["items"]) == 1 and result["items"][0]["name"] == "document.txt",
                "Actual FileWorkshop save differs")
        returned = attachment(result["items"][0])
        require(returned["sha256"] == hashes[index] and returned["bytes"] > 0,
                "The genuine returned file bytes differ")
        inputs = [item for item in request["inputs"] if item["kind"] == "file"]
        require(len(inputs) == index and (index == 0 or attachment(inputs[0])["sha256"] == hashes[0]),
                "Warm context or cold selected native file differs")
        receipt_original = report["nativeReceipts"][index]
        expected_raw = receipt_original["wholeOriginalJSON"].encode()
        require(sha(expected_raw) == receipt_original["sha256"], "The UI's original receipt bytes differ")
        actual_raw = retain("native-receipt-" + identifier + ".json",
                            journal_path(source_data, request, source_bundle), 2 * MIB)
        require(actual_raw == expected_raw, "Actual on-disk native receipt differs from the UI observation")
        journal = json.loads(actual_raw)
        plan, files = journal["plan"], journal["files"]
        require(plan["completed"] is True and request_id(plan["requestID"]) == identifier
                and plan["insertedBlocks"] == {} and set(files) == {"miniapps-result-0"}
                and isinstance(journal["nativeStoreID"], str) and journal["nativeStoreID"],
                "Actual file commit lacks a completed native owner receipt")
        file = files["miniapps-result-0"]
        require(isinstance(file["fileID"], str) and file["fileID"]
                and file["sha256"] == returned["sha256"] and file["bytes"] == returned["bytes"]
                and file["name"] == "document.txt", "Native file identity/content differs from the returned bytes")
        expected_files.append(file["fileID"])
    require(len(set(expected_files)) == 2 and sorted(expected_files) == report["nativeFileIDs"],
            "The two original native files were replaced or duplicated")
    captured_keys = ("anytype.accountID", "anytype.spaceID", "anytype.blocks")
    for index, identifier in enumerate(cancel_ids):
        row = records[identifier]
        request, result = row["request"], row["result"]
        require(scope(request, source_bundle) == owner
                and request["source"]["documentText"] == warm["request"]["source"]["documentText"]
                and all(request["source"]["metadata"][key] == warm["request"]["source"]["metadata"][key]
                        for key in captured_keys), "A file read/cancel escaped its original native document")
        inputs = [item for item in request["inputs"] if item["kind"] == "file"]
        require(len(inputs) == 1 and attachment(inputs[0])["sha256"] == hashes[index % 2]
                and result["status"] == "cancelled" and result["items"] == [],
                "Selected file bytes changed after cancel/replay/cold reopen")
        journal = journal_path(source_data, request, source_bundle)
        require(not journal.exists() and not journal.is_symlink(),
                "A cancelled file read created a native mutation receipt")
    for row in (before, after):
        request, result = row["request"], row["result"]
        journal = journal_path(source_data, request, source_bundle)
        require(result["status"] == "cancelled" and result["items"] == []
                and not [item for item in request["inputs"] if item["kind"] == "file"]
                and not journal.exists() and not journal.is_symlink(),
                "A foreign-account probe mutated native files or created a receipt")
    require(before["request"]["source"]["documentText"] == after["request"]["source"]["documentText"]
            and all(before["request"]["source"]["metadata"][key] == after["request"]["source"]["metadata"][key]
                    for key in (*captured_keys, "anytype.nativeVersion")),
            "Foreign native text/blocks/version changed")
    observation = report["foreignPending"]
    pending_raw = observation["recordJSON"].encode()
    pending = json.loads(pending_raw)
    require(sha(pending_raw) == observation["recordSHA256"]
            and observation["selectedAccountID"] == foreign[0]
            and pending["request"] == cold["request"] and pending["result"] == cold["result"]
            and pending["acknowledged"] is False, "A foreign account consumed the genuine pending file result")
    references["foreign-pending.original.json"] = {
        "embeddedIn": "ui-report.json:foreignPending.recordJSON",
        "retained": write_original(originals / "foreign-pending.original.json", pending_raw)}
    proof = {"schema": "pinkha-current-any-file-workshop-original-join-v1",
        "status": "REAL_CURRENT_ANY_FILE_ROUND_TRIP_AND_ACCOUNT_ISOLATION_PASS",
        "originalReportSHA256": sha(report_raw), "originals": references,
        "sourceSHA": fixture["sourceSHA"], "runID": fixture["runID"],
        "actualFileSaves": 2, "actualOwnerFileReadAndCancels": 4,
        "actualForeignAccountReadAndCancels": 2, "nativeFileIDs": expected_files,
        "actualColdCompanionReturn": True,
        "requiredRealUserInteraction": ["open original saved account", "open original Space"],
        "callbackDrivenAccountSelectionClaimed": False, "nativeMutationAndBridgeACKAtomicClaimed": False,
        "nativeHTTPReadsPerformedByThisVerifier": 0, "originalXCTestResultRequiredSeparately": True,
        "sourceOrBridgeMutationPerformedByThisVerifier": False}
    write_json(evidence / "any-file-roundtrip-qualified.json", proof)
    return proof
