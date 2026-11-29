import os,stat,json,hashlib,zipfile,tarfile,io,plistlib,time,signal,resource
from pathlib import Path,PurePosixPath
START=time.monotonic()
READ_ADMISSION=688*1024**2
READ_LIVE=640*1024**2
MEMORY_ADMISSION=512*1024**2
MEMORY_BOUND=512*1024**2
prior_as_limit=resource.getrlimit(resource.RLIMIT_AS)
resource.setrlimit(resource.RLIMIT_AS,(min(MEMORY_BOUND,prior_as_limit[0]) if prior_as_limit[0]!=resource.RLIM_INFINITY else MEMORY_BOUND,prior_as_limit[1]))
def deadline_signal(signum,frame):raise TimeoutError("55 second read-only qualification deadline")
signal.signal(signal.SIGALRM,deadline_signal);signal.alarm(55)
def require(ok,why):
 if not ok: raise ValueError(why)
def sha(b): return hashlib.sha256(b).hexdigest()
def clock():
 require(time.monotonic()-START<55,'qualification deadline')
 v=os.statvfs(BASE)
 require(v.f_bavail*v.f_frsize>=READ_LIVE,'distinct source-evidence reader live floor')
 require(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024<=MEMORY_BOUND,'bounded reader peak resident memory')
def meta(p):
 s=p.lstat()
 require(stat.S_ISREG(s.st_mode) and s.st_nlink==1,'physical single regular original: '+str(p))
 return {k:str(getattr(s,k)) for k in ('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')}
def digest_stream(f,cap):
 h=hashlib.sha256(); n=0
 while True:
  b=f.read(1024*1024)
  if not b: break
  n+=len(b);require(n<=cap,'stream cap');h.update(b);clock()
 return n,h.hexdigest()
def pin(b):return {'bytes':len(b),'sha256':sha(b)}
def require_pin(b,r,label):
 require(len(b)==r['bytes'] and sha(b)==r['sha256'],'whole pin '+label)
def safe(n):
 p=PurePosixPath(n)
 require(n and not p.is_absolute() and '\\' not in n and all(x not in ('','.','..') for x in n.split('/')),'relative member '+n)
 return n
BASE=Path('/var/lib/pinkha-current-native-run-46315551122-20261129-2')
PREFIX='pinkha-current-native-49d16088d173-46315551122-1/'
REMOTE='/Users/runner/work/_temp/'+PREFIX.rstrip('/')
MANIFEST='49d16088d17372efa88a26c6415013e65fdc6dd8932331bf42c606fa81d73b35'
WORKFLOW='6f857df53f1c3541a813ddce0b2d615740d8c62a'
PHASES=['native-materialize','native-prepare','native-simulator','native-device','native-assemble']
COUNTS=dict(zip(PHASES,[0,18,12,12,1]))
archive_rows=[
 ('evidence',BASE/'commands/download-evidence-original-evidence/original.log',29417359,'0623b622e4eab5f29a6635b248e770c03806aa3a4de40e78b2b43f7143ea8645'),
 ('products',BASE/'commands/download-products-original-evidence/original.log',202712561,'5916761400eacf5a4fa31a0b72b1922222fdd9bad11d62bd9a0113843f04e1e5')]
initial_free=os.statvfs(BASE).f_bavail*os.statvfs(BASE).f_frsize
mem=int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))*1024
print(json.dumps({'stage':'source-evidence-reader-admission','atEpoch':time.time(),'freeBytes':initial_free,'requiredFreeBytes':READ_ADMISSION,'liveFloorBytes':READ_LIVE,'memAvailableBytes':mem,'requiredMemAvailableBytes':MEMORY_ADMISSION,'maximumAddressSpaceBytes':MEMORY_BOUND,'sourceProfileChangedOnly':True,'originalIntakeAndNativeFloorsUnchanged':True,'archiveReadsStarted':0,'childrenStarted':0}),flush=True)
require(initial_free>=READ_ADMISSION,'distinct source-evidence reader admission')
require(mem>=MEMORY_ADMISSION,'qualification memory')
before={}; archives={}
for role,path,n,h in archive_rows:
 before[role]=meta(path)
 with path.open('rb') as f: require(digest_stream(f,n)==(n,h),'whole original archive '+role)
 archives[role]={'path':str(path),'bytes':n,'sha256':h}
