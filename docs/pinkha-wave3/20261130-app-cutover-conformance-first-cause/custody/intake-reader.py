import os,sys,stat,time,json,hashlib,io,zipfile,pathlib,urllib.request,urllib.parse,resource,traceback,ctypes
sys.dont_write_bytecode=True
S=json.loads("{\"schema\":\"pinkha-current-app-original-connector-mac-custody-v1\",\"root\":\"/Users/m1/builds/pinkha-current-app-run-46341280621-20261130-1\",\"runID\":46341280621,\"jobID\":141593300766,\"source\":\"94e45d879d3dcfd896798cfe7b3e3bff55b228b4\",\"files\":[{\"role\":\"app\",\"artifactID\":15343111508,\"fileID\":\"file_000000008acc81f4b101b649b60e4a30\",\"connectorHost\":\"sdmntprnortheu.oaiusercontent.com\",\"connectorPath\":\"/files/00000000-8acc-81f4-b101-b649b60e4a30/raw\",\"bytes\":444983445,\"sha256\":\"7ddf2dd2ffcb8e5907f7ef03a008e91d0090932b5bf230d47be33de907083abe\"}],\"originalHostIntakeRefusal\":null,\"profile\":{\"admissionBytes\":2827348117,\"liveBytes\":2281701376,\"memoryAdmissionBytes\":1610612736,\"packedCap\":444983445,\"expandedCap\":2147483648,\"retainedCap\":545646741,\"deadlineSeconds\":270},\"artifactMetadata\":[{\"id\":15343111508,\"node_id\":\"MDg6QXJ0aWZhY3QxNTM0MzExMTUwOA==\",\"name\":\"pinkha-current-native-evidence-46341280621-1\",\"size_in_bytes\":444983445,\"url\":\"https://api.github.com/repos/davidpovarsky/anytype-swift/actions/artifacts/15343111508\",\"archive_download_url\":\"https://api.github.com/repos/davidpovarsky/anytype-swift/actions/artifacts/15343111508/zip\",\"expired\":false,\"digest\":\"sha256:7ddf2dd2ffcb8e5907f7ef03a008e91d0090932b5bf230d47be33de907083abe\",\"created_at\":\"2026-11-30T02:48:20Z\",\"updated_at\":\"2026-11-30T02:48:20Z\",\"expires_at\":\"2026-12-14T02:47:57Z\",\"workflow_run\":{\"id\":46341280621,\"repository_id\":1289863025,\"head_repository_id\":1289863025,\"head_branch\":\"codex/chatgpt-wave15-final-20261125\",\"head_sha\":\"94e45d879d3dcfd896798cfe7b3e3bff55b228b4\"}}],\"upstreamArtifactDownloads\":1,\"sourceController\":{\"gitBlob\":\"edc442eada31906b78f66737790af5e84e3488eb\",\"originalBytes\":12529,\"sha256\":\"ff1bbe9481ed392f3251d9141fa816baaa92c65083f9f3f7768bd0eefba647f3\"},\"priorNumericAdmission\":{\"ok\":true,\"interpreter\":\"python3\",\"sudo\":false,\"cwd\":null,\"cleanup\":true,\"command\":[\"python3\",\"/Users/m1/sentinelx/uploads/.sentinelx_uploads/script_job_f146a238649d4fe892d8db498d204e9c/app_46341280621_original_admission.py\"],\"output\":\"{\\\"artifactDownloads\\\": 0, \\\"at\\\": 1796007365.778097, \\\"childrenStarted\\\": 0, \\\"freeBytes\\\": 12122267648, \\\"memory\\\": {\\\"availableBytes\\\": 3607642112, \\\"counterCount\\\": 15, \\\"flavor\\\": 2, \\\"freeBytes\\\": 261668864, \\\"inactiveBytes\\\": 3345973248, \\\"method\\\": \\\"Mach HOST_VM_INFO free_count plus inactive_count; no purgeable double count\\\", \\\"pageBytes\\\": 16384}, \\\"parentPhysical\\\": true, \\\"policy\\\": {\\\"archiveBytes\\\": 444983445, \\\"concurrentReserveBytes\\\": 134217728, \\\"controlsIndexesReceiptsBudgetBytes\\\": 33554432, \\\"liveFloorBytes\\\": 2147483648, \\\"originalCopiesPerArchive\\\": 1, \\\"ownedAllowanceBytes\\\": 545646741, \\\"requiredFreeBytes\\\": 2827348117, \\\"requiredMemoryBytes\\\": 1610612736, \\\"selectedOriginalsBudgetBytes\\\": 67108864}, \\\"root\\\": \\\"/Users/m1/builds/pinkha-current-app-run-46341280621-20261130-1\\\", \\\"rootAbsent\\\": true, \\\"schema\\\": \\\"pinkha-current-app-original-artifact-admission-v1\\\", \\\"targetFilesCreated\\\": 0}\",\"duration\":0.06,\"returncode\":0},\"allowanceDerivation\":{\"archiveBytes\":444983445,\"originalCopiesPerArchive\":1,\"selectedOriginalsBudgetBytes\":67108864,\"controlsIndexesReceiptsBudgetBytes\":33554432,\"ownedAllowanceBytes\":545646741,\"liveFloorBytes\":2147483648,\"concurrentReserveBytes\":134217728,\"requiredFreeBytes\":2827348117,\"requiredMemoryBytes\":1610612736}}")
URLS=json.loads("__RUNTIME_CONNECTOR_URLS_JSON__")
START=time.monotonic(); ROOT=pathlib.Path(S["root"]); P=S["profile"]; used=0
def require(value,message):
 if not value:raise ValueError(message)
