"""Whole original App/UI and companion artifacts for a hosted MiniApps journey.

All reviewed members of the two genuine App artifacts and separate Hanlin
envelope are retained. Original absolute paths remain unchanged provenance
keys. The original ditto extractor is one bounded owned child; there is no
compilation, package resolution, generator, callback or native-store writer.
"""
from __future__ import annotations
import copy
from datetime import datetime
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
from hosted_context import require, relative, stable, sha, git_blob, decode, put, write as context_write, safe_environment
MIB = 1024 ** 2
GIB = 1024 ** 3
ROLE_CAPS = {"appEvidence": 512 * MIB, "appProducts": 2 * GIB + 32 * MIB, "companionEvidence": 2 * GIB + 32 * MIB, "previousWindow": 2 * MIB}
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

FILE_CAPABILITY_MODE = "scoped-connector-artifact-file-v1"
FILE_CAPABILITY_SECRET = "PINKHA_MINIAPPS_COMPANION_FILE_SECRET"
FILE_CAPABILITY_HOST = "sdmntprnortheu.oaiusercontent.com"
FILE_CAPABILITY_KEYS = {"mode", "credentialAuthority", "credentialSourceReference",
    "credentialEnvironmentSlot", "workflowBinding", "credentialDeploymentAuthorized",
    "sameRepositoryTokenFallbackAllowed", "capability"}


def capability_time(value):
    require(isinstance(value, str) and len(value) <= 64, "Bounded literal capability expiry required")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    require(parsed.tzinfo is not None and parsed.utcoffset().total_seconds() == 0,
            "Actual UTC capability expiry required")
    return parsed.timestamp()


