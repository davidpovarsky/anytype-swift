from pathlib import Path
import subprocess,signal,os,time,json,hashlib,shlex,sys,datetime
p=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-completion-preclaim/baseline-r3-bootstrap-refusal-custody-r1/independent-closure")
p.mkdir(mode=0o700)
code="import os,json,stat,hashlib,signal,socket,datetime,fcntl\nfrom pathlib import Path\nsignal.alarm(12)\nassert socket.gethostname()==\"109bcd84-6a7a-475f-9c53-0cf427912d04\" and os.getuid()==os.geteuid()==501\ndef stable(s):\n return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns,getattr(s,\"st_birthtime\",None),getattr(s,\"st_flags\",None))\ndef read(p,expected):\n p=Path(p);a=p.lstat()\n assert stat.S_ISREG(a.st_mode) and a.st_uid==501 and not p.is_symlink() and p.resolve()==p and a.st_size<=2*1024**2\n b=p.read_bytes();assert stable(a)==stable(p.lstat()) and hashlib.sha256(b).hexdigest()==expected\n return {\"path\":str(p),\"bytes\":len(b),\"sha256\":expected,\"mode\":stat.S_IMODE(a.st_mode)}\ndef absent(pid,group=False):\n try:(os.killpg if group else os.kill)(pid,0);return False\n except ProcessLookupError:return True\n except PermissionError:return False\nrow={\"pid\":3865,\"pgid\":3865,\"pidAbsent\":absent(3865),\"groupAbsent\":absent(3865,True),\"signalsSent\":False}\nassert row[\"pidAbsent\"] and row[\"groupAbsent\"]\npaths=[\n \"/Users/m1/builds/pinkha-next-task-stream-controls-255b921a/native-r3\",\n \"/Users/m1/builds/pinkha-next-task-stream-completion-r3-255b921a\",\n \"/Users/m1/.local/state/mac-storage/leases/pinkha-next-task-stream-255b921a-baseline-r3-20261207-0620.json\",\n \"/Users/m1/.local/state/mac-storage/leases/pinkha-next-task-stream-255b921a-baseline-r3-20261207-0620-supervisor.json\"\n]\nobserved=[]\nfor path in paths:\n p=Path(path)\n try:p.lstat()\n except FileNotFoundError:observed.append({\"path\":path,\"lstatAbsent\":True})\n else:raise AssertionError(\"Expected true absence \"+path)\nexpected=[\n (\"/Users/m1/.local/state/mac-storage/leases/pinkha-next-task-stream-255b921a-baseline-r1-20261207-0400.json\",\"164b43fcdc9eff15afbebc870e8c2d945a57446bf5198607bd6599219c7c4c47\"),\n (\"/Users/m1/.local/state/mac-storage/leases/pinkha-next-task-stream-255b921a-baseline-r1-20261207-0400-supervisor.json\",\"67fe599b92b09e7259857705b9709aa8dd90983d1f1388c51b41c04c05489002\"),\n (\"/Users/m1/builds/pinkha-next-task-stream-controls-255b921a/native-r2/evidence/baseline-r2-20261207-0540/receipt.json\",\"3fe51ada59f33a7a71814979f0a8b78d42e158571382f1f117cbd5159f16646e\"),\n (\"/Users/m1/.local/state/mac-storage/leases/pinkha-next-task-stream-255b921a-baseline-r2-20261207-0540-supervisor.json\",\"250d5675e7f709546b1ddda6d5074c77f30ba05cab892b2efa7ae44651a1673e\")\n]\nbefore=[read(p,h) for p,h in expected]\nlocks=[]\nfor name in [\"pinkha-task-stream-255b921a-workspace.lock\",\"pinkha-task-stream-255b921a-private-cache.lock\",\"pinkha-task-stream-255b921a-native.lock\"]:\n p=Path(\"/Users/m1/.local/state/mac-storage/locks\")/name;fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)\n try:\n  s=os.fstat(fd);assert stat.S_ISREG(s.st_mode) and s.st_uid==501\n  fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append({\"path\":str(p),\"free\":True})\n finally:os.close(fd)\nassert [read(p,h) for p,h in expected]==before\nprint(json.dumps({\"schema\":\"pinkha.task-stream-bootstrap-refusal-independent-closure/1\",\"atUTC\":datetime.datetime.now(datetime.timezone.utc).isoformat(),\"readerPID\":os.getpid(),\"readerPGID\":os.getpgrp(),\"bootstrap\":row,\"trueAbsentPaths\":observed,\"oldRawEvidenceStable\":before,\"locks\":locks,\"controllerAndSupervisorNotCreated\":True,\"noMacWrites\":True,\"noNative\":True,\"signalsSent\":False},sort_keys=True))\n"
(p/"read-current-originals.py").write_text(code)
argv=["sudo","-n","-u","ubuntu","-H","ssh","-T","-o","BatchMode=yes","-o","StrictHostKeyChecking=yes","-o","ConnectTimeout=6","scaleway-mac",shlex.join(["/usr/bin/python3","-c",code])]
r={"schema":"pinkha.task-stream-read-only-diagnosis-transport/1","started":datetime.datetime.now(datetime.timezone.utc).isoformat(),"argv":argv,"sourceSHA256":hashlib.sha256(code.encode()).hexdigest(),"signalsSent":False,"closure_pending":True}
out=(p/"stdout.json").open("xb");err=(p/"stderr.txt").open("xb")
handled={signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM};old=signal.pthread_sigmask(signal.SIG_BLOCK,handled)
proc=None
try:
 boot="import os,signal,sys;signal.pthread_sigmask(signal.SIG_SETMASK,"+repr(sorted(map(int,old)))+");os.execvpe(sys.argv[1],sys.argv[1:],os.environ)"
 proc=subprocess.Popen([sys.executable,"-c",boot,*argv],stdin=subprocess.DEVNULL,stdout=out,stderr=err,start_new_session=True)
 r.update(pid=proc.pid,pgid=proc.pid,registered=True)
