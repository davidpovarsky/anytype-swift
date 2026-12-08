#!/usr/bin/env python3
"""One strict-SSH original TaskStream baseline, only after an explicit exact Root grant."""
import argparse,base64,datetime,hashlib,json,os,re,resource,shlex,shutil,signal,socket,stat,subprocess,sys,time,traceback
from pathlib import Path
BASE=Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
TRANSPORT_ROOT=BASE/"task-stream-completion-preclaim/native-outer-r8-current-engine-work5"
SOURCE_ROOT=BASE/"task-stream-completion-preclaim/native-controller-r9-current-engine-work5"
CONTROL_ROOT="/Users/m1/builds/pinkha-next-task-stream-controls-255b921a"
WORK="/Users/m1/builds/pinkha-next-task-stream-completion-r5-255b921a"
AGENT="agent-e5f3e53795564c35a8d9e0db3f7368b4"
CONVERSATION="conv-255b921ab603498188a57fe1ea49dfdb"
RUN="chat-3c33b21eeb3f4aae90058dc1f3074308"
ROOT_AGENT="agent-47d24eb4e77347f6a89ad79ed46edd17"
HOST="109bcd84-6a7a-475f-9c53-0cf427912d04"
SOURCE="808c5075ab260a57844ba2c5127c7e1299ec9ffe"
CONTROLLER_SHA="1b2688080219285e079aabfaa656fe4378cedec7a19e885e1b1d22923bbc5bba"
NATIVE_SPEC_SHA="be63a09e725a062067c4a4e4acd3268888c6fd51a84a5ab1652445d2d41c438d"
SUPERVISOR_SHA="35d938923094d3f222321413f29fb1e96d05349aa14a09ff123fbb845be8d1ff"
BOOTSTRAP_SHA="9df7e3f0dd37331c6f1a4cd6ec478ad628e17946f609889882a7f0fb2b2193de"
CANCEL_SHA="f705c04a92d4cd82dbab4049293688a3837c7cf6ff59b3c021b8ce104bc7dc22"
SNAPSHOT_SHA="06663bcd0c81e0422db927f9ab727da76e79a68f57cae1779abc52bf8ea8971a"
MIB=1024**2
HANDLED={signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM}
START=time.monotonic()
HARD=START+1350
cancelled=None
children=[]
retired={}
handles={}
launch=None
cancel_attempted=False
remote_snapshot=None
code=125
a=argparse.ArgumentParser()
a.add_argument("--launch-spec",required=True)
a.add_argument("--launch-spec-sha256",required=True)
a.add_argument("--expected-launcher-sha256",required=True)
args=a.parse_args()
assert socket.gethostname()=="development-server" and os.getuid()==os.geteuid()==0
for value in (args.launch_spec_sha256,args.expected_launcher_sha256):assert re.fullmatch("[a-f0-9]{64}",value)


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def plain(path,limit):
    path=Path(path);before=path.lstat()
    assert stat.S_ISREG(before.st_mode) and not path.is_symlink() and path.resolve()==path
    assert before.st_uid==0 and before.st_size<=limit
    raw=path.read_bytes();after=path.lstat()
    assert (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns)==(
        after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
    return raw

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def put(path,value):
    path=Path(path);temp=path.with_name(path.name+".next-"+str(os.getpid()))
    with temp.open("x") as f:
        json.dump(value,f,sort_keys=True,indent=2);f.write("\n");f.flush();os.fsync(f.fileno())
    os.replace(temp,path)

def save():
    put(attempt_root/"receipt.json",r)

def absent(pid,group=False):
    try:
        (os.killpg if group else os.kill)(pid,0);return False
    except ProcessLookupError:return True
    except PermissionError:return False

def on_signal(number,frame):
    global cancelled
    if cancelled is None:cancelled=int(number)
    r.setdefault("signals",[]).append({"signal":int(number),"at":now()})

def ssh_argv(code_string):
    return ["sudo","-n","-u","ubuntu","-H","ssh","-T","-o","BatchMode=yes",
            "-o","StrictHostKeyChecking=yes","-o","ConnectTimeout=6","scaleway-mac",
            shlex.join(["/usr/bin/python3","-c",code_string])]

def start(label,argv,stdin_path=None):
    global launch
    assert re.fullmatch("[a-z0-9-]+",label) and time.monotonic()<HARD
    row={"label":label,"argv":argv,"started":now(),"launchStarted":False}
    r["commands"].append(row);save()
    out=err=None;p=None;input_stream=None
    previous=signal.pthread_sigmask(signal.SIG_BLOCK,HANDLED)
    try:
        out=(attempt_root/(label+".stdout")).open("xb")
        err=(attempt_root/(label+".stderr")).open("xb")
        if label=="one-native-launch" and cancelled is not None:
            raise InterruptedError("Cancellation recorded before source launch registration")
        if stdin_path is not None:
            if label=="one-native-launch":
                assert Path(stdin_path)==payload_path
                expected_input_bytes=len(payload_raw)
            else:
                assert label in ("cooperative-cancel","actual-remote-closure")
                item=r["fileBackedInputs"][label]
                assert Path(stdin_path)==attempt_root/(label+"-input.py")==Path(item["path"])
                expected_input_raw=plain(stdin_path,2*MIB)
                assert len(expected_input_raw)==item["bytes"] and digest(expected_input_raw)==item["sha256"]
                expected_input_bytes=len(expected_input_raw)
            fd=os.open(stdin_path,os.O_RDONLY|os.O_NOFOLLOW)
            input_stream=os.fdopen(fd,"rb")
            st=os.fstat(fd)
            assert stat.S_ISREG(st.st_mode) and st.st_uid==0 and st.st_size==expected_input_bytes
            if label!="one-native-launch":
                assert input_stream.read(2*MIB+1)==expected_input_raw
                after=os.fstat(fd);path_after=Path(stdin_path).lstat()
                fields=lambda value:(value.st_dev,value.st_ino,value.st_mode,value.st_uid,value.st_gid,
                    value.st_nlink,value.st_size,value.st_mtime_ns,value.st_ctime_ns)
                assert fields(st)==fields(after)==fields(path_after)
                input_stream.seek(0)
        inherited=sorted(int(x) for x in previous)
        envelope=("import os,signal,sys;signal.pthread_sigmask(signal.SIG_SETMASK,"
                  +repr(inherited)+");os.execvpe(sys.argv[1],sys.argv[1:],os.environ)")
        row["launchStarted"]=True
        p=subprocess.Popen([sys.executable,"-c",envelope,*argv],stdin=input_stream if input_stream is not None else subprocess.DEVNULL,
            stdout=out,stderr=err,start_new_session=True)
        children.append((label,p));handles[id(p)]=(out,err,row)
        if label=="one-native-launch":launch=p
        row.update(pid=p.pid,pgid=p.pid,samePIDExecEnvelope=True,inheritedMask=inherited)
        save()
        return p
    except BaseException as error:
        row["launchError"]=repr(error)
        if p is None:
            row["launchIdentityUnknown"]=row["launchStarted"]
            for f in (out,err):
                if f is not None:f.close()
        save()
        raise
    finally:
        try:
            if input_stream is not None:input_stream.close()
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK,previous)

