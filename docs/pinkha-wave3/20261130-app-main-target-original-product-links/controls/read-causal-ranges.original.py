import os,sys,stat,time,json,hashlib,pathlib,urllib.request,urllib.parse,resource,traceback,ctypes,struct,zlib,signal,re
sys.dont_write_bytecode=True
S=json.loads("{\"schema\":\"pinkha-current-app-existing-connector-causal-range-v1\",\"root\":\"/Users/m1/builds/pinkha-current-app-run-46353993787-causal-range-20261130-1\",\"runID\":46353993787,\"jobID\":141633707030,\"source\":\"947f95730a7e45a1a3fc39cba369004fcfcd45d7\",\"artifact\":{\"role\":\"app\",\"artifactID\":15347809228,\"fileID\":\"file_0000000004b882109c5fd55b2c537336\",\"connectorHost\":\"sdmntprdenmarkeast.oaiusercontent.com\",\"connectorPath\":\"/files/00000000-04b8-8210-9c5f-d55b2c537336/raw\",\"bytes\":446403381,\"sha256\":\"7c620b39381363d1ce1c02adf70181499ac836e1cd3413e868144adcd287ccf3\"},\"artifactMetadata\":[{\"id\":15347809228,\"name\":\"pinkha-current-native-evidence-46353993787-1\",\"size_in_bytes\":446403381,\"url\":\"https://api.github.com/repos/davidpovarsky/anytype-swift/actions/artifacts/15347809228\",\"archive_download_url\":\"https://api.github.com/repos/davidpovarsky/anytype-swift/actions/artifacts/15347809228/zip\",\"expired\":false,\"created_at\":\"2026-11-30T05:01:53Z\",\"expires_at\":\"2026-12-14T05:01:39Z\",\"updated_at\":\"2026-11-30T05:01:53Z\",\"digest\":\"sha256:7c620b39381363d1ce1c02adf70181499ac836e1cd3413e868144adcd287ccf3\",\"workflow_run\":{\"id\":46353993787,\"repository_id\":1289863025,\"head_repository_id\":1289863025,\"head_branch\":\"codex/chatgpt-wave15-final-20261125\",\"head_sha\":\"947f95730a7e45a1a3fc39cba369004fcfcd45d7\"}}],\"expectedMemberCount\":758,\"priorFullCustodyRefusal\":{\"jobID\":\"job_885142ed9eec\",\"freeBytes\":2766004224,\"requiredFreeBytes\":2828768053,\"shortfallBytes\":62763829,\"occurredBeforeMkdirAndRead\":true,\"originalFullIntakeFloorUnchanged\":true},\"profile\":{\"admissionBytes\":2415919104,\"liveBytes\":2281701376,\"memoryAdmissionBytes\":1073741824,\"memoryLiveBytes\":536870912,\"retainedCap\":134217728,\"selectedExpandedCap\":100663296,\"compilerLogCap\":67108864,\"networkBytesCap\":67108864,\"centralDirectoryCap\":1048576,\"maxMemberCount\":1000,\"maxSelectedMembers\":480,\"maxRequests\":384,\"rangeGroupCap\":16777216,\"coalesceGapCap\":4096,\"deadlineSeconds\":270,\"providerSeconds\":300,\"providerOutputCap\":196608,\"workSeconds\":240,\"cleanupSeconds\":30},\"selection\":{\"exact\":[\"failure.json\",\"commands/app/command.json\",\"commands/app/process-exit.json\",\"commands/app/result.json\",\"commands/app/original.log\",\"current-sdk-materialization.json\",\"equatable-macro-approval-before-app.json\",\"main56-resolution-before-compiler.json\",\"native-original-identity.json\"],\"commandOriginalLeaves\":[\"command.json\",\"process-exit.json\",\"result.json\"],\"optionalTopLevel\":[\"receipt.json\",\"phase-closure.json\",\"job-failure.json\",\"job-receipt.json\"]},\"custodyClaim\":{\"wholeZIPLocallyRetained\":false,\"wholeZIPHashVerifiedByThisReader\":false,\"upstreamArtifactDownloads\":1,\"newGitHubDownloads\":0,\"selectedMembersCRCAndSHA256\":true,\"allDistinctCompilerErrors\":true,\"allOriginalCommandLedgers\":true}}")
URL="__RUNTIME_EXISTING_CONNECTOR_URL__"
START=time.monotonic(); ROOT=pathlib.Path(S["root"]); P=S["profile"]
created=[]; used=0; network_bytes=0; request_count=0; response_identity=None; cleanup_phase=False
requests=[]; selected=[]; members=[]; admission=None
def require(value,message):
 if not value:raise ValueError(message)
