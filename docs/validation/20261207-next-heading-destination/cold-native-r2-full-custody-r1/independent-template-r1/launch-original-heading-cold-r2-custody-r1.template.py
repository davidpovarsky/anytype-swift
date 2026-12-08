#!/usr/bin/env python3
"""One independent read-only custody/archive observation; no native replay."""
import base64,datetime,hashlib,json,os,re,resource,shlex,shutil,signal,socket,stat,subprocess,sys,time
from pathlib import Path
BASE=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-full-custody-r1/independent-template-r1")
SOURCE=BASE/"read-original-heading-cold-r2-custody-r1.template.py"
EXPECTED='5246387adbfb5f6bb5dc94c64fc11e1370b5204f956cb585b3111cf8b92464fe'
ROOT_GRANT_SHA256="UNBOUND_ROOT_HEADING_COMPLETE_CUSTODY_OBSERVER"
ROOT_GRANT_PATH=BASE/"root-one-independent-custody-read-grant-r1.json"
OUTPUT=BASE/"execution"
assert socket.gethostname()=="development-server" and os.getuid()==os.geteuid()==0
st=SOURCE.lstat();assert stat.S_ISREG(st.st_mode) and not SOURCE.is_symlink() and st.st_uid==0
raw=SOURCE.read_bytes();assert hashlib.sha256(raw).hexdigest()==EXPECTED
assert re.fullmatch("[a-f0-9]{64}",ROOT_GRANT_SHA256),"UNBOUND_ROOT_INDEPENDENT_CUSTODY_READ_GRANT"
grant_stat=ROOT_GRANT_PATH.lstat()
assert stat.S_ISREG(grant_stat.st_mode) and not ROOT_GRANT_PATH.is_symlink() and grant_stat.st_uid==0 and grant_stat.st_size<=128*1024
grant_raw=ROOT_GRANT_PATH.read_bytes();assert hashlib.sha256(grant_raw).hexdigest()==ROOT_GRANT_SHA256
EXPECTED_ACTUAL_CUSTODY=None
assert isinstance(EXPECTED_ACTUAL_CUSTODY,dict),"UNBOUND_ACTUAL_COMPLETE_CUSTODY"
gcp_free=shutil.disk_usage(BASE).free
assert gcp_free>4*1024**3+64*1024**2,"Current GCP OS floor plus source output budget"
assert not os.path.lexists(OUTPUT)
OUTPUT.mkdir(mode=0o700)
remote=("import base64,os\nif os.getpgrp()!=os.getpid():os.setsid()\nassert os.getpgrp()==os.getpid()\nEXECUTED_SOURCE=base64.b64decode("+repr(base64.b64encode(raw).decode())+");exec(compile(EXECUTED_SOURCE,'<exact-heading-cold-r2-complete-custody-read>','exec'))")
argv=["sudo","-n","-u","ubuntu","-H","ssh","-T","-o","BatchMode=yes","-o","StrictHostKeyChecking=yes","-o","ConnectTimeout=6","scaleway-mac",shlex.join(["/usr/bin/python3","-c",remote])]
assert len(argv[-1].encode())<=96*1024,"Bounded exact remote command argument"
r={"schema":"pinkha.heading-destination-cold-r2-complete-custody-readonly-transport/1","sourceSHA256":EXPECTED,
   "rootAuthorizationReference":ROOT_GRANT_SHA256,"rootGrantSHA256":hashlib.sha256(grant_raw).hexdigest(),
   "started":datetime.datetime.now(datetime.timezone.utc).isoformat(),"argv":argv,"nativeInvocations":0,
   "originalSourceOrLeaseWrites":False,"nonzeroSignalsSent":False,"automaticRetry":False,
   "closure_pending":True,"state":"running","GCPDiskBudget":64*1024**2,"GCPMemoryBudget":256*1024**2,
   "GCPArchiveStorageBytes":0,"archiveStagedOnGCP":False,"gcpFreeBytesBeforeLaunch":gcp_free,
   "gcpOSFloorBytes":4*1024**3,"gcpFutureOutputBudgetBytes":64*1024**2}
def write():
    p=OUTPUT/"receipt.json";tmp=p.with_name(p.name+".next-"+str(os.getpid()))
    with tmp.open("x") as f:json.dump(r,f,indent=2,sort_keys=True);f.write("\n");f.flush();os.fsync(f.fileno())
    os.replace(tmp,p)
def absent(n,group=False):
    try:(os.killpg if group else os.kill)(n,0);return False
    except ProcessLookupError:return True
    except PermissionError:return False
pending=None
def interrupted(n,frame):
    global pending
    if pending is None:pending=int(n)
    r["interruption"]=pending
