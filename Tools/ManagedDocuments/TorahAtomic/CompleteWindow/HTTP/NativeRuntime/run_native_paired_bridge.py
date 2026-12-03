#!/usr/bin/env python3
"""One original native paired bridge. Source-only until separate root admission."""
import argparse
import datetime
import fcntl
import hashlib
import json
import os
import pathlib
import re
import shutil
import signal
import stat
import subprocess
import sys
import time

os.umask(0o077)
SOURCE = pathlib.Path("/mnt/development/projects/pro02-complete-http-prefix-native-20261202")
BASE = pathlib.Path("/mnt/development/projects/evidence/pro02-structural-complete-status-drain-http-20261202")
COMPILE = BASE / "compile-r2"
EVIDENCE = BASE / "native-runtime-r2"
INPUT_ROOT = BASE / "native-runtime-r2-input"
PRIVATE = BASE / "native-runtime-r2-private"
BRIDGE = PRIVATE / "bridge"
NATIVE_EVIDENCE = PRIVATE / "native"
ROOT_REVIEW = pathlib.Path("/mnt/development/projects/evidence/unified-documents-pro-20261201/pro02-complete-status-drain-native-compile-20261202-r2.json")
RUNTIME = pathlib.Path("/mnt/development/projects/pro02-managed-network-live-runtime-20261202")
ORIGINAL = pathlib.Path("/mnt/development/projects/evidence/pro02-managed-live-network-acceptance-20261202")
ENCRYPTED = pathlib.Path("/mnt/development/projects/evidence/pro02-encrypted-tree-policy-off-20261202")
PREDECESSOR = pathlib.Path("/mnt/development/projects/evidence/pro02-structural-complete-http-20261202")
SOURCE_RECEIPT = pathlib.Path("/mnt/development/projects/evidence/pro02-complete-http-prefix-native-20261202/source-r1/composition-receipt.json")
BINARY = COMPILE / "server-complete-status-drain.test"
SELECTOR = "TestStructuralCompleteStatusRealSwiftHTTPBridge"
HEAD = "884f17a5450f3d2a384a9572fafb6a0f2a36ad61"
TREE = "cb655344b0a203014767439f1902adb6562920cf"
PROTOCOL = "pinkha-native-complete-status-drain-http-v1"
COMPILE_TAGS = ["mobile", "pinkha_managed_live_acl_acceptance", "pinkha_torah_quote_http_acceptance", "pinkha_structural_complete_http_acceptance", "pinkha_structural_complete_swift_bridge"]
COMMAND = [str(BINARY), "-test.v", "-test.run=^" + SELECTOR + "$", "-test.count=1", "-test.timeout=15m"]
MAX_TOTAL_SECONDS = 1200
TAIL_RESERVE_SECONDS = 125
FINAL_RECEIPT_RESERVE_SECONDS = 5
NATIVE_CONTEXT_SECONDS = 360
WAIT_CAP_SECONDS = 940
DEADLINE_LIMITS = {"absoluteMaximumSeconds": 1200, "finalReserveSeconds": 125,
                   "nativeContextSeconds": 360, "responseHoldSeconds": 45,
                   "goTestTimeoutSeconds": 900, "wrapperWaitSeconds": 940,
                   "ownedTermDrainSeconds": 20, "ownedKillDrainSeconds": 10}
_ENTRY = None
_OUTER_DEADLINE = None
_PHASE_DEADLINE = None
_PHASE = "unstarted"
_CANCEL_SIGNALS = []

COMPILED_PINS = {
    "compileResult": "d7d967bd33d28bfe7631a850005d30e420e4b7bb0b53b89fbac7903054016c41",
    "compileInput": "cbb676f0dc339305c2ddd946718cb0b16f128e923c550ba88b4eac282ea91db0",
    "sourceAfterCompile": "2c718a2273e75f552da91e0126785bfce9fe6c8643153085e75afa0b75f1dae4",
    "binary": "3b2e2f70dff36260144715c64d50dab1bdfd4f16df105a7a821d87903e2acddc",
    "binaryBytes": 104662032,
    "rootCompileReview": "6d607ff506e220e254514b39c1cf13ac54cfb8339bdad3be8eeda8823256df12",
}
PRIVATE_ROLES = {"handshake": str(BRIDGE / "native-handshake.json"),
                 "swiftResult": str(BRIDGE / "swift-result.json"),
                 "evidenceRoot": str(NATIVE_EVIDENCE)}

class BudgetExpired(RuntimeError):
    pass

class LeaseCancelled(RuntimeError):
    pass

def mark_cancelled(number, _frame):
    # A signal never raises inside an identity check, signal pass, or drain.
    if number not in _CANCEL_SIGNALS:
        _CANCEL_SIGNALS.append(number)

def remaining():
    assert _OUTER_DEADLINE is not None and _PHASE_DEADLINE is not None
    value = min(_OUTER_DEADLINE, _PHASE_DEADLINE) - time.monotonic()
    if value <= 0:
        raise BudgetExpired("absolute-owned-deadline-exhausted")
    if _PHASE == "work" and _CANCEL_SIGNALS:
        raise LeaseCancelled("root-cancellation-observed")
    return value

def bounded_sleep(seconds):
    time.sleep(min(seconds, remaining()))
    remaining()

def bounded_bytes(path, maximum):
    remaining()
    chunks = []
    count = 0
    with pathlib.Path(path).open("rb") as handle:
        while True:
            remaining()
            chunk = handle.read(min(1024 * 1024, maximum + 1 - count))
            if not chunk:
                break
            count += len(chunk)
            if count > maximum:
                raise RuntimeError("bounded-file-overflow")
            chunks.append(chunk)
    remaining()
    return b"".join(chunks)

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        remaining()
        if key in result:
            raise RuntimeError("duplicate-json-key")
        result[key] = value
    return result

def json_bytes(raw):
    return json.loads(raw, object_pairs_hook=unique_object,
                      parse_constant=lambda _value: (_ for _ in ()).throw(RuntimeError("nonfinite-json")))

