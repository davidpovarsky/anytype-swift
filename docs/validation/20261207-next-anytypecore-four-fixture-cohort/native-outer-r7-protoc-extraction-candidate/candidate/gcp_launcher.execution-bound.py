#!/usr/bin/env python3
"""One strict-SSH original AnytypeCore Core40 candidate, only after an explicit exact Root grant."""
import argparse,base64,datetime,hashlib,json,os,re,resource,shlex,shutil,signal,socket,stat,subprocess,sys,time,traceback
from pathlib import Path
BASE=Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
TRANSPORT_ROOT=BASE/"anytypecore-four-fixture-cohort-preclaim/native-outer-r7-protoc-extraction-candidate/candidate"
SOURCE_ROOT=BASE/"anytypecore-four-fixture-cohort-preclaim/native-controller-r6-protoc-extraction-candidate"
CONTROL_ROOT="/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a"
WORK="/Users/m1/builds/pinkha-next-anytypecore-cohort40-candidate-r5-255b921a"
AGENT="agent-e5f3e53795564c35a8d9e0db3f7368b4"
CONVERSATION="conv-255b921ab603498188a57fe1ea49dfdb"
RUN="chat-3c33b21eeb3f4aae90058dc1f3074308"
ROOT_AGENT="agent-47d24eb4e77347f6a89ad79ed46edd17"
HOST="109bcd84-6a7a-475f-9c53-0cf427912d04"
SOURCE="0af837576d9632f208adab56ce87892be64113cc"
CONTROLLER_SHA="bf0eedac2c50d5d75503c46a0ad8836dd8d1df27fd1a1222f9d9d5166cd55db8"
NATIVE_SPEC_SHA="261fb15736593db29289111f759d1ec908fd508102f273cb248e8c8acc557763"
SUPERVISOR_SHA="935c5898dd70b6e272e9dfb24c132c2b5996320ea4c20fbf5710721369275125"
BOOTSTRAP_SHA="37927748d624311482e0f9e28b89b1179486d56388b92c2776cbe5c8f79c1203"
CANCEL_SHA="e60a65bbc763a738b9efda51259c97ab5e5b1f02059e8db2264357fd56032391"
SNAPSHOT_SHA="4a619679ce48062b653c258e8ba332a35c50c9c4a2188780d36e422d32824a89"
MIB=1024**2
HANDLED={signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM}
START=time.monotonic()
HARD=START+2640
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
           +";exec(compile(b,"+repr("<anytypecore-cohort40-file-backed-"+label+">")+",'exec'))")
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
    assert v["schema"]=="pinkha.anytypecore-cohort40-native-remote-closure-snapshot/1" and v["signalsSent"] is False
    r["remoteSnapshot"]=v;save()
    return v


assert digest(plain(__file__,256*1024))==args.expected_launcher_sha256
specpath=Path(args.launch_spec);assert specpath.parent==TRANSPORT_ROOT
raw=plain(specpath,MIB);assert digest(raw)==args.launch_spec_sha256
spec=json.loads(raw)
assert spec["schema"]=="pinkha.anytypecore-cohort40-native-launch-spec/1"
assert spec["status"]=="ROOT_ALLOCATED_ONE_ORIGINAL_CORE40_CANDIDATE"
for key,value in {"root_agent_id":ROOT_AGENT,"agent_id":AGENT,"conversation_id":CONVERSATION,"run":RUN,
       "host":HOST,"workspace":WORK,"source":SOURCE,"controllerSHA256":CONTROLLER_SHA,
       "nativeSpecSHA256":NATIVE_SPEC_SHA,"supervisorSHA256":SUPERVISOR_SHA,"bootstrapSHA256":BOOTSTRAP_SHA,
       "cancelReaderSHA256":CANCEL_SHA,"closureReaderSHA256":SNAPSHOT_SHA,
       "launcherSHA256":args.expected_launcher_sha256}.items():assert spec[key]==value,key
