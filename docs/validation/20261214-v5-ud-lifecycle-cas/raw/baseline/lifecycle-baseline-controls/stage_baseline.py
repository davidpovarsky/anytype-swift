import pathlib,sys,json,base64,hashlib,tarfile,fcntl,os,time
payload=json.loads(sys.stdin.readline());p=pathlib.Path("/Users/m1/builds/pinkha-noam-v5-d1ead333-ud-56df3cb9")
control=pathlib.Path("/Users/m1/builds/pinkha-noam-v5-rich12-sdk3-56df3cb9/checkout/Tools/Validation/UnifiedDocumentsRichReadOnly12V5");sys.path.insert(0,str(control));import component_process_core as core
rows=core.processes();assert not any(str(p)in x['command']and any(v in x['command']for v in ['swift','xctest','clang'])for x in rows.values())
cap=core.capacity();assert cap['pressure_level']==1 and cap['memory_available_estimate_bytes']>=4*1024**3 and cap['disk_free_bytes']>=2*1024**3
data=base64.b64decode(payload['archive']);assert hashlib.sha256(data).hexdigest()=='32279a0cd066da745299f7ac89d3d181b1cf0b4914e1dfea3c78028bad15dbf3'
archive=p/'lifecycle-baseline-source.tar.gz';assert not archive.exists();archive.write_bytes(data)
with(p/'owner.lock').open('a+')as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 prior=json.loads((p/'outbox_cas_candidate01.independent-return.json').read_text());assert prior['physical_returned']and prior['future_ram_bytes']==0 and len(prior['selected_cases'])==7
 retained=pathlib.Path(prior['bundle_retained'])
 for row in prior['binary_files']:
  q=retained/row['path']
  if 'link'in row:assert q.is_symlink()and os.readlink(q)==row['link']
  else:assert q.stat().st_size==row['bytes']and hashlib.sha256(q.read_bytes()).hexdigest()==row['sha256']
 old=p/'outbox-cas-candidate-source-manifest.json';assert hashlib.sha256(old.read_bytes()).hexdigest()=='c2206f0c0d6583b80bdc273d474758c1d2421c22df4151e16856fab480593e11'
 preimages=p/'lifecycle-prior-cas-preimages';assert not preimages.exists();preimages.mkdir()
 with tarfile.open(archive)as tar:
  body=tar.extractfile('lifecycle-baseline-source-manifest.json').read();assert hashlib.sha256(body).hexdigest()=='ff92b7d7343051456f66a166cb1fae2b1d7039664a2b967f4dcd21af86bac425'
  manifest=json.loads(body);assert manifest['source_commit']=='5109660b2831033c1bea427135b46f3ea34a1a3e'and len(manifest['files'])==867
  changes=[]
  for row in manifest['files']:
   path=p/row['path'];assert not path.is_symlink()
   if row['prior_sha256']is None:assert not path.exists(),row['path']
   else:assert path.exists()and hashlib.sha256(path.read_bytes()).hexdigest()==row['prior_sha256'],row['path']
   value=tar.extractfile(row['path']).read();assert hashlib.sha256(value).hexdigest()==row['sha256']and len(value)==row['bytes']
   if row['prior_sha256']!=row['sha256']:changes.append((path,value,row))
  for path,value,row in changes:
   if path.exists():
    before=preimages/row['path'];before.parent.mkdir(parents=True,exist_ok=True);before.write_bytes(path.read_bytes());before.chmod(path.stat().st_mode&0o777)
    assert hashlib.sha256(before.read_bytes()).hexdigest()==row['prior_sha256']
   path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(value);path.chmod(row['mode'])
  (p/'lifecycle-baseline-source-manifest.json').write_bytes(body)
 for row in manifest['files']:
  q=p/row['path'];assert hashlib.sha256(q.read_bytes()).hexdigest()==row['sha256']and q.stat().st_size==row['bytes']
 pin=p/'Modules/UnifiedDocumentsSDK/Package.resolved';assert hashlib.sha256(pin.read_bytes()).hexdigest()=='cf02ed1d51c226915474abf22c3433ddf21ea31d5082652cad967cba3708d841'
 names={'swift-asn1':'swift-asn1','swift-crypto':'swift-crypto','torahinspectorkit':'TorahInspectorKit'}
 for item in json.loads(pin.read_text())['pins']:
  q=p/'.build/checkouts'/names[item['identity']]
  assert core.query(['/usr/bin/git','-C',str(q),'rev-parse','HEAD'])==item['state']['revision']
  assert not core.query(['/usr/bin/git','-C',str(q),'status','--porcelain'])
 rec={'at':core.utc(),'source_commit':manifest['source_commit'],'control_head':manifest['control_head'],'source_files':len(manifest['files']),'source_verified':True,'changed_files':[str(x[0].relative_to(p))for x in changes],'old_cas_preimages':str(preimages),'old_cas_products_verified':True,'pins_unchanged':True,'own_native_entered':False,'stage_pid':os.getpid(),'capacity':cap}
 (p/'lifecycle-source-stage.json').write_text(json.dumps(rec,indent=2)+'\n');print(json.dumps(rec))