def capability_public(transport, minimum_remaining):
    """Validate public qualification, never infer origin authority from a URL."""
    require(set(transport) == FILE_CAPABILITY_KEYS and transport["mode"] == FILE_CAPABILITY_MODE
            and transport["credentialAuthority"] == "ROOT_QUALIFIED_ONE_ARTIFACT_FILE_CAPABILITY"
            and transport["credentialEnvironmentSlot"] == FILE_CAPABILITY_SECRET
            and transport["credentialDeploymentAuthorized"] is True
            and transport["sameRepositoryTokenFallbackAllowed"] is False,
            "One explicitly qualified dedicated file capability is required")
    require(transport["workflowBinding"] == {
        "repository": "davidpovarsky/anytype-swift",
        "workflowPath": ".github/workflows/pinkha-current-miniapps.yml",
        "environmentSlot": FILE_CAPABILITY_SECRET, "secretName": FILE_CAPABILITY_SECRET,
        "publicWorkflowInputAllowed": False}, "Exact private step-secret binding required")
    value = transport["capability"]
    require(isinstance(value, dict) and set(value) == {"schema", "provider", "host", "fileId",
        "fileName", "mimeType", "urlSHA256", "pathSHA256", "expiresAt", "capturedUnix", "artifact"}
        and value["schema"] == "pinkha-single-artifact-file-capability-v1"
        and value["provider"] == "GITHUB_CONNECTOR_ARTIFACT_FILE_REFERENCE"
        and value["host"] == FILE_CAPABILITY_HOST,
        "Only the observed connector single-file capability interface is supported")
    require(isinstance(value["fileId"], str) and re.fullmatch(r"[A-Za-z0-9_-]{1,200}", value["fileId"])
            and isinstance(value["fileName"], str) and re.fullmatch(r"[A-Za-z0-9_.-]{1,240}\.zip", value["fileName"])
            and value["mimeType"] in ("application/zip", "application/octet-stream")
            and all(re.fullmatch(r"[0-9a-f]{64}", value[key] or "") for key in ("urlSHA256", "pathSHA256")),
            "Actual single-file name, identity and capability fingerprints are required")
    artifact = value["artifact"]
    require(isinstance(artifact, dict) and set(artifact) == {"repository", "artifactId", "runID", "attempt",
        "sourceCommit", "bytes", "sha256"} and artifact["repository"] == "davidpovarsky/hanlin-ai"
        and type(artifact["artifactId"]) is int and artifact["artifactId"] > 0
        and isinstance(artifact["runID"], str) and re.fullmatch(r"[1-9][0-9]*", artifact["runID"])
        and type(artifact["attempt"]) is int and artifact["attempt"] > 0
        and re.fullmatch(r"[0-9a-f]{40}", artifact["sourceCommit"] or "")
        and type(artifact["bytes"]) is int and 0 < artifact["bytes"] <= ROLE_CAPS["companionEvidence"]
        and re.fullmatch(r"[0-9a-f]{64}", artifact["sha256"] or ""),
        "The capability must bind exactly one original companion artifact")
    source = transport["credentialSourceReference"]
    require(isinstance(source, dict) and set(source) == {"schema", "tool", "repository", "artifact_id",
        "file_uri", "originalResponse", "capturedUnix"}
        and source["schema"] == "pinkha-authenticated-artifact-file-reference-v1"
        and source["tool"] == "github.download_workflow_artifact"
        and source["repository"] == artifact["repository"] and source["artifact_id"] == artifact["artifactId"]
        and source["file_uri"] == {"file_id": value["fileId"], "file_name": value["fileName"],
            "mime_type": value["mimeType"], "download_url_sha256": value["urlSHA256"]}
        and set(source["originalResponse"]) == {"bytes", "sha256"}
        and type(source["originalResponse"]["bytes"]) is int and 0 < source["originalResponse"]["bytes"] <= 65536
        and re.fullmatch(r"[0-9a-f]{64}", source["originalResponse"]["sha256"] or ""),
        "Sanitized authenticated tool reference and private original-response fingerprint required")
    now = time.time()
    expiry = capability_time(value["expiresAt"])
    captured = value["capturedUnix"]
    require(type(captured) in (int, float) and source["capturedUnix"] == captured
            and 0 < captured <= now and 0 < expiry - captured <= 86400
            and 0 <= minimum_remaining <= 2100 and expiry - now >= minimum_remaining,
            "Actual capability expiry cannot cover the bound input window")
    return {"mode": FILE_CAPABILITY_MODE, "fileId": value["fileId"], "fileName": value["fileName"],
        "host": value["host"], "urlSHA256": value["urlSHA256"], "pathSHA256": value["pathSHA256"],
        "expiresAt": value["expiresAt"], "expiresUnix": expiry, "capturedUnix": captured,
        "artifact": artifact, "credentialRetained": False, "originAcceptanceConferred": False}


def capability_secret(transport, minimum_remaining):
    """Return the private URL only to the downloader; errors never carry it."""
    try:
        public = capability_public(transport, minimum_remaining)
        secret = os.environ.get(FILE_CAPABILITY_SECRET)
        require(isinstance(secret, str) and 0 < len(secret) <= 16384
                and not any(character.isspace() or ord(character) < 32 for character in secret)
                and sha(secret.encode("utf-8")) == public["urlSHA256"],
                "Missing or mismatched private file capability")
        parsed = urllib.parse.urlsplit(secret)
        require(parsed.scheme == "https" and parsed.netloc == FILE_CAPABILITY_HOST
                and parsed.hostname == FILE_CAPABILITY_HOST and parsed.port is None
                and not parsed.username and not parsed.password and not parsed.fragment
                and parsed.path.startswith("/") and not parsed.path.startswith("//")
                and sha(parsed.path.encode("utf-8")) == public["pathSHA256"],
                "Unexpected capability origin or object path")
        decoded = urllib.parse.unquote(parsed.path)
        require(not any(character.isspace() or ord(character) < 32 for character in decoded)
                and "\\" not in decoded and all(part not in (".", "..") for part in decoded.split("/")),
                "Noncanonical capability object path")
        pairs = urllib.parse.parse_qsl(parsed.query, keep_blank_values=True, strict_parsing=True)
        query = dict(pairs)
        allowed = {"se", "sp", "sv", "sr", "scid", "skoid", "sktid", "skt", "ske", "sks", "skv", "sig", "st", "spr"}
        require(0 < len(query) == len(pairs) <= len(allowed) and set(query) <= allowed
                and {"se", "sp", "sv", "sr", "sig"} <= set(query)
                and query["sp"] == "r" and query["sr"] == "b"
                and query["se"] == transport["capability"]["expiresAt"]
                and capability_time(query["se"]) == public["expiresUnix"]
                and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", query["sv"])
                and 16 <= len(query["sig"]) <= 4096 and not any(c.isspace() for c in query["sig"])
                and all(0 < len(value) <= 4096 for value in query.values())
                and ("spr" not in query or query["spr"] == "https")
                and ("st" not in query or capability_time(query["st"]) <= time.time()),
                "Capability must be one read-only expiring blob with exact signed expiry")
        return secret, public
    except BaseException as error:
        raise ValueError("Private single-artifact capability admission refused (" + type(error).__name__ + ")") from None