E=zipfile.ZipFile(archive_rows[0][1]); P=zipfile.ZipFile(archive_rows[1][1])
def eb(n):return E.read(PREFIX+safe(n))
def pb(n):return P.read(PREFIX+safe(n))
def j(n):return json.loads(eb(n))
def remote_relative(p):
 require(p.startswith(REMOTE+'/'),'same-run absolute reference '+p)
 return safe(p[len(REMOTE)+1:])
def bound_ref(row):
 data=eb(remote_relative(row['path']));require_pin(data,row,row['path']);return data
job=j('job-receipt.json');ctx=j('context.json');binding=j('binding.json');owner=j('owner/owner.json')
require(job['status']=='PASS_CURRENT_TWO_ARM_NATIVE_SEQUENCE_NOT_APP_ACCEPTANCE' and job['allKnownGroupsClosed'] is True,'whole successful job')
require(ctx['workflowSourceCommit']==WORKFLOW and ctx['runId']=='46315551122' and ctx['runAttempt']=='1' and ctx['sourceManifestSHA256']==MANIFEST,'same original workflow/source')
require(ctx['architecture']=='arm64' and ctx['platform']=='Darwin' and ctx['expectedXcodeVersion']=='Xcode 27.0\nBuild version 27A266a','original hosted toolchain')
require(sha(eb('request.original.json'))==job['requestSHA256'],'original request')
for key in ('binding','context'):bound_ref(job[key])
require(sha(eb('owner/owner.json'))=='cccee03bd2d4bc28d224b85c8eea64e086f8c3ebd8c6559c6b4a5907d30a71a7','one owner')
require([r['phase'] for r in job['completedPhases']]==PHASES,'five ordered original phases')
phase_records={}; collections={}; receipts={}; source_bytes=None; source_modes=None; module_maps={}; all_command_rows=[]
needed_members={'inputs/manifest.original','inputs/modes.original','phase/generated-current-entry.swift','phase/generated-entry.swift'}
for phase in PHASES:
 clock(); root='phases/'+phase+'/'; cb=eb(root+'phase-closure.json');cl=json.loads(cb)
 jobrow=next(x for x in job['completedPhases'] if x['phase']==phase);require_pin(cb,jobrow,'job phase closure '+phase)
 require(cl['status']=='PASS_NATIVE_PHASE_AND_ORIGINAL_COLLECTION' and cl['allKnownGroupsClosed'] is True and cl['firstFailure'] is None,'closed phase '+phase)
 require(cl['bindingSHA256']==sha(eb('binding.json')) and cl['ownerRef']['sha256']==sha(eb('owner/owner.json')),'phase owner '+phase)
 rb=bound_ref(cl['producerReceipt']);r=json.loads(rb); receipts[phase]=(r,rb)
 require(r['allKnownGroupsClosed'] is True and r['firstFailure'] is None and r['sourceManifestSHA256']==MANIFEST,'closed producer '+phase)
 require(r['sourceUnchanged'] is True,'source unchanged '+phase)
 if phase!='native-assemble':require(r['sourceFilesVerified']==5133,'full current source census '+phase)
 commands=r['commands'];require(len(commands)==COUNTS[phase],'exact phase command count')
 for c in commands:
  name=c['name'];require(c['status']=='PASS_EXIT_0' and c['exitCode']==0 and c['ownedGroupPresentAfterExit'] is False and c['ownedGroupObservationStatus']=='ABSENT_ESRCH','closed actual command '+name)
  cmd=eb(root+'evidence/'+name+'.command.json');require(json.loads(cmd)==c,'producer command equality '+name)
  log=eb(root+'evidence/'+name+'.log'); require(sha(log)==c['logSHA256'],'command whole log '+name)
  od=root+'evidence/owned-commands/'+name+'/'
  sb,xb,ob=[eb(od+x) for x in ('started.json','process-exit.json','result.json')]
  s,x,o=map(json.loads,(sb,xb,ob))
  require(o==c['originalOwnerResult'],'original terminal equality '+name)
  require(x['status']=='EXIT_RECORDED_PENDING_GROUP_OBSERVATION' and o['status']=='PASS_COMMAND' and o['commandStatus']=='PASS_COMMAND','literal original states '+name)
  require(o['exitCode']==0 and o['ownedGroupPresentAfterExit'] is False and o['ownedGroupObservationStatus']=='ABSENT_ESRCH' and not o['cleanupErrors'] and not o['termination'],'positive closure '+name)
  require(o['processExitReceipt']['sha256']==sha(xb) and o['processExitReceipt']['bytes']==len(xb),'literal exit pin '+name)
  for f in ('argv','cwd','pid','pgid','timeoutSeconds'):
   require(s[f]==x[f]==o[f]==c[f],'whole invocation '+name+':'+f)
  require(s['startedAt']==x['startedAt']==o['startedAt'] and x['finishedAt']==o['finishedAt'],'actual command timing')
  require(eb(od+'original.log')==log and o['logBytes']==len(log),'original and producer log equality')
  all_command_rows.append({'phase':phase,'name':name,'pgid':c['pgid'],'command':pin(cmd),'started':pin(sb),'exit':pin(xb),'result':pin(ob),'log':pin(log),'argv':c['argv'],'cwd':c['cwd'],'exitCode':0,'closure':'ABSENT_ESRCH','timeoutSeconds':c['timeoutSeconds']})
 indexb=bound_ref(cl['collection']['index']);index=json.loads(indexb)
 require(index['status']=='PASS_ORIGINAL_COLLECTION' and index['archiveWholeReadback'] is True and index['allKnownGroupsClosed'] is True and index['childrenStarted']==0 and index['sourceAndProductsModified'] is False,'literal collection '+phase)
 require(index['sourceManifestSHA256']==MANIFEST and index['fileCount']==len(index['sourceFiles']),'collection census')
 require(index['originalOwnedGroups']==[c['pgid'] for c in commands],'collection groups')
 ar=cl['collection']['archive'];tb=bound_ref(ar)
 require(index['archive']==ar,'collection archive identity')
 rows={safe(x['archiveMember']):x for x in index['sourceFiles']};require(len(rows)==len(index['sourceFiles']),'unique original collection')
 selected={};seen=set();nbytes=0
 with tarfile.open(fileobj=io.BytesIO(tb),mode='r:gz') as t:
  for m in t:
   name=safe(m.name);require(m.isfile() and name in rows and name not in seen,'closed regular collection member '+name)
   rr=rows[name];require(m.size==rr['bytes'] and m.mode==rr['mode'],'collection original mode/size '+name)
   f=t.extractfile(m)
   keep=name in needed_members or name.endswith('current-manifest.json') or name.endswith('source-modes.json')
   if keep:
    b=f.read(m.size+1);require_pin(b,rr,name);selected[name]=b
   else:require(digest_stream(f,m.size)==(rr['bytes'],rr['sha256']),'whole collection member '+name)
   seen.add(name);nbytes+=m.size
 require(seen==set(rows) and nbytes==index['wholeOriginalBytes'],'complete original collection '+phase)
 require(sha(selected['inputs/manifest.original'])==MANIFEST,'collection genuine current manifest')
 if source_bytes is None:source_bytes=selected['inputs/manifest.original']
 else:require(source_bytes==selected['inputs/manifest.original'],'one current source tuple')
 if 'inputs/modes.original' in selected:
  if source_modes is None:source_modes=selected['inputs/modes.original']
  else:require(source_modes==selected['inputs/modes.original'],'one current modes')
 collections[phase]={'index':pin(indexb),'archive':ar,'sourceFileCount':len(rows),'wholeOriginalBytes':nbytes,'allWholeSHA256AndModesVerified':True,'selected':selected}
 phase_records[phase]={'receipt':pin(rb),'closure':pin(cb),'commands':len(commands),'sourceFilesVerified':r.get('sourceFilesVerified'),'sourceUnchanged':True,'collectionIndex':pin(indexb),'collectionArchive':ar,'allKnownGroupsClosed':True}
