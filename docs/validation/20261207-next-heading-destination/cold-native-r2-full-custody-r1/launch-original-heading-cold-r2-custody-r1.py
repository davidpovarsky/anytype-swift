#!/usr/bin/env python3
"""One failure-custody SSH invocation; no replay of the resolver or tests."""
import base64,datetime,hashlib,json,os,re,resource,shlex,shutil,signal,socket,stat,subprocess,sys,time
from pathlib import Path
BASE=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-full-custody-r1")
SOURCE=BASE/"seal-original-heading-cold-r2-failure-r1.py"
EXPECTED='84db459374286af2f033617da08fba22104ead2f99b6c9183d7e3d2a83712afd'
ROOT_GRANT_SHA256="0ab6855638faca9ce1aeeba7cf27dae78c8e1e90db40e50f4a2f14a20ed91c80"
ROOT_GRANT_PATH=BASE/"root-one-heading-cold-r2-custody-grant-r1.json"
OUTPUT=BASE/"execution"
assert socket.gethostname()=="development-server" and os.getuid()==os.geteuid()==0
st=SOURCE.lstat();assert stat.S_ISREG(st.st_mode) and not SOURCE.is_symlink() and st.st_uid==0
raw=SOURCE.read_bytes();assert hashlib.sha256(raw).hexdigest()==EXPECTED
assert re.fullmatch("[a-f0-9]{64}",ROOT_GRANT_SHA256),"UNBOUND_ROOT_FAILURE_CUSTODY_GRANT"
grant_stat=ROOT_GRANT_PATH.lstat()
assert stat.S_ISREG(grant_stat.st_mode) and not ROOT_GRANT_PATH.is_symlink() and grant_stat.st_uid==0 and grant_stat.st_size<=128*1024
grant_raw=ROOT_GRANT_PATH.read_bytes();assert hashlib.sha256(grant_raw).hexdigest()==ROOT_GRANT_SHA256
GCP_INPUTS=json.loads('[{"bytes":95920,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-failure-diagnostic-r1/actual-cold-native-r2-failure-diagnostic-r1.json","sha256":"4a3ad56803b3a11fb9126a54b57cbed46049b9e3636a3409768b2c851152912d"},{"bytes":1004852,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-failure-diagnostic-r1/complete-selected-diagnostic-r1.json.gz","sha256":"8dd6f6830a6f93621112856071529c12724ba7287c1aea5e37051548b9e2a822"},{"bytes":1340339,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-failure-diagnostic-r1/cold-native-r2-failure-diagnostic-stdout-r1.bin","sha256":"16c35b725f33f021c86beb1a3cff0b61831b484d9e0472c8f7c73e62cc672a8b"},{"bytes":0,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-failure-diagnostic-r1/cold-native-r2-failure-diagnostic-stderr-r1.bin","sha256":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"},{"bytes":3570,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-failure-diagnostic-r1/cold-native-r2-failure-diagnostic-transport-r1.json","sha256":"31aab6193a40fa37646ee4565d98ec6fec503853a7b354999f31a04ec24541da"},{"bytes":18810,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-failure-diagnostic-r1/actual-full-selected-diagnostic-readback-r1.json","sha256":"2fcd3c773f584b37c0c36f417984047da5b72658c89bccdbcd5a2f984eb2c72a"},{"bytes":12475,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-failure-diagnostic-r1/root-actual-full-selected-diagnostic-review-r1.json","sha256":"e82c27b56364c6a6f7dcf80269e089d42bd8158e1c55da39bd53f6b21be766b5"},{"bytes":17197,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-failure-diagnostic-r1/original-managed-lease.json","sha256":"bb5ef77ec9c489fb25e29c9a534168459a9839fe8cc2a63f50edbb62c2637c15"},{"bytes":569,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-failure-diagnostic-r1/controller-cold-r2-dispatch.json","sha256":"0a802b54dba099f9790e5a36e65bc4f7af90079a391d5a7922a8db00852f119d"},{"bytes":5657,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-failure-diagnostic-r1/root-complete-diagnostic-source-review-r1.json","sha256":"8a637e5484ba7961b0d063bc8334a194f1b889c5a99162ea16ba7f69e168a9ae"},{"bytes":4212,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-failure-diagnostic-r1/root-one-native-failure-diagnostic-read-grant-r1.json","sha256":"0644421d8ad40b989a76d1b3bcb430469873943503a77e6f9fa3c316740ac7eb"},{"bytes":17840,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-failure-diagnostic-r1/read-cold-native-r2-failure-diagnostic-r1.py","sha256":"6d53a2916bbbcbcb347cd72395f4da5c49e3abcbf0d07608b9c9a86caac62bb7"},{"bytes":11191,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-failure-diagnostic-r1/launch-cold-native-r2-failure-diagnostic-r1.py","sha256":"258f1ad923f65cf9531fdcdb203ca86c9f155e4dc63a0a6e88a214b9cbc923ab"},{"bytes":130818,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-bound-controls-r1/run-heading-destination10-mac1-cold-r2.py","sha256":"0f08493b13da56655b5d5b8773c37c9e060e88fa8aad6d070dc1e43f3b81b161"},{"bytes":86574,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-bound-controls-r1/native-spec-cold-r2.json","sha256":"6b93ebfcd67f67f406d9c8e20f673924208f70df14eba11fe80d5269378a6ecc"},{"bytes":1330,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-bound-transport-r1/native-cold-r2-remote-dispatch.py","sha256":"85ace070ec6ecc7a9da448e414a4f3f9ad176615ac3222df89b15f3b66a9bb8d"},{"bytes":4978,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-bound-transport-r1/launch-native-cold-r2.py","sha256":"faee67b5238171b2c792b749a1db55f87f665a625f815638b64ee1aabde197a9"},{"bytes":2229,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-bound-transport-r1/native-cold-r2-transport.json","sha256":"78ee7faea7bb2005e1bc32a3bf1248d4078e3e958d101255234aead90c5cd637"},{"bytes":550,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-bound-transport-r1/native-cold-r2-stdout.bin","sha256":"da59935aabf43534587588e2156cdd336c968e4d33ad99712391ef3ea55034db"},{"bytes":773,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-bound-transport-r1/native-cold-r2-stderr.bin","sha256":"0e331aab692cb454355015ee50ece9e8d0c576e771aee2a11fd81d23f1ef145f"},{"bytes":7255,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-root-activation-r1/root-one-cold-native-activation-r2.json","sha256":"20f597d10663b0767f126d173ba7958040ec285f8fab8140db95b3c07c9ed2a5"},{"bytes":13226,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-root-conditional-grant-r1/root-one-cold-native-allocation-r2.json","sha256":"3b74a295f9d23bd31b17bcd9ada00979bb963d605fea466cc7dc225091a7e371"},{"bytes":1495720,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-control-materialization-r2-final/independent-r1/cold-controller-stage-r2.json","sha256":"a39c545bac9e6795586d92b2ce1551dbff928b45280b841951259b73a92a979b"},{"bytes":19627,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-control-materialization-r2-final/independent-r1/cold-control-independent-closure-r2.json","sha256":"f80dd5c3e30edd9ab876383ae8a0f11f2e5928fb8f5faecc7821680fc32d665c"},{"bytes":4022,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-control-materialization-r2-final/independent-r1/root-actual-complete-source-stage-review-r1.json","sha256":"88aa578b772063ff1e24949f58882ddda27e031879c11e4aaabdbe1ff779edc6"},{"bytes":1691,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/core40-baseline-r1-root-acceptance-r1/root-ended-native-forecast-disposition-r1.json","sha256":"6c91712f4f0312521a6edc168d604c02d383455bb7d109fe61aef13b3fb5dc4c"},{"bytes":1224,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/export-document-filename-core12-full-custody-r1/postflight-r1/root-ended-core12-native-forecast-disposition-r1.json","sha256":"bce47555684979f020fa2fd9c185310a37c03023381e8667dcaed37171f592cf"},{"bytes":38974,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/synchronized-dictionary-release-preclaim/failure-custody-r2-current-peers/seal_original_failure_r2.py","sha256":"7b1e0d296b116d8fd35651545c25ef8aa2bc45f51544505ad2ff9d5d6c200ca2"},{"bytes":6595,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/synchronized-dictionary-release-preclaim/failure-custody-r2-current-peers/launch_failure_custody.py","sha256":"68efdc45465b9b67860eebeb56e5dff073121bce2135e69feb16c8a87c3f9389"},{"bytes":55023,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/synchronized-dictionary-release-preclaim/failure-custody-r2-current-peers/execution/receipt.json","sha256":"55d2a41086dae4dacd7501504532db8990f02cdbd865b3796cfe27aa287202da"},{"bytes":972,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/synchronized-dictionary-release-preclaim/failure-custody-r2-current-peers/execution/stdout.txt","sha256":"7740f9b278e1d294b744a77a7527041e92d8fba7e83efe9b1d98ba3cc5801a65"},{"bytes":613,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-failure-diagnostic-r1/actual-selected-originals/.heading-cold-owner.json","sha256":"b34a82abba6c6fcad9959164f0ffc02aa3c88f5530d59ea6c05b3421b00b8f64"},{"bytes":0,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-failure-diagnostic-r1/actual-selected-originals/PinkhaAuthoringSidebar-grammar.log","sha256":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"},{"bytes":0,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-failure-diagnostic-r1/actual-selected-originals/PinkhaNativeHeadingDestination-grammar.log","sha256":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"},{"bytes":0,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-failure-diagnostic-r1/actual-selected-originals/PinkhaNativeHeadingDestinationTests-grammar.log","sha256":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"},{"bytes":2809,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-failure-diagnostic-r1/actual-selected-originals/app-grammar.json","sha256":"9340ed5559ba2bd0a0ceac0db4b0d731e853ddbbdeb21c82de893b1e41f16639"},{"bytes":122784,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-failure-diagnostic-r1/actual-selected-originals/before-native-cold-dependency.json","sha256":"08e41b75407df5c7fd2a61baa5a2953994fac72a3884f194e223bfc5da3a1583"},{"bytes":41497,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-failure-diagnostic-r1/actual-selected-originals/cold-budget-observations.jsonl","sha256":"6e2482e305c6398ae2c80ad30d82427631810025d749e0985655493cf26a3b1c"},{"bytes":81062,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-failure-diagnostic-r1/actual-selected-originals/cold-original-package-before.json","sha256":"e1510d9db24cff2d8ce42fb859e612ad30b1e532f6ebf3c6335a35d55eef4713"},{"bytes":4368,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-failure-diagnostic-r1/actual-selected-originals/cold-preparation.json","sha256":"d62220b5930e8b97d97d32948550618a504bf57edb77ec612a39028a17c935e7"},{"bytes":1574804,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-failure-diagnostic-r1/actual-selected-originals/controller-error.json","sha256":"0450da13eafdd722fe833fb5a5566a7d729742b2cef6c6c190344761e4cd72aa"},{"bytes":78550,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-failure-diagnostic-r1/actual-selected-originals/dependency-before.json","sha256":"951a13207a9e36cd7c681ec54c0b18bf2b9220c8b6845c3725c4a84fd3360e46"},{"bytes":24629,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-failure-diagnostic-r1/actual-selected-originals/managed-lease-closure.json","sha256":"156f763407ff0d87c14d3fe580cb60110e4186821f51bb7519f1bfe2791ab38d"},{"bytes":68,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-failure-diagnostic-r1/actual-selected-originals/pid.json","sha256":"1bb46c2d6d1f9667e40326506fa67f1495b096b53e937e4a37e70422b22fdafa"},{"bytes":78550,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-failure-diagnostic-r1/actual-selected-originals/prior-fc4-dependency-manifest.json","sha256":"951a13207a9e36cd7c681ec54c0b18bf2b9220c8b6845c3725c4a84fd3360e46"},{"bytes":190731,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-failure-diagnostic-r1/actual-selected-originals/prior-source-freeze.json","sha256":"3b017810e1c239ba809f02fbb2ac38052d14d9deecc863618609682282c871eb"},{"bytes":7328,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-failure-diagnostic-r1/actual-selected-originals/progress.jsonl","sha256":"d1cbd598d10c897e1614bba3fafc029aa9a7a27873207270bdeb0951f5471751"},{"bytes":1601562,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-failure-diagnostic-r1/actual-selected-originals/receipt.json","sha256":"6a5c950bf42a73f0f3d5b6edce4010ce6eb00be4c696de25d58bb1e9a4de4b3c"},{"bytes":58977,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-failure-diagnostic-r1/actual-selected-originals/source-before.json","sha256":"59ea8c04a4a8f0d5874eb7b775bb3385dd0e28a3f409334e7c383ff3dde6487a"},{"bytes":5075,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-failure-diagnostic-r1/actual-selected-originals/source-contracts-before.json","sha256":"bbf0e4041dd7e7a944b06c61204c18a5dfc01826560a784ab211f5083f29eb12"},{"bytes":376,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-failure-diagnostic-r1/actual-selected-originals/swift-resolve.log","sha256":"dff5702a7f9ef2b668cd26b6ebe7bb5ac8166c8e0cc0466a35d64784e9155c09"},{"bytes":79,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-failure-diagnostic-r1/actual-selected-originals/swift-test.log","sha256":"412f4ae722d0ca7e9341e49dfaa968f79d0a5c98336e0e6696c6ef43a702c81f"}]')
for item in GCP_INPUTS:
    original=Path(item["path"]);s=original.lstat()
    assert stat.S_ISREG(s.st_mode) and not original.is_symlink() and s.st_uid==0 and s.st_size==item["bytes"] and s.st_size<=16*1024**2
    data=original.read_bytes();assert len(data)==item["bytes"] and hashlib.sha256(data).hexdigest()==item["sha256"]
    a=original.lstat();assert (s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns)==(a.st_dev,a.st_ino,a.st_mode,a.st_size,a.st_mtime_ns)
