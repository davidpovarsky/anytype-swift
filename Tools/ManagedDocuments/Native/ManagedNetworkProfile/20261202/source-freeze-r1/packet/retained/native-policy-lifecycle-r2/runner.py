import pathlib,subprocess,os,json,time,datetime,hashlib,shutil,fcntl,signal
root=pathlib.Path("/mnt/development/projects/pro02-managed-native-policy-lifecycle-20261202")
ev=pathlib.Path("/mnt/development/projects/evidence/pro02-managed-native-policy-lifecycle-20261202/native-r2")
pin="cebf6e653cf00c712c2e665c288688738b33f8c7"
go="/home/ubuntu/go/pkg/mod/golang.org/toolchain@v0.0.1-go1.27.4.linux-amd64/bin/go"
expected_go="de0ae3e082ce7599eae4fb69fa2ef1e43b8f31ffd3fce62cdf81930aa9005050"
selected=["TestBoundManagedReadPolicyLifecycle"]
ev.mkdir(parents=True,exist_ok=True)
lock=(ev/"dispatch.lock").open("x")
fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
lock.write(str(os.getpid()));lock.flush()
start=time.monotonic()
result={"schema":"pro02-bound-native-policy-result-v1","sourceCommit":pin,"status":"PREFLIGHT","startedAt":datetime.datetime.now(datetime.timezone.utc).isoformat(),"controllerPID":os.getpid()}
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def git(*a):return subprocess.check_output(["git","-C",str(root),*a],text=True,timeout=30)
def write(name,value):
 with (ev/name).open("x") as f:json.dump(value,f,indent=2);f.write("\n")
proc=None
try:
 assert not (ev/"result.json").exists(),"terminal evidence already exists"
 assert git("rev-parse","HEAD").strip()==pin
 assert git("status","--porcelain=v1","--untracked-files=all")==""
 assert sha(go)==expected_go
 assert sha(root/"go.work")=="865cb1c5300767b9849ad3d2d669af239b66a50aeda717e4c4bda47e991a2672"
 assert sha(root/"go.work.sum")=="400d10fbc5ead0bcd55d9450c791aa3ad6c79415b7aee7fabb501ad0f90587c1"
 assert sha(root/"any/.runtime-artifacts/sdk-source/e2e/local.yml")=="a3fe3c21144c2c82afa03b58014752c6bca6e5a9f3e69a1bc1b2b38415434756"
 paths=[p for p in git("ls-tree","-rz","--name-only",pin,"--","sync","heart","any").split("\0") if p]
 assert len(paths)==5258
 source={p:sha(root/p) for p in paths}
 write("source-manifest.json",{"sourceCommit":pin,"sourceTree":git("rev-parse","HEAD^{tree}").strip(),"files":source})
 modules=["sync","heart","any","any/.runtime-artifacts/sdk-source"]
 locks={p:sha(root/p) for p in ["go.work","go.work.sum"]+[str(pathlib.Path(m)/n) for m in modules for n in ["go.mod","go.sum"]]}
 env=os.environ.copy()
 overrides={"GOTOOLCHAIN":"local","GOPATH":"/home/ubuntu/go","GOMODCACHE":"/home/ubuntu/go/pkg/mod","GOCACHE":"/home/ubuntu/.cache/go-build","GOWORK":str(root/"go.work"),"GOPROXY":"off","GOMAXPROCS":"2"}
 env.update(overrides)
 argv=[go,"test","-tags=mobile,gomobile","-race","-mod=readonly","-p=2","-count=1","-json","-timeout=6m","-run","^("+"|".join(selected)+")$","./mobile/android"]
 inp={"schema":"pro02-bound-native-policy-input-v1","sourceCommit":pin,"sourceTree":git("rev-parse","HEAD^{tree}").strip(),"runnerSHA256":sha(__file__),"sourceManifestSHA256":sha(ev/"source-manifest.json"),"toolchainSHA256":sha(go),"command":argv,"cwd":str(root/"any"),"environmentOverrides":overrides,"moduleLocks":locks,"selectedMethods":selected,"sourceCount":len(source),"freeDiskBytes":shutil.disk_usage(root).free,"scope":"one original bound-start/auth/native secured-peer lifecycle; unknown refusal, legacy-seven off, explicit-eight V1, drain and sameDB restart","excluded":["local raw ACL cohort","local NodeConf cohort","transport19 cohort","two passed managed content peer cohorts","live coordinator consensus","generated Apple ABI","Swift host selection","three-application acceptance","global remote ACK"]}
 write("input.json",inp)
 result.update(status="RUNNING",inputSHA256=sha(ev/"input.json"),runnerSHA256=sha(__file__),sourceManifestSHA256=sha(ev/"source-manifest.json"))
 (ev/"running.json").write_text(json.dumps(result,indent=2)+"\n")
 with (ev/"stdout.jsonl").open("x") as log:
  proc=subprocess.Popen(argv,cwd=root/"any",env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
  result["goPID"]=proc.pid
  (ev/"running.json").write_text(json.dumps(result,indent=2)+"\n")
  try:code=proc.wait(timeout=1080)
  except subprocess.TimeoutExpired:
   os.killpg(proc.pid,signal.SIGTERM)
   try:proc.wait(timeout=10)
   except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
   raise
 result["exitCode"]=code
 result["headAfter"]=git("rev-parse","HEAD").strip()
 result["gitStatusAfter"]=git("status","--porcelain=v1","--untracked-files=all")
 after={p:sha(root/p) for p in paths}
 result["sourceChangedPaths"]=[p for p in source if source[p]!=after.get(p)]
 result["locksUnchanged"]=locks=={p:sha(root/p) for p in locks}
 result["sourceUnchanged"]=result["headAfter"]==pin and not result["gitStatusAfter"] and not result["sourceChangedPaths"]
 passed=[];failed=[];skipped=[];packages=[];started=[]
 for line in (ev/"stdout.jsonl").read_text().splitlines():
  try:v=json.loads(line)
  except json.JSONDecodeError:continue
  action=v.get("Action")
  if action=="run" and v.get("Test"):started.append(v["Test"])
  if action in ["pass","fail","skip"]:
   if v.get("Test"):{"pass":passed,"fail":failed,"skip":skipped}[action].append({"test":v["Test"],"package":v["Package"],"seconds":v.get("Elapsed")})
   else:packages.append({k:v.get(k) for k in ["Package","Action","Elapsed"]})
 top=[v["test"] for v in passed if "/" not in v["test"]]
 result.update(passed=passed,failed=failed,skipped=skipped,packages=packages,started=started,topLevelPassCount=len(top))
 passed_all=code==0 and sorted(top)==sorted(selected) and not failed and not skipped and len(packages)==1 and packages[0]["Action"]=="pass" and result["locksUnchanged"] and result["sourceUnchanged"]
 result["status"]="PASS" if passed_all else ("SETUP_FAILED_BEFORE_TESTS" if not started else "FAILED")
except Exception as e:
 result.update(status="FAILED",errorType=type(e).__name__,error=str(e))
finally:
 result.update(endedAt=datetime.datetime.now(datetime.timezone.utc).isoformat(),wallSeconds=time.monotonic()-start)
 if (ev/"stdout.jsonl").exists():result["logSHA256"]=sha(ev/"stdout.jsonl")
 write("result.json",result)
 print(json.dumps(result))
if result["status"]!="PASS":raise SystemExit(1)