def digest(body):return hashlib.sha256(body).hexdigest()
def live():
 require(time.monotonic()-START<P["deadlineSeconds"],"finite connector custody deadline")
 require(os.statvfs(ROOT.parent).f_bavail*os.statvfs(ROOT.parent).f_frsize>=P["liveBytes"],"source evidence live floor")
def put(name,body):
 global used
 live();require("/" not in name and name not in (".",".."),"fixed custody leaf")
 require(used+len(body)<=P["retainedCap"],"complete bounded retention")
 fd=os.open(ROOT/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,"wb") as f:f.write(body);f.flush();os.fsync(f.fileno())
 used+=len(body)
 st=(ROOT/name).lstat()
 require(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and stat.S_IMODE(st.st_mode)==0o600 and st.st_uid==os.geteuid(),"custody regular owner/mode")
 require((ROOT/name).read_bytes()==body,"whole custody readback")
 require(sum(x.lstat().st_blocks*512 for x in ROOT.iterdir())<=P["retainedCap"],"allocated retention cap")
 return {"path":str(ROOT/name),"bytes":len(body),"sha256":digest(body),"mode":stat.S_IMODE(st.st_mode)}
def write_json(name,obj):return put(name,(json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+"\n").encode())
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*args,**kwargs):raise ValueError("connector file redirect refused")
def mac_memory():
 require(sys.platform=="darwin" and os.uname().machine=="arm64" and (os.geteuid(),os.getegid())==(501,20),"exact existing Mac identity")
 lib=ctypes.CDLL("/usr/lib/libSystem.B.dylib")
 lib.mach_host_self.restype=ctypes.c_uint32
 lib.host_page_size.argtypes=[ctypes.c_uint32,ctypes.POINTER(ctypes.c_uint32)]
 lib.host_page_size.restype=ctypes.c_int
 lib.host_statistics.argtypes=[ctypes.c_uint32,ctypes.c_int,ctypes.POINTER(ctypes.c_uint32),ctypes.POINTER(ctypes.c_uint32)]
 lib.host_statistics.restype=ctypes.c_int
 host=lib.mach_host_self(); page=ctypes.c_uint32(); data=(ctypes.c_uint32*15)(); count=ctypes.c_uint32(15)
 require(lib.host_page_size(host,ctypes.byref(page))==0 and page.value in (4096,16384),"original Mach page size")
 require(lib.host_statistics(host,2,data,ctypes.byref(count))==0 and count.value>=12,"original Mach VM counters")
 free=int(data[0])*page.value; inactive=int(data[2])*page.value
 return {"availableBytes":free+inactive,"freeBytes":free,"inactiveBytes":inactive,"pageBytes":page.value,"flavor":2,"counterCount":count.value,"method":"Mach HOST_VM_INFO free_count plus inactive_count; no purgeable double count"}