def read_json(path, maximum=4 << 20):
    return json_bytes(bounded_bytes(path, maximum))

def private_file(path, maximum):
    remaining()
    p = pathlib.Path(path)
    assert p.is_absolute() and str(p.resolve()) == str(p)
    info = p.lstat()
    assert stat.S_ISREG(info.st_mode) and info.st_uid == 1000
    assert not (info.st_mode & 0o077) and info.st_nlink == 1 and 0 < info.st_size <= maximum
    body = bounded_bytes(p, maximum)
    assert len(body) == info.st_size
    return body

def private_directory(path):
    remaining()
    p = pathlib.Path(path)
    assert p.is_absolute() and str(p.resolve()) == str(p)
    info = p.lstat()
    assert stat.S_ISDIR(info.st_mode) and info.st_uid == 1000 and not (info.st_mode & 0o077)

def bind_absolute_deadline(value):
    global _OUTER_DEADLINE, _PHASE_DEADLINE
    assert type(value) is str and len(value) <= 64
    deadline = datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
    assert deadline.tzinfo is not None and deadline.utcoffset() == datetime.timedelta(0)
    seconds = (deadline - datetime.datetime.now(datetime.timezone.utc)).total_seconds()
    # Clip once; admission never extends the entry-time maximum.
    _OUTER_DEADLINE = min(_OUTER_DEADLINE, time.monotonic() + seconds)
    _PHASE_DEADLINE = _OUTER_DEADLINE - TAIL_RESERVE_SECONDS
    assert seconds > TAIL_RESERVE_SECONDS + NATIVE_CONTEXT_SECONDS
    remaining()

def sha(p):
    h = hashlib.sha256()
    with pathlib.Path(p).open("rb") as handle:
        while True:
            remaining()
            block = handle.read(1024 * 1024)
            if not block:
                break
            h.update(block)
    remaining()
    return h.hexdigest()

