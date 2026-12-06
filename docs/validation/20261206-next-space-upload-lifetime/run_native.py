#!/usr/bin/env python3
"""Native original Space upload unit acceptance; genuine binary models and full original AsyncTools package."""
import argparse,atexit,datetime,fcntl,hashlib,json,os,pathlib,signal,subprocess,sys,time,uuid
a=argparse.ArgumentParser();a.add_argument("--source",required=True);a.add_argument("--attempt",required=True);a.add_argument("--phase",choices=["build","test"],default="test");a.add_argument("--cohort",choices=["baseline9","candidate18"],required=True);args=a.parse_args()
repo=pathlib.Path(__file__).resolve().parents[3]
work=pathlib.Path("/Users/m1/builds/pinkha-next-upload-255b921a")
d=work/args.attempt;d.mkdir(exist_ok=False)
dev="/Applications/Xcode_27.2.app/Contents/Developer";env=dict(os.environ,DEVELOPER_DIR=dev)
dist=pathlib.Path("/Users/m1/builds/otz-integration-sdk-82e3b3e5/original-editor-producer/build/application50b-debug02-work/distribution")
state=pathlib.Path("/Users/m1/.local/state/mac-storage")
r={"source_sha":args.source,"started_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"status":"PREFLIGHT","scope":"Original SpaceFileUploadService task lifetime: genuine f34 models/full original AsyncTools; original protocol fixture not RPC ACK; no atomic logout/remote rollback/App/picker acceptance","expected_methods":9 if args.cohort=="baseline9" else 18,"cohort":args.cohort}
r["phase"]=args.phase
lease=None;leasepath=None;sim=None;child=None;resolver=None;device_lock=None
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
 for label,owned in [("resolver",resolver),("native",child)]:
  if owned is not None and owned.poll() is None:
   os.killpg(owned.pid,signal.SIGTERM)
   try:owned.wait(timeout=10)
   except subprocess.TimeoutExpired:os.killpg(owned.pid,signal.SIGKILL);owned.wait()
   r["exception_owned_"+label+"_reaped"]=owned.returncode
   save()
 if sim is not None and r.get("dispatch_at") and not r.get("simulator_return_state"):
  shutdown=subprocess.run(["xcrun","simctl","shutdown",sim],capture_output=True,text=True,env=env,timeout=25)
  r["exception_owned_simulator_shutdown"]={"returncode":shutdown.returncode,"stdout":shutdown.stdout,"stderr":shutdown.stderr};save()
 if lease is not None:lease.update(state="finished",finished=now(),exit_code=r.get("exit_code",125),after_bytes=freebytes(),source_head=args.source);ls()
atexit.register(finish)
try:
 assert run(["git","-C",str(repo),"rev-parse","HEAD"])==args.source
 assert not run(["git","-C",str(repo),"status","--porcelain"])
 assert sha(dist/"QUALIFICATION.json")=="dd0a210540d3056170c30f07aa524012e5e906cad64ed98f1bc580ef9fd4198c"
 inputs_dir=work/"inputs";inputs_dir.mkdir(exist_ok=True)
 qualification_input=inputs_dir/"original-sdk-QUALIFICATION.json"
 qualification_bytes=(dist/"QUALIFICATION.json").read_bytes()
 if qualification_input.exists():
  assert qualification_input.read_bytes()==qualification_bytes,"Owned qualification input differs from immutable original"
 else:
  with qualification_input.open("xb") as output:output.write(qualification_bytes)
 assert sha(qualification_input)==sha(dist/"QUALIFICATION.json")
 r["owned_qualification_input"]={"path":str(qualification_input),"original":str(dist/"QUALIFICATION.json"),"sha256":sha(qualification_input),"sdk_mutated":False}
 plan_cmd=["/Users/m1/.local/bin/mac-storage","plan","--workspace",str(work),"--project","Anytype / Pinkha","--profile","OriginalSpaceUpload9-iOS272-f34-Swift642"]
 for path in [repo/"Modules/AsyncTools/Package.swift",repo/"Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved",qualification_input]:
  plan_cmd+=["--dependency-file",str(path)]
 plan=json.loads(run(plan_cmd))
 r["storage_plan_command"]=plan_cmd
 r["storage_plan"]=plan
 wl=(state/"locks"/plan["workspace_lock_key"]).open("a+");fcntl.flock(wl.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
 cl=(work/"native-cache.lock").open("a+");fcntl.flock(cl.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
 package_lock=(state/"locks"/(plan["package_key"]+".packages.lock")).open("a+");fcntl.flock(package_lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
 assert pathlib.Path(plan["packages"]).parent==pathlib.Path("/Users/m1/caches/managed/packages")
 r["package_cache_preexisting"]=pathlib.Path(plan["packages"]).exists()
 cache_owner_path=work/"original-package-cache-owner.json"
 cache_identity={"workspace":str(work),"agent_id":"agent-3f0aa566e5f5467cb3a39b8f30884658","run":"chat-f5a7a372d31b4181a25a185af4a8ccc8","packages":plan["packages"],"derived":plan["derived"],"package_key":plan["package_key"]}
 if pathlib.Path(plan["packages"]).exists() or pathlib.Path(plan["derived"]).exists():
  assert cache_owner_path.is_file(),"NO_DISPATCH: preexisting cache needs actual owned custody, not a matching key alone"
  assert json.loads(cache_owner_path.read_text())["identity"]==cache_identity,"NO_DISPATCH: preexisting cache has another owner"
 elif cache_owner_path.exists():
  assert json.loads(cache_owner_path.read_text())["identity"]==cache_identity
 r["cache_identity"]=cache_identity
 live=[]
 for f in (state/"leases").glob("*.json"):
  try:
   v=json.loads(f.read_text())
   if str(v.get("state",v.get("status",""))).lower() not in ["running","queued","reserved","building"]:continue
   assert isinstance(v.get("estimate_incremental_bytes"),int), "NO_DISPATCH: active allocation has no exact disk estimate"
   live.append({"path":str(f),"lease":v,"identity_not_released":True})
  except (OSError,ValueError) as error:
   raise RuntimeError("NO_DISPATCH: cannot establish an allocation record: "+str(f)) from error
 for item in live:
  workspace=str(item["lease"].get("workspace",""))
  assert not workspace.startswith("/Users/m1/builds/otz-integration-sdk-82e3b3e5/"),"NO_DISPATCH: original producer has an active reservation"
 other=sum(int(x["lease"].get("estimate_incremental_bytes",0)) for x in live)
 original=sum(int(x["lease"].get("estimate_incremental_bytes",0)) for x in live if str(x["lease"].get("workspace","")).startswith("/Users/m1/builds/otz-integration-sdk-82e3b3e5/"))
 own=(3 if args.phase=="build" else 6)*1024**3;shared=4*1024**3;root_archive=0;planned=max(0,10*1024**3-original);free=freebytes()
 r["capacity"]={"free_before":free,"own_peak_increment":own,"shared_os_margin":shared,"root_archive_forecast":root_archive,"planned_original_app_headroom":planned,"other_growth":other,"live_leases":live,"required":own+shared+planned+other+root_archive,"own_peak_memory_estimate":2684354560,"memory_pressure":run(["memory_pressure","-Q"]),"swap":run(["sysctl","vm.swapusage"])}
 assert free>own+shared+planned+other+root_archive,"NO_DISPATCH: measured next phase does not fit live allocations"
 import re,ctypes
 pressure=r["capacity"]["memory_pressure"]
 percent=float(re.search(r"System-wide memory free percentage:\s*(\d+(?:\.\d+)?)%",pressure).group(1))
 ram=int(run(["sysctl","-n","hw.memsize"]))
 available=int(ram*percent/100)
 live_ram=[];unknown_memory=[]
 for item in live:
  value=item["lease"].get("estimate_memory_bytes",item["lease"].get("estimate_incremental_memory_bytes"))
  if value is None:
   unknown_memory.append({"path":item["path"],"workspace":item["lease"].get("workspace"),"profile":item["lease"].get("profile"),"forecast":"UNKNOWN, not zero; canonical mac-storage leases do not require a memory field"})
  else:
   assert isinstance(value,int) and value>=0,"Invalid explicitly declared memory forecast"
   live_ram.append(value)
 r["capacity"]["unquantified_foreign_memory"]=unknown_memory
 r["capacity"]["memory_accounting"]="Measured available memory already reflects current resident use. Preserve all quantified pending forecasts and own/OS margins. Do not infer zero future growth from an absent optional field."
 required_ram=2684354560+2*1024**3+128*1024**2+sum(live_ram)
 r["capacity"].update(memory_free_estimate=available,required_memory_estimate=required_ram,shared_dynamic_memory_margin=2*1024**3,root_source_memory=128*1024**2,root_archive_memory=0,original_future_app_memory="UNKNOWN; original producer explicitly closed build/packing phases; future disk reservation is not a RAM release")
 assert available>required_ram,"NO_DISPATCH: measured memory does not fit this phase"
 import importlib.util
 reader=pathlib.Path(__file__).with_name("native_process_capacity.py")
 spec=importlib.util.spec_from_file_location("original_quick49_process_capacity",reader)
 capacity_reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(capacity_reader)
 r["process_capacity"]=capacity_reader.read_process_capacity(dev,220,d/"process-capacity.json")
 pc=r["process_capacity"]
 # Exact path/argument inspection complements numeric capacity without inferring
 # absence or ownership from process counts. Only relevant matches are retained.
 raw=json.loads((d/"process-capacity.json").read_text())
 pids=set().union(*(set(sample["all"]["pids"]) for sample in raw["samples"]))
 lp=ctypes.CDLL("/usr/lib/libproc.dylib",use_errno=True)
 lp.proc_pidpath.argtypes=[ctypes.c_int,ctypes.c_void_p,ctypes.c_uint32];lp.proc_pidpath.restype=ctypes.c_int
 selected=[]
 for pid in pids:
  buf=ctypes.create_string_buffer(16384)
  n=lp.proc_pidpath(pid,buf,len(buf))
  if n>0:
   path=buf.value.decode(errors="replace")
   if pathlib.Path(path).name in ["xcodebuild","swift-frontend","swift-test","xctest","Simulator"]:
    selected.append({"pid":pid,"executable":path})
 matches=[]
 if selected:
  args_text=run(["ps","-p",",".join(str(x["pid"]) for x in selected),"-o","pid=,command="],timeout=15)
  for line in args_text.splitlines():
   if "/Users/m1/builds/otz-integration-sdk-82e3b3e5/" in line or "7784B887-894C-4A96-A9E1-583059B6585C" in line:
    matches.append({"pid":int(line.split()[0]),"original_sdk_or_handed_device":True})
 r["native_process_ownership_observation"]={"at":now(),"selected_executables":selected,"conflicting_matches":matches}
 assert not matches,"NO_DISPATCH: active original SDK/App or handed-device use"
 # The parent temporarily hands off this one previously qualified device.
 # Its existing owner gate is held; no root build/cache bytes are changed.
 priorwork=pathlib.Path("/Users/m1/builds/pinkha-next-root-255b921a/quick-move-sdk-consumer")
 device_lock=(priorwork/"native-cache.lock").open("a+");fcntl.flock(device_lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
 record=priorwork/"owned-simulator.json"
 assert sha(record)=="e66b7036c063e3ce80d6afc065835845790605b9d21cec866279a5c5a8a20aee"
 handed=json.loads(record.read_text())
 assert handed["udid"]=="7784B887-894C-4A96-A9E1-583059B6585C"
 devices=json.loads(run(["xcrun","simctl","list","devices","available","--json"]))["devices"]
 observed=[x for runtime,ds in devices.items() for x in ds if x["udid"]==handed["udid"] and runtime==handed["runtime"]]
 assert len(observed)==1 and observed[0]["state"]=="Shutdown" and observed[0]["isAvailable"]
 r["temporary_simulator_handoff"]={"previous_owner":handed,"actual_before":observed[0],"authorization":"root conversation conv-255b921a explicit temporary handoff","erase_or_reset":False}

 leasepath=state/"leases"/(plan["job_key"]+".direct-upload-lifetime-"+args.attempt+".json");assert not leasepath.exists()
 lease={**plan,"state":"running","pid":os.getpid(),"started":now(),"estimate_incremental_bytes":own,"estimate_memory_bytes":2684354560,"before_bytes":free,"execution":"original Space upload task-lifetime iOSSimulator component; real f34 binary models/full original AsyncTools; no SDK producer/rollback","agent_id":"agent-3f0aa566e5f5467cb3a39b8f30884658","run":"chat-f5a7a372d31b4181a25a185af4a8ccc8","conversation_id":"conv-255b921ab603498188a57fe1ea49dfdb","estimate_processes":220,"source_head":args.source,"simulator":handed["udid"]}
 ls();save()
 if not cache_owner_path.exists():
  cache_owner_path.write_text(json.dumps({"identity":cache_identity,"created_at":now(),"first_source":args.source,"lease":str(leasepath)},indent=2)+"\n")
 generator=repo/"docs/validation/20261206-next-space-upload-lifetime/prepare_native_project.py"
 r["generator_sha256"]=sha(generator)
 info=json.loads(run([sys.executable,str(generator),"--output",str(d/"project")],timeout=120))
 r["generated"]=info;inputs=json.loads(pathlib.Path(info["inputs"]).read_text())
 sources={p:v["sha256"] for p,v in inputs["sources"].items()}
 r["source_inputs_before"]=sources
 sdkBefore=dict(inputs["sdk_declarations"])
 for name,expected in sdkBefore.items():assert sha(dist/name)==expected
 for name in inputs["framework_closure"]:
  f=dist/"Frameworks"/(name+".framework")
  for parent,dirs,files in os.walk(f):
   for fn in files:
    p=pathlib.Path(parent)/fn
    if p.is_file() and not p.is_symlink():sdkBefore[str(p.relative_to(dist))]=sha(p)
 sdkBefore["QUALIFICATION.json"]=sha(dist/"QUALIFICATION.json");r["sdk_inputs_before"]=sdkBefore
 r["toolchain"]=run([dev+"/Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc","--version"]);assert "swiftlang-6.4.2.1.9" in r["toolchain"]
 if args.phase=="test":
  sim=handed["udid"];r["simulator"]=handed
 else:r["simulator"]=None
 # Resolve the original complete local package in an owned keyed cache.
 resolve_cmd=[dev+"/usr/bin/xcodebuild","-resolvePackageDependencies","-project",info["project"],"-scheme","OriginalSpaceFileUploadValidation","-clonedSourcePackagesDirPath",plan["packages"],"-onlyUsePackageVersionsFromResolvedFile","-skipPackageUpdates"]
 r.update(resolve_command=resolve_cmd,status="RESOLVING_ORIGINAL_PACKAGES");save()
 with (d/"resolve.log").open("wb") as log:
  resolver=subprocess.Popen(resolve_cmd,cwd=repo,stdout=log,stderr=subprocess.STDOUT,env=env,start_new_session=True)
  lease["resolver_pid"]=resolver.pid;ls()
  try:resolve_code=resolver.wait(timeout=240)
  except subprocess.TimeoutExpired:
   os.killpg(resolver.pid,signal.SIGTERM)
   try:resolver.wait(timeout=10)
   except subprocess.TimeoutExpired:os.killpg(resolver.pid,signal.SIGKILL);resolver.wait()
   raise RuntimeError("Owned original-package resolution timed out")
 try:
  os.killpg(resolver.pid,0);resolver_closed=False
 except ProcessLookupError:resolver_closed=True
 r["resolver_group_closed"]=resolver_closed
 assert resolver_closed,"Owned resolver process group remains active"
 r["resolve_exit_code"]=resolve_code;r["resolve_pid"]=resolver.pid;r["resolve_log_sha256"]=sha(d/"resolve.log");save()
 assert resolve_code==0,"Original package resolution failed"
 resolved=pathlib.Path(info["project"])/"project.xcworkspace/xcshareddata/swiftpm/Package.resolved"
 pins={p["identity"]:p for p in json.loads(resolved.read_text())["pins"]}
 expected=inputs["original_dependency_pins"]
 assert set(pins)==set(expected),"Unexpected resolved original-package closure"
 for name in expected:assert pins[name]["state"]["revision"]==expected[name]["state"]["revision"],"Original dependency pin drift: "+name
 r["resolved_pins"]=pins;r["resolved_lock_sha256"]=sha(resolved)
 dependency_before={}
 checkout=pathlib.Path(plan["packages"])/"checkouts"
 actual_repos={}
 for childdir in checkout.iterdir():
  if not childdir.is_dir():continue
  revision=run(["git","-C",str(childdir),"rev-parse","HEAD"])
  actual_repos[revision]=str(childdir)
  assert not run(["git","-C",str(childdir),"status","--porcelain","--untracked-files=all"]),"Dirty original dependency checkout"
  for name in run(["git","-C",str(childdir),"ls-files"]).splitlines():
   p=childdir/name
   if p.is_file():dependency_before[str(p)]=sha(p)
 assert set(actual_repos)==set(p["state"]["revision"] for p in expected.values())
 r["dependency_repositories"]=actual_repos;r["dependency_inputs_before"]=dependency_before
 r["project_list"]=json.loads(run([dev+"/usr/bin/xcodebuild","-list","-json","-project",info["project"],"-clonedSourcePackagesDirPath",plan["packages"],"-disableAutomaticPackageResolution","-onlyUsePackageVersionsFromResolvedFile"],timeout=45))
 assert "OriginalSpaceFileUploadValidation" in r["project_list"]["project"]["schemes"]
 post_live=[]
 for f in (state/"leases").glob("*.json"):
  if f==leasepath:continue
  v=json.loads(f.read_text())
  if str(v.get("state",v.get("status",""))).lower() not in ["running","queued","reserved","building"]:continue
  assert not str(v.get("workspace","")).startswith("/Users/m1/builds/otz-integration-sdk-82e3b3e5/"),"NO_DISPATCH: original App producer reserved the next phase"
  assert isinstance(v.get("estimate_incremental_bytes"),int)
  memory=v.get("estimate_memory_bytes",v.get("estimate_incremental_memory_bytes"))
  assert memory is None or (isinstance(memory,int) and memory>=0),"Invalid explicitly declared memory allocation"
  post_live.append({"path":str(f),"lease":v,"memory":memory})
 pressure_after=run(["memory_pressure","-Q"])
 memory_after=int(ram*float(re.search(r"System-wide memory free percentage:\s*(\d+(?:\.\d+)?)%",pressure_after).group(1))/100)
 required_post_memory=2684354560+2*1024**3+128*1024**2+sum(x["memory"] for x in post_live if x["memory"] is not None)
 r["capacity_after_resolution"]={"free":freebytes(),"memory_pressure":pressure_after,"live_leases":post_live,"required_memory":required_post_memory,"available_memory":memory_after,"unquantified_foreign_memory":[{"path":x["path"],"forecast":"UNKNOWN, not zero"} for x in post_live if x["memory"] is None],"accounting":"Same original measured-memory policy and explicit pending forecasts as first admission"}
 assert memory_after>required_post_memory,"NO_DISPATCH: native memory no longer fits"
 assert r["capacity_after_resolution"]["free"]>own+shared+root_archive+10*1024**3+sum(x["lease"]["estimate_incremental_bytes"] for x in post_live),"NO_DISPATCH: next native disk phase no longer fits"
 post_pc=capacity_reader.read_process_capacity(dev,220,d/"process-capacity-before-native.json")
 r["process_capacity_before_native"]=post_pc
 r["process_count_admission"]="DIAGNOSTIC_ONLY per actual /Users/m1/AGENTS.md mac-process-admission-policy-20261202; no numerical count/headroom/simulator cap"
 current_devices=json.loads(run(["xcrun","simctl","list","devices","available","--json"]))["devices"]
 current_device=[x for ds in current_devices.values() for x in ds if x["udid"]==handed["udid"]]
 assert len(current_device)==1 and current_device[0]["state"]=="Shutdown","NO_DISPATCH: handed device became active"
 save()
 result=d/"OriginalSpaceUploadLifetime.xcresult"
 cmd=[dev+"/usr/bin/xcodebuild","build-for-testing" if args.phase=="build" else "test","-project",info["project"],"-scheme","OriginalSpaceFileUploadValidation","-configuration","Debug","-destination","generic/platform=iOS Simulator" if args.phase=="build" else "platform=iOS Simulator,id="+sim,"-derivedDataPath",plan["derived"],"-resultBundlePath",str(result),"-jobs","1","-parallel-testing-enabled","NO","-disableAutomaticPackageResolution","-onlyUsePackageVersionsFromResolvedFile","-clonedSourcePackagesDirPath",plan["packages"]]
 if args.cohort=="baseline9":
  cmd.append("-only-testing:OriginalSpaceFileUploadTests/SpaceFileUploadCancellationTests")
 else:
  cmd += ["-only-testing:OriginalSpaceFileUploadTests/SpaceFileUploadCancellationTests","-only-testing:OriginalSpaceFileUploadTests/SpaceFileUploadServiceTests"]
 fixture_paths=["AnyTypeTests/Services/SpaceFileUploadCancellationTests.swift"]+([] if args.cohort=="baseline9" else ["AnyTypeTests/Services/SpaceFileUploadServiceTests.swift"])
 expected_names=[]
 for path in fixture_paths:
  text=(repo/path).read_text()
  cls=re.search(r"final class (SpaceFileUpload(?:Cancellation|Service)Tests):",text).group(1)
  expected_names += [cls+"/"+name for name in re.findall(r"    func (test\w+)\(",text)]
 assert len(expected_names)==r["expected_methods"]
 r["expected_case_names"]=expected_names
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
 r["exit_code"]=code
 try:
  os.killpg(child.pid,0);r["child_group_closed"]=False
 except ProcessLookupError:r["child_group_closed"]=True
 assert r["child_group_closed"],"Owned native process group is not closed"
 r["log_sha256"]=sha(d/"xcodebuild.log")
 after={p:sha(repo/p) for p in sources};r["source_inputs_after"]=after;assert after==sources
 dependency_after={p:sha(pathlib.Path(p)) for p in dependency_before};r["dependency_inputs_after"]=dependency_after;assert dependency_after==dependency_before
 assert sha(resolved)==r["resolved_lock_sha256"],"Resolved package lock changed during native execution"
 sdkAfter={p:sha(dist/p) for p in sdkBefore};r["sdk_inputs_after"]=sdkAfter;assert sdkAfter==sdkBefore
 if result.exists():
  for sub in ["summary","tests"]:
   cmd2=["xcrun","xcresulttool","get","test-results",sub,"--path",str(result)]
   rr=subprocess.run(cmd2,capture_output=True,text=True,env=env,timeout=45)
   (d/("xcresult-"+sub+".json")).write_text(rr.stdout)
   (d/("xcresult-"+sub+".stderr")).write_text(rr.stderr)
   r["xcresult_"+sub]={"returncode":rr.returncode,"sha256":sha(d/("xcresult-"+sub+".json"))}
 r.update(status=(("ORIGINAL_UPLOAD_LIFETIME_BUILD_FOR_TESTING_PASS" if code==0 else "BUILD_FOR_TESTING_FAIL") if args.phase=="build" else ("TEST_COMMAND_EXIT_0_PENDING_RESULT_RECONCILIATION" if code==0 else "NATIVE_COMMAND_FAIL")),finished_at=now(),free_after=freebytes())
 if args.phase=="build":r["tests_run"]=0
 save()
 # Release only this owned simulator after its test process has actually ended.
 if sim is not None:
  shutdown=subprocess.run(["xcrun","simctl","shutdown",sim],capture_output=True,text=True,env=env,timeout=25)
  r["own_simulator_shutdown"]={"returncode":shutdown.returncode,"stdout":shutdown.stdout,"stderr":shutdown.stderr}
  actual=json.loads(run(["xcrun","simctl","list","devices","available","--json"]))["devices"]
  returned=[x for ds in actual.values() for x in ds if x["udid"]==sim]
  r["simulator_return_state"]=returned;assert len(returned)==1 and returned[0]["state"]=="Shutdown"
  save()
 print(json.dumps({k:r.get(k) for k in ["status","source_sha","started_at","finished_at","exit_code","child_pid","simulator","log_sha256","xcresult_summary","xcresult_tests","free_after"]}))
 print((d/"xcodebuild.log").read_text()[-4500:])
 sys.exit(code)
except BaseException as e:
 if not isinstance(e,SystemExit):r.update(status="ERROR",error=repr(e),finished_at=now());save();print(json.dumps({"status":"ERROR","error":repr(e),"receipt":str(d/"receipt.json")}))
 raise
