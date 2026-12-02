import pathlib,subprocess,os,json,time,datetime,hashlib,shutil,fcntl,signal
root=pathlib.Path("/mnt/development/projects/pro02-managed-transport-proof-20261202")
original=pathlib.Path("/mnt/development/projects/pro02-native-process-reopen-20261202")
ev=pathlib.Path("/mnt/development/projects/evidence/pro02-managed-transport-proof-20261202")
pin="297b926fd94e38c9c23d6c139157387aa5397682"
go="/home/ubuntu/go/pkg/mod/golang.org/toolchain@v0.0.1-go1.27.4.linux-amd64/bin/go"
ev.mkdir(parents=True,exist_ok=True)
lock=(ev/"transport-r1.lock").open("x");fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB);lock.write(str(os.getpid()));lock.flush()
result={"source":pin,"status":"PREFLIGHT","pid":os.getpid(),"startedAtUTC":datetime.datetime.now(datetime.timezone.utc).isoformat()}
t0=time.monotonic()
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def git(p,*a):return subprocess.check_output(["git","-C",str(p),*a],text=True,timeout=30).strip()
try:
 assert not (ev/"transport-r1.result.json").exists(),"existing terminal evidence"
 assert git(root,"rev-parse","HEAD")==pin
 assert not git(root,"status","--porcelain=v1")
 assert git(original,"rev-parse","HEAD")=="3df6d773b9e96dce6dd08da6bbaeb807bcd2a34f"
 assert not git(original,"status","--porcelain=v1")
 modules=[root/"sync",original/"heart",original/"any",original/"any/.runtime-artifacts/sdk-source"]
 work=ev/"transport-r1.go.work"
 with work.open("x") as f:f.write("go 1.27.4\n\nuse (\n"+"".join(" "+str(p)+"\n" for p in modules)+")\n")
 workSum=ev/"transport-r1.go.work.sum"
 sourceSum=original/"go.work.sum"
 assert sha(sourceSum)=="400d10fbc5ead0bcd55d9450c791aa3ad6c79415b7aee7fabb501ad0f90587c1"
 with workSum.open("xb") as f:f.write(sourceSum.read_bytes())
 paths=[p/n for p in modules for n in ["go.mod","go.sum"]]+[original/"go.work",original/"go.work.sum",work,workSum]
 locks={str(p):sha(p) for p in paths}
 env=os.environ.copy()
 env.update({"GOTOOLCHAIN":"local","GOPATH":"/home/ubuntu/go","GOMODCACHE":"/home/ubuntu/go/pkg/mod","GOCACHE":"/home/ubuntu/.cache/go-build","GOWORK":str(work),"GOPROXY":"off","GOMAXPROCS":"2"})
 filters="^(TestManagedReadPolicy.*|TestPermitBindsSingleStreamAndConnectionLifetime|TestPermitCannotCompleteWithoutExactPrincipal|TestHandshake|TestHandshakeIncompatibleVersion|TestYamuxTransport_Dial|TestQuicTransport_Dial|TestIrohTransport_ClientsProveIdentity|TestIrohTransport_ExpectedPeerIdMismatch)$"
 packages=["./net/secureservice","./net/secureservice/internal/managedtransport","./net/transport/yamux","./net/transport/quic","./net/transport/iroh"]
 argv=[go,"test","-mod=readonly","-race","-p=2","-count=1","-json","-timeout=180s","-run",filters,*packages]
 selectedFiles=git(root,"diff","--name-only","5807ad5d23e7c842bb4c92e58dbee44f4823f2d7.."+pin).splitlines()
 inp={"source":pin,"base":"5807ad5d23e7c842bb4c92e58dbee44f4823f2d7","unchangedCompanionSource":git(original,"rev-parse","HEAD"),"cwd":str(root/"sync"),"command":argv,"environment":{k:env[k] for k in ["GOTOOLCHAIN","GOPATH","GOMODCACHE","GOCACHE","GOWORK","GOPROXY","GOMAXPROCS"]},"moduleLocks":locks,"sourceFiles":{p:sha(root/p) for p in selectedFiles},"freeDiskBytes":shutil.disk_usage(root).free,"scope":"13 new managed/binding top-level methods plus directly affected original secure/transport controls; no Space ACL or composed application acceptance; prior unchanged product cohorts excluded"}
 with (ev/"transport-r1.input.json").open("x") as f:json.dump(inp,f,indent=2);f.write("\n")
 result.update(status="RUNNING",inputSHA256=sha(ev/"transport-r1.input.json"))
 (ev/"transport-r1.running.json").write_text(json.dumps(result,indent=2)+"\n")
 with (ev/"transport-r1.jsonl").open("x") as log:
  proc=subprocess.Popen(argv,cwd=root/"sync",env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
  result["goPID"]=proc.pid
  (ev/"transport-r1.running.json").write_text(json.dumps(result,indent=2)+"\n")
  try:code=proc.wait(timeout=900)
  except subprocess.TimeoutExpired:
   os.killpg(proc.pid,signal.SIGTERM)
   try:proc.wait(timeout=10)
   except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
   raise
 result["exitCode"]=code
 result["locksUnchanged"]=locks=={str(p):sha(p) for p in paths}
 result["sourceStillClean"]=git(root,"rev-parse","HEAD")==pin and not git(root,"status","--porcelain=v1")
 passed=[];failed=[];skipped=[];packageResults=[]
 for line in (ev/"transport-r1.jsonl").read_text().splitlines():
  try:v=json.loads(line)
  except json.JSONDecodeError:continue
  action=v.get("Action")
  if action in ["pass","fail","skip"]:
   if v.get("Test"):{"pass":passed,"fail":failed,"skip":skipped}[action].append({"package":v["Package"],"test":v["Test"],"seconds":v.get("Elapsed")})
   else:packageResults.append({k:v.get(k) for k in ["Package","Action","Elapsed"]})
 result.update(passed=passed,failed=failed,skipped=skipped,packages=packageResults)
 result["topLevelPassCount"]=sum("/" not in x["test"] for x in passed)
 result["status"]="PASS" if code==0 and result["locksUnchanged"] and result["sourceStillClean"] and passed and len(packageResults)==len(packages) else ("SETUP_FAILED_BEFORE_TESTS" if not passed and not failed else "FAILED")
except Exception as e:
 result.update(status="FAILED",errorType=type(e).__name__,error=str(e))
result.update(finishedAtUTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),seconds=time.monotonic()-t0)
if (ev/"transport-r1.jsonl").exists():result["logSHA256"]=sha(ev/"transport-r1.jsonl")
with (ev/"transport-r1.result.json").open("x") as f:json.dump(result,f,indent=2);f.write("\n")
print(json.dumps(result))
if result["status"]!="PASS":raise SystemExit(1)
