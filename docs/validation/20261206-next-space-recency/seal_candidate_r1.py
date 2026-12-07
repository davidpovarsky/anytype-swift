#!/usr/bin/env python3
"""Seal the closed actual original SpaceRecency candidate and genuine defaults attachments; no native replay."""
import datetime,fcntl,gzip,hashlib,json,os,pathlib,resource,shutil,signal,socket,stat,subprocess,sys,tarfile,time
P=pathlib.Path;MIB=1024**2;GIB=1024**3
W=P("/Users/m1/builds/pinkha-next-space-recency-255b921a");E=W/"evidence";PH=E/"candidate-r1"
OUT=E/"candidate-r1-complete";ARC=E/"space-recency-candidate-r1-complete.tar.gz"
S=P("/Users/m1/.local/state/mac-storage");DOC=W/"source/docs/validation/20261206-next-space-recency"
A="agent-3f0aa566e5f5467cb3a39b8f30884658";C="conv-255b921ab603498188a57fe1ea49dfdb";R="chat-f5a7a372d31b4181a25a185af4a8ccc8"
START=time.monotonic();DEADLINE=START+240;locks=[]
def check():
 assert time.monotonic()<DEADLINE,"Finite custody deadline"
 assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<224*MIB,"Own custody RSS bound"
def sha(p):
 h=hashlib.sha256()
 with P(p).open("rb") as f:
  for b in iter(lambda:f.read(MIB),b""):check();h.update(b)
 return h.hexdigest()
def blob(b):return hashlib.sha256(b).hexdigest()
def put(p,v):
 with P(p).open("x") as f:json.dump(v,f,indent=2,sort_keys=True);f.write("\n")
def manifest(root):
 rows={}
 for p in [root]+sorted(root.rglob("*")):
  check();s=p.lstat();row={"mode":stat.S_IMODE(s.st_mode)}
  if stat.S_ISDIR(s.st_mode):row["type"]="directory"
  elif stat.S_ISLNK(s.st_mode):row.update(type="symlink",target=os.readlink(p))
  else:
   assert stat.S_ISREG(s.st_mode);row.update(type="file",bytes=s.st_size,sha256=sha(p))
  t=p.lstat();assert (s.st_ino,s.st_size,s.st_mode,s.st_mtime_ns,s.st_ctime_ns)==(t.st_ino,t.st_size,t.st_mode,t.st_mtime_ns,t.st_ctime_ns)
  rows[str(p.relative_to(root))]=row
 return rows
def absent(pid,group=False):
 try:(os.killpg if group else os.kill)(pid,0);return False
 except ProcessLookupError:return True
 except PermissionError:return False
def amount(v,keys):
 values=[v[k] for k in keys if k in v and v[k] is not None];assert all(type(x)is int and x>=0 for x in values)
 return max(values) if values else None
def alarm(sig,frame):raise TimeoutError("Finite closed-packet seal")
for sig in [signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM]:signal.signal(sig,alarm)
signal.alarm(240)
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04" and os.getuid()==501
assert not os.path.lexists(OUT) and not os.path.lexists(ARC)
for p in [W,E,PH,DOC,S/"leases"]:
 q=p.lstat();assert stat.S_ISDIR(q.st_mode) and q.st_uid==501 and p.resolve()==p
