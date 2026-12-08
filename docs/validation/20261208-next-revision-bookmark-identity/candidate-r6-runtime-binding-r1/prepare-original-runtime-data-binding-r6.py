from pathlib import Path
import json,hashlib,ast,base64,os,stat,datetime,sys,copy
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
N=B/'root-bookmark-candidate-r6-live-allocation-integration-r1'
S=N/'candidate';O=S/'outer'
R=B/'engine-bookmark-candidate-r6-runtime-binding-r1';D=R/'prepared-r1'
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
assert not os.path.lexists(D)
assert not os.path.lexists(R/'execution-bound-r1')
assert not os.path.lexists(B/'revision-bookmark-native-execution/bookmark-candidate-r6-20261208')
freezePath=N/'complete-original-bookmark-candidate-r6-source-freeze-r1.json'
freezeRaw=read(freezePath);assert sha(freezeRaw)=='2df629724a08d6629b4423df29bc38df31cbbe3ca909f6c54c3d0130580fbd36'
freeze=json.loads(freezeRaw)
protected={x['path']:x for x in freeze['protectedBeforeAndAfter']+freeze['outputs']}
protected[str(freezePath)]=row(freezePath)
rolePath=B/'current-native-role-dispositions-20261208-0724-r1/root-current-role-floor-bookmark15-r6-candidate-r1.json'
roleRaw=read(rolePath);assert len(roleRaw)==4822 and sha(roleRaw)=='d9c2704145975d6bea6641bdba50266f03a94f7fa9b7609801056e93a4b24d54'
role=json.loads(roleRaw)
assert role['rolesMiB']['engine']['combined']==[2624,2304] and role['rolesMiB']['engine']['source']==[64,256]
assert role['rolesMiB']['pdf']['combined']==[160,256] and role['rolesMiB']['root']['combined']==[256,256] and role['rolesMiB']['research']['combined']==[64,256]
assert role['phase']['nativeLaunchAuthorizedByThisFloor'] is False
rootReviews=[(N/'root-controller-source-review-r1.json','2d4368a18df2822ec1e92776577ace8aa1a2ecd1f34380d9f5abc4ce675d32bf'),(N/'root-whole-outer-source-review-r1.json','8e169839723907772cc9a7080b3a7ec3118c510bf73ed9149e21523fd1b987df')]
for p,h in rootReviews:
 raw=read(p);assert sha(raw)==h
 v=json.loads(raw);assert v['grant'] is False and v['nativeRun'] is False and v['currentRole']['sha256']==sha(roleRaw)
 protected[str(p)]=row(p)
peerPath=B/'engine-root-bookmark-r6-integration-source-peer-r1/independent-original-bookmark-r6-source-review-r1.json'
peerRaw=read(peerPath);assert len(peerRaw)==7981 and sha(peerRaw)=='6ae864f9ce87ff5bb26384257ca886fc854be30e4f87a166c9e76302f2e2b407'
readbackPath=N/'independent-peer-public-readback-r1.json';readbackRaw=read(readbackPath)
assert len(readbackRaw)==2496 and sha(readbackRaw)=='45b78f1c97bd57c123cacd73be092d1078d4bec1a25ced396f68c8a65368f051'
pr=json.loads(readbackRaw);assert pr['commit']=='2b3b1a3a5ce9f68c5cb3993ccf488e2d51588288' and pr['parent']=='8f7b7af1e0f15d75db44e0f6895952325490819e' and pr['fileCount']==6 and pr['totalBytes']==127120
for p in [rolePath,peerPath,readbackPath]:protected[str(p)]=row(p)
for x in protected.values():
 raw=read(x['path']);assert len(raw)==x['bytes'] and sha(raw)==x['sha256']
