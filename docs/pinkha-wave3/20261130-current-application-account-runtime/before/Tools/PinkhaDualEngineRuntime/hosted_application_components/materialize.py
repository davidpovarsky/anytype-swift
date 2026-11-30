"""Finite original App evidence/products materialization for the hosted editor.

Only reviewed exact members of the two genuine App artifacts are retained.
Original absolute paths are provenance keys; they are never rewritten in JSON.
No code, package, native or generator command is invoked by this receiver.
"""
from __future__ import annotations
import copy
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import tarfile
import time
import urllib.parse
import urllib.request
import zipfile
from context import (
    require, relative, stable, sha, git_blob, decode, put, write as context_write,
    application_control_rows)
MIB = 1024 ** 2
GIB = 1024 ** 3
ROLE_CAPS = {"appEvidence": 512 * MIB, "appProducts": 2 * GIB + 32 * MIB, "previousWindow": 2 * MIB}
ROOT = EVIDENCE = DEADLINE = FLOOR = PULSE = None

def physical(path, directory=False):
    p = Path(path)
    require(p.is_absolute() and str(p) == os.path.normpath(str(p)), "Canonical absolute path required")
    for q in [*list(p.parents)[::-1], p]:
        if not os.path.lexists(q):
            continue
        require(not q.is_symlink(), "Symbolic controller/input path refused: " + str(q))
    if directory:
        require(p.is_dir(), "Physical directory absent: " + str(p))
    return p

def configure(root, pulse, deadline):
    global ROOT, EVIDENCE, DEADLINE, FLOOR, PULSE
    ROOT, EVIDENCE = Path(root), Path(root) / "evidence"
    DEADLINE, FLOOR, PULSE = deadline, 2 * GIB + 128 * MIB, pulse

def remaining(stage, *, limit=None):
    PULSE(stage)
    seconds = (DEADLINE if limit is None else min(DEADLINE, limit)) - time.monotonic()
    require(seconds > 0, "Owned receiver deadline: " + stage)
    return seconds

def write(path, value):
    return context_write(path, value, PULSE)

def download_artifact(role, row, origin):
    require(set(row) == {"url", "bytes", "sha256"}, "Closed artifact binding required")
    require(role in ROLE_CAPS and type(row["bytes"]) is int and 0 < row["bytes"] <= ROLE_CAPS[role], "Explicit whole artifact role length bound")
    require(re.fullmatch(r"[0-9a-f]{64}", row["sha256"]) is not None, "Artifact digest required")
    require(role in ("appEvidence", "appProducts", "previousWindow"),
            "Fixed actual current product or preceding job artifact role required")
    require(isinstance(origin, dict) and origin.get("repository") == "davidpovarsky/anytype-swift"
            and type(origin.get("artifactId")) is int and origin["artifactId"] > 0
            and row["bytes"] == origin["artifactBytes"] and row["sha256"] == origin["artifactSHA256"],
            "Whole actual original artifact metadata must bind the request")
    expected_url = ("https://api.github.com/repos/davidpovarsky/anytype-swift/actions/artifacts/"
                    + str(origin["artifactId"]) + "/zip")
    require(row["url"] == expected_url, "Only the exact same-repository original artifact is permitted")
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    require(isinstance(token, str) and token and "\n" not in token and "\r" not in token,
            "Existing Actions read credential required for actual original artifacts")
    def safe_redirect(url):
        value = urllib.parse.urlparse(url)
        host = value.hostname or ""
        return (value.scheme == "https" and not value.username and not value.password
                and value.port in (None, 443) and not value.fragment
                and (host == "github.com" or host.endswith(".githubusercontent.com")
                     or host.endswith(".blob.core.windows.net") or host.endswith(".actions.githubusercontent.com")))
    class ArtifactRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, request, response, code, message, headers, newurl):
            require(safe_redirect(newurl), "Unexpected original artifact redirect")
            redirected = super().redirect_request(request, response, code, message, headers, newurl)
            require(redirected is not None, "Artifact redirect was not a read request")
            redirected.remove_header("Authorization")
            return redirected
    target = EVIDENCE / "input-artifacts" / (role + ".download")
    target.parent.mkdir(parents=True, exist_ok=True)
    physical(target)
    deadline = min(time.monotonic() + 900, DEADLINE)
    remaining("artifact-download:" + role, limit=deadline)
    count = 0
    digest = hashlib.sha256()
    request = urllib.request.Request(row["url"], headers={
        "User-Agent": "Pinkha-Current-Product-Editor",
        "Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28"})
    opener = urllib.request.build_opener(ArtifactRedirect())
    with opener.open(request, timeout=min(30, remaining("artifact-open:" + role, limit=deadline))) as response:
        require(response.status == 200 and (response.geturl() == expected_url or safe_redirect(response.geturl())),
                "Unexpected final original artifact response")
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "wb") as stream:
            while True:
                require(time.monotonic() < deadline, "Artifact download deadline")
                require(shutil.disk_usage(ROOT).free >= FLOOR, "Artifact download emergency floor")
                block = response.read(1024 * 1024)
                if not block:
                    break
                count += len(block)
                require(count <= row["bytes"], "Artifact exceeds frozen length")
                digest.update(block)
                require(stream.write(block) == len(block), "Complete artifact original write required")
            stream.flush()
            os.fsync(stream.fileno())
    require(count == row["bytes"] and digest.hexdigest() == row["sha256"], "Downloaded artifact identity differs")
    write(EVIDENCE / (role + "-download.json"), dict(row, localPath=str(target),
          origin=origin, wholeBytesVerified=True, credentialRetained=False))
    return target


