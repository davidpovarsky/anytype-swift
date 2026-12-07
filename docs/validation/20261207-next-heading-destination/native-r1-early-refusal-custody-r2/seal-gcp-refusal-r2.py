import pathlib,json,hashlib,stat,os,tarfile,io,datetime,time,resource
B=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a");HD=B/"heading-destination-preclaim"
C=HD/"native-r1-early-refusal-custody-r2"
assert not os.path.lexists(C)
PRESERVED_FAILURES=json.loads('{"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/native-r1-early-refusal-custody-r1/failure-diagnostic-r1.json": "beb088a0fec5b9b8f795d7d0e42608cc3344fd120e2c0ca21ead4630221de055", "/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/native-r1-early-refusal-custody-r1/heading-destination-native-r1-refusal.tar.gz": "0c782f59c16ee78dd3d3210e6b9578cf3dcef9289b630fa25a3c40db7c840815", "/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/native-r1-early-refusal-custody-r1/manifest.json": "e6f79619dc752b07a77bdf108b693c2deced7782031f57dd6ab3f9cab0f43564", "/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/native-r1-early-refusal-custody-r1/seal-gcp-refusal-r1.py": "1c32f8c1967473da9508a035d41bb665d1d3af9c169d66e895f3c04410643046"}')
for failurePath,failureSHA in PRESERVED_FAILURES.items():assert hashlib.sha256(pathlib.Path(failurePath).read_bytes()).hexdigest()==failureSHA
proofPath=HD/"native-r1-early-refusal-independent-r1/native-r1-independent-closure.json"
proofRaw=proofPath.read_bytes()
assert len(proofRaw)==13197 and hashlib.sha256(proofRaw).hexdigest()=="ddbf7e227dd3e8f1fbd3f3647f367fdd1050fa299ebce42c1f8fc6503ba62cb2"
proof=json.loads(proofRaw);assert proof["allCurrentNumericObservationsAbsent"] and all(x["free"] for x in proof["locks"]) and proof["phase"]["members"]==[]
assert proof["nativeChildrenExecuted"]==proof["grammarChildrenExecuted"]==proof["nativeMethodsExecuted"]==0
transportPath=HD/"native-r1-early-refusal-independent-r1/native-r1-independent-read-transport.json"
traw=transportPath.read_bytes();assert len(traw)==902 and hashlib.sha256(traw).hexdigest()=="01a15d2dbc3fc099068f9098fc92d304c8595c8febb134ad6e9907b4204f5590"
tr=json.loads(traw);assert tr["allOwnedTransportClosed"] and tr["exitCode"]==0
assert hashlib.sha256((HD/"native-transport-r1-final/native-r1-transport.json").read_bytes()).hexdigest()=="3df34dedee96c2d64cce39a50b69ab0bd483f377c37bf1cb477408df115577da"
scopes=[HD/x for x in ["native-r1-actual-source","native-transport-r1-final","native-r1-early-refusal-independent-r1","native-grant-r1"]]
members={};scopeMembership={}
for d in scopes:
 names=[]
 for p in sorted(d.rglob("*")):
  st=p.lstat();assert not p.is_symlink()
  if stat.S_ISDIR(st.st_mode):continue
  assert stat.S_ISREG(st.st_mode),str(p)
  rel=str(p.relative_to(B));members[rel]=p;names.append(str(p.relative_to(d)))
 scopeMembership[str(d)]=names
extra=[
HD/"control-stage-r1/independent-r1/final-controller-stage-r1.json",
HD/"control-stage-r1/independent-r1/control-independent-closure-r1.json",
HD/"control-stage-r1/independent-r1/control-independent-read-r1-transport.json",
HD/"control-stage-r1/independent-r1/actual-full-readback-r1.json",
HD/"control-stage-r1/independent-r1/root-actual-control-stage-and-closure-review-r1.json",
B/"excerpt-find-preclaim/native-independent-r1-final/native-r1-independent-read.py",
B/"excerpt-find-preclaim/native-independent-r1-final/launch-native-r1-independent-read.py",
B/"canonical-legacy-failure-primary-20261206-1641.json",
B/"canonical-legacy-native03-current-closure-20261206-1642.json",
B/"space-recency-native-source-r1/canonical-phase-accounting-r2.py",
B/"space-recency-native-source-r1/canonical-phase-proof-inputs/root-cold-r4-receipt.json"]
for name in ["native-r1-remote-dispatch.py","launch-native-r1.py","whole-inverse.json","source-plan.json","remote.diff","launcher.diff"]:
 extra.append(HD/"native-transport-template-r1"/name)