def reap(p):
    if id(p) in retired:return True
    previous=signal.pthread_sigmask(signal.SIG_BLOCK,HANDLED)
    try:
        pid,status,usage=os.wait4(p.pid,os.WNOHANG)
        assert pid in (0,p.pid)
        if not pid:return False
        p.returncode=os.waitstatus_to_exitcode(status)
        v={"pid":p.pid,"pgid":p.pid,"exit":p.returncode,"waitStatus":status,
           "parentReaped":True,"signalAuthorityRetired":True,
           "childMaxRSSBytes":int(usage.ru_maxrss)*1024,"retiredAt":now(),
           "pidAbsent":absent(p.pid),"groupAbsent":absent(p.pid,True)}
        v["closureVerified"]=v["pidAbsent"] and v["groupAbsent"]
        retired[id(p)]=v;handles[id(p)][2].update(v)
        return True
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK,previous)

def observe(p):
    v=retired.get(id(p))
    numeric={"pidAbsent":absent(p.pid),"groupAbsent":absent(p.pid,True),"reacquiresOwnership":False}
    if v is None:return {"pid":p.pid,"pgid":p.pid,"parentReaped":False,"signalAuthorityRetired":False,**numeric}
    if not v["closureVerified"] and numeric["pidAbsent"] and numeric["groupAbsent"]:
        v.update(pidAbsent=True,groupAbsent=True,closureVerified=True,closureVerifiedAt=now())
    return {**v,"currentNumericObservation":numeric}

