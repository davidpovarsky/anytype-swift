import pathlib,subprocess,json,hashlib,datetime,os,signal,time,resource
p=pathlib.Path('/Users/m1/builds/pinkha-completion-engine-f3d749a0')
e=p/'publisher-evidence'
cache=p/'spm-cache-stream'
(cache/'repositories').mkdir(parents=True,exist_ok=True)
shared=pathlib.Path('/Users/m1/Library/Caches/org.swift.swiftpm/repositories')
seed=[]
for name,url in [('swift-async-algorithms-c3a8d752','https://github.com/apple/swift-async-algorithms'),('swift-collections-9a58d5cf','https://github.com/apple/swift-collections.git')]:
 dest=cache/'repositories'/name
 if not dest.exists():
  r=subprocess.run(['git','clone','--mirror','--no-hardlinks',str(shared/name),str(dest)],capture_output=True,text=True,timeout=45)
  if r.returncode: raise RuntimeError(r.stderr)
  subprocess.run(['git','--git-dir='+str(dest),'remote','set-url','origin',url],check=True)
 seed.append({'name':name,'url':url})
(e/'cache-seed.json').write_text(json.dumps(seed,indent=2)+'\n')
manifest=json.loads((e/'fixed-source-manifest.json').read_text())
mismatch=[k for k,v in manifest['files'].items() if hashlib.sha256((p/'source'/k).read_bytes()).hexdigest()!=v]
assert not mismatch,mismatch
env=os.environ.copy()
env['DEVELOPER_DIR']='/Applications/Xcode.app/Contents/Developer'
env['CLANG_MODULE_CACHE_PATH']=str(p/'clang-module-cache-stream')
assert 'SWIFTCI_USE_LOCAL_DEPS' not in env
env['TSAN_OPTIONS']='halt_on_error=1:exitcode=66'
cmd=['/usr/bin/xcrun','swift','test','--package-path',str(p/'source/Modules/AsyncTools'),'--scratch-path',str(p/'spm-build-stream-tsan'),'--cache-path',str(cache),'--skip-update','--triple','arm64-apple-macosx27.0','--jobs','2','--sanitize','thread','--filter','AsyncSequencePublisherTests']
start=datetime.datetime.now(datetime.timezone.utc).isoformat()
log=e/'fixed-publisher-tsan.log'
receipt={'phase':'fixed-publisher-tsan','started_at':start,'command':cmd,'source_manifest':'fixed-source-manifest.json','source_manifest_sha256':hashlib.sha256((e/'fixed-source-manifest.json').read_bytes()).hexdigest(),'env':{k:env[k] for k in ['DEVELOPER_DIR','CLANG_MODULE_CACHE_PATH','TSAN_OPTIONS']},'timeout_seconds':360}
receipt['swift']=subprocess.check_output(['/usr/bin/xcrun','swift','--version'],text=True,env=env).strip()
receipt['xcode']=subprocess.check_output(['/usr/bin/xcodebuild','-version'],text=True,env=env).strip()
receipt['os']=subprocess.check_output(['/usr/bin/sw_vers'],text=True).strip()
def no_core(): resource.setrlimit(resource.RLIMIT_CORE,(0,0))
with log.open('w') as out:
 proc=subprocess.Popen(cmd,stdout=out,stderr=subprocess.STDOUT,env=env,start_new_session=True,preexec_fn=no_core)
 receipt['pid']=proc.pid
 try:
  receipt['exit_code']=proc.wait(timeout=360);receipt['timed_out']=False
 except subprocess.TimeoutExpired:
  receipt['timed_out']=True
  os.killpg(proc.pid,signal.SIGTERM)
  try: proc.wait(timeout=5)
  except subprocess.TimeoutExpired: os.killpg(proc.pid,signal.SIGKILL);proc.wait()
  receipt['exit_code']=proc.returncode
receipt['finished_at']=datetime.datetime.now(datetime.timezone.utc).isoformat()
receipt['log_sha256']=hashlib.sha256(log.read_bytes()).hexdigest()
receipt['source_mismatches_after']=[k for k,v in manifest['files'].items() if hashlib.sha256((p/'source'/k).read_bytes()).hexdigest()!=v]
resolved=p/'source/Modules/AsyncTools/Package.resolved'
if resolved.exists():
 (e/'fixed-Package.resolved').write_bytes(resolved.read_bytes())
 receipt['resolved_sha256']=hashlib.sha256(resolved.read_bytes()).hexdigest()
deps=json.loads((e/'dependency-manifest.json').read_text())
receipt['dependency_file_count']=sum(len(d['files']) for d in deps.values())
receipt['dependency_mismatches_after']=[n+'/'+k for n,d in deps.items() for k,v in d['files'].items() if hashlib.sha256((p/'spm-build-stream-tsan/checkouts'/n/k).read_bytes()).hexdigest()!=v]
receipt['resolved_unchanged']=resolved.read_bytes()==(e/'original-Package.resolved').read_bytes()
(e/'fixed-publisher-tsan-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(receipt))
print('LOG TAIL\n'+log.read_text(errors='replace')[-5000:])