extra.extend(pathlib.Path(p) for p in PRESERVED_FAILURES)
for p in extra:
 assert p.is_file() and not p.is_symlink(),str(p)
 members[str(p.relative_to(B))]=p
fullControls={}
for name,row in [(x["name"],x) for x in proof["stagedControls"]]:
 if name=="run-heading-destination10-mac1-r1.py":p=HD/"native-r1-actual-source"/name
 elif name=="native-spec-r1.json":p=HD/"native-r1-actual-source"/name
 elif name=="canonical-phase-accounting-r2.py":p=B/"space-recency-native-source-r1/canonical-phase-accounting-r2.py"
 elif name.endswith("legacy-primary.json"):p=B/"canonical-legacy-failure-primary-20261206-1641.json"
 elif name.endswith("legacy-native03-current-closure.json"):p=B/"canonical-legacy-native03-current-closure-20261206-1642.json"
 elif name.endswith("root-cold-r4-receipt.json"):p=B/"space-recency-native-source-r1/canonical-phase-proof-inputs/root-cold-r4-receipt.json"
 else:raise AssertionError(name)
 b=p.read_bytes();assert len(b)==row["bytes"] and hashlib.sha256(b).hexdigest()==row["sha256"]
 fullControls[name]={"actualMacBinding":row,"sameWholeBytesGCPInput":str(p.relative_to(B))}
C.mkdir()
sealer=C/"seal-gcp-refusal-r2.py";sourceBytes=pathlib.Path(__file__).read_bytes()
with sealer.open("xb") as f:f.write(sourceBytes)
members[str(sealer.relative_to(B))]=sealer
prefix="heading-destination-native-r1-refusal"
rows={}
def state(p):
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and not p.is_symlink()
 return {"type":"file","bytes":st.st_size,"mode":stat.S_IMODE(st.st_mode),"uid":st.st_uid,"gid":st.st_gid,"device":st.st_dev,"inode":st.st_ino,"nlink":st.st_nlink,"mtime_ns":st.st_mtime_ns,"ctime_ns":st.st_ctime_ns}
before={}
for rel,p in sorted(members.items()):
 st=state(p);digest=hashlib.sha256()
 with p.open("rb") as f:
  for chunk in iter(lambda:f.read(65536),b""):digest.update(chunk)
 assert state(p)==st
 before[rel]=st
 rows[rel]={"originalPath":str(p),**st,"sha256":digest.hexdigest(),"archivePath":prefix+"/inputs/"+rel}