assert re.fullmatch("[a-f0-9]{64}",spec["rootAuthorizationReference"])
assert re.fullmatch("[a-f0-9]{64}",spec["rootSourceReviewSHA256"])
assert re.fullmatch("core40-candidate-r5-20261208",spec["attempt"])
control=CONTROL_ROOT+"/candidate-r5";assert spec["control"]==control
assert spec["nativeDiskBytes"]==5*1024**3//2 and spec["nativeMemoryBytes"]==2*1024**3
assert spec["sourceDiskBytes"]==64*MIB and spec["sourceMemoryBytes"]==256*MIB
assert spec["outerTotalSeconds"]==2640 and spec["candidateAuthorized"] is True
allocation_path=Path(spec["allocationGCPPath"]);assert allocation_path.parent==TRANSPORT_ROOT
allocation_raw=plain(allocation_path,MIB);assert digest(allocation_raw)==spec["allocationSHA256"]
allocation=json.loads(allocation_raw)
assert allocation["schema"]=="pinkha.anytypecore-cohort40-root-native-allocation/1"
assert allocation["authorized"] is True and allocation["attempts"]==1
for key,value in {"root_agent_id":ROOT_AGENT,"agent_id":AGENT,"conversation_id":CONVERSATION,"run":RUN,
        "host":HOST,"source":SOURCE,"attempt":spec["attempt"],"controllerSHA256":CONTROLLER_SHA,
        "specSHA256":NATIVE_SPEC_SHA,"supervisorSHA256":SUPERVISOR_SHA,
        "rootAuthorizationReference":spec["rootAuthorizationReference"],
        "nativeDiskBytes":5*1024**3//2,"nativeMemoryBytes":2*1024**3,"cohort":"candidate","methods":40,
         "rootSourceReviewSHA256":spec["rootSourceReviewSHA256"]}.items():
    assert allocation[key]==value,key