def wait_until(p,end,react_to_cancel=False):
    while time.monotonic()<min(end,HARD):
        if reap(p):return True
        if react_to_cancel and cancelled is not None:return False
        out,err,row=handles[id(p)]
        if sum((attempt_root/(row["label"]+suffix)).stat().st_size for suffix in (".stdout",".stderr"))>16*MIB:
            row["outputBudgetExceeded"]=True
            return False
        time.sleep(0.1)
    return False

def stop_local(p):
    # Only local actual SSH processes are signalled, never remote receipt IDs.
    for number,grace in ((signal.SIGTERM,3),(signal.SIGKILL,6)):
        if id(p) in retired or time.monotonic()>=HARD:break
        try:os.killpg(p.pid,number)
        except ProcessLookupError:pass
        handles[id(p)][2].setdefault("cleanupSignals",[]).append(int(number))
        if wait_until(p,time.monotonic()+grace):break
    return observe(p)

def finish_local(p):
    out,err,row=handles[id(p)]
    if row.get("outputHandlesClosed") is True:
        row.update(observe(p));return row
    errors=[]
    for f in (out,err):
        try:f.close()
        except BaseException as error:errors.append(repr(error))
    row.update(observe(p));row["finished"]=now();row["outputCloseErrors"]=errors
    row["outputHandlesClosed"]=not errors
    for kind in ("stdout","stderr"):
        path=attempt_root/(row["label"]+"."+kind)
        raw=plain(path,16*MIB)
        row[kind+"Bytes"]=len(raw);row[kind+"SHA256"]=digest(raw)
    save()
    return row

def run_small(label,code_string,seconds=45):
    assert label in ("cooperative-cancel","actual-remote-closure")
    raw=code_string.encode();assert len(raw)<=2*MIB
    input_path=attempt_root/(label+"-input.py")
    with input_path.open("xb") as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
    assert plain(input_path,2*MIB)==raw
    entry=("import sys,hashlib,signal;signal.alarm(20);b=sys.stdin.buffer.read(2097153);assert len(b)=="
           +str(len(raw))+" and hashlib.sha256(b).hexdigest()=="+repr(digest(raw))
           +";exec(compile(b,"+repr("<task-stream-file-backed-"+label+">")+",'exec'))")
    argv=ssh_argv(entry);assert len(argv[-1].encode())<4096
    r.setdefault("fileBackedInputs",{})[label]={"path":str(input_path),"bytes":len(raw),
        "sha256":digest(raw),"remoteArgumentBytes":len(argv[-1].encode()),"deadlineSeconds":20}
    save()
    child=start(label,argv,input_path)
    try:
        if not wait_until(child,time.monotonic()+seconds):
            raise TimeoutError("Finite owned "+label)
    finally:
        if id(child) not in retired:stop_local(child)
        row=finish_local(child)
    assert row["parentReaped"] and row["pidAbsent"] and row["groupAbsent"] and not row["outputCloseErrors"]
    assert row["exit"]==0
    return json.loads((attempt_root/(label+".stdout")).read_bytes())

def remote(code_string):
    return "import json\nCFG=json.loads("+repr(json.dumps(CFG,sort_keys=True))+")\n"+code_string

def request_cancel():
    global cancel_attempted
    if cancel_attempted:return
    cancel_attempted=True
    r["cooperativeCancellationRequestStarted"]=now();save()
    r["cooperativeCancellationRequest"]=run_small("cooperative-cancel",remote(CANCEL_CODE))
    save()

