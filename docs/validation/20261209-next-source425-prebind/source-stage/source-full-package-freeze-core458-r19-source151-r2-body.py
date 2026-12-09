 if r['status']=='ADMITTED':
  nativeLock=(root/'.research-native.lock').open('a+');fcntl.flock(nativeLock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
  lock=(root/'.research-study-core112-source-stage.lock').open('a+');fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
  parent=root/'excerpt-find'
  r['parentBefore']={'head':command(['git','-C',str(parent),'rev-parse','HEAD']).strip(),'status':command(['git','-C',str(parent),'status','--porcelain'])}
  assert r['parentBefore']=={'head':'307b962d3c1e3dcd0543b8fdbd61b6147735f366','status':'?? .storage-pin\n'}
  parentPin=parent/'.storage-pin';pinStat=parentPin.lstat();pinRaw=parentPin.read_bytes()
  assert stat.S_ISREG(pinStat.st_mode) and not parentPin.is_symlink() and stat.S_IMODE(pinStat.st_mode)==0o644
  assert len(pinRaw)==433 and hashlib.sha256(pinRaw).hexdigest()=='43761d81cbb40922b4534c493581725fd0966f3ec7c15b903eb50cb1f8ced189'
  r['parentPinBefore']={'bytes':len(pinRaw),'sha256':hashlib.sha256(pinRaw).hexdigest(),'mode':stat.S_IMODE(pinStat.st_mode)}
  assert command(['git','-C',str(parent),'config','--get','extensions.worktreeConfig']).strip()=='true'
  oldPointers=[parent/'Modules/PinkhaKit/Package.swift',parent/'Modules/PinkhaKit/Package.resolved',parent/'.swiftpm/configuration/mirrors.json',parent/'Modules/PinkhaKit/.swiftpm/configuration/mirrors.json']
  pointerBefore={}
  for p in oldPointers:
   try:st=p.lstat()
   except FileNotFoundError:
    pointerBefore[str(p)]=None
    continue
   assert stat.S_ISREG(st.st_mode) and not p.is_symlink(),{'unexpectedPointerType':str(p),'mode':st.st_mode}
   raw=p.read_bytes();assert len(raw)==st.st_size
   pointerBefore[str(p)]={'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
  expectedPointers={
   str(parent/'Modules/PinkhaKit/Package.swift'):{'bytes':1374,'sha256':'66ec6f52a4b31f7666807fb5ecf6c69ab7d12ef5be7d678371377c88ac30d123'},
   str(parent/'Modules/PinkhaKit/Package.resolved'):{'bytes':380,'sha256':'d0b15230b4092f4042e42e4119b65b0b88219352c772ed908df33e8380c14f3e'},
   str(parent/'.swiftpm/configuration/mirrors.json'):None,
   str(parent/'Modules/PinkhaKit/.swiftpm/configuration/mirrors.json'):None}
  assert pointerBefore==expectedPointers and len(pointerBefore)==4
  command(['git','-C',str(parent),'-c','gc.auto=0','fetch','--no-tags','--filter=blob:none','origin',CFG['source']],timeout=45)
  assert command(['git','-C',str(parent),'rev-parse','FETCH_HEAD']).strip()==CFG['source']
  command(['git','-C',str(parent),'worktree','add','--no-checkout','-b',CFG['localBranch'],str(work),CFG['source']],timeout=30)
  patterns=['/AGENTS.md','/Modules/PinkhaKit/','/docs/architecture/UPSTREAM_INTEGRITY_POLICY.md','/docs/ai-team/TEAM.md','/docs/ai-team/PROJECT_ASSIGNMENTS.md','/docs/ai-team/ASANA_POLICY.md']
  patterns+=['/'+name for name in CFG['apps']]
  command(['git','-C',str(work),'sparse-checkout','init','--no-cone'])
  command(['git','-C',str(work),'sparse-checkout','set','--no-cone','--stdin'],timeout=60,input='\n'.join(patterns)+'\n')
  command(['git','-C',str(work),'checkout',CFG['localBranch']],timeout=35)
  assert command(['git','-C',str(work),'rev-parse','HEAD']).strip()==CFG['source']
  assert command(['git','-C',str(work),'status','--porcelain'])==''
  actual={}
  for name,value in CFG['expected'].items():
   p=work/name;raw=p.read_bytes()
   assert not p.is_symlink() and stat.S_ISREG(p.lstat().st_mode) and len(raw)==value['bytes'] and hashlib.sha256(raw).hexdigest()==value['sha256'],name
   blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest();assert blob==value['gitBlob'],name
   actual[name]={'size':len(raw),'sha256':value['sha256'],'gitBlob':blob}
  pin={'agent_id':r['agent_id'],'conversation_id':r['conversation_id'],'claimTask':CFG['claim'],'source':CFG['source'],'purpose':'Current R19 Core458 source151 candidate isolated full-package source freeze under '+CFG['allocationSHA']+'; no compiler/native/cache action; Excerpt, Study, Topic and Heading evidence remain protected.'}
  with (work/'.storage-pin').open('x') as f:f.write(json.dumps(pin,sort_keys=True,indent=2)+'\n')
  package=work/'Modules/PinkhaKit'
  files=sorted(p for p in package.rglob('*') if (p.is_file() or p.is_symlink()) and '.build' not in p.parts and '.swiftpm' not in p.parts)+[work/n for n in CFG['apps']]
  manifest={str(p.relative_to(work)):{'size':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in files}
  expected={row['path']:row for row in CFG['trackedInputs']}
  assert set(manifest)==set(expected) and len(manifest)==425
  treeRaw=command(['git','-C',str(work),'ls-tree','-r','-z','HEAD','--','Modules/PinkhaKit',*CFG['apps']])
  bindings={}
  for item in treeRaw.split('\0'):
   if not item:continue
   meta,name=item.split('\t',1);mode,kind,blob=meta.split();assert kind=='blob' and mode in ['100644','100755','120000']
   if '.build' in pathlib.Path(name).parts or '.swiftpm' in pathlib.Path(name).parts:continue
   p=work/name;st=p.lstat();literal=os.readlink(p).encode() if p.is_symlink() else p.read_bytes()
   assert mode==expected[name]['mode'] and blob==expected[name]['oid'] and len(literal)==expected[name]['bytes'],name
   assert hashlib.sha1(b'blob '+str(len(literal)).encode()+b'\0'+literal).hexdigest()==blob,name
   binding={'gitBlob':blob,'gitMode':mode,'source':CFG['source'],'literalBytes':len(literal),'literalSHA256':hashlib.sha256(literal).hexdigest(),'filesystemMode':st.st_mode&0o777}
   if mode=='120000':assert p.is_symlink();binding.update(linkTarget=os.readlink(p),resolvedPath=str(p.resolve()))
   else:assert not p.is_symlink() and stat.S_ISREG(st.st_mode) and bool(st.st_mode&0o111)==(mode=='100755'),name
   bindings[name]=binding
  assert set(bindings)==set(manifest)
  assert sum(x['size'] for x in manifest.values())<CFG['sourceBudget']
  supplementary={};supplementRoot=pre/'original-contracts-r1';supplementRoot.mkdir(exist_ok=False)
  for name,expectedContract in CFG['contracts'].items():
   raw=command(['git','-C',str(work),'show',expectedContract['ref']+':'+name],timeout=20).encode()
   assert len(raw)==expectedContract['bytes'] and hashlib.sha256(raw).hexdigest()==expectedContract['sha256'],name
   assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==expectedContract['gitBlob'],name
   dest=supplementRoot/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw);supplementary[name]={**expectedContract,'path':str(dest)}
  pointerAfter={}
  for p in oldPointers:
   try:st=p.lstat()
   except FileNotFoundError:
    pointerAfter[str(p)]=None
    continue
   assert stat.S_ISREG(st.st_mode) and not p.is_symlink(),{'unexpectedPointerType':str(p),'mode':st.st_mode}
   raw=p.read_bytes();assert len(raw)==st.st_size
   pointerAfter[str(p)]={'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
  assert pointerAfter==pointerBefore and len(pointerAfter)==4
  r['parentAfter']={'head':command(['git','-C',str(parent),'rev-parse','HEAD']).strip(),'status':command(['git','-C',str(parent),'status','--porcelain'])}
  assert r['parentAfter']==r['parentBefore']
  pinStatAfter=parentPin.lstat();pinRawAfter=parentPin.read_bytes()
  assert stat.S_ISREG(pinStatAfter.st_mode) and not parentPin.is_symlink()
  r['parentPinAfter']={'bytes':len(pinRawAfter),'sha256':hashlib.sha256(pinRawAfter).hexdigest(),'mode':stat.S_IMODE(pinStatAfter.st_mode)}
  assert r['parentPinAfter']==r['parentPinBefore']
  assert command(['git','-C',str(work),'status','--porcelain'])=='?? .storage-pin\n'
  frozen={'schema':'pinkha-research-study-core112-native-source-freeze/1','source':CFG['source'],'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'sourceCount':len(manifest),'sourceBytes':sum(x['size'] for x in manifest.values()),'sourceManifest':manifest,'sourceGitBindings':bindings,'scope':actual,'grammarPaths':CFG['apps'],'originalContracts':supplementary,'originalContractsCount':len(supplementary),'priorExcerptFindPointersBefore':pointerBefore,'priorExcerptFindPointersAfter':pointerAfter,'originalDependency':CFG['originalDependency'],'gitOnlyMapSHA256':CFG['gitOnlyMapSHA256'],'sourceOnly':True,'native':0}
  freezePath=pre/'native-source-freeze-r1.json';assert not freezePath.exists()
  freezePath.write_text(json.dumps(frozen,sort_keys=True,indent=2)+'\n')
  r.update(sourcePrepared=True,status='SOURCE_PREPARED',scope=actual,sourceCount=len(manifest),sourceManifest=manifest,sourceBytes=frozen['sourceBytes'],workspace=str(work),sourceOnly=True,
   frozenSource={'path':str(freezePath),'bytes':freezePath.stat().st_size,'sha256':hashlib.sha256(freezePath.read_bytes()).hexdigest()},originalContractsCount=len(supplementary),oldPointersUnchanged=True,cacheReadOrMutation=False)
