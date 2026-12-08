import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import resource
import signal
import socket
import stat
import subprocess
import sys
import time
import traceback

AFTER_IMPORTS=int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
assert sys.platform=="darwin" and socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04" and os.getuid()==os.geteuid()==501
signal.alarm(18)
MIB=1024**2
HARD=time.monotonic()+17
WORK=Path("/Users/m1/builds/pinkha-next-revision-bookmark-identity-baseline-r3-255b921a")
CONTROL=Path("/Users/m1/builds/pinkha-next-revision-bookmark-controls-255b921a/baseline-r3")
PHASE=CONTROL/"evidence/bookmark-baseline-r3-20261208"
ORIGINAL_PHASE=PHASE
# Control-only path binding: preserve the original full receipt's historical phase value.
# Only the physical input filename is redirected to the exact own nested-framed copy.
class OriginalReceiptControlPhase:
    def __truediv__(self,name):
        assert name=="receipt.json"
        return Path('/Users/m1/builds/pinkha-next-255b921a/root-original-nested-framed-receipt-function-control-r5/receipt.json')
    def __str__(self):
        return str(ORIGINAL_PHASE)
PHASE=OriginalReceiptControlPhase()
CONTROLLER=CONTROL/"run_original_revision_bookmarks.py"
SOURCE_SPEC=CONTROL/"native-spec.json"
INNER_LEASE=Path("/Users/m1/.local/state/mac-storage/leases/pinkha-next-revision-bookmark-255b921a-bookmark-baseline-r3-20261208.json")
CONTROLLER_SHA="45e0917f969ab724f6e49ada4e8750360be8557001cf64947d46dcf781f73d9d"
AGENT="agent-e5f3e53795564c35a8d9e0db3f7368b4"
CONVERSATION="conv-255b921ab603498188a57fe1ea49dfdb"
RUN="chat-3c33b21eeb3f4aae90058dc1f3074308"
r={}
# Historical recorded identity for validating the immutable receipt only.
# This read-only process never signals, waits on or launches that numeric PID.
p=argparse.Namespace(pid=79702,returncode=1)

a = argparse.ArgumentParser()
a.add_argument("--source",required=True)
a.add_argument("--attempt",required=True)
a.add_argument("--allocation-plan",required=True)
a.add_argument("--allocation-plan-sha256",required=True)
a.add_argument("--expected-supervisor-sha256",required=True)
a.add_argument("--spec-sha256",required=True)
args = a.parse_args()

