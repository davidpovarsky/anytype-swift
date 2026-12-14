import pathlib,subprocess,json,hashlib,datetime,os,signal,time,fcntl,shutil,re,sys
p=pathlib.Path("/Users/m1/builds/pinkha-noam-v5-d1ead333-ud-56df3cb9")
phase="lifecycle_version_baseline01"
manifest_path=p/"lifecycle-baseline-source-manifest.json"
control=pathlib.Path("/Users/m1/builds/pinkha-noam-v5-rich12-sdk3-56df3cb9/checkout/Tools/Validation/UnifiedDocumentsRichReadOnly12V5")
sys.path.insert(0,str(control));import component_process_core as core
selectors=["testDeleteRejectsCanonicalEquivalentButByteDifferentExpectedVersionWithoutDispatch", "testDeleteExactOpaqueVersionKeepsOriginalPreconditionAndTrashesOnce", "testRestoreRejectsCanonicalEquivalentButByteDifferentExpectedVersionWithoutDispatch", "testRestoreExactOpaqueVersionKeepsOriginalPreconditionAndRestoresOnce"]
cmd=["/usr/bin/swift","test","--package-path",str(p/"Modules/UnifiedDocumentsSDK"),"--scratch-path",str(p/".build"),"--cache-path",str(p/".swiftpm-cache"),"--force-resolved-versions","--skip-update","--jobs","1","--filter","|".join(selectors)]
with(p/"owner.lock").open("a+")as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 assert not(p/(phase+".entry.json")).exists()and not(p/(phase+".log")).exists()
 prior=json.loads((p/"lifecycle-source-stage.json").read_text());assert prior["source_verified"]and not prior["own_native_entered"]
 prior3=json.loads((control.parents[3]/"CALLER-INDEPENDENT-RETURN.json").read_text())
 assert prior3["future_ram_bytes"]==0 and prior3["native_sdk_cases_passed"]==3
 manifest=json.loads(manifest_path.read_text())
 assert manifest["source_commit"]=="5109660b2831033c1bea427135b46f3ea34a1a3e"
 assert manifest["test_overlay"]["sha256"]=="7737536241598642566dc49d33a8a9bf4648b6cea5135843e475f6e5de105be2"
 for f in manifest["files"]:
  q=p/f["path"];assert not q.is_symlink()and hashlib.sha256(q.read_bytes()).hexdigest()==f["sha256"],f["path"]
 product=p/"Modules/UnifiedDocumentsSDK/Sources/UnifiedDocumentsSDK/ManagedDocumentsAdapter.swift"
 assert hashlib.sha256(product.read_bytes()).hexdigest()=="d1bb77aa91e6d79522cf8a85188211fea4bca463ce0c2936a6bc18b53e6fe612"
 pin=p/"Modules/UnifiedDocumentsSDK/Package.resolved";pinhash=hashlib.sha256(pin.read_bytes()).hexdigest()
 assert pinhash=="cf02ed1d51c226915474abf22c3433ddf21ea31d5082652cad967cba3708d841"
 checkouts={"swift-asn1":"swift-asn1","swift-crypto":"swift-crypto","torahinspectorkit":"TorahInspectorKit"}
 for item in json.loads(pin.read_text())["pins"]:
  q=p/".build/checkouts"/checkouts[item["identity"]]
  assert subprocess.check_output(["git","-C",str(q),"rev-parse","HEAD"],text=True).strip()==item["state"]["revision"]
  assert not subprocess.check_output(["git","-C",str(q),"status","--porcelain"],text=True)
 rows=core.processes()
 assert not any(str(p)in x["command"]and any(w in x["command"]for w in["swift","xctest","clang"])for x in rows.values())
 peers=[{'name': 'Root Mac1 actual0/0', 'ram_bytes': 0, 'new_bytes': 0, 'basis': 'App10 onMac2 closed21:34; no rootM4native.'}, {'name': 'Gilad next original Notebook postmerge proposal', 'ram_bytes': 4294967296, 'new_bytes': 4294967296, 'basis': 'Owner candidate10 closed21:37:31; nextpostmerge4/4 includedconservatively.'}, {'name': 'Yael Sidebar postmerge proposal', 'ram_bytes': 2147483648, 'new_bytes': 2147483648, 'basis': 'Owner candidate68 physicallyclosed21:37:06; next2/2 includedconservatively.'}, {'name': 'Naama original18cd returned; archive-only', 'ram_bytes': 536870912, 'new_bytes': 1073741824, 'basis': 'Exact originalclosure54c2 and knownPIDsabsent qualified; newer Applephase counted separately if observed.'}, {'name': 'Lior next original Settings setup', 'ram_bytes': 4294967296, 'new_bytes': 8589934592, 'basis': 'OriginalSettings04closed21:15:41; next4/8 ownerproposalretained.'}, {'name': 'Roni original lifecycle observer', 'ram_bytes': 2147483648, 'new_bytes': 1073741824, 'basis': 'Native msg1466 entered42392 at21:22:11 with2/1, keptuntilcurrentreturnjoin.'}]
 live=[]
 for q in pathlib.Path("/Users/m1/.local/state/mac-storage/leases").glob("*.json"):
  try:d=json.loads(q.read_text())
  except Exception:continue
  if d.get("pid")in rows and d.get("state")not in["finished","closed","completed"]:
   live.append({k:d.get(k)for k in["pid","state","project","workspace","estimate_incremental_bytes","estimate_incremental_memory_bytes"]})
 groups={}
 for pid,row in rows.items():
  if not re.search(r"(?:^|/)(?:xcodebuild|swift-frontend|swift-driver|swift-test|clang)(?:\s|$)",row["command"]):continue
  chain=[];seen=set();current=pid
  while current in rows and current not in seen:
   seen.add(current);chain.append(rows[current]);current=rows[current]["ppid"]
  commands=" ".join(x["command"]for x in chain)
  if any(x in commands for x in ["/Users/m1/builds/notebook-gilad-v5-56df3cb9-","/Users/m1/builds/pinkha-yael-v5-56df3cb9-","/Users/m1/builds/niv-lior-quicktype-v5-e7c1ae98","/Users/m1/caches/DerivedData/niv-lior-quicktype-v5-e7c1ae98","/Users/m1/builds/cherri-roni-v5-e7c1ae98"]):continue
  named=[x for x in chain if"/Users/m1/builds/"in x["command"]]
  owner=named[-1]if named else row
  key=str(owner["pid"])+":"+owner["birth"]
  groups.setdefault(key,{"owner_pid":owner["pid"],"owner_birth":owner["birth"],"owner_command":owner["command"][:600],"members":[]})["members"].append(pid)
 for group in groups.values():
  peers.append({"name":"Observed external Apple phase controller"+str(group["owner_pid"]),"ram_bytes":6*1024**3,"new_bytes":6*1024**3,"basis":"One conservative6GiB budget for actual shared controller ancestry; no per-childPG double count","identity":group})
 capacity=core.capacity();peer_ram=sum(x["ram_bytes"]for x in peers);peer_new=sum(x["new_bytes"]for x in peers)
 preflight={"at":core.utc(),"capacity":capacity,"peers":peers,"live_leases":live,"calendar_controller":rows.get(5613),"forecast_ram_bytes":2*1024**3,"forecast_new_bytes":1024**3,"minimum_available_bytes":max(8*1024**3,int(2.5*1024**3)+peer_ram+2*1024**3),"source_files":len(manifest["files"])}
 (p/(phase+".preflight.json")).write_text(json.dumps(preflight,indent=2))
 assert capacity["pressure_level"]==1
 assert capacity["memory_available_estimate_bytes"]>=preflight["minimum_available_bytes"],("RAM fit",preflight)
 assert capacity["disk_free_bytes"]>=max(12*1024**3,4*1024**3+peer_new+1024**3)
 log=p/(phase+".log");began=core.utc();start=time.monotonic();owned={};peak=0;samples=[];stop_reason=None
 with log.open("w")as out:
  job=subprocess.Popen(cmd,stdout=out,stderr=subprocess.STDOUT,start_new_session=True)
  initial=core.processes()[job.pid];owned[job.pid]=initial
  entry={"phase":phase,"source_commit":manifest["source_commit"],"test_overlay":manifest["test_overlay"],"pid":job.pid,"pgid":os.getpgid(job.pid),"controller_pid":os.getpid(),"started":began,"command":cmd,"source_files_verified":len(manifest["files"]),"pins_sha256":pinhash,"preflight":preflight,"original_private_workspace":str(p),"finite_seconds":300,"own_rss_ceiling_bytes":2*1024**3,"original_mechanism":"Existing private SwiftPM scratch/downloads under exclusive owner.lock; original SDK package and original journal fixture"}
  (p/(phase+".entry.json")).write_text(json.dumps(entry,indent=2));print("ENTRY "+json.dumps(entry),flush=True)
  while job.poll()is None:
   current=core.processes();ids={job.pid}
   changed=True
   while changed:
    extra={pid for pid,x in current.items()if x["ppid"]in ids or x["pgid"]==job.pid};changed=not extra.issubset(ids);ids.update(extra)
   for pid in ids:
    if pid in current:owned.setdefault(pid,current[pid])
   live_owned=[x for pid,x in current.items()if pid in owned and x["birth"]==owned[pid]["birth"]]
   rss=sum(x["rss_bytes"]for x in live_owned);peak=max(peak,rss)
   samples.append({"at":core.utc(),"rss_bytes":rss,"pids":[x["pid"]for x in live_owned]})
   if rss>2*1024**3:stop_reason="owned RSS exceeded original2GiB ceiling"
   elif time.monotonic()-start>300:stop_reason="finite300s work limit"
   if stop_reason:
    if job.poll()is None and os.getpgid(job.pid)==job.pid:os.killpg(job.pid,signal.SIGTERM)
    try:job.wait(timeout=10)
    except subprocess.TimeoutExpired:
     if job.poll()is None and os.getpgid(job.pid)==job.pid:os.killpg(job.pid,signal.SIGKILL)
     job.wait(timeout=10)
    break
   time.sleep(.25)
  code=job.wait()
 result={"phase":phase,"source_commit":manifest["source_commit"],"returncode":code,"stop_reason":stop_reason,"started":began,"finished":core.utc(),"duration_seconds":round(time.monotonic()-start,3),"pid":job.pid,"pgid":job.pid,"controller_pid":os.getpid(),"peak_rss_bytes":peak,"owned_identities":list(owned.values()),"source_file_count":len(manifest["files"]),"source_after_matches":all(hashlib.sha256((p/f["path"]).read_bytes()).hexdigest()==f["sha256"]for f in manifest["files"]),"pins_unchanged":hashlib.sha256(pin.read_bytes()).hexdigest()==pinhash,"pins_sha256":pinhash,"log_sha256":hashlib.sha256(log.read_bytes()).hexdigest(),"selectors":selectors,"expected_baseline":"Both canonical-equivalent changed-version methods must expose original behavior; two exact-byte controls. Actual selected-case parser and independent closure determine the result."}
 (p/(phase+".samples.json")).write_text(json.dumps(samples,indent=2))
 (p/(phase+".result.json")).write_text(json.dumps(result,indent=2));print("RESULT "+json.dumps(result),flush=True)
sys.exit(code)