def transport_admission(request, require_secret=False):
    transport = request["companionTransport"]
    mode = transport.get("mode", "actions-token-v1")
    if mode == "actions-token-v1":
        require(transport["credentialAuthority"] == "ROOT_QUALIFIED_EXISTING_HANLIN_READ_ROUTE"
                and isinstance(transport["credentialSourceReference"], dict)
                and (not require_secret or bool(os.environ.get("PINKHA_COMPANION_ACTIONS_READ_TOKEN"))),
                "Separate existing Hanlin artifact-read authority is unbound; no same-repository token fallback")
        return {"mode": mode, "existingOriginalActionsRoute": True}
    require(mode == FILE_CAPABILITY_MODE, "Unknown companion byte-transport authority")
    minimum = request["resources"]["inputSeconds"] + request["resources"]["controllerReserveSeconds"]
    require(minimum == 2100, "Original input and controller-reserve timing must stay exact")
    public = capability_public(transport, minimum)
    row = request["inputs"]["artifacts"]["companionEvidence"]
    source = request["productContract"]["companion"]["source"]["commit"]
    origin = origin_checked(row, source, "companionEvidence")
    expected = {"repository": origin["repository"], "artifactId": int(origin["artifactID"]),
        "runID": str(origin["runID"]), "attempt": origin["attempt"], "sourceCommit": source,
        "bytes": row["download"]["bytes"], "sha256": row["download"]["sha256"]}
    require(public["artifact"] == expected and row["download"]["url"] ==
        "https://api.github.com/repos/davidpovarsky/hanlin-ai/actions/artifacts/" + str(expected["artifactId"]) + "/zip",
        "Original origin metadata and byte-capability scope differ")
    if require_secret:
        capability_secret(transport, minimum)
    return public


