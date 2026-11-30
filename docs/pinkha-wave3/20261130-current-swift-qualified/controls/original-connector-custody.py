import os,sys,stat,time,json,hashlib,io,zipfile,pathlib,urllib.request,urllib.parse,resource,traceback,ctypes
sys.dont_write_bytecode=True
S=json.loads("{\"schema\":\"pinkha-current-swift-original-connector-mac-custody-v1\",\"root\":\"/Users/m1/builds/pinkha-current-swift-run-46325261019-20261130-1\",\"runID\":46325261019,\"jobID\":141542458351,\"source\":\"93ecff675de88b28cc06636feb55746252d7804e\",\"files\":[{\"role\":\"owner\",\"artifactID\":15336263097,\"fileID\":\"file_000000000b2481f4b242015afa3ab0f0\",\"connectorHost\":\"sdmntprnortheu.oaiusercontent.com\",\"connectorPath\":\"/files/00000000-0b24-81f4-b242-015afa3ab0f0/raw\",\"bytes\":1798097,\"sha256\":\"73bdb4c8ea3bf792777c5e2971754838f5a8704793fba17c1d3a5c94637ca814\"},{\"role\":\"swift\",\"artifactID\":15335634645,\"fileID\":\"file_00000000e08081f4b2bca625888bff08\",\"connectorHost\":\"sdmntprnortheu.oaiusercontent.com\",\"connectorPath\":\"/files/00000000-e080-81f4-b2bc-a625888bff08/raw\",\"bytes\":12200346,\"sha256\":\"1cb4e948700facb95c83d1ff14bf64353d9340244befd861cfb77276805a4019\"}],\"originalHostIntakeRefusal\":{\"ok\":true,\"job\":{\"id\":\"job_f03eeb4705ff\",\"type\":\"job_result\",\"source\":\"script_run@host_299cf75f6b338ecd\",\"severity\":\"warning\",\"tool\":\"script_run\",\"host\":\"host_299cf75f6b338ecd\",\"status\":\"failed\",\"exit_code\":1,\"created_at\":1795997722.8799026,\"started_at\":\"2026-11-30T00:15:22.967479+00:00\",\"finished_at\":\"2026-11-30T00:15:23.220797+00:00\",\"duration_s\":0.25,\"error\":null,\"output_truncated\":false,\"timeout_s\":300,\"read\":false,\"notified\":{\"telegram\":null,\"resend\":null},\"notify_spec\":{},\"output\":\"{\\\"admission\\\": {\\\"archiveBytes\\\": 13998443, \\\"at\\\": 1795997723.023464, \\\"concurrentReserveBytes\\\": 134217728, \\\"controlsIndexesReceiptsBudgetBytes\\\": 33554432, \\\"freeBytes\\\": 760274944, \\\"liveFloorBytes\\\": 2147483648, \\\"memoryAvailableBytes\\\": 3544145920, \\\"memoryFloorBytes\\\": 536870912, \\\"originalCopiesPerArchive\\\": 1, \\\"ownedAllowanceBytes\\\": 114661739, \\\"priorRefusal\\\": null, \\\"requiredFreeBytes\\\": 2396363115, \\\"selectedOriginalsBudgetBytes\\\": 67108864, \\\"status\\\": \\\"OBSERVED_BEFORE_ANY_TARGET_WRITE\\\"}}\\nTraceback (most recent call last):\\n  File \\\"/var/lib/sentinelx/uploads/.sentinelx_uploads/script_job_7163776c19094204b757225487356c01/intake_swift_originals.py\\\", line 44, in <module>\\n    require(admission[\\\"freeBytes\\\"]>=FLOOR+RESERVE+OWNED and admission[\\\"memoryAvailableBytes\\\"]>=admission[\\\"memoryFloorBytes\\\"],\\\"single-copy exact archive and custody intake fresh admission\\\")\\n  File \\\"/var/lib/sentinelx/uploads/.sentinelx_uploads/script_job_7163776c19094204b757225487356c01/intake_swift_originals.py\\\", line 9, in require\\n    if not ok: raise ValueError(why)\\n               ^^^^^^^^^^^^^^^^^^^^^\\nValueError: single-copy exact archive and custody intake fresh admission\"}},\"profile\":{\"admissionBytes\":2396363115,\"liveBytes\":2281701376,\"memoryAdmissionBytes\":536870912,\"packedCap\":16777216,\"expandedCap\":268435456,\"retainedCap\":114661739,\"deadlineSeconds\":270},\"artifactMetadata\":[{\"id\":15336263097,\"name\":\"pinkha-current-original-swift-owner-46325261019-1\",\"size_in_bytes\":1798097,\"url\":\"https://api.github.com/repos/davidpovarsky/anytype-swift/actions/artifacts/15336263097\",\"archive_download_url\":\"https://api.github.com/repos/davidpovarsky/anytype-swift/actions/artifacts/15336263097/zip\",\"expired\":false,\"created_at\":\"2026-11-30T00:05:32Z\",\"expires_at\":\"2026-12-14T00:05:30Z\",\"updated_at\":\"2026-11-30T00:05:32Z\",\"digest\":\"sha256:73bdb4c8ea3bf792777c5e2971754838f5a8704793fba17c1d3a5c94637ca814\",\"workflow_run\":{\"id\":46325261019,\"repository_id\":1289863025,\"head_repository_id\":1289863025,\"head_branch\":\"codex/chatgpt-wave15-final-20261125\",\"head_sha\":\"93ecff675de88b28cc06636feb55746252d7804e\"}},{\"id\":15335634645,\"name\":\"pinkha-current-original-swift-46325261019-1\",\"size_in_bytes\":12200346,\"url\":\"https://api.github.com/repos/davidpovarsky/anytype-swift/actions/artifacts/15335634645\",\"archive_download_url\":\"https://api.github.com/repos/davidpovarsky/anytype-swift/actions/artifacts/15335634645/zip\",\"expired\":false,\"created_at\":\"2026-11-30T00:05:36Z\",\"expires_at\":\"2026-12-14T00:05:33Z\",\"updated_at\":\"2026-11-30T00:05:36Z\",\"digest\":\"sha256:1cb4e948700facb95c83d1ff14bf64353d9340244befd861cfb77276805a4019\",\"workflow_run\":{\"id\":46325261019,\"repository_id\":1289863025,\"head_repository_id\":1289863025,\"head_branch\":\"codex/chatgpt-wave15-final-20261125\",\"head_sha\":\"93ecff675de88b28cc06636feb55746252d7804e\"}}],\"upstreamArtifactDownloads\":2,\"sourceController\":{\"gitBlob\":\"8c532cfb99376c04e2f109281a7e18921cb83e62\",\"originalBytes\":8623},\"priorNumericAdmission\":{\"ok\":true,\"interpreter\":\"python3\",\"sudo\":false,\"cwd\":null,\"cleanup\":true,\"command\":[\"python3\",\"/Users/m1/sentinelx/uploads/.sentinelx_uploads/script_job_02d2fe40bfa44848a3e438c85230935f/swift_custody_admission.py\"],\"output\":\"{\\\"artifactDownloads\\\": 0, \\\"at\\\": 1795997880.835689, \\\"childrenStarted\\\": 0, \\\"freeBytes\\\": 10988322816, \\\"memory\\\": {\\\"availableBytes\\\": 5535563776, \\\"counterCount\\\": 15, \\\"flavor\\\": 2, \\\"freeBytes\\\": 1020264448, \\\"inactiveBytes\\\": 4515299328, \\\"method\\\": \\\"Mach HOST_VM_INFO free_count plus inactive_count; no purgeable double count\\\", \\\"pageBytes\\\": 16384}, \\\"requiredFreeBytes\\\": 2396363115, \\\"requiredMemoryBytes\\\": 536870912, \\\"root\\\": \\\"/Users/m1/builds/pinkha-current-swift-run-46325261019-20261130-1\\\", \\\"targetFilesCreated\\\": 0}\",\"duration\":0.09,\"returncode\":0,\"_notice\":\"You have 14 unread SentinelX notification(s) (job results and/or announcements). Call notifications_check to read them.\"}}")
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
require(set(URLS)=={r["role"] for r in S["files"]} and len(S["files"])==2,"exact two once-fetched connector files")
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
 result["status"]="PASS_TWO_EXISTING_CONNECTOR_ZIPS_WHOLE_MEMBERS_NO_EXECUTION"
except BaseException as exc:
 text=str(exc);tb=traceback.format_exc()
 for url in URLS.values():text=text.replace(url,"[connector capability]");tb=tb.replace(url,"[connector capability]")
 result["failure"]={"type":type(exc).__name__,"message":text,"traceback":tb}
finally:
 result.update(finishedUnix=time.time(),elapsedSeconds=time.monotonic()-START,freeAfter=os.statvfs(ROOT.parent).f_bavail*os.statvfs(ROOT.parent).f_frsize,peakResidentBytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,retainedLogicalBytesBeforeReceipt=used)
 ref=write_json("receipt.json",result)
 print(json.dumps({"receipt":ref,"result":result},sort_keys=True),flush=True)
sys.exit(0 if result["status"].startswith("PASS_") else 1)
