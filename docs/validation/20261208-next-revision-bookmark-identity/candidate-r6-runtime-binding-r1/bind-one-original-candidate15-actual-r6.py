from pathlib import Path
import json,hashlib,ast,base64,os,stat,datetime,sys,copy
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
N=B/'root-bookmark-candidate-r6-live-allocation-integration-r1';S=N/'candidate'
R=B/'engine-bookmark-candidate-r6-runtime-binding-r1';P=R/'prepared-r1';D=R/'execution-bound-r1'
GH='3cb9bbbf8d41a29b3f14af9ba27ed6289d4660648251d7c489c4ac0b0073035a'
def sha(b):return hashlib.sha256(b).hexdigest()

def read(p):
 p=Path(p);a=p.lstat();assert stat.S_ISREG(a.st_mode) and not p.is_symlink() and p.resolve()==p
 b=p.read_bytes();z=p.lstat();assert(a.st_dev,a.st_ino,a.st_mode,a.st_uid,a.st_gid,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(z.st_dev,z.st_ino,z.st_mode,z.st_uid,z.st_gid,z.st_size,z.st_mtime_ns,z.st_ctime_ns)
 return b

def row(p,b=None):
 p=Path(p);b=read(p) if b is None else b;return {'path':str(p),'bytes':len(b),'sha256':sha(b),'gitBlobSHA':hashlib.sha1(('blob '+str(len(b))+'\0').encode()+b).hexdigest()}

def write(p,b):
 p=Path(p)
 with p.open('xb') as f:f.write(b)
 assert read(p)==b
 return row(p,b)

def funcs(t):
 l=t.splitlines(keepends=True)
 return {n.name:''.join(l[n.lineno-1:n.end_lineno]) for n in ast.parse(t).body if isinstance(n,ast.FunctionDef)}

def deriv(src,dst,ops):
 old=read(src).decode();new=old;steps=[]
 for a,b,count in ops:
  assert new.count(a)==count,(str(src),a[:100],new.count(a),count)
  before=sha(new.encode());positions=[];cursor=0
  while True:
   at=new.find(a,cursor)
   if at<0:break
   positions.append(at);cursor=at+len(a)
  edits=[{'beforeOffset':at,'afterOffset':at+i*(len(b)-len(a)),'old':a,'new':b} for i,at in enumerate(positions)]
  new=new.replace(a,b)
  steps.append({'old':a,'new':b,'count':count,'edits':edits,'beforeSHA256':before,'afterSHA256':sha(new.encode())})
 back=new
 for op in reversed(steps):
  assert sha(back.encode())==op['afterSHA256']
  for e in reversed(op['edits']):
   at=e['afterOffset'];assert back[at:at+len(e['new'])]==e['new']
   back=back[:at]+e['old']+back[at+len(e['new']):]
  assert sha(back.encode())==op['beforeSHA256']
 assert back==old
 plans[Path(dst)]=new.encode();chains.append({'original':row(src),'output':row(dst,new.encode()),'operations':steps,'wholeInverseExact':True})
 return new


origin=B/'engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r5-candidate-nested-framing/bind-one-original-candidate15-actual-r5.py'
assert sha(read(origin))=='f7c731fd756bc71f23731bd5c0fdb4c8443f8b9bfa056641bc353b1a7e4f976d'
assert funcs(read(origin).decode())==funcs(read(__file__).decode()) and len(funcs(read(__file__).decode()))==6
grantPath=N/'root-one-original-bookmark15-r6-native-grant-r1.json';grantRaw=read(grantPath)
assert len(grantRaw)==9212 and sha(grantRaw)==GH
grant=json.loads(grantRaw)
assert grant['schema']=='pinkha.root-one-original-bookmark-candidate-r6-native-grant/1'
assert grant['status']=='ONE_USE_ORIGINAL_CANDIDATE_R6_AUTHORIZED_AFTER_EXISTING_AUDIT_CLOSURE_AND_UNCHANGED_NATIVE_ADMISSION'
assert grant['maximumInvocations']==1 and grant['automaticRetry'] is False
assert grant['operator']['agent']=='agent-e5f3e53795564c35a8d9e0db3f7368b4' and grant['operator']['run']=='chat-3c33b21eeb3f4aae90058dc1f3074308'
assert grant['conversation']=='conv-255b921ab603498188a57fe1ea49dfdb' and grant['host']=='109bcd84-6a7a-475f-9c53-0cf427912d04'
g=grant['authorizedNative']
assert g['attempt']=='bookmark-candidate-r6-20261208' and g['cohort']=='candidate' and g['genuineMethods']==15 and g['componentBytes']==82759 and g['componentFiles']==5
assert g['fixtureSHA256']=='e0534d54b4df839cbbdaa00e79d7b2c1f3e1387cc58f9c5dcca07a8f960f4f2f'
assert g['nativeDiskBytes']==2560*1024**2 and g['nativeMemoryBytes']==2048*1024**2 and g['wrapperMemoryLimitBytes']==24*1024**2
assert g['timeoutsSeconds']=={'cleanup':120,'native':180,'outer':1350,'work':900}
assert grant['sourceCommit']=='8f7b7af1e0f15d75db44e0f6895952325490819e' and grant['peerPublicCommit']=='2b3b1a3a5ce9f68c5cb3993ccf488e2d51588288'
assert grant['executionDirectory']==str(D)
assert grant['exactFinalFiles']=={'allocation':str(D/'root-allocation.json'),'launch':str(D/'launch-spec.json'),'launcher':str(D/'gcp_launcher.execution-bound.py'),'nativeSpec':str(D/'native-spec.json')}
for x in [grant['boundCandidateEntry'],grant['rootCompleteRuntimeBindingQualification'],grant['currentExactRole']]+grant['exactPreparedDerivatives']:
 raw=read(x['path']);assert len(raw)==x['bytes'] and sha(raw)==x['sha256']
assert grant['boundCandidateEntry']['sha256']=='5038293dbade0d2ec91155f74a652a4c20132b0231aeb188d8ed5107e471e181'
assert grant['rootCompleteRuntimeBindingQualification']['sha256']=='ab9878d198609020c3870be6b688d735342238cf596083ba8730449836bb85ce'
rolePath=Path(grant['currentExactRole']['path']);roleRaw=read(rolePath)
assert sha(roleRaw)=='d9c2704145975d6bea6641bdba50266f03a94f7fa9b7609801056e93a4b24d54'
role=json.loads(roleRaw)
assert {k:v['combined'] for k,v in role['rolesMiB'].items()}=={'engine':[2624,2304],'pdf':[160,256],'research':[64,256],'root':[256,256]}
preparedProofPath=P/'complete-original-runtime-data-binding-inverse-r1.json';preparedRaw=read(preparedProofPath)
assert sha(preparedRaw)=='cbf2832b1fac4e77e505203c8dc035db1578e73abaa5fff514b67a1b785f1778'
prepared=json.loads(preparedRaw)
protected={x['path']:x for x in prepared['protectedBodies']+prepared['derivatives']}
for p in [preparedProofPath,Path(grant['boundCandidateEntry']['path']),grantPath,Path(grant['rootCompleteRuntimeBindingQualification']['path'])]:protected[str(p)]=row(p)
for x in protected.values():
 raw=read(x['path']);assert len(raw)==x['bytes'] and sha(raw)==x['sha256']
assert not os.path.lexists(D)
execdir=B/'revision-bookmark-native-execution'/g['attempt'];assert not os.path.lexists(execdir)
assert not os.path.lexists(P/'root-allocation.json') and not os.path.lexists(P/'launch-spec.json')
plans={};chains=[];copies=[]
nativeRaw=read(P/'native-spec.json');ns=json.loads(nativeRaw);NH=sha(nativeRaw)
assert NH=='8165df139047afc7bc926a7130cb89afcde0180f2b1d5830cceeb3413fb60aa9'
oldLauncher=read(P/'gcp_launcher.template.py').decode()
oldTransport="TRANSPORT_ROOT=BASE/"+repr(str(P.relative_to(B)));newTransport="TRANSPORT_ROOT=BASE/"+repr(str(D.relative_to(B)))
launcher=deriv(P/'gcp_launcher.template.py',D/'gcp_launcher.execution-bound.py',[(oldTransport,newTransport,1)])
LH=sha(launcher.encode());assert len(launcher.encode())==grant['finalLauncher']['bytes']==26830
assert LH==grant['finalLauncher']['sha256']=='f448cba0afd9abb72ee4777e964d5b36f33c1317b790e7ea3f6e98b0fe813825'
assert funcs(oldLauncher)==funcs(launcher) and len(funcs(launcher))==18
a=ast.parse(oldLauncher);z=ast.parse(launcher);changedAST=[];assert len(a.body)==len(z.body)
for n,m in zip(a.body,z.body):
 if ast.dump(n,include_attributes=False)!=ast.dump(m,include_attributes=False):
  assert isinstance(n,ast.Assign) and isinstance(m,ast.Assign) and len(n.targets)==len(m.targets)==1
  assert isinstance(n.targets[0],ast.Name) and n.targets[0].id=='TRANSPORT_ROOT' and ast.dump(n.targets[0])==ast.dump(m.targets[0])
  assert ast.dump(m.value,include_attributes=False)==ast.dump(ast.parse(newTransport).body[0].value,include_attributes=False)
  changedAST.append('TRANSPORT_ROOT')
assert changedAST==['TRANSPORT_ROOT']
allocation=deriv(P/'root-allocation.template.json',D/'root-allocation.json',[('"authorized": false','"authorized": true',1),('UNBOUND_ROOT_NATIVE_GRANT_SHA256',GH,1)])
al=json.loads(allocation);expectedAL=json.loads(read(P/'root-allocation.template.json'));expectedAL.update(authorized=True,rootAuthorizationReference=GH);assert al==expectedAL
AH=sha(allocation.encode())
oldLaunch=json.loads(read(P/'launch-spec.template.json'))
launch=deriv(P/'launch-spec.template.json',D/'launch-spec.json',[(str(P/'root-allocation.json'),str(D/'root-allocation.json'),1),('UNBOUND_ROOT_ALLOCATION_SHA256',AH,1),('SOURCE_ONLY_REQUIRES_SEPARATE_ROOT_GRANT','ROOT_ALLOCATED_ONE_ORIGINAL_CANDIDATE',1),('UNBOUND_ROOT_NATIVE_GRANT_SHA256',GH,1),(sha(oldLauncher.encode()),LH,1)])
ls=json.loads(launch);expectedLS=copy.deepcopy(oldLaunch);expectedLS.update(allocationGCPPath=str(D/'root-allocation.json'),allocationSHA256=AH,status='ROOT_ALLOCATED_ONE_ORIGINAL_CANDIDATE',rootAuthorizationReference=GH,launcherSHA256=LH);assert ls==expectedLS;LSH=sha(launch.encode())
assert ns==prepared['expectedJSONMaps']['nativeSpec']
assert ns['sourceOnlyNativeAuthorized'] is False and ns['status']=='SOURCE_ONLY_REQUIRES_SEPARATE_ROOT_GRANT'
assert ns['methods']==15 and ns['sourceBytes']==82759 and ns['wholeComponentFiles']==5 and len(ns['inputs'])==23
assert al['candidateAuthorized'] is ls['candidateAuthorized'] is True
assert ns['attempt']==al['attempt']==ls['attempt']==g['attempt']
assert ns['controllerSHA256']==al['controllerSHA256']==ls['controllerSHA256']=='5d3217391f8834d762675114ac4ec225df9c02b9106d3cd801b76e9954d21074'
assert al['supervisorSHA256']==ls['supervisorSHA256']=='55d3913a56f1d1e0c324c35768781946d605adbb6c90c237374c56cb776b5788'
assert ns['baselineDisposition']==al['baselineDisposition'] and ns['baselineDisposition']['sha256']=='17d447b0e80a59b82077a154c1007d20fbf158beb83968ffa169f904d9f2adfc'
reviews=[]
for name,x in ls['reviewInputs'].items():
 raw=read(x['path']);assert sha(raw)==x['sha256'];reviews.append({'label':name,**row(x['path'],raw)})
assert len(reviews)==12 and ls['reviewInputs']==oldLaunch['reviewInputs']
for name in ['native-spec.json','remote_supervisor.py','control_bootstrap.py','read_native_closure.py','cancel_native.py','existing-ubuntu-mac1-route-r3.json']:
 raw=read(P/name);plans[D/name]=raw;copies.append({'original':row(P/name,raw),'copy':row(D/name,raw),'completeBytesEqual':True})
for p in plans:assert not os.path.lexists(p)
D.mkdir(mode=0o700)
written=[write(p,b) for p,b in plans.items()]
fixed={'run_original_revision_bookmarks.py':(S/'run_original_revision_bookmarks.py',ns['controllerSHA256']),'native-spec.json':(D/'native-spec.json',NH),'remote_supervisor.py':(D/'remote_supervisor.py',ls['supervisorSHA256']),'root-allocation.json':(D/'root-allocation.json',AH)}
for x in ns['inputs']:fixed['inputs/'+x['path']]=(S/'inputs'/x['path'],x['sha256'])
files={};inputs=[]
for name,(p,h) in fixed.items():
 raw=read(p);assert sha(raw)==h;files[name]={'bytes':len(raw),'sha256':h,'base64':base64.b64encode(raw).decode()};inputs.append({'payloadPath':name,**row(p,raw)})
assert len(files)==27;decoded=sum(x['bytes'] for x in files.values());assert decoded<=1024**2
payload={'schema':'pinkha.revision-bookmark-native-control-payload/1','agent_id':ls['agent_id'],'conversation_id':ls['conversation_id'],'run':ls['run'],'source':ls['source'],'attempt':ls['attempt'],'files':files}
payloadRaw=(json.dumps(payload,sort_keys=True)+'\n').encode();assert len(payloadRaw)<=2*1024**2
payloadRow=write(D/'actual-control-payload-candidate15-r6.private.json',payloadRaw)
for name,(p,h) in fixed.items():
 raw=read(p);assert sha(raw)==h and base64.b64decode(files[name]['base64'],validate=True)==raw
argv=['/usr/bin/python3',str(D/'gcp_launcher.execution-bound.py'),'--launch-spec',str(D/'launch-spec.json'),'--launch-spec-sha256',LSH,'--expected-launcher-sha256',LH]
intent={'schema':'pinkha.bookmark15-one-authorized-native-invocation-intent/1','agent_id':ls['agent_id'],'run':ls['run'],'conversation_id':ls['conversation_id'],'attempt':ls['attempt'],'source':ls['source'],'grantSHA256':GH,'maximumInvocations':1,'automaticRetry':False,'candidateAuthorized':True,'argv':argv,'gcpExecutionDirectory':str(execdir),'status':'PREPARED_NO_NATIVE_SUBMISSION','liveAdmissionRequired':True,'historicalFailuresAndPhysicalEvidenceProtected':True,'baselineDispositionSHA256':ns['baselineDisposition']['sha256'],'baselinePrerequisiteAccepted':True,'baselineProductPass':False,'heldNativeDiskMiB':2560,'heldNativeMemoryMiB':2048,'sourceDiskMiB':64,'sourceMemoryMiB':256,'currentPeerMiB':{'root':[256,256],'research':[64,256],'pdf':[160,256]},'currentRoleAuthority':row(rolePath),'currentForeignNotice':'Exact d9c270 current own role; all original dynamic canonical ownership, pressure, swap, disk and unknown foreign forecast gates remain authoritative. No foreign exit or RAM forecast release inferred.','requiredCandidateAcceptance':'All15 original genuine XCTest methods and assertions; exact82759B component; full original custody and closure. Native, supervisor, wrapper and 24MiB outcomes remain separate. Historical baseline17d and failedR5bf950 retained without replay.','requiredAuditSlotClosure':'Root clarified that b829 failed before exec/SSH at UID999. Same original immutable audit successor b8e8a9854232 must positively close its actual command groups, transports and controller before any R6 Mac action. No new Engine observer.'}
intentRow=write(D/'one-use-invocation-intent-candidate15-r6.json',(json.dumps(intent,sort_keys=True,indent=2)+'\n').encode())
for x in protected.values():
 raw=read(x['path']);assert len(raw)==x['bytes'] and sha(raw)==x['sha256']
proof={'schema':'pinkha.bookmark15-candidate-r6-exact-authorized-root-binding/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'grant':row(grantPath),'currentRoleAuthority':row(rolePath),'preparedEntry':row(R/'RUNTIME_BINDING_ENTRY_R6.json'),'preparedInverse':row(preparedProofPath),'derivatives':written,'wholeForwardReverseChains':chains,'copiedOriginals':copies,'expectedJSONMaps':{'nativeSpec':ns,'rootAllocation':expectedAL,'launchSpec':expectedLS},'actualJSONMapsExact':True,'launcherChangedASTAssignmentsOnly':changedAST,'all18LauncherFunctionsUnchanged':True,'controllerAndSupervisorUnchanged':True,'computedComponentBytes':82759,'all15MethodsAndOriginal24MiBUnchanged':True,'candidateAuthorized':True,'newProbes':0,'NativeInvocations':0,'protectedCount':len(protected),'protectedBodies':list(protected.values()),'full12ReviewInputs':reviews,'actual27PayloadInputs':inputs,'privatePayload':payloadRow,'intent':intentRow,'originalAuthor':row(origin),'author':row(__file__),'sixOriginalAuthorHelpersExact':True,'historicalBaselineAndPhysicalEvidenceProtected':True,'wholeSupervisor24MiBAcceptance':'NOT_RUN_FOR_R6','publicationClassification':'Safe exact source and metadata references only. Private payload includes canonical bodies and MUST NOT be publicly uploaded.'}
binding=write(D/'actual-root-binding-inverse-candidate15-r6.json',(json.dumps(proof,sort_keys=True,indent=2)+'\n').encode())
payloadProof=write(D/'actual-payload-double-read-candidate15-r6.json',(json.dumps({'schema':'pinkha.bookmark15-actual27-payload-double-read/1','all27FullBodiesReadTwiceExact':True,'decodedBytes':decoded,'inputs':inputs,'privatePayload':payloadRow,'privateCanonicalBodiesPublished':False,'MacStageOrNativeYet':False},sort_keys=True,indent=2)+'\n').encode())
print(json.dumps({'derivatives':written,'binding':binding,'privatePayload':payloadRow,'payloadProof':payloadProof,'intent':intentRow,'author':row(__file__),'decodedPayloadBytes':decoded,'protected':len(protected),'wholeChains':len(chains),'wholeOperations':sum(len(x['operations']) for x in chains),'Native':0,'MacActions':0}))
