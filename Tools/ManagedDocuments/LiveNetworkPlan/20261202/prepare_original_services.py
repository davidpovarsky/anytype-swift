#!/usr/bin/env python3
"""Acquire/build original PRO-02 services. Does not start a service or generate keys."""
import argparse, datetime, hashlib, json, os, pathlib, shutil, stat, subprocess, sys, tarfile, time, urllib.request, urllib.parse

NATIVE = "2d52239d1e6fce1a76c3eaee5cfd4ec283f8bffb"
NODE = "c5611f06d1df51473a1bf578c286485a09c0065b"
COORD = "7948962800b7662dcf4ba0e224bf38fcc5e83877"
CONS = "9f3486a3e2ba0a50855db4b50c5ef71a3f362ba5"
GO = pathlib.Path("/home/ubuntu/go/pkg/mod/golang.org/toolchain@v0.0.1-go1.27.4.linux-amd64/bin/go")
GO_SHA = "de0ae3e082ce7599eae4fb69fa2ef1e43b8f31ffd3fce62cdf81930aa9005050"
NATIVE_REPO = pathlib.Path("/mnt/development/projects/pro02-managed-native-policy-20261202")
NODE_REPO = pathlib.Path("/mnt/development/projects/pro02-managed-network-node-20261202")
ROOT = pathlib.Path("/mnt/development/projects/pro02-managed-network-services-20261202")
SOURCE = ROOT / "sources"
EVIDENCE = ROOT / "evidence"
WORK = ROOT / "live-original.go.work"
MODULES = ["native/sync", "native/heart", "native/any", "native/any/.runtime-artifacts/sdk-source", "node", "coordinator", "consensus"]
ROLES = [
    ("node", "node", "./cmd"),
    ("coordinator", "coordinator", "./cmd/coordinator"),
    ("confapply", "coordinator", "./cmd/confapply"),
    ("consensus", "consensus", "./cmd"),
]
RELEASES = [
    ("mongo", "https://fastdl.mongodb.org/linux/mongodb-linux-x86_64-ubuntu2404-8.0.38.tgz", 105803359, "2885d4382bd47b96bfaf3edc7dec0ef44463e3e2a79479f584d20deb6182cda9", "mongod"),
    ("mongosh", "https://github.com/mongodb-js/mongosh/releases/download/v2.14.3/mongosh-2.14.3-linux-x64-openssl3.tgz", 91449030, "def63b72a7f3af042f0fb9f4cfa28669efc933ea5d718fd8210d7eba519706c0", "mongosh"),
    ("anyconf", "https://github.com/anyproto/any-sync-tools/releases/download/v0.6.1/any-sync-tools-0.6.1.linux-amd64.tgz", 46029768, "25aee60898fda1a162d2406eec63ccaa96be6b3a89f1863f7ef08ebc7e58782c", "anyconf"),
]

def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def resources():
    disk = shutil.disk_usage(ROOT)
    mem = {}
    for line in pathlib.Path("/proc/meminfo").read_text().splitlines():
        key, value = line.split(":", 1)
        if key in {"MemAvailable", "MemTotal", "SwapTotal", "SwapFree"}:
            mem[key] = value.strip()
    return {"utc": utc(), "diskFreeBytes": disk.free, "memory": mem}

def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def write_json(path, value):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    tmp = path.with_name(path.name + ".tmp-" + str(os.getpid()))
    with open(tmp, "x", encoding="utf-8") as f:
        json.dump(value, f, ensure_ascii=False, indent=2)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)

def phase(name, **fields):
    write_json(EVIDENCE / "progress.json", {"utc": utc(), "pid": os.getpid(), "phase": name, "resources": resources(), **fields})