memory=mac_memory();available=memory["availableBytes"]
v=os.statvfs(ROOT.parent)
admission={"freeBytes":v.f_bavail*v.f_frsize,"MemAvailableBytes":available,"requiredFreeBytes":P["admissionBytes"],"requiredMemoryBytes":P["memoryAdmissionBytes"],"memoryOriginal":memory,"unix":time.time()}
print(json.dumps({"numericAdmission":admission},sort_keys=True),flush=True)
require(admission["freeBytes"]>=P["admissionBytes"] and available>=P["memoryAdmissionBytes"],"connector custody source evidence admission")
require(ROOT.parent.resolve()==ROOT.parent and not ROOT.exists() and not ROOT.is_symlink(),"fresh fixed physical root")
require(set(URLS)=={r["role"] for r in S["files"]} and len(S["files"])==1,"exact one once-fetched connector file")
require(sum(r["bytes"] for r in S["files"])<=P["packedCap"],"packed total bound")
ROOT.mkdir(mode=0o700)
result={"schema":S["schema"],"status":"FAIL","admission":admission,"runID":S["runID"],"source":S["source"],"files":[],"failure":None,"childrenStarted":0,"GitHubDownloads":0,"upstreamArtifactDownloads":S["upstreamArtifactDownloads"],"connectorFileReadAttempts":0,"archivesExpandedOnDisk":False,"originalIntakeFloorChanged":False}
try:
 write_json("input-refs.original.json",S)
 lines=pathlib.Path(__file__).read_text().splitlines(keepends=True)
 require(lines[3].startswith("URLS=json.loads("),"single private capability binding")
 lines[3]='URLS=json.loads("__RUNTIME_CONNECTOR_URLS_JSON__")\n'
 source="".join(lines)
 require(all(url not in source for url in URLS.values()),"credential capability excluded from retained source")
 put("reader.redacted.original.py",source.encode())
 write_json("upstream-metadata.original.json",S["artifactMetadata"])
 expanded_total=0
 for row in S["files"]:
  live();url=URLS[row["role"]];u=urllib.parse.urlparse(url)
  require(u.scheme=="https" and not u.username and not u.password and not u.fragment and u.hostname==row["connectorHost"] and u.path==row["connectorPath"],"exact existing connector file")
  require(u.hostname in ("sdmntprnortheu.oaiusercontent.com","sdmntprdenmarkeast.oaiusercontent.com"),"exact observed connector hosts")
  result["connectorFileReadAttempts"]+=1
  request=urllib.request.Request(url,headers={"User-Agent":"Pinkha-Original-Evidence-Custody"})
  with urllib.request.build_opener(NoRedirect()).open(request,timeout=min(15,P["deadlineSeconds"]-(time.monotonic()-START))) as response:
   require(response.status==200,"complete connector file response")
   body=response.read(row["bytes"]+1)
  require(len(body)==row["bytes"] and digest(body)==row["sha256"],"whole original Actions ZIP bytes and SHA")
  archive=put(row["role"]+".evidence.original.zip",body)
  members=[];names=set();expanded=0;summaries=[]
  with zipfile.ZipFile(io.BytesIO(body)) as z:
   infos=z.infolist();require(len(infos)<=5000,"finite original member count")
   require(expanded_total+sum(x.file_size for x in infos)<=P["expandedCap"],"combined expanded original byte cap")
   for info in infos:
    live();p=pathlib.PurePosixPath(info.filename);mode=(info.external_attr>>16)&0xffff
    require(not p.is_absolute() and ".." not in p.parts and "\\" not in info.filename and info.filename not in names,"original safe member path")
    names.add(info.filename);require(not stat.S_ISLNK(mode) and not info.flag_bits&1,"original nonalias unencrypted member")
    if info.is_dir():members.append({"path":info.filename,"directory":True,"mode":mode});continue
    require(info.file_size<=P["expandedCap"],"per member expansion bound")
    h=hashlib.sha256();n=0;parts=[]
    capture=p.name in ("job-failure.json","job-receipt.json","receipt.json","phase-closure.json")
    require(not capture or info.file_size<=1024**2,"bounded primary receipt")
    with z.open(info) as f:
     for chunk in iter(lambda:f.read(65536),b""):
      live();n+=len(chunk);h.update(chunk)
      if capture:parts.append(chunk)
    require(n==info.file_size,"whole original member length")
    expanded+=n;members.append({"path":info.filename,"bytes":n,"sha256":h.hexdigest(),"mode":mode,"CRC":info.CRC})
    if capture:
     payload=b"".join(parts)
     try:
      ob=json.loads(payload)
      summaries.append({"member":info.filename,"bytes":n,"sha256":h.hexdigest(),"status":ob.get("status"),"firstFailure":ob.get("firstFailure"),"failure":ob.get("failure"),"error":ob.get("error"),"allKnownGroupsClosed":ob.get("allKnownGroupsClosed"),"commands":ob.get("commands"),"completedPhases":ob.get("completedPhases"),"original":ob if p.name=="job-failure.json" else None})
     except (UnicodeError,json.JSONDecodeError):pass
  expanded_total+=expanded
  idx=write_json(row["role"]+".zip-members.original.json",{"archive":archive,"members":members,"expandedBytes":expanded,"allMembersWholeRead":True})
  result["files"].append({"role":row["role"],"archive":archive,"memberIndex":idx,"memberCount":len(members),"expandedBytes":expanded,"summaries":summaries})
 result["status"]="PASS_ONE_EXISTING_CONNECTOR_ZIP_WHOLE_MEMBERS_NO_EXECUTION"
except BaseException as exc:
 text=str(exc);tb=traceback.format_exc()
 for url in URLS.values():text=text.replace(url,"[connector capability]");tb=tb.replace(url,"[connector capability]")
 result["failure"]={"type":type(exc).__name__,"message":text,"traceback":tb}
finally:
 result.update(finishedUnix=time.time(),elapsedSeconds=time.monotonic()-START,freeAfter=os.statvfs(ROOT.parent).f_bavail*os.statvfs(ROOT.parent).f_frsize,peakResidentBytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,retainedLogicalBytesBeforeReceipt=used)
 ref=write_json("receipt.json",result)
 print(json.dumps({"receipt":ref,"status":result["status"],"failure":result["failure"],"elapsedSeconds":result["elapsedSeconds"],"freeAfter":result["freeAfter"],"peakResidentBytes":result["peakResidentBytes"],"files":[{k:r[k] for k in ("role","archive","memberIndex","memberCount","expandedBytes")} for r in result["files"]],"summaries":[{k:v.get(k) for k in ("member","bytes","sha256","status","firstFailure","failure","error","allKnownGroupsClosed")} for r in result["files"] for v in r["summaries"]]},sort_keys=True),flush=True)
sys.exit(0 if result["status"].startswith("PASS_") else 1)
