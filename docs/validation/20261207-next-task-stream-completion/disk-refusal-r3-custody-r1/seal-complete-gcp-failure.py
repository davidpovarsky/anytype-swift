import pathlib,json,hashlib,stat,os,tarfile,datetime,signal,resource
signal.alarm(50)
B=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
T=B/"task-stream-completion-preclaim"
C=T/"baseline-r3-disk-refusal-custody-r1"
P=B/"task-stream-native-execution/baseline-r3-20261207-0655"
def put(name,value):
 p=C/name;b=(json.dumps(value,sort_keys=True,indent=2)+"\n").encode()
 with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
 return {"path":str(p),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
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

def read_bound(path,expected):
 a=row(path);assert a["type"]=="file" and a["sha256"]==expected
 raw=path.read_bytes();assert hashlib.sha256(raw).hexdigest()==expected and row(path)==a
 return raw
raw=read_bound(P/"receipt.json","fd8b01adb3d0b4e27618326162e639e69c8bf57d72b15de10162fd6abba0dca5")
receipt=json.loads(raw)
assert receipt["exitCode"]==125 and receipt["status"]=="CLOSURE_PENDING_NO_RETRY"
assert receipt["attempt"]=="baseline-r3-20261207-0655" and receipt["nativeResult"] is None
assert receipt["allLocalProcessesClosed"] is False and receipt["allRemoteProcessesClosed"] is False
assert receipt["nativeTestsByGCP"]==0 and receipt["compilerCommands"]==0
assert len(receipt["commands"])==2
first,failed=receipt["commands"]
assert first["label"]=="one-native-launch" and first["pid"]==first["pgid"]==1838101 and first["exit"]==2
assert first["parentReaped"] and first["signalAuthorityRetired"] and first["closureVerified"]
assert failed["label"]=="actual-remote-closure" and failed["launchStarted"] is True and failed["launchIdentityUnknown"] is True
assert failed["launchError"]=="OSError(7, 'Argument list too long')" and "pid" not in failed and "pgid" not in failed
assert receipt["remoteClosureReadError"]["type"]=="OSError" and "line 1955" in receipt["remoteClosureReadError"]["traceback"]
boot=json.loads(read_bound(P/"one-native-launch.stdout","c8960ed6fab352360328407e0129bda4c884a1efdeb1c30393bfbcd82d5cd07a"))["bootstrap"]
assert boot["pid"]==boot["pgid"]==16040 and boot["childrenSpawned"]==0 and boot["handoffStarted"] is False
assert boot["exitCode"]==2 and boot["files"]=={} and "NO_DISPATCH" in boot["error"]["message"]
read_bound(P/"control-payload.json","1ec39190a868a04173d0566ef7b0878a7a92344dbc6aa323c35ab97aedd79dac")
contract=json.loads(read_bound(C/"installed-popen-e2big-closure-contract.json","53589722ee12c61e765dde6cfd877e673bc16daa5baade8e36bf7f5c422843e0"))
assert contract["sha256"]=="baa9f9138d8d20df6284f67e7d2e790f847f65e2c5370de322d54cccd737f2d9"
assert contract["path"]=="/usr/lib/python3.12/subprocess.py"
read_bound(pathlib.Path(contract["path"]),contract["sha256"])
transport=json.loads(read_bound(C/"independent-closure/transport.json","e0a7f551ebebdca6ed8d52a7c9040a22ff3193c1a7727b75003ed5f6eff091c6"))
assert transport["exit"]==0 and transport["pid"]==transport["pgid"]==1843911
assert transport["parentReaped"] and transport["signalAuthorityRetired"] and transport["pidAbsent"] and transport["groupAbsent"]
assert transport["closure_pending"] is False and transport["signalsSent"] is False and transport["stderrBytes"]==0
out=read_bound(C/"independent-closure/stdout.json","0f1320570ac5bb98340a9b3ba20c353182ffaae879a44ac3f5677a4e1dd1915a")
records=[json.loads(line) for line in out.splitlines() if line.strip()]
assert len(records)==2
remote,supp=records
assert remote["schema"]=="pinkha.task-stream-native-remote-closure-snapshot/1"
assert remote["allOriginalProcessesClosed"] and remote["bootstrapOnlyRefusal"] and not remote["nativeQualified"]
assert remote["nativeResult"]["nativeDispatched"] is False and remote["nativeResult"]["tests_run"]==0
assert len(remote["processes"])==1 and remote["processes"][0]["pid"]==remote["processes"][0]["pgid"]==16040
assert remote["processes"][0]["pidAbsent"] and remote["processes"][0]["groupAbsent"]
assert supp["schema"]=="pinkha.task-stream-bootstrap-refusal-independent-closure/1"
assert supp["noMacWrites"] and supp["noNative"] and supp["controllerAndSupervisorNotCreated"]
assert supp["bootstrap"]["pid"]==supp["bootstrap"]["pgid"]==16040 and supp["bootstrap"]["pidAbsent"] and supp["bootstrap"]["groupAbsent"]
expected_absent=[
 "/Users/m1/builds/pinkha-next-task-stream-controls-255b921a/native-r3",
 "/Users/m1/builds/pinkha-next-task-stream-completion-r3-255b921a",
 "/Users/m1/.local/state/mac-storage/leases/pinkha-next-task-stream-255b921a-baseline-r3-20261207-0655.json",
 "/Users/m1/.local/state/mac-storage/leases/pinkha-next-task-stream-255b921a-baseline-r3-20261207-0655-supervisor.json"]
assert [x["path"] for x in supp["trueAbsentPaths"]]==expected_absent
assert all(x["lstatAbsent"] is True for x in supp["trueAbsentPaths"])
expected_locks=["/Users/m1/.local/state/mac-storage/locks/pinkha-task-stream-255b921a-"+x+".lock" for x in ["workspace","private-cache","native"]]
assert [x["path"] for x in supp["locks"]]==expected_locks and all(x["free"] is True for x in supp["locks"])
assert [x["sha256"] for x in supp["oldRawEvidenceStable"]]==[
 "164b43fcdc9eff15afbebc870e8c2d945a57446bf5198607bd6599219c7c4c47",
 "67fe599b92b09e7259857705b9709aa8dd90983d1f1388c51b41c04c05489002",
 "3fe51ada59f33a7a71814979f0a8b78d42e158571382f1f117cbd5159f16646e",
 "250d5675e7f709546b1ddda6d5074c77f30ba05cab892b2efa7ae44651a1673e"]
roots={"executed-gcp-phase":P,"executed-outer-controls":T/"native-outer-r5-bootstrap-prefix","executed-native-controls":T/"native-controller-r6-final-r3-bindings","independent-closure":C/"independent-closure"}
outputs={"complete-manifest.json","complete-disk-refusal.tar.gz","complete-custody-proof.json"}
assert all(not os.path.lexists(C/name) for name in outputs)
singles={}
for path in sorted(C.iterdir()):
 if path.name in outputs or path.name=="independent-closure":continue
 assert stat.S_ISREG(path.lstat().st_mode) and not path.is_symlink()
 singles[path.name]=path
expected_top_names=set(singles)|{"independent-closure"}
def snapshot():
 result={};paths={}
 assert {x.name for x in C.iterdir()}-outputs==expected_top_names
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
manifest={"schema":"pinkha.task-stream-disk-refusal-complete-gcp-manifest/1","source":"808c5075ab260a57844ba2c5127c7e1299ec9ffe","attempt":"baseline-r3-20261207-0655","members":before,"noNativeOrPackagePayloadClaim":True,"readOnlyRemoteProofSHA256":"0f1320570ac5bb98340a9b3ba20c353182ffaae879a44ac3f5677a4e1dd1915a","originalOuterReceiptSHA256":"fd8b01adb3d0b4e27618326162e639e69c8bf57d72b15de10162fd6abba0dca5"}
mf=put("complete-manifest.json",manifest)
archive=C/"complete-disk-refusal.tar.gz"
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
local=[{"pid":p,"pgid":p,"pidAbsent":absent(p),"groupAbsent":absent(p,True),"signalsSent":False,"historicalRetirementDoesNotReacquireOwnership":True} for p in [1838101,1843911]]
assert all(x["pidAbsent"] and x["groupAbsent"] for x in local)
a=row(archive)
peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024
assert peak<=256*1024**2
proof={"schema":"pinkha.task-stream-disk-refusal-complete-custody/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"status":"DISK_REFUSAL_AND_E2BIG_COMPLETE_GCP_CUSTODY_AND_INDEPENDENT_CLOSURE","archive":{"path":str(archive),"bytes":a["bytes"],"sha256":a["sha256"]},"manifest":mf,"members":len(seen),"regularFiles":sum(x["type"]=="file" for x in before.values()),"fileBytes":total,"allMembersStreamedAndReadBack":True,"allInputTreesStable":True,"localCurrentClosure":local,"remoteProof":{"path":str(C/"independent-closure/stdout.json"),"sha256":"0f1320570ac5bb98340a9b3ba20c353182ffaae879a44ac3f5677a4e1dd1915a","records":2},"independentTransport":{"path":str(C/"independent-closure/transport.json"),"sha256":"e0a7f551ebebdca6ed8d52a7c9040a22ff3193c1a7727b75003ed5f6eff091c6"},"originalOuterReceipt":{"path":str(P/"receipt.json"),"sha256":"fd8b01adb3d0b4e27618326162e639e69c8bf57d72b15de10162fd6abba0dca5","exitCode":125,"rawClosurePendingUnchanged":True},"actualBootstrapPID":16040,"actualBootstrapExit":2,"diskRefusal":True,"separateClosureTransportError":"E2BIG","failedPopenIntent":{"launchStarted":True,"launchIdentityUnknown":True,"numericPIDRecorded":False,"numericPIDInvented":False,"sourceContract":{"path":str(C/"installed-popen-e2big-closure-contract.json"),"sha256":"53589722ee12c61e765dde6cfd877e673bc16daa5baade8e36bf7f5c422843e0","installedSubprocessSHA256":contract["sha256"]},"runtimeSourceBindingIsSeparateFromActualNumericIdentity":True},"nativeControllerCreated":False,"nativeSupervisorCreated":False,"macControlDirectoryAbsent":True,"macWorkspaceAbsent":True,"bothNewMacLeasesAbsent":True,"resolveInvocations":0,"testInvocations":0,"nativeAcceptance":False,"noNativeArchiveClaim":True,"oldRawLeasesUnmodifiedAndCounted":True,"allocationReleaseClaimed":False,"hiddenReadObserverTaskJoinClaimed":False,"kernelSelfHighWaterRSSBytes":peak,"noMacInvocationBySealer":True}
pr=put("complete-custody-proof.json",proof)
print(json.dumps({"proof":pr,"archive":proof["archive"],"manifest":mf,"members":len(seen),"files":proof["regularFiles"],"fileBytes":total,"localClosure":local,"native0":True,"holdUnreleased":True,"rssBytes":peak}))
