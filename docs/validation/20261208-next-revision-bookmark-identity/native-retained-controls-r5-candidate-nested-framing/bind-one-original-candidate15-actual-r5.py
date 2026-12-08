from pathlib import Path
import json,hashlib,ast,base64,os,stat,datetime,sys,copy
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
N=B/'engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r5-candidate-nested-framing'
S=N/'candidate';O=S/'outer';D=O/'execution-bound-r1'
GH='e56eb235d3646db4eb41fbcfa4a6105ddc028e42f681ad6847a4761290649248'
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


grantPath=N/'root-one-original-bookmark15-candidate-r5-native-grant-r1.json'
grant=json.loads(read(grantPath));assert sha(read(grantPath))==GH
assert grant['authorized'] is True and grant['attempts']==1 and grant['candidateAuthorized'] is True
assert grant['operator']=='agent-e5f3e53795564c35a8d9e0db3f7368b4' and grant['run']=='chat-3c33b21eeb3f4aae90058dc1f3074308'
assert grant['methods']==15 and grant['cohort']=='candidate' and grant['attempt']=='bookmark-candidate-r5-20261208'
assert grant['nativeDiskBytes']==2560*1024**2 and grant['nativeMemoryBytes']==2048*1024**2
assert grant['sourceMiB']==[64,256] and grant['originalSupervisorMemoryCeilingBytes']==24*1024**2
for x in grant['exactSourcePrerequisites']:
 b=read(x['path']);assert len(b)==x['bytes'] and sha(b)==x['sha256']
rolePath=Path(grant['currentRole']['path']);roleRaw=read(rolePath)
assert len(roleRaw)==4145 and sha(roleRaw)=='7ac5cdf33873fc5f2f21ccbbbac0063e93f3cdfb5232f5f3f9d6bf7914e287dd'
role=json.loads(roleRaw)
assert role['rolesMiB']['engine']['combined']==[2624,2304] and role['rolesMiB']['pdf']['combined']==[160,256]
assert role['rolesMiB']['root']['combined']==[256,256] and role['rolesMiB']['research']['combined']==[64,256]
freezePath=N/'complete-original-bookmark15-candidate-r5-source-freeze-r1.json';freeze=json.loads(read(freezePath))
assert sha(read(freezePath))=='b20c027d00b2f2d771fc7dc9cb11338b002c951464b10ea075b3d084df658cd8'
protected={x['path']:x for x in freeze['protectedBeforeAndAfter']+freeze['outputs']}
protected[str(freezePath)]=row(freezePath)
for x in grant['exactSourcePrerequisites']:protected[x['path']]=row(x['path'])
protected[str(grantPath)]=row(grantPath)
for x in protected.values():
 b=read(x['path']);assert len(b)==x['bytes'] and sha(b)==x['sha256']
