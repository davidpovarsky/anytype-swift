import os,sys,json,pathlib,hashlib,subprocess,time,datetime,socket,resource,signal,collections
P=pathlib.Path
assert socket.gethostname()=="b9c3396a-d75c-4700-870e-9cb7387c97ae" and os.getuid()==os.geteuid()==501
DIST=P("/Users/m1/builds/otz-integration-sdk-82e3b3e5/original-editor-producer/build/application50b-debug02-work/distribution")
expected="dd0a210540d3056170c30f07aa524012e5e906cad64ed98f1bc580ef9fd4198c"
begin=time.monotonic();deadline=begin+90
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sig(p):
 s=p.stat()
 return [s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def digest(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for chunk in iter(lambda:f.read(1024*1024),b""):
   assert time.monotonic()<deadline,"Read-only inventory deadline"
   h.update(chunk)
 return h.hexdigest()
qual=DIST/"QUALIFICATION.json";before=sig(qual);assert digest(qual)==expected
r={"schema":"pinkha-original-pending-share-recursive-framework-inventory/2","architecture":"arm64","readerCorrection":"R1 retained fat-binary architecture header lines as unresolved dependencies; this version requests the actual arm64 consumer slice and preserves complete original tool output.","at":now(),"status":"READ_ONLY_NOT_LINKED_NO_TESTS","host":socket.gethostname(),"uid":os.getuid(),"distribution":str(DIST),"qualificationSHA256":expected,"rootFramework":"AnytypeOriginalEditor.framework","frameworks":[],"systemDependencies":[],"unresolvedDependencies":[],"bundles":[],"childClosures":[],"sourceMutation":False,"compilerOrRuntimeTests":0}
seen=set();pending=collections.deque(["AnytypeOriginalEditor.framework/AnytypeOriginalEditor"]);system=set();unresolved=set()
while pending:
 assert time.monotonic()<deadline,"Read-only inventory deadline"
 relative=pending.popleft()
 if relative in seen:continue
 seen.add(relative)
 p=DIST/"Frameworks"/relative
 if not p.is_file():
  unresolved.add("@rpath/"+relative);continue
 assert p.resolve().is_relative_to(DIST) and len(P(relative).parts)==2 and P(relative).parts[0].endswith(".framework")
 pre=sig(p)
 child=subprocess.Popen(["/usr/bin/otool","-arch","arm64","-L",str(p)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
 try:
  out,err=child.communicate(timeout=max(0.1,min(15,deadline-time.monotonic())))
 except BaseException:
  try:os.killpg(child.pid,signal.SIGTERM)
  except ProcessLookupError:pass
  try:out,err=child.communicate(timeout=3)
  except subprocess.TimeoutExpired:
   try:os.killpg(child.pid,signal.SIGKILL)
   except ProcessLookupError:pass
   out,err=child.communicate(timeout=3)
  raise
 states={}
 for label,fn in [("pidState",os.kill),("groupState",os.killpg)]:
  try:fn(child.pid,0);states[label]="PRESENT"
  except ProcessLookupError:states[label]="ESRCH"
  except PermissionError:states[label]="EPERM"
 assert child.returncode==0 and states=={"pidState":"ESRCH","groupState":"ESRCH"},(relative,child.returncode,states,err.decode(errors="replace"))
 assert len(out)<=262144 and len(err)<=65536
 r["childClosures"].append({"pid":child.pid,"pgid":child.pid,"exit":child.returncode,**states})
 deps=[]
 for line in out.decode().splitlines()[1:]:
  if not line.strip():continue
  dep=line.strip().split(" (",1)[0];deps.append(dep)
  if dep.startswith("@rpath/"):
   rel=dep[len("@rpath/"):]
   if rel==relative:continue
   parts=P(rel).parts
   if len(parts)==2 and parts[0].endswith(".framework") and ".." not in parts:
    pending.append(rel)
   else:unresolved.add(dep)
  elif dep.startswith("/System/Library/") or dep.startswith("/usr/lib/"):system.add(dep)
  else:unresolved.add(dep)
 assert pre==sig(p),"Original binary changed during read"
 r["frameworks"].append({"relativePath":relative,"realpath":str(p.resolve()),"bytes":pre[3],"statBeforeAfter":pre,"otoolSHA256":hashlib.sha256(out).hexdigest(),"otoolStdout":out.decode(),"otoolStderr":err.decode(),"dependencies":deps})
for b in sorted((DIST/"Bundles").iterdir()):
 assert time.monotonic()<deadline
 if not b.is_dir() or b.is_symlink():raise RuntimeError("Unexpected original bundle entry "+str(b))
 count=0;total=0;links=[]
 for parent,dirs,files in os.walk(b,followlinks=False):
  for n in dirs+files:
   p=P(parent)/n
   if p.is_symlink():links.append({"path":str(p.relative_to(DIST)),"target":os.readlink(p)})
  for n in files:
   p=P(parent)/n
   if not p.is_symlink():count+=1;total+=p.stat().st_size
 r["bundles"].append({"path":str(b.relative_to(DIST)),"regularFiles":count,"regularBytes":total,"symlinks":links})
assert before==sig(qual) and digest(qual)==expected
for f in r["frameworks"]:assert f["statBeforeAfter"]==sig(DIST/"Frameworks"/f["relativePath"]),"Original framework changed before final readback"
r.update(finished=now(),elapsedSeconds=time.monotonic()-begin,frameworkCount=len(r["frameworks"]),frameworkBytes=sum(x["bytes"] for x in r["frameworks"]),bundlesCount=len(r["bundles"]),bundleRegularBytes=sum(x["regularBytes"] for x in r["bundles"]),systemDependencies=sorted(system),unresolvedDependencies=sorted(unresolved),peakResidentBytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,childPeakResidentBytes=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
r["limitations"]=["No framework binary hashing beyond the pinned qualification file in this topology probe.","Bundle sizes/listing do not prove exact consumed resource closure.","This read-only dependency graph is not a successful link, runtime test, or current App qualification.","No SDK producer or original owner release is inferred."]
import base64,zlib
raw=json.dumps(r,sort_keys=True).encode()
keys=["schema","architecture","at","finished","status","frameworkCount","frameworkBytes","bundlesCount","bundleRegularBytes","elapsedSeconds","peakResidentBytes","childPeakResidentBytes","unresolvedDependencies","compilerOrRuntimeTests"]
print(json.dumps({"transportSchema":"bounded-zlib-json/1","decodedBytes":len(raw),"decodedSHA256":hashlib.sha256(raw).hexdigest(),"encoding":"base64-zlib-json-utf8","data":base64.b64encode(zlib.compress(raw)).decode(),"summary":{k:r[k] for k in keys},"allChildGroupsClosed":all(c["exit"]==0 and c["pidState"]==c["groupState"]=="ESRCH" for c in r["childClosures"]),"childCount":len(r["childClosures"])}))
