 if r['status']=='ADMITTED':
  nativeLock=(root/'.research-native.lock').open('a+');fcntl.flock(nativeLock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
  lock=(root/'.excerpt-find-source-stage.lock').open('a+');fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
  parent=root/'source-study';destination=root/'excerpt-find-native'
  assert not os.path.lexists(destination),'Refuse existing native control directory, including dangling link'
  phaseBindings={
   'sourcePhase':{'path':str(pre/'source-full-package-freeze-r1.json'),'bytes':1341415,'sha256':'8b864c947fd343d0e61a2b67e2ed81ed5cd5374150ae02e6a2d708adc271481b'},
   'sourceClosure':{'path':str(pre/'source-full-package-freeze-r1-independent-closure.json'),'bytes':13354,'sha256':'2b039f347c1b011c82c890b27c827c0a62cc82407999bf81f3779d3ec90dd8fd'},
   'sourceFreeze':{'path':str(pre/'native-source-freeze-r1.json'),'bytes':185128,'sha256':'d2df91339613536217189190ea16f051c4baa1701091fdef885bbd5613bff35e'}}
  phaseValues={}
  for label,item in phaseBindings.items():
   p=pathlib.Path(item['path']);st=p.lstat();raw=p.read_bytes()
   assert stat.S_ISREG(st.st_mode) and not p.is_symlink() and len(raw)==st.st_size==item['bytes'] and hashlib.sha256(raw).hexdigest()==item['sha256'],label
   phaseValues[label]=json.loads(raw)
  priorPhase=phaseValues['sourcePhase'];priorClosure=phaseValues['sourceClosure'];frozen=phaseValues['sourceFreeze']
  assert priorPhase['status']=='SOURCE_PREPARED' and priorPhase['sourcePrepared'] is True and priorPhase['allOwnedChildrenClosed'] is True
  assert priorPhase['source']==CFG['source'] and len(priorPhase['steps'])==23 and priorPhase['sourceCount']==298
  assert priorClosure['schema']=='pinkha-excerpt-find-full-package-independent-closure/1' and priorClosure['source']==CFG['source']
  assert priorClosure['allCurrentNumericObservationsAbsent'] is True and priorClosure['historicalAll23ChildrenClosed'] is True and priorClosure['allSourceAndContractBytesReverified'] is True
  assert priorClosure['sourceInputs']==298 and priorClosure['originalContracts']==6 and priorClosure['oldPointersUnchanged'] is True
  assert priorClosure['receipt']==phaseBindings['sourcePhase'] and priorClosure['sourceFreeze']==phaseBindings['sourceFreeze']
  assert frozen['schema']=='pinkha-excerpt-find-native-source-freeze/1' and frozen['source']==CFG['source'] and frozen['sourceCount']==298
  assert len(frozen['sourceManifest'])==len(frozen['sourceGitBindings'])==298 and frozen['sourceBytes']==3484852
  assert frozen['originalContractsCount']==len(frozen['originalContracts'])==6 and frozen['grammarPaths']==CFG['apps']
  assert frozen['priorSourceStudyPointersBefore']==frozen['priorSourceStudyPointersAfter'] and len(frozen['priorSourceStudyPointersAfter'])==4
  assert set(frozen['sourceManifest'])=={item['path'] for item in CFG['trackedInputs']} and set(frozen['originalContracts'])==set(CFG['contracts'])
  r['priorSourceBindings']=phaseBindings;r['sourceFreeze']=phaseBindings['sourceFreeze'];r['stagedControls']={}
  pins={
   'parent':{'path':str(parent/'.storage-pin'),'bytes':426,'sha256':'f5077d635dbe0f53b0039f992f41530f006044587b87dbb80a261b1e5fafb65e'},
   'workspace':{'path':str(work/'.storage-pin'),'bytes':433,'sha256':'43761d81cbb40922b4534c493581725fd0966f3ec7c15b903eb50cb1f8ced189'}}
  for boundary in ['before','after']:
   observedGit={
    'parent':{'head':command(['git','-C',str(parent),'rev-parse','HEAD']).strip(),'status':command(['git','-C',str(parent),'status','--porcelain'])},
    'workspace':{'head':command(['git','-C',str(work),'rev-parse','HEAD']).strip(),'status':command(['git','-C',str(work),'status','--porcelain'])}}
   assert observedGit=={'parent':{'head':'22302a3bc44717d13f1d65f14658fd886d0a40a8','status':'?? .storage-pin\n'},'workspace':{'head':CFG['source'],'status':'?? .storage-pin\n'}}
   r['git'+boundary.title()]=observedGit
   observedPins={}
   for label,item in pins.items():
    p=pathlib.Path(item['path']);st=p.lstat();raw=p.read_bytes()
    assert stat.S_ISREG(st.st_mode) and not p.is_symlink() and len(raw)==st.st_size==item['bytes'] and hashlib.sha256(raw).hexdigest()==item['sha256'],label
    observedPins[label]={**item,'mode':stat.S_IMODE(st.st_mode)}
   r['pins'+boundary.title()]=observedPins
   package=work/'Modules/PinkhaKit'
   observed={str(p.relative_to(work)) for p in package.rglob('*') if (p.is_file() or p.is_symlink()) and '.build' not in p.parts and '.swiftpm' not in p.parts}
   observed.update(frozen['grammarPaths'])
   assert observed==set(frozen['sourceManifest']),{'missing':sorted(set(frozen['sourceManifest'])-observed),'extra':sorted(observed-set(frozen['sourceManifest']))}
   for name,value in frozen['sourceManifest'].items():
    p=work/name;binding=frozen['sourceGitBindings'][name];st=p.lstat()
    literal=os.readlink(p).encode() if p.is_symlink() else p.read_bytes()
    assert stat.S_IMODE(st.st_mode)==binding['filesystemMode'] and len(literal)==binding['literalBytes'] and hashlib.sha256(literal).hexdigest()==binding['literalSHA256'],name
    if binding['gitMode']=='120000':assert p.is_symlink() and os.readlink(p)==binding['linkTarget'],name
    else:assert not p.is_symlink() and stat.S_ISREG(st.st_mode) and bool(st.st_mode&0o111)==(binding['gitMode']=='100755'),name
    assert hashlib.sha1(b'blob '+str(len(literal)).encode()+b'\0'+literal).hexdigest()==binding['gitBlob'],name
    assert p.stat().st_size==value['size'] and hashlib.sha256(p.read_bytes()).hexdigest()==value['sha256'],name
   contractModes={}
   for name,value in frozen['originalContracts'].items():
    p=pathlib.Path(value['path']);st=p.lstat();raw=p.read_bytes();expected=CFG['contracts'][name]
    assert stat.S_ISREG(st.st_mode) and not p.is_symlink() and len(raw)==st.st_size==value['bytes']==expected['bytes'],name
    assert hashlib.sha256(raw).hexdigest()==value['sha256']==expected['sha256'] and value['ref']==expected['ref'],name
    assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==value['gitBlob']==expected['gitBlob'],name
    contractModes[name]=stat.S_IMODE(st.st_mode)
   r['contractModes'+boundary.title()]=contractModes
   observedPointers={}
   for name,value in frozen['priorSourceStudyPointersAfter'].items():
    p=pathlib.Path(name)
    try:st=p.lstat()
    except FileNotFoundError:st=None
    if value is None:
     assert st is None,{'unexpectedPointer':name,'mode':None if st is None else st.st_mode}
     observedPointers[name]=None
    else:
     assert st is not None and stat.S_ISREG(st.st_mode) and not p.is_symlink(),{'unexpectedPointerType':name}
     raw=p.read_bytes();assert len(raw)==st.st_size==value['bytes'] and hashlib.sha256(raw).hexdigest()==value['sha256'],name
     observedPointers[name]={'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
   assert observedPointers==frozen['priorSourceStudyPointersAfter'] and len(observedPointers)==4
   r['priorSourceStudyPointers'+boundary.title()]=observedPointers
   for label,item in phaseBindings.items():
    p=pathlib.Path(item['path']);st=p.lstat();raw=p.read_bytes()
    assert stat.S_ISREG(st.st_mode) and not p.is_symlink() and len(raw)==st.st_size==item['bytes'] and hashlib.sha256(raw).hexdigest()==item['sha256'],label
   r['sourceChecks'+boundary.title()]={'sourceCount':298,'originalContractsCount':6,'priorSourceStudyPointers':4,'allBytesTypesModesAndGitBlobsExact':True}
   if boundary=='before':
    destination.mkdir(exist_ok=False)
    assert len(CONTROL_FILES)==2 and {item['name'] for item in CONTROL_FILES}=={'run-excerpt-find10-mac1-r1.py','native-spec-r2-compact-admission.json'}
    for item in CONTROL_FILES:
     name=item['name'];assert pathlib.PurePosixPath(name).name==name
     raw=item['content'].encode('utf-8');assert len(raw)==item['bytes'] and hashlib.sha256(raw).hexdigest()==item['sha256'],name
     assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==item['gitBlob'],name
     target=destination/name
     with target.open('xb') as f:f.write(raw)
     r['stagedControls'][name]={'path':str(target),'bytes':len(raw),'sha256':item['sha256'],'mode':stat.S_IMODE(target.lstat().st_mode)}
    controlCopies=[(helper,destination/'canonical-phase-accounting-r2.py','77ffe2813a58313da5620b0a7681f3547275751c8256cd0a97235bc240a3c5d6')]
    proofRoot=destination/'canonical-phase-proof-inputs';proofRoot.mkdir(exist_ok=False)
    for name,sha in [('legacy-native03-current-closure.json','736b12c745016f95dfab3ec91c0d23b5861fd6a53a745a2a668fbf5db3e7ed02'),('legacy-primary.json','e7bf5b30044e114eae4efb441f86daa0adecd12a3ee721030c661b9f405e4448'),('root-cold-r4-receipt.json','5e74175d5a92828b1b988b3cc2b7d06807564d0d457ab43d10fc930c434a6415')]:
     controlCopies.append((root/'document-comparison-native/canonical-phase-proof-inputs'/name,proofRoot/name,sha))
    for sourcePath,target,sha in controlCopies:
     st=sourcePath.lstat();raw=sourcePath.read_bytes()
     assert stat.S_ISREG(st.st_mode) and not sourcePath.is_symlink() and len(raw)==st.st_size and hashlib.sha256(raw).hexdigest()==sha
     with target.open('xb') as f:f.write(raw)
     r['stagedControls'][str(target.relative_to(destination))]={'path':str(target),'bytes':len(raw),'sha256':sha,'mode':stat.S_IMODE(target.lstat().st_mode)}
    assert len(r['stagedControls'])==6 and sum(x['bytes'] for x in r['stagedControls'].values())<CFG['sourceBudget']
   observedControlNodes={str(p.relative_to(destination)) for p in destination.rglob('*')}
   assert observedControlNodes==set(r['stagedControls'])|{'canonical-phase-proof-inputs'}
   assert not destination.is_symlink() and stat.S_ISDIR(destination.lstat().st_mode)
   assert not (destination/'canonical-phase-proof-inputs').is_symlink() and stat.S_ISDIR((destination/'canonical-phase-proof-inputs').lstat().st_mode)
   for name,item in r['stagedControls'].items():
    target=destination/name;st=target.lstat();raw=target.read_bytes()
    assert not target.is_symlink() and stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==item['mode']
    assert len(raw)==st.st_size==item['bytes'] and hashlib.sha256(raw).hexdigest()==item['sha256'],name
   save()
  assert r['gitBefore']==r['gitAfter'] and r['pinsBefore']==r['pinsAfter'] and r['contractModesBefore']==r['contractModesAfter']
  r.update(sourcePrepared=True,status='SOURCE_PREPARED',sourceCount=298,sourceBytes=frozen['sourceBytes'],workspace=str(work),sourceOnly=True,
   originalContractsCount=6,oldPointersUnchanged=True,existingPhysicalSourceUnchanged=True,nativeControlDirectory=str(destination),controllerExecuted=False,
   stagedFileCount=6,stagedNodeCount=8,stagedControlBytes=sum(x['bytes'] for x in r['stagedControls'].values()))
