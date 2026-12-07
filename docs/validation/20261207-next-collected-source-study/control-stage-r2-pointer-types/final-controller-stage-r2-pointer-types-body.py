 if r['status']=='ADMITTED':
  lock=(root/'.source-study-source-stage.lock').open('a+');fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
  parent=root/'topic-questions';accepted=root/'heading-hierarchy';destination=root/'source-study-native'
  assert destination.is_dir() and not destination.is_symlink(),'Require original exact native control directory'
  previousControlPath=pre/'final-controller-stage-r1.json';previousControlRaw=previousControlPath.read_bytes()
  assert len(previousControlRaw)==1059886 and hashlib.sha256(previousControlRaw).hexdigest()=='d6a0f7a978e7d2f5fd938ca78692bd886cf771a50c4f7c01af480d7e3ffe039c'
  previousControl=json.loads(previousControlRaw)
  assert previousControl['source']==CFG['source'] and previousControl['sourcePrepared'] is True and previousControl['allOwnedChildrenClosed'] is True and previousControl['nativeDispatched'] is False
  previousClosurePath=pre/'final-controller-stage-r1-independent-closure.json';previousClosureRaw=previousClosurePath.read_bytes()
  assert len(previousClosureRaw)==6144 and hashlib.sha256(previousClosureRaw).hexdigest()=='91aaa1eec25e63b317b4f4ca4bbf39d59bd6bd97fabea43103e410cfc258328c'
  previousClosure=json.loads(previousClosureRaw)
  assert previousClosure['status']=='PASS' and previousClosure['sourcePrepared'] is True and previousClosure['allStagedRegularFilesExact'] is True and previousClosure['allOwnedProcessesAbsent'] is True
  originalControls=previousControl['stagedControls'];assert len(originalControls)==14 and len(previousClosure['stagedFiles'])==14
  assert previousClosure['sourceReceipt']['sha256']==hashlib.sha256(previousControlRaw).hexdigest()
  assert not (destination/'mac1-source-study-r1-warm').exists() and not (destination/'mac1-source-study-r1-warm').is_symlink(),'Native phase must still be unstarted'
  r['priorControlStage']={'receipt':{'path':str(previousControlPath),'bytes':len(previousControlRaw),'sha256':hashlib.sha256(previousControlRaw).hexdigest()},'independentClosure':{'path':str(previousClosurePath),'bytes':len(previousClosureRaw),'sha256':hashlib.sha256(previousClosureRaw).hexdigest()},'all14ControlsRetained':True}
  r['originalControls']=originalControls
  freezePath=pre/'native-source-freeze-r1.json';freezeRaw=freezePath.read_bytes()
  assert hashlib.sha256(freezeRaw).hexdigest()=='6c502fb2f04e2445fa695b3b8fd60c3efd6ca915a9755d5ed820f8cbe1312f2c'
  frozen=json.loads(freezeRaw)
  assert frozen['source']==CFG['source'] and frozen['sourceCount']==295 and len(frozen['sourceManifest'])==295 and len(frozen['sourceGitBindings'])==295
  assert frozen['originalContractsCount']==6 and len(frozen['originalContracts'])==6
  assert frozen['priorTopicPointersBefore']==frozen['priorTopicPointersAfter'] and len(frozen['priorTopicPointersAfter'])==4
  pinBefore=(work/'.storage-pin').read_bytes()
  acceptedPinBefore=(accepted/'.storage-pin').read_bytes()
  acceptedPointerPaths=[accepted/'Modules/PinkhaKit/Package.swift',accepted/'Modules/PinkhaKit/Package.resolved',accepted/'.swiftpm/configuration/mirrors.json',accepted/'Modules/PinkhaKit/.swiftpm/configuration/mirrors.json']
  acceptedPointers={str(acceptedPointerPaths[0]):{'bytes':1374,'sha256':'66ec6f52a4b31f7666807fb5ecf6c69ab7d12ef5be7d678371377c88ac30d123'},str(acceptedPointerPaths[1]):{'bytes':380,'sha256':'d0b15230b4092f4042e42e4119b65b0b88219352c772ed908df33e8380c14f3e'},str(acceptedPointerPaths[2]):None,str(acceptedPointerPaths[3]):None}
  r['acceptedHeadingPointersBefore']=acceptedPointers
  r['sourceFreeze']={'path':str(freezePath),'bytes':len(freezeRaw),'sha256':hashlib.sha256(freezeRaw).hexdigest()}
  r['stagedControls']={}
  for boundary in ['before','after']:
   assert command(['git','-C',str(parent),'rev-parse','HEAD']).strip()=='c9fea61d2b88456051c58fc858280208ba6ccd18'
   assert command(['git','-C',str(parent),'status','--porcelain'])=='?? .storage-pin\n'
   assert command(['git','-C',str(accepted),'rev-parse','HEAD']).strip()=='13f560c0b66480eb959834557b87274ee84281a5'
   assert command(['git','-C',str(accepted),'status','--porcelain'])=='?? .storage-pin\n'
   assert (accepted/'.storage-pin').read_bytes()==acceptedPinBefore
   assert command(['git','-C',str(work),'rev-parse','HEAD']).strip()==CFG['source']
   assert command(['git','-C',str(work),'status','--porcelain'])=='?? .storage-pin\n'
   assert (work/'.storage-pin').read_bytes()==pinBefore
   package=work/'Modules/PinkhaKit'
   observed={str(p.relative_to(work)) for p in package.rglob('*') if (p.is_file() or p.is_symlink()) and '.build' not in p.parts and '.swiftpm' not in p.parts}
   observed.update(frozen['grammarPaths'])
   assert observed==set(frozen['sourceManifest']),{'missing':sorted(set(frozen['sourceManifest'])-observed),'extra':sorted(observed-set(frozen['sourceManifest']))}
   for name,value in frozen['sourceManifest'].items():
    p=work/name;binding=frozen['sourceGitBindings'][name];st=p.lstat()
    literal=os.readlink(p).encode() if p.is_symlink() else p.read_bytes()
    assert (st.st_mode&0o777)==binding['filesystemMode'] and len(literal)==binding['literalBytes'] and hashlib.sha256(literal).hexdigest()==binding['literalSHA256'],name
    if binding['gitMode']=='120000':assert p.is_symlink() and os.readlink(p)==binding['linkTarget'],name
    else:assert not p.is_symlink() and stat.S_ISREG(st.st_mode) and bool(st.st_mode&0o111)==(binding['gitMode']=='100755'),name
    assert hashlib.sha1(b'blob '+str(len(literal)).encode()+b'\0'+literal).hexdigest()==binding['gitBlob'],name
    assert p.stat().st_size==value['size'] and hashlib.sha256(p.read_bytes()).hexdigest()==value['sha256'],name
   for name,value in frozen['originalContracts'].items():
    p=pathlib.Path(value['path']);raw=p.read_bytes()
    assert not p.is_symlink() and stat.S_ISREG(p.lstat().st_mode) and len(raw)==value['bytes'] and hashlib.sha256(raw).hexdigest()==value['sha256'],name
   for name,value in frozen['priorTopicPointersAfter'].items():
    p=pathlib.Path(name)
    if value is None:assert not p.exists() and not p.is_symlink(),name
    else:assert p.stat().st_size==value['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==value['sha256'],name
   actualAcceptedPointers={}
   for name,value in acceptedPointers.items():
    p=pathlib.Path(name)
    if value is None:assert not p.exists() and not p.is_symlink(),name;actualAcceptedPointers[name]=None
    else:
     assert not p.is_symlink() and stat.S_ISREG(p.lstat().st_mode),name
     actualAcceptedPointers[name]={'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
     assert actualAcceptedPointers[name]==value,name
   r['acceptedHeadingPointers'+boundary.title()]=actualAcceptedPointers
   for name,item in originalControls.items():
    target=destination/name
    assert str(target)==item['path'] and not target.is_symlink() and stat.S_ISREG(target.lstat().st_mode),name
    raw=target.read_bytes();assert len(raw)==item['bytes'] and hashlib.sha256(raw).hexdigest()==item['sha256'],name
   expectedControlFiles=set(originalControls)
   if boundary=='after':expectedControlFiles.update(item['name'] for item in CONTROL_FILES)
   expectedNodes=set(expectedControlFiles)
   for name in expectedControlFiles:
    ancestor=pathlib.PurePosixPath(name).parent
    while str(ancestor)!='.':expectedNodes.add(str(ancestor));ancestor=ancestor.parent
   actualNodes={str(path.relative_to(destination)) for path in destination.rglob('*')}
   assert actualNodes==expectedNodes,{'unexpectedControlNodes':sorted(actualNodes-expectedNodes),'missingControlNodes':sorted(expectedNodes-actualNodes)}
   r['controlMembership'+boundary.title()]={'originalFiles':14,'expectedFiles':len(expectedControlFiles),'nodes':len(expectedNodes),'exact':True}
   assert hashlib.sha256(freezePath.read_bytes()).hexdigest()==r['sourceFreeze']['sha256']
   r['sourceChecks'+boundary.title()]={'sourceCount':295,'originalContractsCount':6,'priorTopicPointers':4,'priorHeadingPointers':4,'allBytesTypesModesAndGitBlobsExact':True}
   if boundary=='before':
    assert not set(originalControls).intersection(item['name'] for item in CONTROL_FILES),'Refuse any original control overwrite'
    for item in CONTROL_FILES:
     name=item['name'];assert pathlib.PurePosixPath(name).name==name
     raw=item['content'].encode();assert len(raw)==item['bytes'] and hashlib.sha256(raw).hexdigest()==item['sha256'],name
     target=destination/name
     assert not target.exists() and not target.is_symlink(),name
     with target.open('xb') as f:f.write(raw)
     r['stagedControls'][name]={'path':str(target),'bytes':len(raw),'sha256':item['sha256']}
    assert sum(x['bytes'] for x in r['stagedControls'].values())<CFG['sourceBudget']
   for name,item in r['stagedControls'].items():
    target=destination/name
    assert not target.is_symlink() and stat.S_ISREG(target.lstat().st_mode)
    assert target.stat().st_size==item['bytes'] and hashlib.sha256(target.read_bytes()).hexdigest()==item['sha256'],name
   save()
  r.update(sourcePrepared=True,status='SOURCE_PREPARED',sourceCount=295,sourceBytes=frozen['sourceBytes'],workspace=str(work),sourceOnly=True,
   originalContractsCount=6,oldPointersUnchanged=True,acceptedHeadingPointersUnchanged=True,existingPhysicalSourceUnchanged=True,nativeControlDirectory=str(destination),controllerExecuted=False,prior14ControlsUnchanged=True,controlStageScope='CREATE_ONLY_POINTER_GUARD_SUPPLEMENT')