def digest(body):return hashlib.sha256(body).hexdigest()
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
def live():
 require(time.monotonic()-START<(P["deadlineSeconds"] if cleanup_phase else P["workSeconds"]),"finite causal-range work/cleanup deadline")
 v=os.statvfs(ROOT.parent)
 require(v.f_bavail*v.f_frsize>=P["liveBytes"],"separate causal-range live floor")
 require(mac_memory()["availableBytes"]>=P["memoryLiveBytes"],"separate causal-range live memory")
def allocated():
 total=0
 for p in created:
  st=p.lstat()
  require(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_uid==501 and st.st_gid==20 and stat.S_IMODE(st.st_mode)==0o600,"owned causal evidence leaf")
  total+=st.st_blocks*512
 return total
def put(name,body):
 global used
 live()
 require(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]*",name) is not None,"fixed flat causal evidence name")
 require(used+len(body)<=P["retainedCap"],"causal evidence logical cap")
 path=ROOT/name
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,"wb") as f:
  f.write(body);f.flush();os.fsync(f.fileno())
 used+=len(body);created.append(path)
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
 with os.fdopen(fd,"rb") as f:
  h=hashlib.sha256();n=0
  for part in iter(lambda:f.read(65536),b""):h.update(part);n+=len(part)
 require(n==len(body) and h.hexdigest()==digest(body),"complete causal leaf readback")
 require(allocated()<=P["retainedCap"],"causal evidence allocated cap")
 st=path.lstat()
 return {"path":str(path),"bytes":len(body),"sha256":digest(body),"mode":stat.S_IMODE(st.st_mode)}