def download_capability_artifact(row, origin):
    """One bounded direct GET; preserve all original archive/source admission."""
    secret = None
    try:
        require(set(origin) == FILE_CAPABILITY_KEYS | {"repository", "artifactId", "artifactBytes", "artifactSHA256"},
                "Closed one-file transport binding required")
        transport = {key: origin[key] for key in FILE_CAPABILITY_KEYS}
        seconds = min(900, remaining("artifact-capability-admission:companionEvidence"))
        secret, public = capability_secret(transport, seconds)
        require(public["artifact"]["repository"] == origin["repository"] == "davidpovarsky/hanlin-ai"
                and public["artifact"]["artifactId"] == origin["artifactId"]
                and public["artifact"]["bytes"] == origin["artifactBytes"] == row["bytes"]
                and public["artifact"]["sha256"] == origin["artifactSHA256"] == row["sha256"],
                "The single-file capability does not name this original archive")
        os.environ.pop(FILE_CAPABILITY_SECRET, None)
        target = EVIDENCE / "input-artifacts" / "companionEvidence.download"
        target.parent.mkdir(parents=True, exist_ok=True)
        physical(target)
        deadline = min(time.monotonic() + seconds, DEADLINE)
        count, digest = 0, hashlib.sha256()
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, request, response, code, message, headers, newurl):
                raise ValueError("A single-file capability cannot redirect")
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
        request = urllib.request.Request(secret, method="GET", headers={
            "User-Agent": "Pinkha-Hosted-Original-MiniApps", "Accept": "application/octet-stream"})
        with opener.open(request, timeout=min(30, remaining("artifact-capability-open:companionEvidence", limit=deadline))) as response:
            require(response.status == 200 and response.geturl() == secret
                    and response.headers.get("Content-Encoding", "identity") == "identity",
                    "Unexpected single-file capability response")
            length = response.headers.get("Content-Length")
            require(length is None or (length.isdecimal() and int(length) == row["bytes"]),
                    "Capability response length differs from original archive")
            fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            with os.fdopen(fd, "wb") as stream:
                while True:
                    PULSE("artifact-capability-chunk:companionEvidence")
                    require(time.monotonic() < deadline and time.time() < public["expiresUnix"],
                            "Single-file capability download deadline")
                    require(shutil.disk_usage(ROOT).free >= FLOOR, "Artifact download emergency floor")
                    block = response.read(MIB)
                    if not block:
                        break
                    count += len(block)
                    require(count <= row["bytes"], "Artifact exceeds frozen length")
                    digest.update(block)
                    require(stream.write(block) == len(block), "Complete artifact original write required")
                stream.flush()
                os.fsync(stream.fileno())
        require(count == row["bytes"] and digest.hexdigest() == row["sha256"], "Downloaded artifact identity differs")
        write(EVIDENCE / "companionEvidence-download.json", dict(row, localPath=str(target),
            origin=origin, byteTransport=public, wholeBytesVerified=True, credentialRetained=False,
            capabilityEnvironmentRemoved=True, networkAuthorizationHeaderUsed=False,
            originalOriginAndProductAdmissionStillRequired=True))
        return target
    except BaseException as error:
        status = getattr(error, "code", None)
        suffix = " HTTP=" + str(status) if type(status) is int and 100 <= status <= 599 else ""
        raise ValueError("Single-artifact capability transfer failed (" + type(error).__name__ + suffix + "); no retry") from None
    finally:
        os.environ.pop(FILE_CAPABILITY_SECRET, None)
        secret = None



def download_artifact(role, row, origin):
    require(set(row) == {"url", "bytes", "sha256"}, "Closed artifact binding required")
    require(role in ROLE_CAPS and type(row["bytes"]) is int and 0 < row["bytes"] <= ROLE_CAPS[role], "Explicit whole artifact role length bound")
    require(re.fullmatch(r"[0-9a-f]{64}", row["sha256"]) is not None, "Artifact digest required")
    require(role in ("appEvidence", "appProducts", "companionEvidence", "previousWindow"),
            "Fixed actual current product or preceding job artifact role required")
    repository = "davidpovarsky/hanlin-ai" if role == "companionEvidence" else "davidpovarsky/anytype-swift"
    require(isinstance(origin, dict) and origin.get("repository") == repository
            and type(origin.get("artifactId")) is int and origin["artifactId"] > 0
            and row["bytes"] == origin["artifactBytes"] and row["sha256"] == origin["artifactSHA256"],
            "Whole actual original artifact metadata must bind the request")
    expected_url = ("https://api.github.com/repos/" + repository + "/actions/artifacts/"
                    + str(origin["artifactId"]) + "/zip")
    require(row["url"] == expected_url, "Only the exact repository-specific original artifact is permitted")
    if role == "companionEvidence" and origin.get("mode") == FILE_CAPABILITY_MODE:
        return download_capability_artifact(row, origin)
    if role == "companionEvidence":
        require(origin.get("credentialAuthority") == "ROOT_QUALIFIED_EXISTING_HANLIN_READ_ROUTE"
                and isinstance(origin.get("credentialSourceReference"), dict),
                "Companion transport is inactive until an existing read authority is explicitly qualified")
        token = os.environ.get("PINKHA_COMPANION_ACTIONS_READ_TOKEN")
    else:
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
        "User-Agent": "Pinkha-Hosted-Original-MiniApps",
        "Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28"})
    opener = urllib.request.build_opener(ArtifactRedirect())
    with opener.open(request, timeout=min(30, remaining("artifact-open:" + role, limit=deadline))) as response:
        require(response.status == 200 and (response.geturl() == expected_url or safe_redirect(response.geturl())),
                "Unexpected final original artifact response")
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "wb") as stream:
            while True:
                PULSE("artifact-download-chunk:" + role)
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

