#!/usr/bin/env python3
"""Native helper acceptance using actual product/test files and immutable original binary SDK."""
import argparse,atexit,datetime,fcntl,hashlib,json,os,pathlib,signal,subprocess,sys,time,uuid
a=argparse.ArgumentParser();a.add_argument("--source",required=True);a.add_argument("--attempt",required=True);a.add_argument("--phase",choices=["build","test"],default="test");args=a.parse_args()
repo=pathlib.Path(__file__).resolve().parents[3]
work=pathlib.Path("/Users/m1/builds/pinkha-next-root-255b921a/quick-move-sdk-consumer")
d=work/args.attempt;d.mkdir(exist_ok=False)
dev="/Applications/Xcode_27.2.app/Contents/Developer";env=dict(os.environ,DEVELOPER_DIR=dev)
dist=pathlib.Path("/Users/m1/builds/otz-integration-sdk-82e3b3e5/original-editor-producer/build/application50b-debug02-work/distribution")
state=pathlib.Path("/Users/m1/.local/state/mac-storage")
r={"source_sha":args.source,"started_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"status":"PREFLIGHT","scope":"Original QuickCaptureDraft helper49 with genuine original f34 SDK model closure; no Service/App/UI/device/current-full-SDK acceptance","expected_methods":49}
r["phase"]=args.phase
lease=None;leasepath=None;sim=None
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(cmd,timeout=30):
 p=subprocess.run(cmd,capture_output=True,text=True,env=env,timeout=timeout)
 if p.returncode:raise RuntimeError(json.dumps({"command":cmd,"code":p.returncode,"out":p.stdout[-1500:],"err":p.stderr[-2000:]}))
 return p.stdout.strip()
def save():(d/"receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
def freebytes():return int(run(["df","-k","/System/Volumes/Data"]).splitlines()[-1].split()[3])*1024
def ls():
 if lease is not None:
  p=leasepath.with_suffix(".tmp");p.write_text(json.dumps(lease,indent=2));os.replace(p,leasepath)
def finish():
 if lease is not None:lease.update(state="finished",finished=now(),exit_code=r.get("exit_code",125),after_bytes=freebytes());ls()
atexit.register(finish)
try:
 assert run(["git","-C",str(repo),"rev-parse","HEAD"])==args.source
 assert not run(["git","-C",str(repo),"status","--porcelain"])
 assert sha(dist/"QUALIFICATION.json")=="dd0a210540d3056170c30f07aa524012e5e906cad64ed98f1bc580ef9fd4198c"
 plan=json.loads(run(["/Users/m1/.local/bin/mac-storage","plan","--workspace",str(work),"--project","Anytype / Pinkha","--profile","OriginalQuickMove49-iOS272-f34-Swift642"]))
 r["storage_plan"]=plan
 wl=(state/"locks"/plan["workspace_lock_key"]).open("a+");fcntl.flock(wl.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
 cl=(work/"native-cache.lock").open("a+");fcntl.flock(cl.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
 live=[]
 for f in (state/"leases").glob("*.json"):
  try:
   v=json.loads(f.read_text())
   if v.get("state") not in ["running","queued","reserved","building"]:continue
   assert isinstance(v.get("estimate_incremental_bytes"),int), "NO_DISPATCH: active allocation has no exact disk estimate"
   live.append({"path":str(f),"lease":v,"identity_not_released":True})
  except (OSError,ValueError) as error:
   raise RuntimeError("NO_DISPATCH: cannot establish an allocation record: "+str(f)) from error
 other=sum(int(x["lease"].get("estimate_incremental_bytes",0)) for x in live)
 original=sum(int(x["lease"].get("estimate_incremental_bytes",0)) for x in live if str(x["lease"].get("workspace","")).startswith("/Users/m1/builds/otz-integration-sdk-82e3b3e5/"))
 own=(2 if args.phase=="build" else 6)*1024**3;shared=4*1024**3;planned=max(0,10*1024**3-original);free=freebytes()
 r["capacity"]={"free_before":free,"own_peak_increment":own,"shared_os_margin":shared,"planned_original_app_headroom":planned,"other_growth":other,"live_leases":live,"required":own+shared+planned+other,"own_peak_memory_estimate":2684354560,"memory_pressure":run(["memory_pressure","-Q"]),"swap":run(["sysctl","vm.swapusage"])}
 assert free>own+shared+planned+other,"NO_DISPATCH: measured next phase does not fit live allocations"
 ps=run(["ps","-axo","pid,uid,comm"])
 rows=ps.splitlines()[1:];uidCount=sum(1 for x in rows if len(x.split())>1 and x.split()[1]==str(os.getuid()))
 uidlimit=int(run(["sysctl","-n","kern.maxprocperuid"]));globalLimit=int(run(["sysctl","-n","kern.maxproc"]))
 r["process_capacity"]={"uid_count":uidCount,"uid_limit":uidlimit,"global_count":len(rows),"global_limit":globalLimit,"own_increment_estimate":220}
 assert uidlimit-uidCount>220 and globalLimit-len(rows)>220,"NO_DISPATCH: exact process need"
 leasepath=state/"leases"/(plan["job_key"]+".direct-native49-"+args.attempt+".json");assert not leasepath.exists()
 lease={**plan,"state":"running","pid":os.getpid(),"started":now(),"estimate_incremental_bytes":own,"estimate_memory_bytes":2684354560,"before_bytes":free,"execution":"original source/test iOSSimulator component; genuine sealed binary models; no SDK compiler"}
 ls();save()
 generator=repo/"tools/validation/original_quick_capture_move/prepare_native_project.py"
 r["generator_sha256"]=sha(generator)
 info=json.loads(run([sys.executable,str(generator),"--output",str(d/"project")],timeout=120))
 r["generated"]=info;inputs=json.loads(pathlib.Path(info["inputs"]).read_text())
 sources={p:v["sha256"] for p,v in inputs["sources"].items()}
 r["source_inputs_before"]=sources
 sdkBefore={}
 for module in ["AnytypeCore","Services","ProtobufMessages","SwiftProtobuf","Logger","AppTarget","Factory","SecureService","NotificationsCore","AnyCryptoSwift","BigInt","Crypto","Logging"]:
  for p in (dist/"Modules"/(module+".swiftmodule")).iterdir():
   if p.is_file():sdkBefore[str(p.relative_to(dist))]=sha(p)
 for name in inputs["framework_closure"]:
  f=dist/"Frameworks"/(name+".framework")
  for parent,dirs,files in os.walk(f):
   for fn in files:
    p=pathlib.Path(parent)/fn
    if p.is_file() and not p.is_symlink():sdkBefore[str(p.relative_to(dist))]=sha(p)
 sdkBefore["QUALIFICATION.json"]=sha(dist/"QUALIFICATION.json");r["sdk_inputs_before"]=sdkBefore
 r["toolchain"]=run([dev+"/Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc","--version"]);assert "swiftlang-6.4.2.1.9" in r["toolchain"]
 r["project_list"]=json.loads(run([dev+"/usr/bin/xcodebuild","-list","-json","-project",info["project"]]))
 assert "OriginalQuickCaptureMoveValidation" in r["project_list"]["project"]["schemes"]
 if args.phase=="test":
  simrecord=work/"owned-simulator.json"
  devices=json.loads(run(["xcrun","simctl","list","devices","available","--json"]))["devices"]
  if simrecord.exists():
   identity=json.loads(simrecord.read_text());sim=identity["udid"]
   matches=[x for ds in devices.values() for x in ds if x["udid"]==sim];assert len(matches)==1 and matches[0]["name"]==identity["name"]
  else:
   name="PinkhaNextQuickMove-255b921a"
   assert not any(x["name"]==name for ds in devices.values() for x in ds)
   sim=run(["xcrun","simctl","create",name,"com.apple.CoreSimulator.SimDeviceType.iPhone-17","com.apple.CoreSimulator.SimRuntime.iOS-27-2"]);uuid.UUID(sim)
   identity={"udid":sim,"name":name,"runtime":"com.apple.CoreSimulator.SimRuntime.iOS-27-2","owner":"agent-47d24eb4e77347f6a89ad79ed46edd17","created_at":now()};simrecord.write_text(json.dumps(identity,indent=2)+"\n")
  r["simulator"]=identity;lease["simulator"]=sim;ls()
 else:r["simulator"]=None
 result=d/"OriginalQuickMove49.xcresult"
 cmd=[dev+"/usr/bin/xcodebuild","build-for-testing" if args.phase=="build" else "test","-project",info["project"],"-scheme","OriginalQuickCaptureMoveValidation","-configuration","Debug","-destination","generic/platform=iOS Simulator" if args.phase=="build" else "platform=iOS Simulator,id="+sim,"-derivedDataPath",plan["derived"],"-resultBundlePath",str(result),"-jobs","1","-parallel-testing-enabled","NO","-disableAutomaticPackageResolution"]
 r.update(command=cmd,status="XCODE_RUNNING",dispatch_at=now());save()
 with (d/"xcodebuild.log").open("wb") as log:
  child=subprocess.Popen(cmd,cwd=repo,stdout=log,stderr=subprocess.STDOUT,env=env,start_new_session=True)
  r["child_pid"]=child.pid;lease["child_pid"]=child.pid;ls();save()
  try:code=child.wait(timeout=720)
  except subprocess.TimeoutExpired:
   os.killpg(child.pid,signal.SIGTERM)
   try:child.wait(timeout=10)
   except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);child.wait()
   raise RuntimeError("Owned xcodebuild exceeded720s; terminated only ownedprocessgroup")
 r["exit_code"]=code;r["log_sha256"]=sha(d/"xcodebuild.log")
 after={p:sha(repo/p) for p in sources};r["source_inputs_after"]=after;assert after==sources
 sdkAfter={p:sha(dist/p) for p in sdkBefore};r["sdk_inputs_after"]=sdkAfter;assert sdkAfter==sdkBefore
 if result.exists():
  for sub in ["summary","tests"]:
   cmd2=["xcrun","xcresulttool","get","test-results",sub,"--path",str(result)]
   rr=subprocess.run(cmd2,capture_output=True,text=True,env=env,timeout=45)
   (d/("xcresult-"+sub+".json")).write_text(rr.stdout)
   (d/("xcresult-"+sub+".stderr")).write_text(rr.stderr)
   r["xcresult_"+sub]={"returncode":rr.returncode,"sha256":sha(d/("xcresult-"+sub+".json"))}
 r.update(status=(("ORIGINAL_HELPER49_BUILD_FOR_TESTING_PASS" if code==0 else "BUILD_FOR_TESTING_FAIL") if args.phase=="build" else ("TEST_COMMAND_EXIT_0_PENDING_RESULT_RECONCILIATION" if code==0 else "NATIVE_COMMAND_FAIL")),finished_at=now(),free_after=freebytes())
 if args.phase=="build":r["tests_run"]=0
 save()
 # Release only this owned simulator after its test process has actually ended.
 if sim is not None:
  shutdown=subprocess.run(["xcrun","simctl","shutdown",sim],capture_output=True,text=True,env=env,timeout=25)
  r["own_simulator_shutdown"]={"returncode":shutdown.returncode,"stdout":shutdown.stdout,"stderr":shutdown.stderr};save()
 print(json.dumps({k:r.get(k) for k in ["status","source_sha","started_at","finished_at","exit_code","child_pid","simulator","log_sha256","xcresult_summary","xcresult_tests","free_after"]}))
 print((d/"xcodebuild.log").read_text()[-4500:])
 sys.exit(code)
except BaseException as e:
 if not isinstance(e,SystemExit):r.update(status="ERROR",error=repr(e),finished_at=now());save();print(json.dumps({"status":"ERROR","error":repr(e),"receipt":str(d/"receipt.json")}))
 raise