manifest=json.loads(source_bytes);require(len(manifest['files'])==5133,'5133 exact full manifest')
membership={'any':sum(p.startswith('any/') for p in manifest['files']),'heart':sum(p.startswith('heart/') for p in manifest['files']),'sync':sum(p.startswith('sync/') for p in manifest['files']),'workspace':sum('/' not in p for p in manifest['files'])}
require(membership=={'any':1742,'heart':2809,'sync':580,'workspace':2},'actual source membership')
helper=eb('controls/runtime_identity.py');require(sha(helper)=='780bf72cf3c3671351261e25f8f7325f1853aea60e4d1e714e86bf925579aa48','original pure runtime identity')
ns={'__name__':'pinned_runtime_identity'};exec(compile(helper,'<original runtime_identity780>','exec'),ns)
expected=ns['identity'](source_bytes,'2026-11-28'); slice_proofs={}
for kind,phase in [('simulator','native-simulator'),('device','native-device')]:
 r,rb=receipts[phase];base='phases/'+phase+'/evidence/'
 slice_proofs[kind]=ns['qualify_slice'](rb,eb(base+'combined-gomobile-bind.command.json'),eb(base+'combined-gomobile-bind.log'),source_bytes,expected,kind)
 require(r['runtimeIdentity']==expected and r['sourceFilesVerified']==5133 and r['nativeLibraryBuildInvocations']==1,'actual same source slice')
 require(r['x86_64SimulatorBuilt'] is False and r['generatedInvocationLinked'] is False and r['applicationAcceptanceClaimed'] is False,'no expanded acceptance')
 selected=collections[phase]['selected'];old=selected['phase/generated-entry.swift'];cur=selected['phase/generated-current-entry.swift']
 require_pin(old,r['generatedSwiftEntryProof']['original'],'original generated entry')
 require_pin(cur,r['generatedSwiftEntryProof']['current'],'current generated entry')
 require(sha(cur)==r['generatedSwiftEntryCheckSHA256'],'actual entry source')
 text=cur.decode();require('MobileStartBoundWithResult' in text and '.networkID' in text,'actual bound entry/networkID source')
 rcmd=next(x for x in r['commands'] if x['name']=='generated-actual-swift-entry-typecheck')
 require(rcmd['argv'].count('-typecheck')==1 and r['generatedSwiftEntryProof']['current']['path'] in rcmd['argv'],'actual generated entry command')
 slice_proofs[kind]['generatedEntry']={'original':pin(old),'current':pin(cur),'command':pin(eb(base+'generated-actual-swift-entry-typecheck.command.json')),'source':text}
