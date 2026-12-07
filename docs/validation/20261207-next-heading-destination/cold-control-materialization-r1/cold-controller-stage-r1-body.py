 if r['status']=='ADMITTED':
  nativeLock=(root/'.research-native.lock').open('a+');fcntl.flock(nativeLock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
  lock=(root/'.heading-destination-source-stage.lock').open('a+');fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
  parent=root/'excerpt-find';nativeRoot=root/'heading-destination-native';destination=nativeRoot/'cold-r1-control-inputs'
  nativeRootStat=nativeRoot.lstat()
  assert stat.S_ISDIR(nativeRootStat.st_mode) and not nativeRoot.is_symlink() and nativeRoot.resolve()==nativeRoot and nativeRootStat.st_uid==os.getuid()
  newSiblingNames={'run-heading-destination10-mac1-cold-r1.py','native-spec-cold-r1.json'}
  newTopNames=newSiblingNames|{destination.name}
  assert all(not os.path.lexists(nativeRoot/name) for name in newTopNames),'Refuse existing cold controls, including dangling links'
  assert not os.path.lexists(nativeRoot/'mac1-heading-destination-cold-r1'),'Cold runtime phase must remain absent during source staging'
  assert len(CONTROL_FILES)==21 and len({item['name'] for item in CONTROL_FILES})==21
  assert {item['name'] for item in CONTROL_FILES}==EXPECTED_COLD_PAYLOAD_NAMES
  assert sum(item['bytes'] for item in CONTROL_FILES)<CFG['sourceBudget']//4
  for item in CONTROL_FILES:
   relative=pathlib.PurePosixPath(item['name'])
   assert not relative.is_absolute() and '..' not in relative.parts and (str(relative) in newSiblingNames or relative.parent==pathlib.PurePosixPath(destination.name))
   raw=base64.b64decode(item['contentBase64'],validate=True)
   assert len(raw)==item['bytes'] and hashlib.sha256(raw).hexdigest()==item['sha256']
   assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==item['gitBlob'] and item['mode']==0o644
  nativeGrantItem=next(item for item in CONTROL_FILES if item['name']==destination.name+'/root-one-cold-native-allocation-r1.json')
  assert nativeGrantItem['sha256']==COLD_NATIVE_GRANT_SHA256 and nativeGrantItem['bytes']<=65536
  originalStagePath=pre/'final-controller-stage-r1.json';originalStageStat=originalStagePath.lstat();originalStageRaw=originalStagePath.read_bytes()
  assert stat.S_ISREG(originalStageStat.st_mode) and not originalStagePath.is_symlink()
  assert len(originalStageRaw)==originalStageStat.st_size==1326491 and hashlib.sha256(originalStageRaw).hexdigest()=='0f38569ebe1d5d77329f0369105fb1cf5cfe8fbed8d1292abddcc47aa45a8a2b'
  originalStage=json.loads(originalStageRaw)
  assert originalStage['status']=='SOURCE_PREPARED' and originalStage['sourcePrepared'] is True and originalStage['allOwnedChildrenClosed'] is True
  assert originalStage['source']==CFG['source'] and len(originalStage['steps'])==10 and originalStage['stagedFileCount']==6
  assert set(originalStage['stagedControls'])=={item['name'] for item in ORIGINAL_SIX_CONTROLS}
  r['priorControlStage']={'path':str(originalStagePath),'bytes':len(originalStageRaw),'sha256':hashlib.sha256(originalStageRaw).hexdigest()}
  r['rootStageGrantSHA256']=ROOT_STAGE_GRANT_SHA256;r['coldNativeGrantSHA256']=COLD_NATIVE_GRANT_SHA256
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
   priorControlNodes={};priorControlLogical=0;priorControlStack=[nativeRoot]
   while priorControlStack:
    target=priorControlStack.pop();relative=str(target.relative_to(nativeRoot))
    if relative!='.' and pathlib.PurePosixPath(relative).parts[0] in newTopNames:continue
    assert len(priorControlNodes)<4096 and time.monotonic()<SOURCE_DEADLINE,'Bounded preserved control inventory'
    st=target.lstat()
    item={'device':st.st_dev,'inode':st.st_ino,'mode':stat.S_IMODE(st.st_mode),'uid':st.st_uid,'gid':st.st_gid}
    if relative!='.':item['mtimeNs']=st.st_mtime_ns
    if stat.S_ISLNK(st.st_mode):
     item.update(type='symlink',linkTarget=os.readlink(target))
    elif stat.S_ISDIR(st.st_mode):
     item['type']='directory'
     with os.scandir(target) as entries:children=[pathlib.Path(entry.path) for entry in entries]
     priorControlStack.extend(sorted(children,reverse=True))
    elif stat.S_ISREG(st.st_mode):
     assert st.st_size<=8*1024**2,'Preserved control member read cap'
     raw=target.read_bytes();after=target.lstat()
     assert (after.st_dev,after.st_ino,after.st_mode,after.st_uid,after.st_gid,after.st_size,after.st_mtime_ns)==(st.st_dev,st.st_ino,st.st_mode,st.st_uid,st.st_gid,st.st_size,st.st_mtime_ns)
     assert len(raw)==st.st_size
     priorControlLogical+=len(raw);assert priorControlLogical<=32*1024**2,'Preserved control logical-input cap'
     item.update(type='file',bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
    else:raise AssertionError('Unsupported existing control node: '+relative)
    priorControlNodes[relative]=item
   for expected in ORIGINAL_SIX_CONTROLS:
    actual=priorControlNodes[expected['name']]
    assert actual['type']=='file' and all(actual[k]==expected[k] for k in ['bytes','sha256','mode']),expected['name']
   warmPhase=nativeRoot/'mac1-heading-destination-r1-warm';warmStat=warmPhase.lstat()
   assert stat.S_ISDIR(warmStat.st_mode) and not warmPhase.is_symlink() and list(warmPhase.iterdir())==[]
   assert (warmStat.st_dev,warmStat.st_ino,stat.S_IMODE(warmStat.st_mode),warmStat.st_uid,warmStat.st_gid)==(16777232,126284849,0o755,501,20),'Retain original empty refusal phase identity'
   assert not os.path.lexists(nativeRoot/'mac1-heading-destination-cold-r1')
   r['existingNativeControlNodes'+boundary.title()]=priorControlNodes
   r['existingNativeControlBytes'+boundary.title()]=priorControlLogical
   if boundary=='after':
    assert r['existingNativeControlNodesBefore']==priorControlNodes,'All old native-root nodes must remain exact; only root directory mtime is excluded for new direct children'
    assert r['existingNativeControlBytesBefore']==priorControlLogical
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
   originalStageStatNow=originalStagePath.lstat();originalStageRawNow=originalStagePath.read_bytes()
   assert stat.S_ISREG(originalStageStatNow.st_mode) and not originalStagePath.is_symlink() and originalStageRawNow==originalStageRaw
   assert (originalStageStatNow.st_dev,originalStageStatNow.st_ino,originalStageStatNow.st_mode,originalStageStatNow.st_uid,originalStageStatNow.st_gid,originalStageStatNow.st_mtime_ns)==(originalStageStat.st_dev,originalStageStat.st_ino,originalStageStat.st_mode,originalStageStat.st_uid,originalStageStat.st_gid,originalStageStat.st_mtime_ns)
   if boundary=='before':
    destination.mkdir(mode=0o700,exist_ok=False)
    for item in CONTROL_FILES:
     raw=base64.b64decode(item['contentBase64'],validate=True);target=nativeRoot/item['name']
     assert not os.path.lexists(target)
     with target.open('xb') as f:
      f.write(raw);f.flush();os.fchmod(f.fileno(),item['mode'])
     st=target.lstat()
     r['stagedControls'][item['name']]={'path':str(target),'bytes':len(raw),'sha256':item['sha256'],'gitBlob':item['gitBlob'],'mode':stat.S_IMODE(st.st_mode),'device':st.st_dev,'inode':st.st_ino,'mtimeNs':st.st_mtime_ns}
    assert len(r['stagedControls'])==21 and sum(x['bytes'] for x in r['stagedControls'].values())<CFG['sourceBudget']//4
   assert not destination.is_symlink() and stat.S_ISDIR(destination.lstat().st_mode) and stat.S_IMODE(destination.lstat().st_mode)==0o700
   observedControlNodes={str(p.relative_to(nativeRoot)) for p in destination.iterdir()}|newSiblingNames
   assert observedControlNodes==set(r['stagedControls'])
   for name,item in r['stagedControls'].items():
    target=nativeRoot/name;st=target.lstat();raw=target.read_bytes()
    assert not target.is_symlink() and stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==item['mode']
    assert (st.st_dev,st.st_ino,st.st_mtime_ns)==(item['device'],item['inode'],item['mtimeNs'])
    assert len(raw)==st.st_size==item['bytes'] and hashlib.sha256(raw).hexdigest()==item['sha256'],name
    assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==item['gitBlob'],name
   save()
  assert r['gitBefore']==r['gitAfter'] and r['pinsBefore']==r['pinsAfter'] and r['contractModesBefore']==r['contractModesAfter']
  r.update(sourcePrepared=True,status='SOURCE_PREPARED',sourceCount=301,sourceBytes=frozen['sourceBytes'],workspace=str(work),sourceOnly=True,
   originalContractsCount=13,oldPointersUnchanged=True,existingPhysicalSourceUnchanged=True,nativeControlDirectory=str(destination),controllerExecuted=False,
   stagedFileCount=21,stagedNodeCount=22,stagedControlBytes=sum(x['bytes'] for x in r['stagedControls'].values()),
   allExistingNativeControlNodesUnchanged=True,oldWarmRefusalPhaseUnchanged=True,coldRuntimePhaseCreated=False,
   futureNativeRequiresIndependentStageClosure=True)
