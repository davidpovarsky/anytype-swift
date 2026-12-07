import sys,pathlib,json,hashlib,datetime,importlib.util,shutil,subprocess,re,socket,os,signal,time,fcntl
sys.dont_write_bytecode=True
CFG={'source': '13f560c0b66480eb959834557b87274ee84281a5', 'branch': 'codex/chatgpt-wave15-next-heading-hierarchy-20261206', 'expected': {'AnyTypeTests/Pinkha/PinkhaNativeHeadingHierarchyTests.swift': {'bytes': 11851, 'gitBlob': 'ff769ed2cc9641d3284c1f7c24413a45809f804c', 'path': '/mnt/development/projects/evidence/pinkha-next-255b921a/heading-hierarchy-preclaim/source-r1/AnyTypeTests/Pinkha/PinkhaNativeHeadingHierarchyTests.swift', 'sha256': '9ad7aaf1a656a2e12b22f544412c5e73f1f85c3c8046c82efed40a3dbe077fad'}, 'Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaAuthoringSidebar.swift': {'bytes': 93992, 'gitBlob': 'eda35f198ce063b2c836a12cca06ed61e1c70441', 'path': '/mnt/development/projects/evidence/pinkha-next-255b921a/heading-hierarchy-preclaim/source-r1/Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaAuthoringSidebar.swift', 'sha256': '2c1ab2e5c8a39d664a5f0ae575f3e9f3849a609910156085cf98966be58ff162'}, 'Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaNativeHeadingHierarchy.swift': {'bytes': 11042, 'gitBlob': 'e926a3dbe4000b05c7f32c62db12c1890b212247', 'path': '/mnt/development/projects/evidence/pinkha-next-255b921a/heading-hierarchy-preclaim/source-r1/Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaNativeHeadingHierarchy.swift', 'sha256': '344d4f6c4c8b7b646c9c969c57053c66464eb5513fbf6c71234f5b3f29ec1d85'}, 'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Navigation/PinkhaHeadingHierarchyIntent.swift': {'bytes': 7729, 'gitBlob': '5f23eeb73bb8d2f79dbf8af3c04b4d6fdc0d2496', 'path': '/mnt/development/projects/evidence/pinkha-next-255b921a/heading-hierarchy-preclaim/source-r1/Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Navigation/PinkhaHeadingHierarchyIntent.swift', 'sha256': 'b375005a2cc4fc8967df2f1611c73ffa9d9c4a343c06a332c32d7b11e7ca4be5'}, 'Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Navigation/PinkhaHeadingHierarchyIntentTests.swift': {'bytes': 15371, 'gitBlob': '22c676311e5155811079765557f419895d7e2d7c', 'path': '/mnt/development/projects/evidence/pinkha-next-255b921a/heading-hierarchy-preclaim/source-r1/Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Navigation/PinkhaHeadingHierarchyIntentTests.swift', 'sha256': 'abe46991511b34a32f4b1885fceba9ef9ee51ccfbf16386e6ffc4e13a9bec68e'}}, 'contracts': {'Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaNativeHeadingMove.swift': {'gitBlob': 'c90c9e7934a239026bb581c95b0bdbd6052ba184', 'bytes': 9582, 'sha256': 'e81466ee4f414e7b873e109f88a91194e196c060d6964adccb38810cdd0b2885', 'ref': '1e640c7058d04649cd826a05cefc3258be79baf7'}, 'Anytype/Sources/PresentationLayer/TextEditor/Assembly/Page/EditorCapturedTextInput.swift': {'gitBlob': 'ad77f6b6f3cdeba2aa1d0c2b2564c941daaba1a3', 'bytes': 5650, 'sha256': 'af623dc850e7741c65678ac0e3ce13c4c46870d34fc5401be87e797c9b52fc8f', 'ref': '1e640c7058d04649cd826a05cefc3258be79baf7'}, 'Modules/Services/Sources/Models/Block/Common/BlockPosition.swift': {'gitBlob': '50f050ddd3ec66d0f839f77e68851e5486e2b8ab', 'bytes': 881, 'sha256': '1166d84991ba31fdc3078b85d4133c2085c86161b7fbea20e39a387e871938c7', 'ref': '1e640c7058d04649cd826a05cefc3258be79baf7'}, 'Anytype/Sources/PresentationLayer/TextEditor/Managed/ManagedAnyCompleteInputReceiver.swift': {'gitBlob': '8693bf4571c1f06680ec8d6491f1dfd3610bc0b3', 'bytes': 9167, 'sha256': 'ea8e963045f0bfa03f3ae730bbb5eae224e1812bdebba990f8ca3409bdf190ea', 'ref': '1e640c7058d04649cd826a05cefc3258be79baf7'}, 'Anytype/Sources/Models/Documents/Managed/ManagedAnyCompleteDocument.swift': {'gitBlob': '12e488700fdeafb8d6ab85199300496af2adb36f', 'bytes': 47094, 'sha256': 'f9c676cac569bbe71efdc4dcc82c8a286de6d74806ece73576adcfc7040363f5', 'ref': '1e640c7058d04649cd826a05cefc3258be79baf7'}, 'Anytype/Sources/ServiceLayer/Block/BlockActionHandler/BlockActionHandler.swift': {'gitBlob': '6f0a2f750dc488ddef9d21eda4e8c12d7c13b3cc', 'bytes': 23918, 'sha256': '0f714607d058542037eaf8896102d4ab9e9333030ac0e3b085b68d0658a34041', 'ref': '1e640c7058d04649cd826a05cefc3258be79baf7'}, 'Anytype/Sources/Models/Documents/Managed/ManagedAnyCompleteRichInput.swift': {'gitBlob': '63fd82938016d2389d2ee2036903133b9df49d72', 'bytes': 28567, 'sha256': '38effcc6897fb1511b90aeb3da4de267fc5edbe29e48bf45db3de262f52bf6b3', 'ref': '1e640c7058d04649cd826a05cefc3258be79baf7'}, 'Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaAuthoringSidebar.swift': {'gitBlob': '7e0852618d5e92dfe5fefa38188ea27a23d26831', 'bytes': 85508, 'sha256': '4f0f03b8d0f571d30609f2233fd9dfbbd01143224d49ed2bba794b11a86c7575', 'ref': '1e640c7058d04649cd826a05cefc3258be79baf7'}, 'Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaNativeBlockNavigation.swift': {'gitBlob': 'b75dbecc98c70cd157ae9eeac275ab4bb2a743ae', 'bytes': 19111, 'sha256': '2b36b31e0a622b3146d619d622ecdc07c22639796fb1fd44582e5d393745a9c9', 'ref': '1e640c7058d04649cd826a05cefc3258be79baf7'}, 'Anytype/Sources/PresentationLayer/TextEditor/Assembly/Page/EditorDocumentWriteOwner.swift': {'gitBlob': '719b02f1ce8e24d672ab448a592286f97ce78559', 'bytes': 50759, 'sha256': 'bf619f8e022c99d6f7f5f8e374b7213989639502801d36b754dcd95aedae9873', 'ref': '1e640c7058d04649cd826a05cefc3258be79baf7'}}, 'rootProofSHA': '1673c17cd8f1c2e08ad62cbcc40131b09a5101a63e8d83a346a9392e3fde2e2a', 'sourceBudget': 67108864, 'memoryBudget': 268435456, 'claim': '1221204688622623', 'allocationSHA': 'b1cac5560e6b12c9121575abf3513a5cd4c62718b80a5f6a55e2e976b9c911e4'}
assert socket.gethostname()=='109bcd84-6a7a-475f-9c53-0cf427912d04'
root=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a')
work=root/'heading-hierarchy';pre=root/'heading-hierarchy-preclaim'
pre.mkdir(exist_ok=True)
receiptPath=pre/'source-full-package-freeze-r2.json'
assert not receiptPath.exists() and work.is_dir()
r={'schema':'pinkha-heading-hierarchy-full-package-freeze/1','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source':CFG['source'],
 'agent_id':'agent-30674a23edc04dc3b3771c6d255c64dd','conversation_id':'conv-255b921ab603498188a57fe1ea49dfdb',
 'nativeDispatched':False,'cacheReadOrMutation':False,'sourcePrepared':False,'steps':[],'status':'PREFLIGHT',
 'controllerPID':os.getpid(),'controllerPGID':os.getpgid(0)}
