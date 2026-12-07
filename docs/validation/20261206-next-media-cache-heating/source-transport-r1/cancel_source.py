import hashlib,json,os,socket,stat
from pathlib import Path
assert socket.gethostname()==CFG["host"] and os.getuid()==os.geteuid()==501
root=Path("/Users/m1/builds/pinkha-next-media-source-controls-255b921a")
assert CFG["control"]==str(root/CFG["attempt"])
allocation=CFG["allocationRecord"]
raw=CFG["allocationRaw"].encode()
assert hashlib.sha256(raw).hexdigest()==CFG["allocationSHA256"] and json.loads(raw)==allocation
assert allocation["schema"]=="pinkha.original-media-source-stage-allocation/1"
assert allocation["status"]=="EXPLICIT_ROOT_SOURCE_STAGE_ALLOCATION"
assert allocation["root_agent_id"]=="agent-47d24eb4e77347f6a89ad79ed46edd17"
assert allocation["sourceSHA"]==CFG["source"] and allocation["attempt"]==CFG["attempt"]
assert allocation["agent_id"]==CFG["agent"] and allocation["conversation_id"]==CFG["conversation"] and allocation["run"]==CFG["run"]
assert allocation["sourceStageSupervisorSHA256"]==CFG["supervisorSHA256"]
assert allocation["sourceStageControllerSHA256"]==CFG["controllerSHA256"]
assert allocation["sourceStageSpecSHA256"]==CFG["sourceSpecSHA256"]
assert allocation["rootAuthorizationReference"]==CFG["rootAuthorizationReference"]
assert allocation["nativeTests"]==0 and allocation["noGeneratorCompilerOrDevice"] is True
for d in [Path("/Users/m1"),Path("/Users/m1/builds")]:
 s=d.lstat();assert stat.S_ISDIR(s.st_mode) and not d.is_symlink() and d.resolve()==d and s.st_uid==501
policy=Path("/Users/m1/AGENTS.md")
s=policy.lstat();assert stat.S_ISREG(s.st_mode) and not policy.is_symlink() and s.st_uid==501
assert hashlib.sha256(policy.read_bytes()).hexdigest()=="0638a5b2a5d5d52aa3c8f7ebe53e87af1fc16eea2e02d9c485c032f36814ef7b"
if not os.path.lexists(root):
 try:root.mkdir(mode=0o700)
 except FileExistsError:pass
s=root.lstat();assert stat.S_ISDIR(s.st_mode) and not root.is_symlink() and root.resolve()==root and s.st_uid==501
p=root/(CFG["attempt"]+".cancel.json")
value={"schema":"pinkha.original-media-source-cancel/1","agent_id":CFG["agent"],"conversation_id":CFG["conversation"],
       "run":CFG["run"],"attempt":CFG["attempt"],"source_sha":CFG["source"],
       "supervisor_sha256":CFG["supervisorSHA256"],"allocation_plan_sha256":CFG["allocationSHA256"],
       "request":"COOPERATIVE_CANCEL_THIS_EXACT_PHASE"}
data=(json.dumps(value,sort_keys=True)+"\n").encode()
if os.path.lexists(p):
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_uid==501 and not p.is_symlink()
 assert p.read_bytes()==data
else:
 with p.open("xb") as f:f.write(data);f.flush();os.fsync(f.fileno())
print(json.dumps({"status":"EXACT_OWNED_COOPERATIVE_REQUEST_RETAINED","path":str(p),"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest(),"signalsSent":False}))
