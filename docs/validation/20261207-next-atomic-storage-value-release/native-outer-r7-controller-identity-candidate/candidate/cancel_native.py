import hashlib,json,os,socket,stat
from pathlib import Path
assert socket.gethostname()==CFG["host"] and os.getuid()==os.geteuid()==501
root=Path("/Users/m1/builds/pinkha-next-atomic-storage-controls-r6-controller-identity-255b921a-f4487ab8")
assert CFG["control"]==str(root/"native-candidate-r6-controller-identity")
assert CFG["attempt"]=="candidate-r6-controller-identity-20261208-f4487ab8"
allocation=CFG["allocationRecord"];raw=CFG["allocationRaw"].encode()
assert hashlib.sha256(raw).hexdigest()==CFG["allocationSHA256"] and json.loads(raw)==allocation
assert allocation["schema"]=="pinkha.atomic-storage-root-native-allocation/1"
assert allocation["authorized"] is True and allocation["attempts"]==1
assert allocation["root_agent_id"]=="agent-47d24eb4e77347f6a89ad79ed46edd17"
for k,v in {"source":CFG["source"],"attempt":CFG["attempt"],"agent_id":CFG["agent"],
            "conversation_id":CFG["conversation"],"run":CFG["run"],"host":CFG["host"],
            "supervisorSHA256":CFG["supervisorSHA256"],"controllerSHA256":CFG["controllerSHA256"],
            "specSHA256":CFG["nativeSpecSHA256"],"rootAuthorizationReference":CFG["rootAuthorizationReference"],
            "rootSourceReviewSHA256":CFG["rootSourceReviewSHA256"]}.items():
    assert allocation[k]==v
assert allocation["candidateAuthorized"] is True
for d in [Path("/Users/m1"),Path("/Users/m1/builds")]:
    s=d.lstat();assert stat.S_ISDIR(s.st_mode) and not d.is_symlink() and d.resolve()==d and s.st_uid==501
policy=Path("/Users/m1/AGENTS.md");s=policy.lstat()
assert stat.S_ISREG(s.st_mode) and not policy.is_symlink() and s.st_uid==501
assert hashlib.sha256(policy.read_bytes()).hexdigest()=="5732d515f02686712a71ddbfaa35e619817971a40abb2a84f861bd41c6293cdc"
if not os.path.lexists(root):
    try:root.mkdir(mode=0o700)
    except FileExistsError:pass
s=root.lstat();assert stat.S_ISDIR(s.st_mode) and not root.is_symlink() and root.resolve()==root and s.st_uid==501
path=root/(CFG["attempt"]+".cancel.json")
value={"schema":"pinkha.atomic-storage-native-cancel/1","agent_id":CFG["agent"],"conversation_id":CFG["conversation"],
       "run":CFG["run"],"attempt":CFG["attempt"],"source_sha":CFG["source"],
       "supervisor_sha256":CFG["supervisorSHA256"],"allocation_plan_sha256":CFG["allocationSHA256"],
       "request":"COOPERATIVE_CANCEL_THIS_EXACT_PHASE"}
data=(json.dumps(value,sort_keys=True)+"\n").encode()
if os.path.lexists(path):
    s=path.lstat();assert stat.S_ISREG(s.st_mode) and s.st_uid==501 and not path.is_symlink()
    assert path.read_bytes()==data
else:
    with path.open("xb") as handle:handle.write(data);handle.flush();os.fsync(handle.fileno())
print(json.dumps({"status":"EXACT_OWNED_COOPERATIVE_REQUEST_RETAINED","path":str(path),"bytes":len(data),
                  "sha256":hashlib.sha256(data).hexdigest(),"signalsSent":False}))