gateway=eb('phases/native-prepare/evidence/mobile-gateway-original-json.log')
events=[json.loads(x) for x in gateway.splitlines() if x.strip()]
methods=['TestAcquirePIDLock_MobileNoOp','TestPinkhaMobileGatewayPreservesStandalone','TestPinkhaMobileManagedGateway']
require(not any(e.get('Action') in ('fail','skip') for e in events),'gateway no fail/skip')
for method in methods:require(len([e for e in events if e.get('Action')=='pass' and e.get('Test')==method])==1,'gateway original exact pass '+method)
require(len([e for e in events if e.get('Action')=='pass' and 'Test' not in e])==1,'one gateway package pass')
require(sha(gateway)==receipts['native-prepare'][0]['mobileGatewayQualification']['originalLogSHA256'],'gateway receipt log join')
for phase in ('native-simulator','native-device'):
 require(receipts[phase][0]['mobileGatewayQualification']['originalLogSHA256']==sha(gateway) and receipts[phase][0]['mobileGatewayQualification']['testsExecutedNow']==0,'same original gateway reused')
assembly_path='phases/native-assemble/'
invb=pb(assembly_path+'framework-files.json');inventory=json.loads(invb)
require(invb==eb(assembly_path+'framework-files.json') and len(inventory)==19,'complete original inventory both artifacts')
for name in ('phase-closure.json','assembly-products.json'):
 require(pb(assembly_path+name)==eb(assembly_path+name),'product/evidence exact shared original '+name)