def run(name, args, cwd=ROOT, env=None, timeout=600, check=True):
    assert pathlib.Path(args[0]).name in {"git", "go", "ldd"}, args[0]
    path = EVIDENCE / (name + ".log")
    if path.exists():
        raise RuntimeError("Refuse to overwrite prior command log: " + str(path))
    started = utc()
    before_resources = resources()
    phase(name, command=args, cwd=str(cwd))
    with open(path, "xb") as log:
        p = subprocess.run(args, cwd=str(cwd), env=env, stdout=log, stderr=subprocess.STDOUT, timeout=timeout)
    receipt = {"name": name, "command": args, "cwd": str(cwd), "startedUTC": started, "finishedUTC": utc(),
               "exitCode": p.returncode, "log": str(path), "logSHA256": sha(path), "logBytes": path.stat().st_size,
               "resourcesBefore": before_resources, "resourcesAfter": resources()}
    write_json(EVIDENCE / (name + ".json"), receipt)
    if check and p.returncode:
        raise RuntimeError("Original command failed; retained " + str(path) + " exit " + str(p.returncode))
    return receipt

def git(path, *args):
    p = subprocess.run(["git", "-C", str(path), *args], capture_output=True, text=True, timeout=60)
    if p.returncode:
        raise RuntimeError(p.stderr[:2000])
    return p.stdout

def verify_pinned_inputs(path):
    listing = subprocess.check_output(["git", "-C", str(path), "ls-tree", "-r", "-z", "HEAD"])
    count = 0
    total = 0
    material = hashlib.sha256()
    for entry in listing.split(b"\0"):
        if not entry:
            continue
        meta, raw_name = entry.split(b"\t", 1)
        mode, kind, blob = meta.split(b" ")
        name = os.fsdecode(raw_name)
        # Native documentary Tools are not compiler input; all three original module trees are.
        if path.name == "native" and name.split("/", 1)[0] not in {"sync", "heart", "any"}:
            continue
        candidate = path / name
        if mode == b"120000":
            if not candidate.is_symlink():
                raise RuntimeError("Missing original symlink: " + str(candidate))
            body = os.fsencode(os.readlink(candidate))
        elif mode in {b"100644", b"100755"} and kind == b"blob":
            if not candidate.is_file() or candidate.is_symlink():
                raise RuntimeError("Missing original pinned input: " + str(candidate))
            if bool(candidate.stat().st_mode & 0o111) != (mode == b"100755"):
                raise RuntimeError("Original input executable mode mismatch: " + str(candidate))
            body = candidate.read_bytes()
        else:
            raise RuntimeError("Original tree has an unhandled input mode: " + str(candidate))
        actual = hashlib.sha1(b"blob " + str(len(body)).encode() + b"\0" + body).hexdigest()
        if actual != blob.decode():
            raise RuntimeError("Original pinned input differs: " + str(candidate))
        material.update(meta + b"\t" + raw_name + b"\0")
        count += 1
        total += len(body)
    return {"files": count, "bytes": total, "gitBodyAndModeVerified": True, "membershipSHA256": material.hexdigest()}

def source_state():
    out = {}
    for name in ["native", "node", "coordinator", "consensus"]:
        p = SOURCE / name
        out[name] = {"head": git(p, "rev-parse", "HEAD").strip(), "tree": git(p, "rev-parse", "HEAD^{tree}").strip(),
                     "trackedStatus": git(p, "status", "--porcelain=v1", "-uno")}
        if out[name]["trackedStatus"]:
            raise RuntimeError("Original source changed: " + name)
        expected = {"native": NATIVE, "node": NODE, "coordinator": COORD, "consensus": CONS}[name]
        if out[name]["head"] != expected:
            raise RuntimeError("Original source pin changed: " + name)
        out[name]["pinnedInputs"] = verify_pinned_inputs(p)
    locks = {}
    for module in MODULES:
        for name in ["go.mod", "go.sum"]:
            p = SOURCE / module / name
            if not p.is_file():
                raise RuntimeError("Required original module lock missing: " + str(p))
            locks[module + "/" + name] = {"sha256": sha(p), "bytes": p.stat().st_size}
    for name in ["go.work", "go.work.sum"]:
        p = SOURCE / "native" / name
        if not p.is_file():
            raise RuntimeError("Required original workspace lock missing: " + str(p))
        locks["native/" + name] = {"sha256": sha(p), "bytes": p.stat().st_size}
    if len(locks) != 16:
        raise RuntimeError("Expected all 14 original module locks plus native workspace pair")
    return {"repositories": out, "originalLocks": locks}

def ensure_unchanged(before):
    after = source_state()
    if before != after:
        write_json(EVIDENCE / "source-change-refused.json", {"before": before, "after": after})
        raise RuntimeError("Original source/lock drift; no automatic repair")
    return after

