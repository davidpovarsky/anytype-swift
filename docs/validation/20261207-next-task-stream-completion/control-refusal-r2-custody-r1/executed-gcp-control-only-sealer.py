from pathlib import Path
import os,stat,json,hashlib,base64,tarfile,io,time,datetime,resource
T=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-completion-preclaim")
OUT=T/"baseline-r2-control-refusal-custody-r1"
OUT.mkdir(mode=0o700)
deadline=time.monotonic()+40
def check():assert time.monotonic()<deadline
def ident(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def digest(p):
 a=p.lstat();assert stat.S_ISREG(a.st_mode) and not p.is_symlink()
 h=hashlib.sha256();n=0
 with p.open("rb") as f:
  for b in iter(lambda:f.read(1024**2),b""):check();h.update(b);n+=len(b)
 assert ident(a)==ident(p.lstat()) and n==a.st_size
 return h.hexdigest()
O=T/"native-outer-r3-isolated"
raw_path=O/"actual-refusal-independent-r2/stdout.json"
assert digest(raw_path)=="db003aef6a2f945ebdb0a92ecb732f3c024ce4b3068871529ec4c80f57e5a38b"
data=json.loads(raw_path.read_bytes())
assert data["status"]=="CONTROL_MANIFEST_KEY_PREMISE_PROVED_ORIGINAL277_EXACT"
assert data["all277OriginalNodesBeforeAfterExact"] and data["currentControlBeforeAfterExact"]
assert data["currentControlNodes"]==54 and data["currentControlFileBytes"]==1880202
assert data["currentReceipt"]["exit"]==75 and data["currentReceipt"]["commands"]==[]
assert data["currentReceipt"]["custodyError"]=="KeyError('original-package')"
assert data["resolverDispatched"] is False and data["nativeDispatched"] is False and data["nativeTests"]==0
closure_path=O/"actual-refusal-final-closure-r1/stdout.json"
assert digest(closure_path)=="138b58e8fe7684d94730ba19cc335315f02741ad9293d23ef9a3cf82074c5a9a"
closure=json.loads(closure_path.read_bytes())
assert len(closure["observations"])==20 and all(x["pidAbsent"] and x["groupAbsent"] for x in closure["observations"])
assert len(closure["locks"])==3 and all(x["free"] for x in closure["locks"])
transports=[]
for name,sha in [
 ("actual-refusal-independent-r1","708cc3a2d01070d9dabf5ecd0fb04c7c66683a23f508d0b92882032df8583604"),
 ("actual-refusal-independent-r2","7a02faa3ae90e4b17f6ba0f79f993aedcadde9d90253cbde5214685b842c944f"),
 ("actual-refusal-final-closure-r1","c713a69b6a2a11c01c0c72bdee19cc6d2183f87c93c6cc77b0bd4f8f26d33edd")]:
 p=O/name/"transport.json";assert digest(p)==sha;r=json.loads(p.read_bytes())
 assert r["parentReaped"] and r["signalAuthorityRetired"] and r["pidAbsent"] and r["groupAbsent"] and r["closure_pending"] is False
 transports.append({"path":str(p),"sha256":sha,"pid":r["pid"],"exit":r["exit"],"closed":True})
rows={};gcp_paths={};mac_raw=data["currentControlRawBase64"]
for name,row in data["currentControlMetadata"].items():
 key="mac/"+name
 rows[key]={"type":row["type"],"size":row["bytes"],"mode":row["mode"],"uid":row["uid"],"gid":row["gid"],"mtime_ns":row["mtime_ns"],"sourcePath":row["path"],"sourceNativeMetadata":row}
 if row["type"]=="file":
  b=base64.b64decode(mac_raw[name],validate=True);assert len(b)==row["bytes"] and hashlib.sha256(b).hexdigest()==row["sha256"]
  rows[key]["sha256"]=row["sha256"]
def add_path(path,name):
 check();assert name not in rows and len(rows)<2048
 a=path.lstat();assert not path.is_symlink() and path.resolve()==path and a.st_uid==0
 item={"mode":stat.S_IMODE(a.st_mode),"uid":a.st_uid,"gid":a.st_gid,"mtime_ns":a.st_mtime_ns,"sourcePath":str(path),"stableIdentity":list(ident(a))}
 if stat.S_ISDIR(a.st_mode):item.update(type="directory",size=0)
 else:assert stat.S_ISREG(a.st_mode);item.update(type="file",size=a.st_size,sha256=digest(path))
 rows[name]=item;gcp_paths[name]=path
 if item["type"]=="directory":
  for child in sorted(path.iterdir()):add_path(child,name+"/"+child.name)
for root,prefix in [(O,"gcp/native-outer-r3-isolated"),(T/"native-controller-r4-isolated-baseline","gcp/native-controller-r4-isolated-baseline"),(T.parent/"task-stream-native-execution/baseline-r2-20261207-0540","gcp/actual-execution")]:
 add_path(root,prefix)
for rel,prefix,sha in [
 ("failure-custody-r1/complete-gcp-control-and-transport-history.tar.gz","gcp/prior-history/complete-gcp-control-and-transport-history.tar.gz","508a56f6fcf6231a5b5944c78fcbef934d01f8457d677c42ac15fc521f59f5b6"),
 ("failure-custody-r1/full-gcp-history-map.json","gcp/prior-history/full-gcp-history-map.json","83670bbc21b292f521ce4a00a8abd54ed16801fe278d5c2b63cac9fb3f99b006"),
 ("failure-custody-r2-native-xattrs/complete-first-custody-failure-history.tar.gz","gcp/prior-history/complete-first-custody-failure-history.tar.gz","aefe5ebb00f899c721e22c84485a0cb1d9cc5bcd83cf4d264befbc5cb0376880"),
 ("failure-custody-r2-native-xattrs/complete-prior-failure-history-map.json","gcp/prior-history/complete-prior-failure-history-map.json","03e4ac908ca24e096f1153a3ca76ab07137a02a58e70a209e478124dad6eaa90")]:
 p=T/rel;assert digest(p)==sha;add_path(p,prefix)
total=sum(r["size"] for r in rows.values());assert total<48*1024**2
manifest={"schema":"pinkha.task-stream-control-only-refusal-full-custody/1","attempt":data["attempt"],"members":len(rows),"fileBytes":total,"macControlNodes":54,"macControlFileBytes":1880202,"rows":rows,"noNewWorkspaceOrNativeProducts":True,"originalNativeFailureArchiveUnchangedAndNotRetransferred":data["priorCompleteFailure"]["archive"],"nativeRestorationQualification":False}
mb=(json.dumps(manifest,indent=2,sort_keys=True)+"\n").encode()
with (OUT/"complete-control-only-manifest.json").open("xb") as f:f.write(mb)
archive=OUT/"complete-control-only-refusal.tar.gz"
with archive.open("xb") as output:
 with tarfile.open(fileobj=output,mode="w|gz",format=tarfile.PAX_FORMAT) as tf:
  for name,row in sorted(rows.items()):
   check();ti=tarfile.TarInfo(name);ti.mode=row["mode"];ti.uid=row["uid"];ti.gid=row["gid"];ti.mtime=row["mtime_ns"]//10**9
   ti.pax_headers={"mtime":str(row["mtime_ns"]//10**9)+"."+str(row["mtime_ns"]%10**9).zfill(9)}
   if row["type"]=="directory":ti.type=tarfile.DIRTYPE;tf.addfile(ti)
   else:
    ti.size=row["size"]
    if name.startswith("mac/"):
     b=base64.b64decode(mac_raw[name[4:]],validate=True);tf.addfile(ti,io.BytesIO(b))
    else:
     with gcp_paths[name].open("rb") as f:tf.addfile(ti,f)
seen=set();count=0
with tarfile.open(archive,"r|gz") as tf:
 for member in tf:
  check();assert member.name in rows and member.name not in seen;seen.add(member.name);row=rows[member.name]
  assert (member.mode,member.uid,member.gid)==(row["mode"],row["uid"],row["gid"])
  assert member.pax_headers["mtime"]==str(row["mtime_ns"]//10**9)+"."+str(row["mtime_ns"]%10**9).zfill(9)
  if row["type"]=="directory":assert member.isdir()
  else:
   assert member.isfile() and member.size==row["size"];h=hashlib.sha256();n=0
   with tf.extractfile(member) as f:
    for b in iter(lambda:f.read(1024**2),b""):check();h.update(b);n+=len(b)
   assert h.hexdigest()==row["sha256"] and n==row["size"];count+=n
assert seen==set(rows) and count==total
for name,path in gcp_paths.items():
 assert list(ident(path.lstat()))==rows[name]["stableIdentity"]
 if rows[name]["type"]=="file":assert digest(path)==rows[name]["sha256"]
execution=json.loads((T.parent/"task-stream-native-execution/baseline-r2-20261207-0540/receipt.json").read_bytes())
assert execution["exitCode"]==75 and execution["allLocalProcessesClosed"] and execution["allRemoteProcessesClosed"] and not execution["closure_pending"]
assert len(execution["commands"])==2 and all(x["parentReaped"] and x["signalAuthorityRetired"] and x["closureVerified"] for x in execution["commands"])
proof={"schema":"pinkha.task-stream-isolated-refusal-complete-custody-proof/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"status":"CONTROL_ONLY_REFUSAL_CUSTODY_AND_CURRENT_CLOSURE_COMPLETE","actualAttempt":data["attempt"],"actualNativeGrant":"41f7a28b9d1a46a029a4513db54a5b23bf4404b7766c7c0af87e0e146aa31941","actualJob":"job_c1844f723e9f","actualExit":75,"resolverInvocations":0,"nativeInvocations":0,"testsRun":0,"original13FixturesUnchanged":True,"controllerError":data["currentReceipt"]["error"],"secondaryCustodyError":data["currentReceipt"]["custodyError"],"keyDiagnosis":data["manifestKeyDiagnosis"],"all277OriginalNodesBytesStableNativeMetadataAndArchiveExact":True,"oldRawPendingSupervisorLeaseUnchanged":True,"actualWorkspaceAndNativeLeaseAbsent":data["workspaceAndNativeLeaseAbsence"],"actualCurrentProcesses":data["currentProcessObservations"],"finalClosure20KnownIdentitiesAnd3FreeLocks":{"path":str(closure_path),"bytes":closure_path.stat().st_size,"sha256":digest(closure_path)},"currentSupervisorFinishedLease":{"path":data["currentControlMetadata"]["current-supervisor-lease.json"]["path"],"bytes":1307,"sha256":"250d5675e7f709546b1ddda6d5074c77f30ba05cab892b2efa7ae44651a1673e","state":"finished","exit_code":75},"rawIndependentRead":{"path":str(raw_path),"bytes":raw_path.stat().st_size,"sha256":digest(raw_path)},"closedReadTransports":transports,"actualExecution":{"path":str(T.parent/"task-stream-native-execution/baseline-r2-20261207-0540/receipt.json"),"sha256":"a63a8ed9ba5b7bc068a41aba51ec1e237ee1dc88cb4a3d19c4e12f30a9efdb35","closedCommands":[{"pid":x["pid"],"pgid":x["pgid"],"exit":x["exit"]} for x in execution["commands"]]},"archive":{"path":str(archive),"bytes":archive.stat().st_size,"sha256":digest(archive),"members":len(rows),"fileBytes":total,"everyMemberReadBack":True},"manifest":{"path":str(OUT/"complete-control-only-manifest.json"),"bytes":len(mb),"sha256":hashlib.sha256(mb).hexdigest()},"macControlScope":{"nodes":54,"fileBytes":1880202,"completeRecursiveRawBytes":True,"sourceBeforeAfterExact":True,"partialOriginalArchiveIncluded":True},"firstObserverSchemaPremiseRetained":"708cc3a2d01070d9dabf5ecd0fb04c7c66683a23f508d0b92882032df8583604","noMacWritesDuringDiagnosisAndCustody":True,"noNativeOrResolverReplay":True,"noCacheReuseOrRestoreQualification":True,"resourceReleaseRequiresRootDisposition":True,"currentHeldNativeBytes":{"disk":2*1024**3,"memory":1536*1024**2},"sourceBudget":{"disk":64*1024**2,"memory":256*1024**2},"kernelSelfMaxRSSBytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024}
pb=(json.dumps(proof,indent=2,sort_keys=True)+"\n").encode()
with (OUT/"complete-control-only-custody-proof.json").open("xb") as f:f.write(pb)
print(json.dumps({"proof":str(OUT/"complete-control-only-custody-proof.json"),"bytes":len(pb),"sha256":hashlib.sha256(pb).hexdigest(),"archive":proof["archive"],"manifest":proof["manifest"],"actualExit":75,"nativeTests":0,"kernelSelfMaxRSSBytes":proof["kernelSelfMaxRSSBytes"],"noMacWrites":True,"holdNotReleased":True}))