assert sha(PH/"receipt.json")=="699db39ca2d33ae1233ecea8328ff10523a657cad1f964ee29a1f8cdf4ffb389"
v=json.loads((PH/"receipt.json").read_bytes());wr=json.loads((E/"candidate-r1-launch.json").read_bytes())
assert v["tests_run"]==9 and v["actual_counts"]=={"failedTests":0,"passedTests":9,"skippedTests":0,"totalTestCount":9}
assert v["controller_exit_code"]==v["native_exit_code"]==wr["exitCode"]==0
assert all(v[k] is True for k in ["all_owned_processes_closed","custody_sealed","cache_reuse_safe","source_stable","component_stable","dependencies_stable","dependency_artifacts_stable"])
assert wr["allOriginalProcessesClosed"] is True and v["source_sha"]=="0abb333723cb644c4a2903c156803700488eb616"
assert sha(E/"candidate-r1-launch.json")=="e924aa7cc64e59518a9b4de336dbc05c3540b314df45ddd24a08f4341d4f24f6"
assert v["source_input_count"]==97 and v["dependency_input_count"]==1028
assert v["native_products"]["members"]==125 and v["xcresult_custody"]["members"]==122
for q in [v,wr]:assert q["agent_id"]==A and q["conversation_id"]==C and q["run"]==R
assert sha(E/"candidate-r1-independent-closure-r1.json")=="67eff216346ecd8c4e4052b22efaf999d6d61558cfeb1c6a8c8b3f240df3898e"
assert sha(E/"candidate-r1-attachment-export.json")=="dddeacd80c3610683fd6f5a71c46ea8f177ca8b9075a6c633f6ae9137d29dd10"
export=json.loads((E/"candidate-r1-attachment-export.json").read_bytes())
assert export["exit"]==0 and export["parentReaped"] and export["pidAbsent"] and export["groupAbsent"] and export["nativeReplay"] is False
ids={x["pid"] for x in v["owned_process_closure"]}|{wr["controllerPID"],wr["wrapperPID"],export["pid"]}
groups={x["pgid"] for x in v["owned_process_closure"]}|{wr["controllerPGID"],wr["wrapperPGID"],export["pgid"]}
closure={"pids":[{"pid":p,"absent":absent(p)} for p in sorted(ids)],"groups":[{"pgid":p,"absent":absent(p,True)} for p in sorted(groups)]}
assert all(x["absent"] for xs in closure.values() for x in xs)
lease_inputs=[
 (S/"leases/pinkha-next-space-recency-255b921a-candidate-r1.json","0da25db1dc156610a30e4c30b793999cc04b7e4f2877c83bc93938e6e8bd0a86"),
 (S/"leases/pinkha-next-space-recency-255b921a-candidate-r1-launch.json","455205ee0314a979a79abfffe586f813846be47bcb24655af41681dff92da1c6")]
for p,h in lease_inputs:
 assert sha(p)==h;z=json.loads(p.read_bytes())
 assert z["state"]=="finished" and z["closure_state"]=="verified" and z["closure_pending"] is False and z["exit_code"]==0
 assert z["agent_id"]==A and z["conversation_id"]==C and z["run"]==R
for name in v["lock_paths"]:
 p=P(name);assert p.resolve()==p and not p.is_symlink()
 f=p.open("r");fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append(f)
assert len(locks)==3
account=DOC/"canonical-phase-accounting-r2.py"
assert sha(account)=="77ffe2813a58313da5620b0a7681f3547275751c8256cd0a97235bc240a3c5d6"
ns={"__name__":"space_closed_custody_accounting","__file__":str(account)}
exec(compile(account.read_bytes(),str(account),"exec"),ns);ns["validate_proofs"](DOC/"canonical-phase-proof-inputs")
dk=["estimate_incremental_bytes","diskBudgetBytes","incremental_bytes","estimatedIncrementalBytes","estimated_incremental_bytes"]
mk=["estimate_memory_bytes","estimate_incremental_memory_bytes","memoryBudgetBytes","memory_bytes","ram_bytes","estimatedMemoryBytes","estimated_memory_bytes"]
live=[];terminal=[]
for p in sorted((S/"leases").glob("*.json")):
 raw=p.read_bytes();q=json.loads(raw);cl=ns["classify_resource_phase"](q,p,blob(raw))
 row={"path":str(p),"sha256":blob(raw),"classification":cl,"record":q}
 if cl["terminal"]:terminal.append(row);continue
 d=amount(q,dk);m=amount(q,mk)
 device=(q.get("schema")=="cherri-app109-owned-device-reservation/1" and q.get("exclusiveDeviceScope") is True and q.get("uuid")=="FA7778D8-CC73-45AA-9385-C31E2073E312" and q.get("runtime")=="com.apple.CoreSimulator.SimRuntime.iOS-27-2" and q.get("workspace")=="/Users/m1/builds/cherri-complete202-final-20261202-01/source")
 assert d is not None or device
 row.update(disk=d,memory=m,deviceOnly=device,unknownDisk=d is None,unknownMemory=m is None);live.append(row)
