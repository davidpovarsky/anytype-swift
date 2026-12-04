from pathlib import Path
import subprocess,os,json,hashlib,datetime,time,signal,resource
r=Path('/Users/m1/builds/pinkha-completion-engine-f3d749a0');e=r/'preservation-evidence';src=r/'source'
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def deps():
 out={}
 for p in sorted((r/'spm-build/checkouts').iterdir()):
  if not p.is_dir(): continue
  head=subprocess.check_output(['git','-C',str(p),'rev-parse','HEAD'],text=True).strip()
  status=subprocess.check_output(['git','-C',str(p),'status','--porcelain=v1','--untracked-files=no'],text=True)
  out[p.name]={'head':head,'tree':subprocess.check_output(['git','-C',str(p),'rev-parse','HEAD^{tree}'],text=True).strip(),'trackedStatus':status}
 return out
manifest=json.loads((e/'red-source-manifest.json').read_text())
assert all(sha(src/p)==h for p,h in manifest['files'].items())
assert sha(src/'Modules/PinkhaAnyIntegration/Sources/PinkhaAnyIntegration/AnyHeartNativePreservationArchive.swift')=='7ae154b210a0aad7f7f9c06a5cfc9b69adcaeb02f4b87f7952e4bf5a19f062b9'
depBefore=deps();assert all(not d['trackedStatus'] for d in depBefore.values())
resolved=src/'Modules/PinkhaAnyHost/Package.resolved';resolvedBefore=resolved.read_bytes()
(e/'red-Package.resolved').write_bytes(resolvedBefore)
env=os.environ.copy();env['DEVELOPER_DIR']='/Applications/Xcode.app/Contents/Developer';env['CLANG_MODULE_CACHE_PATH']=str(r/'clang-module-cache')
command=['xcrun','swift','test','--package-path',str(src/'Modules/PinkhaAnyHost'),'--scratch-path',str(r/'spm-build'),'--cache-path',str(r/'spm-cache'),'--force-resolved-versions','--skip-update','--jobs','1','--filter','NativeDirectCapturePreservationTests/testDirectArchiveRestoresValidDataSlicesWithoutChangingBytes']
start=datetime.datetime.now(datetime.timezone.utc).isoformat();t=time.monotonic()
(e/'red-command.json').write_text(json.dumps({'stage':'original-decoder-valid-data-slice','base':manifest['base'],'started':start,'command':command,'environment':{k:env[k] for k in ['DEVELOPER_DIR','CLANG_MODULE_CACHE_PATH']},'sourceManifestSHA256':sha(e/'red-source-manifest.json'),'dependencies':depBefore,'swift':subprocess.check_output(['xcrun','swift','--version'],env=env,text=True),'xcode':subprocess.check_output(['xcodebuild','-version'],env=env,text=True)},indent=2)+'\n')
def no_core(): resource.setrlimit(resource.RLIMIT_CORE,(0,0))
timeout=False
with (e/'red-test.log').open('wb') as log:
 p=subprocess.Popen(command,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,preexec_fn=no_core)
 (e/'red-process.json').write_text(json.dumps({'pid':p.pid,'pgid':p.pid,'started':start,'owned':True})+'\n')
 try: code=p.wait(timeout=360)
 except subprocess.TimeoutExpired:
  timeout=True;os.killpg(p.pid,signal.SIGTERM)
  try: code=p.wait(timeout=10)
  except subprocess.TimeoutExpired: os.killpg(p.pid,signal.SIGKILL);code=p.wait(timeout=10)
after={p:sha(src/p) for p in manifest['files']};depAfter=deps()
result={'stage':'original-decoder-valid-data-slice','started':start,'finished':datetime.datetime.now(datetime.timezone.utc).isoformat(),'elapsedSeconds':time.monotonic()-t,'exitCode':code,'timedOut':timeout,'sourceFiles':len(after),'sourceStable':after==manifest['files'],'dependenciesStable':depBefore==depAfter,'resolvedStable':resolvedBefore==resolved.read_bytes(),'logSHA256':sha(e/'red-test.log'),'dependencies':depAfter}
(e/'red-result.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result));print((e/'red-test.log').read_text(errors='replace')[-6500:])
