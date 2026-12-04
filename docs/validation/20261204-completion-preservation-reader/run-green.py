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
manifest=json.loads((e/'green-source-manifest.json').read_text())
assert all(sha(src/p)==h for p,h in manifest['files'].items())
assert sha(src/'Modules/PinkhaAnyIntegration/Sources/PinkhaAnyIntegration/AnyHeartNativePreservationArchive.swift')=='f43f8a4408365cac74e31859e333b2181479f904c16d3d13f5aed50f1545722a'
depBefore=deps();assert all(not d['trackedStatus'] for d in depBefore.values())
resolved=src/'Modules/PinkhaAnyHost/Package.resolved';resolvedBefore=resolved.read_bytes()
(e/'green-Package.resolved').write_bytes(resolvedBefore)
env=os.environ.copy();env['DEVELOPER_DIR']='/Applications/Xcode.app/Contents/Developer';env['CLANG_MODULE_CACHE_PATH']=str(r/'clang-module-cache')
command=['xcrun','swift','test','--package-path',str(src/'Modules/PinkhaAnyHost'),'--scratch-path',str(r/'spm-build'),'--cache-path',str(r/'spm-cache'),'--force-resolved-versions','--skip-update','--jobs','1','--verbose','--filter','NativeDirectCapturePreservationTests/test.*DataSlices']
start=datetime.datetime.now(datetime.timezone.utc).isoformat();t=time.monotonic()
(e/'green-command.json').write_text(json.dumps({'stage':'fixed-decoder-data-slice-regressions','base':manifest['base'],'started':start,'command':command,'environment':{k:env[k] for k in ['DEVELOPER_DIR','CLANG_MODULE_CACHE_PATH']},'sourceManifestSHA256':sha(e/'green-source-manifest.json'),'dependencies':depBefore,'swift':subprocess.check_output(['xcrun','swift','--version'],env=env,text=True),'xcode':subprocess.check_output(['xcodebuild','-version'],env=env,text=True)},indent=2)+'\n')
def no_core(): resource.setrlimit(resource.RLIMIT_CORE,(0,0))
timeout=False
with (e/'green-test.log').open('wb') as log:
 p=subprocess.Popen(command,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,preexec_fn=no_core)
 (e/'green-process.json').write_text(json.dumps({'pid':p.pid,'pgid':p.pid,'started':start,'owned':True})+'\n')
 try: code=p.wait(timeout=360)
 except subprocess.TimeoutExpired:
  timeout=True;os.killpg(p.pid,signal.SIGTERM)
  try: code=p.wait(timeout=10)
  except subprocess.TimeoutExpired: os.killpg(p.pid,signal.SIGKILL);code=p.wait(timeout=10)
after={p:sha(src/p) for p in manifest['files']};depAfter=deps()
result={'stage':'fixed-decoder-data-slice-regressions','started':start,'finished':datetime.datetime.now(datetime.timezone.utc).isoformat(),'elapsedSeconds':time.monotonic()-t,'exitCode':code,'timedOut':timeout,'sourceFiles':len(after),'sourceStable':after==manifest['files'],'dependenciesStable':depBefore==depAfter,'resolvedStable':resolvedBefore==resolved.read_bytes(),'logSHA256':sha(e/'green-test.log'),'dependencies':depAfter}
binary=r/'spm-build/out/Products/Debug/PinkhaAnyHostTests.xctest/Contents/MacOS/PinkhaAnyHostTests'
uuid=subprocess.check_output(['dwarfdump','--uuid',str(binary)],text=True).strip()
logText=(e/'green-test.log').read_text(errors='replace')
reader=str(src/'Modules/PinkhaAnyIntegration/Sources/PinkhaAnyIntegration/AnyHeartNativePreservationArchive.swift')
compilerLines=[line for line in logText.splitlines() if 'swift-frontend' in line and '-primary-file '+reader in line]
result.update({'binarySHA256':sha(binary),'binaryUUID':uuid,'binaryChangedFromStaleConsumer':'8A3B6477-D5AB-364C-9E1B-EA905214C4A7' not in uuid,'readerCompilerCommandCount':len(compilerLines),'readerCompilerCommandSHA256':[hashlib.sha256(line.encode()).hexdigest() for line in compilerLines]})
(e/'green-result.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result));print((e/'green-test.log').read_text(errors='replace')[-6500:])