d=sum(x["disk"] or 0 for x in live);m=sum(x["memory"] or 0 for x in live)
peers=[(A,64*MIB,256*MIB),("agent-47d24eb4e77347f6a89ad79ed46edd17",256*MIB,256*MIB),("agent-30674a23edc04dc3b3771c6d255c64dd",576*MIB,1792*MIB),("agent-ebb7b5e133444fe2b05edab1e3730b6d",160*MIB,256*MIB)]
for agent,dd,mm in peers:
 xs=[x for x in live if x["record"].get("agent_id")==agent and x["record"].get("conversation_id")==C]
 d+=max(0,dd-sum(x["disk"] or 0 for x in xs));m+=max(0,mm-sum(x["memory"] or 0 for x in xs))
free=shutil.disk_usage("/System/Volumes/Data").free;assert free>4*GIB+512*MIB+d
probe_children=[]
def probe(argv):
 p=None;o=b"";e=b"";entry={"argv":argv};blocked={signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM}
 try:
  mask=signal.pthread_sigmask(signal.SIG_BLOCK,blocked)
  try:
   envelope="import json,os,signal,sys;signal.pthread_sigmask(signal.SIG_SETMASK,set(json.loads(sys.argv[1])));a=json.loads(sys.argv[2]);os.execvpe(a[0],a,os.environ)"
   p=subprocess.Popen([sys.executable,"-c",envelope,json.dumps([int(x) for x in mask]),json.dumps(argv)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
   entry.update(pid=p.pid,pgid=p.pid);probe_children.append((p,entry))
  finally:signal.pthread_sigmask(signal.SIG_SETMASK,mask)
  o,e=p.communicate(timeout=min(5,DEADLINE-time.monotonic()))
 finally:
  if p is not None and p.returncode is None:
   try:os.killpg(p.pid,signal.SIGTERM)
   except ProcessLookupError:pass
   try:o,e=p.communicate(timeout=3)
   except subprocess.TimeoutExpired:
    if p.returncode is None:
     try:os.killpg(p.pid,signal.SIGKILL)
     except ProcessLookupError:pass
    o,e=p.communicate(timeout=3)
  if p is not None:entry.update(exit=p.returncode,parentReaped=p.returncode is not None,pidAbsent=absent(p.pid),groupAbsent=absent(p.pid,True),futureSignalAuthority=False,stdout=o.decode("utf-8","replace"),stderr=e.decode("utf-8","replace"))
 assert entry.get("exit")==0 and entry.get("parentReaped") and entry.get("pidAbsent") and entry.get("groupAbsent")
 return o.decode()
import re,uuid
pressure=probe(["/usr/bin/memory_pressure","-Q"])
pct=float(re.search(r"System-wide memory free percentage:\s*([0-9.]+)%",pressure).group(1))
physical=int(probe(["/usr/sbin/sysctl","-n","hw.memsize"]))
available=int(physical*pct/100);assert available>2*GIB+256*MIB+m
before=manifest(PH);assert len(before)==1902 and sum(x.get("bytes",0) for x in before.values())==162244122
OUT.mkdir(mode=0o700);meta=OUT/"metadata";meta.mkdir()
put(meta/"admission-and-closure.json",{"at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"live":live,"terminal":terminal,"peerForecasts":[{"agent":a,"disk":dd,"memory":mm} for a,dd,mm in peers],"freeDisk":free,"requiredDisk":4*GIB+512*MIB+d,"availableMemory":available,"requiredMemory":2*GIB+256*MIB+m,"closure":closure,"probeChildren":[x for _,x in probe_children],"allThreeOwnedLocksHeld":True,"processCountGate":False,"ownershipReleased":False})
put(meta/"phase-manifest.json",before)
inputs=[
 (E/"candidate-r1-launch.json","candidate-r1-launch.json"),(E/"candidate-r1-launch.stdout","candidate-r1-launch.stdout"),(E/"candidate-r1-launch.stderr","candidate-r1-launch.stderr"),
 (E/"candidate-r1-independent-closure-r1.json","candidate-r1-independent-closure-r1.json"),
 (E/"candidate-r1-attachment-export.json","candidate-r1-attachment-export.json"),(E/"candidate-r1-attachment-export.stdout","candidate-r1-attachment-export.stdout"),(E/"candidate-r1-attachment-export.stderr","candidate-r1-attachment-export.stderr"),
 (E/"source-merge-r1/receipt.json","source-merge-r1-receipt.json"),(E/"source-merge-r1/wrapper-receipt.json","source-merge-r1-wrapper.json"),
 (E/"source-freeze-r1/receipt.json","source-freeze-r1-receipt.json"),(E/"source-freeze-r1/wrapper-receipt.json","source-freeze-r1-wrapper.json"),
 (W/"native-cache-owner.json","native-cache-owner.json"),
 *[(p,p.name) for p,_ in lease_inputs],
 (S/"leases/pinkha-next-space-recency-255b921a-source-merge-r1.json","source-merge-r1-lease.json"),
 (S/"leases/pinkha-next-space-recency-255b921a-source-freeze-r1.json","source-freeze-r1-lease.json")]
inputs += [
 (E/"candidate-source-merge-r1/receipt.json","candidate-source-merge-r1-failed-receipt.json"),
 (E/"candidate-source-merge-r1/wrapper-receipt.json","candidate-source-merge-r1-failed-wrapper.json"),
 (E/"candidate-source-merge-r1/independent-no-dispatch-closure-r1.json","candidate-source-merge-r1-independent-closure.json"),
 (E/"candidate-source-merge-r2/receipt.json","candidate-source-merge-r2-receipt.json"),
 (E/"candidate-source-merge-r2/wrapper-receipt.json","candidate-source-merge-r2-wrapper.json"),
 (S/"leases/pinkha-next-space-recency-255b921a-candidate-source-merge-r2.json","candidate-source-merge-r2-lease.json"),
 (E/"baseline-r1-warm-cache-footprints.json","baseline-r1-warm-cache-footprints.json"),
 (E/"baseline-r1-complete/receipt.json","baseline-r1-complete-seal.json"),
 (E/"baseline-r1-independent-closure-r1.json","baseline-r1-independent-closure-r1.json")]
for src,name in inputs:
 assert src.is_file() and not src.is_symlink();shutil.copy2(src,meta/name);assert sha(src)==sha(meta/name)
for name,text in SUPPLEMENTAL.items():
 assert "/" not in name;data=text.encode()
 with (meta/name).open("xb") as f:f.write(data)
original_attachments=E/"candidate-r1-native-attachments";attachments=meta/"native-attachments"
attachment_before=manifest(original_attachments);shutil.copytree(original_attachments,attachments)
assert manifest(attachments)==attachment_before==manifest(original_attachments)
items=json.loads((attachments/"manifest.json").read_bytes())
assert len(items)==9 and {x["testIdentifier"] for x in items}==set(v["expected_case_names"])
exported=[(x["testIdentifier"],a) for x in items for a in x["attachments"]]
assert len(exported)==34 and len({a["exportedFileName"] for _,a in exported})==34
assert {a["exportedFileName"] for _,a in exported}|{"manifest.json"}=={p.name for p in attachments.iterdir()}
owners={};issue_descriptions=[];encoded_count=0;witness_count=0
for test,a in exported:
 p=attachments/a["exportedFileName"];b=p.read_bytes();human=a["suggestedHumanReadableName"]
 assert p.is_file() and not p.is_symlink()
 if human=="Complete Issue Description.txt":
  assert a["isAssociatedWithFailure"] is True;issue_descriptions.append({"test":test,"file":p.name,"sha256":blob(b),"bytes":len(b)});continue
 match=re.fullmatch(r"original-defaults-([0-9A-F-]{36})-(before|after)(-witness)?_[0-9]+_[0-9A-F-]{36}\.(txt|json)",human)
 assert match,human
 owner,phase,witness,ext=match.groups();assert str(uuid.UUID(owner)).upper()==owner
 record=owners.setdefault(owner,{"test":test,"before":{},"after":{}});assert record["test"]==test
 target=record[phase]
 row={"file":p.name,"bytes":len(b),"sha256":blob(b),"originalAttachment":a}
 if witness:
  assert ext=="txt" and "witness" not in target
  fields=dict(line.split("=",1) for line in b.decode("utf-8").splitlines())
  assert set(fields)=={"key","owner","phase","workersDrained","completedWorkers","originalEncodedValuePresent"}
  assert fields["owner"]==owner and fields["key"]=="PinkhaTests.SpaceRecency."+owner and fields["phase"]==phase and fields["workersDrained"]=="true"
  assert fields["originalEncodedValuePresent"] in ["true","false"] and int(fields["completedWorkers"])>=0
  row["fields"]=fields;target["witness"]=row;witness_count+=1
 else:
  assert ext=="json" and "encoded" not in target
  def pairs(xs):
   assert len(xs)==len({k for k,_ in xs});return dict(xs)
  value=json.loads(b,object_pairs_hook=pairs);assert isinstance(value,dict) and all(isinstance(k,str) and type(x) in [int,float] for k,x in value.items())
  row["decodedEntries"]=len(value);row["decoded"]=value;target["encoded"]=row;encoded_count+=1
assert len(owners)==10 and witness_count==20 and encoded_count==14 and len(issue_descriptions)==0
for owner,record in owners.items():
 for phase in ["before","after"]:
  assert "witness" in record[phase]
  assert ("encoded" in record[phase])==(record[phase]["witness"]["fields"]["originalEncodedValuePresent"]=="true")
 assert int(record["before"]["witness"]["fields"]["completedWorkers"])==0
 test=record["test"];workers=32 if "testConcurrentDistinctSpace" in test else 17 if "testConcurrentReaders" in test else 16 if ("testConcurrentRepeated" in test or "testNewOriginalStorage" in test) else 0
 assert int(record["after"]["witness"]["fields"]["completedWorkers"])==workers
by_test={}
for owner,record in owners.items():by_test.setdefault(record["test"],[]).append(owner)
assert set(by_test)==set(v["expected_case_names"])
assert all(len(xs)==(2 if "testSeparateOriginalStorageKeysRemainIsolated" in test else 1) for test,xs in by_test.items())
preservedCounts={}
expectedCounts={"testConcurrentDistinctSpaceWritesPreserveEveryOriginalStorageEntry()":513,"testConcurrentReadersObserveWholeOriginalDictionarySnapshots()":257,"testConcurrentRepeatedAndDistinctWritesPreserveSeedAndNewSpaces()":258,"testNewOriginalStorageReadsCompletePersistedConcurrentState()":256}
for record in owners.values():
 name=record["test"].split("/")[-1]
 if name in expectedCounts:
  actual=record["after"]["encoded"]["decodedEntries"];assert actual==expectedCounts[name]
  preservedCounts[name]={"actual":actual,"expected":expectedCounts[name]}
assert len(preservedCounts)==4
put(meta/"preserved-concurrent-entry-counts.json",preservedCounts)
put(meta/"actual-defaults-witnesses.json",{"owners":owners,"byTest":by_test,"witnessCount":witness_count,"encodedCount":encoded_count,"nativeIssueDescriptions":issue_descriptions,"allActualWorkersDrained":True,"unrelatedDefaultsRead":False,"fixtureSourceUnchanged":True})
rows={**{("phase" if k=="." else "phase/"+k):x for k,x in before.items()},**{("metadata" if k=="." else "metadata/"+k):x for k,x in manifest(meta).items()}}
metadataBytes=sum(x.get("bytes",0) for k,x in rows.items() if k.startswith("metadata/"));assert metadataBytes<64*MIB
with ARC.open("xb") as af,gzip.GzipFile(fileobj=af,mode="wb",mtime=0) as gz,tarfile.open(fileobj=gz,mode="w|",format=tarfile.PAX_FORMAT) as tf:
 for label,root in [("phase",PH),("metadata",meta)]:
  for p in [root]+sorted(root.rglob("*")):
   check();name=label if p==root else label+"/"+p.relative_to(root).as_posix()
   ti=tf.gettarinfo(str(p),arcname=name)
   if ti.islnk():ti.type=tarfile.REGTYPE;ti.linkname="";ti.size=p.stat().st_size
   if ti.isfile():
    with p.open("rb") as f:tf.addfile(ti,f)
   else:tf.addfile(ti)
   assert af.tell()+metadataBytes<512*MIB
seen=set()
with tarfile.open(ARC,"r:gz") as tf:
 for ti in tf:
  check();name=ti.name;assert name not in seen;seen.add(name);x=rows[name];assert ti.mode==x["mode"]
  if ti.isfile():
   assert x["type"]=="file" and ti.size==x["bytes"];h=hashlib.sha256();f=tf.extractfile(ti)
   for b in iter(lambda:f.read(MIB),b""):check();h.update(b)
   assert h.hexdigest()==x["sha256"]
  elif ti.issym():assert x["type"]=="symlink" and ti.linkname==x["target"]
  else:assert ti.isdir() and x["type"]=="directory"
assert seen==set(rows) and manifest(PH)==before and manifest(original_attachments)==attachment_before
archive={"path":str(ARC),"bytes":ARC.stat().st_size,"sha256":sha(ARC),"members":len(rows),"phaseMembers":len(before)}
put(OUT/"archive-manifest.json",rows)
receipt={"status":"FULL_ACTUAL_CANDIDATE_PACKET_AND_ORIGINAL_DEFAULTS_WITNESSES_SEALED_READ_BACK","source":v["source_sha"],"testsRun":9,"actualCounts":v["actual_counts"],"nativeExit":0,"archive":archive,"manifestSHA256":sha(OUT/"archive-manifest.json"),"sourceInputs":97,"originalLocalModuleInputs":68,"dependencyInputs":1028,"products":v["native_products"],"xcresult":v["xcresult_custody"],"actualOwnedClosure":closure,"attachmentReader":export,"probeChildren":[x for _,x in probe_children],"actualFixtureInstances":len(owners),"nativeTextWitnesses":witness_count,"nativeEncodedDefaults":encoded_count,"nativeIssueDescriptions":len(issue_descriptions),"sourceUnchanged":True,"noCacheMutation":True,"noNativeReplay":True,"finished":datetime.datetime.now(datetime.timezone.utc).isoformat(),"ownKernelMaxRSSBytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"childKernelMaxRSSBytes":resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,"RSSMetric":"individual kernel high-water observations, not sampled simultaneous physical peak"}
put(OUT/"receipt.json",receipt)
for f in reversed(locks):fcntl.flock(f.fileno(),fcntl.LOCK_UN);f.close()
signal.alarm(0)
print(json.dumps({"receipt":str(OUT/"receipt.json"),"receiptSHA256":sha(OUT/"receipt.json"),**receipt}),flush=True)