def go_env(proxy):
    env = os.environ.copy()
    env.update({"GOTOOLCHAIN": "local", "GOPATH": "/home/ubuntu/go", "GOMODCACHE": "/home/ubuntu/go/pkg/mod",
                "GOCACHE": "/home/ubuntu/.cache/go-build", "GOMAXPROCS": "2", "CGO_ENABLED": "1",
                "GOOS": "linux", "GOARCH": "amd64", "GOWORK": str(WORK), "GOFLAGS": "-mod=readonly",
                "GOPROXY": proxy, "GOSUMDB": "sum.golang.org"})
    return env

def acquire(role, url, size, expected, binary):
    dest = ROOT / "downloads" / (role + ".tgz")
    dest.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if dest.exists():
        if dest.stat().st_size != size or sha(dest) != expected:
            raise RuntimeError("Existing archive mismatch: " + str(dest))
    else:
        part = dest.with_suffix(".tgz.part")
        if part.exists():
            raise RuntimeError("Prior partial download retained: " + str(part))
        phase("download-" + role, url=url, expectedBytes=size)
        request = urllib.request.Request(url, headers={"User-Agent": "PRO02-original-service-preparation/1"})
        started = time.monotonic()
        with urllib.request.urlopen(request, timeout=60) as response, open(part, "xb") as f:
            final_host = urllib.parse.urlsplit(response.geturl()).hostname
            if final_host not in {"fastdl.mongodb.org", "github.com", "release-assets.githubusercontent.com", "objects.githubusercontent.com"}:
                raise RuntimeError("Unexpected official archive redirect host: " + str(final_host))
            count = 0
            digest = hashlib.sha256()
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                f.write(chunk); digest.update(chunk); count += len(chunk)
                if count > size or time.monotonic() - started > 900:
                    raise RuntimeError("Download bound exceeded")
            f.flush(); os.fsync(f.fileno())
        if count != size or digest.hexdigest() != expected:
            raise RuntimeError("Official archive body did not match pinned metadata: " + role)
        os.replace(part, dest)
    extract = ROOT / "upstream-artifacts" / role
    marker = EVIDENCE / ("archive-" + role + ".json")
    if marker.exists():
        old = json.loads(marker.read_text())
        if sha(old["binary"]) != old["binarySHA256"]:
            raise RuntimeError("Retained extracted binary changed")
        return old
    if extract.exists():
        raise RuntimeError("Unreceipted extraction retained: " + str(extract))
    extract.mkdir(mode=0o700, parents=True)
    phase("extract-" + role)
    with tarfile.open(dest, "r:gz") as tar:
        members = tar.getmembers()
        if len(members) > 20000 or sum(m.size for m in members) > 2 * 1024 ** 3:
            raise RuntimeError("Archive expansion bound")
        names = set()
        for m in members:
            rel = pathlib.PurePosixPath(m.name)
            if not rel.parts and m.isdir() and m.name in {".", "./"}:
                continue  # Explicit harmless root-directory entry in the verified original anyconf archive.
            if rel.is_absolute() or ".." in rel.parts or not rel.parts:
                raise RuntimeError("Unsafe archive member: " + m.name)
            path = extract.joinpath(*rel.parts)
            if not (m.isdir() or m.isfile()):
                raise RuntimeError("Archive has a link/device requiring exact review: " + m.name)
            if m.isfile() and m.name in names:
                raise RuntimeError("Duplicate archive member")
            names.add(m.name)
            if m.isdir():
                path.mkdir(mode=0o700, parents=True, exist_ok=True)
            else:
                path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                with tar.extractfile(m) as src, open(path, "xb") as dst:
                    shutil.copyfileobj(src, dst, 1024 * 1024)
                if path.stat().st_size != m.size:
                    raise RuntimeError("Extracted size mismatch")
                path.chmod(0o700 if m.mode & 0o111 else 0o600)
    candidates = [p for p in extract.rglob(binary) if p.is_file()]
    if len(candidates) != 1:
        raise RuntimeError("Expected one original executable " + binary)
    executable = candidates[0]
    with open(executable, "rb") as f:
        header = f.read(64)
    if header[:4] != b"\x7fELF" or header[4:6] != bytes([2, 1]) or int.from_bytes(header[18:20], "little") != 62:
        raise RuntimeError("Original binary is not Linux ELF64 amd64")
    ldd = run("ldd-" + role, ["/usr/bin/ldd", str(executable)], timeout=30, check=False)
    ldd_text = pathlib.Path(ldd["log"]).read_text(errors="replace")
    if "not found" in ldd_text or (ldd["exitCode"] != 0 and "not a dynamic executable" not in ldd_text and "statically linked" not in ldd_text):
        raise RuntimeError("Actual original dynamic dependencies unresolved: " + str(executable))
    receipt = {"role": role, "url": url, "archive": str(dest), "bytes": size, "archiveSHA256": expected,
               "extraction": str(extract), "members": len(members), "expandedBytes": sum(m.size for m in members),
               "binary": str(executable), "binaryBytes": executable.stat().st_size, "binarySHA256": sha(executable),
               "ELF": "ELF64 little-endian EM_X86_64", "ldd": ldd,
               "modePolicy": "Owned dirs0700; files0600/owner-executable0700; original member mode was inspected, no global permission changes"}
    write_json(marker, receipt)
    return receipt

