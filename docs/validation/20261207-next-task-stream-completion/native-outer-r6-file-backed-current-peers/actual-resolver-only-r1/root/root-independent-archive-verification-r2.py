import pathlib,json,hashlib,tarfile,decimal,datetime,time,os,stat,resource
started=time.monotonic();deadline=started+45
b=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-completion-preclaim/baseline-r3-resolve-only-observation-r2")
raw=b/"raw-originals";archive=b/"archive-transfer-source/independent-closure/complete-phase.tar.gz"
def digest(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  while True:
   assert time.monotonic()<deadline
   d=f.read(65536)
   if not d:break
   h.update(d)
 return h.hexdigest()
def checked(p,size,sha):
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and s.st_size==size
 d=p.read_bytes();assert hashlib.sha256(d).hexdigest()==sha
 return d
mb=checked(raw/"complete-manifest.json",496622,"4ca788cc39197b6a0b6bb75f84015b76a0800dc3f23529731ae8ea054f58194e");manifest=json.loads(mb)
assert manifest["schema"]=="pinkha.task-stream-complete-native-custody/1" and manifest["attempt"]=="baseline-r3-20261207-0810" and manifest["members"]==1572
assert manifest["source"]=="808c5075ab260a57844ba2c5127c7e1299ec9ffe" and manifest["controllerSHA256"]=="17fc9241f0adbf86b3f39bd65f3db23abd9a5819c20ea63ebcd8c9dd98f49e40"
assert manifest["actualCases"] is None and manifest["nativeExit"] is None and manifest["includesWholeActualScratch"] is True
astat=archive.lstat();assert stat.S_ISREG(astat.st_mode) and astat.st_size==57218805 and not archive.is_symlink()
ah=digest(archive);assert ah=="d272e3579af6956d736ca4594f043dfa77a7e9a6701c19cac43324f1535e0cc7"
expected={}
for tree,rows in manifest["trees"].items():
 assert "/" not in tree and tree not in [".",".."]
 for rel,row in rows.items():
  name=tree if rel=="." else tree+"/"+rel;p=pathlib.PurePosixPath(name)
  assert not p.is_absolute() and ".." not in p.parts and name not in expected
  expected[name]=row
assert len(expected)==1572
counts={"files":0,"directories":0,"symlinks":0};filebytes=0;seen=set();captured={}
needed={"original-package/Package.resolved","original-scratch/workspace-state.json"}
for name in ["swift-async-algorithms","swift-collections"]:
 for part in ["HEAD","config","objects/info/alternates"]:needed.add("original-scratch/checkouts/"+name+"/.git/"+part)
with tarfile.open(archive,"r|gz") as tf:
 for member in tf:
  assert time.monotonic()<deadline
  name=member.name;assert name in expected and name not in seen,(name,"unknown or duplicate")
  seen.add(name);row=expected[name]
  assert (member.mode,member.uid,member.gid)==(row["mode"],row["uid"],row["gid"]),(name,"mode/owner")
  mt=decimal.Decimal(member.pax_headers["mtime"])*decimal.Decimal(1000000000);assert mt==int(mt)==row["mtime_ns"],(name,"ns mtime")
  if row["type"]=="directory":assert member.isdir() and member.size==0;counts["directories"]+=1
  elif row["type"]=="symlink":assert member.issym() and member.linkname==row["target"];counts["symlinks"]+=1
  else:
   assert row["type"]=="file" and member.isfile() and not member.islnk() and member.size==row["size"],(name,"file type/size")
   f=tf.extractfile(member);assert f is not None;h=hashlib.sha256();total=0;capture=bytearray() if name in needed else None
   while True:
    assert time.monotonic()<deadline
    block=f.read(65536)
    if not block:break
    total+=len(block);h.update(block)
    if capture is not None:assert total<10000;capture.extend(block)
   assert total==row["size"] and h.hexdigest()==row["sha256"],(name,"content")
   if capture is not None:captured[name]={"text":capture.decode(),"sha256":h.hexdigest(),"bytes":total}
   counts["files"]+=1;filebytes+=total
assert seen==set(expected) and counts=={"files":1308,"directories":262,"symlinks":2} and filebytes==68788733
assert archive.lstat()==astat
receipt=json.loads(checked(raw/"native-receipt.json",1191288,"b751e092e448996fe8a0e9c276a54f80c502c726c9d17e899c18c26b9b0bafa5"))
assert receipt["resolveExit"]==0 and receipt["tests_run"]==0 and not receipt["nativeDispatched"] and not receipt["nativeAcceptance"] and receipt["exit"]==1
assert receipt["custodyComplete"] and receipt["allActualChildrenClosed"] and receipt["sourceStable"] and receipt["priorFailureStable"] and not receipt["closure_pending"]
assert receipt["sourceBefore"]==receipt["sourceAfter"] and receipt["sourceInputCount"]==15 and type(receipt["fixtureMethods"]) is int and receipt["fixtureMethods"]==13
assert len(receipt["actualChildClosure"])==9 and all(x["closureVerified"] and x["parentReaped"] and x["pidAbsent"] and x["groupAbsent"] and x["signalAuthorityRetired"] for x in receipt["actualChildClosure"])
assert receipt["completeCustody"]["sha256"]==ah and receipt["completeCustody"]["manifestSHA256"]==hashlib.sha256(mb).hexdigest()
diag=json.loads(checked(b/"actual-diagnosis-r1.json",12846,"8eb00e82333106fed1af719fd60dd0766e48685e4d716e8ae894e1d44f9d66bc"))
for row in diag["files"]:checked(pathlib.Path(row["localPath"]),row["bytes"],row["sha256"])
for name,sha,size in [("native-lease.json","7390a50fce285a583d27cbff75e7e2370ca9c87eccba1578f767ccc5239ccf9d",6925),("supervisor-lease.json","cc2aad0ad491367466daf0ac54905e106d4d6580d2a9f3682227a3ab9d347f60",1306)]:
 lease=json.loads(checked(raw/name,size,sha));assert lease["state"]=="finished" and lease["closure_state"]=="verified" and not lease["closure_pending"]
ro=checked(b/"independent-closure/stdout.json",3868030,"90e9ffaa45325567a9787927cd97ed3965d49c5cd5d4b8067c379414882bcf74");parts=[json.loads(x) for x in ro.splitlines() if x.strip()];assert len(parts)==2
assert parts[0]["allOriginalProcessesClosed"] and not parts[0]["nativeQualified"] and parts[0]["nativeResult"]["tests_run"]==0
assert parts[1]["oldRaw67feUnchanged"] and parts[1]["noMacWrites"] and parts[1]["nativeInvocations"]==0 and parts[1]["resolveExit"]==0 and parts[1]["tests_run"]==0
assert len(parts[1]["locks"])==3 and all(x["free"] for x in parts[1]["locks"])
transfer=json.loads(checked(b/"archive-transfer-source/independent-closure/transport.json",1798,"e9a01a3de508b82f6bfe44ed906f66d266b25b5550aa6c428b731758996fe753"))
assert transfer["exit"]==0 and transfer["pidAbsent"] and transfer["groupAbsent"] and transfer["parentReaped"] and transfer["streamContentExact"] and transfer["stdoutSHA256"]==ah
remote=json.loads(checked(b/"archive-transfer-source/independent-closure/stderr.txt",1666,"39b9d1532995ce4c94751cbc5d8e8e7e86f112ad28b9690534197d517e002a9e"))
assert remote["originalStableBeforeAfter"] and remote["oldRaw67feUnchanged"] and remote["nativeInvocations"]==0 and remote["locksFree"]==3
assert len(remote["processes"])==12 and all(x["pidAbsent"] and x["groupAbsent"] for x in remote["processes"])
outerPath=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-native-execution/baseline-r3-20261207-0810/receipt.json")
outer=json.loads(checked(outerPath,48707,"e0b06804c45edb3cf29aab285193215069a5c74e30501ec95334e50e50a06d48"))
assert outer["allLocalProcessesClosed"] and outer["allRemoteProcessesClosed"] and outer["nativeResult"]["tests_run"]==0 and outer["nativeResult"]["nativeAcceptance"] is False
absences=[]
for pid in [1891333,1891367,1894125,1896500]:
 row={"pid":pid}
 for label,fn in [("pidAbsent",os.kill),("groupAbsent",os.killpg)]:
  try:fn(pid,0);row[label]=False
  except ProcessLookupError:row[label]=True
  except PermissionError:row[label]=False
 assert row["pidAbsent"] and row["groupAbsent"]
 absences.append(row)
result={"schema":"pinkha.root-o6-complete-failure-custody-verification/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"status":"FULL_ARCHIVE_AND_ACTUAL_ZERO_TEST_FAILURE_CUSTODY_VERIFIED","rootAgent":"agent-47d24eb4e77347f6a89ad79ed46edd17","conversation":"conv-255b921ab603498188a57fe1ea49dfdb","archive":{"path":str(archive),"bytes":astat.st_size,"sha256":ah},"manifestSHA256":hashlib.sha256(mb).hexdigest(),"members":len(seen),"counts":counts,"fileBytes":filebytes,"fullTypeModeOwnerNanosecondMtimeAndContentEquality":True,"literalSymlinkEquality":True,"rawFilesVerified":diag["files"],"actualOutcome":{"source":receipt["source"],"resolveExit":0,"testMethodsNotRun":13,"tests_run":0,"nativeAcceptance":False,"cacheReuseSafe":False,"failure":"Original SwiftPM private checkout alternates rejected at controller line583; product tests not dispatched","nativeReceiptSHA256":"b751e092e448996fe8a0e9c276a54f80c502c726c9d17e899c18c26b9b0bafa5","outerReceiptSHA256":"e0b06804c45edb3cf29aab285193215069a5c74e30501ec95334e50e50a06d48"},"rawIndependentJSONObjectCount":2,"independentCurrentMacAbsences":12,"independentOwnLocksFree":3,"freshGCPAbsences":absences,"oldRaw67feExact":True,"capturedOriginalMetadata":captured,"originalFilesMutated":False,"macCommandsByThisVerifier":0,"archiveExtractions":0,"nativeReplay":False,"sourceStable":True,"priorFailureStable":True,"seconds":time.monotonic()-started,"kernelRSSBytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,"readerFormatNote":"Initial read-only shape inspection treated stdout JSONL as one JSON object and stopped with Extra data; no source or receipt mutation. This verifier parses its two complete objects explicitly. The first full verifier stopped after the complete stream at fixtureMethods: this actual schema is the integer13, not a method list; the retained r1 source/error made no writes or acceptance claim. R2 checks the exact integer13."}
script=b/"root-independent-archive-verification-r2.py";source=pathlib.Path(__file__).read_bytes()
assert script.read_bytes()==source
result["verifierSourceSHA256"]=hashlib.sha256(source).hexdigest()
out=b/"root-independent-archive-verification-r2.json";data=(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()
with out.open("xb") as f:f.write(data)
print(json.dumps({"path":str(out),"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest(),"sourceSHA256":result["verifierSourceSHA256"],"result":{k:v for k,v in result.items() if k not in ["capturedOriginalMetadata","rawFilesVerified"]}},ensure_ascii=False))
