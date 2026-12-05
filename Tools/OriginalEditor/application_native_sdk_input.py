"""Adopt the exact archived original native ABI into a new Mac SDK execution.

The archived producer remains04e0/run46259857756. Its original complete-retention
and original-verifier PASS are reused as historical component evidence. No old
runner/toolchain paths are created, and no GitHub identity is assigned to a Mac.
Current source equality and every installed Lib byte are checked independently.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess

from local_execution import require
from hosted_native_sdk_input import EQUAL_SCOPES
from hosted_import_abi_input import exact_file, LIB, EXPORTS

SOURCE = "04e0ab2c916542597a40f3a84669cee7fc44d529"
RUN = "46259857756"
LOGICAL = PurePosixPath("/Users/runner/work/anytype-swift/anytype-swift")
SCHEMA = "otzaria.original-archived-native-application-input/1"
ARCHIVE_SHA = "66952766b0df5d4b6e7248f9a5db58ad2ff7e8918fe2c41b9904d9b17223fda0"
INDEX_SHA = "10d9520cd332b0b5bed993327e8713227bdf5f715ea77ffc25fe71965a94b76c"
ABI_SHA = "fcc37474d1c8d1d6a5d8b6f1b42f41af325f30eb3adbf79e5018d856c65eba60"
MANIFEST = "Tools/OriginalEditor/HostedSDK/native-producer.json"

def sha(path):
    path = Path(path)
    require(path.is_file() and not path.is_symlink(), "Missing or aliased retained native input")
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def git(root, *args):
    return subprocess.check_output(["git", "--no-replace-objects", "-C", str(root), *args],
                                   text=True, timeout=120).strip()

def read(path):
    return json.loads(Path(path).read_bytes())

def original_component(root, archive_root):
    root, archive_root = Path(root).resolve(strict=True), Path(archive_root)
    require(archive_root.is_absolute() and archive_root.resolve() == archive_root
            and archive_root != root and not archive_root.is_relative_to(root / "Dependencies"),
            "Native retention must remain separate from the current SDK inputs")
    manifest = read(root / MANIFEST)
    require(manifest["source_sha"] == SOURCE and manifest["run_id"] == RUN
            and manifest["reviewed_status"] == "PASS_NATIVE_ABI_COMPLETE_PRIVATE_RETENTION"
            and manifest["index_sha256"] == INDEX_SHA
            and manifest["native_abi_input_sha256"] == ABI_SHA
            and manifest["full_sdk_accepted"] is False and manifest["editor_ui_accepted"] is False,
            "Original native producer/source scope differs")
    final, retention = read(archive_root / "final.json"), read(archive_root / "retention.json")
    require(sha(archive_root/"final.json") == manifest["final"]["digest"].removeprefix("sha256:")
            and sha(archive_root/"retention.json") == manifest["retention"]["digest"].removeprefix("sha256:")
            and final["status"] == "PASS_NATIVE_ABI" and final["builder_exit_code"] == 0
            and final["source_sha"] == SOURCE and final["run_id"] == RUN
            and final["native_result_sha256"] == manifest["native_result_sha256"]
            and final["private_retention_asset"] == manifest["retention"]
            and retention["qualification_status"] == retention["original_verifier_status"] == "PASS"
            and retention["native_producer_success"] is True
            and retention["collector_errors"] == retention["missing_required_current_files"] == []
            and retention["scope"] == "ACTUAL_ORIGINAL_NATIVE_COMPLETE_CLOSURE"
            and retention["source_sha"] == SOURCE and retention["run_id"] == RUN
            and retention["parts"] == manifest["parts"],
            "The original qualified native retention did not close successfully")
    part = manifest["parts"][0]
    require(len(manifest["parts"]) == 1 and part["digest"] == "sha256:" + ARCHIVE_SHA
            and sha(archive_root/part["name"]) == ARCHIVE_SHA
            and (archive_root/part["name"]).stat().st_size == part["size"] == 1849226075
            and sha(archive_root/"ORIGINAL-FILE-INDEX.json") == INDEX_SHA,
            "Complete immutable native archive or index bytes differ")
    index = read(archive_root/"ORIGINAL-FILE-INDEX.json")
    rows = index["files"]
    require(index["schema"] == "otzaria.actual-hosted-file-transport/1"
            and index["producer_source_sha"] == SOURCE
            and len(rows) == manifest["file_count"] == retention["file_count"] == 8857
            and sum(row["bytes"] for row in rows) == retention["uncompressed_bytes"] == 5303758500
            and len({row["original_path"] for row in rows}) == len(rows),
            "Original complete native archive membership differs")
    indexed = {row["original_path"]: row for row in rows}
    evidence = archive_root/"retained-evidence"/"files"/str(LOGICAL).lstrip("/")/"build/hosted-native-evidence"
    require(evidence.is_dir() and evidence.resolve() == evidence, "Exact retained native proof files are absent")
    def indexed_bytes(logical):
        logical = str(logical)
        require(logical in indexed, "Unindexed historical native evidence path")
        row = indexed[logical]
        relative = PurePosixPath(row["member"])
        require(relative.parts[0] == "files" and ".." not in relative.parts
                and row["original_path"] == "/" + str(relative.relative_to("files")),
                "Native archive member path differs")
        path = archive_root/"retained-evidence"/relative
        require(path.resolve().is_relative_to((archive_root/"retained-evidence").resolve())
                and path.stat().st_size == row["bytes"] and sha(path) == row["sha256"],
                "Retained native proof differs from the complete original index")
        return path.read_bytes()
    abi_path = evidence/"ABI_INPUT.json"
    require(sha(abi_path) == ABI_SHA
            and hashlib.sha256(indexed_bytes(LOGICAL/"build/hosted-native-evidence/ABI_INPUT.json")).hexdigest() == ABI_SHA,
            "Actual native ABI admission bytes differ")
    value = read(abi_path)
    identity = value["github_execution"]
    require(identity == {"job":"native-abi","producer_kind":"github-actions",
            "repository":"davidpovarsky/anytype-swift","run_attempt":"1","run_id":RUN,
            "runner_arch":"ARM64","runner_os":"macOS","source_sha":SOURCE,
            "workflow_ref":"davidpovarsky/anytype-swift/.github/workflows/otzaria-current-native-abi.yml@refs/heads/codex/otzaria-wave1-hosted-abi-retention-20261129"},
            "Original archived producer identity was changed or relabelled")
    require(value["schema"] == "otzaria.original-import-hosted-sdk-input/1"
            and value["status"] == "PASS" and value["sdk_source_sha"] == SOURCE
            and value["producer_kind"] == "github-actions"
            and value["generated_files_verified"] == 733
            and value["generated_files_written"] == value["generators_replayed"] == 0
            and value["full_sdk_accepted"] is False and value["editor_ui_accepted"] is False,
            "Original native ABI scope differs")
    native = value["native_qualification"]
    counts = {"native9":9,"rpc9":9,"cancel_panic":1,"bundled_semantic":6,
              "schema_closure":11,"relation_target_closure":12,
              "imported_creation_date":6,"bounded_native_metadata":12}
    require(native["status"] == "PASS" and native["native_source_tree"] == "94805c1b5ac644d3ef4e12f554b9326d54286aeb"
            and native["counts"] == {name:{"passes":count,"failures":0,"skipped":0,"not_run":0} for name,count in counts.items()}
            and native["source_module_link_stability"] == "PASS"
            and native["owned_command_groups_drained"] is True,
            "Original native and RPC component acceptance is incomplete")
    from fresh_swift_input import qualify
    historical = qualify(evidence, value["historical_receipts"], value["fresh_changed_swift"], exact_file)
    proofs = {name:read(exact_file(evidence,row)) for name,row in value["qualification_receipts"].items()}
    require(set(proofs) == {"generation_qualification","changed_swift_qualification","final_native_rpc_union"}
            and all(proofs[name] == item for name,item in historical.items())
            and proofs["final_native_rpc_union"] == native,
            "Original generation, fresh Swift and native receipts differ")
    command_names = {"gomobile_bind","generated_invocation_link","ios_arm64_exports",
                     "ios-simulator_arm64_exports","ios-simulator_x86_64_exports"}
    require(set(value["commands"]) == command_names, "Original ABI command closure is incomplete")
    for name,row in value["commands"].items():
        command = read(exact_file(evidence,row))
        require(command["returncode"] == 0 and command["timed_out"] is False
                and command["owned_group_drained"] is True and command["command"],
                "Original native command did not complete: "+name)
        for stream in ("stdout","stderr"):
            exact_file(evidence,command[stream])
    wrapper = read(exact_file(evidence,value["pinned_wrapper"]))
    require(wrapper["schema"] == "otzaria.gomobile-pinned-wrapper-observation/1"
            and wrapper["status"] == "THREE_ACTUAL_PINNED_WRAPPERS_PASS"
            and wrapper["control_sha"] == SOURCE
            and wrapper["original_gomobile_modified"] is False
            and wrapper["rejected_archives_reused"] is False
            and wrapper["original_go_sum_preserved"] is True
            and wrapper["all_targets_admitted_before_compile"] is True
            and [x["target"] for x in wrapper["targets"]] == ["ios-arm64","iossimulator-arm64","iossimulator-amd64"],
            "Original retained pinned wrapper qualification differs")
    # These are archived logical path references. Never create or execute them.
    wrapper_rows=[]
    def collect(item):
        if isinstance(item,dict):
            if isinstance(item.get("path"),str) and item["path"].startswith("/") and "bytes" in item and "sha256" in item:
                wrapper_rows.append(item)
            for child in item.values(): collect(child)
        elif isinstance(item,list):
            for child in item: collect(child)
    collect(wrapper)
    require(len(wrapper_rows) == 75
            and all(row["path"] in indexed and all(indexed[row["path"]][key] == row[key] for key in ("bytes","sha256"))
                    for row in wrapper_rows),
            "Original wrapper input/output references lost their exact retained bytes")
    require(set(value["defined_exports"]) >= EXPORTS
            and value["verified_architectures"] == {"ios":["arm64"],"ios-simulator":["arm64","x86_64"]}
            and value["source_unchanged_after_bind"] is True and value["owned_command_groups_drained"] is True,
            "Original native export/platform/source closure differs")
    equivalence={}
    for scope in EQUAL_SCOPES:
        original, current = git(root,"rev-parse",SOURCE+":"+scope),git(root,"rev-parse","HEAD:"+scope)
        require(original == current, "Current SDK changed an original native/compiler input: "+scope)
        equivalence[scope]=current
    lib = root/LIB
    names=sorted(p.relative_to(root).as_posix() for p in lib.rglob("*") if p.is_file())
    require(names == sorted(row["path"] for row in value["lib_files"])
            and len(names) == 17 and not any(p.is_symlink() for p in lib.rglob("*")),
            "Installed original native binary membership differs")
    for row in value["lib_files"]: exact_file(root,row)
    return {"status":"PASS_ORIGINAL_ARCHIVED_NATIVE_COMPONENT_ONLY","native_source":SOURCE,
            "native_run_id":RUN,"native_manifest_sha256":sha(root/MANIFEST),
            "native_receipt_sha256":ABI_SHA,"archive_sha256":ARCHIVE_SHA,"index_sha256":INDEX_SHA,
            "original_native_producer_identity":identity,"native_qualification":native,
            "lib_files":value["lib_files"],"equivalent_source_scopes":equivalence,
            "original_wrapper_references_verified":len(wrapper_rows),
            "original_live_wrapper_verifier_replayed":False,
            "original_live_wrapper_verifier_reuse":"IMMUTABLE_ORIGINAL_RETENTION_ORIGINAL_VERIFIER_PASS",
            "original_generation_and_fresh_swift_verifiers_replayed":True,
            "historical_receipts_modified":False,"native_builds_replayed":0,
            "generated_files_verified":733,"generated_files_written":0,
            "full_sdk_accepted":False,"editor_ui_accepted":False}

def verify(root, path, digest, source):
    root,path=Path(root).resolve(strict=True),Path(path)
    require(path.is_absolute() and path.resolve() == path and path.is_relative_to(root/"build")
            and re.fullmatch(r"[a-f0-9]{64}",digest or "") and sha(path) == digest,
            "Exact owned application native adoption receipt is required")
    value=read(path)
    require(value["schema"] == SCHEMA and value["consumer_source_sha"] == source["head_sha"] == git(root,"rev-parse","HEAD")
            and value["consumer_execution_sha256"] == source["execution_identity"]["local_execution_sha256"]
            and source["execution_identity"]["producer_kind"] == "local-mac"
            and not any(os.environ.get(key) for key in ("GITHUB_RUN_ID","GITHUB_SHA","GITHUB_RUN_ATTEMPT"))
            and value["native_receipts_modified"] is False and value["native_builds_replayed"] == 0,
            "Current Mac native adoption identity differs")
    component=original_component(root,Path(value["archive_root"]))
    require(value["native_component"] == component, "Original native component proof changed")
    adoption=source["generated_import_source"]["application_sdk50b_source_adoption"]
    require(adoption["current_source"] == source["head_sha"]
            and adoption["native_abi_input_changes"] == adoption["generated_source_changes"] == 0,
            "Current source composition lacks native/generated equality")
    return {"schema":SCHEMA,"receipt_sha256":digest,
            "app_source_sha":source["head_sha"],"producer_kind":"local-mac",**component,
            "status":"PASS","original_component_status":component["status"]}

def main():
    p=argparse.ArgumentParser(__doc__)
    for name in ("root","archive-root","source-before","output"):
        p.add_argument("--"+name,type=Path,required=True)
    args=p.parse_args()
    from application_framework_profile import source_observation
    source=read(args.source_before)
    require(source == source_observation(args.root), "Actual source differs from current owner")
    require(args.output.is_absolute() and args.output.is_relative_to(args.root/"build")
            and not args.output.exists(), "Adoption output must be fresh and owned")
    value={"schema":SCHEMA,"consumer_source_sha":source["head_sha"],
           "consumer_execution_sha256":source["execution_identity"]["local_execution_sha256"],
           "archive_root":str(args.archive_root),"native_receipts_modified":False,
           "native_builds_replayed":0,"native_component":original_component(args.root,args.archive_root)}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(value,indent=2,sort_keys=True)+"\n")
    verified=verify(args.root,args.output,sha(args.output),source)
    print(json.dumps({"status":verified["status"],"original_component_status":verified["original_component_status"],
                      "receipt":str(args.output),"sha256":sha(args.output)},indent=2))

if __name__=="__main__":main()
