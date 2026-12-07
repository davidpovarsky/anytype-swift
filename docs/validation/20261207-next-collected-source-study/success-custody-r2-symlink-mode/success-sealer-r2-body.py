 if r['status']=='ADMITTED':
  native=root/'source-study-native';phase=native/'mac1-source-study-r1-warm'
  actualRaw=(phase/'receipt.json').read_bytes();assert hashlib.sha256(actualRaw).hexdigest()=='a832ba040e4c660bfe6dff55a1feee09c61c5363367eb2ce83faa65d0605a438'
  actual=json.loads(actualRaw)
  assert actual['source']==CFG['source'] and actual['nativeAcceptance'] and actual['exitCode']==0 and actual['sourceCount']==295 and actual['dependencyCount']==417
  nativeSpecPath=native/'native-spec-r2-pointer-types.json';assert hashlib.sha256(nativeSpecPath.read_bytes()).hexdigest()=='ead7ede942581ebca473e388a2861c4f7dc748213048f8d525db6c86bb060608'
  nativeSpec=json.loads(nativeSpecPath.read_bytes())
  assert sorted(actual['passedMethods'])==sorted(actual['startedMethods'])==sorted(nativeSpec['expectedMethods']) and len(actual['passedMethods'])==10
  assert len(actual['appGrammar'])==3 and all(x['exitCode']==0 and x['closureVerified'] for x in actual['appGrammar'])
  independent=phase/'independent-readback-r1/receipt.json'
  assert hashlib.sha256(independent.read_bytes()).hexdigest()=='0f9d6be68313d11250ddc0959678ea8ade79a0e03fd38efe25eeb2738e05ce82'
  closed=json.loads(independent.read_bytes());assert closed['finitePhaseClosed'] and closed['allCurrentNumericObservationsAbsent'] and closed['sealedAndLiveBinaryFiles']==38
  managedPath=pathlib.Path(closed['managedLease']['path']);managedRaw=managedPath.read_bytes()
  assert hashlib.sha256(managedRaw).hexdigest()==closed['managedLease']['sha256']
  managed=json.loads(managedRaw);assert managed['state']=='finished' and managed['closure_state']=='verified'
  for entry in closed['locks']:
   p=pathlib.Path(entry['path']);handle=p.open('r+');fcntl.flock(handle.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB);lockHandles.append(handle)
  assert not any(x['lease'].get('agent_id')==r['agent_id'] and x['lease'].get('conversation_id')==r['conversation_id'] and x['lease'].get('workspace')==str(work) for x in live)
  custodyLease={'schema':'pinkha-owned-evidence-custody/1','state':'running','closure_state':'pending','pid':os.getpid(),'pgid':os.getpgid(0),'workspace':str(work),'project':'Anytype / Pinkha','agent_id':r['agent_id'],'conversation_id':r['conversation_id'],'run':'chat-b7578f4c020e43849da5337f9fd906ab','started':datetime.datetime.now(datetime.timezone.utc).isoformat(),'estimate_incremental_bytes':CFG['sourceBudget'],'estimate_incremental_memory_bytes':CFG['memoryBudget'],'operation':'Finite streaming seal/readback of closed SourceStudy Core10; no compiler/source/cache mutation'}
  with custodyLeasePath.open('x') as f:f.write(json.dumps(custodyLease,sort_keys=True,indent=2)+'\n')
  assert command(['git','-C',str(work),'rev-parse','HEAD']).strip()==CFG['source']
  assert command(['git','-C',str(work),'status','--porcelain'])=='?? .storage-pin\n'
  sourceRaw=(pre/'native-source-freeze-r1.json').read_bytes()
  assert hashlib.sha256(sourceRaw).hexdigest()=='6c502fb2f04e2445fa695b3b8fd60c3efd6ca915a9755d5ed820f8cbe1312f2c'
  frozen=json.loads(sourceRaw);before=json.loads((phase/'source-before.json').read_bytes());after=json.loads((phase/'source-after.json').read_bytes())
  assert before==after==frozen['sourceManifest'] and len(before)==295
  dep=pathlib.Path('/Users/m1/caches/DerivedData/pinkha-next-255b921a-source-drop-review/checkouts/TorahInspectorKit')
  deps=json.loads((phase/'dependency-before.json').read_bytes())
  assert deps==json.loads((phase/'dependency-after.json').read_bytes()) and len(deps)==417
  assert command(['git','-C',str(dep),'rev-parse','HEAD']).strip()=='fc4b0aca347e6ad9f9172231b3f06d0fba184fea'
  assert command(['git','-C',str(dep),'status','--porcelain'])==''
  payloadPrefix='source-study-22302a3-evidence-r1';meta=native/(payloadPrefix+'-metadata');packet=native/(payloadPrefix+'.tar.gz')
  assert not meta.exists() and not packet.exists();meta.mkdir()
  entries={};bindings={};metadataBytes=0
  def file_sha(p):
   digest=hashlib.sha256()
   with p.open('rb') as f:
    for chunk in iter(lambda:f.read(1024*1024),b''):digest.update(chunk)
   return digest.hexdigest()
  def add_file(p,name):
   rel=pathlib.PurePosixPath(name);assert not rel.is_absolute() and '..' not in rel.parts and name not in entries,name
   st=p.lstat()
   if stat.S_ISLNK(st.st_mode):
    target=os.readlink(p);raw=target.encode()
    value={'size':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'mode':stat.S_IMODE(st.st_mode),'symlink':target}
   else:
    assert stat.S_ISREG(st.st_mode),str(p)
    value={'size':st.st_size,'sha256':file_sha(p),'mode':stat.S_IMODE(st.st_mode)}
   entries[name]=value;bindings[name]=str(p)
  def add_bytes(raw,name,mode=0o644):
   p=meta/name;p.parent.mkdir(parents=True,exist_ok=True)
   with p.open('xb') as f:f.write(raw)
   p.chmod(mode);add_file(p,name)
  def verify_tree_file(p,value):
   assert p.stat().st_size==value['size'] and file_sha(p)==value['sha256'],str(p)
  for name,value in before.items():
   p=work/name;verify_tree_file(p,value)
   g=frozen['sourceGitBindings'][name];literal=os.readlink(p).encode() if p.is_symlink() else p.read_bytes()
   assert hashlib.sha1(b'blob '+str(len(literal)).encode()+b'\0'+literal).hexdigest()==g['gitBlob'] and stat.S_IMODE(p.lstat().st_mode)==g['filesystemMode'],name
   assert g['gitMode']=='120000' if p.is_symlink() else (stat.S_ISREG(p.lstat().st_mode) and bool(p.lstat().st_mode&0o111)==(g['gitMode']=='100755')),name
   add_file(p,'source/'+name)
  sourceBindings=frozen['sourceGitBindings'];assert len(sourceBindings)==295
  add_bytes((json.dumps(sourceBindings,sort_keys=True,indent=2)+'\n').encode(),'source-git-bindings.json')
  depTree=command(['git','-C',str(dep),'ls-tree','-r','-z','HEAD']);depBindings={}
  for row in depTree.split('\0'):
   if not row:continue
   metadata,name=row.split('\t',1);mode,kind,blob=metadata.split();assert kind=='blob' and name in deps
   p=dep/name;verify_tree_file(p,deps[name]);st=p.lstat();literal=os.readlink(p).encode() if p.is_symlink() else p.read_bytes()
   assert hashlib.sha1(b'blob '+str(len(literal)).encode()+b'\0'+literal).hexdigest()==blob,name
   assert mode=='120000' if p.is_symlink() else (stat.S_ISREG(st.st_mode) and bool(st.st_mode&0o111)==(mode=='100755')),name
   depBindings[name]={'gitBlob':blob,'gitMode':mode,'revision':'fc4b0aca347e6ad9f9172231b3f06d0fba184fea','literalBytes':len(literal),'literalSHA256':hashlib.sha256(literal).hexdigest(),'filesystemMode':stat.S_IMODE(st.st_mode)}
   add_file(p,'dependency/'+name)
  assert set(depBindings)==set(deps) and len(depBindings)==417
  add_bytes((json.dumps(depBindings,sort_keys=True,indent=2)+'\n').encode(),'dependency-git-bindings.json')
  supplementary=frozen['originalContracts'];assert len(supplementary)==6
  for name,value in supplementary.items():
   p=pathlib.Path(value['path']);raw=p.read_bytes()
   assert len(raw)==value['bytes'] and hashlib.sha256(raw).hexdigest()==value['sha256']
   assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==value['gitBlob']
   add_file(p,'original-contracts/'+name)
  add_bytes((json.dumps(supplementary,sort_keys=True,indent=2)+'\n').encode(),'supplemental-git-bindings.json')
  for p in sorted(phase.rglob('*')):
   if p.is_file() or p.is_symlink():add_file(p,'native-r1/'+p.relative_to(phase).as_posix())
  binary=json.loads((phase/'binary-manifest.json').read_bytes());assert len(binary)==38
  for folder in [pathlib.Path(actual['binary']['original']),pathlib.Path(actual['binary']['sealed'])]:
   assert {p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file() or p.is_symlink()}==set(binary)
   for name,value in binary.items():
    p=folder/name;st=p.lstat()
    if 'sha256' in value:
     assert not p.is_symlink() and stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==value['mode'];verify_tree_file(p,value)
    else:assert p.is_symlink() and os.readlink(p)==value['symlink']
  add_file(managedPath,'native-r1/managed-lease-finished.json')
  for p in sorted(native.iterdir()):
   if p.is_file() and p!=receiptPath:add_file(p,'controllers/'+p.name)
  for p in sorted((native/'canonical-phase-proof-inputs').iterdir()):
   if p.is_file():add_file(p,'controllers/canonical-phase-proof-inputs/'+p.name)
  for p in sorted(pre.iterdir()):
   if p.is_file():add_file(p,'mac-preclaim/'+p.name)
  for item in GCP_INPUTS:
   raw=base64.b64decode(item['base64'],validate=True);assert len(raw)==item['bytes'] and hashlib.sha256(raw).hexdigest()==item['sha256']
   name='gcp-provenance/'+item['name']
   if item['kind']=='symlink':
    target=raw.decode();assert item['name'].startswith('native-r2-pointer-types/pointer-refusal-fixtures/') and target in ['target','missing-target']
    p=meta/name;p.parent.mkdir(parents=True,exist_ok=True);p.symlink_to(target)
    os.lchmod(p,item['mode'])
    st=p.lstat();assert stat.S_ISLNK(st.st_mode) and os.readlink(p)==target and stat.S_IMODE(st.st_mode)==item['mode']
    add_file(p,name)
    assert entries[name]['mode']==item['mode'] and entries[name]['sha256']==item['sha256']
   else:
    assert item['kind']=='file';add_bytes(raw,name,item['mode'])
  priorPacket=nativeSpec['priorCustody']['packet'];p=pathlib.Path(priorPacket['path'])
  assert p.stat().st_size==priorPacket['bytes'] and file_sha(p)==priorPacket['sha256']
  add_file(p,'prior-heading/'+p.name)
  priorProof=nativeSpec['priorCustody']['rootProof'];p=pathlib.Path(priorProof['path'])
  assert p.stat().st_size==priorProof['bytes'] and file_sha(p)==priorProof['sha256'];add_file(p,'prior-heading/root-complete-verification-r1.json')
  priorRootClosure=nativeSpec['priorCustody']['rootProofIndependentClosure'];p=pathlib.Path(priorRootClosure['path'])
  assert p.stat().st_size==priorRootClosure['bytes'] and file_sha(p)==priorRootClosure['sha256'];add_file(p,'prior-heading/root-complete-verification-r1-independent-closure.json')
  add_bytes((json.dumps({'acceptedHeading':nativeSpec['priorCustody'],'historicalTopic':nativeSpec['historicalTopicCustody'],'historicalTopicPhases':nativeSpec['priorTopicPhases'],'nestedHistoryPolicy':'Full original accepted Heading archive includes the complete accepted Topic archive and its original compile R1/refusal R2/R3 packets and failed959-file assembly history. Preserve every member without replay or duplicate extraction.'},sort_keys=True,indent=2)+'\n').encode(),'prior-heading/history-bindings.json')
  prepare=json.loads((phase/'cache-reuse.json').read_bytes())
  pointerGroups=[('originalMetadata','oldSourcePointersAfter','oldSourcePointersUnchanged'),('acceptedHeadingMetadata','priorHeadingPointersAfter','priorHeadingPointersUnchanged')]
  for beforeField,afterField,unchangedField in pointerGroups:
   assert len(prepare[beforeField])==4 and prepare[beforeField]==actual[afterField] and actual[unchangedField]
   for name,value in prepare[beforeField].items():
    p=pathlib.Path(name)
    try:st=p.lstat()
    except FileNotFoundError:assert value is None,name
    else:
     assert value is not None and stat.S_ISREG(st.st_mode) and not p.is_symlink(),name
     assert st.st_size==value['bytes'] and file_sha(p)==value['sha256'],name
  transportNames=['source-full-package-freeze-r1-transport.json','source-full-package-freeze-r1-independent-read-transport.json','control-stage-r1/final-controller-stage-r1-transport.json','control-stage-r1/final-controller-stage-r1-independent-read-transport.json','control-stage-r2-pointer-types/final-controller-stage-r2-pointer-types-transport.json','control-stage-r2-pointer-types/final-controller-stage-r2-pointer-types-independent-read-transport.json','native-transport-r1-final/native-r1-transport.json','native-transport-r1-final/native-r1-independent-read-transport.json']
  transportBindings=[]
  for name in transportNames:
   item=next(x for x in GCP_INPUTS if x['name']==name);value=json.loads(base64.b64decode(item['base64'],validate=True))
   transportBindings.append({'member':'gcp-provenance/'+name,'bytes':item['bytes'],'sha256':item['sha256'],'schema':value['schema'],'topLevelKeys':sorted(value),'actualState':value.get('state'),'actualTransportClosure':value.get('transportClosure'),'actualRemoteSummary':value.get('remoteSummary')})
  custody={'schema':'pinkha-source-study-success-custody/1','nativeSource':CFG['source'],'controlPublicCommit':'274b1ab32af507cf737527c26b28c9318d1931a5','sourceInputs':295,'dependencyInputs':417,'supplementalInputs':6,'nativePrefix':'native-r1/','nativeMethods':actual['passedMethods'],'outcome':'PASS10','nativeExitCode':0,'nativeStarted':actual['started'],'nativeEnded':actual['ended'],'AppGrammar':actual['appGrammar'],'AppRuntimeTypecheckMountedStudyModalReaderDevice':'NOT_RUN','receipt':closed['receipt'],'log':closed['log'],'binaryManifest':closed['binaryManifest'],'binaryFiles':38,'independentClosure':{'path':str(independent),'bytes':independent.stat().st_size,'sha256':file_sha(independent)},'managedLease':closed['managedLease'],'managedLeaseFinished':managed['finished'],'allNativeAndGrammarClosed':True,'oldPointerGuardCount':8,'priorHeadingPacket':priorPacket,'historicalHeadingSourceR1NoDispatchPreserved':True,'historicalTopicCompileRefusalAndSealerFailuresPreserved':True,'sourceAndTransportPreparationFailuresPreserved':True,'archiveStrategy':'Read-only streaming from exact originals and new metadata; no original hardlinks, source/cache chmod, duplicate cache tree or extraction.'}
  add_bytes((json.dumps(custody,sort_keys=True,indent=2)+'\n').encode(),'custody.json')
  verification={'schema':'pinkha-source-study-root-verification-inputs/1','payloadPrefix':payloadPrefix,'manifest':{'member':payloadPrefix+'/manifest.json','schema':'pinkha-evidence-files/1','fileTableKey':'files','regularFields':['size','sha256','mode'],'symlinkField':'symlink'},'nativeSource':CFG['source'],'controllerPublicCommit':custody['controlPublicCommit'],
   'source':{'prefix':'source/','count':295,'gitBindings':'source-git-bindings.json','frozenManifest':'mac-preclaim/native-source-freeze-r1.json','freezeSHA256':'6c502fb2f04e2445fa695b3b8fd60c3efd6ca915a9755d5ed820f8cbe1312f2c','scopedPaths':list(nativeSpec['scopedSource']),'allowedDocsPrefix':'docs/validation/20261207-next-collected-source-study/'},
   'dependency':{'prefix':'dependency/','count':417,'gitBindings':'dependency-git-bindings.json','revision':'fc4b0aca347e6ad9f9172231b3f06d0fba184fea','modeRule':'Archive POSIX mode equals original observed filesystem mode; Git logical100644 binds executable bit, not writability.'},
   'originalContracts':{'prefix':'original-contracts/','count':6,'gitBindings':'supplemental-git-bindings.json'},
   'native':{'prefix':'native-r1/','rawReceipt':'native-r1/receipt.json','log':'native-r1/swift-test.log','binaryManifest':'native-r1/binary-manifest.json','bundlePrefix':'native-r1/PinkhaKitTests.xctest/','binaryFiles':38,'independentClosure':'native-r1/independent-readback-r1/receipt.json','managedClosure':'native-r1/managed-lease-closure.json','finishedLease':'native-r1/managed-lease-finished.json','controllerDispatch':'controllers/controller-r1-dispatch.json','expectedMethods':actual['passedMethods'],'rawFields':['source','exitCode','nativeAcceptance','startedMethods','passedMethods','sourceCount','dependencyCount','inputsUnchanged','dependencyUnchanged','configurationUnchanged','appGrammar','ownedLaunches','managedLeaseClosure','oldSourcePointersAfter','oldSourcePointersUnchanged','priorHeadingPointersAfter','priorHeadingPointersUnchanged'],'AppGrammar':custody['AppGrammar'],'AppBoundary':'App3 syntax only; full App runtime/typecheck/mounted study/modal/original reader/device NOT_RUN'},
   'oldPointers':{'cacheReuse':'native-r1/cache-reuse.json','count':8,'groups':[{'beforeField':'originalMetadata','afterReceiptField':'oldSourcePointersAfter','unchangedReceiptField':'oldSourcePointersUnchanged','count':4},{'beforeField':'acceptedHeadingMetadata','afterReceiptField':'priorHeadingPointersAfter','unchangedReceiptField':'priorHeadingPointersUnchanged','count':4}],'typeRule':'True lstat FileNotFoundError for expected absence; otherwise regular non-symlink file with exact bytes/hash.'},
   'priorHeading':{'packetMember':'prior-heading/'+pathlib.Path(priorPacket['path']).name,'packet':priorPacket,'rootProofMember':'prior-heading/root-complete-verification-r1.json','rootProof':priorProof,'rootProofIndependentClosureMember':'prior-heading/root-complete-verification-r1-independent-closure.json','rootProofIndependentClosure':priorRootClosure,'historyBindings':'prior-heading/history-bindings.json','originalInputMap':'controllers/prior-heading-hierarchy-root-verification-inputs.json','historicalTopicInputMap':'controllers/prior-topic-root-verification-inputs.json'},
   'finitePhases':{'nativeAndGrammarChildren':4,'controllerDispatch':'controllers/controller-r1-dispatch.json','historicalChildrenClosure':'native-r1/managed-lease-closure.json','independentCurrentObservation':'native-r1/independent-readback-r1/receipt.json','sourceR1':'mac-preclaim/source-full-package-freeze-r1.json','sourceR1IndependentClosure':'mac-preclaim/source-full-package-freeze-r1-independent-closure.json','controlStageR1':'mac-preclaim/final-controller-stage-r1.json','controlStageR1IndependentClosure':'mac-preclaim/final-controller-stage-r1-independent-closure.json','controlSupplementR2':'mac-preclaim/final-controller-stage-r2-pointer-types.json','controlSupplementR2IndependentClosure':'mac-preclaim/final-controller-stage-r2-pointer-types-independent-closure.json','transportFiles':['gcp-provenance/'+x for x in transportNames],'transportBindings':transportBindings}}
  add_bytes((json.dumps(verification,sort_keys=True,indent=2)+'\n').encode(),'verification-inputs.json')
  logicalBytes=sum(v['size'] for v in entries.values());assert logicalBytes<150*1024**2,logicalBytes
  r.update(status='ASSEMBLED',packet=str(packet),sourceInputs=295,dependencyInputs=417,supplementalInputs=6,payloadFiles=len(entries),logicalBytes=logicalBytes,metadataDirectory=str(meta),custody=custody)
  save();add_bytes(receiptPath.read_bytes(),'sealer-assembly-receipt.json')
  manifestValue={'schema':'pinkha-evidence-files/1','files':entries}
  manifestRaw=(json.dumps(manifestValue,sort_keys=True,indent=2)+'\n').encode();manifestPath=meta/'manifest.json'
  with manifestPath.open('xb') as f:f.write(manifestRaw)
  immutableInputs=dict(entries);immutableBindings=dict(bindings)
  with packet.open('xb') as f:
   with gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0,compresslevel=6) as gz:
    with tarfile.open(fileobj=gz,mode='w|') as archive:
     for name in sorted(immutableInputs):
      value=immutableInputs[name];p=pathlib.Path(immutableBindings[name]);info=tarfile.TarInfo(payloadPrefix+'/'+name);info.mode=value['mode'];info.uid=0;info.gid=0;info.mtime=0
      if 'symlink' in value:
       info.type=tarfile.SYMTYPE;info.linkname=value['symlink'];info.size=0;archive.addfile(info)
      else:
       info.size=value['size']
       with p.open('rb') as sourceFile:archive.addfile(info,sourceFile)
     info=tarfile.TarInfo(payloadPrefix+'/manifest.json');info.mode=0o644;info.size=len(manifestRaw);info.uid=0;info.gid=0;info.mtime=0;archive.addfile(info,io.BytesIO(manifestRaw))
  assert packet.stat().st_size+sum(p.stat().st_size for p in meta.rglob('*') if p.is_file())+receiptPath.stat().st_size<CFG['sourceBudget']
  seen=set()
  with tarfile.open(packet,'r|gz') as archive:
   for member in archive:
    assert member.name.startswith(payloadPrefix+'/');name=member.name[len(payloadPrefix)+1:];assert name not in seen;seen.add(name)
    if name=='manifest.json':
     assert member.isfile() and archive.extractfile(member).read()==manifestRaw;continue
    value=immutableInputs[name];assert member.mode==value['mode'],name
    if 'symlink' in value:assert member.issym() and member.linkname==value['symlink']
    else:
     assert member.isfile() and member.size==value['size'];digest=hashlib.sha256()
     with archive.extractfile(member) as f:
      for chunk in iter(lambda:f.read(1024*1024),b''):digest.update(chunk)
     assert digest.hexdigest()==value['sha256'],name
  assert seen==set(immutableInputs)|{'manifest.json'}
  for name,value in immutableInputs.items():
   p=pathlib.Path(immutableBindings[name]);st=p.lstat();assert stat.S_IMODE(st.st_mode)==value['mode']
   if 'symlink' in value:assert p.is_symlink() and os.readlink(p)==value['symlink']
   else:assert not p.is_symlink() and stat.S_ISREG(st.st_mode);verify_tree_file(p,value)
  for name,value in before.items():verify_tree_file(work/name,value)
  for name,value in deps.items():verify_tree_file(dep/name,value)
  assert hashlib.sha256((phase/'receipt.json').read_bytes()).hexdigest()=='a832ba040e4c660bfe6dff55a1feee09c61c5363367eb2ce83faa65d0605a438'
  r.update(status='SEALED',custodyCompleted=True,packet={'path':str(packet),'bytes':packet.stat().st_size,'sha256':file_sha(packet),'members':len(seen),'indexedFiles':len(immutableInputs),'manifestPath':payloadPrefix+'/manifest.json','manifestSHA256':hashlib.sha256(manifestRaw).hexdigest()},metadataBytes=sum(p.stat().st_size for p in meta.rglob('*') if p.is_file()),allOriginalInputsUnchanged=True,allMembersReadBack=True,allSourceAndDependencyReverified=True)
  r['custodyAllocatedBytes']=sum(p.lstat().st_blocks*512 for p in [meta,*meta.rglob('*'),packet,receiptPath])
  assert r['custodyAllocatedBytes']<CFG['sourceBudget'];save()
