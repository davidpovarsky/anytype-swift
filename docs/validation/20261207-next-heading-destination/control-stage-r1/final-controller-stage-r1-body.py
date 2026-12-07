 if r['status']=='ADMITTED':
  nativeLock=(root/'.research-native.lock').open('a+');fcntl.flock(nativeLock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
  lock=(root/'.heading-destination-source-stage.lock').open('a+');fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
  parent=root/'excerpt-find';destination=root/'heading-destination-native'
  assert not os.path.lexists(destination),'Refuse existing native control directory, including dangling link'
  phaseBindings={
   'sourcePhase':{'path':str(pre/'source-full-package-freeze-r2.json'),'bytes':1736604,'sha256':'cf92ac87943e1aaa169f44d99c0408a30cce4e0f717676cd08953b0991fce11a'},
   'sourceClosure':{'path':str(pre/'source-full-package-freeze-r2-independent-closure.json'),'bytes':16876,'sha256':'6683e61d2a64f295ff68d12c5e3f307d6348fa1b479c8f3508b5174a47b38173'},
   'sourceFreeze':{'path':str(pre/'native-source-freeze-r2.json'),'bytes':190731,'sha256':'3b017810e1c239ba809f02fbb2ac38052d14d9deecc863618609682282c871eb'}}
  phaseValues={}
  for label,item in phaseBindings.items():
   p=pathlib.Path(item['path']);st=p.lstat();raw=p.read_bytes()
   assert stat.S_ISREG(st.st_mode) and not p.is_symlink() and len(raw)==st.st_size==item['bytes'] and hashlib.sha256(raw).hexdigest()==item['sha256'],label
   phaseValues[label]=json.loads(raw)
  priorPhase=phaseValues['sourcePhase'];priorClosure=phaseValues['sourceClosure'];frozen=phaseValues['sourceFreeze']
  assert priorPhase['status']=='SOURCE_PREPARED' and priorPhase['sourcePrepared'] is True and priorPhase['allOwnedChildrenClosed'] is True
  assert priorPhase['source']==CFG['source'] and len(priorPhase['steps'])==30 and priorPhase['sourceCount']==301
  assert priorClosure['schema']=='pinkha-heading-destination-full-package-independent-closure/1' and priorClosure['source']==CFG['source']
  assert priorClosure['allCurrentNumericObservationsAbsent'] is True and priorClosure['historicalAll30ChildrenClosed'] is True and priorClosure['allSourceAndContractBytesReverified'] is True
  assert priorClosure['sourceInputs']==301 and priorClosure['originalContracts']==13 and priorClosure['oldPointersUnchanged'] is True
  assert priorClosure['receipt']==phaseBindings['sourcePhase'] and priorClosure['sourceFreeze']==phaseBindings['sourceFreeze']
  assert frozen['schema']=='pinkha-heading-destination-native-source-freeze/1' and frozen['source']==CFG['source'] and frozen['sourceCount']==301
  assert len(frozen['sourceManifest'])==len(frozen['sourceGitBindings'])==301 and frozen['sourceBytes']==3628921
  assert frozen['originalContractsCount']==len(frozen['originalContracts'])==13 and frozen['grammarPaths']==CFG['apps']
  assert frozen['priorExcerptFindPointersBefore']==frozen['priorExcerptFindPointersAfter'] and len(frozen['priorExcerptFindPointersAfter'])==4
  assert set(frozen['sourceManifest'])=={item['path'] for item in CFG['trackedInputs']} and set(frozen['originalContracts'])==set(CFG['contracts'])
  r['priorSourceBindings']=phaseBindings;r['sourceFreeze']=phaseBindings['sourceFreeze'];r['stagedControls']={}
  pins={
   'parent':{'path':str(parent/'.storage-pin'),'bytes':433,'sha256':'43761d81cbb40922b4534c493581725fd0966f3ec7c15b903eb50cb1f8ced189'},
   'workspace':{'path':str(work/'.storage-pin'),'bytes':449,'sha256':'bd94bd161729cec4b6b8bab3e35ce56e279f12930742bd2bd741d6d7c82ac671'}}
  for boundary in ['before','after']:
   observedGit={
    'parent':{'head':command(['git','-C',str(parent),'rev-parse','HEAD']).strip(),'status':command(['git','-C',str(parent),'status','--porcelain'])},
    'workspace':{'head':command(['git','-C',str(work),'rev-parse','HEAD']).strip(),'status':command(['git','-C',str(work),'status','--porcelain'])}}
   assert observedGit=={'parent':{'head':'307b962d3c1e3dcd0543b8fdbd61b6147735f366','status':'?? .storage-pin\n'},'workspace':{'head':CFG['source'],'status':'?? .storage-pin\n'}}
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
   for name,value in frozen['priorExcerptFindPointersAfter'].items():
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
   assert observedPointers==frozen['priorExcerptFindPointersAfter'] and len(observedPointers)==4
   r['priorExcerptFindPointers'+boundary.title()]=observedPointers
   for label,item in phaseBindings.items():
    p=pathlib.Path(item['path']);st=p.lstat();raw=p.read_bytes()
    assert stat.S_ISREG(st.st_mode) and not p.is_symlink() and len(raw)==st.st_size==item['bytes'] and hashlib.sha256(raw).hexdigest()==item['sha256'],label
   r['sourceChecks'+boundary.title()]={'sourceCount':301,'originalContractsCount':13,'priorExcerptFindPointers':4,'allBytesTypesModesAndGitBlobsExact':True}
   if boundary=='before':
    destination.mkdir(exist_ok=False)
    assert len(CONTROL_FILES)==2 and {item['name'] for item in CONTROL_FILES}=={'run-heading-destination10-mac1-r1.py','native-spec-r1.json'}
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
  r.update(sourcePrepared=True,status='SOURCE_PREPARED',sourceCount=301,sourceBytes=frozen['sourceBytes'],workspace=str(work),sourceOnly=True,
   originalContractsCount=13,oldPointersUnchanged=True,existingPhysicalSourceUnchanged=True,nativeControlDirectory=str(destination),controllerExecuted=False,
   stagedFileCount=6,stagedNodeCount=8,stagedControlBytes=sum(x['bytes'] for x in r['stagedControls'].values()))