finally:signal.pthread_sigmask(signal.SIG_SETMASK,old)
end=time.monotonic()+48
while time.monotonic()<end:
 old=signal.pthread_sigmask(signal.SIG_BLOCK,handled)
 try:
  pid,status,usage=os.wait4(proc.pid,os.WNOHANG)
  if pid:
   proc.returncode=os.waitstatus_to_exitcode(status);r.update(exit=proc.returncode,parentReaped=True,signalAuthorityRetired=True)
   break
 finally:signal.pthread_sigmask(signal.SIG_SETMASK,old)
 time.sleep(0.05)
out.close();err.close()
def absent(pid,g):
 try:(os.killpg if g else os.kill)(pid,0);return False
 except ProcessLookupError:return True
 except PermissionError:return False
r.update(pidAbsent=absent(proc.pid,False),groupAbsent=absent(proc.pid,True))
r["closure_pending"]=not(r.get("parentReaped") and r["pidAbsent"] and r["groupAbsent"])
raw=(p/"stdout.json").read_bytes();errors=(p/"stderr.txt").read_bytes()
r.update(stdoutBytes=len(raw),stdoutSHA256=hashlib.sha256(raw).hexdigest(),stderrBytes=len(errors),stderrSHA256=hashlib.sha256(errors).hexdigest(),finished=datetime.datetime.now(datetime.timezone.utc).isoformat())
b=(json.dumps(r,indent=2,sort_keys=True)+"\n").encode();(p/"transport.json").write_bytes(b)
summary={"transportPath":str(p/"transport.json"),"transportSHA256":hashlib.sha256(b).hexdigest(),"transport":{k:v for k,v in r.items() if k!="argv"},"stderr":errors.decode(errors="replace")}
if r.get("exit")==0:summary["actual"]=json.loads(raw)
print(json.dumps(summary))