handles=[];retired=set();SOURCE_DEADLINE=time.monotonic()+150
def save():
 receiptPath.write_text(json.dumps(r,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def closure(p):
 oldmask=signal.pthread_sigmask(signal.SIG_BLOCK,SIGNALS)
 try:
  if id(p) in retired:return {'historicalVerified':True,'signalAuthorityRetired':True}
  out={'pid':p.pid,'pgid':p.pid,'reaped':p.poll() is not None}
  out['signalAuthorityRetired']=p.returncode is not None
  for label,probe in [('pidState',os.kill),('groupState',os.killpg)]:
   try:probe(p.pid,0);out[label]='PRESENT'
   except ProcessLookupError:out[label]='ESRCH'
   except PermissionError:out[label]='EPERM'
  out['verified']=out['reaped'] and out['pidState']==out['groupState']=='ESRCH'
  if out['verified']:retired.add(id(p))
  return out
 finally:signal.pthread_sigmask(signal.SIG_SETMASK,oldmask)
def stop(p):
 oldmask=signal.pthread_sigmask(signal.SIG_BLOCK,SIGNALS)
 try:
  if id(p) in retired:return
  first=closure(p)
  # A reaped leader permanently retires signal authority even when its old group
  # remains observable. Such a phase stays unresolved; never signal that number.
  if first.get('verified') or p.returncode is not None:return
  try:os.killpg(p.pid,signal.SIGTERM)
  except ProcessLookupError:pass
  try:p.wait(timeout=3)
  except subprocess.TimeoutExpired:
   if p.returncode is None:
    try:os.killpg(p.pid,signal.SIGKILL)
    except ProcessLookupError:pass
   p.wait(timeout=5)
 finally:signal.pthread_sigmask(signal.SIG_SETMASK,oldmask)
ENVELOPE='import os,signal,sys,json; signal.pthread_sigmask(signal.SIG_SETMASK,set(json.loads(sys.argv[1]))); os.execvpe(sys.argv[2],sys.argv[2:],os.environ)'
SIGNALS={signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM}
def command(argv,timeout=20,input=None,accept=(0,)):
 entry={'argv':argv,'started':datetime.datetime.now(datetime.timezone.utc).isoformat()}
 oldmask=signal.pthread_sigmask(signal.SIG_BLOCK,SIGNALS)
 try:
  p=subprocess.Popen([sys.executable,'-c',ENVELOPE,json.dumps([int(x) for x in oldmask]),*argv],
   stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,start_new_session=True)
  handles.append((p,entry));entry.update(pid=p.pid,pgid=p.pid);r['steps'].append(entry);save()
 finally:signal.pthread_sigmask(signal.SIG_SETMASK,oldmask)
 try:
  remaining=SOURCE_DEADLINE-time.monotonic()
  assert remaining>0,'Finite source deadline before communicate'
  waitmask=signal.pthread_sigmask(signal.SIG_BLOCK,SIGNALS)
  try:out,err=p.communicate(input=input,timeout=min(timeout,remaining))
  finally:signal.pthread_sigmask(signal.SIG_SETMASK,waitmask)
 except BaseException:
  stop(p);entry['closure']=closure(p);save();raise
 entry.update(exitCode=p.returncode,stdout=out,stderr=err,ended=datetime.datetime.now(datetime.timezone.utc).isoformat())
 entry['closure']=closure(p);save()
 assert entry['closure'].get('verified'),entry
 assert p.returncode in accept,entry
 return out
def interrupted(signum,frame):raise InterruptedError('source phase signal '+str(signum))
for sig in SIGNALS:signal.signal(sig,interrupted)
save();signal.alarm(150)
try:
 priorPath=pre/'source-full-package-freeze-r1.json'
 priorRaw=priorPath.read_bytes()
 assert hashlib.sha256(priorRaw).hexdigest()=='5ce3dbfc230a8c329fd8dda0cb6038aee049dcfcc8e847261298d21e2ac02b47'
 prior=json.loads(priorRaw)
 assert prior['status']=='NO_DISPATCH' and prior['sourcePrepared'] is False and prior['allOwnedChildrenClosed'] is True
 r['priorSourceRefusal']={'path':str(priorPath),'sha256':hashlib.sha256(priorRaw).hexdigest(),'status':prior['status'],'children':len(prior['steps']),'preserved':True}
 helper=root/'document-comparison-native/canonical-phase-accounting-r2.py'
 assert hashlib.sha256(helper.read_bytes()).hexdigest()=='77ffe2813a58313da5620b0a7681f3547275751c8256cd0a97235bc240a3c5d6'
 spec=importlib.util.spec_from_file_location('readonly_accounting',str(helper))
 accounting=importlib.util.module_from_spec(spec);spec.loader.exec_module(accounting)
 r['canonicalProofs']=accounting.validate_proofs(root/'document-comparison-native/canonical-phase-proof-inputs')
 policies={'/Users/m1/AGENTS.md':'5732d515f02686712a71ddbfaa35e619817971a40abb2a84f861bd41c6293cdc',
 '/Users/m1/builds/AGENTS.md':'a77f838d3190af534973dfa965364396a69201f73ac415b1579b0269fa360c76'}
 for name,sha in policies.items():assert hashlib.sha256(pathlib.Path(name).read_bytes()).hexdigest()==sha
 r['policies']=policies
 proof=root/'topic-questions-native/root-complete-verification-r1.json'
 proofraw=proof.read_bytes();assert hashlib.sha256(proofraw).hexdigest()==CFG['rootProofSHA']
 r['priorRootProof']={'path':str(proof),'sha256':CFG['rootProofSHA'],'bytes':len(proofraw)}
 rows=[];live=[]
 for path in sorted(pathlib.Path('/Users/m1/.local/state/mac-storage/leases').glob('*.json')):
  raw=path.read_bytes();value=json.loads(raw);assert isinstance(value,dict)
  classification=accounting.classify_resource_phase(value,str(path),hashlib.sha256(raw).hexdigest())
  row={'path':str(path),'sha256':hashlib.sha256(raw).hexdigest(),'lease':value,'classification':classification};rows.append(row)
  if not classification['terminal']:live.append(row)
 diskKeys=['estimate_incremental_bytes','estimatedIncrementalBytes','estimated_incremental_bytes','diskBudgetBytes','incremental_bytes']
 memoryKeys=['estimate_incremental_memory_bytes','estimatedMemoryBytes','estimated_memory_bytes','estimate_memory_bytes','memoryBudgetBytes','memory_bytes','ram_bytes']
 def amount(value,keys):
  values=[value[k] for k in keys if k in value];assert all(type(x)is int and x>=0 for x in values),values
  return max(values,default=0)
 def device(value):
  return (value.get('schema')=='cherri-app109-owned-device-reservation/1' and value.get('exclusiveDeviceScope') is True
   and value.get('uuid')=='FA7778D8-CC73-45AA-9385-C31E2073E312' and value.get('runtime')=='com.apple.CoreSimulator.SimRuntime.iOS-27-2'
   and value.get('workspace')=='/Users/m1/builds/cherri-complete202-final-20261202-01/source' and not any(k in value for k in diskKeys+memoryKeys))
 def growth(value):
  if device(value):return 0
  assert any(k in value for k in diskKeys),{'unknownManagedBuildDisk':value}
  return amount(value,diskKeys)
 peers=[{'agent_id':'agent-47d24eb4e77347f6a89ad79ed46edd17','owner':'Root source/intake; no cold/native phase','disk':256*1024**2,'memory':256*1024**2},
 {'agent_id':'agent-3f0aa566e5f5467cb3a39b8f30884658','owner':'Engine current source; native and custody released','disk':64*1024**2,'memory':256*1024**2},
 {'agent_id':'agent-ebb7b5e133444fe2b05edab1e3730b6d','owner':'PDF current source; native and custody released','disk':160*1024**2,'memory':256*1024**2}]
 for peer in peers:
  matched=[x for x in live if x['lease'].get('agent_id')==peer['agent_id'] and x['lease'].get('conversation_id')==r['conversation_id']]
  peer['matched']=[x['path'] for x in matched]
  peer['additionalDisk']=max(0,peer['disk']-sum(growth(x['lease']) for x in matched))
  peer['additionalMemory']=max(0,peer['memory']-sum(amount(x['lease'],memoryKeys) for x in matched))
 memory=command(['/usr/bin/memory_pressure','-Q']);m=re.search(r'memory free percentage:\s*(\d+)%',memory);assert m,memory
 ram=int(command(['/usr/sbin/sysctl','-n','hw.memsize']).strip());free=shutil.disk_usage('/System/Volumes/Data').free
 neededDisk=sum(growth(x['lease']) for x in live)+sum(x['additionalDisk'] for x in peers)+4*1024**3+CFG['sourceBudget']
 neededMemory=sum(amount(x['lease'],memoryKeys) for x in live)+sum(x['additionalMemory'] for x in peers)+3*1024**3//2+CFG['memoryBudget']
 r['admission']={'rows':rows,'retained':live,'peers':peers,'freeDisk':free,'requiredDisk':neededDisk,'availableMemory':ram*int(m.group(1))//100,
 'requiredMemory':neededMemory,'unknownDevices':[x['path'] for x in live if device(x['lease'])],
 'unknownMemory':[x['path'] for x in live if not any(k in x['lease'] for k in memoryKeys)],'ownerUIObligationsReleased':False}
 r['status']='ADMITTED' if free>neededDisk and r['admission']['availableMemory']>=neededMemory else 'NO_DISPATCH'
 save()
 if r['status']=='ADMITTED':
  lock=(root/'.heading-hierarchy-source-stage.lock').open('a+');fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
  parent=root/'topic-questions'
  r['parentBefore']={'head':command(['git','-C',str(parent),'rev-parse','HEAD']).strip(),
   'status':command(['git','-C',str(parent),'status','--porcelain'])}
  assert r['parentBefore']=={'head':'c9fea61d2b88456051c58fc858280208ba6ccd18','status':'?? .storage-pin\n'}
  r['headBefore']={'code':0,'stdout':command(['git','-C',str(work),'rev-parse','HEAD'])}
  assert r['headBefore']['stdout'].strip()==CFG['source']
  assert command(['git','-C',str(work),'status','--porcelain'])=='?? .storage-pin\n'
  pinBefore=(work/'.storage-pin').read_bytes()
  existing={str(p.relative_to(work)):{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in work.rglob('*') if p.is_file() and '.git' not in p.parts}
  oldPointers=[parent/'Modules/PinkhaKit/Package.swift',parent/'Modules/PinkhaKit/Package.resolved',parent/'.swiftpm/configuration/mirrors.json',parent/'Modules/PinkhaKit/.swiftpm/configuration/mirrors.json']
  pointerBefore={str(p):{'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} if p.exists() else None for p in oldPointers}
  patterns=command(['git','-C',str(work),'sparse-checkout','list']).splitlines()
  r['sparsePatternsBefore']=patterns
  patterns=list(dict.fromkeys(patterns+['/Modules/PinkhaKit/']))
  command(['git','-C',str(work),'sparse-checkout','set','--no-cone','--stdin'],timeout=60,input='\n'.join(patterns)+'\n')
  assert command(['git','-C',str(work),'rev-parse','HEAD']).strip()==CFG['source']
  assert command(['git','-C',str(work),'status','--porcelain'])=='?? .storage-pin\n'
  for name,value in existing.items():
   p=work/name;assert p.stat().st_size==value['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==value['sha256'],name
  assert (work/'.storage-pin').read_bytes()==pinBefore
  actual={}
  for name,value in CFG['expected'].items():
   p=work/name;raw=p.read_bytes()
   assert len(raw)==value['bytes'] and hashlib.sha256(raw).hexdigest()==value['sha256'],name
   blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
   assert blob==value['gitBlob'],name
   actual[name]={'size':len(raw),'sha256':value['sha256'],'gitBlob':blob}
  apps=['Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaNativeHeadingHierarchy.swift','Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaAuthoringSidebar.swift','AnyTypeTests/Pinkha/PinkhaNativeHeadingHierarchyTests.swift']
  package=work/'Modules/PinkhaKit'
  files=sorted(p for p in package.rglob('*') if p.is_file() and '.build' not in p.parts and '.swiftpm' not in p.parts)+[work/n for n in apps]
  manifest={str(p.relative_to(work)):{'size':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in files}
  treeRaw=command(['git','-C',str(work),'ls-tree','-r','-z','HEAD','--','Modules/PinkhaKit',*apps])
  bindings={}
  for item in treeRaw.split('\0'):
   if not item:continue
   meta,name=item.split('\t',1);mode,kind,blob=meta.split()
   assert kind=='blob' and mode in ['100644','100755','120000'],(name,mode,kind)
   if '.build' in pathlib.Path(name).parts or '.swiftpm' in pathlib.Path(name).parts:continue
   p=work/name;st=p.lstat()
   literal=os.readlink(p).encode() if p.is_symlink() else p.read_bytes()
   assert hashlib.sha1(b'blob '+str(len(literal)).encode()+b'\0'+literal).hexdigest()==blob,name
   binding={'gitBlob':blob,'gitMode':mode,'source':CFG['source'],'literalBytes':len(literal),'literalSHA256':hashlib.sha256(literal).hexdigest(),'filesystemMode':st.st_mode&0o777}
   if mode=='120000':
    assert p.is_symlink();binding.update(linkTarget=os.readlink(p),resolvedPath=str(p.resolve()))
   else:
    assert not p.is_symlink() and bool(st.st_mode&0o111)==(mode=='100755'),name
   bindings[name]=binding
  assert set(bindings)==set(manifest),{'missing':sorted(set(bindings)-set(manifest)),'extra':sorted(set(manifest)-set(bindings))}
  assert sum(x['size'] for x in manifest.values())<CFG['sourceBudget']
  supplementary={}
  supplementRoot=pre/'original-contracts-r2';supplementRoot.mkdir(exist_ok=False)
  for name,expected in CFG['contracts'].items():
   raw=command(['git','-C',str(work),'show',expected['ref']+':'+name],timeout=20).encode()
   assert len(raw)==expected['bytes'] and hashlib.sha256(raw).hexdigest()==expected['sha256'],name
   assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==expected['gitBlob'],name
   dest=supplementRoot/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
   supplementary[name]={**expected,'path':str(dest)}
  pointerAfter={str(p):{'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} if p.exists() else None for p in oldPointers}
  assert pointerAfter==pointerBefore and len(pointerAfter)==4
  r['parentAfter']={'head':command(['git','-C',str(parent),'rev-parse','HEAD']).strip(),'status':command(['git','-C',str(parent),'status','--porcelain'])}
  assert r['parentAfter']==r['parentBefore']
  frozen={'schema':'pinkha-heading-hierarchy-native-source-freeze/1','source':CFG['source'],'head':r['headBefore'],'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'sourceCount':len(manifest),'sourceBytes':sum(x['size'] for x in manifest.values()),'sourceManifest':manifest,'sourceGitBindings':bindings,'scope':actual,'grammarPaths':apps,'originalContracts':supplementary,'originalContractsCount':len(supplementary),'priorTopicPointersBefore':pointerBefore,'priorTopicPointersAfter':pointerAfter,'existingPhysicalSourceUnchanged':True,'sourceOnly':True,'native':0}
  freezePath=pre/'native-source-freeze-r2.json';assert not freezePath.exists()
  freezePath.write_text(json.dumps(frozen,sort_keys=True,indent=2)+'\n')
  r.update(sourcePrepared=True,status='SOURCE_PREPARED',scope=actual,sourceCount=len(manifest),sourceManifest=manifest,sourceBytes=frozen['sourceBytes'],workspace=str(work),sourceOnly=True,
   frozenSource={'path':str(freezePath),'bytes':freezePath.stat().st_size,'sha256':hashlib.sha256(freezePath.read_bytes()).hexdigest()},originalContractsCount=len(supplementary),oldPointersUnchanged=True,existingPhysicalSourceUnchanged=True)
except BaseException as error:
 r['status']='SOURCE_PREPARATION_FAILED';r['error']={'type':type(error).__name__,'message':str(error)}
finally:
 signal.alarm(0)
 oldmask=signal.pthread_sigmask(signal.SIG_BLOCK,SIGNALS)
 for p,entry in handles:
  if id(p) not in retired:
   try:stop(p);entry['finalClosure']=closure(p)
   except BaseException as error:entry['cleanupError']=repr(error)
 r['allOwnedChildrenClosed']=all(id(p) in retired for p,_ in handles)
 r['ended']=datetime.datetime.now(datetime.timezone.utc).isoformat();save()
 print(json.dumps({'receiptPath':str(receiptPath),'receiptSHA256':hashlib.sha256(receiptPath.read_bytes()).hexdigest(),
  'receiptBytes':receiptPath.stat().st_size,'controllerPID':os.getpid(),'controllerPGID':os.getpgid(0),'status':r['status'],'sourcePrepared':r['sourcePrepared'],'sourceCount':r.get('sourceCount'),
  'sourceBytes':r.get('sourceBytes'),'children':len(handles),'allOwnedChildrenClosed':r['allOwnedChildrenClosed'],
  'admission':{k:v for k,v in r.get('admission',{}).items() if k in ['freeDisk','requiredDisk','availableMemory','requiredMemory']},
  'error':r.get('error'),'nativeDispatched':False,'cacheReadOrMutation':False}),flush=True)
if r.get('sourcePrepared'):
 import base64
 print(json.dumps({'frozenSource':r['frozenSource'],'frozenSourceBase64':base64.b64encode(freezePath.read_bytes()).decode()}),flush=True)
sys.exit(0 if r['status'] in ['SOURCE_PREPARED','NO_DISPATCH'] and r['allOwnedChildrenClosed'] else 1)
