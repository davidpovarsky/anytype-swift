import pathlib,json,hashlib,subprocess,os,fcntl,stat,tarfile,io,datetime,ctypes,errno
base=pathlib.Path('/Users/m1/builds/pinkha-next-pdf-footnote-reservation-255b921a')
coord=base/'coordination';phase='candidate-r2';work=base/phase
specPath=base/(phase+'-final-spec.json');spec=json.loads(specPath.read_text());repo=pathlib.Path(spec['repository'])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(path,*args):
 r=subprocess.run(['git','-C',str(path),*args],capture_output=True,timeout=25);assert r.returncode==0,(args,r.stderr);return r.stdout
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def tree(root,ref):
 out={}
 for v in git(root,'ls-tree','-rz',ref).split(b'\0'):
  if v:
   h,n=v.split(b'\t',1);out[n.decode()]=h.split()[2].decode()
 return out
def manifest(root):
 out={}
 for p in sorted(root.rglob('*')):
  n=str(p.relative_to(root))
  if p.is_symlink():out[n]={'symlink':os.readlink(p)}
  elif p.is_file():out[n]={'bytes':p.stat().st_size,'sha256':sha(p),'mode':stat.S_IMODE(p.stat().st_mode)}
 return out
def write(p,x):assert not p.exists(),str(p);p.write_text(json.dumps(x,indent=2,sort_keys=True)+'\n')
assert spec['source']=='2970b83ad9b8359d13eeb7a0c44b9fecfca8af95'
assert sha(specPath)=='a4ea75299bc28e1dc0986b82dff7769598f90cd86a1db06e6a1ae00e9e630e72'
assert git(repo,'rev-parse','HEAD').decode().strip()==spec['source']
assert not git(repo,'status','--porcelain').strip()
admitPath=base/(phase+'-admission.json');a=json.loads(admitPath.read_text())
stdout=coord/(phase+'-controller.stdout');raw=json.loads(stdout.read_text())
assert a['outcome']==raw['outcome']=='NO_DISPATCH' and a['controllerExit']==raw['controllerExit']==2
assert not a['nativeStarted'] and a['diskFree']<a['diskBudget']
assert not (work/'result-controller.json').exists()
assert set(p.name for p in work.iterdir())=={'host-AGENTS.md'}
lease=pathlib.Path('/Users/m1/.local/state/mac-storage/leases/pinkha-next-note-reservation-255b921a-candidate-r2.json')
assert not lease.exists()
sourceTree=tree(repo,spec['source']);sources={}
for n in git(repo,'ls-files','-z','--','Modules/PinkhaKit').decode().split('\0'):
 if not n:continue
 b=(repo/n).read_bytes();assert blob(b)==sourceTree[n],n;sources[n]={'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'gitBlob':blob(b)}
dep=pathlib.Path(spec['cache'])/'checkouts/TorahInspectorKit';rev='fc4b0aca347e6ad9f9172231b3f06d0fba184fea'
assert git(dep,'rev-parse','HEAD').decode().strip()==rev and not git(dep,'status','--porcelain').strip()
dt=tree(dep,rev);deps={}
expectedDeps=json.loads((base/'baseline-r1/dependency-before.json').read_text())
for n,h in expectedDeps.items():
 b=(dep/n).read_bytes();assert hashlib.sha256(b).hexdigest()==h and blob(b)==dt[n],n
 deps[n]={'bytes':len(b),'sha256':h,'gitBlob':blob(b)}
refs={}
for n,v in spec['additionalInputFiles'].items():
 b=(repo/n).read_bytes();assert len(b)==v['bytes'] and hashlib.sha256(b).hexdigest()==v['sha256'] and blob(b)==sourceTree[n],n
 refs[n]={**v,'gitBlob':blob(b)}
assert len(sources)==284 and len(deps)==417 and len(refs)==34
previous=spec['previous'];presult=json.loads(pathlib.Path(previous['receipt']).read_text())
for k,hk in [('receipt','receiptSHA256'),('manifest','manifestSHA256'),('closedPacket','closedPacketSHA256'),('reconciliation','reconciliationSHA256')]:assert sha(pathlib.Path(previous[k]))==previous[hk]
for x in spec['previousCompileOnly']['files']:assert sha(pathlib.Path(x['path']))==x['sha256']
bm=json.loads(pathlib.Path(previous['manifest']).read_text());assert manifest(pathlib.Path(previous['bundle']))==bm
live=pathlib.Path(presult['binary']['original']);assert manifest(live)==bm and len(bm)==38
storage=json.loads((base/'candidate-r1/storage-plan.json').read_text())
locks=[base/'native-workspace.lock',pathlib.Path(spec['cache']).parent/'original-package-cache.lock',pathlib.Path('/Users/m1/builds/pinkha-next-pdf-default-color-255b921a/native-workspace.lock')]
for k in ['lock_path','lock_file']:
 if storage.get(k):locks.append(pathlib.Path(storage[k]))
if storage.get('workspace_lock_key'):locks.append(pathlib.Path('/Users/m1/.local/state/mac-storage/locks')/storage['workspace_lock_key'])
lp=[]
for p in dict.fromkeys(locks):
 assert p.is_file()
 with p.open('r') as f:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);lp.append(str(p));fcntl.flock(f,fcntl.LOCK_UN)
