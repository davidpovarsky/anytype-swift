#!/usr/bin/env python3
"""One independent read-only custody/archive observation; no native replay."""
import base64,datetime,hashlib,json,os,re,resource,shlex,shutil,signal,socket,stat,subprocess,sys,time
from pathlib import Path
BASE=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-current-metadata-custody-r2/independent-closure-r1/metadata-explanation-r1")
SOURCE=BASE/"read-current-originals-metadata-explanation-r1.py"
EXPECTED="f1240eb8cf68c91f1dede72ae2f8ad64704a6e74175a130d69c1e64618c78238"
ROOT_GRANT_SHA256="4c656a166b652e473e3ba1d5606e845a196160307c2a390047630dae69879f8a"
ROOT_GRANT_PATH=BASE/"root-one-metadata-explanation-read-grant-r1.json"
OUTPUT=BASE/"execution"
assert socket.gethostname()=="development-server" and os.getuid()==os.geteuid()==0
st=SOURCE.lstat();assert stat.S_ISREG(st.st_mode) and not SOURCE.is_symlink() and st.st_uid==0
raw=SOURCE.read_bytes();assert hashlib.sha256(raw).hexdigest()==EXPECTED
assert re.fullmatch("[a-f0-9]{64}",ROOT_GRANT_SHA256),"UNBOUND_ROOT_HEADING_CURRENT_STATE_CUSTODY_READ_GRANT"
grant_stat=ROOT_GRANT_PATH.lstat()
assert stat.S_ISREG(grant_stat.st_mode) and not ROOT_GRANT_PATH.is_symlink() and grant_stat.st_uid==0 and grant_stat.st_size<=128*1024
grant_raw=ROOT_GRANT_PATH.read_bytes();assert hashlib.sha256(grant_raw).hexdigest()==ROOT_GRANT_SHA256
GCP_BINDINGS=json.loads('[{"bytes":69723,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-current-metadata-custody-r2/seal-original-heading-cold-r2-current-state-r2.py","sha256":"cf9f9ab613da4527d1932a4bedfb21cb7cebab0be87eb465fe75686be729662c"},{"bytes":118627,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-current-metadata-custody-r2/execution/receipt.json","sha256":"bc55e932510698897b9130a710c6b06092e7904085abc0fc084b3dc6c3cd476d"},{"bytes":1144,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-current-metadata-custody-r2/execution/stdout.txt","sha256":"e3a1abc07b18d9c3ba3de8aaac41be6be34384bc148624048b1f64e1146aebd1"},{"bytes":126642,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-current-metadata-custody-r2/complete-actual-current-state-producer-readback-r2.json","sha256":"4188052c951b73aa19e6154c9efadb8cb7c32f50f172dc689e96d84f849c23d4"},{"bytes":6655,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-current-metadata-custody-r2/root-one-heading-cold-r2-current-state-custody-grant-r2.json","sha256":"bacc032b715795a4470946a11fd2d52f529cea11e1368dcfe2299702b8df04bf"},{"bytes":110587,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-current-metadata-custody-r2/root-source-review-r1/root-complete-current-state-custody-source-review-r1.json","sha256":"2ec16d9852405e6348cfd48d7fd412298de6d5ab208a528f55fb8933f7560945"},{"bytes":15909,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-heading-current-state-peer-review-r1/independent-source-review-r1.json","sha256":"7b2f0295ace02e12c917b3270721f898a724f71d7700384c709f02bdceac3296"},{"bytes":236682,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-full-custody-r1/initial-refusal-metadata-r1/actual-heading-custody-initial-refusal-r1.json","sha256":"b33a42938b96a406bee8b43640b4b2001cb84d6b50cc5f92d19a50be01dd24cf"},{"bytes":24469,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-full-custody-r1/initial-refusal-metadata-r1/complete-actual-metadata-read-validation-r1.json","sha256":"01dc5f0b92bf54cf9e8140699271bccc1aea6df1469d9ce6739711d0f1ddf62e"},{"bytes":23390,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-full-custody-r1/initial-refusal-metadata-r1/root-complete-actual-refusal-metadata-review-r1.json","sha256":"1b2fe32b7345c26350dcd7b829086673cc8b818d98a7d65d2c64c7ae2a7a7f27"},{"bytes":5045,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-full-custody-r1/initial-refusal-metadata-r1/actor70115-closure-r1/root-complete-actual-reader70115-acceptance-r1.json","sha256":"88b3e99e4e29fab3b2e0e26a5ee4003276d8d37f93721ae256a773cdf61e2182"}]')
for original in GCP_BINDINGS:
    p_original=Path(original["path"]);s_original=p_original.lstat()
    assert stat.S_ISREG(s_original.st_mode) and not p_original.is_symlink() and s_original.st_uid==0
    b_original=p_original.read_bytes()
    assert len(b_original)==original["bytes"] and hashlib.sha256(b_original).hexdigest()==original["sha256"]
    assert (s_original.st_dev,s_original.st_ino,s_original.st_size,s_original.st_mtime_ns,s_original.st_ctime_ns)==(p_original.lstat().st_dev,p_original.lstat().st_ino,p_original.lstat().st_size,p_original.lstat().st_mtime_ns,p_original.lstat().st_ctime_ns)