def archive_index(path, reference, expected, role):
    stable(path, reference, PULSE, ROLE_CAPS[role], keep=False)
    require(isinstance(expected, list) and 0 < len(expected) <= 50000, "Complete finite original ZIP index required")
    indexed = {}
    folded, total = set(), 0
    for row in expected:
        name = row["path"]
        relative(name[:-1] if name.endswith("/") else name)
        require(name not in indexed and name.rstrip("/").casefold() not in folded, "Duplicate indexed original member")
        indexed[name] = row
        folded.add(name.rstrip("/").casefold())
        total += row.get("bytes", 0)
    require(total <= 4 * GIB, "Bounded full original expanded index required")
    bundle = zipfile.ZipFile(path)
    infos = bundle.infolist()
    require(len(infos) == len(indexed), "Original ZIP complete member count differs")
    seen = set()
    for item in infos:
        PULSE("zip-header:" + role)
        require(item.filename in indexed and item.filename not in seen, "Unknown or repeated original ZIP member")
        seen.add(item.filename)
        row = indexed[item.filename]
        mode = (item.external_attr >> 16) & 0xffff
        require(mode == row["mode"] and not item.flag_bits & 1 and not stat.S_ISLNK(mode)
                and stat.S_IFMT(mode) in (0, stat.S_IFREG, stat.S_IFDIR), "Original ZIP member type/mode differs")
        if item.is_dir():
            require(row.get("directory") is True and item.file_size == 0, "Original directory header differs")
        else:
            require(row.get("directory", False) is False and 0 <= item.file_size <= ROLE_CAPS[role]
                    and item.file_size == row["bytes"] and item.CRC == row["CRC"]
                    and re.fullmatch(r"[0-9a-f]{64}", row["sha256"]), "Original member size/CRC/pin differs")
    return bundle, indexed

def retain_member(bundle, name, reference, destination):
    item = bundle.getinfo(name)
    require(not item.is_dir() and item.file_size == reference["bytes"], "Exact regular original member required")
    destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    physical(destination.parent, True)
    require(not os.path.lexists(destination), "Create-only selected original copy required")
    fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    h, count = hashlib.sha256(), 0
    with os.fdopen(fd, "wb") as output, bundle.open(item) as stream:
        while True:
            PULSE("retain-original:" + name)
            block = stream.read(MIB)
            if not block:
                break
            count += len(block)
            require(count <= reference["bytes"], "Original member grew during retention")
            h.update(block)
            require(output.write(block) == len(block), "Complete original write required")
        output.flush()
        os.fsync(output.fileno())
    require(count == reference["bytes"] and h.hexdigest() == reference["sha256"], "Whole original member copy differs")
    ref = {"path": str(destination), "bytes": count, "sha256": h.hexdigest()}
    stable(destination, ref, PULSE, max(count, 1), keep=False)
    return ref

