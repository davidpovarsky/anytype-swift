from pathlib import Path
import subprocess,signal,os,time,json,hashlib,shlex,sys,datetime,stat
p=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-completion-preclaim/baseline-r3-resolve-only-observation-r2/archive-transfer-source/independent-closure")
budget_roots=[
Path("/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-completion-preclaim/native-outer-r6-file-backed-current-peers"),
Path("/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-completion-preclaim/baseline-r3-resolve-only-observation-r1"),
Path("/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-completion-preclaim/baseline-r3-resolve-only-observation-r2"),
Path("/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-native-execution/baseline-r3-20261207-0810")]
owned_before=sum(x.lstat().st_blocks*512 for root in budget_roots for x in [root,*root.rglob("*")])
assert owned_before+57218805+524288<=64*1024**2, "Current exact source allocation cannot hold one immutable archive plus metadata"
p.mkdir(mode=0o700)
source_path=Path('/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-completion-preclaim/baseline-r3-resolve-only-observation-r2/archive-transfer-source/file-backed-observer-input.py')
code=source_path.read_text()
assert hashlib.sha256(code.encode()).hexdigest()=='c16213fc8bee5ee3dcebaea385b8519cd776352751e44f83625cbf7def56ade0'
entry="import sys,hashlib,signal;signal.alarm(20);b=sys.stdin.buffer.read(2097153);assert len(b)==4686 and hashlib.sha256(b).hexdigest()=='c16213fc8bee5ee3dcebaea385b8519cd776352751e44f83625cbf7def56ade0';exec(compile(b,'<task-stream-file-backed-independent-closure>','exec'))"
(p/"read-current-originals.py").write_text(code)
argv=["sudo","-n","-u","ubuntu","-H","ssh","-T","-o","BatchMode=yes","-o","StrictHostKeyChecking=yes","-o","ConnectTimeout=6","scaleway-mac",shlex.join(["/usr/bin/python3","-c",entry])]
r={"schema":"pinkha.task-stream-read-only-diagnosis-transport/1","started":datetime.datetime.now(datetime.timezone.utc).isoformat(),"argv":argv,"sourceSHA256":hashlib.sha256(code.encode()).hexdigest(),"signalsSent":False,"closure_pending":True}
out=(p/"complete-phase.tar.gz").open("xb");err=(p/"stderr.txt").open("xb")
input_fd=os.open(source_path,os.O_RDONLY|os.O_NOFOLLOW);input_stream=os.fdopen(input_fd,"rb")
st=os.fstat(input_fd);assert stat.S_ISREG(st.st_mode) and st.st_uid==0 and st.st_size==4686
assert hashlib.sha256(input_stream.read()).hexdigest()=='c16213fc8bee5ee3dcebaea385b8519cd776352751e44f83625cbf7def56ade0';input_stream.seek(0)
r.update(fileBackedInput={"path":str(source_path),"bytes":4686,"sha256":'c16213fc8bee5ee3dcebaea385b8519cd776352751e44f83625cbf7def56ade0'},remoteArgumentBytes=len(argv[-1].encode()),exactOriginalReaderSHA256="e31bdbf6d9e07b65134fd6aef72abac798633d9dddea44c58ff643bce7b2c809")
handled={signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM};old=signal.pthread_sigmask(signal.SIG_BLOCK,handled)
proc=None
try:
 boot="import os,signal,sys;signal.pthread_sigmask(signal.SIG_SETMASK,"+repr(sorted(map(int,old)))+");os.execvpe(sys.argv[1],sys.argv[1:],os.environ)"
 proc=subprocess.Popen([sys.executable,"-c",boot,*argv],stdin=input_stream,stdout=out,stderr=err,start_new_session=True)
 r.update(pid=proc.pid,pgid=proc.pid,registered=True)
finally:
 try:input_stream.close()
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
archive_path=p/"complete-phase.tar.gz"
a=archive_path.lstat();assert stat.S_ISREG(a.st_mode) and not archive_path.is_symlink() and a.st_size<=57218805
count=0;digest=hashlib.sha256()
with archive_path.open("rb") as handle:
 for block in iter(lambda:handle.read(65536),b""):
  digest.update(block);count+=len(block)
errors=(p/"stderr.txt").read_bytes()
assert len(errors)<=1048576
actual=[json.loads(line) for line in errors.decode().splitlines() if line.strip()] if errors else []
exact=bool(count==57218805 and digest.hexdigest()=="d272e3579af6956d736ca4594f043dfa77a7e9a6701c19cac43324f1535e0cc7")
remote=bool(len(actual)==1 and actual[0].get("status")=="EXACT_ORIGINAL_FAILURE_ARCHIVE_STREAMED" and actual[0].get("exit")==0 and actual[0]["archive"]["sha256"]==digest.hexdigest() and actual[0]["archive"]["bytes"]==count)
r.update(streamContentExact=exact,remoteProofExact=remote,transferQualified=bool(exact and remote and r.get("exit")==0 and not r["closure_pending"]))
r.update(stdoutBytes=count,stdoutSHA256=digest.hexdigest(),stderrBytes=len(errors),stderrSHA256=hashlib.sha256(errors).hexdigest(),finished=datetime.datetime.now(datetime.timezone.utc).isoformat())
b=(json.dumps(r,indent=2,sort_keys=True)+"\n").encode();(p/"transport.json").write_bytes(b)
summary={"transportPath":str(p/"transport.json"),"transportSHA256":hashlib.sha256(b).hexdigest(),"transport":{k:v for k,v in r.items() if k!="argv"},"stderr":errors.decode(errors="replace")}
summary["actual"]=actual
print(json.dumps(summary))
sys.exit(0 if r["transferQualified"] else 1)
