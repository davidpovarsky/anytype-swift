#!/usr/bin/env python3
"""One independent read-only custody/archive observation; no native replay."""
import base64,datetime,hashlib,json,os,re,resource,shlex,shutil,signal,socket,stat,subprocess,sys,time
from pathlib import Path
BASE=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/baseline-r4-independent-custody-r1/complete-bootstrap-receipt-selection-r3")
SOURCE=BASE/"read-current-originals-r3.py"
EXPECTED="a72791d1474d85f1edce70a3420645b6711e06ec4500e526a0fb06ac6473a1d4"
ROOT_GRANT_SHA256="fe901fb67e5fe2c89825434bec8ce62fdb38f30410ae3c6b21f81db7fc2e57d2"
ROOT_GRANT_PATH=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/baseline-r4-independent-custody-r1/complete-bootstrap-receipt-selection-r3/root-one-original-atomic-r4-custody-read-r3.json")
OUTPUT=BASE/"execution"
assert socket.gethostname()=="development-server" and os.getuid()==os.geteuid()==0
st=SOURCE.lstat();assert stat.S_ISREG(st.st_mode) and not SOURCE.is_symlink() and st.st_uid==0
raw=SOURCE.read_bytes();assert hashlib.sha256(raw).hexdigest()==EXPECTED
assert re.fullmatch("[a-f0-9]{64}",ROOT_GRANT_SHA256),"UNBOUND_ROOT_INDEPENDENT_CUSTODY_READ_GRANT"
grant_stat=ROOT_GRANT_PATH.lstat()
assert stat.S_ISREG(grant_stat.st_mode) and not ROOT_GRANT_PATH.is_symlink() and grant_stat.st_uid==0 and grant_stat.st_size<=128*1024
grant_raw=ROOT_GRANT_PATH.read_bytes();assert hashlib.sha256(grant_raw).hexdigest()==ROOT_GRANT_SHA256
gcp_free=shutil.disk_usage(BASE).free
assert gcp_free>4*1024**3+64*1024**2,"Current GCP OS floor plus source output budget"
assert not os.path.lexists(OUTPUT)
OUTPUT.mkdir(mode=0o700)
remote=("import base64,os\nif os.getpgrp()!=os.getpid():os.setsid()\nassert os.getpgrp()==os.getpid()\nEXECUTED_SOURCE=base64.b64decode("+repr(base64.b64encode(raw).decode())+");exec(compile(EXECUTED_SOURCE,'<exact-atomic-ended-r4-native-custody-read>','exec'))")
argv=["sudo","-n","-u","ubuntu","-H","ssh","-T","-o","BatchMode=yes","-o","StrictHostKeyChecking=yes","-o","ConnectTimeout=6","scaleway-mac",shlex.join(["/usr/bin/python3","-c",remote])]
assert len(argv[-1].encode())<=96*1024,"Bounded exact remote command argument"
r={"schema":"pinkha.atomic-storage-complete-custody-readonly-transport/1","sourceSHA256":EXPECTED,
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
        assert (OUTPUT/"stdout.txt").stat().st_size+(OUTPUT/"stderr.txt").stat().st_size<=32*1024**2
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
            assert v["schema"]=="pinkha.atomic-storage-complete-baseline-independent-closure/1"
            assert v["custodyPass"] is True and v["allCurrentOriginalIdentitiesAbsent"] is True
            assert v["all11888MembersIndependentlyReadAndMatched"] is True and v["all11888ManifestNodesCurrentlyExact"] is True
            assert v["archive"]["sha256"]=="682918412cb143080a1e8b74f712b4aa20ecd977f505d81eea61c541bd19219f"
            assert v["archive"]["bytes"]==538324203 and v["archive"]["members"]==11888
            assert v["archive"]["fileBytes"]==v["logicalFileBytes"]==929708641
            assert len(v["observations"])==91 and all(x["pidAbsent"] and x["groupAbsent"] for x in v["observations"])
            assert len(v["locks"])==3 and all(x["free"] is True for x in v["locks"])
            assert len(v["original69Files"])==69 and sum(x["bytes"] for x in v["original69Files"])==150664
            assert len(v["declared10Inputs"])==10 and sum(x["bytes"] for x in v["declared10Inputs"])==507411
            assert len(v["originalBindings"])==237 and v["originalRawResultAndLeasesUnchanged"] is True
            assert v["actualResolveExit"]==0 and v["actualNativeExit"]==65 and v["actualTests"]==10
            assert v["actualCases"]["counts"]=={"failedTests":7,"passedTests":3,"skippedTests":0,"totalTestCount":10}
            assert v["all198RetainedRawBodiesReverified"] is True and v["retainedRawCount"]==198 and v["retainedRawBytes"]==14475093
            assert v["retainedRawEnvelope"]["sha256"]=="ad9c659274ce6c7a84ca5ce830ac4257ecee80a279c5fe79af3159e84b879deb"
            assert v["retainedRawReadback"]["sha256"]=="dcb5efdd101bfb66de6ef655edb21a7f859bf5fe6807ee556f32c2dbb62c6caa"
            assert len(v["rawFiles"])==39 and v["rawCapturedBytes"]==718799 and len(v["captured22Witnesses"])==22
            assert v["all237OriginalBodiesReverified"] is True and v["completeControlMembershipMatched"] is True and v["completeControlRegularFiles"]==2276
            assert len(v["additionalExpectedBodies"])==len(v["additionalPhysicalMetadataBefore"])==3
            assert v["additionalPhysicalMetadataBefore"]==v["additionalPhysicalMetadataAfter"]
            assert all(x["previousPhysicalBodyCaptured"] is False for x in v["additionalExpectedBodies"])
            assert sum(x["bytes"] for x in v["captured22Witnesses"].values())==23032
            br=v["firstPhysicalBootstrapReceipt"];bb=base64.b64decode(br["base64"],validate=True)
            assert br["path"]=="/Users/m1/builds/pinkha-next-atomic-storage-controls-r4-pcm-tmp-255b921a-f4487ab8/native-baseline-r4-pcm-tmp/bootstrap-receipt.json"
            assert len(bb)==br["bytes"] and hashlib.sha256(bb).hexdigest()==br["sha256"]
            assert v["bootstrapPreviousPhysicalObservation"] is False and v["bootstrapOriginalIdentityAndPayload14Matched"] is True
            assert v["bootstrapProducerSHA256"]=="2af89afe4452788bdb3f3434c3dc05f156d7eb91fa7e454488d1a532cbae3417"
            assert v["bootstrapMetadataBefore"]==v["bootstrapMetadataAfter"]
            assert len(bb)<=8*1024**2 and v["totalCapturedBytesIncludingBootstrap"]==718799+len(bb)<=12*1024**2
            assert v["totalCapturedFilesIncludingBootstrap"]==40
            assert v["fullXCResultArchiveAndLiveBytesVerified"] is True and v["suppressedXCResultWireBytes"]==116258573
            assert v["actualWrapperBudgetFailure"]=={'wrapperMemoryBudgetExceeded': True, 'wrapperKernelMaxRSSBytes': 33161216, 'wrapperAllowanceBytes': 25165824, 'erasedByCustody': False}
            assert v["exportedWitnessContentQualified"] is False and v["candidateExecutionAuthorized"] is False
            assert v["actualNativeDispatched"] is True and v["nativeAcceptance"] is False and v["cacheReuseAuthorized"] is False
            assert v["noSourceOrLeaseWrites"] is True and v["resourceReleaseRequiresRootDisposition"] is True
            assert v["metadataRestorationQualified"] is False and v["archiveCopiedToGCP"] is False
            assert v["nativeInvocations"]==0 and v["nonzeroSignalsSent"] is False
            assert v["originalControllerSHA256"]=="d9fe2ec4142b139cac6574717dc3a7c0522d5ee828f1db8e948321bc4ed6357c"
            assert v["originalSpecSHA256"]=="ae65e483a970ca5fb9d0b5e4b125f4669bf591689399b4c55b4b5ca4853a62fa"
            r["actualCustodyResult"]={k:v[k] for k in ("schema","atUTC","readerPID","readerPGID","custodyPass","archive","logicalFileBytes","rawCapturedBytes","noSourceOrLeaseWrites","resourceReleaseRequiresRootDisposition")}
            r["actualCustodyResult"].update(observationCount=91,originalSourceCount=69,originalBindingsCount=237,
                all11888MembersIndependentlyReadAndMatched=True,all11888ManifestNodesCurrentlyExact=True,
                fullRawPath=str(OUTPUT/"stdout.txt"),fullRawSHA256=r["stdout.txt"]["sha256"],fullRawBytes=r["stdout.txt"]["bytes"])
            r["actualCustodyResult"].update(firstPhysicalBootstrapBytes=br["bytes"],firstPhysicalBootstrapSHA256=br["sha256"],totalCapturedFilesIncludingBootstrap=40,totalCapturedBytesIncludingBootstrap=v["totalCapturedBytesIncludingBootstrap"])
            r["independentMacClosureStillRequired"]=True
        except BaseException as error:r["readbackError"]={"type":type(error).__name__,"message":str(error)}
    write();signal.alarm(0)
exit_code=0 if r.get("actualCustodyResult") else 1 if closed else 125
print(json.dumps({"receipt":str(OUTPUT/"receipt.json"),"exit":exit_code,"allLocalProcessesClosed":closed,
                  "actualCustodyResult":r.get("actualCustodyResult"),"error":r.get("error"),"readbackError":r.get("readbackError")}))
raise SystemExit(exit_code)