def prepare():
    SOURCE.mkdir(parents=True, exist_ok=True, mode=0o700)
    if (EVIDENCE / "prepare-result.json").exists():
        raise RuntimeError("Prior prepare receipt exists; inspect it rather than repeat")
    artifacts = [acquire(*item) for item in RELEASES]
    for name, parent, pin in [("native", NATIVE_REPO, NATIVE), ("node", NODE_REPO, NODE)]:
        dest = SOURCE / name
        if dest.exists():
            raise RuntimeError("Original source path already exists without final prepare receipt")
        run("source-worktree-" + name, ["git", "-C", str(parent), "worktree", "add", "--detach", str(dest), pin], timeout=180)
        if git(dest, "rev-parse", "HEAD").strip() != pin:
            raise RuntimeError("Original local source pin mismatch")
    for name, url, pin, tree in [
        ("coordinator", "https://github.com/anyproto/any-sync-coordinator.git", COORD, "ee842fc997df83cbf745c5b66c0d08f804b6c454"),
        ("consensus", "https://github.com/anyproto/any-sync-consensusnode.git", CONS, "60966450c7aad0b854d7f13b20d899c1c37a4fce"),
    ]:
        dest = SOURCE / name
        if dest.exists():
            raise RuntimeError("Source path already exists")
        dest.mkdir(mode=0o700)
        run("source-init-" + name, ["git", "init", str(dest)], timeout=30)
        run("source-remote-" + name, ["git", "-C", str(dest), "remote", "add", "origin", url], timeout=30)
        run("source-fetch-" + name, ["git", "-C", str(dest), "fetch", "--no-tags", "--depth=1", "origin", pin], timeout=300)
        run("source-checkout-" + name, ["git", "-C", str(dest), "checkout", "--detach", pin], timeout=60)
        if git(dest, "rev-parse", "HEAD").strip() != pin or git(dest, "rev-parse", "HEAD^{tree}").strip() != tree:
            raise RuntimeError("Official source tree mismatch")
    if WORK.exists():
        raise RuntimeError("Do not replace existing workspace")
    body = "go 1.27.4\n\nuse (\n" + "".join(" " + str(SOURCE / p) + "\n" for p in MODULES) + ")\n"
    WORK.write_text(body)
    baseline = source_state()
    write_json(EVIDENCE / "source-before.json", baseline)
    env = go_env("off")
    run("go-version", [str(GO), "version"], env=env, timeout=20)
    graph = run("module-graph-offline", [str(GO), "list", "-m", "-json", "all"], env=env, timeout=300, check=False)
    after = ensure_unchanged(baseline)
    receipt = {"status": "PREPARED_OFFLINE_GRAPH_PASS" if graph["exitCode"] == 0 else "PREPARED_OFFLINE_GRAPH_INCOMPLETE",
               "nativeSourceCommit": NATIVE, "nodeSourceCommit": NODE, "coordinatorCommit": COORD, "consensusCommit": CONS,
               "artifacts": artifacts, "workspace": str(WORK), "workspaceSHA256": sha(WORK), "modules": MODULES,
               "moduleGraph": graph, "sourceBefore": baseline, "sourceAfter": after,
               "daemonInvocations": 0, "keyGenerationInvocations": 0, "bootstrapInvocations": 0, "serviceBuildInvocations": 0}
    write_json(EVIDENCE / "prepare-result.json", receipt)
    return receipt

