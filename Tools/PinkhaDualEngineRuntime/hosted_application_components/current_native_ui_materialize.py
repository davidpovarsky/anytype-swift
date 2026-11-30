"""Finite original NativeUI evidence/products materialization for current components.

Only reviewed exact members of the two genuine NativeUI artifacts are retained.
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
ROLE_CAPS = {"nativeUIEvidence": 512 * MIB, "nativeUIProducts": 2 * GIB + 32 * MIB}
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
    require(role in ("nativeUIEvidence", "nativeUIProducts"),
            "Exactly the two genuine current NativeUI artifact roles required")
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
            and run["run_attempt"] == original["attempt"], "Qualified original successful NativeUI control run required")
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
    require(isinstance(inventory, dict) and 0 < len(inventory) <= 100000,
            "Complete original NativeUI inventory dictionary required")
    prefix = "native-ui/derived/Build/Products"
    require(specification["prefix"] == prefix and type(specification["rootMode"]) is int,
            "One exact separate NativeUI product family required")
    known = {prefix: {"kind": "directory", "mode": specification["rootMode"]}}
    for name, row in inventory.items():
        known[prefix + "/" + relative(name)] = row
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
                owner_root = destination / prefix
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
    root = physical(destination / prefix, True)
    require(owner.inventory(root) == inventory and stat.S_IMODE(root.stat().st_mode) == specification["rootMode"],
            "Complete original NativeUI product inventory/root mode differs")
    return root

def materialize_current_native_ui(request, controls, fixture, root, owner, pulse, deadline):
    """Whole originals only; no build16 receipt or App-derived UI substitution."""
    spec = request["nativeUIInputs"]
    binding = copy.deepcopy(request["currentNativeUI"])
    require(binding["schema"] == "pinkha-current-application-native-ui-product-input-v1"
            and binding["ready"] is True and binding["custody"]["entries"] == {}
            and binding["productsRoot"] is None
            and binding["productPrefix"] == "native-ui/derived/Build/Products",
            "Exact separately bound current NativeUI product input required")
    require(set(spec["artifacts"]) == {"nativeUIEvidence", "nativeUIProducts"},
            "Exactly two genuine NativeUI artifacts required")
    control_sha = binding["controlSource"]["commit"]
    require(re.fullmatch(r"[0-9a-f]{40}", control_sha)
            and re.fullmatch(r"[0-9a-f]{40}", binding["controlSource"]["tree"])
            and binding["compilerSource"] == request["appSource"],
            "NativeUI control identity and exact current Application compiler source are mandatory")
    identities = [(str(r["origin"]["runID"]),r["origin"]["attempt"]) for r in spec["artifacts"].values()]
    require(len(set(identities)) == 1
            and len({r["origin"]["artifactID"] for r in spec["artifacts"].values()}) == 2
            and binding["artifactOrigins"] == {k:r["origin"] for k,r in spec["artifacts"].items()},
            "Two distinct NativeUI artifacts must retain one exact compiler run and their literal origins")
    product_members = spec["artifacts"]["nativeUIProducts"]["members"]
    require(len(product_members) == 1 and product_members[0]["path"] == "native-ui-products.tar"
            and product_members[0].get("directory",False) is False,
            "The separate NativeUI products artifact contains exactly its one original product tar")
    destination = Path(root)/"current-native-ui"
    require(not os.path.lexists(destination), "Fresh separate NativeUI custody root required")
    destination.mkdir(mode=0o700); (destination/"evidence").mkdir(mode=0o700)
    configure(destination,pulse,deadline)
    archives,copies,catalog,origins = {},{},{},{}
    for role in ("nativeUIEvidence","nativeUIProducts"):
        row=spec["artifacts"][role]
        require(row["role"] == role,"NativeUI artifact role differs from its literal binding")
        origin=origin_checked(row,control_sha)
        stem="pinkha-current-native-ui-evidence-" if role=="nativeUIEvidence" else "pinkha-current-native-ui-products-"
        require(row["name"]==stem+str(origin["runID"])+"-"+str(origin["attempt"]),
                "Exact original NativeUI artifact name differs")
        identity={"repository":origin["repository"],"artifactId":int(origin["artifactID"]),
                  "artifactBytes":row["download"]["bytes"],"artifactSHA256":row["download"]["sha256"]}
        archive=download_artifact(role,row["download"],identity)
        archives[role]={"path":str(archive),"bytes":row["download"]["bytes"],"sha256":row["download"]["sha256"]}
        bundle,indexed=archive_index(archive,row["download"],row["members"],role)
        try:
            for name,pin in indexed.items():
                if not pin.get("directory"):
                    copies[(role,name)]=retain_member(bundle,name,pin,destination/"inputs"/role/relative(name))
        finally: bundle.close()
        origins[role]=origin
        catalog[role]={"archive":archives[role],"memberCount":len(indexed),
                       "expandedBytes":sum(x.get("bytes",0) for x in indexed.values()),
                       "wholeMemberHashesAndCRCVerified":True}
    custody={}; custody_sources={}; physical_paths=set()
    require(isinstance(spec["custody"],list) and 0<len(spec["custody"])<=20000,
            "Complete literal NativeUI original custody is unbound")
    for row in spec["custody"]:
        old=row["originalPath"]; original=PurePosixPath(old)
        require(original.is_absolute() and original.as_posix()==old and ".." not in original.parts
                and old not in custody,"Unique literal NativeUI original path required")
        mechanism=row["mechanism"]
        if mechanism=="artifact-member":
            local=copies[(row["role"],relative(row["member"]))]; kind="github-artifact-member"
        elif mechanism=="whole-artifact":
            local=archives[row["role"]]; kind="github-artifact-member"
        elif mechanism=="primary-source":
            require(row["sourceRoot"] in ("app","controls"),"Exact already-admitted source root required")
            path=(Path(fixture) if row["sourceRoot"]=="app" else Path(controls))/relative(row["sourcePath"])
            data=stable(path,row,PULSE,16*MIB)
            require(git_blob(data)==row["gitBlob"],"Whole primary NativeUI source witness differs")
            local=put(destination/"inputs/primary"/relative(row["retainedName"]),data,PULSE);kind="primary-git-body"
        else: raise ValueError("Unsupported NativeUI custody mechanism")
        require({k:local[k] for k in ("bytes","sha256")}=={k:row[k] for k in ("bytes","sha256")}
                and local["path"] not in physical_paths,"Ambiguous or changed physical NativeUI original")
        physical_paths.add(local["path"])
        custody[old]={"originalPath":old,"bytes":row["bytes"],"sha256":row["sha256"],"originKind":kind,"local":local}
        custody_sources[old]=row
    for role,row in spec["artifacts"].items():
        for key in ("run","metadata"):
            ref=row[key+"Reference"]
            require(ref["path"] in custody,"Whole NativeUI provider originals must be retained")
            raw=stable(custody[ref["path"]]["local"]["path"],ref,PULSE,2*MIB)
            require(decode(raw)==row[key+"Body"],"Original NativeUI provider identity differs")
    for key in ("receipt","productInventory","productsArchive","compiledDescriptor","compilerProof"):
        require(binding[key]["path"] in custody,"Mandatory literal NativeUI original is absent: "+key)
    for key,role,member in (("receipt","nativeUIEvidence","native-ui/evidence/receipt.json"),
                            ("productsArchive","nativeUIProducts","native-ui-products.tar")):
        selected=custody_sources[binding[key]["path"]]
        require(selected["mechanism"] == "artifact-member" and selected["role"] == role
                and selected["member"] == member,
                "NativeUI receipt/product archive must be the exact original member of its distinct artifact")
    inv=binding["productInventory"]; archive=binding["productsArchive"]
    inventory=decode(stable(custody[inv["path"]]["local"]["path"],inv,PULSE,32*MIB))
    tar=Path(custody[archive["path"]]["local"]["path"])
    stable(tar,archive,PULSE,2*GIB,keep=False)
    products=tar_products(tar,spec["productTar"],destination/"products",inventory,owner)
    binding["custody"]["entries"]=custody
    binding["productsRoot"]=str(products)
    bound=write(destination/"inputs/current-native-ui.bound.json",binding)
    proof=write(destination/"evidence/materialization.json",{
        "schema":"pinkha-current-native-ui-original-materialization-v1",
        "status":"WHOLE_NATIVE_UI_ORIGINALS_MATERIALIZED_ADMISSION_PENDING",
        "boundInput":bound,"controlSource":binding["controlSource"],"compilerSource":binding["compilerSource"],
        "artifactOrigins":origins,"archives":catalog,"custodyCount":len(custody),
        "productsRoot":str(products),"productPrefix":binding["productPrefix"],
        "originalJSONRewritten":False,"syntheticAppUIInventory":False,"nativeUIAcceptanceClaimed":False,
        "compilerInvocations":0,"packageResolution":0,"testsExecuted":0})
    return binding,proof
