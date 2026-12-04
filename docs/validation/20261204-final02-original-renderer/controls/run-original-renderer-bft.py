import pathlib,subprocess,json,hashlib,os,time,datetime,signal,shutil,sys
src=pathlib.Path("/Users/m1/builds/pinkha-final02-current-20261203/source")
own=pathlib.Path("/Users/m1/builds/pinkha-final02-original-renderer-23d3abb4-20261204")
e=own/"evidence";project=src/"PinkhaAnyOriginalEditorFinal02Rich23d3.xcodeproj"
receipt=e/"original-renderer-bft-r1.json";log=e/"original-renderer-bft-r1.log"
if receipt.exists() or log.exists():raise RuntimeError("owned BFT output already exists")
def run(args):
 r=subprocess.run(args,capture_output=True,text=True,timeout=10)
 if r.returncode:raise RuntimeError("read-only input check failed: "+r.stderr[:400])
 return r.stdout.strip()
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if run(["git","-C",str(src),"rev-parse","HEAD"])!="0ef04123d753fa1beab0931182d427620bb56e2a":raise RuntimeError("frozen source changed")
if run(["git","-C",str(src),"status","--porcelain","--untracked-files=no"]):raise RuntimeError("protected tracked source changed")
pre=json.loads((e/"preparation-r1.json").read_text())
if pre["status"]!="PREPARED_NOT_BUILT":raise RuntimeError("original preparation not accepted")
for item in pre["after"]:
 p=src/item["path"]
 if digest(p)!=item["sha256"]:raise RuntimeError("protected source/SDK/lock changed: "+item["path"])
for item in pre["generatedFiles"]:
 if digest(src/item["path"])!=item["sha256"]:raise RuntimeError("generated input changed: "+item["path"])