def write(name, value):
    remaining()
    p = EVIDENCE / name
    body = (json.dumps(value, ensure_ascii=True, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    assert len(body) <= 8 << 20
    with p.open("xb") as handle:
        handle.write(body)
        handle.flush()
        os.fsync(handle.fileno())
    remaining()
    return {"path": str(p), "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}

def git(path, *args, binary=False):
    return subprocess.check_output(["git", "--no-optional-locks", "-C", str(path), *args],
        text=not binary, timeout=min(60, remaining()),
        env={**os.environ, "GIT_OPTIONAL_LOCKS": "0", "GIT_NO_LAZY_FETCH": "1"})

def resources():
    remaining()
    mem = dict(line.split(":", 1) for line in bounded_bytes("/proc/meminfo", 1 << 20).decode().splitlines())
    result = {"atUTC": utc(), "freeDiskBytes": shutil.disk_usage(str(BASE)).free,
              "memoryAvailableKiB": int(mem["MemAvailable"].strip().split()[0]), "load": list(os.getloadavg())}
    remaining()
    return result


def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()


def tick(pid):
 s=bounded_bytes(pathlib.Path("/proc",str(pid),"stat"),65536).decode()
 return int(s[s.rfind(")")+2:].split()[19])


def custody(deploy):
 rows=[]
 for n in [deploy["mongoProcess"]]+deploy["nodes"]:
  remaining()
  pid=n["processID"];base=pathlib.Path("/proc",str(pid))
  assert tick(pid)==n["processStartTicks"],"Owned process identity changed"
  assert base.stat().st_uid==1000,"Owned process UID changed"
  actual=sha(base/"exe");assert actual==n["executableSHA256"],"Owned executable changed"
  rows.append({"processID":pid,"processStartTicks":n["processStartTicks"],"uid":1000,"executableSHA256":actual,"role":n["role"]})
 return rows


def source_check():
 baseline=read_json(COMPILE/"source-after-compile.json")
 out={"repositories":{},"originalLocks":{}}
 for name,old in baseline["repositories"].items():
  remaining()
  path=pathlib.Path(old["path"]);head=git(path,"rev-parse","HEAD").strip()
  assert head==(HEAD if name=="native" else old["commit"]),"Source HEAD changed"
  assert not git(path,"status","--porcelain=v1","--untracked-files=all"),"Source checkout changed"
  entries=[]
  for raw in git(path,"ls-tree","-rz","HEAD",binary=True).split(b"\0"):
   remaining()
   if not raw:continue
   meta,r=raw.split(b"\t",1);mode,kind,oid=meta.split(b" ");rel=os.fsdecode(r)
   if name=="native" and rel.split("/",1)[0] not in {"any","heart","sync"}:continue
   p=path/rel
   if mode==b"120000":
    assert p.is_symlink();body=os.fsencode(os.readlink(p))
   else:
    assert mode in {b"100644",b"100755"} and kind==b"blob"
    assert p.is_file() and not p.is_symlink()
    assert bool(p.stat().st_mode&0o111)==(mode==b"100755")
    body=bounded_bytes(p,128<<20)
   assert hashlib.sha1(b"blob "+str(len(body)).encode()+b"\0"+body).hexdigest()==oid.decode()
   entries.append({"path":rel,"mode":mode.decode(),"gitBlob":oid.decode(),"bytes":len(body),"sha256":hashlib.sha256(body).hexdigest()})
  assert entries==old["entries"],"Original source inventory changed"
  out["repositories"][name]={"path":str(path),"head":head,"compiledSourceCommit":old["commit"],"moduleFileCount":len(entries),"inventoryEqualToCompile":True,"inventorySHA256":hashlib.sha256(json.dumps(entries,sort_keys=True,separators=(",",":")).encode()).hexdigest()}
 for name,old in baseline["originalLocks"].items():
  remaining()
  p=pathlib.Path(name);actual={"bytes":p.stat().st_size,"sha256":sha(p)}
  assert actual==old,"Original dependency lock changed"
  out["originalLocks"][name]=actual
 assert len(out["originalLocks"])==16
 for name,expected in {"complete-status-drain.go.work":"132a7ef8ff3bbb995e7b0a44297a4bcd3e864411567c3bc9cafa0e5259b866ae","complete-status-drain.go.work.sum":"85f7dd94c4a27705af3ef7540cc374d0d4abbbb355ef9f6013b45ad09a663bc2"}.items():
  assert sha(COMPILE/name)==expected
 return out


BASE_PINS={'clientConfig': 'ea7c8e4c982b805470733872e6f874448bec59d7c559432e7da9a95f5830f176', 'deploymentExport': '57a4c446aba87b9ae5bc633fbe8067eac7a75cb39da02c018cc3bac260b32154', 'fixtureInputs': '0ba0712c059e6223d0740bbd9c1231d687a251c6f2257ee3b2a411bede17b34f', 'fullDeployment': '68a0f02ca68af6dae83eba5ad24e922803df0c0a72bd82c91b2a9b056569c01a', 'originalRunner': 'c2f4955ef4ddb66913c59b2ade615160f4d97687ae7cad1ed86f1e43830fe4e5', 'priorEncryptedRunner': '83f12df45267c08c50dcbb32bd418a644b91eef38f9da24081a33ad6da5e813c', 'priorRuntimeResult': '13f37651cca8decda21385513b90dcef329de6b0de07318b09e57308d914cddd', 'runtimeState': 'ee61dc6059695003d437e23506d18f6c4f4bcc3e7e34b0a838c8ea676d2c4bfc', 'sourceReceipt': '5533652f1dd1430408cb2e078b5e18f1bcff8a8b288fa75cfdeeddc240e6d413', 'strictDeployment': '105e584692dc7df9828ec3e2f01a3e0b80eb660528d5f9afbbc0ed1364de1dd4', 'qualifiedTorahRunner': '9133f5a7dc4ad6a9ba85d9f3ffb0017c169f3416dc454aca5dd1c224dcbb1bdb', 'qualifiedTorahResult': '96f9fb0190b984c15583ff2bb91ebcc331052d78652c17d98fdf8a079082cc12', 'qualifiedTorahReview': '98a3b1ed93ed03fc526ac35c0c585835eaf217a759bf9742711ec126f67dda16'}
PINS = {**BASE_PINS, **COMPILED_PINS}



ENVIRONMENT_BASE = {
    "PINKHA_MANAGED_ACL_CLIENT_CONFIG": str(RUNTIME / "evidence/client.yml"),
    "PINKHA_MANAGED_ACL_CLIENT_CONFIG_SHA256": PINS["clientConfig"],
    "PINKHA_MANAGED_ACL_DEPLOYMENT_RECEIPT": str(ORIGINAL / "deployment-contract-r2/deployment.json"),
    "PINKHA_MANAGED_ACL_DEPLOYMENT_RECEIPT_SHA256": PINS["strictDeployment"],
    "PINKHA_MANAGED_ACL_EVIDENCE_DIR": str(RUNTIME / "evidence/native-acl"),
    "PINKHA_STRUCTURAL_COMPLETE_SWIFT_HANDSHAKE": PRIVATE_ROLES["handshake"],
    "PINKHA_STRUCTURAL_COMPLETE_SWIFT_RESULT": PRIVATE_ROLES["swiftResult"],
    "PINKHA_STRUCTURAL_COMPLETE_SWIFT_EVIDENCE_DIR": PRIVATE_ROLES["evidenceRoot"],
    "PINKHA_STRUCTURAL_COMPLETE_SWIFT_NATIVE_SOURCE": HEAD,
    "GOMAXPROCS": "2", "GOMEMLIMIT": "2GiB",
}


def private_input_check():
 # Same closed 17-file set and PRIVATE base as the original bootstrap.
 # No config/key body or secret value is returned.
 state=read_json(RUNTIME/"state.json")
 assert sha(RUNTIME/"state.json")==PINS["runtimeState"]
 names=[*(f"generated/account{i}.yml" for i in range(5)),
        "generated/network-origin.yml","generated/network-authority.yml","generated/nodes.yml",
        *(f"config/{role}.yml" for role in ("coordinator","consensus","tree-1","tree-2","tree-3")),
        "config/network.yml","mongo/credentials.json","mongo/member.key","mongo/mongod.yml"]
 assert len(names)==17 and set(state["privateInputs"])==set(names)
 actual={}
 for name in names:
  remaining()
  p=RUNTIME/"private"/name
  for item in (p,*p.parents):
   remaining()
   info=item.lstat()
   assert not stat.S_ISLNK(info.st_mode) and info.st_uid==1000 and not(info.st_mode&0o077)
   if item==RUNTIME:break
  info=p.stat();assert stat.S_ISREG(info.st_mode)
  actual[name]={"sha256":sha(p),"mode":stat.S_IMODE(info.st_mode),"bytes":info.st_size}
 assert actual==state["privateInputs"],"Original private bootstrap inputs changed"
 return {"inputCount":17,"runtimeStateSHA256":PINS["runtimeState"],
         "inventorySHA256":hashlib.sha256(json.dumps(actual,sort_keys=True,separators=(",",":")).encode()).hexdigest()}


def process_fields(pid):
 p=pathlib.Path("/proc",str(pid))
 s=bounded_bytes(p/"stat",65536).decode();parts=s[s.rfind(")")+2:].split()
 return {"pid":pid,"uid":p.stat().st_uid,"state":parts[0],"ppid":int(parts[1]),
         "processGroup":int(parts[2]),"sessionID":int(parts[3]),"startTicks":int(parts[19])}


def no_active_same_selector():
 matches=[]
 for p in pathlib.Path("/proc").iterdir():
  remaining()
  if not p.name.isdecimal():continue
  try:
   if p.stat().st_uid!=1000:continue
   args=bounded_bytes(p/"cmdline",1<<20).split(b"\0")
   exact_binary=os.path.realpath(str(p/"exe"))==str(BINARY)
   # Do not emit unrelated argv; retain only an already-matched public process identity.
   selected=any(SELECTOR.encode() in a for a in args[1:])
   if exact_binary or selected:
    row=process_fields(int(p.name));row["executableSHA256"]=sha(p/"exe");matches.append(row)
  except (FileNotFoundError,ProcessLookupError):continue
 assert not matches,"An existing instance of the exact complete HTTP selector/binary is active"
 return {"activeSameSelector":0,"checkedAtUTC":utc()}


def owned_group(pgid,leader_ticks):
 rows=[]
 for p in pathlib.Path("/proc").iterdir():
  remaining()
  if not p.name.isdecimal():continue
  try:row=process_fields(int(p.name))
  except (FileNotFoundError,ProcessLookupError):continue
  if row["processGroup"]!=pgid:continue
  assert row["uid"]==1000 and row["sessionID"]==pgid,"Dedicated child process group ownership changed"
  if row["pid"]==pgid:assert row["startTicks"]==leader_ticks,"Original child PID was reused"
  rows.append(row)
 return sorted(rows,key=lambda x:x["pid"])



def signal_owned_members(rows, pgid, leader_ticks, sig, actions):
    action = {"signal": int(sig), "targets": []}
    actions.append(action)
    for old in rows:
        remaining()
        if old["state"] == "Z":
            continue
        try:
            fd = os.pidfd_open(old["pid"])
            try:
                actual = process_fields(old["pid"])
                assert actual["startTicks"] == old["startTicks"], "Owned child process changed"
                assert actual["uid"] == 1000 and actual["processGroup"] == pgid and actual["sessionID"] == pgid
                if old["pid"] == pgid:
                    assert actual["startTicks"] == leader_ticks
                remaining()
                signal.pidfd_send_signal(fd, sig)
                action["targets"].append({"pid": old["pid"], "startTicks": old["startTicks"]})
            finally:
                os.close(fd)
        except (FileNotFoundError, ProcessLookupError):
            continue

def exception_record(exc):
    return {"type": type(exc).__name__, "messageSHA256": hashlib.sha256(str(exc).encode()).hexdigest()}

def drain_owned_group(proc, leader_ticks, deadline_expired):
    global _PHASE, _PHASE_DEADLINE
    _PHASE = "drain"
    # This is one drain, not a new outer budget; repeated signals remain marks.
    _PHASE_DEADLINE = min(_OUTER_DEADLINE - FINAL_RECEIPT_RESERVE_SECONDS, time.monotonic() + 30)
    actions = []
    rows = []
    observation_complete = False
    failure = None
    try:
        rows = owned_group(proc.pid, leader_ticks)
        for sig, seconds in [(signal.SIGTERM, 20), (signal.SIGKILL, 10)]:
            remaining()
            live = [row for row in rows if row["state"] != "Z"]
            if not live:
                break
            signal_owned_members(live, proc.pid, leader_ticks, sig, actions)
            pass_end = min(_PHASE_DEADLINE, time.monotonic() + seconds)
            while time.monotonic() < pass_end:
                remaining()
                proc.poll()
                rows = owned_group(proc.pid, leader_ticks)
                if not any(row["state"] != "Z" for row in rows):
                    break
                bounded_sleep(min(0.1, max(0.0, pass_end - time.monotonic())))
            rows = owned_group(proc.pid, leader_ticks)
        proc.poll()
        if proc.returncode is not None:
            proc.wait(timeout=min(0.1, remaining()))
        rows = owned_group(proc.pid, leader_ticks)
        observation_complete = True
    except Exception as exc:
        failure = exception_record(exc)
        proc.poll()
    reaped = proc.returncode is not None
    live = sum(row["state"] != "Z" for row in rows)
    return {"deadlineExpired": deadline_expired, "actions": actions, "parentReaped": reaped,
            "remainingMembers": rows, "liveMembers": live, "observationComplete": observation_complete,
            "unresolvedOwnership": not observation_complete or not reaped or live != 0,
            "drainError": failure,
            "drained": observation_complete and failure is None and reaped and live == 0}


def public_identifier(value):
 assert type(value) is str and 0<len(value.encode("utf-8"))<=1024
 assert not any(ord(c)<32 or ord(c)==127 for c in value)
 return value


def public_digest(value):
 assert type(value) is str and re.fullmatch(r"[0-9a-f]{64}",value)
 return value


def public_count(value,maximum):
 assert type(value) is int and 0<=value<=maximum
 return value


def public_timestamp(value):
 assert type(value) is str and 0<len(value)<=64
 assert datetime.datetime.fromisoformat(value.replace("Z","+00:00")).tzinfo is not None
 return value



RESULT_BASE = {"contract", "selection", "state", "nativeSourceCommit", "gateInputSHA256",
               "deploymentSHA256", "clientConfigSHA256", "deployedOriginalNativeBase", "startedAt", "endedAt",
               "productionActivation", "privateNativeStateRetained", "embeddedArtifactAccepted", "UIKitAccepted"}
RESULT_TRUE = {"actualSwiftStatusDrainCompleted", "sameProtectedJournalColdReopen",
               "actualACKRetainedBeforeAwaitedPostflight", "originalApplicationOwnerPreservedUntilTestCleanup",
               "historicalEffectAndCurrentReadPreserved"}
RESULT_OPTIONAL = {"handshakeSHA256", "operationID", "changeID", "statusBodySHA256", "statusRequests", "mutationRequests"} | RESULT_TRUE

def read_public_native_receipt(directory, gate_input_sha256):
    # Only the fixture's explicit RESULT is opened. The sibling handshake/result,
    # native databases, keys, mnemonic and raw transport bytes are never opened here.
    private_directory(directory)
    assert directory.parent == NATIVE_EVIDENCE and re.fullmatch(r"native-complete-swift-[0-9]+", directory.name)
    p = directory / "RESULT.json"
    raw = private_file(p, 128 << 10)
    value = json_bytes(raw)
    assert type(value) is dict and RESULT_BASE <= set(value) <= RESULT_BASE | RESULT_OPTIONAL
    assert value["contract"] == PROTOCOL and value["selection"] == SELECTOR
    assert value["state"] in {"passed", "failed"}
    assert value["nativeSourceCommit"] == HEAD and value["gateInputSHA256"] == gate_input_sha256
    assert value["deploymentSHA256"] == PINS["strictDeployment"] and value["clientConfigSHA256"] == PINS["clientConfig"]
    assert value["deployedOriginalNativeBase"] == "2d52239d1e6fce1a76c3eaee5cfd4ec283f8bffb"
    public_timestamp(value["startedAt"])
    public_timestamp(value["endedAt"])
    assert value["privateNativeStateRetained"] is True
    for key in ("productionActivation", "embeddedArtifactAccepted", "UIKitAccepted"):
        assert value[key] is False
    for key in ("handshakeSHA256", "operationID", "statusBodySHA256"):
        if key in value:
            public_digest(value[key])
    if "changeID" in value:
        public_identifier(value["changeID"])
    for key in ("statusRequests", "mutationRequests"):
        if key in value:
            public_count(value[key], 64)
    for key in RESULT_TRUE & set(value):
        assert type(value[key]) is bool
    return {"runDirectory": str(directory), "resultPath": str(p), "resultSHA256": hashlib.sha256(raw).hexdigest(),
            "resultBytes": len(raw), "allowlistedValue": value}

def receipt_passes(row):
    value = row["allowlistedValue"]
    return value["state"] == "passed" and set(value) == RESULT_BASE | RESULT_OPTIONAL and \
        all(value[key] is True for key in RESULT_TRUE) and value["statusRequests"] == 2 and \
        value["mutationRequests"] == 0 and value["privateNativeStateRetained"] is True and \
        all(value[key] is False for key in ("productionActivation", "embeddedArtifactAccepted", "UIKitAccepted"))

def require_root_runtime_admission(static_input):
    admission = json_bytes(private_file(INPUT_ROOT / "root-admission.json", 64 << 10))
    keys = {"contract", "state", "sourceCommit", "nativeSelector", "inputSHA256", "runnerSHA256", "compiledPins",
            "command", "testInvocationsAuthorized", "serviceMutationAuthorized", "automaticRetry",
            "deadlineUTC", "gateInputSHA256", "privateRoles"}
    assert set(admission) == keys
    assert admission["contract"] == "pro02-root-complete-paired-native-runtime-admission-v1"
    assert admission["state"] == "ADMITTED_ONE_NATIVE_PAIRED_SELECTOR"
    assert admission["sourceCommit"] == HEAD and admission["nativeSelector"] == SELECTOR
    assert admission["inputSHA256"] == sha(INPUT_ROOT / "runtime-input.json") and admission["runnerSHA256"] == sha(__file__)
    assert admission["compiledPins"] == COMPILED_PINS and admission["command"] == COMMAND
    assert type(admission["testInvocationsAuthorized"]) is int and admission["testInvocationsAuthorized"] == 1
    assert admission["serviceMutationAuthorized"] is False and admission["automaticRetry"] is False
    assert admission["deadlineUTC"] == static_input["deadlineUTC"]
    assert admission["gateInputSHA256"] == static_input["gateInput"]["sha256"]
    assert admission["privateRoles"] == PRIVATE_ROLES

def check_compile_and_original_provenance(environment):
    for name, key in [("result.json", "compileResult"), ("input.json", "compileInput"), ("source-after-compile.json", "sourceAfterCompile")]:
        assert sha(COMPILE / name) == PINS[key]
    compiled = read_json(COMPILE / "result.json")
    assert compiled["status"] == "PASS_COMPILE_ONLY_NOT_EXECUTED" and compiled["sourceCommit"] == HEAD
    assert compiled["sourceAndOriginalLocksUnchanged"] is True and compiled["testsExecuted"] == 0
    assert sha(BINARY) == PINS["binary"] and BINARY.stat().st_size == COMPILED_PINS["binaryBytes"]
    assert BINARY.stat().st_uid == 1000 and BINARY.stat().st_mode & 0o111 and not (BINARY.stat().st_mode & 0o022)
    private_directory(COMPILE)
    assert compiled["binary"]["sha256"] == PINS["binary"] and compiled["binary"]["bytes"] == COMPILED_PINS["binaryBytes"]
    compile_input = read_json(COMPILE / "input.json")
    assert compile_input["sourceCommit"] == HEAD and compile_input["fixtureSelectorForLaterExecutionOnly"] == SELECTOR
    assert compile_input["buildTags"] == COMPILE_TAGS
    assert compiled["inputSHA256"] == PINS["compileInput"]
    assert compile_input["moduleCount"] == 775 and compile_input["mainModuleCount"] == 7
    assert compile_input["canonicalGraphSHA256"] == "1f449517de0d20fa354c173d0db011d370f87da3c16444401c944d6554bfeedd"
    assert sha(SOURCE_RECEIPT) == PINS["sourceReceipt"]
    assert sha(ROOT_REVIEW) == PINS["rootCompileReview"]
    review = read_json(ROOT_REVIEW)
    assert review["state"] == "QUALIFIED_COMPILE_ONLY_NOT_EXECUTED" and review["sourceCommit"] == HEAD
    assert review["sourceTree"] == TREE and review["binary"]["sha256"] == PINS["binary"]
    assert review["testsExecuted"] == 0 and review["runtimeQualified"] is False
    assert sha(PREDECESSOR / "live-r1-input/pro02_structural_complete_http_runner.py") == "80b00a4f1966ca579b7b7ad2d63926dbb18aab74244d320360ab91fbdb3a456b"
    assert sha(PREDECESSOR / "live-r1/result.json") == "bdb75c6d63433b8b0eb405da6d8b042e0cc74e440a56d5d8c10f71467cbf946c"
    assert sha(pathlib.Path("/mnt/development/projects/evidence/unified-documents-pro-20261201/pro02-structural-complete-http-runtime-20261202-r1.json")) == "ad15f6eca48a1db0c4ca469580460b6d8a3fdb42dae3cc0e4436314852de4196"
    assert sha(pathlib.Path("/mnt/development/projects/evidence/pro02-torah-http-native-20261202/live-r1-input/pro02_torah_http_runner.py")) == PINS["qualifiedTorahRunner"]
    assert sha(pathlib.Path("/mnt/development/projects/evidence/pro02-torah-http-native-20261202/live-r1/result.json")) == PINS["qualifiedTorahResult"]
    assert sha(pathlib.Path("/mnt/development/projects/evidence/unified-documents-pro-20261201/pro02-torah-http-runtime-20261202-r1.json")) == PINS["qualifiedTorahReview"]
    assert sha(ENCRYPTED / "live-r2-input/pro02_encrypted_tree_runner.py") == PINS["priorEncryptedRunner"]
    assert sha(ENCRYPTED / "live-r2/result.json") == PINS["priorRuntimeResult"]
    assert sha(ORIGINAL / "live-r2/pro02_live_acl_runner.py") == PINS["originalRunner"]
    assert sha(RUNTIME / "state.json") == PINS["runtimeState"]
    assert read_json(RUNTIME / "state.json")["state"] == "ready_for_acceptance"
    export_root = ORIGINAL / "deployment-contract-r2"
    assert sha(export_root / "export-receipt.json") == PINS["deploymentExport"]
    assert sha(export_root / "fixture-inputs.json") == PINS["fixtureInputs"]
    original_input = read_json(export_root / "fixture-inputs.json")
    assert original_input["contract"] == "pinkha-managed-live-acl-inputs-v1"
    assert original_input["environment"] == {key: value for key, value in environment.items() if key.startswith("PINKHA_MANAGED_ACL_")}
    assert sha(environment["PINKHA_MANAGED_ACL_CLIENT_CONFIG"]) == PINS["clientConfig"]
    assert sha(environment["PINKHA_MANAGED_ACL_DEPLOYMENT_RECEIPT"]) == PINS["strictDeployment"]
    assert sha(RUNTIME / "evidence/deployment.json") == PINS["fullDeployment"]
    deploy = read_json(RUNTIME / "evidence/deployment.json")
    assert deploy["state"] == "ready_for_acceptance" and deploy["liveACLAcceptance"] is False
    return deploy


def run_once():
    global _PHASE, _PHASE_DEADLINE
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute-reviewed-one-selector", action="store_true", required=True)
    parser.parse_args()
    assert os.getuid() == 1000 and os.geteuid() == 1000
    private_directory(INPUT_ROOT)
    static_input = json_bytes(private_file(INPUT_ROOT / "runtime-input.json", 128 << 10))
    bind_absolute_deadline(static_input["deadlineUTC"])
    assert static_input["contract"] == "pro02-complete-paired-native-runtime-preparation-v1"
    assert static_input["preparationStatus"] == "COMPILE_QUALIFIED_RUNTIME_NOT_RUN"
    assert static_input["sourceCommit"] == HEAD and static_input["sourceTree"] == TREE
    assert static_input["nativeSelector"] == SELECTOR and static_input["runnerSHA256"] == sha(__file__)
    assert static_input["compiledPins"] == COMPILED_PINS and static_input["infrastructurePins"] == BASE_PINS
    assert static_input["command"] == COMMAND and static_input["cwd"] == str(SOURCE / "any")
    assert static_input["privateRoles"] == PRIVATE_ROLES
    assert static_input["deadlineLimits"] == DEADLINE_LIMITS
    assert static_input["runtimeDispatchAuthorized"] is False and static_input["testInvocationsAuthorized"] == 0
    assert static_input["serviceMutationAuthorized"] is False and static_input["automaticRetry"] is False
    gate_pin = static_input["gateInput"]
    assert type(gate_pin) is dict and set(gate_pin) == {"path", "bytes", "sha256"}
    assert gate_pin["path"] == str(INPUT_ROOT / "shared-gate-input.json")
    public_digest(gate_pin["sha256"])
    gate_raw = private_file(gate_pin["path"], 128 << 10)
    assert type(gate_pin["bytes"]) is int and len(gate_raw) == gate_pin["bytes"]
    assert hashlib.sha256(gate_raw).hexdigest() == gate_pin["sha256"]
    # The separately frozen shared gate bytes are an opaque root custody input.
    # Its digest is shared with the relay; it does not contain this input's hash.
    assert type(json_bytes(gate_raw)) is dict
    environment = {**ENVIRONMENT_BASE, "PINKHA_STRUCTURAL_COMPLETE_SWIFT_GATE_INPUT_SHA256": gate_pin["sha256"]}
    assert static_input["environment"] == environment
    require_root_runtime_admission(static_input)
    lockfd = os.open(INPUT_ROOT / "selector.lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(lockfd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        assert not EVIDENCE.exists() and not EVIDENCE.is_symlink()
        assert not PRIVATE.exists() and not PRIVATE.is_symlink(), "Existing private state is retained, never reused"
        deploy = check_compile_and_original_provenance(environment)
        private_before = private_input_check()
        before = source_check()
        processes = custody(deploy)
        guard = no_active_same_selector()
        capacity = resources()
        assert processes == static_input["expectedProcesses"], "Original deployment process tuple differs"
        minimum = static_input["minimumResources"]
        assert type(minimum) is dict and set(minimum) == {"freeDiskBytes", "memoryAvailableKiB"}
        assert type(minimum["freeDiskBytes"]) is int and minimum["freeDiskBytes"] >= 2 * 1024**3
        assert type(minimum["memoryAvailableKiB"]) is int and minimum["memoryAvailableKiB"] >= 2 * 1024**2
        assert capacity["freeDiskBytes"] >= minimum["freeDiskBytes"]
        assert capacity["memoryAvailableKiB"] >= minimum["memoryAvailableKiB"]
        assert remaining() > NATIVE_CONTEXT_SECONDS, "Native context must fit before the shared final reserve"
        EVIDENCE.mkdir(mode=0o700)
        PRIVATE.mkdir(mode=0o700)
        BRIDGE.mkdir(mode=0o700)
        NATIVE_EVIDENCE.mkdir(mode=0o700)
        for path in (EVIDENCE, PRIVATE, BRIDGE, NATIVE_EVIDENCE):
            private_directory(path)
        with (EVIDENCE / "run_native_paired_bridge.py").open("xb") as handle:
            handle.write(bounded_bytes(__file__, 256 << 10))
            handle.flush()
            os.fsync(handle.fileno())
        source_before = write("source-before.json", before)
        inp = {**static_input, "contract": "pro02-original-complete-paired-native-runtime-input-v1",
               "createdUTC": utc(), "sourceBefore": source_before, "processes": processes,
               "sameSelectorGuard": guard, "privateInputFenceBefore": private_before,
               "resourcesBefore": capacity, "testInvocationsAuthorized": 1, "runtimeDispatchAuthorized": True,
               "recompileAuthorized": False, "serviceMutationAuthorized": False, "realUserData": False}
        input_receipt = write("input.json", inp)
        no_active_same_selector()
        remaining()
        env = os.environ.copy()
        env.update(environment)
        started = utc()
        native_deadline_utc = (datetime.datetime.fromisoformat(started) +
                               datetime.timedelta(seconds=NATIVE_CONTEXT_SECONDS)).isoformat()
        clock = time.monotonic()
        log = EVIDENCE / "test.log"
        timed_out = False
        proc = None
        ticks = None
        drain = None
        execution_error = None
        with log.open("xb") as output:
            try:
                remaining()
                proc = subprocess.Popen(COMMAND, cwd=str(SOURCE / "any"), env=env, stdin=subprocess.DEVNULL,
                                        stdout=output, stderr=subprocess.STDOUT, start_new_session=True)
                # A cancellation between Popen and the initial identity read must
                # not bypass capture of the identity needed for the one safe drain.
                _PHASE = "launch-identity"
                identity = process_fields(proc.pid)
                ticks = identity["startTicks"]
                assert identity["uid"] == 1000 and identity["processGroup"] == proc.pid and identity["sessionID"] == proc.pid
                assert sha(pathlib.Path("/proc", str(proc.pid), "exe")) == PINS["binary"]
                start_record = write("start.json", {**identity, "startedUTC": started,
                                                    "input": input_receipt, "binarySHA256": PINS["binary"],
                                                    "nativeDeadlineUTC": native_deadline_utc,
                                                    "nativeDeadlineKind": "conservative-process-launch-bound",
                                                    "nativeContextStartObserved": False,
                                                    "nativeContextSeconds": NATIVE_CONTEXT_SECONDS})
                print(json.dumps({"state": "one_original_complete_paired_native_fixture_started",
                                  "process": start_record, "pid": proc.pid, "startTicks": ticks}), flush=True)
                _PHASE = "work"
                wait_end = min(_PHASE_DEADLINE, clock + WAIT_CAP_SECONDS)
                while proc.poll() is None:
                    if time.monotonic() >= wait_end:
                        timed_out = True
                        break
                    remaining()
                    bounded_sleep(min(0.1, max(0.0, wait_end - time.monotonic())))
            except BudgetExpired as exc:
                timed_out = True
                execution_error = exception_record(exc)
            except Exception as exc:
                execution_error = exception_record(exc)
            finally:
                if proc is not None and ticks is not None:
                    drain = drain_owned_group(proc, ticks, timed_out)
                elif proc is not None:
                    # No PID/start proof means no signal may be sent. Never infer
                    # successful handback from a missing initial observation.
                    drain = {"deadlineExpired": timed_out, "actions": [], "parentReaped": proc.poll() is not None,
                             "remainingMembers": [], "liveMembers": None, "observationComplete": False,
                             "unresolvedOwnership": True, "unresolvedLeaderPID": proc.pid,
                             "drainError": {"type": "InitialIdentityUnavailable"}, "drained": False}
                output.flush()
                os.fsync(output.fileno())
        code = proc.returncode if proc is not None else None
        _PHASE = "postflight"
        _PHASE_DEADLINE = _OUTER_DEADLINE - FINAL_RECEIPT_RESERVE_SECONDS
        source_same = False
        source_after = None
        after_error = None
        after_custody = None
        service_error = None
        private_after = None
        private_same = False
        binary_same = False
        inputs_same = False
        post_input_error = None
        run_receipts = []
        receipt_errors = []
        runs = []
        summary = []
        passed = failed = skipped = unexpected_run_count = selected_run_count = 0
        log_receipt = {"path": str(log), "privacy": "PRIVATE_RAW_NOT_FOR_PUBLICATION"}
        resources_after = None
        try:
            log_raw = bounded_bytes(log, 16 << 20)
            log_receipt.update({"bytes": len(log_raw), "sha256": hashlib.sha256(log_raw).hexdigest()})
            log_lines = log_raw.decode(errors="replace").splitlines()
            case_pattern = re.compile(r"^--- (PASS|FAIL|SKIP): " + re.escape(SELECTOR) + r" \([0-9.]+s\)$")
            for line in log_lines:
                remaining()
                if line == "=== RUN   " + SELECTOR or case_pattern.fullmatch(line) or line in {"PASS", "FAIL", "WARNING: DATA RACE"}:
                    summary.append(line)
                passed += bool(re.fullmatch(r"--- PASS: " + re.escape(SELECTOR) + r" \([0-9.]+s\)", line))
                selected_run_count += line == "=== RUN   " + SELECTOR
                failed += bool(re.match(r"^\s*--- FAIL:", line))
                skipped += bool(re.match(r"^\s*--- SKIP:", line))
                unexpected_run_count += line.startswith("=== RUN") and line != "=== RUN   " + SELECTOR
            if any("WARNING: DATA RACE" in line for line in log_lines):
                receipt_errors.append({"type": "DataRaceObserved"})
            for directory in NATIVE_EVIDENCE.iterdir():
                remaining()
                runs.append(directory)
                assert len(runs) <= 1, "Exactly one native fixture run directory is admitted"
                run_receipts.append(read_public_native_receipt(directory, gate_pin["sha256"]))
        except Exception as exc:
            receipt_errors.append(exception_record(exc))
        try:
            after = source_check()
            source_after = write("source-after.json", after)
            source_same = after == before
        except Exception as exc:
            after_error = exception_record(exc)
        try:
            after_custody = custody(deploy)
        except Exception as exc:
            service_error = exception_record(exc)
        try:
            private_after = private_input_check()
            private_same = private_before == private_after
            binary_same = sha(BINARY) == PINS["binary"]
            inputs_same = private_same and sha(RUNTIME / "state.json") == PINS["runtimeState"] and \
                sha(RUNTIME / "evidence/deployment.json") == PINS["fullDeployment"] and \
                sha(environment["PINKHA_MANAGED_ACL_CLIENT_CONFIG"]) == PINS["clientConfig"] and \
                sha(environment["PINKHA_MANAGED_ACL_DEPLOYMENT_RECEIPT"]) == PINS["strictDeployment"] and \
                hashlib.sha256(private_file(gate_pin["path"], 128 << 10)).hexdigest() == gate_pin["sha256"]
            resources_after = resources()
        except Exception as exc:
            post_input_error = exception_record(exc)
        qualified = binary_same and code == 0 and not timed_out and execution_error is None and not _CANCEL_SIGNALS and \
            drain is not None and drain["drained"] and selected_run_count == 1 and passed == 1 and failed == 0 and skipped == 0 and unexpected_run_count == 0 and \
            source_same and inputs_same and after_custody == processes and len(runs) == 1 and len(run_receipts) == 1 and \
            not receipt_errors and receipt_passes(run_receipts[0]) and post_input_error is None and resources_after is not None
        _PHASE = "final-receipt"
        _PHASE_DEADLINE = _OUTER_DEADLINE
        result = {"contract": "pro02-original-complete-paired-native-runtime-result-v1",
                  "state": "EXECUTION_PASS_REQUIRES_RESULT_REVIEW" if qualified else "FAILED_RETAINED_REQUIRES_REVIEW",
                  "startedUTC": started, "finishedUTC": utc(), "elapsedSeconds": time.monotonic() - clock,
                  "totalControllerElapsedSeconds": time.monotonic() - _ENTRY, "deadlineUTC": static_input["deadlineUTC"],
                  "nativeDeadlineUTC": native_deadline_utc,
                  "nativeDeadlineKind": "conservative-process-launch-bound", "nativeContextStartObserved": False,
                  "absoluteMaximumSeconds": MAX_TOTAL_SECONDS, "finalReserveSeconds": TAIL_RESERVE_SECONDS,
                  "exitCode": code, "timedOut": timed_out, "cancellationSignals": list(_CANCEL_SIGNALS),
                  "pid": proc.pid if proc else None, "processStartTicks": ticks, "ownedGroupDrain": drain,
                  "executionError": execution_error, "input": input_receipt, "selection": SELECTOR,
                  "runCount": selected_run_count, "passCount": passed, "failCount": failed, "skipCount": skipped,
                  "unexpectedRunCount": unexpected_run_count, "goTestSummary": summary, "log": log_receipt,
                  "fixtureReceipts": run_receipts, "receiptErrors": receipt_errors,
                  "sourceUnchanged": source_same, "sourceAfter": source_after, "sourceError": after_error,
                  "serviceCustodyUnchanged": after_custody == processes, "serviceError": service_error,
                  "originalPrivateInputsUnchanged": private_same, "privateInputFenceAfter": private_after,
                  "originalDeploymentInputsUnchanged": inputs_same, "compiledBinaryUnchanged": binary_same,
                  "postInputError": post_input_error, "resourcesAfter": resources_after,
                  "privateSyntheticDataRetained": True, "noAutomaticRetry": True,
                  "serviceMutationAuthorized": False, "recompileAuthorized": False,
                  "productionActivation": False, "swiftACKCustodyQualified": False,
                  "AppleAcceptance": False, "UIKitAcceptance": False, "threeApplicationAcceptance": False,
                  "scopeLimit": "One exact original native paired bridge and its private Swift result join. A separate root review must join the actual Swift artifact/relay/process results; no production activation, embedded native artifact, original UIKit or three-application acceptance."}
        receipt = write("result.json", result)
        terminal_pass = qualified and not _CANCEL_SIGNALS
        print(json.dumps({"resultReceipt": receipt,
                          "state": result["state"] if terminal_pass else "FAILED_RETAINED_REQUIRES_REVIEW",
                          "recordedResultState": result["state"], "terminalCancellationSignals": list(_CANCEL_SIGNALS),
                          "exitCode": code, "testSummary": summary,
                          "ownedDrainCompleted": drain is not None and drain["drained"]}), flush=True)
        return 0 if terminal_pass else 1
    finally:
        os.close(lockfd)


def main():
    global _ENTRY, _OUTER_DEADLINE, _PHASE_DEADLINE, _PHASE
    _ENTRY = time.monotonic()
    _OUTER_DEADLINE = _ENTRY + MAX_TOTAL_SECONDS
    _PHASE_DEADLINE = _OUTER_DEADLINE - TAIL_RESERVE_SECONDS
    _PHASE = "work"
    previous = {number: signal.getsignal(number) for number in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP)}
    for number in previous:
        signal.signal(number, mark_cancelled)
    try:
        return run_once()
    except Exception as exc:
        # No raw exception text, environment, handshake, token or binding output.
        print(json.dumps({"state": "REFUSED_OR_FAILED_RETAINED_NO_RETRY", "error": exception_record(exc),
                          "cancellationSignals": list(_CANCEL_SIGNALS), "runtimeAcceptance": False}), flush=True)
        return 1
    finally:
        for number, handler in previous.items():
            signal.signal(number, handler)


if __name__ == "__main__":
    raise SystemExit(main())