def read_snapshot():
    v=run_small("actual-remote-closure",remote(SNAPSHOT_CODE))
    assert v["schema"]=="pinkha.task-stream-native-remote-closure-snapshot/1" and v["signalsSent"] is False
    r["remoteSnapshot"]=v;save()
    return v


assert digest(plain(__file__,256*1024))==args.expected_launcher_sha256
specpath=Path(args.launch_spec);assert specpath.parent==TRANSPORT_ROOT
raw=plain(specpath,MIB);assert digest(raw)==args.launch_spec_sha256
spec=json.loads(raw)
assert spec["schema"]=="pinkha.task-stream-native-launch-spec/1"
assert spec["status"]=="ROOT_ALLOCATED_ONE_ORIGINAL_BASELINE"
for key,value in {"root_agent_id":ROOT_AGENT,"agent_id":AGENT,"conversation_id":CONVERSATION,"run":RUN,
       "host":HOST,"workspace":WORK,"source":SOURCE,"controllerSHA256":CONTROLLER_SHA,
       "nativeSpecSHA256":NATIVE_SPEC_SHA,"supervisorSHA256":SUPERVISOR_SHA,"bootstrapSHA256":BOOTSTRAP_SHA,
       "cancelReaderSHA256":CANCEL_SHA,"closureReaderSHA256":SNAPSHOT_SHA,
       "launcherSHA256":args.expected_launcher_sha256}.items():assert spec[key]==value,key
assert spec["rootAuthorizationReference"]
assert re.fullmatch("baseline-r5-20261208-0700",spec["attempt"])
control=CONTROL_ROOT+"/native-r5";assert spec["control"]==control
assert spec["nativeDiskBytes"]==2*1024**3 and spec["nativeMemoryBytes"]==1536*MIB
assert spec["sourceDiskBytes"]==64*MIB and spec["sourceMemoryBytes"]==256*MIB
assert spec["outerTotalSeconds"]==1350 and spec["candidateAuthorized"] is False
allocation_path=Path(spec["allocationGCPPath"]);assert allocation_path.parent==TRANSPORT_ROOT
allocation_raw=plain(allocation_path,MIB);assert digest(allocation_raw)==spec["allocationSHA256"]
allocation=json.loads(allocation_raw)
assert allocation["schema"]=="pinkha.task-stream-root-native-allocation/1"
assert allocation["authorized"] is True and allocation["attempts"]==1
for key,value in {"root_agent_id":ROOT_AGENT,"agent_id":AGENT,"conversation_id":CONVERSATION,"run":RUN,
        "host":HOST,"source":SOURCE,"attempt":spec["attempt"],"controllerSHA256":CONTROLLER_SHA,
        "specSHA256":NATIVE_SPEC_SHA,"supervisorSHA256":SUPERVISOR_SHA,
        "rootAuthorizationReference":spec["rootAuthorizationReference"],
        "nativeDiskBytes":2*1024**3,"nativeMemoryBytes":1536*MIB,"cohort":"baseline","methods":13}.items():
    assert allocation[key]==value,key
