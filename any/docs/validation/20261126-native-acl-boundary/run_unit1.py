from pathlib import Path
import subprocess,json,os,time,hashlib,signal
root=Path("/mnt/development/projects/worktrees/any-t2-permission-boundary-20261126")
out=Path("/mnt/development/projects/evidence/t2-native-permission-boundary-20261126/unit-attempt1")
out.mkdir(mode=0o700,exist_ok=False)
inputs=[root/"internal/server/handlers_common.go",root/"internal/server/handlers_native_acl_error_test.go",root/"go.mod",root/"go.sum"]
before={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
env=os.environ.copy();env.update(GOTOOLCHAIN="local",GOMAXPROCS="2",GOMODCACHE="/root/go/pkg/mod",GOCACHE=str(out.parent/"go-cache"),GOFLAGS="-mod=readonly",GOPROXY="https://proxy.golang.org,direct")
cmd=["/usr/local/bin/go","test","-json","-count=1","-p","1","-timeout","5m","-run","TestSdkOpError_|TestOpError_CoordinatorLimitReached|TestPinkhaAuthorizedOperationReadError","./internal/server"]
started=time.time();receipt={"status":"FAIL","command":cmd,"sourceBefore":before,"startedAtEpoch":started,"environment":{k:env[k] for k in ["GOTOOLCHAIN","GOMAXPROCS","GOMODCACHE","GOCACHE","GOFLAGS","GOPROXY"]}}
with (out/"original-go.jsonl").open("xb") as log:
 p=subprocess.Popen(cmd,cwd=root,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
 receipt.update(pid=p.pid,pgid=os.getpgid(p.pid));(out/"started.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
 try:rc=p.wait(timeout=900)
 except subprocess.TimeoutExpired:
  os.killpg(p.pid,signal.SIGTERM)
  try:rc=p.wait(timeout=10)
  except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);rc=p.wait()
  receipt["timeout"]=True
after={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
events=[]
for line in (out/"original-go.jsonl").read_text(errors="replace").splitlines():
 try:events.append(json.loads(line))
 except json.JSONDecodeError:pass
for action in ["run","pass","fail","skip"]:
 receipt[action]=[x["Test"] for x in events if x.get("Action")==action and x.get("Test")]
receipt["packagePass"]=any(x.get("Action")=="pass" and not x.get("Test") for x in events)
try:os.killpg(p.pid,0);receipt["ownedGroupAbsent"]=False
except ProcessLookupError:receipt["ownedGroupAbsent"]=True
receipt.update(exitCode=rc,elapsedSeconds=time.time()-started,sourceAfter=after,sourceUnchanged=before==after,logSHA256=hashlib.sha256((out/"original-go.jsonl").read_bytes()).hexdigest())
if rc==0 and receipt["packagePass"] and before==after and receipt["ownedGroupAbsent"] and not receipt["fail"] and not receipt["skip"]:receipt["status"]="PASS"
(out/"RESULT.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
print(json.dumps(receipt))
