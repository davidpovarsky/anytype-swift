import pathlib,os,socket,json,subprocess,hashlib,time,datetime,signal,resource,re,base64,zlib
P=pathlib.Path;start=time.monotonic();deadline=start+60
assert socket.gethostname()=="b9c3396a-d75c-4700-870e-9cb7387c97ae" and os.getuid()==501
X=P("/Applications/Xcode_27.2.app/Contents/Developer");assert X.is_dir()
DIST=P("/Users/m1/builds/otz-integration-sdk-82e3b3e5/original-editor-producer/build/application50b-debug02-work/distribution")
env=dict(os.environ,DEVELOPER_DIR=str(X),LC_ALL="C")
def digest(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for b in iter(lambda:f.read(1048576),b""):h.update(b)
 return h.hexdigest()
assert digest(DIST/"QUALIFICATION.json")=="dd0a210540d3056170c30f07aa524012e5e906cad64ed98f1bc580ef9fd4198c"
out={"schema":"pinkha-original-swift-concurrency-runtime-route-read/1","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"host":socket.gethostname(),"scope":"READ_ONLY_NO_LINK_NO_LOAD_NO_TESTS","commands":[],"loadCommands":[],"files":[],"runtimeCandidates":[]}
def run(argv,accepted=(0,)):
 p=subprocess.Popen(argv,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,start_new_session=True)
 try:o,e=p.communicate(timeout=max(0.1,min(15,deadline-time.monotonic())))
 except BaseException:
  try:os.killpg(p.pid,signal.SIGTERM)
  except ProcessLookupError:pass
  try:o,e=p.communicate(timeout=3)
  except subprocess.TimeoutExpired:
   try:os.killpg(p.pid,signal.SIGKILL)
   except ProcessLookupError:pass
   o,e=p.communicate(timeout=3)
  raise
 c={"argv":argv,"pid":p.pid,"pgid":p.pid,"exit":p.returncode,"stdoutSHA256":hashlib.sha256(o).hexdigest(),"stderr":e.decode(errors="replace")}
 for k,fn in [("pidState",os.kill),("groupState",os.killpg)]:
  try:fn(p.pid,0);c[k]="PRESENT"
  except ProcessLookupError:c[k]="ESRCH"
 assert c["pidState"]==c["groupState"]=="ESRCH"
 out["commands"].append(c)
 assert p.returncode in accepted,(argv,p.returncode,e.decode(errors="replace"))
 return o.decode()
sdk=P(run(["/usr/bin/xcrun","--sdk","iphonesimulator","--show-sdk-path"]).strip());out["sdk"]=str(sdk)
for rel in ["AmplitudeCore.framework/AmplitudeCore","AnytypeOriginalEditor.framework/AnytypeOriginalEditor"]:
 p=DIST/"Frameworks"/rel;before=p.stat()
 raw=run(["/usr/bin/otool","-arch","arm64","-l",str(p)])
 blocks=raw.split("Load command")
 selected=[x for x in blocks if any(k in x for k in ["LC_RPATH","LC_BUILD_VERSION","libswift_Concurrency.dylib"])]
 after=p.stat();assert (before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns)
 out["loadCommands"].append({"path":str(p),"bytes":before.st_size,"sha256OfCompleteLoadCommandOutput":hashlib.sha256(raw.encode()).hexdigest(),"selectedCompleteCommands":selected,"rpaths":re.findall(r"\bcmd LC_RPATH\s+cmdsize \d+\s+path (.*?) \(offset",raw)})
project=DIST.parent/"external-consumer/OriginalEditorConsumer.xcodeproj/project.pbxproj"
if project.is_file():
 raw=project.read_text();lines=raw.splitlines();seen=set()
 for i,line in enumerate(lines):
  if any(k in line for k in ["LD_RUNPATH_SEARCH_PATHS","ALWAYS_EMBED_SWIFT_STANDARD_LIBRARIES","SWIFT_VERSION","IPHONEOS_DEPLOYMENT_TARGET"]):seen.update(range(max(0,i-1),min(len(lines),i+7)))
 out["originalConsumer"]={"path":str(project),"sha256":digest(project),"literalLines":[str(i+1)+": "+lines[i] for i in sorted(seen)]}
for p in [sdk/"usr/lib/swift/libswift_Concurrency.tbd",X/"Toolchains/XcodeDefault.xctoolchain/usr/lib/swift/iphonesimulator/libswift_Concurrency.dylib",X/"Toolchains/XcodeDefault.xctoolchain/usr/lib/swift-5.5/iphonesimulator/libswift_Concurrency.dylib",P("/usr/lib/swift/libswift_Concurrency.dylib")]:
 r={"path":str(p),"exists":p.exists(),"symlink":p.is_symlink()}
 if p.is_file():
  r.update(bytes=p.stat().st_size,sha256=digest(p))
  if p.suffix==".tbd":r["header"]=p.read_text().splitlines()[:20]
 out["files"].append(r)
for tool in ["dyld_shared_cache_util","dyld_info"]:
 result=run(["/usr/bin/xcrun","--find",tool],accepted=(0,72));out[tool]=result.strip()
roots=[P("/Library/Developer/CoreSimulator/Profiles/Runtimes")]
vol=P("/Library/Developer/CoreSimulator/Volumes")
if vol.is_dir():
 for v in vol.iterdir():
  c=v/"Library/Developer/CoreSimulator/Profiles/Runtimes"
  if c.is_dir():roots.append(c)
for root in roots:
 if not root.is_dir():continue
 for runtime in root.glob("*.simruntime"):
  info=runtime/"Contents/Info.plist"
  import plistlib
  meta=plistlib.loads(info.read_bytes()) if info.is_file() else {}
  item={"path":str(runtime),"version":meta.get("CFBundleShortVersionString"),"identifier":meta.get("CFBundleIdentifier"),"dyldDirectories":[]}
  rr=runtime/"Contents/Resources/RuntimeRoot"
  for d in [rr/"System/Library/dyld",rr/"System/Library/Caches/com.apple.dyld",rr/"usr/lib"]:
   if d.is_dir():
    entries=[{"name":p.name,"bytes":p.stat().st_size,"symlink":p.is_symlink()} for p in d.iterdir() if "dyld" in p.name or "swift_Concurrency" in p.name]
    item["dyldDirectories"].append({"path":str(d),"entries":entries})
  out["runtimeCandidates"].append(item)
assert digest(DIST/"QUALIFICATION.json")=="dd0a210540d3056170c30f07aa524012e5e906cad64ed98f1bc580ef9fd4198c"
out.update(finished=datetime.datetime.now(datetime.timezone.utc).isoformat(),elapsed=time.monotonic()-start,peakRSS=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,childPeakRSS=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
raw=json.dumps(out,sort_keys=True).encode()
print(json.dumps({"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"data":base64.b64encode(zlib.compress(raw)).decode(),"summary":{"loadCommands":out["loadCommands"],"files":out["files"],"dyld_shared_cache_util":out.get("dyld_shared_cache_util"),"dyld_info":out.get("dyld_info"),"runtimeCandidates":out["runtimeCandidates"],"originalConsumer":out.get("originalConsumer"),"peakRSS":out["peakRSS"],"childPeakRSS":out["childPeakRSS"],"elapsed":out["elapsed"],"commands":len(out["commands"])}}))
