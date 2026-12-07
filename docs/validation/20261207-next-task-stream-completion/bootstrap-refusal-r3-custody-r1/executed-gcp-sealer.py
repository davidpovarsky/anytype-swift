import pathlib,json,hashlib,stat,os,tarfile,datetime,signal,resource
signal.alarm(50)
B=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
T=B/"task-stream-completion-preclaim"
C=T/"baseline-r3-bootstrap-refusal-custody-r1"
v=json.loads("{\"job\":{\"ok\":true,\"job\":{\"id\":\"job_99c3ef9ea359\",\"type\":\"job_result\",\"source\":\"exec@host_d9371d7904a92eba\",\"severity\":\"warning\",\"tool\":\"exec\",\"host\":\"host_d9371d7904a92eba\",\"status\":\"failed\",\"exit_code\":2,\"created_at\":1796625275.1076405,\"started_at\":\"2026-12-07T06:34:35.134458+00:00\",\"finished_at\":\"2026-12-07T06:34:39.176246+00:00\",\"duration_s\":4.04,\"error\":null,\"output_truncated\":false,\"timeout_s\":1400,\"read\":false,\"notified\":{\"telegram\":null,\"resend\":null},\"notify_spec\":{},\"output\":\"{\\\"status\\\": \\\"ACTUAL_BASELINE_RESULT_AND_BOTH_HOST_CLOSURES_RETAINED\\\", \\\"exitCode\\\": 2, \\\"receipt\\\": \\\"/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-native-execution/baseline-r3-20261207-0620/receipt.json\\\", \\\"allLocalProcessesClosed\\\": true, \\\"allRemoteProcessesClosed\\\": true, \\\"nativeResult\\\": {\\\"error\\\": {\\\"message\\\": \\\"\\\", \\\"traceback\\\": \\\"Traceback (most recent call last):\\\\n  File \\\\\\\"<string>\\\\\\\", line 111, in <module>\\\\nAssertionError\\\\n\\\", \\\"type\\\": \\\"AssertionError\\\"}, \\\"nativeDispatched\\\": false, \\\"status\\\": \\\"CONTROL_STAGING_FAILED_RETAINED\\\", \\\"tests_run\\\": 0}, \\\"error\\\": null, \\\"remoteClosureReadError\\\": null}\"}},\"diagnosis\":{\"actualInjectedFailureLine\":111,\"actualLine\":\"    assert re.fullmatch(\\\"baseline-r2-[0-9]{8}-[0-9]{4}\\\",obj[\\\"attempt\\\"])\",\"actualUninjectedBootstrapSHA256\":\"e2d2ab24aa2816b86a3aad5814c1622672033f063e0cd451510555c88895ddfd\",\"actualPayloadAttempt\":\"baseline-r3-20261207-0620\",\"bootstrapOnlyRefusal\":true,\"files\":[{\"name\":\"one-native-launch.stdout\",\"bytes\":857,\"sha256\":\"2f00b07813fc856ddb46a5a8a2a9d7e12f52ab649ce2c7831c7ff149cda84759\",\"content\":\"{\\\"bootstrap\\\": {\\\"agent_id\\\": \\\"agent-3f0aa566e5f5467cb3a39b8f30884658\\\", \\\"allOwnedChildrenClosed\\\": true, \\\"childrenSpawned\\\": 0, \\\"compilerCommands\\\": 0, \\\"conversation_id\\\": \\\"conv-255b921ab603498188a57fe1ea49dfdb\\\", \\\"deviceActions\\\": 0, \\\"error\\\": {\\\"message\\\": \\\"\\\", \\\"traceback\\\": \\\"Traceback (most recent call last):\\\\n  File \\\\\\\"<string>\\\\\\\", line 111, in <module>\\\\nAssertionError\\\\n\\\", \\\"type\\\": \\\"AssertionError\\\"}, \\\"exitCode\\\": 2, \\\"files\\\": {}, \\\"finished\\\": \\\"2026-12-07T06:34:37.344738+00:00\\\", \\\"generatorInvocations\\\": 0, \\\"handoffStarted\\\": false, \\\"host\\\": \\\"109bcd84-6a7a-475f-9c53-0cf427912d04\\\", \\\"kernelSelfMaxRSSBytes\\\": 17563648, \\\"nativeTestsByBootstrap\\\": 0, \\\"pgid\\\": 3865, \\\"pid\\\": 3865, \\\"run\\\": \\\"chat-f5a7a372d31b4181a25a185af4a8ccc8\\\", \\\"schema\\\": \\\"pinkha.task-stream-native-bootstrap/1\\\", \\\"source\\\": \\\"808c5075ab260a57844ba2c5127c7e1299ec9ffe\\\", \\\"status\\\": \\\"CONTROL_STAGING_FAILED_RETAINED\\\"}}\\n\"},{\"name\":\"one-native-launch.stderr\",\"bytes\":0,\"sha256\":\"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855\",\"content\":\"\"},{\"name\":\"actual-remote-closure.stdout\",\"bytes\":712,\"sha256\":\"4ec74ec487e9c0235528a1e477ea024017b4d781bf6fd36c74d9bd9c9bc6d5a7\",\"content\":\"{\\\"allOriginalProcessesClosed\\\": true, \\\"bootstrapOnlyRefusal\\\": true, \\\"files\\\": {}, \\\"nativeQualified\\\": false, \\\"nativeResult\\\": {\\\"error\\\": {\\\"message\\\": \\\"\\\", \\\"traceback\\\": \\\"Traceback (most recent call last):\\\\n  File \\\\\\\"<string>\\\\\\\", line 111, in <module>\\\\nAssertionError\\\\n\\\", \\\"type\\\": \\\"AssertionError\\\"}, \\\"nativeDispatched\\\": false, \\\"status\\\": \\\"CONTROL_STAGING_FAILED_RETAINED\\\", \\\"tests_run\\\": 0}, \\\"processes\\\": [{\\\"groupAbsent\\\": true, \\\"historicalClosedIdentityDoesNotReacquireOwnership\\\": false, \\\"label\\\": \\\"actual-bootstrap\\\", \\\"pgid\\\": 3865, \\\"pid\\\": 3865, \\\"pidAbsent\\\": true, \\\"requiredCurrentClosure\\\": true, \\\"signalsSent\\\": false}], \\\"schema\\\": \\\"pinkha.task-stream-native-remote-closure-snapshot/1\\\", \\\"signalsSent\\\": false, \\\"supervisorExit\\\": 2}\\n\"},{\"name\":\"actual-remote-closure.stderr\",\"bytes\":0,\"sha256\":\"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855\",\"content\":\"\"}]}}")
def put(name,value):
 p=C/name;b=(json.dumps(value,sort_keys=True,indent=2)+"\n").encode()
 with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
 return {"path":str(p),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
job=put("actual-job-result.json",v["job"])
diagnosis=put("actual-bootstrap-regex-diagnosis.json",v["diagnosis"])
def stable(s):return(s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def row(p):
 a=p.lstat();r={"mode":stat.S_IMODE(a.st_mode),"uid":a.st_uid,"gid":a.st_gid,"mtime_ns":a.st_mtime_ns,"ctime_ns":a.st_ctime_ns,"device":a.st_dev,"inode":a.st_ino,"nlink":a.st_nlink}
 if stat.S_ISDIR(a.st_mode):r["type"]="directory"
 elif stat.S_ISLNK(a.st_mode):r.update(type="symlink",target=os.readlink(p));assert stable(a)==stable(p.lstat())
 else:
  assert stat.S_ISREG(a.st_mode) and a.st_size<=8*1024**2
  h=hashlib.sha256();count=0
  fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
  with os.fdopen(fd,"rb") as f:
   assert stable(os.fstat(f.fileno()))==stable(a)
   for block in iter(lambda:f.read(1024**2),b""):h.update(block);count+=len(block)
   assert stable(os.fstat(f.fileno()))==stable(a)
  assert stable(a)==stable(p.lstat()) and count==a.st_size
  r.update(type="file",bytes=count,sha256=h.hexdigest())
 return r
roots={"executed-gcp-phase":B/"task-stream-native-execution/baseline-r3-20261207-0620","executed-outer-controls":T/"native-outer-r4-manifest-keys","executed-native-controls":T/"native-controller-r6-final-r3-bindings","independent-closure":C/"independent-closure"}
singles={"actual-job-result.json":C/"actual-job-result.json","actual-bootstrap-regex-diagnosis.json":C/"actual-bootstrap-regex-diagnosis.json","read-independent-closure.py":C/"read-independent-closure.py","launch-independent-closure.py":C/"launch-independent-closure.py"}
def snapshot():
 result={};paths={}
 for prefix,root in roots.items():
  assert root.is_dir() and not root.is_symlink() and root.resolve()==root
  result[prefix]=row(root);paths[prefix]=root
  for directory,dirs,files in os.walk(root,followlinks=False):
   dirs.sort();files.sort()
   for name in dirs+files:
    p=pathlib.Path(directory)/name;key=prefix+"/"+str(p.relative_to(root))
    result[key]=row(p);paths[key]=p
 for key,p in singles.items():result["refusal-metadata/"+key]=row(p);paths["refusal-metadata/"+key]=p
 assert len(result)<=2000 and sum(x.get("bytes",0) for x in result.values())<=50*1024**2
 return result,paths
before,paths=snapshot()
manifest={"schema":"pinkha.task-stream-bootstrap-refusal-complete-gcp-manifest/1","source":"808c5075ab260a57844ba2c5127c7e1299ec9ffe","attempt":"baseline-r3-20261207-0620","members":before,"noNativeOrPackagePayloadClaim":True,"readOnlyRemoteProofSHA256":"bb3032f371364e0f3f668ee65b68f7c9072204fc9e0a6f8f8e6d468a3b4a3351"}
mf=put("complete-manifest.json",manifest)
archive=C/"complete-bootstrap-refusal.tar.gz"
with tarfile.open(archive,"x:gz",format=tarfile.PAX_FORMAT,compresslevel=3) as tf:
 for name,r in sorted(before.items()):
  p=paths[name];info=tarfile.TarInfo(name);info.mode=r["mode"];info.uid=r["uid"];info.gid=r["gid"]
  info.mtime=r["mtime_ns"]//10**9;info.pax_headers={"mtime":str(r["mtime_ns"]//10**9)+"."+str(r["mtime_ns"]%10**9).zfill(9)}
  if r["type"]=="directory":info.type=tarfile.DIRTYPE;tf.addfile(info)
  elif r["type"]=="symlink":info.type=tarfile.SYMTYPE;info.linkname=r["target"];tf.addfile(info)
  else:
   info.type=tarfile.REGTYPE;info.size=r["bytes"]
   with p.open("rb") as f:tf.addfile(info,f)
seen=set();total=0
with tarfile.open(archive,"r|gz") as tf:
 for member in tf:
  assert member.name in before and member.name not in seen;seen.add(member.name);r=before[member.name]
  assert (member.mode,member.uid,member.gid)==(r["mode"],r["uid"],r["gid"])
  assert member.pax_headers["mtime"]==str(r["mtime_ns"]//10**9)+"."+str(r["mtime_ns"]%10**9).zfill(9)
  if r["type"]=="directory":assert member.isdir()
  elif r["type"]=="symlink":assert member.issym() and member.linkname==r["target"]
  else:
   assert member.isfile() and member.size==r["bytes"];h=hashlib.sha256();count=0
   with tf.extractfile(member) as f:
    for block in iter(lambda:f.read(1024**2),b""):h.update(block);count+=len(block)
   assert count==r["bytes"] and h.hexdigest()==r["sha256"];total+=count
assert seen==set(before)
after,_=snapshot();assert before==after
def absent(pid,group=False):
 try:(os.killpg if group else os.kill)(pid,0);return False
 except ProcessLookupError:return True
 except PermissionError:return False
local=[{"pid":p,"pgid":p,"pidAbsent":absent(p),"groupAbsent":absent(p,True),"signalsSent":False} for p in [1816143,1816149,1817187]]
assert all(x["pidAbsent"] and x["groupAbsent"] for x in local)
a=row(archive)
proof={"schema":"pinkha.task-stream-bootstrap-refusal-complete-custody/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"status":"BOOTSTRAP_ONLY_REFUSAL_COMPLETE_GCP_CUSTODY_AND_INDEPENDENT_CLOSURE","job":job,"diagnosis":diagnosis,"archive":{"path":str(archive),"bytes":a["bytes"],"sha256":a["sha256"]},"manifest":mf,"members":len(seen),"regularFiles":sum(x["type"]=="file" for x in before.values()),"fileBytes":total,"allMembersStreamedAndReadBack":True,"allInputTreesStable":True,"localCurrentClosure":local,"remoteProof":{"path":str(C/"independent-closure/stdout.json"),"sha256":"bb3032f371364e0f3f668ee65b68f7c9072204fc9e0a6f8f8e6d468a3b4a3351"},"independentTransport":{"path":str(C/"independent-closure/transport.json"),"sha256":"20bfd9f38dcc8a45239c7b1a9705e0fc60cfc058166ede0765a0ca6df1f4b456"},"actualBootstrapPID":3865,"nativeControllerCreated":False,"nativeSupervisorCreated":False,"macControlDirectoryAbsent":True,"macWorkspaceAbsent":True,"bothNewMacLeasesAbsent":True,"resolveInvocations":0,"testInvocations":0,"nativeAcceptance":False,"noNativeArchiveClaim":True,"oldRawLeaseUnmodifiedAndCounted":True,"allocationReleaseClaimed":False,"hiddenReadObserverTaskJoinClaimed":False,"kernelSelfHighWaterRSSBytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024}
pr=put("complete-custody-proof.json",proof)
print(json.dumps({"proof":pr,"archive":proof["archive"],"manifest":mf,"members":len(seen),"files":proof["regularFiles"],"fileBytes":total,"localClosure":local,"native0":True,"holdUnreleased":True}))