gcp_free=shutil.disk_usage(BASE).free
assert gcp_free>4*1024**3+64*1024**2,"Current GCP OS floor plus source output budget"
assert not os.path.lexists(OUTPUT)
OUTPUT.mkdir(mode=0o700)
remote=("import base64,os\nif os.getpgrp()!=os.getpid():os.setsid()\nassert os.getpgrp()==os.getpid()\nEXECUTED_SOURCE=base64.b64decode("+repr(base64.b64encode(raw).decode())+");exec(compile(EXECUTED_SOURCE,'<exact-heading-current-state-metadata-explanation-read-r1>','exec'))")
argv=["sudo","-n","-u","ubuntu","-H","ssh","-T","-o","BatchMode=yes","-o","StrictHostKeyChecking=yes","-o","ConnectTimeout=6","scaleway-mac",shlex.join(["/usr/bin/python3","-c",remote])]
assert len(argv[-1].encode())<=96*1024,"Bounded exact remote command argument"
r={"schema":"pinkha.heading-current-state-metadata-explanation-readonly-transport/1","sourceSHA256":EXPECTED,
   "GCPHistoricalInputs":GCP_BINDINGS,"GCPCurrentTemporarySourceAllocationMiB":{"disk":256,"memory":512},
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
            assert v["schema"]=="pinkha.heading-current-state-complete-custody-independent-closure/1"
            assert v["custodyPass"] is True and v["actualCustodyControllerAndChildrenClosed"] is True
            assert v["all1651MembersIndependentlyReadAndMatched"] is True
            assert v["all1651OriginalNodesRawXattrsAndAllocationMetadataCurrentlyExact"] is True
            assert v["archive"]["sha256"]=="dc7fead72d0a698671970426ef10b8e29f5fc84af3d563bea5341e79289300ff"
            assert v["archive"]["bytes"]==485963673 and v["archive"]["members"]==1651
            assert v["archive"]["fileBytes"]==v["logicalFileBytes"]==40117252348
            assert len(v["observations"])==23 and all(x["pidAbsent"] and x["groupAbsent"] for x in v["observations"])
            assert len(v["locks"])==3 and all(x["free"] is True for x in v["locks"])
            assert len(v["original301Files"])==301 and sum(x["bytes"] for x in v["original301Files"])==3628921
            assert len(v["original13Contracts"])==13 and v["originalColdCopyCount"]==298
            assert len(v["original417DependencyFiles"])==417 and len(v["original16Pointers"])==16
            assert len(v["originalStagedControls"])==21
            assert v["historicalPhysicalIdentityContinuity"]=="FAILED" and v["historicalMetadataChangeCause"]=="UNATTRIBUTED"
            assert v["historicalIdentityProfile"]["exactChangedRows"]==9 and v["historicalIdentityProfile"]["unchangedHistoricalRows"]==103
            assert v["historicalIdentityProfile"]["historicalContinuityAccepted"] is False
            assert v["actualObservedMethods"]=={"started":[],"passed":[],"failed":[]} and v["actualGrammarExits"]==[0,0,0]
            assert v["originalPrewriteCustodyPID"] is None and v["originalPrewriteCustodyPIDState"]=="UNKNOWN"
            assert v["previousReader22202FreshAbsenceClaimed"] is False and v["currentReaderFreshSelfAbsenceClaimed"] is False
            assert len(v["originalBindings"])==41 and v["originalRawResultAndLeasesUnchanged"] is True
            assert v["actualResolveExit"]==0 and v["actualNativeExit"]==-15 and v["actualTests"] is None and v["actualCases"] is None
            assert v["noSourceOrLeaseWrites"] is True and v["resourceReleaseRequiresRootDisposition"] is True
            assert v["sparseExtentRestoreOrDeletionQualified"] is False
            assert v["files"]["source"]["sha256"]=="cf9f9ab613da4527d1932a4bedfb21cb7cebab0be87eb465fe75686be729662c"
            r["actualCustodyResult"]={k:v[k] for k in ("schema","atUTC","readerPID","readerPGID","custodyPass","archive","logicalFileBytes","nonemptyXattrNodes","actualCustodyControllerAndChildrenClosed","noSourceOrLeaseWrites","resourceReleaseRequiresRootDisposition")}
            r["actualCustodyResult"].update(observationCount=23,originalSourceCount=301,originalBindingsCount=41,originalContractCount=13,originalColdCopyCount=298,originalDependencyFilesCount=417,originalPointerCount=16,
                historicalPhysicalIdentityContinuity="FAILED",historicalMetadataChangeCause="UNATTRIBUTED",originalPrewriteCustodyPID=None,previousReader22202FreshAbsenceClaimed=False,
                all1651MembersIndependentlyReadAndMatched=True,all1651OriginalNodesRawXattrsAndAllocationMetadataCurrentlyExact=True,
                fullRawPath=str(OUTPUT/"stdout.txt"),fullRawSHA256=r["stdout.txt"]["sha256"],fullRawBytes=r["stdout.txt"]["bytes"])
            r["independentMacClosureStillRequired"]=True
        except BaseException as error:r["readbackError"]={"type":type(error).__name__,"message":str(error)}
    write();signal.alarm(0)
exit_code=0 if r.get("actualCustodyResult") else 1 if closed else 125
print(json.dumps({"receipt":str(OUTPUT/"receipt.json"),"exit":exit_code,"allLocalProcessesClosed":closed,
                  "actualCustodyResult":r.get("actualCustodyResult"),"error":r.get("error"),"readbackError":r.get("readbackError")}))
raise SystemExit(exit_code)