gcp_free=shutil.disk_usage(BASE).free
assert gcp_free>4*1024**3+64*1024**2,"Current GCP OS floor plus source output budget"
assert not os.path.lexists(OUTPUT)
OUTPUT.mkdir(mode=0o700)
remote=("import base64,os\nif os.getpgrp()!=os.getpid():os.setsid()\nassert os.getpgrp()==os.getpid()\nEXECUTED_SOURCE=base64.b64decode("+repr(base64.b64encode(raw).decode())+");exec(compile(EXECUTED_SOURCE,'<exact-heading-cold-r2-failure-custody>','exec'))")
argv=["sudo","-n","-u","ubuntu","-H","ssh","-T","-o","BatchMode=yes","-o","StrictHostKeyChecking=yes","-o","ConnectTimeout=6","scaleway-mac",shlex.join(["/usr/bin/python3","-c",remote])]
assert len(argv[-1].encode())<=96*1024,"Bounded exact remote command argument"
r={"schema":"pinkha.heading-destination-cold-r2-original-failure-custody-transport/1","sourceSHA256":EXPECTED,
   "rootAuthorizationReference":ROOT_GRANT_SHA256,"rootGrantSHA256":hashlib.sha256(grant_raw).hexdigest(),
   "started":datetime.datetime.now(datetime.timezone.utc).isoformat(),"argv":argv,"nativeInvocations":0,
   "originalSourceOrLeaseWrites":False,"nonzeroSignalsSent":False,"automaticRetry":False,
   "closure_pending":True,"state":"running","GCPDiskBudget":64*1024**2,"GCPMemoryBudget":256*1024**2,
   "GCPCurrentTemporarySourceAllocationMiB":[256,512],"GCPHistoricalInputs":GCP_INPUTS,"GCPArchiveStorageBytes":0,"archiveStagedOnGCP":False,"gcpFreeBytesBeforeLaunch":gcp_free,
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
signal.alarm(630)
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
    end=time.monotonic()+600
    # Inner owns a480s work/540s hard bound and its two real read commands.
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
        assert (OUTPUT/"stdout.txt").stat().st_size+(OUTPUT/"stderr.txt").stat().st_size<=8*1024**2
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
            assert v["status"]=="ORIGINAL_BUILD_INTERRUPTION_SEALED_NO_NATIVE_REPLAY" and v["exit"]==0
            assert v["allOwnChildrenClosed"] is True and v["originalFailureCustodyComplete"] is True
            r["actualCustodyResult"]=v
            r["independentMacClosureStillRequired"]=True
        except BaseException as error:r["readbackError"]={"type":type(error).__name__,"message":str(error)}
    write();signal.alarm(0)
exit_code=0 if r.get("actualCustodyResult") else 1 if closed else 125
print(json.dumps({"receipt":str(OUTPUT/"receipt.json"),"exit":exit_code,"allLocalProcessesClosed":closed,
                  "actualCustodyResult":r.get("actualCustodyResult"),"error":r.get("error"),"readbackError":r.get("readbackError")}))
raise SystemExit(exit_code)