def origin_checked(record, repository_source):
    original = record["origin"]
    run = record["runBody"]
    artifact = record["metadataBody"]
    require(original["repository"] == "davidpovarsky/anytype-swift"
            and str(run["id"]) == str(original["runID"])
            and run["head_sha"] == repository_source
            and run["status"] == "completed" and run["conclusion"] == "success"
            and run["run_attempt"] == original["attempt"], "Qualified original successful App run required")
    require(str(artifact["id"]) == str(original["artifactID"])
            and str(artifact["workflow_run"]["id"]) == str(run["id"])
            and artifact["workflow_run"]["head_sha"] == repository_source and artifact["expired"] is False
            and artifact["size_in_bytes"] == record["download"]["bytes"]
            and artifact["digest"] == "sha256:" + record["download"]["sha256"]
            and artifact["name"] == record["name"], "Exact original artifact/provider fields differ")
    return original

def tar_products(archive, specification, destination, inventory, owner):
    expected = {row["name"]: row for row in specification["members"]}
    require(len(expected) == len(specification["members"]) <= 200000 and expected,
            "Complete bounded original tar membership required")
    names = [relative(name.rstrip("/")) for name in expected]
    require(len(names) == len(set(names)) == len({name.casefold() for name in names}),
            "Original tar has a path or case alias")
    require(set(inventory) == {"app-derived", "ui-derived"}, "Both complete product families required")
    known = {}
    prefixes = {}
    for role, value in inventory.items():
        prefix = role + "/Build/Products"
        prefixes[role] = prefix
        rows = value["entries"]
        require(len(rows) <= 100000 and len({row["path"] for row in rows}) == len(rows),
                "Complete distinct original product inventory required")
        known[prefix] = {"kind": "directory", "mode": specification["rootModes"][role]}
        for row in rows:
            known[prefix + "/" + relative(row["path"])] = {k: v for k, v in row.items() if k != "path"}
    require(set(expected) == set(known), "Actual tar members must equal every original product inventory row")
    destination.mkdir(mode=0o700)
    seen, directories = set(), []
    with tarfile.open(archive, mode="r|gz") as bundle:
        for item in bundle:
            PULSE("product-tar-header")
            name = relative(item.name.rstrip("/"))
            require(name in expected and name not in seen, "Unknown or repeated original product member")
            seen.add(name)
            declared, row = expected[name], known[name]
            kind = ("directory" if item.isdir() else "file" if item.isfile()
                    else "symlink" if item.issym() else "hardlink" if item.islnk() else "forbidden")
            require(kind == declared["kind"] and item.size == declared["bytes"]
                    and item.mode == declared["mode"] and item.linkname == declared["linkname"]
                    and item.pax_headers == declared["paxHeaders"], "Whole original tar header differs")
            require(item.mode == row["mode"] and not item.mode & 0o7000, "Exact ordinary original product mode required")
            target = destination / name
            target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            physical(target.parent, True)
            require(not os.path.lexists(target), "Repeated original product target")
            if kind == "directory":
                require(row["kind"] == "directory" and item.size == 0, "Original product directory mismatch")
                target.mkdir(mode=0o700)
                directories.append((target, item.mode))
            elif kind == "file":
                require(row["kind"] == "file" and item.size == row["bytes"], "Original product file mismatch")
                h, count = hashlib.sha256(), 0
                fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
                with os.fdopen(fd, "wb") as output, bundle.extractfile(item) as stream:
                    while True:
                        PULSE("product-tar-body")
                        block = stream.read(MIB)
                        if not block:
                            break
                        count += len(block)
                        require(count <= row["bytes"], "Original product exceeds inventory")
                        h.update(block)
                        require(output.write(block) == len(block), "Complete original product write required")
                    require(count == row["bytes"] and h.hexdigest() == row["sha256"], "Whole product bytes differ")
                    output.flush()
                    os.fchmod(output.fileno(), item.mode)
                    os.fsync(output.fileno())
            elif kind == "symlink":
                require(row["kind"] == "symlink" and item.linkname == row["target"]
                        and not os.path.isabs(item.linkname), "Original internal product link differs")
                role = name.split("/", 1)[0]
                owner_root = destination / prefixes[role]
                resolved = (target.parent / item.linkname).resolve()
                require(resolved.is_relative_to(owner_root), "Original link escaped its product family")
                os.symlink(item.linkname, target)
                os.lchmod(target, item.mode)
            elif kind == "hardlink":
                source_name = relative(item.linkname)
                require(row["kind"] == "file" and source_name in seen and source_name in known
                        and known[source_name] == row and source_name.split("/", 1)[0] == name.split("/", 1)[0],
                        "Only exact earlier equal same-family regular hardlinks are permitted")
                source = physical(destination / source_name)
                stable(source, row, PULSE, max(row["bytes"], 1), keep=False)
                os.link(source, target, follow_symlinks=False)
            else:
                raise ValueError("Unsupported original product member type")
    require(seen == set(expected), "Original product archive was incomplete")
    for path, mode in reversed(directories):
        os.chmod(path, mode, follow_symlinks=False)
    products = {}
    for role, prefix in prefixes.items():
        root = physical(destination / prefix, True)
        actual = owner.inventory(root)
        expected_rows = {row["path"]: {k: v for k, v in row.items() if k != "path"} for row in inventory[role]["entries"]}
        require(actual == expected_rows and stat.S_IMODE(root.stat().st_mode) == specification["rootModes"][role],
                "Complete materialized original product inventory or root mode differs")
        products[role] = root
    return products

