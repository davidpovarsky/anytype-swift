import pathlib,sys,json,hashlib,os,fcntl,tarfile
p=pathlib.Path("/Users/m1/builds/pinkha-noam-v5-d1ead333-ud-56df3cb9")
control=pathlib.Path("/Users/m1/builds/pinkha-noam-v5-rich12-sdk3-56df3cb9/checkout/Tools/Validation/UnifiedDocumentsRichReadOnly12V5")
sys.path.insert(0,str(control));import component_process_core as core
with (p/"owner.lock").open("a+") as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 c=json.loads((p/"outbox_cas_candidate01.independent-return.json").read_text())
 b=json.loads((p/"outbox_cas_baseline.independent-return.json").read_text())
 rows=core.processes()
 assert c["physical_returned"] and c["observer_pid"] not in rows and c["future_ram_bytes"]==0
 assert not any(str(p) in x["command"] and any(w in x["command"]for w in["swift","clang","xctest"]) for x in rows.values())
 m=json.loads((p/"outbox-cas-candidate-source-manifest.json").read_text())
 selected=[p/f["path"]for f in m["files"]]
 for f in m["files"]:assert hashlib.sha256((p/f["path"]).read_bytes()).hexdigest()==f["sha256"],f["path"]
 selected+=list(p.glob("outbox_cas_*"))+list(p.glob("outbox-cas-*.json"))
 for folder in ["outbox-cas-baseline-products","outbox-cas-candidate-products"]:selected+=list((p/folder).rglob("*"))
 selected=sorted({q for q in selected if q.is_file()or q.is_symlink()})
 entries=[]
 for q in selected:
  if q.is_symlink():entries.append({"path":str(q.relative_to(p)),"link":os.readlink(q)})
  else:entries.append({"path":str(q.relative_to(p)),"bytes":q.stat().st_size,"sha256":hashlib.sha256(q.read_bytes()).hexdigest()})
 rec={"at":core.utc(),"observer_pid":os.getpid(),"original_source":m["source_commit"],"product_overlay":m["product_overlay"],"test_overlay":m["test_overlay"],"baseline":"1 PASS / 1 expected FAIL with9assertions","candidate":"7 PASS /0 FAIL /0 SKIP","baseline_return_sha256":hashlib.sha256((p/"outbox_cas_baseline.independent-return.json").read_bytes()).hexdigest(),"candidate_return_sha256":hashlib.sha256((p/"outbox_cas_candidate01.independent-return.json").read_bytes()).hexdigest(),"members":entries}
 mp=p/"outbox-cas-archive-manifest.json";assert not mp.exists();mp.write_text(json.dumps(rec,indent=2))
 archive=p/"outbox-cas-native-evidence.tar.gz";assert not archive.exists()
 with tarfile.open(archive,"w:gz")as tar:
  for q in selected:tar.add(q,arcname=str(q.relative_to(p)),recursive=False)
  tar.add(mp,arcname=mp.name,recursive=False)
 for q,item in zip(selected,entries):
  assert q.is_symlink()or hashlib.sha256(q.read_bytes()).hexdigest()==item["sha256"]
 print(json.dumps({"at":core.utc(),"path":str(archive),"bytes":archive.stat().st_size,"sha256":hashlib.sha256(archive.read_bytes()).hexdigest(),"member_count":len(entries)+1,"uncompressed_bytes":sum(x.get("bytes",0)for x in entries),"manifest_sha256":hashlib.sha256(mp.read_bytes()).hexdigest(),"all_originals_unchanged":True,"source_count":863,"packing_pid":os.getpid(),"candidate_observer_absent":True}))