plans={};chains=[]
oldNative=read(S/'native-spec.json').decode();oldNS=json.loads(oldNative)
expectedNS=copy.deepcopy(oldNS);expectedNS['currentRoleAuthority']=row(rolePath)
assert oldNS['peers'][2]['label']=='pdf' and oldNS['peers'][2]['agent_id']=='agent-8af61d3d52e94198b2d2a0e250635bbb'
expectedNS['peers'][2]['diskBytes']=160*1024**2;expectedNS['peers'][2]['memoryBytes']=256*1024**2
oldRoleBlock=json.dumps(oldNS['currentRoleAuthority'],sort_keys=True,indent=2).replace('\n','\n  ')
newRoleBlock=json.dumps(expectedNS['currentRoleAuthority'],sort_keys=True,indent=2).replace('\n','\n  ')
oldPDFBlock=json.dumps(oldNS['peers'][2],sort_keys=True,indent=2).replace('\n','\n    ')
newPDFBlock=json.dumps(expectedNS['peers'][2],sort_keys=True,indent=2).replace('\n','\n    ')
native=deriv(S/'native-spec.json',D/'native-spec.json',[(oldRoleBlock,newRoleBlock,1),(oldPDFBlock,newPDFBlock,1)])
ns=json.loads(native);assert ns==expectedNS;NH=sha(native.encode());oldNH=sha(oldNative.encode())
assert [(x['diskBytes']//1024**2,x['memoryBytes']//1024**2) for x in ns['peers']]==[(256,256),(64,256),(160,256)]
oldLaunchRaw=read(O/'launch-spec.template.json').decode();oldLaunch=json.loads(oldLaunchRaw);oldReviews=oldLaunch['reviewInputs']
expectedReviews=copy.deepcopy(oldReviews)
expectedReviews['controller']['sha256']=rootReviews[0][1];expectedReviews['outer']['sha256']=rootReviews[1][1]
expectedReviews['current-held-peer-envelopes']={'path':str(rolePath),'sha256':sha(roleRaw)}
expectedReviews['current-r6-independent-source-peer']={'path':str(peerPath),'sha256':sha(peerRaw)}
expectedReviews['current-r6-independent-peer-public-readback']={'path':str(readbackPath),'sha256':sha(readbackRaw)}
assert len(oldReviews)==10 and len(expectedReviews)==12
oldLauncher=read(O/'gcp_launcher.template.py').decode()
oldTransport="TRANSPORT_ROOT=BASE/"+repr(str(O.relative_to(B)));newTransport="TRANSPORT_ROOT=BASE/"+repr(str(D.relative_to(B)))
oldReviewsAssignment=next(ast.get_source_segment(oldLauncher,n) for n in ast.parse(oldLauncher).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='expected_reviews' for t in n.targets))
newReviewsAssignment='expected_reviews='+json.dumps(expectedReviews,sort_keys=True,separators=(',',':'))
launcher=deriv(O/'gcp_launcher.template.py',D/'gcp_launcher.template.py',[(oldTransport,newTransport,1),(oldNH,NH,1),(oldReviewsAssignment,newReviewsAssignment,1)])
LH=sha(launcher.encode());assert funcs(oldLauncher)==funcs(launcher) and len(funcs(launcher))==18
changedAST=[];a=ast.parse(oldLauncher);z=ast.parse(launcher);assert len(a.body)==len(z.body)
for n,m in zip(a.body,z.body):
 if ast.dump(n,include_attributes=False)!=ast.dump(m,include_attributes=False):
  assert isinstance(n,ast.Assign) and isinstance(m,ast.Assign) and len(n.targets)==len(m.targets)==1
  assert isinstance(n.targets[0],ast.Name) and ast.dump(n.targets[0])==ast.dump(m.targets[0])
  name=n.targets[0].id;assert name in {'TRANSPORT_ROOT','NATIVE_SPEC_SHA','expected_reviews'}
  if name=='TRANSPORT_ROOT':assert ast.dump(m.value,include_attributes=False)==ast.dump(ast.parse(newTransport).body[0].value,include_attributes=False)
  elif name=='NATIVE_SPEC_SHA':assert ast.literal_eval(m.value)==NH
  else:assert ast.literal_eval(m.value)==expectedReviews
  changedAST.append(name)
assert changedAST==['TRANSPORT_ROOT','NATIVE_SPEC_SHA','expected_reviews']
allocation=deriv(O/'root-allocation.template.json',D/'root-allocation.template.json',[(oldNH,NH,1)])
al=json.loads(allocation);expectedAL=json.loads(read(O/'root-allocation.template.json'));expectedAL['specSHA256']=NH;assert al==expectedAL
oldReviewsBlock=json.dumps(oldReviews,sort_keys=True,indent=2).replace('\n','\n  ')
newReviewsBlock=json.dumps(expectedReviews,sort_keys=True,indent=2).replace('\n','\n  ')
launch=deriv(O/'launch-spec.template.json',D/'launch-spec.template.json',[(str(O/'root-allocation.json'),str(D/'root-allocation.json'),1),(oldNH,NH,1),(sha(oldLauncher.encode()),LH,1),(oldReviewsBlock,newReviewsBlock,1)])
ls=json.loads(launch);expectedLS=copy.deepcopy(oldLaunch)
expectedLS.update(allocationGCPPath=str(D/'root-allocation.json'),nativeSpecSHA256=NH,launcherSHA256=LH,reviewInputs=expectedReviews)
assert ls==expectedLS
assert al['authorized'] is False and al['candidateAuthorized'] is True and ls['candidateAuthorized'] is True
assert al['rootAuthorizationReference']==ls['rootAuthorizationReference']=='UNBOUND_ROOT_NATIVE_GRANT_SHA256'
assert ls['allocationSHA256']=='UNBOUND_ROOT_ALLOCATION_SHA256'
assert ns['sourceOnlyNativeAuthorized'] is False and ns['native']=='NOT_RUN' and ns['status']==ls['status']=='SOURCE_ONLY_REQUIRES_SEPARATE_ROOT_GRANT'
assert ns['attempt']==ls['attempt']==al['attempt']=='bookmark-candidate-r6-20261208'
assert ns['sourceBytes']==82759 and ns['wholeComponentFiles']==5 and ns['methods']==15 and len(ns['inputs'])==23
assert ns['baselineDisposition']==al['baselineDisposition']==oldNS['baselineDisposition']
assert ns['controllerSHA256']==ls['controllerSHA256']==al['controllerSHA256']=='5d3217391f8834d762675114ac4ec225df9c02b9106d3cd801b76e9954d21074'
assert ls['supervisorSHA256']==al['supervisorSHA256']=='55d3913a56f1d1e0c324c35768781946d605adbb6c90c237374c56cb776b5788'
reviews=[]
for name,x in expectedReviews.items():
 raw=read(x['path']);assert sha(raw)==x['sha256'];reviews.append({'label':name,**row(x['path'],raw)})
component=json.loads(read(S/'inputs/original-component.json'));componentInputs=[]
for x in component['files']:
 p=S/'inputs/original-blobs'/x['sha'];raw=read(p);assert len(raw)==x['bytes'] and sha(raw)==x['sha256'];componentInputs.append({'relative':x['relative'],**row(p,raw)})
assert len(componentInputs)==5 and sum(x['bytes'] for x in componentInputs)==82759
assert read(S/'run_original_revision_bookmarks.py')==read(S/'inputs/original-blobs/c56a83df319dcbf11fb00247b9b131932d51ff2b')
copies=[];groups=[]
for name in ['remote_supervisor.py','control_bootstrap.py','read_native_closure.py','cancel_native.py','existing-ubuntu-mac1-route-r3.json']:
 raw=read(O/name);plans[D/name]=raw;copies.append({'original':row(O/name,raw),'copy':row(D/name,raw),'completeBytesEqual':True})
 if name.endswith('.py'):groups.append({'file':name,'functionCount':len(funcs(raw.decode())),'allWholeFunctionsExact':True})
for p in plans:assert not os.path.lexists(p)
D.mkdir(mode=0o700)
written=[write(p,b) for p,b in plans.items()]
for x in protected.values():
 raw=read(x['path']);assert len(raw)==x['bytes'] and sha(raw)==x['sha256']
assert not os.path.lexists(D/'root-allocation.json') and not os.path.lexists(D/'launch-spec.json')
assert not os.path.lexists(O/'root-allocation.json') and not os.path.lexists(O/'launch-spec.json')
proof={'schema':'pinkha.bookmark15-r6-inert-runtime-data-binding/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'sourceCommit':'8f7b7af1e0f15d75db44e0f6895952325490819e','peerPublicCommit':pr['commit'],'currentRoleAuthority':row(rolePath),'sourceFreeze':row(freezePath),'derivatives':written,'wholeForwardReverseChains':chains,'copiedOriginals':copies,'expectedJSONMaps':{'nativeSpec':expectedNS,'rootAllocation':expectedAL,'launchSpec':expectedLS},'actualJSONMapsExact':True,'launcherChangedASTAssignmentsOnly':changedAST,'all18LauncherFunctionsUnchanged':True,'originalOuterFunctionGroups':groups,'controllerAndSupervisorUnchanged':True,'original5ComponentInputs':componentInputs,'computedComponentBytes':82759,'all15MethodsAndOriginal24MiBUnchanged':True,'NativeInvocations':0,'newProbes':0,'protectedCount':len(protected),'protectedBodies':list(protected.values()),'full12ReviewInputs':reviews,'originalAuthor':row(origin),'author':row(__file__),'sixOriginalAuthorHelpersExact':True,'actualAllocationAndLaunchAbsent':True,'historicalBaselineAndPhysicalEvidenceProtected':True,'grant':'UNBOUND','wholeSupervisor24MiBAcceptance':'NOT_RUN_FOR_R6','publicationClassification':'Safe source and exact metadata only. No raw canonical or payload bodies.'}
proofRow=write(D/'complete-original-runtime-data-binding-inverse-r1.json',(json.dumps(proof,sort_keys=True,indent=2)+'\n').encode())
markers=[]
for name in ['root-allocation.template.json','launch-spec.template.json']:
 raw=read(D/name)
 for token in ['UNBOUND_ROOT_NATIVE_GRANT_SHA256','UNBOUND_ROOT_ALLOCATION_SHA256']:
  start=0
  while True:
   at=raw.find(token.encode(),start)
   if at<0:break
   markers.append({'file':str(D/name),'token':token,'byteOffset':at,'bytes':len(token)});start=at+len(token)
entry={'schema':'pinkha.bookmark15-r6-runtime-binding-entry/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'owner':'agent-e5f3e53795564c35a8d9e0db3f7368b4','run':'chat-3c33b21eeb3f4aae90058dc1f3074308','task':'1221275045435624','status':'INERT_CURRENT_ROLE_AND_REVIEWS_BOUND_ONE_ROOT_NATIVE_GRANT_PENDING','runtimeSourceOwner':'Root retains immutable source8f7b; Engine owns only exact runtime binding and eventual granted operation','sourceCommit':proof['sourceCommit'],'peerPublicCommit':pr['commit'],'currentRoleAuthority':row(rolePath),'originalAuthor':row(origin),'author':row(__file__),'completeInverse':proofRow,'derivatives':written,'originalController':row(S/'run_original_revision_bookmarks.py'),'originalComponent':row(S/'inputs/original-component.json'),'componentBytes':82759,'methods':15,'wrapperMemoryLimitBytes':24*1024**2,'allRuntimeHelpersUnchanged':True,'rootControllerReview':row(rootReviews[0][0]),'rootOuterReview':row(rootReviews[1][0]),'independentSourcePeer':row(peerPath),'independentPeerPublicReadback':row(readbackPath),'grant':'UNBOUND','grantMarkers':markers,'preparedAllocationAuthorized':False,'actualAllocationAndLaunchAbsent':True,'Native':'NOT_RUN','proposedActualBindingDirectory':str(R/'execution-bound-r1'),'oneUseMaximum':1,'automaticRetry':False,'newRuntimeControls':0,'privateCanonicalBodiesPublished':False}
entryRow=write(R/'RUNTIME_BINDING_ENTRY_R6.json',(json.dumps(entry,sort_keys=True,indent=2)+'\n').encode())
print(json.dumps({'entry':entryRow,'proof':proofRow,'derivatives':written,'protectedCount':len(protected),'wholeChains':len(chains),'wholeOperations':sum(len(x['operations']) for x in chains),'helpers':6,'runtimeHelpers':18,'currentRole':row(rolePath),'Native':'NOT_RUN','actualAllocationAndLaunchAbsent':True}))
