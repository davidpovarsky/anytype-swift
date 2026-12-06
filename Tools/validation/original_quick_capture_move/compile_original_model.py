#!/usr/bin/env python3
"""Compile the actual original QuickCaptureDraft against sealed original SDK models.
No alternate model, storage, service implementation or editor is generated.
This stage emits a testable Swift module only; it does not run tests or build the App.
"""
import argparse,atexit,datetime,fcntl,hashlib,json,os,pathlib,plistlib,resource,subprocess,sys,time
ap=argparse.ArgumentParser();ap.add_argument("--source",required=True);ap.add_argument("--attempt",required=True);args=ap.parse_args()
repo=pathlib.Path(__file__).resolve().parents[3]
work=pathlib.Path("/Users/m1/builds/pinkha-next-root-255b921a/quick-move-sdk-consumer")
d=work/args.attempt;d.mkdir(parents=True,exist_ok=False)
sdkbase=pathlib.Path("/Users/m1/builds/otz-integration-sdk-82e3b3e5/original-editor-producer/build/application50b-debug02-work")
dist=sdkbase/"distribution"
developer="/Applications/Xcode_27.2.app/Contents/Developer"
env=dict(os.environ,DEVELOPER_DIR=developer)
state=pathlib.Path("/Users/m1/.local/state/mac-storage")
receipt={"started_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"scope":"Original QuickCaptureDraft source with original sealed f34 SDK model modules; emitted-module typecheck only, zero tests; no App/service/native-runtime acceptance","source_sha":args.source,"sdk_source_sha":"f34d0ffecf613c1219ac5bab00ae2bde2ca03507","status":"PREFLIGHT","controller_sha256":hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest()}
lease=None;leasepath=None
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(cmd,timeout=20):
 p=subprocess.run(cmd,capture_output=True,text=True,timeout=timeout,env=env)
 if p.returncode:raise RuntimeError(json.dumps({"command":cmd,"returncode":p.returncode,"stdout":p.stdout[-2500:],"stderr":p.stderr[-3500:]}))
 return p.stdout.strip()
def save():
 (d/"receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
def writelease():
 if lease is None:return
 temp=leasepath.with_suffix(".tmp");temp.write_text(json.dumps(lease,indent=2));os.replace(temp,leasepath)
def finish():
 if lease is not None:
  lease.update(state="finished",finished=now(),exit_code=receipt.get("exit_code",125),after_bytes=freebytes());writelease()
def freebytes():return int(run(["df","-k","/System/Volumes/Data"]).splitlines()[-1].split()[3])*1024
atexit.register(finish)
try:
 assert run(["git","-C",str(repo),"rev-parse","HEAD"])==args.source
 assert not run(["git","-C",str(repo),"diff","--name-only"])
 assert not run(["git","-C",str(repo),"diff","--cached","--name-only"])
 actual=repo/"Anytype/Sources/ServiceLayer/QuickCapture/QuickCaptureDraft.swift"
 assert sha(actual)=="fa3439886758884570c0fa7d06e6d756165e97b1182d43a802bd0794955c52e9"
 pins={
  "QUALIFICATION.json":"dd0a210540d3056170c30f07aa524012e5e906cad64ed98f1bc580ef9fd4198c",
  "Modules/Services.swiftmodule/arm64-apple-ios-simulator.swiftmodule":"730a83651721dae8010af68a1c7133062f787bbce49e0c99364c7688d7bfd6e9",
  "Modules/ProtobufMessages.swiftmodule/arm64-apple-ios-simulator.swiftmodule":"9b0de9beacf82e2541d03edf6cda9cf58a1d24174590479d3487c8de4d870f48"
 }
 for name,value in pins.items():assert sha(dist/name)==value,name
 modelNames=["AnytypeCore","Services","ProtobufMessages","SwiftProtobuf","Logger","AppTarget","Factory","SecureService","NotificationsCore","AnyCryptoSwift","BigInt","Crypto","Logging"]
 before={}
 for name in modelNames:
  folder=dist/"Modules"/(name+".swiftmodule")
  assert folder.is_dir(),str(folder)
  for p in folder.iterdir():
   if p.is_file():before[str(p.relative_to(dist))]=sha(p)
 before["QUALIFICATION.json"]=sha(dist/"QUALIFICATION.json")
 receipt["original_inputs_before"]=before;receipt["draft_source_sha256"]=sha(actual)
 receipt["swift"]=run([developer+"/Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc","--version"])
 receipt["xcode"]=run([developer+"/usr/bin/xcodebuild","-version"])
 assert "Swift version 6.4.2" in receipt["swift"] and "swiftlang-6.4.2.1.9" in receipt["swift"]
 sdk=run(["/usr/bin/xcrun","--sdk","iphonesimulator","--show-sdk-path"]);receipt["sdk"]=sdk
 receipt["sdk_version"]=run(["/usr/bin/xcrun","--sdk","iphonesimulator","--show-sdk-version"]);assert receipt["sdk_version"]=="27.2"
 plan=json.loads(run(["/Users/m1/.local/bin/mac-storage","plan","--workspace",str(work),"--project","Anytype / Pinkha","--profile","OriginalQuickMove-SDK-f34-Swift642-typecheck"]))
 receipt["storage_plan"]=plan
 wl=(state/"locks"/plan["workspace_lock_key"]).open("a+");fcntl.flock(wl.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
 own=(work/"native-cache.lock").open("a+");fcntl.flock(own.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
 live=[]
 for p in (state/"leases").glob("*.json"):
  try:
   v=json.loads(p.read_text())
   if v.get("state") not in ["running","queued","reserved","building"]:continue
   alive=False
   try:os.kill(int(v.get("pid")),0);alive=True
   except (OSError,ValueError,TypeError):pass
   if alive or v.get("state") in ["queued","reserved"]:live.append({"file":str(p),"lease":v,"live_pid":alive})
  except (OSError,ValueError):pass
 other=sum(int(x["lease"].get("estimate_incremental_bytes",0)) for x in live)
 ownGrowth=512*1024**2;shared=4*1024**3
 originalGrowth=sum(int(x["lease"].get("estimate_incremental_bytes",0)) for x in live if str(x["lease"].get("workspace","")).startswith("/Users/m1/builds/otz-integration-sdk-82e3b3e5/"))
 plannedAppHeadroom=max(0,8*1024**3-originalGrowth)
 free=freebytes();required=ownGrowth+other+plannedAppHeadroom+shared
 receipt["capacity"]={"free_before":free,"own_increment":ownGrowth,"other_live_growth":other,"planned_original_app_headroom_forecast":plannedAppHeadroom,"shared_os_margin":shared,"required":required,"live_leases":live,"memory_pressure":run(["memory_pressure","-Q"]),"swap":run(["sysctl","vm.swapusage"])}
 assert free>required,"NO_DISPATCH: exact current operation forecast does not fit"
 ps=run(["ps","-axo","pid,rss,command"])
 assert not any(str(work) in x and "swift-frontend" in x for x in ps.splitlines()),"owned cache already active"
 leasepath=state/"leases"/(plan["job_key"]+".direct-swiftc-"+args.attempt+".json");assert not leasepath.exists()
 lease={**plan,"derived":str(work/"module-cache"),"state":"running","pid":os.getpid(),"started":now(),"estimate_incremental_bytes":ownGrowth,"estimate_memory_bytes":1536*1024**2,"before_bytes":free,"execution":"actual direct original-source Swift compiler; no framework producer or simulator"}
 writelease()
 pr=sdkbase/"external-consumer/OriginalEditorConsumer.xcodeproj/project.pbxproj"
 configs=json.loads(run(["plutil","-convert","json","-o","-",str(pr)]))["objects"]
 settings=next(v["buildSettings"] for v in configs.values() if v.get("isa")=="XCBuildConfiguration" and "SWIFT_INCLUDE_PATHS" in v.get("buildSettings",{}))
 projectDir=str(sdkbase/"external-consumer")
 def expand(s):return s.replace("$(PROJECT_DIR)",projectDir)
 source=d/"QuickCaptureDraft.swift";source.symlink_to(actual)
 cmd=[developer+"/Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc","-emit-module","-emit-module-path",str(d/"OriginalQuickCaptureMoveValidation.swiftmodule"),"-emit-dependencies","-enable-testing","-module-name","OriginalQuickCaptureMoveValidation","-swift-version","5","-strict-concurrency=complete","-cxx-interoperability-mode=default","-target","arm64-apple-ios27.0-simulator","-sdk",sdk,"-I",str(dist/"Modules"),"-F",str(dist/"Frameworks"),"-module-cache-path",str(work/"module-cache")]
 cmd += [expand(x) for x in settings["OTHER_SWIFT_FLAGS"] if x!="$(inherited)"]
 for p in settings["HEADER_SEARCH_PATHS"]:
  if p!="$(inherited)":cmd += ["-Xcc","-I"+expand(p)]
 cmd += [str(source)]
 receipt.update({"command":cmd,"original_consumer_project_sha256":sha(pr),"status":"COMPILER_RUNNING","dispatch_at":now()});save()
 with (d/"compiler.log").open("wb") as log:
  child=subprocess.Popen(cmd,cwd=d,stdout=log,stderr=subprocess.STDOUT,env=env,start_new_session=True)
  receipt["compiler_pid"]=child.pid;lease["child_pid"]=child.pid;writelease();save()
  try:code=child.wait(timeout=120)
  except subprocess.TimeoutExpired:
   child.terminate();code=child.wait(timeout=10);raise RuntimeError("Owned compiler exceeded120s; terminated only ownchild")
 receipt["exit_code"]=code
 after={name:sha(dist/name) for name in before}
 receipt["original_inputs_after"]=after
 assert after==before,"OriginalSDKinputs changed during compile"
 assert sha(actual)==receipt["draft_source_sha256"],"OriginalDraft changed during compile"
 receipt["log_sha256"]=sha(d/"compiler.log")
 receipt["free_after"]=freebytes();receipt["rusage_children_maxrss_raw"]=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
 receipt["finished_at"]=now()
 receipt["status"]="ORIGINAL_SOURCE_MODEL_MODULE_COMPILE_PASS" if code==0 else "COMPILER_FAIL"
 receipt["tests_run"]=0;receipt["app_service_runtime"]="NOT_RUN"
 receipt["outputs"]=[{"name":p.name,"bytes":p.stat().st_size,"sha256":sha(p)} for p in d.iterdir() if p.is_file() and not p.is_symlink() and p.name!="receipt.json"]
 save();print(json.dumps({k:receipt.get(k) for k in ["status","source_sha","started_at","finished_at","compiler_pid","exit_code","draft_source_sha256","log_sha256","tests_run","free_after"]}));print((d/"compiler.log").read_text()[-4500:])
 sys.exit(code)
except BaseException as e:
 if not isinstance(e,SystemExit):
  receipt.update(status="ERROR",error=repr(e),finished_at=now());save();print(json.dumps({"status":receipt["status"],"error":repr(e),"receipt":str(d/"receipt.json")}))
 raise