def materialize():
    prior_path = EVIDENCE / "prepare-result.json"
    prior = json.loads(prior_path.read_text())
    if (EVIDENCE / "prepare-result-r3.json").exists():
        raise RuntimeError("R3 materialization already receipted; inspect instead of repeating")
    if prior["nativeSourceCommit"] != NATIVE or sha(WORK) != prior["workspaceSHA256"]:
        raise RuntimeError("Original preparation pin/workspace changed")
    for name, state in prior["sourceAfter"]["repositories"].items():
        path = SOURCE / name
        if git(path, "rev-parse", "HEAD").strip() != state["head"] or git(path, "rev-parse", "HEAD^{tree}").strip() != state["tree"] or git(path, "status", "--porcelain=v1", "-uno"):
            raise RuntimeError("Existing source changed before sparse materialization")
    for relative, value in prior["sourceAfter"]["originalLocks"].items():
        if sha(SOURCE / relative) != value["sha256"]:
            raise RuntimeError("Existing original lock changed before sparse materialization")
    sparse = git(SOURCE / "native", "sparse-checkout", "list")
    repair = run("source-materialize-native-r3",
                 ["git", "-C", str(SOURCE / "native"), "restore", "--source=" + NATIVE,
                  "--worktree", "--ignore-skip-worktree-bits", "--", "sync", "heart", "any"],
                 timeout=180)
    baseline = source_state()
    write_json(EVIDENCE / "source-before-r3.json", baseline)
    graph = run("module-graph-offline-r3", [str(GO), "list", "-m", "-json", "all"],
                env=go_env("off"), timeout=300, check=False)
    after = ensure_unchanged(baseline)
    receipt = {"status": "PREPARED_OFFLINE_GRAPH_PASS" if graph["exitCode"] == 0 else "PREPARED_OFFLINE_GRAPH_INCOMPLETE",
               "nativeSourceCommit": NATIVE, "nodeSourceCommit": NODE, "coordinatorCommit": COORD, "consensusCommit": CONS,
               "artifacts": prior["artifacts"], "workspace": str(WORK), "workspaceSHA256": sha(WORK), "modules": MODULES,
               "moduleGraph": graph, "sourceBefore": baseline, "sourceAfter": after,
               "inheritedSparseCheckout": sparse.splitlines(), "exactNativeMaterialization": repair,
               "priorPreparationReceipt": {"path": str(prior_path), "sha256": sha(prior_path), "preserved": True},
               "daemonInvocations": 0, "keyGenerationInvocations": 0, "bootstrapInvocations": 0, "serviceBuildInvocations": 0}
    write_json(EVIDENCE / "prepare-result-r3.json", receipt)
    return receipt

