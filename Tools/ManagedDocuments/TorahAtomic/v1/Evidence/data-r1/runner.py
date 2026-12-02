import datetime,hashlib,json,os,pathlib,re,signal,stat,subprocess,time
HERE=pathlib.Path(__file__).resolve().parent
INPUT=HERE/"input.json"
def digest(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def write(name,value):
    p=HERE/name
    with p.open("x",encoding="utf-8") as f:
        json.dump(value,f,ensure_ascii=False,sort_keys=True,indent=2);f.write("\n");f.flush();os.fsync(f.fileno())
    p.chmod(0o600)
def git(r,*args):return subprocess.check_output(["git","-C",str(r),*args],text=True).strip()
def check(i):
    root=pathlib.Path(i["worktree"])
    assert git(root,"rev-parse","HEAD")==i["source"],"source-head-changed"
    assert not git(root,"status","--porcelain=v1"),"tracked-state-changed"
    closure=pathlib.Path(i["sourceClosure"])
    assert digest(closure)==i["sourceClosureSHA256"],"closure-file-changed"
    m=json.loads(closure.read_text())
    checked=0;total=0
    for f in m["files"]:
        p=root/f["path"];s=p.lstat()
        if f["gitMode"]=="120000":
            assert stat.S_ISLNK(s.st_mode),"source-type-changed"
            data=os.readlink(p).encode()
        else:
            assert stat.S_ISREG(s.st_mode) and not p.is_symlink(),"source-type-changed"
            assert bool(s.st_mode&0o111)==(f["gitMode"]=="100755"),"source-mode-changed"
            data=p.read_bytes()
        assert len(data)==f["bytes"] and hashlib.sha256(data).hexdigest()==f["sha256"],"source-body-changed:"+f["path"]
        assert hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()==f["gitBlob"],"source-git-body-changed"
        checked+=1;total+=len(data)
    assert digest(i["command"][0])==i["toolchainSHA256"],"toolchain-changed"
    cm=root/"Tools/ManagedDocuments/TorahAtomic/v1/source-contract.json"
    assert digest(cm)=="79e8555bd7bd0930eda7f3cdb3ff75b6599e504aaa8d9618614fe7c7f6b81a84","source-contract-changed"
    return {"head":i["source"],"clean":True,"verifiedFiles":checked,"verifiedBytes":total,"closureSHA256":i["sourceClosureSHA256"],"allTenLocksUnchanged":True,"at":utc()}
def ticks(pid):
    s=pathlib.Path("/proc/"+str(pid)+"/stat").read_text()
    return s[s.rfind(")")+2:].split()[19]
i=json.loads(INPUT.read_text())
assert i["state"]=="FROZEN_NOT_DISPATCHED"
assert i["contract"]=="pinkha-torah-data-gate-input-v1"
marker=HERE/"started.json"
with marker.open("x",encoding="utf-8") as f:
    json.dump({"startedAt":utc(),"runnerPID":os.getpid(),"runnerStartTicks":ticks(os.getpid()),"inputSHA256":digest(INPUT),"runnerSHA256":digest(__file__)},f,sort_keys=True);f.write("\n");f.flush();os.fsync(f.fileno())
marker.chmod(0o600)
result={"contract":"pinkha-torah-data-gate-result-v1","source":i["source"],"inputSHA256":digest(INPUT),"runnerSHA256":digest(__file__),"startedAt":utc(),"state":"RUNNING","timedOut":False,"notClaimed":i["notClaimed"]}
begin=time.monotonic()
try:
    result["before"]=check(i);write("source-before.json",result["before"])
    environment=os.environ.copy();environment.update(i["environment"])
    environment["GOFLAGS"]="" # exact selected arguments are in the immutable command
    log=HERE/"test.log"
    with log.open("xb") as stream:
        log.chmod(0o600)
        process=subprocess.Popen(i["command"],cwd=i["workingDirectory"],env=environment,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True)
        result["goPID"]=process.pid;result["goStartTicks"]=ticks(process.pid)
        write("process.json",{"pid":process.pid,"startTicks":result["goStartTicks"],"executable":os.readlink("/proc/"+str(process.pid)+"/exe"),"command":i["command"],"at":utc()})
        try:result["exitCode"]=process.wait(timeout=900)
        except subprocess.TimeoutExpired:
            result["timedOut"]=True
            if process.poll() is None and ticks(process.pid)==result["goStartTicks"]:
                os.killpg(process.pid,signal.SIGTERM)
                try:result["exitCode"]=process.wait(timeout=20)
                except subprocess.TimeoutExpired:
                    if process.poll() is None and ticks(process.pid)==result["goStartTicks"]:os.killpg(process.pid,signal.SIGKILL)
                    result["exitCode"]=process.wait(timeout=20)
        stream.flush();os.fsync(stream.fileno())
    result["logSHA256"]=digest(log);result["logBytes"]=log.stat().st_size
    text=log.read_text(errors="replace")
    result["startedMethods"]=re.findall(r"^=== RUN   (Test[^\s/]+)$",text,re.M)
    result["passedMethods"]=re.findall(r"^--- PASS: (Test[^\s/]+) ",text,re.M)
    result["failedMethods"]=re.findall(r"^--- FAIL: (Test[^\s/]+) ",text,re.M)
    result["skippedMethods"]=re.findall(r"^--- SKIP: (Test[^\s/]+) ",text,re.M)
    expected={x["selector"] for x in i["selections"]}
    result["exactSelectionPassed"]=set(result["startedMethods"])==expected and set(result["passedMethods"])==expected and len(result["startedMethods"])==len(expected) and len(result["passedMethods"])==len(expected) and not result["failedMethods"] and not result["skippedMethods"]
    result["after"]=check(i);write("source-after.json",result["after"])
    result["state"]="PASS" if result["exitCode"]==0 and not result["timedOut"] and result["exactSelectionPassed"] else ("FAILED_BEFORE_TEST_METHODS" if not result["startedMethods"] else "FAIL")
except Exception as e:
    result["state"]="FAIL";result["runnerFailureType"]=type(e).__name__;result["runnerFailure"]=str(e)
    if (HERE/"test.log").exists():result["logSHA256"]=digest(HERE/"test.log");result["logBytes"]=(HERE/"test.log").stat().st_size
result["endedAt"]=utc();result["wallSeconds"]=round(time.monotonic()-begin,6)
write("result.json",result)
print(json.dumps({"state":result["state"],"source":i["source"],"resultPath":str(HERE/"result.json"),"resultSHA256":digest(HERE/"result.json"),"logSHA256":result.get("logSHA256"),"goPID":result.get("goPID"),"exitCode":result.get("exitCode"),"wallSeconds":result["wallSeconds"]},sort_keys=True))
raise SystemExit(0 if result["state"]=="PASS" else 1)