def write_json(name,value):
 return put(name,(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode())
def clean_error(exc):
 text=str(exc).replace(URL,"[existing connector capability]")
 return {"type":type(exc).__name__,"message":text,"traceback":traceback.format_exc().replace(URL,"[existing connector capability]")}
def range_bytes(start,end,role):
 global network_bytes,request_count,response_identity
 live()
 require(type(start) is int and type(end) is int and 0<=start<=end<S["artifact"]["bytes"],"bounded absolute byte range")
 length=end-start+1
 require(length<=P["rangeGroupCap"] and network_bytes+length<=P["networkBytesCap"],"causal network byte envelope")
 require(request_count<P["maxRequests"],"finite causal request count")
 u=urllib.parse.urlparse(URL)
 require(u.scheme=="https" and not u.username and not u.password and not u.fragment and u.hostname==S["artifact"]["connectorHost"] and u.path==S["artifact"]["connectorPath"],"same previously fetched connector file")
 headers={"User-Agent":"Pinkha-Existing-Connector-Causal-Range","Range":"bytes=%d-%d"%(start,end),"Accept-Encoding":"identity"}
 if response_identity is not None:headers["If-Match"]=response_identity["ETag"]
 request_count+=1
 row={"request":request_count,"role":role,"start":start,"end":end,"requestedBytes":length,"startedUnix":time.time()}
 requests.append(row)
 request=urllib.request.Request(URL,headers=headers)
 with urllib.request.build_opener(NoRedirect()).open(request,timeout=min(15,max(1,P["deadlineSeconds"]-(time.monotonic()-START)))) as response:
  row["status"]=response.status
  row["contentRange"]=response.headers.get("Content-Range")
  row["contentLength"]=response.headers.get("Content-Length")
  row["contentEncoding"]=response.headers.get("Content-Encoding")
  etag=response.headers.get("ETag")
  row["ETag"]=etag
  require(response.status==206,"exact partial-content response; whole download forbidden")
  require(row["contentRange"]=="bytes %d-%d/%d"%(start,end,S["artifact"]["bytes"]),"exact range and original artifact total")
  require(row["contentLength"]==str(length) and row["contentEncoding"] in (None,"identity"),"exact partial response bytes and encoding")
  require(isinstance(etag,str) and 1<=len(etag)<=256 and not etag.startswith("W/"),"strong original connector ETag")
  if response_identity is None:response_identity={"ETag":etag,"totalBytes":S["artifact"]["bytes"],"connectorHost":u.hostname,"connectorPath":u.path}
  else:require(etag==response_identity["ETag"],"unchanged connector entity")
  body=response.read(length+1)
 require(len(body)==length,"whole requested range returned")
 network_bytes+=len(body)
 row.update(actualBytes=len(body),sha256=digest(body),finishedUnix=time.time())
 live()
 return body
def parse_directory(tail,tail_start):
 signature=b"PK\x05\x06";positions=[];at=tail.find(signature)
 while at>=0:
  if at+22<=len(tail):
   vals=struct.unpack_from("<4s4H2IH",tail,at)
   if at+22+vals[7]==len(tail):positions.append((at,vals))
  at=tail.find(signature,at+1)
 require(len(positions)==1,"one complete original EOCD")
 at,v=positions[0]
 require(v[1]==0 and v[2]==0 and v[3]==v[4]==S["expectedMemberCount"],"single-disk exact member census")
 count=v[4];size=v[5];offset=v[6];eocd=tail_start+at
 require(count<=P["maxMemberCount"] and 0<size<=P["centralDirectoryCap"] and offset+size==eocd,"finite original central directory")
 require(offset>=0 and offset<S["artifact"]["bytes"],"ordinary ZIP directory offset")
 raw=range_bytes(offset,offset+size-1,"complete-central-directory")
 refs={"tail":put("eocd-tail.original.bin",tail),"centralDirectory":put("central-directory.original.bin",raw),"centralOffset":offset,"centralBytes":size,"eocdOffset":eocd,"commentBytes":v[7]}
 out=[];names=set();folded=set();pos=0
 for idx in range(count):
  require(pos+46<=len(raw),"whole central header")
  a=struct.unpack_from("<4s6H3I5H2I",raw,pos)
  require(a[0]==b"PK\x01\x02","central signature")
  nlen,xlen,clen=a[10:13];stop=pos+46+nlen+xlen+clen
  require(stop<=len(raw) and a[13]==0,"whole single-disk central entry")
  flags,method,crc,csize,usize=a[3],a[4],a[7],a[8],a[9]
  require(csize!=0xffffffff and usize!=0xffffffff and a[16]!=0xffffffff,"ordinary bounded ZIP; ZIP64 not assumed")
  name_raw=raw[pos+46:pos+46+nlen]
  name=name_raw.decode("utf-8" if flags&0x800 else "cp437")
  pp=pathlib.PurePosixPath(name)
  require(name and "\x00" not in name and "\\" not in name and not pp.is_absolute() and ".." not in pp.parts and name not in names and name.casefold() not in folded,"unique safe original member")
  names.add(name);folded.add(name.casefold())
  mode=(a[15]>>16)&0xffff
  require(not flags&1 and method in (0,8) and not stat.S_ISLNK(mode),"ordinary unencrypted nonalias original ZIP member")
  require(0<=a[16]<offset,"local header before directory")
  out.append({"path":name,"bytes":usize,"compressedBytes":csize,"CRC":crc,"flags":flags,"method":method,"mode":mode,"headerOffset":a[16],"nameBytes":nlen,"directory":name.endswith("/")})
  pos=stop
 require(pos==len(raw),"complete central directory consumed")
 ordered=sorted(out,key=lambda r:r["headerOffset"])
 require(len({r["headerOffset"] for r in ordered})==count,"unique local header offsets")
 for i,r in enumerate(ordered):
  end=ordered[i+1]["headerOffset"] if i+1<len(ordered) else offset
  r["spanEndExclusive"]=end
  require(30+r["nameBytes"]+r["compressedBytes"]<=end-r["headerOffset"]<=30+r["nameBytes"]+65535+r["compressedBytes"]+24,"bounded original local member span")
 return ordered,refs
def choose(rows):
 mapping={r["path"]:r for r in rows}
 require(all(n in mapping and not mapping[n]["directory"] for n in S["selection"]["exact"]),"all exact causal original roles present")
 chosen=set(S["selection"]["exact"])
 roles={}
 for row in rows:
  pp=pathlib.PurePosixPath(row["path"])
  if len(pp.parts)==3 and pp.parts[0]=="commands" and pp.parts[2] in S["selection"]["commandOriginalLeaves"]:
   chosen.add(row["path"]);roles.setdefault(pp.parts[1],set()).add(pp.parts[2])
  if row["path"] in S["selection"]["optionalTopLevel"]:chosen.add(row["path"])
 require("app" in roles and 1<=len(roles)<=160 and all(x==set(S["selection"]["commandOriginalLeaves"]) for x in roles.values()),"complete original command/result/process ledger triplets")
 selected=[r for r in rows if r["path"] in chosen]
 require(len(selected)<=P["maxSelectedMembers"] and sum(r["bytes"] for r in selected)<=P["selectedExpandedCap"],"finite complete causal selected set")
 for r in selected:
  require(r["bytes"]<= (P["compilerLogCap"] if r["path"]=="commands/app/original.log" else 16*1024**2),"bounded selected whole member")
 groups=[]
 for r in selected:
  start=r["headerOffset"];end=r["spanEndExclusive"]
  require(end-start<=P["rangeGroupCap"],"one selected compressed member range cap")
  if groups and start-groups[-1]["end"]<=P["coalesceGapCap"] and end-groups[-1]["start"]<=P["rangeGroupCap"]:
   groups[-1]["end"]=end;groups[-1]["rows"].append(r)
  else:groups.append({"start":start,"end":end,"rows":[r]})
 require(len(groups)+request_count<=P["maxRequests"] and sum(g["end"]-g["start"] for g in groups)+network_bytes<=P["networkBytesCap"],"full exact ranges admitted before causal reads")
 return selected,groups
def member_bytes(row,raw):
 require(len(raw)==row["spanEndExclusive"]-row["headerOffset"] and len(raw)>=30,"whole selected local span")
 h=struct.unpack_from("<4s5H3I2H",raw,0)
 require(h[0]==b"PK\x03\x04" and h[2]==row["flags"] and h[3]==row["method"],"selected local header joins directory")
 nlen,xlen=h[9],h[10]
 name=raw[30:30+nlen].decode("utf-8" if row["flags"]&0x800 else "cp437")
 require(name==row["path"] and nlen==row["nameBytes"],"exact selected local member name")
 start=30+nlen+xlen;end=start+row["compressedBytes"]
 require(end<=len(raw),"complete selected compressed payload")
 if not row["flags"]&8:require((h[6],h[7],h[8])==(row["CRC"],row["compressedBytes"],row["bytes"]),"original local CRC and sizes")
 else:require(h[6] in (0,row["CRC"]) and h[7] in (0,row["compressedBytes"]) and h[8] in (0,row["bytes"]),"original descriptor local CRC and sizes")
 payload=raw[start:end]
 if row["method"]==0:
  require(len(payload)==row["bytes"],"stored whole member length");body=payload
 else:
  decoder=zlib.decompressobj(-15)
  body=decoder.decompress(payload,row["bytes"]+1)
  require(len(body)==row["bytes"] and decoder.eof and not decoder.unconsumed_tail and not decoder.unused_data,"bounded complete deflate member")
 require(len(body)==row["bytes"] and (zlib.crc32(body)&0xffffffff)==row["CRC"],"whole original selected member CRC")
 trailer=raw[end:]
 if row["flags"]&8:
  if trailer.startswith(b"PK\x07\x08"):trailer=trailer[4:]
  require(len(trailer)==12 and struct.unpack("<3I",trailer)==(row["CRC"],row["compressedBytes"],row["bytes"]),"complete original data descriptor")
 else:require(not trailer,"no unexplained local member trailing bytes")
 return body
def diagnostics(originals):
 commands=[]
 for name in sorted(originals):
  if re.fullmatch(r"commands/[^/]+/result.json",name):
   stem=name.rsplit("/",1)[0]
   result=json.loads(originals[name]["body"]);command=json.loads(originals[stem+"/command.json"]["body"]);end=json.loads(originals[stem+"/process-exit.json"]["body"])
   commands.append({"path":name,"status":result.get("status"),"exitCode":result.get("exitCode"),"pgid":end.get("pgid"),"ownedGroupAbsent":end.get("ownedGroupAbsent"),"stopReason":end.get("stopReason"),"termination":end.get("termination"),"cleanupErrors":end.get("cleanupErrors"),"commandOriginal":originals[stem+"/command.json"]["ref"],"resultOriginal":originals[name]["ref"],"processExitOriginal":originals[stem+"/process-exit.json"]["ref"]})
 log=originals["commands/app/original.log"]["body"]
 lines=log.decode("utf-8").splitlines();errors={};warnings={}
 for i,line in enumerate(lines):
  if "error:" in line.lower() or "fatal error" in line.lower():errors.setdefault(line,[]).append(i+1)
  elif "warning:" in line.lower():warnings.setdefault(line,[]).append(i+1)
 candidate=[{"text":k,"lines":v} for k,v in errors.items()]
 warning_rows=[{"text":k,"lines":v} for k,v in warnings.items()]
 warnings_ref=write_json("compiler-warnings.original-index.json",warning_rows)
 genuine=[r for r in candidate if re.match(r"^/.*:[0-9]+:[0-9]+: (?:fatal )?error:",r["text"])]
 contexts=[{"line":r["lines"][0],"lines":lines[max(0,r["lines"][0]-5):r["lines"][0]+5]} for r in genuine[:24]]
 errors_ref=write_json("compiler-errors.original-index.json",{"candidateErrorLines":candidate,"genuineCompilerDiagnostics":genuine,"contexts":contexts})
 progress=[{"line":i+1,"text":line} for i,line in enumerate(lines) if len(line)<4096 and (
  (line.startswith("SwiftCompile ") and any(token in line for token in ("PinkhaHanlinSaveMessageRunner.swift","PinkhaHanlinMessageView.swift"))) or
  (line.startswith(("SwiftEmitModule ","Touch ","CodeSign ")) and any(token in line for token in ("PinkhaAnyHanlin","ProtobufMessages.framework"))) )]
 failure=json.loads(originals["failure.json"]["body"])
 return {"schema":"pinkha-app-causal-original-diagnostics-v1","commandClosures":commands,"allCommandOriginalsRetained":True,"appLog":{"original":originals["commands/app/original.log"]["ref"],"lineCount":len(lines),"candidateErrorLines":candidate,"genuineCompilerDiagnostics":genuine,"errorOccurrences":sum(len(v) for v in errors.values()),"errorsIndex":errors_ref,"warningOccurrences":sum(len(v) for v in warnings.values()),"distinctWarningCount":len(warnings),"warningsIndex":warnings_ref,"warningExamples":warning_rows[:3],"moduleProgress":progress,"terminal":[{"line":i+1,"text":line} for i,line in enumerate(lines) if "** BUILD" in line],"allGenuineErrorLinesReturned":True,"originalLogWholeRead":True},"failureOriginal":originals["failure.json"]["ref"],"failureSummary":{k:failure.get(k) for k in ("status","error","failure","traceback","allGroupsClosed","allKnownGroupsClosed","finishedAt","startedAt")}}
def alarm_handler(signum,frame):raise TimeoutError("finite causal-range owner deadline")
memory=mac_memory();v=os.statvfs(ROOT.parent)
admission={"unix":time.time(),"freeBytes":v.f_bavail*v.f_frsize,"requiredFreeBytes":P["admissionBytes"],"memory":memory,"requiredMemoryBytes":P["memoryAdmissionBytes"],"rootAbsent":not ROOT.exists() and not ROOT.is_symlink(),"parentPhysical":ROOT.parent.resolve()==ROOT.parent}
print(json.dumps({"numericAdmission":admission},sort_keys=True),flush=True)
require(admission["freeBytes"]>=P["admissionBytes"] and memory["availableBytes"]>=P["memoryAdmissionBytes"],"separate causal-range evidence admission")
require(admission["rootAbsent"] and admission["parentPhysical"],"fresh separate physical evidence root")
signal.signal(signal.SIGALRM,alarm_handler);signal.alarm(P["workSeconds"])
ROOT.mkdir(mode=0o700)
out={"schema":S["schema"],"status":"FAIL","runID":S["runID"],"jobID":S["jobID"],"source":S["source"],"artifact":S["artifact"],"admission":admission,"profile":P,"failure":None,"childrenStarted":0,"GitHubDownloads":0,"wholeZIPLocallyRetained":False,"wholeZIPHashVerifiedByThisReader":False,"priorFullCustodyRefusal":S["priorFullCustodyRefusal"]}
try:
 write_json("input-refs.original.json",S)
 source_lines=pathlib.Path(__file__).read_text().splitlines(keepends=True)
 require(source_lines[3].startswith("URL="),"single private runtime URL line")
 source_lines[3]='URL="__RUNTIME_EXISTING_CONNECTOR_URL__"\n'
 redacted="".join(source_lines)
 require(URL not in redacted,"capability excluded from preserved source")
 put("read-causal-ranges.original.py",redacted.encode())
 tail_start=max(0,S["artifact"]["bytes"]-65557)
 tail=range_bytes(tail_start,S["artifact"]["bytes"]-1,"original-EOCD-tail")
 members,directory=parse_directory(tail,tail_start)
 selected,groups=choose(members)
 directory["memberIndex"]=write_json("zip-directory.original.json",{"artifact":S["artifact"],"members":members,"wholeMemberHashesUnavailableExceptSelected":True})
 out["directory"]=directory
 out["rangePlan"]=write_json("range-plan.original.json",{"groups":[{"start":g["start"],"endExclusive":g["end"],"members":[r["path"] for r in g["rows"]]} for g in groups],"selectedExpandedBytes":sum(r["bytes"] for r in selected),"causalRequests":len(groups),"causalRangeBytes":sum(g["end"]-g["start"] for g in groups)})
 originals={};ordinal=0
 for group in groups:
  raw=range_bytes(group["start"],group["end"]-1,"selected-local-members")
  for row in group["rows"]:
   live();piece=raw[row["headerOffset"]-group["start"]:row["spanEndExclusive"]-group["start"]]
   body=member_bytes(row,piece);ordinal+=1
   leaf="member-%04d.original"%ordinal
   ref=put(leaf,body)
   originals[row["path"]]={"body":body,"ref":dict(ref,archiveMember=row["path"],CRC=row["CRC"],compressedBytes=row["compressedBytes"],wholeMemberCRCVerified=True)}
  del raw
 out["selectedMembers"]=write_json("selected-members.original.json",{"artifact":S["artifact"],"members":[originals[name]["ref"] for name in sorted(originals)],"selectedWholeBytes":sum(len(x["body"]) for x in originals.values()),"wholeZIPCustodyComplete":False})
 diagnostic=diagnostics(originals)
 out["diagnostics"]=write_json("diagnosis.original.json",diagnostic)
 out["status"]="PASS_SELECTED_ORIGINAL_MEMBERS_CRC_SHA_NO_WHOLE_ZIP_CUSTODY"
except BaseException as exc:
 out["failure"]=clean_error(exc)
finally:
 signal.alarm(0);cleanup_phase=True
 out.update(finishedUnix=time.time(),elapsedSeconds=time.monotonic()-START,freeAfter=os.statvfs(ROOT.parent).f_bavail*os.statvfs(ROOT.parent).f_frsize,peakResidentBytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,retainedLogicalBytesBeforeReceipt=used,allocatedBytesBeforeReceipt=allocated(),requestCount=request_count,networkBytes=network_bytes,responseIdentity=response_identity)
 out["requests"]=write_json("requests.original.json",requests)
 receipt=write_json("receipt.json",out)
 response={"status":out["status"],"receipt":receipt,"failure":out["failure"],"requestCount":request_count,"networkBytes":network_bytes,"freeAfter":out["freeAfter"],"wholeZIPCustodyComplete":False,"wholeZIPHashVerifiedByThisReader":False}
 if out["status"].startswith("PASS_"):
  response.update(diagnostics=out["diagnostics"],selectedMembers=out["selectedMembers"],appLog=diagnostic["appLog"],failureSummary=diagnostic["failureSummary"],commands=[{k:r[k] for k in ("path","status","exitCode","pgid","ownedGroupAbsent","stopReason","cleanupErrors")} for r in diagnostic["commandClosures"]])
 encoded=json.dumps(response,sort_keys=True,separators=(",",":"))
 require(len(encoded.encode())<=P["providerOutputCap"],"finite complete causal observation")
 print(encoded,flush=True)
sys.exit(0 if out["status"].startswith("PASS_") else 1)
