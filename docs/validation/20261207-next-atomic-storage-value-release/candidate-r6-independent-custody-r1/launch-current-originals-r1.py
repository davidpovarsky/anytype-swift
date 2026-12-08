#!/usr/bin/env python3
"""One independent read-only custody/archive observation; no native replay."""
import base64,datetime,hashlib,json,os,re,resource,shlex,shutil,signal,socket,stat,subprocess,sys,time
from pathlib import Path
BASE=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/candidate-r6-independent-custody-r1")
SOURCE=BASE/"read-current-originals-r1.py"
EXPECTED="8975cef6790125ba2706d1a001314b31401252f895c41b188e610794b52095c2"
ROOT_GRANT_SHA256="ff12cb8090e6fb90287099eef4ec4fff579c3392188a8d5483efb2d995eaa38f"
ROOT_GRANT_PATH=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/candidate-r6-independent-custody-r1/root-one-original-atomic-candidate-r6-custody-read-r1.json")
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
remote=("import base64,os\nif os.getpgrp()!=os.getpid():os.setsid()\nassert os.getpgrp()==os.getpid()\nEXECUTED_SOURCE=base64.b64decode("+repr(base64.b64encode(raw).decode())+");exec(compile(EXECUTED_SOURCE,'<exact-atomic-ended-candidate-r6-native-custody-read>','exec'))")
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
            assert v["schema"]=="pinkha.atomic-storage-complete-candidate-independent-closure/1"
            assert v["custodyPass"] is True and v["allCurrentOriginalIdentitiesAbsent"] is True
            assert v["all9949MembersIndependentlyReadAndMatched"] is True and v["all9949ManifestNodesCurrentlyExact"] is True
            assert v["archive"]["sha256"]=="790ec510e77cf1dcdddeb11b86b0a72ecc30bfa56bfec15e54e2084ecbe2fcb1"
            assert v["archive"]["bytes"]==423025682 and v["archive"]["members"]==9949
            assert v["archive"]["fileBytes"]==v["logicalFileBytes"]==815819302
            assert len(v["observations"])==91 and all(x["pidAbsent"] and x["groupAbsent"] for x in v["observations"])
            assert len(v["locks"])==3 and all(x["free"] is True for x in v["locks"])
            assert len(v["original69Files"])==69 and sum(x["bytes"] for x in v["original69Files"])==150745
            assert len(v["declared11Inputs"])==11 and sum(x["bytes"] for x in v["declared11Inputs"])==520261
            assert len(v["originalBindings"])==238 and v["originalRawResultAndLeasesUnchanged"] is True
            assert v["actualResolveExit"]==0 and v["actualNativeExit"]==0 and v["actualTests"]==10
            assert v["actualCases"]["counts"]=={"failedTests":0,"passedTests":10,"skippedTests":0,"totalTestCount":10}
            assert v["all198RetainedRawBodiesReverified"] is True and v["retainedRawCount"]==198 and v["retainedRawBytes"]==14577247
            assert v["retainedRawEnvelope"]["sha256"]=="6fee19f6226e96a945ca497d3de30f4abdb26d6510360c25af5f6b652e034ea3"
            assert v["retainedRawReadback"]["sha256"]=="b52e3b8ffe09f831b261eacd8eb6ece3e870353d06a284cff6ef173ce8ff9907"
            assert len(v["rawFiles"])==40 and v["rawCapturedBytes"]==746675 and len(v["captured22Witnesses"])==22
            assert v["all238OriginalBodiesReverified"] is True and v["completeControlMembershipMatched"] is True and v["completeControlRegularFiles"]==337
            assert len(v["additionalExpectedBodies"])==len(v["additionalPhysicalMetadataBefore"])==3
            assert v["additionalPhysicalMetadataBefore"]==v["additionalPhysicalMetadataAfter"]
            assert all(x["previousPhysicalBodyCaptured"] is False for x in v["additionalExpectedBodies"])
            assert sum(x["bytes"] for x in v["captured22Witnesses"].values())==23016
            br=v["firstPhysicalBootstrapReceipt"];bb=base64.b64decode(br["base64"],validate=True)
            assert br["path"]=="/Users/m1/builds/pinkha-next-atomic-storage-controls-r6-controller-identity-255b921a-f4487ab8/native-candidate-r6-controller-identity/bootstrap-receipt.json"
            assert len(bb)==br["bytes"] and hashlib.sha256(bb).hexdigest()==br["sha256"]
            assert v["bootstrapPreviousPhysicalObservation"] is False and v["bootstrapOriginalIdentityAndPayload15Matched"] is True
            assert v["bootstrapProducerSHA256"]=="6010d4f1e7f47a8896e08a849b3cc9dbb2afc39eefedd1d80fe0c78c67052960"
            assert v["bootstrapMetadataBefore"]==v["bootstrapMetadataAfter"]
            assert len(bb)<=8*1024**2 and v["totalCapturedBytesIncludingBootstrap"]==746675+len(bb)<=12*1024**2
            assert v["totalCapturedFilesIncludingBootstrap"]==41
            assert v["fullXCResultArchiveAndLiveBytesVerified"] is True and v["suppressedXCResultWireBytes"]==390836
            assert v["actualWrapperBudgetObservation"]=={'wrapperMemoryBudgetExceededFieldPresent': False, 'wrapperMemoryBudgetExceededValue': None, 'wrapperKernelMaxRSSBytes': 34947072, 'wrapperAllowanceBytes': 50331648, 'withinAuthorized48MiB': True, 'originalBaselineBudgetFailurePreserved': True}
            assert v["exportedWitnessContentQualified"] is False and v["candidateExecutionAuthorized"] is False
            assert v["actualNativeDispatched"] is True and v["nativeAcceptance"] is True and v["cacheReuseAuthorized"] is False
            assert v["noSourceOrLeaseWrites"] is True and v["resourceReleaseRequiresRootDisposition"] is True
            assert v["metadataRestorationQualified"] is False and v["archiveCopiedToGCP"] is False
            assert v["nativeInvocations"]==0 and v["nonzeroSignalsSent"] is False
            assert v["originalControllerSHA256"]=="c360d78d3b958bda9d36c5257fd76d6606b236959380b3c460ecfabbcb2a029f"
            assert v["originalSpecSHA256"]=="3cb14a66c63708eafbd926c83e2199684772a9a143867ee290dc9bf8b55b6e0e"
            r["actualCustodyResult"]={k:v[k] for k in ("schema","atUTC","readerPID","readerPGID","custodyPass","archive","logicalFileBytes","rawCapturedBytes","noSourceOrLeaseWrites","resourceReleaseRequiresRootDisposition")}
            r["actualCustodyResult"].update(observationCount=91,originalSourceCount=69,originalBindingsCount=238,
                all9949MembersIndependentlyReadAndMatched=True,all9949ManifestNodesCurrentlyExact=True,
                fullRawPath=str(OUTPUT/"stdout.txt"),fullRawSHA256=r["stdout.txt"]["sha256"],fullRawBytes=r["stdout.txt"]["bytes"])
            r["actualCustodyResult"].update(firstPhysicalBootstrapBytes=br["bytes"],firstPhysicalBootstrapSHA256=br["sha256"],totalCapturedFilesIncludingBootstrap=41,totalCapturedBytesIncludingBootstrap=v["totalCapturedBytesIncludingBootstrap"])
            r["independentMacClosureStillRequired"]=True
        except BaseException as error:r["readbackError"]={"type":type(error).__name__,"message":str(error)}
    write();signal.alarm(0)
exit_code=0 if r.get("actualCustodyResult") else 1 if closed else 125
print(json.dumps({"receipt":str(OUTPUT/"receipt.json"),"exit":exit_code,"allLocalProcessesClosed":closed,
                  "actualCustodyResult":r.get("actualCustodyResult"),"error":r.get("error"),"readbackError":r.get("readbackError")}))
raise SystemExit(exit_code)