inner=pb(assembly_path+'Lib.xcframework.zip')
assembly=receipts['native-assemble'][0]
require(sha(inner)==assembly['archiveSHA256']=='3651d9300744dd5a005f9a0b22576cf4e90628eb7f2d71245f29f0bc840113d1' and len(inner)==assembly['archiveBytes']==202350173,'whole actual combined library archive')
small={};product_rows=[];seen=set()
with zipfile.ZipFile(io.BytesIO(inner)) as iz:
 for zi in iz.infolist():
  require(not zi.is_dir() and not (zi.flag_bits&1),'exact regular native product leaf')
  name=safe(zi.filename)
  if name.startswith('Lib.xcframework/'):name=name[len('Lib.xcframework/'):]
  require(name in inventory and name not in seen,'exact19 inner framework member '+name)
  mode=(zi.external_attr>>16)&0xffff
  require(not stat.S_ISLNK(mode) and stat.S_IFMT(mode) in (0,stat.S_IFREG),'no unexpected framework aliases')
  with iz.open(zi) as f:
   if zi.file_size<1024*1024:
    b=f.read(1024*1024+1);require_pin(b,inventory[name],name);small[name]=b
   else:require(digest_stream(f,inventory[name]['bytes'])==(inventory[name]['bytes'],inventory[name]['sha256']),'whole framework binary '+name)
  product_rows.append({'path':name,**inventory[name]});seen.add(name)
require(seen==set(inventory),'all19 actual product files')
info=plistlib.loads(small['Info.plist'])
libs={x['LibraryIdentifier']:x for x in info['AvailableLibraries']}
require(set(libs)=={'ios-arm64','ios-arm64-simulator'},'two exact slice identifiers')
for k,v in libs.items():
 require(v['SupportedArchitectures']==['arm64'] and v['SupportedPlatform']=='ios' and v['LibraryPath']=='Lib.framework','slice platform architecture')
 require(v.get('SupportedPlatformVariant')==('simulator' if k.endswith('simulator') else None),'exact simulator/device variant')
for kind,slice in [('simulator','ios-arm64-simulator'),('device','ios-arm64')]:
 row=inventory[slice+'/Lib.framework/Lib']
 require(row['bytes']==slice_proofs[kind]['binaryBytes'] and row['sha256']==slice_proofs[kind]['binarySHA256'],'assembled binary equals actual qualified slice')
