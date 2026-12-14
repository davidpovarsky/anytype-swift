import pathlib,subprocess,json,hashlib,datetime,os,time,fcntl,shutil,sys,re
p=pathlib.Path("/Users/m1/builds/pinkha-noam-v5-d1ead333-ud-56df3cb9")
control=pathlib.Path("/Users/m1/builds/pinkha-noam-v5-rich12-sdk3-56df3cb9/checkout/Tools/Validation/UnifiedDocumentsRichReadOnly12V5")
sys.path.insert(0,str(control));import component_process_core as core
phase="lifecycle_version_baseline01"
result=json.loads((p/(phase+".result.json")).read_text())
assert result["returncode"]==1 and result["stop_reason"] is None and result["source_after_matches"] and result["pins_unchanged"]
manifest=json.loads((p/"lifecycle-baseline-source-manifest.json").read_text())
assert len(manifest["files"])==867
log=(p/(phase+".log")).read_text()
tests=re.findall(r"Test Case '-\[(.*?)\]' (passed|failed) \(([0-9.]+) seconds\)",log)
expected={
"testDeleteRejectsCanonicalEquivalentButByteDifferentExpectedVersionWithoutDispatch":"failed",
"testDeleteExactOpaqueVersionKeepsOriginalPreconditionAndTrashesOnce":"passed",
"testRestoreRejectsCanonicalEquivalentButByteDifferentExpectedVersionWithoutDispatch":"failed",
"testRestoreExactOpaqueVersionKeepsOriginalPreconditionAndRestoresOnce":"passed"}
selected=[x for x in tests if "ManagedDocumentLifecycleVersionTests " in x[0]]
assert len(tests)==4 and len(selected)==4,tests
observed={x[0].split()[-1]:x[1]for x in selected}
assert observed==expected,observed
assert len(set(x[0]for x in selected))==4
assert result["log_sha256"]==hashlib.sha256((p/(phase+".log")).read_bytes()).hexdigest()
def tree(q):
 out=[]
 for f in sorted(q.rglob("*")):
  if f.is_symlink():out.append({"path":str(f.relative_to(q)),"link":os.readlink(f)})
  elif f.is_file():out.append({"path":str(f.relative_to(q)),"bytes":f.stat().st_size,"sha256":hashlib.sha256(f.read_bytes()).hexdigest()})
 return out
with (p/"owner.lock").open("a+") as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 observations=[]
 ids={x["pid"]:x for x in result["owned_identities"]}
 tracked={result["controller_pid"],result["pid"]}
 groups={result["pgid"]}|{x["pgid"] for x in ids.values() if x["pgid"]==result["pgid"]}
 for i in range(2):
  rows=core.processes()
  alive=[x["pid"] for pid,x in rows.items() if (pid in ids and x["birth"]==ids[pid]["birth"]) or pid in tracked or x["pgid"] in groups]
  source_jobs=[{"pid":x["pid"],"birth":x["birth"],"pgid":x["pgid"]} for x in rows.values() if str(p) in x["command"] and any(w in x["command"] for w in ["swift","clang","xctest"])]
  observations.append({"at":core.utc(),"alive_known_ids":alive,"source_jobs":source_jobs,"process_count":len(rows)})
  assert not alive and not source_jobs,observations[-1]
  if not i:time.sleep(1)
 for f in manifest["files"]:
  q=p/f["path"];assert not q.is_symlink() and hashlib.sha256(q.read_bytes()).hexdigest()==f["sha256"],f["path"]
 pin=p/"Modules/UnifiedDocumentsSDK/Package.resolved"
 assert hashlib.sha256(pin.read_bytes()).hexdigest()==result["pins_sha256"]
 names={"swift-asn1":"swift-asn1","swift-crypto":"swift-crypto","torahinspectorkit":"TorahInspectorKit"};deps=[]
 for item in json.loads(pin.read_text())["pins"]:
  q=p/".build/checkouts"/names[item["identity"]]
  revision=subprocess.check_output(["git","-C",str(q),"rev-parse","HEAD"],text=True).strip()
  status=subprocess.check_output(["git","-C",str(q),"status","--porcelain"],text=True)
  assert revision==item["state"]["revision"] and not status
  deps.append({"identity":item["identity"],"revision":revision,"clean":True})
 bundles=list((p/".build").glob("**/UnifiedDocumentsSDKTests.xctest"))
 bundles=[x for x in bundles if x.is_dir() and not x.is_symlink()]
 assert len(bundles)==1,[str(x) for x in bundles]
 source_bundle=bundles[0];dest=p/"lifecycle-baseline-products/UnifiedDocumentsSDKTests.xctest"
 if not dest.exists():shutil.copytree(source_bundle,dest,symlinks=True)
 before=tree(source_bundle);after=tree(dest);assert before==after and len(before)>0
 rec={"at":core.utc(),"phase":phase,"observer_pid":os.getpid(),"result_sha256":hashlib.sha256((p/(phase+".result.json")).read_bytes()).hexdigest(),"log_sha256":hashlib.sha256((p/(phase+".log")).read_bytes()).hexdigest(),"observations":observations,"workspace_lock_exclusive":True,"source_files_exact":867,"dependencies":deps,"selected_cases":selected,"baseline_result":"2 PASS / 2 FAIL (expected regression); exact-byte controls passed; canonical-equivalent changed preconditions dispatched unexpectedly","original_aggregate_pass":False,"bundle_source":str(source_bundle),"bundle_retained":str(dest),"binary_files":before,"binary_tree_sha256":hashlib.sha256(json.dumps(before,sort_keys=True,separators=(",",":")).encode()).hexdigest(),"known_identity_count":len(ids),"physical_returned":True,"future_ram_bytes":0,"future_new_bytes":0,"capacity":core.capacity()}
 (p/(phase+".independent-return.json")).write_text(json.dumps(rec,indent=2))
 print(json.dumps({k:v for k,v in rec.items() if k not in ["binary_files"]}));print("ASSERTIONS "+json.dumps([x for x in log.splitlines() if ": error:" in x]))