origin=B/'engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r1/baseline/outer/bind-one-original-baseline15-actual-r1.py'
assert sha(read(origin))=='7ad94e0b7fc6f8ccd993ba99b9813277dd325bd22be701abea03667e1213dc0d'
assert funcs(read(origin).decode())==funcs(read(__file__).decode()) and len(funcs(read(__file__).decode()))==6
assert not os.path.lexists(D)
assert not os.path.lexists(B/'revision-bookmark-native-execution'/grant['attempt'])
assert not os.path.lexists(O/'root-allocation.json') and not os.path.lexists(O/'launch-spec.json')
plans={};chains=[]
oldNative=read(S/'native-spec.json').decode();oldNS=json.loads(oldNative)
expectedNS=copy.deepcopy(oldNS);expectedNS['currentRoleAuthority']=row(rolePath)
assert expectedNS['peers'][2]['agent_id']=='agent-8af61d3d52e94198b2d2a0e250635bbb'
assert expectedNS['peers'][2]['label']=='pdf'
assert [(x['diskBytes']//1024**2,x['memoryBytes']//1024**2) for x in expectedNS['peers']]==[(256,256),(64,256),(160,256)]
oldRoleBlock=json.dumps(oldNS['currentRoleAuthority'],sort_keys=True,indent=2).replace('\n','\n  ')
newRoleBlock=json.dumps(expectedNS['currentRoleAuthority'],sort_keys=True,indent=2).replace('\n','\n  ')
native=deriv(S/'native-spec.json',D/'native-spec.json',[(oldRoleBlock,newRoleBlock,1)])
ns=json.loads(native);assert ns==expectedNS
NH=sha(native.encode());oldNH=sha(oldNative.encode())
controllerReview=row(N/'root-controller-source-review-r1.json')
outerReview=row(N/'root-whole-outer-source-review-r1.json')
assert controllerReview['sha256']=='38534957aaa2d9520c3e9c242172214f59cfc6ea951430d2d558f4ecf564af70'
assert outerReview['sha256']=='e1aa5e7e5c1f290da3fb796b7c4da457edc66dcd4db2c5a3ef30cdfcee32d7e2'
oldLaunch=json.loads(read(O/'launch-spec.template.json'))
oldReviews=oldLaunch['reviewInputs']
expectedReviews=copy.deepcopy(oldReviews)
expectedReviews['controller']['sha256']=controllerReview['sha256']
expectedReviews['outer']['sha256']=outerReview['sha256']
expectedReviews['current-held-peer-envelopes']={'path':str(rolePath),'sha256':sha(roleRaw)}
reviewOps=[
 ('UNBOUND_ROOT_CONTROLLER_SOURCE_REVIEW_SHA256',controllerReview['sha256'],1),
 ('UNBOUND_ROOT_OUTER_SOURCE_REVIEW_SHA256',outerReview['sha256'],1),
 (oldReviews['current-held-peer-envelopes']['path'],str(rolePath),1),
 (oldReviews['current-held-peer-envelopes']['sha256'],sha(roleRaw),1)]
oldLauncher=read(O/'gcp_launcher.template.py').decode()
oldTransport="TRANSPORT_ROOT=BASE/"+repr(str(O.relative_to(B)))
newTransport="TRANSPORT_ROOT=BASE/"+repr(str(D.relative_to(B)))
launcher=deriv(O/'gcp_launcher.template.py',D/'gcp_launcher.execution-bound.py',[(oldTransport,newTransport,1),(oldNH,NH,1),*reviewOps])
LH=sha(launcher.encode())
assert funcs(oldLauncher)==funcs(launcher) and len(funcs(launcher))==18
oldAST=ast.parse(oldLauncher);newAST=ast.parse(launcher)
assert len(oldAST.body)==len(newAST.body)
changedAST=[]
for a,z in zip(oldAST.body,newAST.body):
 if ast.dump(a,include_attributes=False)!=ast.dump(z,include_attributes=False):
  assert isinstance(a,ast.Assign) and len(a.targets)==1 and isinstance(a.targets[0],ast.Name)
  name=a.targets[0].id;assert name in {'TRANSPORT_ROOT','NATIVE_SPEC_SHA','expected_reviews'}
  assert isinstance(z,ast.Assign) and ast.dump(a.targets[0])==ast.dump(z.targets[0])
  if name=='TRANSPORT_ROOT':
   assert ast.dump(z.value,include_attributes=False)==ast.dump(ast.parse(newTransport).body[0].value,include_attributes=False)
  elif name=='NATIVE_SPEC_SHA':assert ast.literal_eval(z.value)==NH
  else:assert ast.literal_eval(z.value)==expectedReviews
  changedAST.append(name)
assert changedAST==['TRANSPORT_ROOT','NATIVE_SPEC_SHA','expected_reviews']
allocation=deriv(O/'root-allocation.template.json',D/'root-allocation.json',[
 ('"authorized": false','"authorized": true',1),
 (oldNH,NH,1),('UNBOUND_ROOT_NATIVE_GRANT_SHA256',GH,1)])
al=json.loads(allocation);expectedAL=json.loads(read(O/'root-allocation.template.json'))
expectedAL.update(authorized=True,specSHA256=NH,rootAuthorizationReference=GH);assert al==expectedAL
AH=sha(allocation.encode())
launch=deriv(O/'launch-spec.template.json',D/'launch-spec.json',[
 (str(O/'root-allocation.json'),str(D/'root-allocation.json'),1),
 ('UNBOUND_ROOT_ALLOCATION_SHA256',AH,1),
 ('SOURCE_ONLY_REQUIRES_SEPARATE_ROOT_GRANT','ROOT_ALLOCATED_ONE_ORIGINAL_CANDIDATE',1),
 ('UNBOUND_ROOT_NATIVE_GRANT_SHA256',GH,1),
 (oldNH,NH,1),(sha(oldLauncher.encode()),LH,1),*reviewOps])
ls=json.loads(launch);LSH=sha(launch.encode());expectedLS=copy.deepcopy(oldLaunch)
expectedLS.update(allocationGCPPath=str(D/'root-allocation.json'),allocationSHA256=AH,
 status='ROOT_ALLOCATED_ONE_ORIGINAL_CANDIDATE',rootAuthorizationReference=GH,nativeSpecSHA256=NH,launcherSHA256=LH,reviewInputs=expectedReviews)
assert ls==expectedLS
assert ns['sourceOnlyNativeAuthorized'] is False and ns['status']=='SOURCE_ONLY_REQUIRES_SEPARATE_ROOT_GRANT'
assert ns['methods']==ls['methods'] if 'methods' in ls else ns['methods']==15
assert ns['methods']==15 and ns['wholeComponentFiles']==5 and len(ns['inputs'])==23 and ns['sourceBytes']==80840
assert ns['baselineDisposition']==al['baselineDisposition']==grant['baselineDisposition']
assert al['candidateAuthorized'] is ls['candidateAuthorized'] is True
assert ns['attempt']==ls['attempt']==al['attempt']==grant['attempt']
assert ns['controllerSHA256']==ls['controllerSHA256']==al['controllerSHA256']=='b55291a793ce3b60de1307eea8b7ed07d45b8eeca1691009624f2ce623fbf36c'
assert ls['supervisorSHA256']==al['supervisorSHA256']=='f4205d70a544feea10d38c3c7693ca7ad26f0933b0a12237982b2183628c9991'
reviews=[]
for name,x in expectedReviews.items():
 b=read(x['path']);assert sha(b)==x['sha256'];reviews.append({'label':name,**row(x['path'],b)})
assert len(reviews)==6
component=json.loads(read(S/'inputs/original-component.json'));componentInputs=[]
for x in component['files']:
 p=S/'inputs/original-blobs'/x['sha'];raw=read(p);assert len(raw)==x['bytes'] and sha(raw)==x['sha256']
 componentInputs.append({'relative':x['relative'],**row(p,raw)})
assert len(componentInputs)==5 and sum(x['bytes'] for x in componentInputs)==80840
assert read(S/'run_original_revision_bookmarks.py')==read(S/'inputs/original-blobs/05a654bb2639f557feab8d9d80312fb597963d38')
copyNames=['remote_supervisor.py','control_bootstrap.py','read_native_closure.py','cancel_native.py','existing-ubuntu-mac1-route-r3.json']
copies=[]
for name in copyNames:
 raw=read(O/name);plans[D/name]=raw;copies.append({'original':row(O/name,raw),'copy':row(D/name,raw),'completeBytesEqual':True})
for p in plans:assert not os.path.lexists(p)
D.mkdir(mode=0o700)
written=[write(p,b) for p,b in plans.items()]
fixed={'run_original_revision_bookmarks.py':(S/'run_original_revision_bookmarks.py',ns['controllerSHA256']),
       'native-spec.json':(D/'native-spec.json',NH),'remote_supervisor.py':(D/'remote_supervisor.py',ls['supervisorSHA256']),
       'root-allocation.json':(D/'root-allocation.json',AH)}
for x in ns['inputs']:fixed['inputs/'+x['path']]=(S/'inputs'/x['path'],x['sha256'])
files={};inputs=[]
for name,(p,h) in fixed.items():
 raw=read(p);assert sha(raw)==h;files[name]={'bytes':len(raw),'sha256':h,'base64':base64.b64encode(raw).decode()};inputs.append({'payloadPath':name,**row(p,raw)})
assert len(files)==27;decoded=sum(x['bytes'] for x in files.values());assert decoded<=1024**2
payload={'schema':'pinkha.revision-bookmark-native-control-payload/1','agent_id':ls['agent_id'],'conversation_id':ls['conversation_id'],'run':ls['run'],'source':ls['source'],'attempt':ls['attempt'],'files':files}
pb=(json.dumps(payload,sort_keys=True)+'\n').encode();assert len(pb)<=2*1024**2
payloadRow=write(D/'actual-control-payload-candidate15-r5.private.json',pb)
for name,(p,h) in fixed.items():
 raw=read(p);assert sha(raw)==h and base64.b64decode(files[name]['base64'],validate=True)==raw
execdir=B/'revision-bookmark-native-execution'/ls['attempt']
argv=['/usr/bin/python3',str(D/'gcp_launcher.execution-bound.py'),'--launch-spec',str(D/'launch-spec.json'),'--launch-spec-sha256',LSH,'--expected-launcher-sha256',LH]
intent={'schema':'pinkha.bookmark15-one-authorized-native-invocation-intent/1','agent_id':ls['agent_id'],'run':ls['run'],'conversation_id':ls['conversation_id'],
 'attempt':ls['attempt'],'source':ls['source'],'grantSHA256':GH,'maximumInvocations':1,'automaticRetry':False,'candidateAuthorized':True,'argv':argv,
 'gcpExecutionDirectory':str(execdir),'status':'PREPARED_NO_NATIVE_SUBMISSION','liveAdmissionRequired':True,'historicalFailuresAndPhysicalEvidenceProtected':True,
 'baselineDispositionSHA256':grant['baselineDisposition']['sha256'],'baselinePrerequisiteAccepted':True,'baselineProductPass':False,'heldNativeDiskMiB':2560,'heldNativeMemoryMiB':2048,'sourceDiskMiB':64,'sourceMemoryMiB':256,
 'currentPeerMiB':{'root':[256,256],'research':[64,256],'pdf':[160,256]},'currentRoleAuthority':row(rolePath),
 'currentForeignNotice':'Root 7ac5cdf3 commits Engine2624/2304 including source64/256; Root256/256, Research64/256 and PDF160/256 are source-only. Team3104/3072. Original dynamic admission retains current VReader2GiBdisk/3GiBRAM, Lorvexstatic1GiB, unknown canonical2085 and original SDK future obligations, all other live or unresolved foreign commitments, and no inferred owner release.',
 'requiredCandidateAcceptance':'All15 original genuine XCTest methods and assertions; exact80840B component; full custody/closure. Separate actual Native, supervisor, wrapper and memory outcomes;24MiB remains. Accepted baseline17d retains13PASS2FAIL8failure and whole22.75MiB; candidate outcomes remain unknown. All older failures and physical evidence remain protected.'}
intentRow=write(D/'one-use-invocation-intent-candidate15-r5.json',(json.dumps(intent,sort_keys=True,indent=2)+'\n').encode())
for x in protected.values():
 raw=read(x['path']);assert len(raw)==x['bytes'] and sha(raw)==x['sha256']
proof={'schema':'pinkha.bookmark15-candidate-r5-exact-authorized-root-binding/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'grant':row(grantPath),'currentRoleAuthority':row(rolePath),'sourceFreeze':row(freezePath),'derivatives':written,'wholeForwardReverseChains':chains,'copiedOriginals':copies,
 'expectedJSONMaps':{'nativeSpec':expectedNS,'rootAllocation':expectedAL,'launchSpec':expectedLS},'actualJSONMapsExact':True,
 'launcherChangedASTAssignmentsOnly':changedAST,'all18LauncherFunctionsUnchanged':True,'controllerAndSupervisorUnchanged':True,
 'original5ComponentInputs':componentInputs,'computedComponentBytes':80840,'all15MethodsAndOriginal24MiBUnchanged':True,
 'candidateAuthorized':True,'newProbes':0,'NativeInvocations':0,'protectedCount':len(protected),'protectedBodies':list(protected.values()),
 'full6ReviewInputs':reviews,'actual27PayloadInputs':inputs,'privatePayload':payloadRow,'intent':intentRow,'originalAuthor':row(origin),'author':row(__file__),
 'sixOriginalAuthorHelpersExact':True,'historicalBaselineAndPhysicalEvidenceProtected':True,'wholeSupervisor24MiBAcceptance':'UNQUALIFIED',
 'publicationClassification':'Safe exact source and metadata references only. Private payload includes canonical bodies and MUST NOT be publicly uploaded.'}
binding=write(D/'actual-root-binding-inverse-candidate15-r5.json',(json.dumps(proof,sort_keys=True,indent=2)+'\n').encode())
payloadProof=write(D/'actual-payload-double-read-candidate15-r5.json',(json.dumps({'schema':'pinkha.bookmark15-actual27-payload-double-read/1','all27FullBodiesReadTwiceExact':True,'decodedBytes':decoded,'inputs':inputs,'privatePayload':payloadRow,'privateCanonicalBodiesPublished':False,'MacStageOrNativeYet':False},sort_keys=True,indent=2)+'\n').encode())
print(json.dumps({'derivatives':written,'binding':binding,'privatePayload':payloadRow,'payloadProof':payloadProof,'intent':intentRow,'author':row(__file__),'decodedPayloadBytes':decoded,'protected':len(protected),'Native':0}))
