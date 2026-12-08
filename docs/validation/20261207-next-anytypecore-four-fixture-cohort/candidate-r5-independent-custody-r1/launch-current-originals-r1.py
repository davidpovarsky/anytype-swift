#!/usr/bin/env python3
"""One independent read-only custody/archive observation; no native replay."""
import base64,datetime,hashlib,json,os,re,resource,shlex,shutil,signal,socket,stat,subprocess,sys,time
from pathlib import Path
BASE=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/candidate-r5-independent-custody-r1")
SOURCE=BASE/"read-current-originals-r1.py"
EXPECTED="3321b84f5d91a5902156624ca95da057c00e9a5fa363eb1970a4b2fd4716f0c7"
ROOT_GRANT_SHA256="8841f287596c6c2835f3d579b1970f5d306864673a37af74315a7d56494f46ae"
ROOT_GRANT_PATH=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/candidate-r5-independent-custody-r1/root-one-original-core40-r5-custody-read-r1.json")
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
remote=("import base64,os\nif os.getpgrp()!=os.getpid():os.setsid()\nassert os.getpgrp()==os.getpid()\nEXECUTED_SOURCE=base64.b64decode("+repr(base64.b64encode(raw).decode())+");exec(compile(EXECUTED_SOURCE,'<exact-core40-ended-r5-native-custody-read>','exec'))")
argv=["sudo","-n","-u","ubuntu","-H","ssh","-T","-o","BatchMode=yes","-o","StrictHostKeyChecking=yes","-o","ConnectTimeout=6","scaleway-mac",shlex.join(["/usr/bin/python3","-c",remote])]
assert len(argv[-1].encode())<=112*1024,"Bounded exact remote command argument"
r={"schema":"pinkha.anytypecore-cohort40-complete-custody-readonly-transport/1","sourceSHA256":EXPECTED,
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
            assert v["schema"]=="pinkha.anytypecore-cohort40-complete-candidate-independent-closure/1"
            assert v["custodyPass"] is True and v["allCurrentOriginalIdentitiesAbsent"] is True
            assert v["all10091MembersIndependentlyReadAndMatched"] is True and v["all10091ManifestNodesCurrentlyExact"] is True
            assert v["archive"]["sha256"]=="eb98113c71c9cd1940c23d722a9daef399c734e0ff5432725eede318c6fc195c"
            assert v["archive"]["bytes"]==423655280 and v["archive"]["members"]==10091
            assert v["archive"]["fileBytes"]==v["logicalFileBytes"]==816420091
            assert len(v["observations"])==91 and all(x["pidAbsent"] and x["groupAbsent"] for x in v["observations"])
            assert len(v["locks"])==3 and all(x["free"] is True for x in v["locks"])
            assert len(v["original72Files"])==72 and sum(x["bytes"] for x in v["original72Files"])==189552
            assert len(v["declared16Inputs"])==16 and sum(x["bytes"] for x in v["declared16Inputs"])==727866
            assert len(v["originalBindings"])==285 and v["originalRawResultAndLeasesUnchanged"] is True
            assert v["actualResolveExit"]==0 and v["actualNativeExit"]==0 and v["actualTests"]==40
            assert v["actualCases"]["counts"]=={"failedTests":0,"passedTests":40,"skippedTests":0,"totalTestCount":40}
            assert v["all198RetainedRawBodiesReverified"] is True and v["retainedRawCount"]==198 and v["retainedRawBytes"]==14702891
            assert v["retainedRawEnvelope"]["sha256"]=="c47bff315fccd5c7f63fdda83c66c1f25ef6b5e7c372c70bdd7215653b6fd971"
            assert v["retainedRawReadback"]["sha256"]=="25d4f77283c790e73516f4657596ab3b3b125cf643fb3502cc598d8eadc27a26"
            assert len(v["rawFiles"])==87 and v["rawCapturedBytes"]==987325 and len(v["captured64Witnesses"])==64
            assert v["all285OriginalBodiesReverified"] is True and v["completeControlMembershipMatched"] is True and v["completeControlRegularFiles"]==452
            assert len(v["additionalExpectedBodies"])==len(v["additionalPhysicalMetadataBefore"])==3
            assert v["additionalPhysicalMetadataBefore"]==v["additionalPhysicalMetadataAfter"]
            assert all(x["previousPhysicalBodyCaptured"] is False for x in v["additionalExpectedBodies"])
            assert sum(x["bytes"] for x in v["captured64Witnesses"].values())==47239
            br=v["firstPhysicalBootstrapReceipt"];bb=base64.b64decode(br["base64"],validate=True)
            assert br["path"]=="/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/candidate-r5/bootstrap-receipt.json"
            assert len(bb)==br["bytes"] and hashlib.sha256(bb).hexdigest()==br["sha256"]
            assert v["bootstrapPreviousPhysicalObservation"] is False and v["bootstrapOriginalIdentityAndPayload20Matched"] is True
            assert v["bootstrapProducerSHA256"]=="37927748d624311482e0f9e28b89b1179486d56388b92c2776cbe5c8f79c1203"
            assert v["bootstrapMetadataBefore"]==v["bootstrapMetadataAfter"]
            assert len(bb)<=8*1024**2 and v["totalCapturedBytesIncludingBootstrap"]==987325+len(bb)<=12*1024**2
            assert v["totalCapturedFilesIncludingBootstrap"]==88
            assert v["fullXCResultArchiveAndLiveBytesVerified"] is True and v["suppressedXCResultWireBytes"]==493445
            assert v["actualWrapperBudgetFailure"]=={'wrapperMemoryBudgetExceeded': True, 'wrapperKernelMaxRSSBytes': 34275328, 'wrapperAllowanceBytes': 25165824, 'erasedByCustody': False}
            assert v["exportedWitnessContentQualified"] is False and v["candidateExecutionAuthorized"] is False
            assert v["actualNativeDispatched"] is True and v["nativeAcceptance"] is True and v["cacheReuseAuthorized"] is False
            assert v["noSourceOrLeaseWrites"] is True and v["resourceReleaseRequiresRootDisposition"] is True
            assert v["metadataRestorationQualified"] is False and v["archiveCopiedToGCP"] is False
            assert v["nativeInvocations"]==0 and v["nonzeroSignalsSent"] is False
            assert v["originalControllerSHA256"]=="bf0eedac2c50d5d75503c46a0ad8836dd8d1df27fd1a1222f9d9d5166cd55db8"
            assert v["originalSpecSHA256"]=="261fb15736593db29289111f759d1ec908fd508102f273cb248e8c8acc557763"
            r["actualCustodyResult"]={k:v[k] for k in ("schema","atUTC","readerPID","readerPGID","custodyPass","archive","logicalFileBytes","rawCapturedBytes","noSourceOrLeaseWrites","resourceReleaseRequiresRootDisposition")}
            r["actualCustodyResult"].update(observationCount=91,originalSourceCount=72,originalBindingsCount=285,
                all10091MembersIndependentlyReadAndMatched=True,all10091ManifestNodesCurrentlyExact=True,
                fullRawPath=str(OUTPUT/"stdout.txt"),fullRawSHA256=r["stdout.txt"]["sha256"],fullRawBytes=r["stdout.txt"]["bytes"])
            r["actualCustodyResult"].update(firstPhysicalBootstrapBytes=br["bytes"],firstPhysicalBootstrapSHA256=br["sha256"],totalCapturedFilesIncludingBootstrap=88,totalCapturedBytesIncludingBootstrap=v["totalCapturedBytesIncludingBootstrap"])
            r["independentMacClosureStillRequired"]=True
        except BaseException as error:r["readbackError"]={"type":type(error).__name__,"message":str(error)}
    write();signal.alarm(0)
exit_code=0 if r.get("actualCustodyResult") else 1 if closed else 125
print(json.dumps({"receipt":str(OUTPUT/"receipt.json"),"exit":exit_code,"allLocalProcessesClosed":closed,
                  "actualCustodyResult":r.get("actualCustodyResult"),"error":r.get("error"),"readbackError":r.get("readbackError")}))
raise SystemExit(exit_code)