def build(proxy):
    prep = json.loads((EVIDENCE / "prepare-result-r3.json").read_text())
    baseline = prep["sourceBefore"]
    ensure_unchanged(baseline)
    env = go_env(proxy)
    prefix = "online" if proxy != "off" else "offline"
    graph = run("module-graph-" + prefix + "-for-build", [str(GO), "list", "-m", "-json", "all"], env=env, timeout=600, check=False)
    ensure_unchanged(baseline)
    if graph["exitCode"]:
        return {"status": "MODULE_GRAPH_FAILED", "moduleGraph": graph, "serviceBuildInvocations": 0}
    products = ROOT / "bin"
    products.mkdir(mode=0o700, exist_ok=True)
    result = []
    for name, module, package in ROLES:
        prior = EVIDENCE / ("built-" + name + ".json")
        if prior.exists():
            rec = json.loads(prior.read_text())
            if sha(rec["binary"]) != rec["binarySHA256"] or rec["nativeSourceCommit"] != NATIVE:
                raise RuntimeError("Prior original binary mismatch")
            result.append({**rec, "reusedExactBinary": True})
            continue
        output = products / ("any-sync-" + name)
        build = run("build-" + name + "-" + prefix, [str(GO), "build", "-p", "2", "-buildvcs=true", "-o", str(output), package],
                    cwd=SOURCE / module, env=env, timeout=1800, check=False)
        ensure_unchanged(baseline)
        if build["exitCode"]:
            return {"status": "ORIGINAL_BUILD_FAILED", "failedRole": name, "build": build, "completed": result}
        info = run("version-m-" + name, [str(GO), "version", "-m", str(output)], env=env, timeout=30)
        ldd = run("ldd-built-" + name, ["/usr/bin/ldd", str(output)], timeout=30, check=False)
        ldd_text = pathlib.Path(ldd["log"]).read_text(errors="replace")
        if "not found" in ldd_text or (ldd["exitCode"] != 0 and "not a dynamic executable" not in ldd_text and "statically linked" not in ldd_text):
            raise RuntimeError("Original built service dependency unresolved: " + name)
        with open(output, "rb") as f:
            header = f.read(64)
        if header[:4] != b"\x7fELF" or header[4:6] != bytes([2, 1]) or int.from_bytes(header[18:20], "little") != 62:
            raise RuntimeError("Built original service is not Linux ELF64 amd64")
        rec = {"role": name, "nativeSourceCommit": NATIVE, "binary": str(output), "binaryBytes": output.stat().st_size,
               "binarySHA256": sha(output), "build": build, "versionM": info, "ldd": ldd, "ELF": "ELF64 little-endian EM_X86_64", "workspaceSHA256": sha(WORK)}
        write_json(prior, rec); result.append(rec)
    after = ensure_unchanged(baseline)
    return {"status": "ORIGINAL_SERVICES_BUILD_PASS_NOT_RUNTIME_ACCEPTED", "products": result, "sourceBefore": baseline,
            "sourceAfter": after, "moduleGraph": graph, "workspaceSHA256": sha(WORK),
            "workspaceSumSHA256": sha(str(WORK) + ".sum") if pathlib.Path(str(WORK) + ".sum").exists() else None,
            "daemonInvocations": 0, "keyGenerationInvocations": 0, "bootstrapInvocations": 0}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["prepare", "materialize", "build"])
    parser.add_argument("--checksum-verified-online-dependencies", action="store_true")
    args = parser.parse_args()
    os.umask(0o077)
    if sha(GO) != GO_SHA:
        raise RuntimeError("Exact original Linux Go changed")
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    EVIDENCE.mkdir(mode=0o700, parents=True, exist_ok=True)
    lock = ROOT / "producer.lock"
    fd = os.open(lock, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    os.write(fd, str(os.getpid()).encode()); os.close(fd)
    started = utc()
    initial_resources = resources()
    try:
        result = prepare() if args.mode == "prepare" else materialize() if args.mode == "materialize" else build("https://proxy.golang.org" if args.checksum_verified_online_dependencies else "off")
        result.update({"startedUTC": started, "finishedUTC": utc(), "pid": os.getpid(), "controllerSHA256": sha(__file__), "resourcesBefore": initial_resources, "resourcesAfter": resources()})
        write_json(EVIDENCE / ("result-" + args.mode + "-" + ("online" if args.checksum_verified_online_dependencies else "offline") + ".json"), result)
        phase("finished", status=result["status"])
        print(json.dumps({"status": result["status"], "evidence": str(EVIDENCE)}), flush=True)
    except Exception as exc:
        result = {"status": "FAILED_RETAINED", "startedUTC": started, "finishedUTC": utc(), "pid": os.getpid(),
                  "controllerSHA256": sha(__file__), "errorType": type(exc).__name__, "error": str(exc),
                  "daemonInvocations": 0, "keyGenerationInvocations": 0, "bootstrapInvocations": 0}
        write_json(EVIDENCE / ("failure-" + args.mode + "-" + str(os.getpid()) + ".json"), result)
        phase("failed", errorType=type(exc).__name__, error=str(exc))
        raise
    finally:
        if lock.read_text() == str(os.getpid()):
            lock.unlink()

if __name__ == "__main__":
    main()
