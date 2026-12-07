#!/usr/bin/env python3
"""One failure-custody SSH invocation; no replay of the resolver or tests."""
import base64,datetime,hashlib,json,os,re,resource,shlex,shutil,signal,socket,stat,subprocess,sys,time
from pathlib import Path
BASE=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/synchronized-dictionary-release-preclaim/failure-custody-r2-current-peers")
SOURCE=BASE/"seal_original_failure_r2.py"
EXPECTED="7b1e0d296b116d8fd35651545c25ef8aa2bc45f51544505ad2ff9d5d6c200ca2"
ROOT_GRANT_SHA256="49e60383fca59c1240529301f64aeca89ce315b9fa93e9b7deb0fb6740b4d8b0"
ROOT_GRANT_PATH=BASE/"root-one-failure-custody-grant-r1.json"
OUTPUT=BASE/"execution"
assert socket.gethostname()=="development-server" and os.getuid()==os.geteuid()==0
st=SOURCE.lstat();assert stat.S_ISREG(st.st_mode) and not SOURCE.is_symlink() and st.st_uid==0
raw=SOURCE.read_bytes();assert hashlib.sha256(raw).hexdigest()==EXPECTED
assert re.fullmatch("[a-f0-9]{64}",ROOT_GRANT_SHA256),"UNBOUND_ROOT_FAILURE_CUSTODY_GRANT"
grant_stat=ROOT_GRANT_PATH.lstat()
assert stat.S_ISREG(grant_stat.st_mode) and not ROOT_GRANT_PATH.is_symlink() and grant_stat.st_uid==0 and grant_stat.st_size<=128*1024
grant_raw=ROOT_GRANT_PATH.read_bytes();assert hashlib.sha256(grant_raw).hexdigest()==ROOT_GRANT_SHA256
gcp_free=shutil.disk_usage(BASE).free
assert gcp_free>4*1024**3+64*1024**2,"Current GCP OS floor plus source output budget"
assert not os.path.lexists(OUTPUT)
OUTPUT.mkdir(mode=0o700)
remote=("import base64,os\nif os.getpgrp()!=os.getpid():os.setsid()\nassert os.getpgrp()==os.getpid()\nEXECUTED_SOURCE=base64.b64decode("+repr(base64.b64encode(raw).decode())+");exec(compile(EXECUTED_SOURCE,'<exact-dictionary-failure-custody7b1e0d29>','exec'))")
argv=["sudo","-n","-u","ubuntu","-H","ssh","-T","-o","BatchMode=yes","-o","StrictHostKeyChecking=yes","-o","ConnectTimeout=6","scaleway-mac",shlex.join(["/usr/bin/python3","-c",remote])]
assert len(argv[-1].encode())<=96*1024,"Bounded exact remote command argument"
r={"schema":"pinkha.synchronized-dictionary-original-failure-custody-transport/1","sourceSHA256":EXPECTED,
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
