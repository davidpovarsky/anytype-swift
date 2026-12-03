import pathlib,subprocess,json,hashlib,os,time,datetime,shutil
w=pathlib.Path('/mnt/development/projects/pro02-source-structural-peer-20261201')
e=pathlib.Path('/mnt/development/projects/evidence/pro02-source-structural-peer-20261201/peer-r3')
pin='701d5174a5774acb68abb0b6fef09d3f3de5de33'
def git(*args):return subprocess.check_output(['git','-C',str(w),*args],text=True).strip()
assert git('rev-parse','HEAD')==pin and git('status','--porcelain')==''
assert not e.exists(),'existing gate evidence means inspect before any dispatch retry'
go='/home/ubuntu/go/pkg/mod/golang.org/toolchain@v0.0.1-go1.27.4.linux-amd64/bin/go'
cmd=[go,'test','-tags','mobile','-p','2','-count=1','-timeout','7m','-run','^TestUnifiedManagedSourceStructuralOfflinePeers$','-v','./internal/server']
paths=['any/internal/server/unified_managed_source_structural_peer_test.go','any/internal/server/unified_managed_peer_test.go','any/internal/server/unified_managed_source_peer_test.go','any/internal/server/handlers_managed_source_structural_http_test.go','go.work','go.work.sum','any/go.mod','any/go.sum','sync/go.mod','heart/go.mod','any/.runtime-artifacts/sdk-source/go.mod']
files={}
for p in paths:
 b=(w/p).read_bytes();files[p]={'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
assert files[paths[0]]['sha256']=='baae3b8516fbd130c6759d4a56339174bd2d8c99c75ecf18ef050a7f131d4c6e'
env=os.environ.copy()
env.update({'GOTOOLCHAIN':'local','GOPATH':'/home/ubuntu/go','GOMODCACHE':'/home/ubuntu/go/pkg/mod','GOCACHE':'/home/ubuntu/.cache/go-build','GOMAXPROCS':'2'})
activeWorkspace=subprocess.check_output([go,'env','GOWORK'],cwd=w/'any',env=env,text=True).strip()
assert activeWorkspace==str(w/'go.work')
e.mkdir(parents=True)
start=time.monotonic();at=datetime.datetime.now(datetime.timezone.utc).isoformat()
input={'schema':'pro02-source-structural-peer-gate-v1','sourceCommit':pin,'sourceTree':git('rev-parse','HEAD^{tree}'),'productionBase':'088f1f67c064cd0218b6490150ad098628f802ce','sourceDelta':git('diff','088f1f67c064cd0218b6490150ad098628f802ce','HEAD','--name-only').splitlines(),'command':cmd,'cwd':str(w/'any'),'activeOriginalGoWorkspace':activeWorkspace,'environment':{k:env[k] for k in ['GOTOOLCHAIN','GOPATH','GOMODCACHE','GOCACHE','GOMAXPROCS']},'files':files,'startedAtUTC':at,'soleSelector':'TestUnifiedManagedSourceStructuralOfflinePeers','reusedFixtureMethodsNotSelected':True,'productionCodeChanged':False,'runtimeQualified':False,'keyboardActivated':False,'structuralPeerMergeAccepted':False,'freeBytesBefore':shutil.disk_usage(w).free,'priorControllerFailure':{'path':str(e.parent/'peer-r1/result.json'),'testExecuted':False,'sha256':hashlib.sha256((e.parent/'peer-r1/result.json').read_bytes()).hexdigest()},'runnerSHA256':hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest()}
input['priorWorkspaceFailure']={'path':str(e.parent/'peer-r2/result.json'),'testExecuted':False,'sha256':hashlib.sha256((e.parent/'peer-r2/result.json').read_bytes()).hexdigest(),'correctionSHA256':hashlib.sha256((e.parent/'peer-r2/workspace-correction.json').read_bytes()).hexdigest()}
raw=(json.dumps(input,indent=2,sort_keys=True)+'\n').encode();(e/'input.json').write_bytes(raw)
(e/'running.json').write_text(json.dumps({'pid':os.getpid(),'sourceCommit':pin,'startedAtUTC':at}))
code=None;error=None
try:
 with (e/'go-test.log').open('wb') as log:
  proc=subprocess.run(cmd,cwd=w/'any',env=env,stdout=log,stderr=subprocess.STDOUT,timeout=600)
  code=proc.returncode
except Exception as ex:
 error=type(ex).__name__+': '+str(ex)
log=(e/'go-test.log').read_bytes()
result={'schema':'pro02-source-structural-peer-gate-result-v1','source':pin,'exitCode':code,'error':error,'elapsedSeconds':round(time.monotonic()-start,3),'inputSHA256':hashlib.sha256(raw).hexdigest(),'logSHA256':hashlib.sha256(log).hexdigest(),'sourceUnchanged':git('rev-parse','HEAD')==pin and git('status','--porcelain')=='','finishedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'freeBytesAfter':shutil.disk_usage(w).free,'verdicts':[line for line in log.decode(errors='replace').splitlines() if line.startswith(('=== RUN','--- PASS','--- FAIL','PASS','FAIL','ok  ')) or 'stage=' in line or 'Error:' in line]}
(e/'result.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
print(json.dumps(result))