def materialize(request, controls, fixture, root, owner):
    spec = request["inputs"]
    application_rows = application_control_rows(request)
    source_mode = request["productContract"]["app"].get("sourceMode", "packages-v1")
    require(set(spec["artifacts"]) == {"appEvidence", "appProducts"}, "Exactly two original current App artifacts required")
    archive_files, copies, catalog, providers = {}, {}, {}, {}
    identities = [(str(row["origin"]["runID"]), row["origin"]["attempt"]) for row in spec["artifacts"].values()]
    require(len(set(identities)) == 1, "The two original App artifacts must be from one actual run/attempt")
    for role in ("appEvidence", "appProducts"):
        row = spec["artifacts"][role]
        origin = origin_checked(row, request["appSource"]["commit"])
        if source_mode == "application-v1":
            prefix = "pinkha-application-evidence-" if role == "appEvidence" else "pinkha-application-products-"
        else:
            prefix = "pinkha-current-native-evidence-" if role == "appEvidence" else "pinkha-current-native-products-"
        expected_name = prefix + str(origin["runID"]) + "-" + str(origin["attempt"])
        require(row["name"] == expected_name, "Current App artifact name differs")
        binding = {"repository": origin["repository"], "artifactId": int(origin["artifactID"]),
                   "artifactBytes": row["download"]["bytes"], "artifactSHA256": row["download"]["sha256"]}
        path = download_artifact(role, row["download"], binding)
        archive_files[role] = {"path": str(path), "bytes": row["download"]["bytes"], "sha256": row["download"]["sha256"]}
        bundle, indexed = archive_index(path, row["download"], row["members"], role)
        try:
            for member, reference in indexed.items():
                if reference.get("directory"):
                    continue
                destination = root / "inputs" / role / relative(member)
                copies[(role, member)] = retain_member(bundle, member, reference, destination)
        finally:
            bundle.close()
        providers[role] = origin
        catalog[role] = {"archive": archive_files[role], "memberCount": len(indexed),
                         "expandedBytes": sum(row.get("bytes", 0) for row in indexed.values()),
                         "allWholeHashesAndCRCVerified": True}
    custody = {}
    physical_paths = set()
    require(0 < len(spec["custody"]) <= 20000, "Complete explicit original custody is unbound")
    for row in spec["custody"]:
        old = row["originalPath"]
        original = PurePosixPath(old)
        require(original.is_absolute() and original.as_posix() == old and ".." not in original.parts
                and old not in custody, "Exact distinct original provenance path required")
        mechanism = row["mechanism"]
        if mechanism == "artifact-member":
            local = copies[(row["role"], relative(row["member"]))]
            origin_kind = "github-artifact-member"
        elif mechanism == "whole-artifact":
            local = archive_files[row["role"]]
            origin_kind = "github-artifact-member"
        elif mechanism == "primary-source":
            location = relative(row["sourcePath"])
            source = (fixture if row["sourceRoot"] == "app" else controls) / location
            require(row["sourceRoot"] in ("app", "controls"), "Exact primary source root required")
            body = stable(source, row, PULSE, 16 * MIB)
            require(git_blob(body) == row["gitBlob"], "Whole primary witness Git identity differs")
            local = put(root / "inputs/primary" / relative(row["retainedName"]), body, PULSE)
            origin_kind = "primary-git-body"
        else:
            raise ValueError("Unsupported explicit original custody mechanism")
        require({k: local[k] for k in ("bytes", "sha256")} == {k: row[k] for k in ("bytes", "sha256")}
                and local["path"] not in physical_paths, "Original custody changed identity or became ambiguous")
        physical_paths.add(local["path"])
        custody[old] = {"originalPath": old, "bytes": row["bytes"], "sha256": row["sha256"],
                        "originKind": origin_kind, "local": local}
    for role, record in spec["artifacts"].items():
        for name in ("run", "metadata"):
            original = record[name + "Reference"]
            require(original["path"] in custody, "Whole original provider body must be retained")
            body = stable(custody[original["path"]]["local"]["path"], original, PULSE, 2 * MIB)
            require(decode(body) == record[name + "Body"], "Original provider body differs from frozen artifact binding")
    contract = copy.deepcopy(request["productContract"])
    require(contract["ready"] is True and contract["custody"]["entries"] == {}
            and contract["schema"] == "pinkha-current-application-component-product-input-v1",
            "Only the reviewed current Application component contract may be materially bound")
    contract["custody"]["entries"] = custody
    for key in ("owner", "runtime"):
        row = contract["controls"][key]
        require(row["path"] is None, "Only an unbound control physical path may be bound")
        path = controls / relative(row["repositoryPath"])
        stable(path, row, PULSE, 2 * MIB)
        contract["controls"][key] = dict(row, path=str(path))
    for key, row in contract["controls"].get("sourceAdmissions", {}).items():
        location = relative(row["repositoryPath"])
        require(row["path"] is None and location in application_rows
                and {k: row[k] for k in ("bytes", "sha256", "gitBlob")} == application_rows[location],
                "Application admission is outside the exact reviewed source closure")
        path = controls / location
        data = stable(path, row, PULSE, 2 * MIB)
        require(git_blob(data) == row["gitBlob"], "Whole Application admission control changed")
        contract["controls"]["sourceAdmissions"][key] = dict(row, path=str(path))
    inventory_ref = contract["app"]["productsInventoryReference"]
    require(inventory_ref["path"] in custody, "Original complete product inventory must be retained")
    inventory = decode(stable(custody[inventory_ref["path"]]["local"]["path"], inventory_ref, PULSE, 32 * MIB))
    tar_ref = contract["app"]["productsArchive"]
    require(tar_ref["path"] in custody, "Exact original Products tar must be retained")
    tar_path = Path(custody[tar_ref["path"]]["local"]["path"])
    stable(tar_path, tar_ref, PULSE, 2 * GIB, keep=False)
    products = tar_products(tar_path, spec["productTar"], root / "inputs/products", inventory, owner)
    for role, path in products.items():
        require(contract["app"]["products"][role]["root"] is None, "Product path must be explicitly unbound")
        contract["app"]["products"][role]["root"] = str(path)
    require(contract["fixtureCheckout"]["root"] is None
            and contract["fixtureCheckout"]["requiredCommit"] == request["appSource"]["commit"],
            "Exact independent fixture source binding required")
    contract["fixtureCheckout"]["root"] = str(fixture)
    contract_ref = write(root / "inputs/product-contract.bound.json", contract)
    proof = write(EVIDENCE / "current-product-materialization.json", {
        "schema": "pinkha-current-application-component-materialization-v1",
        "status": "WHOLE_ORIGINALS_MATERIALIZED_ADMISSION_PENDING",
        "actualAppSource": request["appSource"], "sourceMode": source_mode, "artifactOrigins": providers,
        "archives": catalog, "custodyCount": len(custody), "boundContract": contract_ref,
        "originalJSONChanged": False, "productModeOrBytesChanged": False,
        "compilerInvocations": 0, "packageResolution": 0, "nativeGeneration": 0})
    return contract_ref, proof