service=small['ios-arm64/Lib.framework/Headers/Service.objc.h']
mobile=small['ios-arm64/Lib.framework/Headers/Mobile.objc.h']
require(service==small['ios-arm64-simulator/Lib.framework/Headers/Service.objc.h'] and mobile==small['ios-arm64-simulator/Lib.framework/Headers/Mobile.objc.h'],'whole generated headers equal across slices')
required=['ServiceAnnotationSchemaRegister','ServiceAnnotationImport','ServiceAnnotationImportCancel','ServicePinkhaTorahAuthorizedOperationRead','ServicePinkhaTorahOperationsAppend','ServicePinkhaTorahOperationsReadTarget','ServicePinkhaTorahCutoverSourceRead','ServicePinkhaTorahCutoverRead','ServicePinkhaTorahCutoverAppend','ServicePinkhaTorahCutoverImport','ServicePinkhaTorahCutoverAssociationAppend']
require(all(x.encode() in service for x in required),'all11 current required Service exports')
require(b'MobileStartBoundWithResult' in mobile and b'networkID' in mobile,'bound Mobile generated header')
require(job['applicationAcceptanceClaimed'] is False and job['currentNativeHTTPAcceptance'] is False and job['x86_64SimulatorBuilt'] is False and job['generatedInvocationLinked'] is False,'limited build acceptance')
for role,path,n,h in archive_rows:require(meta(path)==before[role],'original archive metadata unchanged '+role)
clock()
report={'schema':'pinkha-current-native-46315551122-original-qualification-v1','status':'PASS_CURRENT_5133_TWO_ARM_NATIVE_SOURCE_ABI_AND_WHOLE_PRODUCTS_NOT_APP_ACCEPTANCE','runId':'46315551122','runAttempt':'1','job':'141511502422','workflowSourceCommit':WORKFLOW,'consumerSourceCommit':ctx['anytypeConsumerCommit'],'manifest':pin(source_bytes),'sourceMembership':membership,'runtimeIdentity':expected,'runtimeIdentityHelper':pin(helper),'archives':archives,'jobReceipt':pin(eb('job-receipt.json')),'context':pin(eb('context.json')),'binding':pin(eb('binding.json')),'owner':pin(eb('owner/owner.json')),'phases':phase_records,'commands':all_command_rows,'commandTotal':len(all_command_rows),'slices':slice_proofs,'gateway':{'log':pin(gateway),'events':len(events),'methods':methods,'packagePasses':1,'failOrSkip':0,'testsReplayedByQualification':0},'combinedArchive':{'member':PREFIX+assembly_path+'Lib.xcframework.zip','bytes':len(inner),'sha256':sha(inner)},'frameworkInventory':pin(invb),'frameworkFiles':product_rows,'platformInfo':info,'requiredServiceExports':required,'ServiceHeader':pin(service),'MobileHeader':pin(mobile),'allOriginalCollectionsWholeHashed':True,'allOriginalCommandJoinsClosed':True,'originalArchiveMetadataBefore':before,'originalArchiveMetadataUnchanged':True,'initialFreeBytes':initial_free,'initialMemAvailableBytes':mem,'readerPolicy':{'admissionBytes':READ_ADMISSION,'liveFloorBytes':READ_LIVE,'memoryAdmissionBytes':MEMORY_ADMISSION,'maximumAddressSpaceBytes':MEMORY_BOUND,'deadlineSeconds':55,'maximumReviewBytes':256*1024,'originalIntakeAndNativeFloorsChanged':False},'finalFreeBytes':os.statvfs(BASE).f_bavail*os.statvfs(BASE).f_frsize,'peakResidentBytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,'qualificationChildrenStarted':0,'frameworksExpandedToDisk':False,'newCompilerOrRuntimeInvocations':0,'applicationAcceptanceClaimed':False,'nativeHTTPAcceptanceClaimed':False,'generatedInvocationLinked':False,'x86_64SimulatorBuilt':False,'elapsedSeconds':time.monotonic()-START}
E.close();P.close();del inner
b=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode()
require(len(b)<256*1024,'compact qualification bound')
out=BASE/'qualification1'
out.mkdir(mode=0o700)
fd=os.open(out/'review.json',os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
require((out/'review.json').read_bytes()==b,'whole qualification readback')
print(json.dumps({'status':report['status'],'review':{'path':str(out/'review.json'),**pin(b)},'phases':phase_records,'sourceMembership':membership,'commandTotal':len(all_command_rows),'gateway':report['gateway'],'combinedArchive':report['combinedArchive'],'frameworkInventory':report['frameworkInventory'],'ServiceHeader':report['ServiceHeader'],'slices':{k:{q:v[q] for q in ('receiptSHA256','commandSHA256','originalLogSHA256','binaryBytes','binarySHA256')} for k,v in slice_proofs.items()},'allOriginalCollectionsWholeHashed':True,'allOriginalCommandJoinsClosed':True,'initialFreeBytes':initial_free,'initialMemAvailableBytes':mem,'peakResidentBytes':report['peakResidentBytes'],'finalFreeBytes':report['finalFreeBytes'],'elapsedSeconds':time.monotonic()-START},sort_keys=True))