assert len(lp)==4
pid=a['taskInfoSelfTest']['pid']
try:os.kill(pid,0);state='PRESENT_DO_NOT_SIGNAL'
except ProcessLookupError:state='ESRCH'
assert state=='ESRCH'
proof={'schema':'pinkha-note-reservation-no-dispatch-reconciliation/1','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'phase':phase,'source':spec['source'],'nativeStarted':False,'methodsExecuted':0,'compilerStarted':False,'outcome':'NO_DISPATCH','cause':'actual diskFree below unchanged diskBudget','diskFree':a['diskFree'],'diskBudget':a['diskBudget'],'memoryAvailableEstimate':a['memoryAvailableEstimate'],'memoryBudget':a['memoryBudget'],'originalAdmissionSHA256':sha(admitPath),'originalStdoutSHA256':sha(stdout),'noNativeReceiptManufactured':True,'nativeLeaseNeverCreated':str(lease),'controllerPID':pid,'controllerCurrentPIDState':state,'controllerOwnedNativeProcessGroup':'NOT_CREATED','locksAvailable':lp,'sourceInputs':sources,'dependencyRevision':rev,'dependencyInputs':deps,'additionalOriginalInputs':refs,'lastExecutedBinarySource':presult['source'],'lastExecutedBinaryManifestSHA256':previous['manifestSHA256'],'lastExecutedBinaryLiveAndSealedEqual':True,'lastExecutedBinaryMembers':len(bm),'compileOnlyR1Preserved':spec['previousCompileOnly'],'copy804':'OPEN','color69':'OPEN','nativeAcceptance':False}
proofPath=coord/(phase+'-no-dispatch-reconciliation.json');write(proofPath,proof)
files={'reconciliation.json':proofPath,'admission.json':admitPath,'spec.json':specPath,'host-AGENTS.md':work/'host-AGENTS.md','controller.py':repo/'docs/validation/20261206-next-pdf-footnote-reservation/candidate-controller.py','wrapper.py':coord/'run-candidate-r2-final.py','controller.stdout':stdout,'controller.stderr':coord/(phase+'-controller.stderr'),'launch-result.json':coord/(phase+'-launch-result.json'),'previous-executed-binary-manifest.json':pathlib.Path(previous['manifest'])}
for n in sources:files['current-source-inputs/'+n]=repo/n
for n in deps:files['current-dependency-inputs/'+n]=dep/n
label='pinkha-pdf-note-reservation-candidate-r2-no-dispatch-20261206';packet=base/'delivery'/(label+'.tar.gz');assert not packet.exists()
index={n:{'bytes':p.stat().st_size,'sha256':sha(p)} for n,p in files.items()}
md={'schema':'pinkha-note-reservation-no-dispatch-packet/1','phase':phase,'source':spec['source'],'files':index,'inputMeaning':'Current source/dependency snapshots after no dispatch, not executed inputs. Exact prior executed binary is separately preserved.','nativeMethodsExecuted':0}
data=(json.dumps(md,indent=2,sort_keys=True)+'\n').encode()
with tarfile.open(packet,'w:gz') as t:
 for n,p in sorted(files.items()):t.add(p,arcname=label+'/'+n,recursive=False)
 info=tarfile.TarInfo(label+'/manifest.json');info.size=len(data);info.mode=0o644;t.addfile(info,io.BytesIO(data))
with tarfile.open(packet,'r:gz') as t:
 members=t.getmembers();assert len(members)==len(files)+1
 for m in members:
  assert m.isfile();n=m.name[len(label)+1:];b=t.extractfile(m).read()
  expected={'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()} if n=='manifest.json' else index[n]
  assert len(b)==expected['bytes'] and hashlib.sha256(b).hexdigest()==expected['sha256'],n
assert index=={n:{'bytes':p.stat().st_size,'sha256':sha(p)} for n,p in files.items()}
seal={'schema':'pinkha-note-reservation-no-dispatch-seal/1','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source':spec['source'],'phase':phase,'outcome':'NO_DISPATCH','methodsExecuted':0,'packet':str(packet),'bytes':packet.stat().st_size,'sha256':sha(packet),'regularMembers':len(index)+1,'indexedMembers':len(index),'manifestMember':label+'/manifest.json','manifestSHA256':hashlib.sha256(data).hexdigest(),'reconciliation':str(proofPath),'reconciliationSHA256':sha(proofPath),'currentSourceInputs':len(sources),'currentDependencyInputs':len(deps),'originalReferencesVerifiedUnchanged':len(refs),'priorExecutedBinaryMembersUnchanged':38,'locksAvailable':lp,'nativeLeaseAbsent':True,'allMembersReadBack':True}
write(coord/(phase+'-no-dispatch-seal.json'),seal)
print(json.dumps(seal))