def preceding_artifact_metadata(artifact_id, artifact_sha, request):
    require(re.fullmatch(r"[1-9][0-9]*", artifact_id or "")
            and re.fullmatch(r"[0-9a-f]{64}", artifact_sha or ""), "Exact preceding action outputs required")
    url = "https://api.github.com/repos/davidpovarsky/anytype-swift/actions/artifacts/" + artifact_id
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    require(isinstance(token, str) and token and "\n" not in token and "\r" not in token, "Existing Actions read token required")
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            raise ValueError("Metadata redirect refused")
    query = urllib.request.Request(url, headers={"Authorization": "Bearer " + token,
        "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "Pinkha-Current-Product-Editor"})
    with urllib.request.build_opener(NoRedirect()).open(query, timeout=min(30, remaining("preceding-metadata"))) as response:
        require(response.status == 200 and response.geturl() == url, "Exact preceding artifact metadata response required")
        body = response.read(MIB + 1)
    require(0 < len(body) <= MIB, "Bounded complete preceding metadata required")
    value = decode(body)
    expected_name = ("pinkha-current-editor-continuation-" + os.environ["GITHUB_RUN_ID"] + "-"
                     + os.environ["GITHUB_RUN_ATTEMPT"] + "-" + request["family"] + "-en")
    require(str(value["id"]) == artifact_id and value["name"] == expected_name
            and str(value["workflow_run"]["id"]) == os.environ["GITHUB_RUN_ID"]
            and value["workflow_run"]["head_sha"] == os.environ["GITHUB_SHA"]
            and value["digest"] == "sha256:" + artifact_sha and value["expired"] is False
            and type(value["size_in_bytes"]) is int and 0 < value["size_in_bytes"] <= ROLE_CAPS["previousWindow"],
            "Exact same-window preceding owner artifact metadata differs")
    retained = put(EVIDENCE / "preceding-artifact-metadata.original.json", body, PULSE)
    return value, retained

def previous_window(request, artifact_id, artifact_sha):
    require(request["continuationRequired"] is True, "Actual preceding window is required")
    metadata, metadata_ref = preceding_artifact_metadata(artifact_id, artifact_sha, request)
    binding = {"repository": "davidpovarsky/anytype-swift", "artifactId": int(artifact_id),
               "artifactBytes": metadata["size_in_bytes"], "artifactSHA256": artifact_sha}
    row = {"url": "https://api.github.com/repos/davidpovarsky/anytype-swift/actions/artifacts/"
                  + artifact_id + "/zip", "bytes": metadata["size_in_bytes"], "sha256": artifact_sha}
    path = download_artifact("previousWindow", row, binding)
    with zipfile.ZipFile(path) as bundle:
        infos = bundle.infolist()
        require(len(infos) == 1 and infos[0].filename == "continuation.json"
                and 0 < infos[0].file_size <= MIB and not infos[0].flag_bits & 1
                and stat.S_IFMT(infos[0].external_attr >> 16) in (0, stat.S_IFREG),
                "One complete preceding continuation receipt required")
        body = bundle.read(infos[0])
    value = decode(body)
    require(value["schema"] == "pinkha-current-product-editor-hosted-continuation-v1"
            and value["status"] == "PASS_ORIGINAL_EDITOR_TWO_CELLS_VISUAL_PENDING"
            and value["runID"] == os.environ["GITHUB_RUN_ID"]
            and value["runAttempt"] == os.environ["GITHUB_RUN_ATTEMPT"]
            and value["workflowSourceCommit"] == os.environ["GITHUB_SHA"]
            and value["job"] == "editor_en" and value["rootWindow"] == request["rootWindow"]
            and value["family"] == request["family"] and value["language"] == "en"
            and value["appSource"] == request["appSource"]
            and value["allKnownGroupsClosed"] is True and value["commands"] <= 128
            and value["activeAndCleanupSeconds"] <= 15000
            and value["cellIDs"] == [request["family"] + "-en-light", request["family"] + "-en-dark"]
            and value["qualifiedPreparations"] == 2 and value["qualifiedUIMethods"] == 8,
            "Exact successful prior two-cell original owner closure required")
    original = put(EVIDENCE / "preceding-job-continuation.original.json", body, PULSE)
    return value, {"receipt": original, "metadata": metadata_ref}