assert allocation["candidateAuthorized"] is False
expected_reviews={"bootstrap-refusal":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-completion-preclaim/baseline-r3-bootstrap-refusal-custody-r1/complete-custody-proof.json","sha256":"0b519b392b44b1a784360d8f1b3f966f5632f3c1d0df77923177bb7cfc8f54c9"},"bootstrap-refusal-root-disposition":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-completion-preclaim/baseline-r3-bootstrap-refusal-custody-r1/root-bootstrap-refusal-disposition-r1.json","sha256":"39af6c4432b87fe1cad6d7787b2cb1e3266ebb024983465425837e65812f0ba2"},"control-refusal":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-completion-preclaim/baseline-r2-control-refusal-custody-r1/complete-control-only-custody-proof.json","sha256":"8026184cd4db4ab0e349a0ac3184ba2e56f6e29dd3d070de0b1d12f83ac0a236"},"control-refusal-root-disposition":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-completion-preclaim/baseline-r2-control-refusal-custody-r1/root-control-only-refusal-disposition-r1.json","sha256":"16753195176c7d0407ae700a10a3043747dab96810cf54b0a0f9203849a45a46"},"controller":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-completion-preclaim/native-controller-r9-current-engine-work5/root-controller-source-review-r9.json","sha256":"d870b78bbef91b505b0da1aedc6afccb2b92ac66f5f2635ae54d1febec87087f"},"current-engine-source-succession":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-completion-preclaim/root-current-engine-original-taskstream-source-continuation-20261208-r1.json","sha256":"fb94363bf087bf38d4f259574a226d031dec4d5863e903aa99924eaaeef7da8c"},"current-held-peer-envelopes":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/current-native-role-dispositions-20261208-0724-r1/root-current-held-role-floor-with-atomic-candidate-r6-r1.json","sha256":"e435fa5d80e40bc2132bffec7fa849a527b54dd5ba4acd93e01e51213149e602"},"current-outer":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-completion-preclaim/native-outer-r8-current-engine-work5/root-whole-original-outer-source-review-r8.json","sha256":"e3c2bd503658160c26ede9fbf6d9860fb8a6e615c75775d9b9ab7006f0405eb0"},"disk-refusal":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-completion-preclaim/baseline-r3-disk-refusal-custody-r1/complete-custody-proof.json","sha256":"7def5293ecf059aff75fbec48dd32d50b9d14ffc24bb46ff45f57217db56e153"},"disk-refusal-observer":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-completion-preclaim/baseline-r3-disk-refusal-custody-r1/independent-closure/stdout.json","sha256":"0f1320570ac5bb98340a9b3ba20c353182ffaae879a44ac3f5677a4e1dd1915a"},"disk-refusal-root-disposition":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-completion-preclaim/baseline-r3-disk-refusal-custody-r1/root-disk-refusal-actual-disposition-r1.json","sha256":"d950143a702fb221b1c2e3b6fb7df33a975c5b7bc44853feed3f56b02b1937fc"},"executed-controller":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-completion-preclaim/native-controller-r6-final-r3-bindings/root-controller-source-review-r6.json","sha256":"2ff0db1d1fb5dc7c2b33ac49a64f014c41514f9e9c1d8ae6874f3ad02e0f4d90"},"original-fixture":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-research-fixture-review-r1.json","sha256":"8da6992d259654237960011fbc263d47392a7718321e3be3770e58c20c99b498"},"original-source":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-root-source-review-r1.json","sha256":"b15b92af8197fa210f440e72187c5c6d028c449f5604204ee05b72d38a0f2ee7"},"owned-alternates-peer":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/research-task-stream-owned-alternates-child-review-r1.json","sha256":"ae1c9c036d907e9b19e759779bf878d834d2a3f6837288a2c766d455483b543a"},"owned-alternates-root-function":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-completion-preclaim/native-controller-r7-owned-swiftpm-alternates-proposal/root-function-source-review-r1.json","sha256":"5f370c6e169bae39871a5dd3028d9256fe2b6b9ab73f6db63e86980e130d8cba"},"package":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-research-package-review-r2.json","sha256":"bc637ed208cab0170138e7e8f6a1e1839660eb077a0189d5f99aca556fd068e1"},"pdf-current-source-release":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-numbered-root-root-intake-proposal-r1/independent-closure-r1/root-actual-intake-disposition-r1.json","sha256":"08b474e7eca33ea0d8a93e7057c9cb21fcc4bc5d42aa06f73c95e0eacd5f8e50"},"research-current-source-release":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/excerpt-find-preclaim/root-verifier-proposal-r1/root-acceptance-disposition-r1.json","sha256":"59d703243540240e912a8aa273884b8b963626df33dcc4a8676253405d860766"},"resolved-failure-current-provenance":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-completion-preclaim/baseline-r3-resolve-only-observation-r2/current-private-alternates-r1/independent-closure/stdout.json","sha256":"3a555d6b6d2b544755bd5da48a9a66fb2c8d2a952ce32ca724d8945633e10411"},"resolved-failure-current-transport":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-completion-preclaim/baseline-r3-resolve-only-observation-r2/current-private-alternates-r1/independent-closure/transport.json","sha256":"154023c7dd291b1bad97430ab6b84fe9c3f50d158ad5cff3e68bfc48a1be0d87"},"resolved-failure-public-readback":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-completion-preclaim/baseline-r3-resolve-only-observation-r2/publication/public-full-readback-r1.json","sha256":"648cb07a0bf13d935a1dd3c9183f7ab92d11a023d963d9a913ff033888fc992e"},"resolved-failure-root-disposition":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-completion-preclaim/baseline-r3-resolve-only-observation-r2/root-actual-disposition-r1.json","sha256":"21159fbce31b8b88dd68663bf5a549633618f4b685d4fb73b6b776812961e1a4"},"resolved-failure-root-verification":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-completion-preclaim/baseline-r3-resolve-only-observation-r2/root-independent-archive-verification-r2.json","sha256":"01fa0d0b6ecf656430a4037bed6e3eed3d6d410c6c9cb5519da83a6d3c899659"}}
assert spec["reviewInputs"]==expected_reviews
for name,item in expected_reviews.items():assert digest(plain(item["path"],MIB))==item["sha256"],name
route_path=TRANSPORT_ROOT/"existing-ubuntu-mac1-route-r3.json"
assert digest(plain(route_path,MIB))=="5ba9690482f939e520bf5a03bb172ff6c5772441ad7aaa91d5035a6c8a0ad3b4"
route=json.loads(plain(route_path,MIB))
assert route["status"]=="ACTUAL_PRIOR_AUTHORIZED_UBUNTU_MAC1_ROUTE_BOUND"
assert route["values"]["user"]==["m1"] and route["values"]["hostname"]==["100.76.237.57"]
assert spec["routeBindingSHA256"]=="5ba9690482f939e520bf5a03bb172ff6c5772441ad7aaa91d5035a6c8a0ad3b4"
for item in route["configurationFiles"]:
    path=Path(item["path"]); st=path.lstat()
    assert stat.S_ISREG(st.st_mode) and not path.is_symlink() and path.resolve()==path
    assert st.st_uid==item["uid"] and st.st_size==item["bytes"] and st.st_size<=MIB
    configuration_raw=path.read_bytes()
    after=path.lstat()
    assert (st.st_dev,st.st_ino,st.st_mode,st.st_uid,st.st_gid,st.st_nlink,st.st_size,st.st_mtime_ns,st.st_ctime_ns)==(
        after.st_dev,after.st_ino,after.st_mode,after.st_uid,after.st_gid,after.st_nlink,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
    assert digest(configuration_raw)==item["sha256"], "Existing authorized SSH configuration changed"
bootstrap_code=plain(TRANSPORT_ROOT/"control_bootstrap.py",64*1024).decode()
CANCEL_CODE=plain(TRANSPORT_ROOT/"cancel_native.py",64*1024).decode()
SNAPSHOT_CODE=plain(TRANSPORT_ROOT/"read_native_closure.py",64*1024).decode()
assert digest(bootstrap_code.encode())==BOOTSTRAP_SHA
assert digest(CANCEL_CODE.encode())==CANCEL_SHA and digest(SNAPSHOT_CODE.encode())==SNAPSHOT_SHA
native_spec_raw=plain(TRANSPORT_ROOT/"native-spec.execution-bound.json",MIB)
assert digest(native_spec_raw)==NATIVE_SPEC_SHA
native_spec=json.loads(native_spec_raw);assert native_spec["attempt"]==spec["attempt"]
fixed_inputs={
    "run_original_task_stream_baseline.py":(SOURCE_ROOT/"run_original_task_stream_baseline.py",CONTROLLER_SHA),
    "native-spec.json":(TRANSPORT_ROOT/"native-spec.execution-bound.json",NATIVE_SPEC_SHA),
    "remote_supervisor.py":(TRANSPORT_ROOT/"remote_supervisor.py",SUPERVISOR_SHA)}
for row in native_spec["inputs"]:
    name=row["path"];assert not Path(name).is_absolute() and ".." not in Path(name).parts
    fixed_inputs["inputs/"+name]=(SOURCE_ROOT/"inputs"/name,row["sha256"])
assert len(fixed_inputs)==35
payload_files={}
for name,(path,expected) in fixed_inputs.items():
    data=plain(path,MIB);assert digest(data)==expected,name
    payload_files[name]={"bytes":len(data),"sha256":expected,"base64":base64.b64encode(data).decode()}
payload_files["root-allocation.json"]={"bytes":len(allocation_raw),"sha256":spec["allocationSHA256"],"base64":base64.b64encode(allocation_raw).decode()}
assert len(payload_files)==36 and sum(x["bytes"] for x in payload_files.values())<=MIB
payload={"schema":"pinkha.task-stream-native-control-payload/1","agent_id":AGENT,"conversation_id":CONVERSATION,
         "run":RUN,"source":SOURCE,"attempt":spec["attempt"],"files":payload_files}
payload_raw=(json.dumps(payload,sort_keys=True)+"\n").encode();assert len(payload_raw)<=2*MIB
parent=BASE/"task-stream-native-execution"
assert BASE.is_dir() and BASE.resolve()==BASE and BASE.stat().st_uid==0
if not os.path.lexists(parent):parent.mkdir(mode=0o700)
assert parent.is_dir() and not parent.is_symlink() and parent.resolve()==parent and parent.stat().st_uid==0
attempt_root=parent/spec["attempt"];assert not os.path.lexists(attempt_root)
assert shutil.disk_usage(BASE).free>64*MIB
attempt_root.mkdir(mode=0o700)
payload_path=attempt_root/"control-payload.json"
with payload_path.open("xb") as handle:handle.write(payload_raw);handle.flush();os.fsync(handle.fileno())
r={"schema":"pinkha.task-stream-native-gcp-launch/1","agent_id":AGENT,"conversation_id":CONVERSATION,"run":RUN,
   "specSHA256":args.launch_spec_sha256,"launcherSHA256":args.expected_launcher_sha256,
   "source":SOURCE,"attempt":spec["attempt"],"phase":"original-baseline13","started":now(),
   "status":"PREPARING_ONE_EXACT_NATIVE_LAUNCH","commands":[],"automaticRetry":False,
   "nativeTestsByGCP":0,"generatorInvocations":0,"compilerCommands":0,"deviceActions":0,
   "GCPBudget":{"diskBytes":64*MIB,"memoryBytes":256*MIB},"remoteSignalsFromReceiptIDs":False,
   "payload":{"path":str(payload_path),"bytes":len(payload_raw),"sha256":digest(payload_raw)},
   "inputIdentities":{name:{"bytes":value["bytes"],"sha256":value["sha256"]} for name,value in payload_files.items()},
   "reviewInputs":expected_reviews,"routeBindingSHA256":spec["routeBindingSHA256"]}
CFG={**spec,"agent":AGENT,"conversation":CONVERSATION,"run":RUN,
     "allocationRecord":allocation,"allocationRaw":allocation_raw.decode(),
     "payloadSHA256":digest(payload_raw),"fileIdentities":r["inputIdentities"]}



for number in HANDLED:signal.signal(number,on_signal)
signal.setitimer(signal.ITIMER_REAL,max(0.01,HARD-time.monotonic()))
save()
try:
    if cancelled is not None:raise InterruptedError("Cancelled before exact native SSH launch")
    launch=start("one-native-launch",ssh_argv(remote(bootstrap_code)),payload_path)
    r["status"]="ONE_ACTUAL_NATIVE_SSH_LAUNCH_IN_PROGRESS";save()
    if not wait_until(launch,START+1160,True):
        r["cooperativeReason"]="signal/output bound/deadline"
        request_cancel()
        wait_until(launch,min(HARD-60,time.monotonic()+110))
except BaseException as error:
    r["error"]={"type":type(error).__name__,"message":str(error),"traceback":traceback.format_exc()}
finally:
    signal.setitimer(signal.ITIMER_REAL,0)
    if launch is not None and id(launch) not in retired:
        try:
            request_cancel()
            wait_until(launch,min(HARD-60,time.monotonic()+110))
        except BaseException as error:r["cancelRequestError"]=repr(error)
        if id(launch) not in retired:
            r["localSSHClosureAfterCooperativeGrace"]=stop_local(launch)
    if launch is not None:
        try:finish_local(launch)
        except BaseException as error:r["launchOutputRetentionError"]={"type":type(error).__name__,"message":str(error)}
        try:
            if observe(launch).get("closureVerified") is True:
                boot=[]
                for line in plain(attempt_root/"one-native-launch.stdout",16*MIB).decode().splitlines():
                    try:item=json.loads(line)
                    except json.JSONDecodeError:continue
                    if isinstance(item,dict) and "bootstrap" in item:boot.append(item["bootstrap"])
                assert len(boot)<=1
                if boot:CFG["actualBootstrapOutput"]=boot[0]
                remote_snapshot=read_snapshot()
        except BaseException as error:
            r["remoteClosureReadError"]={"type":type(error).__name__,"message":str(error),"traceback":traceback.format_exc()}
    for label,p in children:
        try:
            if id(p) not in retired:stop_local(p)
        except BaseException as error:r.setdefault("localCleanupErrors",[]).append({"label":label,"cleanup":repr(error)})
        finally:
            try:finish_local(p)
            except BaseException as error:r.setdefault("localCleanupErrors",[]).append({"label":label,"retention":repr(error)})
    closed=[observe(p) for label,p in children]
    all_local=not any(x.get("launchIdentityUnknown") for x in r["commands"]) and all(
        x["parentReaped"] and x["signalAuthorityRetired"] and x["pidAbsent"] and x["groupAbsent"] for x in closed)
    all_local=all_local and all(handles[id(p)][2].get("outputHandlesClosed") is True for label,p in children)
    all_remote=bool(launch is not None and remote_snapshot and remote_snapshot.get("allOriginalProcessesClosed") is True)
    if launch is None:r["remoteNoLaunchUnproved"]="No remote closure inferred without an actual launch handle"
    r.update(localClosure=closed,allLocalProcessesClosed=all_local,allRemoteProcessesClosed=all_remote)
    if all_local and all_remote:
        r["rawSSHExit"]=launch.returncode;r["supervisorExit"]=remote_snapshot["supervisorExit"]
        if (launch.returncode==remote_snapshot["supervisorExit"] and not r.get("error")
                and not r.get("launchOutputRetentionError") and not r.get("localCleanupErrors")):
            code=launch.returncode if 0<=launch.returncode<125 else (125 if launch.returncode==125 else 1)
        else:code=1
        if code==0 and remote_snapshot.get("nativeQualified") is not True:code=1
        r["status"]="ACTUAL_BASELINE_RESULT_AND_BOTH_HOST_CLOSURES_RETAINED"
    else:code=125;r["status"]="CLOSURE_PENDING_NO_RETRY"
    own_rss=int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)*1024
    child_rss=int(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)*1024
    allocated=sum(p.lstat().st_blocks*512 for p in attempt_root.rglob("*"))
    r.update(kernelSelfMaxRSSBytes=own_rss,kernelLargestReapedChildMaxRSSBytes=child_rss,
        actualOwnedAllocatedBytes=allocated,finalReceiptAllowanceBytes=MIB,
        rssBoundary="Linux kernel high-water observations; conservative sum is not a sampled simultaneous physical peak")
    if own_rss+child_rss>256*MIB or allocated+MIB>64*MIB:
        r["actualSourceBudgetExceeded"]=True
        if code==0:code=1
    r.update(exitCode=code,finished=now(),state="finished" if all_local and all_remote else "running",
             closure_pending=not(all_local and all_remote),nativeResult=remote_snapshot.get("nativeResult") if remote_snapshot else None)
    save()
    print(json.dumps({"status":r["status"],"exitCode":code,"receipt":str(attempt_root/"receipt.json"),
        "allLocalProcessesClosed":all_local,"allRemoteProcessesClosed":all_remote,
        "nativeResult":r.get("nativeResult"),"error":r.get("error"),"remoteClosureReadError":r.get("remoteClosureReadError")}),flush=True)
sys.exit(code)