def origin_checked(record, repository_source, role):
    original = record["origin"]
    run = record["runBody"]
    artifact = record["metadataBody"]
    repository = "davidpovarsky/hanlin-ai" if role == "companionEvidence" else "davidpovarsky/anytype-swift"
    require(original["repository"] == repository
            and str(run["id"]) == str(original["runID"])
            and run["head_sha"] == repository_source
            and run["status"] == "completed" and (role == "companionEvidence" or run["conclusion"] == "success")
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

def companion_products(archive, specification, destination, manifest, owner, calls):
    """Preflight the whole actual original ditto ZIP, then use its original extractor."""
    require(specification["rootName"] == manifest["app_relative_path"] == "HanlinMiniApps.app",
            "One exact original companion app root is required")
    expected = {row["path"]: row for row in specification["members"]}
    require(len(expected) == len(specification["members"]) and 0 < len(expected) <= 100000,
            "Complete bounded companion ZIP membership is required")
    folded, paths, symlinks, total = set(), set(), set(), 0
    for name, row in expected.items():
        literal = relative(name.rstrip("/"))
        require(literal not in paths and literal.casefold() not in folded, "Companion ZIP alias refused")
        paths.add(literal); folded.add(literal.casefold())
        mode = row["mode"]
        require(type(mode) is int and not mode & 0o7000
                and stat.S_IFMT(mode) in (stat.S_IFREG, stat.S_IFDIR, stat.S_IFLNK),
                "Exact ordinary file/directory/link metadata required")
        if stat.S_ISLNK(mode):
            symlinks.add(literal)
        total += row["bytes"]
    require(total <= 4*GIB, "Complete companion expanded-byte cap exceeded")
    for name in paths:
        require(not any(str(p) in symlinks for p in PurePosixPath(name).parents),
                "Archive cannot write through a preceding or following symbolic link")
    known = manifest["app_files"]
    require(0 < len(known) <= 100000, "Whole original exporter inventory is required")
    found = set()
    with zipfile.ZipFile(archive) as bundle:
        infos = bundle.infolist()
        require(len(infos) == len(expected), "Complete companion ZIP count differs")
        seen = set()
        for item in infos:
            remaining("companion-zip-header")
            require(item.filename in expected and item.filename not in seen and not item.flag_bits & 1,
                    "Unknown, repeated or encrypted companion member")
            seen.add(item.filename)
            row = expected[item.filename]
            mode = item.external_attr >> 16
            require(mode == row["mode"] and item.file_size == row["bytes"] and item.CRC == row["CRC"],
                    "Whole companion header/CRC/mode differs")
            name = item.filename.rstrip("/")
            metadata_only = name == "__MACOSX" or name.startswith("__MACOSX/")
            if name == "HanlinMiniApps.app":
                require(item.is_dir() and stat.S_IMODE(mode) == specification["rootMode"],
                        "Whole original app root mode differs")
                matched = {"kind":"directory", "mode":stat.S_IMODE(mode)}
            elif name.startswith("HanlinMiniApps.app/"):
                key = name[len("HanlinMiniApps.app/"):]
                require(key in known and key not in found, "ZIP differs from full original built app")
                found.add(key); matched = known[key]
            else:
                require(metadata_only, "Unrelated companion output member refused")
                matched = None
            h, count, small = hashlib.sha256(), 0, bytearray()
            with bundle.open(item) as stream:
                while True:
                    remaining("companion-zip-whole-member")
                    block = stream.read(MIB)
                    if not block:
                        break
                    count += len(block)
                    require(count <= row["bytes"], "Companion member expanded beyond exact whole bound")
                    h.update(block)
                    if stat.S_ISLNK(mode):
                        require(count <= 4096, "Bounded original relative link required")
                        small.extend(block)
            require(count == row["bytes"] and h.hexdigest() == row["sha256"],
                    "Whole actual companion member differs")
            if matched is not None:
                if stat.S_ISDIR(mode):
                    require(item.is_dir() and count == 0 and matched == {"kind":"directory","mode":stat.S_IMODE(mode)},
                            "Whole original directory differs")
                elif stat.S_ISREG(mode):
                    require(matched == {"kind":"file","bytes":count,"sha256":h.hexdigest(),"mode":stat.S_IMODE(mode)},
                            "Whole original regular companion file differs")
                else:
                    target = small.decode("utf-8")
                    require(matched == {"kind":"symlink","target":target} and target and not target.startswith("/")
                            and "\0" not in target and "\\" not in target, "Whole original internal link differs")
                    lexical = os.path.normpath(str(PurePosixPath(name).parent / target))
                    require(lexical == "HanlinMiniApps.app" or lexical.startswith("HanlinMiniApps.app/"),
                            "Companion link escapes the original app")
            else:
                require(not stat.S_ISLNK(mode) and (item.is_dir() or PurePosixPath(name).name.startswith("._")),
                        "Only literal original ditto metadata members may accompany the app")
    require(found == set(known), "Companion archive omits built app inventory members")
    require(not os.path.lexists(destination) and destination.parent.is_dir(), "Fresh owned ditto destination required")
    # Exact original download_producer.py extraction argv; it is now owned and
    # bounded, after full ZIP preflight and after transport tokens are removed.
    calls.run(["ditto", "-x", "-k", str(archive), str(destination)], "companion-extract", 180)
    app = physical(destination / "HanlinMiniApps.app", True)
    require(set(p.name for p in destination.iterdir()) == {"HanlinMiniApps.app"}, "Unexpected extracted companion root")
    actual = owner.inventory(app)
    projected = {name:{k:v for k,v in row.items() if not (row["kind"] == "symlink" and k == "mode")}
                 for name,row in actual.items()}
    require(projected == known and stat.S_IMODE(app.stat().st_mode) == specification["rootMode"],
            "Original ditto materialization changed built app bytes or metadata")
    return app


def materialize(request, controls, fixture, root, owner, command_factory):
    spec = request["inputs"]
    require(set(spec["artifacts"]) == {"appEvidence", "appProducts", "companionEvidence"},
            "Exactly two actual App artifacts and the separate original companion envelope required")
    source_mode = request["productContract"]["app"].get("sourceMode", "packages-v1")
    require(source_mode in ("packages-v1", "application-v1"), "Explicit original product source mode required")
    archive_files, copies, catalog, providers = {}, {}, {}, {}
    identities = [(str(spec["artifacts"][name]["origin"]["runID"]), spec["artifacts"][name]["origin"]["attempt"])
                  for name in ("appEvidence", "appProducts")]
    require(len(set(identities)) == 1, "The two original App artifacts must be from one actual run/attempt")
    for role in ("appEvidence", "appProducts", "companionEvidence"):
        row = spec["artifacts"][role]
        source = (request["productContract"]["companion"]["source"]["commit"] if role == "companionEvidence"
                  else request["appSource"]["commit"])
        origin = origin_checked(row, source, role)
        if source_mode == "application-v1":
            prefix = "pinkha-application-evidence-" if role == "appEvidence" else "pinkha-application-products-"
        else:
            prefix = "pinkha-current-native-evidence-" if role == "appEvidence" else "pinkha-current-native-products-"
        expected_name = prefix + str(origin["runID"]) + "-" + str(origin["attempt"])
        if role == "companionEvidence":
            expected_name = "app-split-" + str(origin["runID"])
        require(row["name"] == expected_name, "Exact source-declared original artifact name differs")
        binding = {"repository": origin["repository"], "artifactId": int(origin["artifactID"]),
                   "artifactBytes": row["download"]["bytes"], "artifactSHA256": row["download"]["sha256"]}
        if role == "companionEvidence":
            binding.update(request["companionTransport"])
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
            and contract["schema"] in ("pinkha-current-mounted-product-input-v1", "pinkha-current-files-isolation-product-input-v1"),
            "Only a reviewed whole original MiniApps product contract may be materially bound")
    contract["custody"]["entries"] = custody
    control_rows = [(contract["controls"], key) for key in ("runner", "admission", "owner", "runtime")]
    control_rows += [(contract["controls"]["helpers"], key) for key in contract["controls"]["helpers"]]
    control_rows += [(contract["controls"]["sourceAdmissions"], key)
                     for key in contract["controls"].get("sourceAdmissions", {})]
    for table, key in control_rows:
        row = table[key]
        require(row["path"] is None, "Only an unbound control physical path may be bound")
        location = relative(row["repositoryPath"])
        require(location in request["controlFiles"] and all(row[k] == request["controlFiles"][location][k]
                for k in ("bytes", "sha256", "gitBlob")), "Control is outside the full reviewed closure")
        path = controls / location
        stable(path, row, PULSE, 2 * MIB)
        table[key] = dict(row, path=str(path))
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
    cfg = contract["companion"]
    companion_ref, manifest_ref = cfg["archive"], cfg["manifest"]
    require(companion_ref["path"] in custody and manifest_ref["path"] in custody and cfg["appRoot"] is None,
            "Whole literal companion original custody and fresh app destination required")
    manifest = decode(stable(custody[manifest_ref["path"]]["local"]["path"], manifest_ref, PULSE, 32*MIB))
    companion_zip = Path(custody[companion_ref["path"]]["local"]["path"])
    stable(companion_zip, companion_ref, PULSE, ROLE_CAPS["companionEvidence"], keep=False)
    removed = safe_environment()
    calls = command_factory(owner)
    app = companion_products(companion_zip, spec["companionZip"], root/"inputs/companion", manifest, owner, calls)
    stable(companion_zip, companion_ref, PULSE, ROLE_CAPS["companionEvidence"], keep=False)
    cfg["appRoot"] = str(app)
    contract_ref = write(root / "inputs/product-contract.bound.json", contract)
    proof = write(EVIDENCE / "current-product-materialization.json", {
        "schema": "pinkha-hosted-miniapps-original-materialization-v1",
        "status": "WHOLE_ORIGINALS_MATERIALIZED_ADMISSION_PENDING",
        "actualAppSource": request["appSource"], "actualCompanionSource":cfg["source"], "artifactOrigins": providers,
        "credentialEnvironmentRemovedBeforeAnyChild":removed, "sameRunAcrossRepositoriesClaimed":False,
        "archives": catalog, "custodyCount": len(custody), "boundContract": contract_ref,
        "originalJSONChanged": False, "productModeOrBytesChanged": False,
        "compilerInvocations": 0, "packageResolution": 0, "nativeGeneration": 0})
    return contract_ref, proof, calls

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
