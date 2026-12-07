#!/usr/bin/env python3
"""One independent read-only custody/archive observation; no native replay."""
import base64,datetime,hashlib,json,os,re,resource,shlex,shutil,signal,socket,stat,subprocess,sys,time
from pathlib import Path
BASE=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/baseline-r1-independent-custody-r1")
SOURCE=BASE/"read-own-observer-closure-r1.py"
EXPECTED="9a074d1a544faa43ea844d3c7884946c722508d1a21f1c3a40c21c378c66b1eb"
ROOT_GRANT_SHA256="22051edfb3df11ca3ff988f7b3693239f193f0e6fd96681fca7ae2d14ac9b5bf"
ROOT_GRANT_PATH=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/baseline/root-one-original-baseline-native-grant-r1.json")
OUTPUT=BASE/"own-observer-closure-execution-r1"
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
remote=("import base64,os\nif os.getpgrp()!=os.getpid():os.setsid()\nassert os.getpgrp()==os.getpid()\nEXECUTED_SOURCE=base64.b64decode("+repr(base64.b64encode(raw).decode())+");exec(compile(EXECUTED_SOURCE,'<exact-core40-own-observer-closure30831>','exec'))")
argv=["sudo","-n","-u","ubuntu","-H","ssh","-T","-o","BatchMode=yes","-o","StrictHostKeyChecking=yes","-o","ConnectTimeout=6","scaleway-mac",shlex.join(["/usr/bin/python3","-c",remote])]
assert len(argv[-1].encode())<=96*1024,"Bounded exact remote command argument"
r={"schema":"pinkha.core40-own-observer-closure-readonly-transport/1","sourceSHA256":EXPECTED,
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
signal.alarm(60)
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
    end=time.monotonic()+40
    # Exact original absence helper probes only prior reader30831;10s remote bound; no child.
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
            assert v["schema"]=="pinkha.core40-exact-observer-post-return-closure/1"
            assert v["pid"]==v["pgid"]==30831 and v["pidAbsent"] is True and v["groupAbsent"] is True
            assert v["nonzeroSignalsSent"] is False and v["otherMacProbes"] is False
            assert v["archiveReadOrCopy"] is False and v["sourceOrLeaseWrites"] is False
            assert v["nativeOrResolverInvocations"]==0
            r["actualCustodyResult"]=v
            r["requestedPriorReaderClosureVerified"]=True
            r["resourceReleaseRequiresRootDisposition"]=True
        except BaseException as error:r["readbackError"]={"type":type(error).__name__,"message":str(error)}
    write();signal.alarm(0)
exit_code=0 if r.get("actualCustodyResult") else 1 if closed else 125
print(json.dumps({"receipt":str(OUTPUT/"receipt.json"),"exit":exit_code,"allLocalProcessesClosed":closed,
                  "actualCustodyResult":r.get("actualCustodyResult"),"error":r.get("error"),"readbackError":r.get("readbackError")}))
raise SystemExit(exit_code)