def sha(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for data in iter(lambda:f.read(MIB),b""):
            assert time.monotonic()<HARD
            h.update(data)
    return h.hexdigest()

def regular(path,maximum):
    path=Path(path)
    before=path.lstat()
    assert stat.S_ISREG(before.st_mode) and not path.is_symlink()
    assert before.st_uid==501 and path.resolve()==path and before.st_size<=maximum
    raw=path.read_bytes()
    after=path.lstat()
    assert (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns)==(
        after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
    return raw

def reconcile():
    import mmap
    receipt_path=PHASE/"receipt.json"
    before=receipt_path.lstat()
    assert stat.S_ISREG(before.st_mode) and not receipt_path.is_symlink()
    assert before.st_uid==501 and receipt_path.resolve()==receipt_path and before.st_size<=16*MIB
    identity=(before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns)
    # Preserve every decoded value while sharing only equal immutable strings.
    # The local cache is bounded and retired before receipt validation continues.
    shared_strings={}
    shared_string_bytes=0
    def share_string(value):
        nonlocal shared_string_bytes
        shared=shared_strings.get(value)
        if shared is not None:
            return shared
        if len(shared_strings)<8192:
            size=sys.getsizeof(value)
            if shared_string_bytes+size<=512*1024:
                shared_strings[value]=value
                shared_string_bytes+=size
        return value
    def share_strings(record):
        pending=[record]
        while pending:
            container=pending.pop()
            for key,value in (container.items() if isinstance(container,dict) else enumerate(container)):
                if isinstance(value,str):
                    container[key]=share_string(value)
                elif isinstance(value,list):
                    pending.append(value)
        return record
    # Whitespace framing keeps each nested container entry bounded. Standard
    # JSONDecoder still decodes every key, scalar and inline complete value.
    # Every mutable container is independently allocated, and every input byte
    # remains covered by the original path/descriptor identity and full hash.
    decoder=json.JSONDecoder(object_hook=share_strings)
    def read_framed_receipt():
        with receipt_path.open("rb") as receipt_file:
            opened=os.fstat(receipt_file.fileno())
            assert identity==(opened.st_dev,opened.st_ino,opened.st_size,opened.st_mtime_ns,opened.st_ctime_ns)
            prefix=receipt_file.read(4)
            if prefix!=b"{  \n":
                return None
            digest=hashlib.sha256(prefix)
            consumed=len(prefix)
            value={}
            # Frames contain only an independent container and comma state.
            stack=[[value,False,True]]
            while True:
                raw_line=receipt_file.readline(before.st_size-consumed+1)
                if not raw_line:
                    raise ValueError("Incomplete framed original receipt")
                consumed+=len(raw_line)
                assert consumed<=before.st_size, "Original receipt grew during framed read"
                digest.update(raw_line)
                member=raw_line.decode("ascii")
                del raw_line
                frame=stack[-1]
                container=frame[0]
                closing=member[:1]
                if closing in ("}","]"):
                    expected="}" if isinstance(container,dict) else "]"
                    delimiter=member[1:]
                    if closing!=expected or delimiter not in (",\n","\n"):
                        raise ValueError("Invalid framed container close")
                    if frame[1] and frame[2]:
                        raise ValueError("Trailing framed member comma")
                    stack.pop()
                    if not stack:
                        if delimiter!="\n" or receipt_file.read(1):
                            raise ValueError("Trailing framed receipt bytes")
                        assert consumed==before.st_size
                        after=receipt_path.lstat()
                        after_open=os.fstat(receipt_file.fileno())
                        assert identity==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
                        assert identity==(after_open.st_dev,after_open.st_ino,after_open.st_size,after_open.st_mtime_ns,after_open.st_ctime_ns)
                        return share_strings(value),{"path":str(receipt_path),"bytes":consumed,"sha256":digest.hexdigest()}
                    stack[-1][2]=delimiter==",\n"
                    del member
                    continue
                if frame[1] and not frame[2]:
                    raise ValueError("Missing framed member comma")
                start=0
                if isinstance(container,dict):
                    key,key_end=decoder.raw_decode(member)
                    if not isinstance(key,str) or member[key_end:key_end+1]!=":":
                        raise ValueError("Invalid framed original member key")
                    key=share_string(key)
                    start=key_end+1
                opening=member[start:start+1]
                if opening in ("{","[") and member[start+1:]=="\n":
                    # Deep or differently spaced legacy JSON retains the
                    # original full standard-decoder fallback.
                    if len(stack)>=128:
                        raise ValueError("Use original decoder for deep framing")
                    item={} if opening=="{" else []
                    if isinstance(container,dict):
                        container[key]=item
                    else:
                        container.append(item)
                    frame[1]=True
                    frame[2]=False
                    stack.append([item,False,True])
                else:
                    item,item_end=decoder.raw_decode(member,start)
                    delimiter=member[item_end:]
                    if delimiter not in (",\n","\n"):
                        raise ValueError("Incomplete framed original member")
                    if isinstance(item,str):
                        item=share_string(item)
                    elif isinstance(item,list):
                        item=share_strings(item)
                    # Last duplicate key wins, exactly as in the original decoder.
                    if isinstance(container,dict):
                        container[key]=item
                    else:
                        container.append(item)
                    frame[1]=True
                    frame[2]=delimiter==",\n"
                    del item
                del member
    try:
        framed=read_framed_receipt()
    except (ValueError,UnicodeError):
        # Historical JSON encodings, whitespace and unframed values retain the
        # original complete decoder path. Identity failures never use fallback.
        framed=None
    if framed is None:
        shared_strings.clear()
        shared_string_bytes=0
        # The original full byte snapshot lives in a private anonymous buffer.
        # Closing it releases those pages before the complete JSON graph is built.
        # It never maps the source file, so truncation cannot invalidate this buffer.
        with mmap.mmap(-1,max(1,before.st_size),access=mmap.ACCESS_WRITE) as allocation:
            with memoryview(allocation)[:before.st_size] as raw:
                with receipt_path.open("rb",buffering=0) as receipt_file:
                    opened=os.fstat(receipt_file.fileno())
                    assert identity==(opened.st_dev,opened.st_ino,opened.st_size,opened.st_mtime_ns,opened.st_ctime_ns)
                    position=0
                    while position<len(raw):
                        count=receipt_file.readinto(raw[position:])
                        assert count is not None and count>0, "Incomplete original receipt snapshot"
                        position+=count
                    after=receipt_path.lstat()
                    after_open=os.fstat(receipt_file.fileno())
                    assert identity==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
                    assert identity==(after_open.st_dev,after_open.st_ino,after_open.st_size,after_open.st_mtime_ns,after_open.st_ctime_ns)
                receipt_input={"path":str(receipt_path),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
                # Encoding detection needs at most the original first four bytes.
                # The standard decoder consumes the buffer directly, without a
                # second full Python bytes allocation. Empty inputs stay empty.
                text=str(raw,json.detect_encoding(bytes(raw[:4])),"surrogatepass")
        v=json.loads(text,object_hook=share_strings)
        del text
    else:
        v,receipt_input=framed
    del framed, decoder, read_framed_receipt, shared_strings, share_strings, share_string
    assert v["schema"]=="pinkha.original-revision-bookmark-native-controller/1"
    assert v["agent_id"]==AGENT and v["conversation_id"]==CONVERSATION and v["run"]==RUN
    assert v["source"]==args.source and v["attempt"]==args.attempt and v["cohort"]=="baseline"
    assert v["controllerSHA256"]==CONTROLLER_SHA and v["specSHA256"]==SOURCE_SPEC_SHA
    assert v["allocationSHA256"]==args.allocation_plan_sha256
    assert v["controller_pid"]==p.pid and v["controller_pgid"]==p.pid
    assert v["workspace"]==str(WORK) and v["phase"]==str(PHASE)
    assert all(v[k]==0 for k in ("generatorInvocations","simulatorActions","deviceActions"))
    assert v["innerChildrenClosed"] is True and v["allActualChildrenClosed"] is True
    assert v["closure_pending"] is False and not v.get("terminalWriteError")
    assert isinstance(v["commands"],list)
    for item in v["commands"]:
        assert not item.get("launchIdentityUnknown")
        if not item.get("launchStarted"):continue
        assert item["parentReaped"] is True and item["signalAuthorityRetired"] is True
        assert item["closureVerified"] is True and not item.get("outputCloseErrors")
    r["innerReceipt"]=receipt_input
    if os.path.lexists(INNER_LEASE):
        lr=regular(INNER_LEASE,16*MIB);lv=json.loads(lr)
        assert lv["schema"]=="pinkha.revision-bookmark-native-lease/1"
        assert lv["agent_id"]==AGENT and lv["conversation_id"]==CONVERSATION and lv["run"]==RUN
        assert lv["workspace"]==str(WORK) and lv["source"]==args.source
        # The original producer updates phase to each actual owned child label.
        # Commands from admission precede lease creation; leased children are its suffix.
        lease_children=lv["owned_children"]; assert isinstance(lease_children,list)
        launched=[{"phase":item["label"],"pid":item["pid"],"pgid":item["pgid"]}
                  for item in v["commands"] if item.get("launchStarted") is True]
        assert lease_children==(launched[-len(lease_children):] if lease_children else [])
        assert lv["phase"]==(lease_children[-1]["phase"] if lease_children else args.attempt)
        assert lv["controllerSHA256"]==CONTROLLER_SHA and lv["specSHA256"]==SOURCE_SPEC_SHA
        assert lv["pid"]==p.pid and lv["pgid"]==p.pid
        assert lv["state"]=="finished" and lv["closure_pending"] is False
        assert lv["closure_state"]=="verified" and not lv.get("child_pid") and lv["exit"]==v["exit"]
        assert all(x.get("historicallyClosed") is True for x in lv["actual_children"])
        r["innerLease"]={"path":str(INNER_LEASE),"bytes":len(lr),"sha256":hashlib.sha256(lr).hexdigest(),"state":"finished"}
    else:
        assert v["exit"]!=0 and v["nativeDispatched"] is False and v["cacheReuseSafe"] is False
        r["innerLease"]={"path":str(INNER_LEASE),"absent":True,"nativeQualified":False}
    assert v["exit"]==p.returncode
    assert sha(CONTROLLER)==CONTROLLER_SHA and sha(SOURCE_SPEC)==SOURCE_SPEC_SHA
    assert sha(args.allocation_plan)==args.allocation_plan_sha256
    if v["exit"]==0:
        assert v["status"]=="ACTUAL_BOOKMARK15_PASS_ALL_CUSTODY_CLOSED"
        assert all(v[k] is True for k in ("sourceStable","dependenciesStable","custodyComplete","cacheReuseSafe","nativeAcceptance","originalRouteStable"))
        assert v["sourceInputCount"]==5 and v["sourceInputBytes"]==79977 and v["tests_run"]==15
        assert v["actualCases"]["passed"]==15 and v["actualCases"]["failed"]==0 and v["actualCases"]["complete15"] is True
        assert v["completeCustody"]["allMembersReadBack"] is True and v["completeCustody"]["liveTreesStable"] is True
        assert r["innerLease"]["state"]=="finished"
    r["nativeResult"]={k:v.get(k) for k in ("status","exit","sourceStable","dependenciesStable",
        "tests_run","nativeExit","nativeAcceptance","custodyComplete","cacheReuseSafe","actualCases","originalRouteStable","error")}
    r["originalChildClosureCount"]=sum(x.get("launchStarted") is True for x in v["commands"])
    return v

MODE='nestedFramedR5CompleteOriginalR3Receipt'
ORIGINAL_SOURCE_SHA='9ba38ed68b790d56149d214a639f562db46e68371035a2f66066f432dfe74ab6'
GOLDEN_RESULT='ada6d29824bb64d5e77c822cbe37eea2d87182a21cf1deedd27db2ca8821c1d9'
SOURCE_SPEC_SHA=args.spec_sha256
BEFORE_RECONCILE=int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
started=time.monotonic()
v=reconcile()
AFTER_RECONCILE=int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
elapsed=time.monotonic()-started
assert r["innerReceipt"]["sha256"]=="4bc2ecc939470c7bac1ac644cbf9feb20c8c176d36eb2db70a8d249d7394d580" and r["innerReceipt"]["bytes"]==2732244
assert r["innerLease"]["sha256"]=="5e914ba4d4563cc502111ca8940c4fd60ddd4a337aba8e11bd14479a70bebef0"
# Stream only control evidence hashing; full parsed value stays intact.
h=hashlib.sha256()
for chunk in json.JSONEncoder(sort_keys=True,separators=(",",":"),ensure_ascii=True).iterencode(v):h.update(chunk.encode())
fullValueSHA256=h.hexdigest()
assert fullValueSHA256=="5332c629a857b4df68b8d19dba91f89d31d6f44e2c6b203182b8150b993fc68c"
actual_result=hashlib.sha256()
for chunk in json.JSONEncoder(sort_keys=True,separators=(",",":"),ensure_ascii=True).iterencode(r):actual_result.update(chunk.encode())
normalized_result=dict(r)
normalized_result["innerReceipt"]={"path":str(ORIGINAL_PHASE/"receipt.json"),"bytes":2623473,"sha256":"987b059c15b805304871695ec6d196c67dc8a046abf0513985f6e11bd5dec375"}
hr=hashlib.sha256()
for chunk in json.JSONEncoder(sort_keys=True,separators=(",",":"),ensure_ascii=True).iterencode(normalized_result):hr.update(chunk.encode())
assert hr.hexdigest()==GOLDEN_RESULT
assert v["tests_run"]==15 and r["originalChildClosureCount"]==11
print(json.dumps({"schema":"pinkha.original-mac-reconcile-memory-observation/1","mode":MODE,"originalSourceSHA256":ORIGINAL_SOURCE_SHA,"pid":os.getpid(),"pgid":os.getpgrp(),"host":socket.gethostname(),"uid":os.getuid(),"python":sys.executable,"version":sys.version,"afterOriginal15ImportsMaxRSSBytes":AFTER_IMPORTS,"beforeCompleteOriginalReconcileMaxRSSBytes":BEFORE_RECONCILE,"afterCompleteOriginalReconcileMaxRSSBytes":AFTER_RECONCILE,"afterControlEvidenceDigestMaxRSSBytes":int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),"reconcileSeconds":elapsed,"completeValueSHA256":fullValueSHA256,"completeSupervisorResultAfterOnlyReceiptProvenanceNormalizationSHA256":hr.hexdigest(),"actualCompleteSupervisorResultSHA256":actual_result.hexdigest(),"actualReceiptInput":r["innerReceipt"],"controlOnlyPhasePathBinding":True,"allOriginalGuardsInsideReconcilePassed":True,"nativeOriginalExitRetained":v["exit"],"inputOriginalTestsRetained":v["tests_run"],"inputOriginalChildrenRetained":r["originalChildClosureCount"],"actualNewNativeInvocations":0,"actualModuleOrControllerExecuted":False,"actualWholeSupervisor24MiBQualification":False,"reconcileObservationBelow24MiB":AFTER_RECONCILE<=24*MIB,"MacFileWrites":0,"signalsToOtherProcesses":0,"childrenSpawned":0,"scope":"Exact original15 imports, argparse and sha/regular/R5 reconcile on complete original values in own nested-framed file. Only control PHASE physical receipt path redirects; historical phase and other inputs unchanged. Not whole-supervisor or Native acceptance."}),flush=True)
