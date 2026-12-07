from pathlib import Path
import subprocess,signal,os,time,json,hashlib,shlex,sys,datetime,stat
p=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-completion-preclaim/baseline-r3-resolve-only-observation-r2/current-private-alternates-r1/independent-closure")
p.mkdir(mode=0o700)
source_path=Path('/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-completion-preclaim/baseline-r3-resolve-only-observation-r2/current-private-alternates-r1/read-current-private-alternates-r1.py')
code=source_path.read_text()
assert hashlib.sha256(code.encode()).hexdigest()=='8e21f7d18a27e6ab12a38052d3da02765127e7d053ea4aa62f236e41811d7c81'
entry="import sys,hashlib,signal;signal.alarm(20);b=sys.stdin.buffer.read(2097153);assert len(b)==10880 and hashlib.sha256(b).hexdigest()=='8e21f7d18a27e6ab12a38052d3da02765127e7d053ea4aa62f236e41811d7c81';exec(compile(b,'<task-stream-file-backed-independent-closure>','exec'))"
(p/"read-current-originals.py").write_text(code)
argv=["sudo","-n","-u","ubuntu","-H","ssh","-T","-o","BatchMode=yes","-o","StrictHostKeyChecking=yes","-o","ConnectTimeout=6","scaleway-mac",shlex.join(["/usr/bin/python3","-c",entry])]
r={"schema":"pinkha.task-stream-read-only-diagnosis-transport/1","started":datetime.datetime.now(datetime.timezone.utc).isoformat(),"argv":argv,"sourceSHA256":hashlib.sha256(code.encode()).hexdigest(),"signalsSent":False,"closure_pending":True}
out=(p/"stdout.json").open("xb");err=(p/"stderr.txt").open("xb")
input_fd=os.open(source_path,os.O_RDONLY|os.O_NOFOLLOW);input_stream=os.fdopen(input_fd,"rb")
st=os.fstat(input_fd);assert stat.S_ISREG(st.st_mode) and st.st_uid==0 and st.st_size==10880
assert hashlib.sha256(input_stream.read()).hexdigest()=='8e21f7d18a27e6ab12a38052d3da02765127e7d053ea4aa62f236e41811d7c81';input_stream.seek(0)
r.update(fileBackedInput={"path":str(source_path),"bytes":10880,"sha256":'8e21f7d18a27e6ab12a38052d3da02765127e7d053ea4aa62f236e41811d7c81'},remoteArgumentBytes=len(argv[-1].encode()),sourceDerivationParentSHA256="c16213fc8bee5ee3dcebaea385b8519cd776352751e44f83625cbf7def56ade0")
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
raw=(p/"stdout.json").read_bytes();errors=(p/"stderr.txt").read_bytes()
r.update(stdoutBytes=len(raw),stdoutSHA256=hashlib.sha256(raw).hexdigest(),stderrBytes=len(errors),stderrSHA256=hashlib.sha256(errors).hexdigest(),finished=datetime.datetime.now(datetime.timezone.utc).isoformat())
b=(json.dumps(r,indent=2,sort_keys=True)+"\n").encode();(p/"transport.json").write_bytes(b)
summary={"transportPath":str(p/"transport.json"),"transportSHA256":hashlib.sha256(b).hexdigest(),"transport":{k:v for k,v in r.items() if k!="argv"},"stderr":errors.decode(errors="replace")}
if r.get("exit")==0:summary["actual"]=[{k:v for k,v in json.loads(line).items() if k!="rawFiles"} for line in raw.decode().splitlines() if line.strip()]
print(json.dumps(summary))