HANDLED={signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM}
for number in HANDLED:signal.signal(number,interrupted)
signal.alarm(540)
p=None;out=err=None;retired=False
try:
    write();out=(OUTPUT/"stdout.txt").open("xb");err=(OUTPUT/"stderr.txt").open("xb")
    old=signal.pthread_sigmask(signal.SIG_BLOCK,HANDLED)
    try:
        assert pending is None,"No launch after observed cancellation"
        envelope="import os,signal,sys;signal.pthread_sigmask(signal.SIG_SETMASK,"+repr(sorted(map(int,old)))+");os.execvpe(sys.argv[1],sys.argv[1:],os.environ)"
        r["launchStarted"]=True
        p=subprocess.Popen([sys.executable,"-c",envelope,*argv],stdin=subprocess.DEVNULL,stdout=out,stderr=err,start_new_session=True)
        r.update(pid=p.pid,pgid=p.pid,registered=True);write()
    finally:signal.pthread_sigmask(signal.SIG_SETMASK,old)
    end=time.monotonic()+510
    # Reader owns a450s work/480s alarm bound and launches no child commands.
    # No signal is sent to a remote receipt-derived identity or to the SSH session.
    while time.monotonic()<end:
        old=signal.pthread_sigmask(signal.SIG_BLOCK,HANDLED)
        try:
            pid,status,usage=os.wait4(p.pid,os.WNOHANG)
            if pid:
                p.returncode=os.waitstatus_to_exitcode(status);retired=True
                r.update(exit=p.returncode,waitStatus=status,parentReaped=True,signalAuthorityRetired=True,
                    childMaxRSSBytes=int(usage.ru_maxrss)*1024)
                break
        finally:signal.pthread_sigmask(signal.SIG_SETMASK,old)
        assert (OUTPUT/"stdout.txt").stat().st_size+(OUTPUT/"stderr.txt").stat().st_size<=16*1024**2
        assert int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)*1024<=232*1024**2
        time.sleep(0.05)
except BaseException as error:
    r["error"]={"type":type(error).__name__,"message":str(error)}
finally:
    for f in (out,err):
        if f is not None:f.close()
    if p is not None:
        r.update(pidAbsent=absent(p.pid),groupAbsent=absent(p.pid,True))
    closed=bool(p is not None and retired and r["pidAbsent"] and r["groupAbsent"])
    r["allLocalProcessesClosed"]=closed
    r["closure_pending"]=not closed
    r["state"]="finished" if closed else "running"
    r["finished"]=datetime.datetime.now(datetime.timezone.utc).isoformat()
    for name in ("stdout.txt","stderr.txt"):
        q=OUTPUT/name
        if q.is_file():
            b=q.read_bytes();r[name]={"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
    if closed and r.get("exit")==0 and not r.get("error"):
        try:
            v=json.loads((OUTPUT/"stdout.txt").read_bytes())
            assert v["schema"]=="pinkha.heading-destination-cold-r2-complete-failure-independent-closure/1"
            assert v["custodyPass"] is True and v["actualCustodyControllerAndChildrenClosed"] is True
            assert v["allActualMembersIndependentlyReadAndMatched"] is True
            assert v["allActualOriginalNodesRawXattrsAndAllocationMetadataCurrentlyExact"] is True
            assert v["archive"]==EXPECTED_ACTUAL_CUSTODY["archive"]
            assert v["archive"]["fileBytes"]==v["logicalFileBytes"]<=64*1024**3
            assert len(v["observations"])==23 and all(x["pidAbsent"] and x["groupAbsent"] for x in v["observations"])
            assert len(v["locks"])==3 and all(x["free"] is True for x in v["locks"])
            assert len(v["original301Files"])==301 and sum(x["bytes"] for x in v["original301Files"])==3628921
            assert len(v["original13Contracts"])==13 and len(v["original417DependencyFiles"])==417 and len(v["original16Pointers"])==16
            assert v["actualObservedMethodCounts"]=={"started":0,"passed":0,"failed":0} and v["actualGrammarExits"]==[0,0,0]
            assert len(v["originalBindings"])==41 and v["originalRawResultAndLeasesUnchanged"] is True
            assert v["actualResolveExit"]==0 and v["actualNativeExit"]==-15 and v["actualTests"] is None and v["actualCases"] is None
            assert v["noSourceOrLeaseWrites"] is True and v["resourceReleaseRequiresRootDisposition"] is True
            assert v["sparseExtentRestoreOrDeletionQualified"] is False
            assert v["files"]["source"]["sha256"]=="84db459374286af2f033617da08fba22104ead2f99b6c9183d7e3d2a83712afd"
            r["actualCustodyResult"]={k:v[k] for k in ("schema","atUTC","readerPID","readerPGID","custodyPass","archive","logicalFileBytes","nonemptyXattrNodes","actualCustodyControllerAndChildrenClosed","noSourceOrLeaseWrites","resourceReleaseRequiresRootDisposition")}
            r["actualCustodyResult"].update(observationCount=23,originalSourceCount=301,originalContractsCount=13,originalDependencyFiles=417,originalBindingsCount=41,
                allActualMembersIndependentlyReadAndMatched=True,allActualOriginalNodesRawXattrsAndAllocationMetadataCurrentlyExact=True,
                fullRawPath=str(OUTPUT/"stdout.txt"),fullRawSHA256=r["stdout.txt"]["sha256"],fullRawBytes=r["stdout.txt"]["bytes"])
            r["independentMacClosureStillRequired"]=True
        except BaseException as error:r["readbackError"]={"type":type(error).__name__,"message":str(error)}
    write();signal.alarm(0)
exit_code=0 if r.get("actualCustodyResult") else 1 if closed else 125
print(json.dumps({"receipt":str(OUTPUT/"receipt.json"),"exit":exit_code,"allLocalProcessesClosed":closed,
                  "actualCustodyResult":r.get("actualCustodyResult"),"error":r.get("error"),"readbackError":r.get("readbackError")}))
raise SystemExit(exit_code)