cache=json.loads((e/"package-cache-copy-r1.json").read_text())
if cache["status"]!="COPIED_NOT_RESOLVED":raise RuntimeError("private package cache copy incomplete")
pressure=run(["sysctl","-n","kern.memorystatus_vm_pressure_level"])
if pressure!="1":raise RuntimeError("memory pressure requires new capacity routing")
args=["/Applications/Xcode_27.2.app/Contents/Developer/usr/bin/xcodebuild","build-for-testing","-project",str(project),"-scheme","PinkhaAnyOriginalEditor","-configuration","Debug","-destination","generic/platform=iOS Simulator","-derivedDataPath",str(own/"DerivedData"),"-clonedSourcePackagesDirPath",str(own/"SourcePackages"),"-packageCachePath",str(own/"PackageCache"),"-resultBundlePath",str(e/"original-renderer-bft-r1.xcresult"),"-skipPackageUpdates","-disableAutomaticPackageResolution","-onlyUsePackageVersionsFromResolvedFile","-parallel-testing-enabled","NO","-jobs","1","-hideShellScriptEnvironment","ARCHS=arm64","ONLY_ACTIVE_ARCH=YES"]
env=os.environ.copy();env["DEVELOPER_DIR"]="/Applications/Xcode_27.2.app/Contents/Developer";env["PINKHA_ANY_NATIVE_ARTIFACT"]="verified-unified-managed-complete-rich-v1";env["PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE"]="1";env["PINKHA_MANAGED_COMPLETE_RICH_EDITOR_NATIVE_ACCEPTANCE"]="1"
if env.get("PINKHA_MANAGED_STRUCTURAL_NATIVE_ACCEPTANCE") not in (None,"","0"):raise RuntimeError("incompatible structural fixture option inherited")
rec={"schema":"pinkha-final02-canonical-renderer-bft-v1","sourceCommit":pre["sourceCommit"],"sourceTree":pre["sourceTree"],"startedAtUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"status":"RUNNING","argv":args,"environment":pre["environment"],"preparationReceiptSHA256":digest(e/"preparation-r1.json"),"privatePackageCopyReceiptSHA256":digest(e/"package-cache-copy-r1.json"),"nativeBinary":pre["nativeBinary"],"freeBytesBefore":shutil.disk_usage(src).free,"pressureBefore":pressure,"sourceInputs":pre["after"],"generatedInputs":pre["generatedFiles"],"testInvocations":0,"nativeProducerInvocations":0,"productionActivationChanged":False,"runtimeAcceptance":"NOT_RUN","fullAppAcceptance":"NOT_RUN","scope":"Original generated framework and signed inert UIKit probe build-for-testing only; original false-declaration Debug native fixture. No shipping override or substitute source."}
receipt.write_text(json.dumps(rec,indent=2)+"\n")
start=time.monotonic();deadline=start+3300;timed=False;samples=[];last=0
with log.open("xb") as out:
 proc=subprocess.Popen(args,cwd=src,env=env,stdout=out,stderr=subprocess.STDOUT,start_new_session=True)
 rec["pid"]=proc.pid;rec["pgid"]=proc.pid;receipt.write_text(json.dumps(rec,indent=2)+"\n")
 while proc.poll() is None:
  now=time.monotonic()
  if now-last>=30:
   sample={"atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"elapsedSeconds":round(now-start,2),"freeBytes":shutil.disk_usage(src).free,"load":os.getloadavg(),"logBytes":log.stat().st_size}
   samples.append(sample);(e/"original-renderer-bft-r1-progress.json").write_text(json.dumps(sample,indent=2)+"\n");last=now
  if now>=deadline:
   timed=True
   try:os.killpg(proc.pid,signal.SIGTERM)
   except ProcessLookupError:pass
   try:proc.wait(timeout=10)
   except subprocess.TimeoutExpired:
    try:os.killpg(proc.pid,signal.SIGKILL)
    except ProcessLookupError:pass
    proc.wait(timeout=10)
   break
  time.sleep(2)
 code=proc.wait()
rec["exitCode"]=code;rec["timedOut"]=timed;rec["durationSeconds"]=round(time.monotonic()-start,2);rec["finishedAtUTC"]=datetime.datetime.now(datetime.timezone.utc).isoformat()
rec["status"]="BUILT_NOT_RUN" if code==0 and not timed else "FAILED"
rec["trackedStatusAfter"]=run(["git","-C",str(src),"status","--porcelain","--untracked-files=no"])
rec["protectedAfter"]=[{"path":i["path"],"bytes":(src/i["path"]).stat().st_size,"sha256":digest(src/i["path"])} for i in pre["after"]]
rec["protectedInputsUnchanged"]=rec["protectedAfter"]==pre["after"]
rec["generatedLockAfterSHA256"]=digest(project/"project.xcworkspace/xcshareddata/swiftpm/Package.resolved")
rec["log"]={"path":str(log),"bytes":log.stat().st_size,"sha256":digest(log)}
rec["freeBytesAfter"]=shutil.disk_usage(src).free;rec["samples"]=samples
rec["xctestrun"]=[{"path":str(p),"bytes":p.stat().st_size,"sha256":digest(p)} for p in sorted((own/"DerivedData/Build/Products").glob("*.xctestrun"))]
receipt.write_text(json.dumps(rec,indent=2)+"\n")
lines=log.read_text(errors="replace").splitlines();errors=[x for x in lines if "error:" in x.lower() or "error Domain=" in x or "BUILD FAILED" in x or "TEST BUILD FAILED" in x]
print(json.dumps({"receipt":str(receipt),"receiptSHA256":digest(receipt),"status":rec["status"],"exitCode":code,"timedOut":timed,"durationSeconds":rec["durationSeconds"],"pid":proc.pid,"log":rec["log"],"errors":errors[-14:],"tail":lines[-18:],"protectedInputsUnchanged":rec["protectedInputsUnchanged"],"trackedStatusAfter":rec["trackedStatusAfter"],"generatedLockAfterSHA256":rec["generatedLockAfterSHA256"],"xctestrun":rec["xctestrun"]}))
sys.exit(0 if rec["status"]=="BUILT_NOT_RUN" and rec["protectedInputsUnchanged"] and not rec["trackedStatusAfter"] else 1)
