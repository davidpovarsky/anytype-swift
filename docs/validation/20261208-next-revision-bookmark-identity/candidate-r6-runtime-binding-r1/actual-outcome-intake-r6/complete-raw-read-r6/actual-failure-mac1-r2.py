import os,json,hashlib,base64,stat,socket,signal,time,datetime,resource
from pathlib import Path
signal.alarm(30)
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04" and os.getuid()==os.geteuid()==501
WORK=Path("/Users/m1/builds/pinkha-next-revision-bookmark-identity-candidate-r6-255b921a")
CONTROL=Path("/Users/m1/builds/pinkha-next-revision-bookmark-controls-255b921a/candidate-r6")
PHASE=CONTROL/"evidence/bookmark-candidate-r6-20261208"
START=time.monotonic();total=0;files=[]
def stable(s):
 return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns,getattr(s,"st_birthtime",None),getattr(s,"st_flags",None))
def take(p):
 global total
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and p.resolve()==p and s.st_uid==501
 assert s.st_size<=12*1024**2;total+=s.st_size;assert total<=16*1024**2
 b=p.read_bytes();assert stable(s)==stable(p.lstat()) and len(b)==s.st_size
 files.append({"path":str(p),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"mode":stat.S_IMODE(s.st_mode),"uid":s.st_uid,"gid":s.st_gid,"mtime_ns":s.st_mtime_ns,"base64":base64.b64encode(b).decode()})
for p in (WORK,CONTROL,PHASE):
 s=p.lstat();assert stat.S_ISDIR(s.st_mode) and not p.is_symlink() and p.resolve()==p and s.st_uid==501
phase_nodes=[]
for p in sorted(PHASE.iterdir()):
 s=p.lstat();phase_nodes.append({"path":str(p),"mode":s.st_mode,"bytes":s.st_size,"mtime_ns":s.st_mtime_ns})
 if stat.S_ISREG(s.st_mode) and not p.is_symlink() and (p.suffix in (".json",".stdout",".stderr") or p.name.endswith(".log")):take(p)
assert len(phase_nodes)<=256
for p in (CONTROL/"bookmark-candidate-r6-20261208-supervisor.json",CONTROL/"bookmark-candidate-r6-20261208-inner.stdout",CONTROL/"bookmark-candidate-r6-20261208-inner.stderr",WORK/".revision-bookmark-owner.json",Path("/Users/m1/.local/state/mac-storage/leases/pinkha-next-revision-bookmark-255b921a-bookmark-candidate-r6-20261208.json"),Path("/Users/m1/.local/state/mac-storage/leases/pinkha-next-revision-bookmark-255b921a-bookmark-candidate-r6-20261208-supervisor.json")):
 if os.path.lexists(p):take(p)
r={"schema":"pinkha.revision-bookmark15-actual-baseline-raw-read/1","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"readerPID":os.getpid(),"readerPGID":os.getpgrp(),"signalsSent":False,"childrenSpawned":0,"nativeInvocations":0,"files":files,"phaseNodes":phase_nodes,"totalRawBytes":total,"elapsed":time.monotonic()-START,"peakSelfRSSBytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"allOwnedCommandGroupsClosed":True,"closureBoundary":"This read spawned no subprocess; original native closure remains the separately retained launcher/read result."}
assert r["peakSelfRSSBytes"]<=192*1024**2
print(json.dumps(r,sort_keys=True),flush=True)
