import hashlib,json,os,socket,stat
from pathlib import Path
assert socket.gethostname()==CFG["host"] and os.getuid()==os.geteuid()==501
work=Path(CFG["workspace"]);p=work/"evidence"/(CFG["attempt"]+"-supervisor.cancel.json")
assert p.parent.resolve()==p.parent and p.parent.stat().st_uid==501
ap=Path(CFG["allocationPath"]);st=ap.lstat()
assert stat.S_ISREG(st.st_mode) and not ap.is_symlink() and ap.resolve()==ap and st.st_uid==501 and st.st_size<=1048576
raw=ap.read_bytes();assert hashlib.sha256(raw).hexdigest()==CFG["allocationSHA256"]
a=json.loads(raw)
assert a["status"]=="EXPLICIT_ROOT_ALLOCATION" and a["source_sha"]==CFG["source"]
assert a["attempt"]==CFG["attempt"] and a["agent_id"]==CFG["agent"] and a["conversation_id"]==CFG["conversation"]
value={"schema":"pinkha.original-media-hosted-cancel/1","agent_id":CFG["agent"],"conversation_id":CFG["conversation"],
       "run":CFG["run"],"attempt":CFG["attempt"],"source_sha":CFG["source"],
       "supervisor_sha256":CFG["supervisorSHA256"],"allocation_plan_sha256":CFG["allocationSHA256"],
       "request":"COOPERATIVE_CANCEL_THIS_EXACT_PHASE"}
data=(json.dumps(value,sort_keys=True)+"\n").encode()
if os.path.lexists(p):
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_uid==501 and not p.is_symlink()
 assert p.read_bytes()==data
else:
 with p.open("xb") as f:f.write(data);f.flush();os.fsync(f.fileno())
print(json.dumps({"status":"EXACT_OWNED_COOPERATIVE_REQUEST_RETAINED","path":str(p),"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest(),"signalsSent":False}))