assert len(rows)<128 and sum(x["bytes"] for x in rows.values())<16*1024**2
manifest={"schema":"heading-destination-native-r1-early-refusal-complete-gcp-custody/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"authorization":"Root explicitly authorized small GCP-only immutable refusal packet after actual observer, within existing64MiB/256MiB source allocation; related one-observer grant44b61.","outcome":"PRE_CHILD_WARM_CACHE_REFUSAL; Core10/App3 NOT_RUN","nativeAttemptJob":"job_7621ec6c0d27","observerJob":"job_ba67b137dfb5","source":"d4712b7042d0928f902e1b06a5cf114c685291bd","inputDirectories":scopeMembership,"files":rows,"inputFiles":len(rows),"logicalInputBytes":sum(x["bytes"] for x in rows.values()),"allSixOriginalStagedControlsFullBytesIncluded":fullControls,"actualProofSHA256":"ddbf7e227dd3e8f1fbd3f3647f367fdd1050fa299ebce42c1f8fc6503ba62cb2","actualObserverTransportSHA256":"01a15d2dbc3fc099068f9098fc92d304c8595c8febb134ad6e9907b4204f5590","actualNativeTransportSHA256":"3df34dedee96c2d64cce39a50b69ab0bd483f377c37bf1cb477408df115577da","priorHistoricalPackets":"Remain protected external original custody referenced by exact immutable native spec. This packet preserves this pre-child failed attempt and its observation; it does not claim to reverify or restore301/417/live38.","noMacAction":True,"noCacheRepairOrNativeRetry":True,"manualHoldReleased":False,"stabilityFields":"type,size,mode,uid,gid,device,inode,nlink,mtime_ns,ctime_ns and full SHA256; atime excluded because reads may update it"}
mraw=(json.dumps(manifest,indent=2,sort_keys=True)+"\n").encode()
mp=C/"manifest.json"
with mp.open("xb") as f:f.write(mraw)
archive=C/"heading-destination-native-r1-refusal.tar.gz"
with archive.open("xb") as af:
 with tarfile.open(fileobj=af,mode="w:gz",format=tarfile.PAX_FORMAT) as tf:
  for rel,p in sorted(members.items()):
   row=rows[rel];assert state(p)==before[rel]
   info=tf.gettarinfo(str(p),arcname=row["archivePath"]);assert info.isfile() and info.size==row["bytes"] and stat.S_IMODE(info.mode)==row["mode"] and info.uid==row["uid"] and info.gid==row["gid"]
   with p.open("rb") as f:tf.addfile(info,f)
   assert state(p)==before[rel]
  info=tarfile.TarInfo(prefix+"/manifest.json");info.size=len(mraw);info.mode=0o644;info.uid=os.getuid();info.gid=os.getgid();info.mtime=int(time.time())
  tf.addfile(info,io.BytesIO(mraw))
expected={x["archivePath"]:x for x in rows.values()}
expected[prefix+"/manifest.json"]={"bytes":len(mraw),"mode":0o644,"uid":os.getuid(),"gid":os.getgid(),"sha256":hashlib.sha256(mraw).hexdigest()}
seen=set();readback=[]
with tarfile.open(archive,"r:gz") as tf:
 for item in tf:
  assert item.name in expected and item.name not in seen and item.isfile(),item.name
  e=expected[item.name];assert (item.size,item.mode,item.uid,item.gid)==(e["bytes"],e["mode"],e["uid"],e["gid"]),item.name
  f=tf.extractfile(item);h=hashlib.sha256();count=0
  for chunk in iter(lambda:f.read(65536),b""):count+=len(chunk);h.update(chunk)
  assert count==e["bytes"] and h.hexdigest()==e["sha256"],item.name
  seen.add(item.name);readback.append({"name":item.name,"bytes":count,"sha256":h.hexdigest(),"mode":item.mode,"uid":item.uid,"gid":item.gid})
assert seen==set(expected)
for rel,p in members.items():
 assert state(p)==before[rel],str(p)
 h=hashlib.sha256()
 with p.open("rb") as f:
  for chunk in iter(lambda:f.read(65536),b""):h.update(chunk)
 assert h.hexdigest()==rows[rel]["sha256"]
for d in scopes:
 assert sorted(str(p.relative_to(d)) for p in d.rglob("*") if p.is_file() or p.is_symlink())==scopeMembership[str(d)],str(d)
araw=archive.read_bytes();assert len(araw)<16*1024**2
def meta(p):
 b=p.read_bytes();return {"path":str(p),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024
assert peak<256*1024**2
record={"schema":"heading-native-r1-refusal-gcp-custody-readback/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"status":"SEALED_COMPLETE_GCP_REFUSAL_CUSTODY","archive":meta(archive),"manifest":meta(mp),"sealer":meta(sealer),"indexedInputFiles":len(rows),"archiveMembers":len(seen),"logicalInputBytes":manifest["logicalInputBytes"],"members":readback,"allOriginalInputsByteModeIdentityStable":True,"fourOwnInputDirectoryMembershipsExact":True,"allSixStagedControlFullByteCopiesIncluded":True,"actualNativeOutcome":"Core0/AppGrammar0; required original warm scratch missing","actualObserverAllAbsent":True,"actualTwoLocksFree":True,"peakRSSBytes":peak,"createdOutputBytesBeforeReadback":sum(p.stat().st_size for p in C.iterdir()),"MacActions":0,"nativeRetry":False,"manualHoldReleased":False}
rp=C/"complete-readback-r1.json";rr=(json.dumps(record,indent=2,sort_keys=True)+"\n").encode()
with rp.open("xb") as f:f.write(rr)
assert sum(p.stat().st_size for p in C.iterdir())<64*1024**2
print(json.dumps({"archive":meta(archive),"manifest":meta(mp),"readback":meta(rp),"sealer":meta(sealer),"inputFiles":len(rows),"archiveMembers":len(seen),"logicalInputBytes":manifest["logicalInputBytes"],"createdOutputBytes":sum(p.stat().st_size for p in C.iterdir()),"peakRSSBytes":peak,"allBytesMembersModesReadBack":True,"allOriginalInputsStable":True,"manualHoldReleased":False}))