assert allocation["candidateAuthorized"] is True
assert spec["cohort"]=="candidate" and spec["methods"]==40
assert allocation["otherCohortAuthorized"] is False
assert re.fullmatch("[a-f0-9]{64}",spec["baselineOutcomeDispositionSHA256"])
assert allocation["baselineOutcomeDispositionSHA256"]==spec["baselineOutcomeDispositionSHA256"]
expected_reviews={"controller":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-controller-r6-protoc-extraction-candidate/root-controller-source-review-r1.json","sha256":"be72538c8bf8ec33928c58a7e4c3b5665f790b9aaffa91b11029621c24513fcc"},"core40-controller-public-readback":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-controller-r1/public-full-readback-r1.json","sha256":"f3f0807c01e04f314e65639597237adc721940855341e38251533676d05f807e"},"core40-evidence-readback":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/source-r1/public-evidence-readback-r1.json","sha256":"93d54a59d0b567c0c83ec4a6acc95b59e1d96df94ef0dd565603ec0be3da4c25"},"core40-modelled-boundaries":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-controller-r1/gcp-boundary-probe-r2/source-boundary-proof-r1.json","sha256":"bc9994ca540330ff9caaec095031e2bcd3c57084982db70ead136f84e18cf180"},"core40-package-parser-peer":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/research-core40-package-and-case-source-peer-review-r1.json","sha256":"17c3926267f8c96f7a23c8ae2daa051ad2e21b3cc49c4cca9cc86ad8293cac3a"},"core40-parent-controller-root":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/synchronized-dictionary-release-preclaim/native-controller-r3-isolated-baseline-r2/root-controller-source-review-r1.json","sha256":"474e3f2379969807f8dee2c527cc6bfeff4cc6b9ff6382f5a52aa10aa56b691f"},"core40-parent-outer-root":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/synchronized-dictionary-release-preclaim/native-outer-r2-isolated-baseline-r2/root-whole-outer-source-review-r1.json","sha256":"a4232073d31b8c9a4ad31ac0ce4119a0bff3c471010562758bf62552d8049e01"},"core40-source-claim":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/source-r1/docs/source-claim-r1.json","sha256":"15faeb07989be27c93c7524ba0e3824166d8c24c54bfb3f5ee3c109dfc58a683"},"core40-source-materialization":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/source-r1/docs/source-materialization-r1.json","sha256":"407238ebd9372797cc0dcbfe42d13e6c1250204f49441db281c13f6830b13991"},"core40-source-readback":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/source-r1/public-full-source-readback-r1.json","sha256":"fc6171a0071cecf51c8a5ebb213838bea4ba0de35b7c9b1663aae91e6b244893"},"current-pdf-ended-disposition":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/export-document-filename-core12-full-custody-r1/postflight-r1/root-ended-core12-native-forecast-disposition-r1.json","sha256":"bce47555684979f020fa2fd9c185310a37c03023381e8667dcaed37171f592cf"},"current-research-ended-disposition":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-preflight-refusal-r1/independent-read-r2-envelope/root-ended-cold-r1-native-forecast-disposition-r1.json","sha256":"264ccef6c373b9a36bba4d7ed37c5f0e14253ceacee114c3451294f468a260db"},"historical-dictionary-source-scope-allocation":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/synchronized-dictionary-release-preclaim/root-source-allocation-r1.json","sha256":"dede7d53773f33870b1a906d50b3a11d2642578385297c4fbd5c994e4a540805"},"historical-r3-controller":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-controller-r3-current-pdf-identity/root-controller-source-review-r1.json","sha256":"bee8b7de6b43ba60cf8fa8803877078b4514a461c88375522fc32628f1bd5556"},"historical-r3-whole-outer":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/root-whole-outer-source-review-r1.json","sha256":"be14ff0037c8644bbd4ddcbac2703168e3bb64afb6cc194a1e2c6b428141c883"},"narrow-live-generated-sampler-root-review":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/synchronized-dictionary-release-preclaim/native-controller-r2-volatile-build-budget/root-whole-sampler-source-review-r1.json","sha256":"7c3a55ec7f756080a5ee6b0c16fee72b68a00250ef7bc64fb23ef1990ae1a8f4"},"native-controller-public-readback":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/synchronized-dictionary-release-preclaim/native-controller-r3-isolated-baseline-r2/public-full-readback-r1.json","sha256":"530260bd988060c7231d811c16a674df4ada9119d0cb2bb9e9b8501d37a87b07"},"original-consumed-controller-readback":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/synchronized-dictionary-release-preclaim/native-controller-r1/public-full-readback-r1.json","sha256":"f23c9ece8a385fdbf8148c8504bc1547b6094de1887fee1528175d3137806f19"},"original-consumed-controller-review":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/synchronized-dictionary-release-preclaim/native-controller-r1/root-controller-source-review-r1.json","sha256":"1c9909adbba687edfb41bcf9337718ac8b98db0a989bf113d5f9ec379d148702"},"original-fixture-peer":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/research-synchronized-dictionary-release-ten-fixture-source-review-r1.json","sha256":"b483ae36291b282650def540876b0a05bf2e5b22431e68c38dbf29834b7fe7f9"},"original-product-fixture":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/synchronized-dictionary-release-preclaim/source-r1/root-whole-source-review-r1.json","sha256":"c1aebcd86e2597a89b96ed47b31cc57d8ee815960ebf5636766613002624c4ac"},"parent-outer-lifecycle":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/keyed-handler-registration-preclaim/native-outer-r1/root-whole-outer-source-review-r1.json","sha256":"48ad217fe4e3e8ac83a4d5efb659788fd106aa5f920ddda39cbc9e9f396adc7f"},"prior-complete-actual-custody-handoff":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/synchronized-dictionary-release-preclaim/failure-custody-r2-current-peers/independent-closure-r1/complete-actual-custody-handoff-r1.json","sha256":"5dfae3bc7126010c179d9350953921a51cc0af06c78cbf166f31fdb62d552eed"},"prior-complete-actual-custody-public-readback":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/synchronized-dictionary-release-preclaim/failure-custody-r2-current-peers/independent-closure-r1/complete-actual-delivery-public-readback-r1.json","sha256":"053c041ac932a16d5aa0998cb956ee6d8cfe7c300802d9c58aab8f707d0e463c"},"prior-ended-native-disposition":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/synchronized-dictionary-release-preclaim/failure-custody-r2-current-peers/independent-closure-r1/root-ended-r1-native-forecast-disposition-r1.json","sha256":"357a6f77337def47ec3d7c27c5fae492c9ef73323fe47f9b1eb37696dac118f1"},"six-source-boundary-probe-root-review":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/synchronized-dictionary-release-preclaim/native-controller-r2-volatile-build-budget/root-six-source-boundary-probe-review-r1.json","sha256":"d2fdf53c64bcf245f065d0d275a2a0fd0152a05ff852eff4b1f941f166749b82"},"whole-new-outer-review":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r7-protoc-extraction-candidate/root-whole-outer-source-review-r1.json","sha256":"da9bd4a169c37d0d38ecca741d87960b99db18a2cefc1df3a308665ceb21584d"},"whole-original-package-route":{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/synchronized-dictionary-release-preclaim/whole-original-route-r1/public-full-readback-r1.json","sha256":"aedc766bc6a66e2843d7f3c078ba70697af175ed61a471e3a74d22d1bc42fefb"}}
assert spec["reviewInputs"]==expected_reviews
assert spec["rootSourceReviewSHA256"]==expected_reviews["controller"]["sha256"]
for name,item in expected_reviews.items():
    assert re.fullmatch("[a-f0-9]{64}",item["sha256"]), "UNBOUND source review: "+name
    assert digest(plain(item["path"],MIB))==item["sha256"],name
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
    "run_original_anytypecore_cohort.py":(SOURCE_ROOT/"candidate/run_original_anytypecore_cohort.py",CONTROLLER_SHA),
    "native-spec.json":(TRANSPORT_ROOT/"native-spec.execution-bound.json",NATIVE_SPEC_SHA),
    "remote_supervisor.py":(TRANSPORT_ROOT/"remote_supervisor.py",SUPERVISOR_SHA)}
for row in native_spec["inputs"]:
    name=row["path"];assert not Path(name).is_absolute() and ".." not in Path(name).parts
    fixed_inputs["inputs/"+name]=(SOURCE_ROOT/"inputs"/name,row["sha256"])
assert len(fixed_inputs)==19
payload_files={}
for name,(path,expected) in fixed_inputs.items():
    data=plain(path,MIB);assert digest(data)==expected,name
    payload_files[name]={"bytes":len(data),"sha256":expected,"base64":base64.b64encode(data).decode()}
payload_files["root-allocation.json"]={"bytes":len(allocation_raw),"sha256":spec["allocationSHA256"],"base64":base64.b64encode(allocation_raw).decode()}
assert len(payload_files)==20 and sum(x["bytes"] for x in payload_files.values())<=MIB
payload={"schema":"pinkha.anytypecore-cohort40-native-control-payload/1","agent_id":AGENT,"conversation_id":CONVERSATION,
         "run":RUN,"source":SOURCE,"attempt":spec["attempt"],"files":payload_files}
payload_raw=(json.dumps(payload,sort_keys=True)+"\n").encode();assert len(payload_raw)<=2*MIB
parent=BASE/"anytypecore-cohort40-native-execution"
assert BASE.is_dir() and BASE.resolve()==BASE and BASE.stat().st_uid==0
if not os.path.lexists(parent):parent.mkdir(mode=0o700)
assert parent.is_dir() and not parent.is_symlink() and parent.resolve()==parent and parent.stat().st_uid==0
attempt_root=parent/spec["attempt"];assert not os.path.lexists(attempt_root)
assert shutil.disk_usage(BASE).free>64*MIB
attempt_root.mkdir(mode=0o700)
payload_path=attempt_root/"control-payload.json"
with payload_path.open("xb") as handle:handle.write(payload_raw);handle.flush();os.fsync(handle.fileno())
r={"schema":"pinkha.anytypecore-cohort40-native-gcp-launch/1","agent_id":AGENT,"conversation_id":CONVERSATION,"run":RUN,
   "specSHA256":args.launch_spec_sha256,"launcherSHA256":args.expected_launcher_sha256,
   "source":SOURCE,"attempt":spec["attempt"],"phase":"original-candidate40","started":now(),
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
    if not wait_until(launch,START+2380,True):
        r["cooperativeReason"]="signal/output bound/deadline"
        request_cancel()
        wait_until(launch,min(HARD-60,time.monotonic()+200))
except BaseException as error:
    r["error"]={"type":type(error).__name__,"message":str(error),"traceback":traceback.format_exc()}
finally:
    signal.setitimer(signal.ITIMER_REAL,0)
    if launch is not None and id(launch) not in retired:
        try:
            request_cancel()
            wait_until(launch,min(HARD-60,time.monotonic()+200))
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
        r["status"]="ACTUAL_CORE40_CANDIDATE_RESULT_AND_BOTH_HOST_CLOSURES_RETAINED"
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
