from pathlib import Path
import ast,json,hashlib,datetime,os,stat,re,copy,difflib,sys
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a');T=B/'task-stream-completion-preclaim'
N=T/'native-controller-r8-private-work4';O=T/'native-outer-r7-private-work4'
N9=T/'native-controller-r9-current-engine-work5';O8=T/'native-outer-r8-current-engine-work5'
AGENT='agent-e5f3e53795564c35a8d9e0db3f7368b4';RUN='chat-3c33b21eeb3f4aae90058dc1f3074308'
OLD_AGENT='agent-3f0aa566e5f5467cb3a39b8f30884658';OLD_RUN='chat-f5a7a372d31b4181a25a185af4a8ccc8'
OLD_ATTEMPT='baseline-r4-20261207-1100';ATTEMPT='baseline-r5-20261208-0700'
OLD_WORK='/Users/m1/builds/pinkha-next-task-stream-completion-r4-255b921a'
WORK='/Users/m1/builds/pinkha-next-task-stream-completion-r5-255b921a'
MARK='UNBOUND_ROOT_CONTROLLER_SOURCE_REVIEW_SHA256'
def sha(b):return hashlib.sha256(b).hexdigest()


def rd(p,expected=None):
 p=Path(p);a=p.lstat();assert stat.S_ISREG(a.st_mode) and not p.is_symlink()
 b=p.read_bytes();z=p.lstat();assert (a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(z.st_dev,z.st_ino,z.st_size,z.st_mtime_ns,z.st_ctime_ns)
 if expected:assert sha(b)==expected,str(p)
 return b


def info(p,b=None):
 p=Path(p);b=rd(p) if b is None else b;return {'path':str(p),'bytes':len(b),'sha256':sha(b)}


def write(p,b):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(b)
 assert rd(p)==b
 return info(p,b)


def js(v):return (json.dumps(v,indent=2,sort_keys=True,ensure_ascii=False)+'\n').encode()


def funcs(t):
 lines=t.splitlines(keepends=True)
 return {n.name:''.join(lines[n.lineno-1:n.end_lineno]) for n in ast.parse(t).body if isinstance(n,ast.FunctionDef)}


def inverse(old,new,changes):
 now=new
 for op in reversed(changes):
  assert sha(now.encode())==op['afterSHA256']
  for p in reversed(op['newPositions']):
   assert now[p:p+len(op['new'])]==op['new']
   now=now[:p]+op['old']+now[p+len(op['new']):]
  assert sha(now.encode())==op['beforeSHA256']
 assert now==old


def replace(t,a,b,changes,expected=None):
 n=t.count(a);assert n>0 and (expected is None or n==expected),(a[:100],n,expected)
 ps=[m.start() for m in re.finditer(re.escape(a),t)];out=t.replace(a,b)
 changes.append({'old':a,'new':b,'count':n,'oldPositions':ps,'newPositions':[x+i*(len(b)-len(a)) for i,x in enumerate(ps)],'beforeSHA256':sha(t.encode()),'afterSHA256':sha(out.encode())})
 return out


def derivative(src,dst,maps,allowed_functions=()):
 old=rd(src).decode();new=old;steps=[]
 for a,b,count in maps:new=replace(new,a,b,steps,count)
 inverse(old,new,steps)
 if str(src).endswith('.py'):
  fo=funcs(old);fn=funcs(new);assert set(fo)==set(fn)
  changed=[k for k in fo if fo[k]!=fn[k]];assert set(changed)<=set(allowed_functions),(str(src),changed)
  functionProof.append({'original':str(src),'successor':str(dst),'changedFunctions':changed,'unchangedFunctionHashes':{k:sha(v.encode()) for k,v in fo.items() if k not in changed},'unchangedCount':len(fo)-len(changed),'functionCount':len(fo)})
  ast.parse(new)
 planned[Path(dst)]=new.encode();chains.append({'original':info(src),'output':info(dst,new.encode()),'operations':steps,'fullInverseExact':True})
 return new


I=json.loads(sys.argv[1])
authority_path=T/'root-current-engine-original-taskstream-source-continuation-20261208-r1.json'
authority=json.loads(rd(authority_path,'fb94363bf087bf38d4f259574a226d031dec4d5863e903aa99924eaaeef7da8c'))
assert authority['agent']==AGENT and authority['run']==RUN and authority['sourceOnly'] is True
assert authority['newNativeAuthorized'] is False and authority['newMacActionAuthorized'] is False
assert I['gitHead']==authority['freshGitProductHead']=='9814137d01da38b46b20e7fe2f5425186a6a3105'
assert I['asana']['gid']=='1221207814312314'
assert I['asana']['modified_at']=='2026-12-07T16:39:32.555Z'
floor_path=B/'core40-current-native-admission-r5-root/root-current-held-peer-envelopes-20261208-0639-r1.json'
floor=json.loads(rd(floor_path,'f1496663a2f37a8c9663c38c59e948ad466279cb36dfb6297527f610f5235a03'))
assert not os.path.lexists(N9) and not os.path.lexists(O8)
live=[]
for p in Path('/proc').glob('[0-9]*/cmdline'):
 try:
  b=p.read_bytes()
  if str(N9).encode() in b or str(O8).encode() in b:live.append(int(p.parent.name))
 except (FileNotFoundError,PermissionError,ProcessLookupError):pass
assert not live
hbpath=Path('/var/lib/project-heartbeat/sessions/7853a1da0910baa288f733d9bac9188b--chat-3c33b21eeb3f4aae90058dc1f3074308.json')
hb=json.loads(rd(hbpath));assert hb['agent_id']==AGENT and hb['run']==RUN
protected=[info(p) for root in (N,O) for p in sorted(root.rglob('*')) if p.is_file() and not p.is_symlink()]
fresh={'atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'agent':AGENT,'run':RUN,
 'asana':{'gid':I['asana']['gid'],'modified_at':I['asana']['modified_at'],'completeNotesSHA256':sha(I['asana']['notes'].encode())},
 'gitProductHead':I['gitHead'],'sourceAuthority':info(authority_path),'scopePathsPreviouslyAbsent':[str(N9),str(O8)],
 'matchingProcesses':live,'heartbeat':hb,'newMacActions':0,'newNativeActions':0}
planned={};chains=[];functionProof=[]
origController=N/'run_original_task_stream_baseline.py'
oldch='fe05444a3535bdd58e5156227adc84e8e2befe6f3bb3ce06359e9c9d8e77ef3f'
ct=rd(origController,oldch).decode()
oldf=funcs(ct)['protected_resolve_failure_snapshot']
assert '11417a18a9c1686b71cc09ff10491040a1107ae1b1aafa9a7fc2c916afd1feaf' in oldf
a='assert owner["agent_id"]==AGENT and owner["conversation_id"]==CONVERSATION'
assert oldf.count(a)==1
newf=oldf.replace(a,'assert owner["agent_id"]=="'+OLD_AGENT+'" and owner["conversation_id"]==CONVERSATION')
controller=derivative(origController,N9/'run_original_task_stream_baseline.py',[
 ('AGENT = "'+OLD_AGENT+'"','AGENT = "'+AGENT+'"',1),('RUN = "'+OLD_RUN+'"','RUN = "'+RUN+'"',1),
 (OLD_WORK,WORK,1),('native-r4','native-r5',1),(OLD_ATTEMPT,ATTEMPT,1),
 ('agent-ebb7b5e133444fe2b05edab1e3730b6d','agent-8af61d3d52e94198b2d2a0e250635bbb',1),
 (oldf,newf,1)],('validate_controls','protected_resolve_failure_snapshot'))
cf=funcs(controller);oldcf=funcs(ct)
assert cf['protected_resolve_failure_snapshot']==newf
assert newf.replace('assert owner["agent_id"]=="'+OLD_AGENT+'" and owner["conversation_id"]==CONVERSATION',a)==oldf
assert all(cf[k]==v for k,v in oldcf.items() if k not in ('validate_controls','protected_resolve_failure_snapshot'))
CH=sha(controller.encode())
common=[(OLD_WORK,WORK,None),('native-r4','native-r5',None),(OLD_ATTEMPT,ATTEMPT,None)]
supervisor=derivative(O/'remote_supervisor.py',O8/'remote_supervisor.py',common+[
 (OLD_AGENT,AGENT,1),(OLD_RUN,RUN,1),(oldch,CH,1)])
bootstrap=derivative(O/'control_bootstrap.py',O8/'control_bootstrap.py',common+[
 (OLD_AGENT,AGENT,1),(OLD_RUN,RUN,1),(oldch,CH,1)],('main',))
closure=derivative(O/'read_native_closure.py',O8/'read_native_closure.py',common)
cancel=derivative(O/'cancel_native.py',O8/'cancel_native.py',[
 ('native-r4','native-r5',1),(OLD_ATTEMPT,ATTEMPT,1)])
SH,BH,CLH,CAH=map(lambda x:sha(x.encode()),(supervisor,bootstrap,closure,cancel))
oldnative=rd(N/'native-spec.json','2ae7466442fdf73aaf8e4d06b60f2cb6918f15f1ea6dd3d3ba35571ca0121a01').decode()
oldns=json.loads(oldnative);ns=copy.deepcopy(oldns)
ns.update(attempt=ATTEMPT,controllerSHA256=CH,work=WORK,control=oldns['control'].replace('native-r4','native-r5'))
peers=copy.deepcopy(oldns['peers']);roles={x['agent']:x for x in floor['roles']}
for p in peers:
 if p['label']=='pdf':p['agent_id']='agent-8af61d3d52e94198b2d2a0e250635bbb'
 f=roles[p['agent_id']]
 p['diskBytes']=f['diskMiB']*1024**2;p['memoryBytes']=f['memoryMiB']*1024**2
 p['note']='Exact current '+f['label']+' floor '+str(f['diskMiB'])+'/'+str(f['memoryMiB'])+' MiB under Root f1496663; original same-role formula unchanged; no historical owner, lease or physical-byte release.'
ns['peers']=peers
assert [(p['diskBytes']//1024**2,p['memoryBytes']//1024**2) for p in peers]==[(256,256),(2624,2304),(160,256)]
ns['lifecycle']['currentNativeControllerSourceRevision']='Exact accepted WORK4 source with only historical WORK3 owner11417 pinned to original3f0, current e5/run3c33 in fresh WORK5/native-r5, and current peer identity/floors. All original lifecycle functions and every protected old failure remain unchanged.'
ns['transport']='Source-only distinct native-r5 controls, exact '+ATTEMPT+' and create-only WORK5. Separate exact Root source acceptance and one-use Native grant required. Current64/256 source is included once in Engine2624/2304; no TaskStream Native grant. Failed WORK3/cache, all earlier failures and raw67fe remain unchanged.'
for k in oldns:
 if k not in ('attempt','controllerSHA256','work','control','peers','lifecycle','transport'):assert ns[k]==oldns[k],k
assert ns['inputs']==oldns['inputs'] and len(ns['inputs'])==32
assert ns['methods']==13 and ns['wholePackageFiles']==15 and ns['dependencyFiles']==1067
native=derivative(N/'native-spec.json',N9/'native-spec.json',[(oldnative,js(ns).decode(),1)])
NH=sha(native.encode());planned[O8/'native-spec.json']=native.encode()
oldls=json.loads(rd(O/'launch-spec.template.json','ea18a1189d5624c7cf420886262e4f3b27da348718730ec1b305f22692196a7f'))
reviews=copy.deepcopy(oldls['reviewInputs']);historical={k:v for k,v in reviews.items() if k!='controller'}
assert len(historical)==20
histrows=[]
for row in historical.values():
 b=rd(row['path'],row['sha256']);histrows.append(info(row['path'],b))
reviews['controller']={'path':str(N9/'root-controller-source-review-r9.json'),'sha256':MARK}
reviews['current-engine-source-succession']={'path':str(authority_path),'sha256':sha(rd(authority_path))}
reviews['current-held-peer-envelopes']={'path':str(floor_path),'sha256':sha(rd(floor_path))}
for k,v in historical.items():assert reviews[k]==v
launcherold=rd(O/'gcp_launcher.template.py','677de5d52fb9a859ff7a742da204362c606b965d6e014a2a8f2c80e08771dc16').decode()
expected_line=next(x for x in launcherold.splitlines() if x.startswith('expected_reviews='))
launcher=derivative(O/'gcp_launcher.template.py',O8/'gcp_launcher.template.py',[
 ('task-stream-completion-preclaim/native-outer-r7-private-work4','task-stream-completion-preclaim/native-outer-r8-current-engine-work5',1),
 ('SOURCE_ROOT=BASE/"task-stream-completion-preclaim/native-controller-r8-private-work4"','SOURCE_ROOT=BASE/"task-stream-completion-preclaim/native-controller-r9-current-engine-work5"',1),
 (OLD_WORK,WORK,1),(OLD_ATTEMPT,ATTEMPT,1),('"/native-r4"','"/native-r5"',1),
 (OLD_AGENT,AGENT,1),(OLD_RUN,RUN,1),(oldch,CH,1),
 ('2ae7466442fdf73aaf8e4d06b60f2cb6918f15f1ea6dd3d3ba35571ca0121a01',NH,1),
 ('dad6150fbad53f08974a3e80a9cbc7d5df7243df0a5c92d6b07b975a8582dfde',SH,1),
 ('01119d360f86d3d7344bb75a43bd8bae67c17cb04613c50e712ddf28211f9627',BH,1),
 ('9412795291a9bb8a6f73ea2e348a4282d750cd0358fc58d4df37ff1f247385a4',CAH,1),
 ('5d5c4c35cda8d189270d5916c88e38274874f9caef2ede8147a9c8a10722bdb4',CLH,1),
 (expected_line,'expected_reviews='+json.dumps(reviews,sort_keys=True,separators=(',',':')),1)])
LH=sha(launcher.encode());assert funcs(launcher)==funcs(launcherold) and len(funcs(launcher))==18
oldallocation=rd(O/'root-allocation.template.json','5e1e49e350edf931200551e16fd12f509bd300a29b452ea03d9794ed974ea90b').decode()
al=json.loads(oldallocation)
al.update(agent_id=AGENT,run=RUN,attempt=ATTEMPT,controllerSHA256=CH,specSHA256=NH,supervisorSHA256=SH)
assert al['authorized'] is False and al['candidateAuthorized'] is False
allocation=derivative(O/'root-allocation.template.json',O8/'root-allocation.template.json',[(oldallocation,js(al).decode(),1)])
newls=copy.deepcopy(oldls)
newls.update(agent_id=AGENT,run=RUN,attempt=ATTEMPT,allocationGCPPath=str(O8/'root-allocation.json'),
 control=ns['control'],controllerSHA256=CH,nativeSpecSHA256=NH,supervisorSHA256=SH,bootstrapSHA256=BH,
 cancelReaderSHA256=CAH,closureReaderSHA256=CLH,launcherSHA256=LH,reviewInputs=reviews,workspace=WORK)
assert newls['candidateAuthorized'] is False and newls['status']=='SOURCE_ONLY_REQUIRES_SEPARATE_ROOT_GRANT'
assert newls['allocationSHA256']=='UNBOUND_ROOT_ALLOCATION_SHA256' and newls['rootAuthorizationReference']=='UNBOUND_ROOT_NATIVE_GRANT_SHA256'
for k in oldls:
 if k not in ('agent_id','run','attempt','allocationGCPPath','control','controllerSHA256','nativeSpecSHA256','supervisorSHA256','bootstrapSHA256','cancelReaderSHA256','closureReaderSHA256','launcherSHA256','reviewInputs','workspace'):assert newls[k]==oldls[k],k
oldlaunch=rd(O/'launch-spec.template.json').decode()
derivative(O/'launch-spec.template.json',O8/'launch-spec.template.json',[(oldlaunch,js(newls).decode(),1)])
route=rd(O/'existing-ubuntu-mac1-route-r3.json','5ba9690482f939e520bf5a03bb172ff6c5772441ad7aaa91d5035a6c8a0ad3b4')
planned[O8/'existing-ubuntu-mac1-route-r3.json']=route
inputrows=[]
for x in ns['inputs']:
 p=N/'inputs'/x['path'];b=rd(p,x['sha256']);assert len(b)==x['bytes']
 planned[N9/'inputs'/x['path']]=b;inputrows.append(info(p,b))
assert len(inputrows)==32 and sum(x['bytes'] for x in inputrows)==438240
pkg=json.loads(planned[N9/'inputs/whole-original-package.json'])
dep=json.loads(planned[N9/'inputs/original-dependency-manifest.json'])
assert pkg['baseline']=='808c5075ab260a57844ba2c5127c7e1299ec9ffe' and pkg['candidate']=='9814137d01da38b46b20e7fe2f5425186a6a3105'
assert pkg['wholePackageFilesPerCohort']==15 and len(pkg['files'])==16 and not pkg['adaptations']
assert sum(len(v['files']) for v in dep.values())==1067
fixture=planned[N9/'inputs/original-blobs/d0795f9a938054f643db83d7fdc065bde28a0088']
assert len(fixture)==19642 and sha(fixture)=='60855bf987f6ee752f496ff079aea8de5c69c2eb72b63ec30683a3b36f8b1ecb'
assert len(re.findall(rb'\bfunc\s+test[A-Za-z0-9_]+\s*\(',fixture))==13
for r in pkg['files']:
 b=planned[N9/('inputs/original-blobs/'+r['sha'])]
 assert len(b)==r['bytes'] and sha(b)==r['sha256']
 assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==r['sha']
for x in protected:assert info(x['path'])==x
for p in planned:assert not os.path.lexists(p)
for p in (O8/'root-allocation.json',O8/'launch-spec.json',B/'task-stream-native-execution'/ATTEMPT):assert not os.path.lexists(p)
original_author=B/'anytypecore-four-fixture-cohort-preclaim/create-original-candidate-r5-successor-source-r1.py'
original_author_body=rd(original_author,'47e01601800d331158f470456154fea398b745a3ef3d0d84bba85c444d638b76').decode()
current_author=Path(__file__);current_author_body=rd(current_author).decode()
assert funcs(original_author_body)==funcs(current_author_body) and len(funcs(current_author_body))==9
N9.mkdir(mode=0o700);O8.mkdir(mode=0o700)
written=[write(p,b) for p,b in planned.items()]
author_copy=write(N9/'create-original-taskstream-current-engine-source-r1.py',current_author_body.encode())
proof={'schema':'pinkha.task-stream-original-current-engine-work5-source/1','atUTC':fresh['atUTC'],
 'freshScope':fresh,'sourceAuthority':info(authority_path),'currentFloorAuthority':info(floor_path),
 'agent':AGENT,'run':RUN,'originalAuthor':OLD_AGENT,'originalRun':OLD_RUN,'originalAuthorshipAndHistoryPreserved':True,
 'newRuntimeAuthorized':False,'MacActions':0,'NativeActions':0,'newProbeProcesses':0,'candidateAuthorized':False,
 'outputs':written,'fullForwardReverseChains':chains,'functionGroups':functionProof,'protectedOriginals':protected,
 'historical20ReviewInputs':histrows,'reviewInputs':reviews,'currentControllerReview':'UNBOUND',
 'original32Inputs':inputrows,'originalInputBytes':438240,'wholePackageFiles':15,'dependencyFiles':1067,
 'originalFixtureMethods':13,'fixtureSHA256':sha(fixture),'originalAll32InputBodiesUnchanged':True,
 'historicalOwnerCorrection':{'function':'protected_resolve_failure_snapshot','ownerSHA256':'11417a18a9c1686b71cc09ff10491040a1107ae1b1aafa9a7fc2c916afd1feaf','historicalAgent':OLD_AGENT,'oldFunctionBody':oldf,'newFunctionBody':newf,'singleHistoricalAssertionInverseExact':True},
 'allOtherNativeFunctionsUnchanged':True,'unchangedNativeFunctionCount':len(cf)-2,'allOriginalLifecycleFunctionsUnchanged':True,
 'all18LauncherHelpersUnchanged':True,'allNineOriginalSourceAuthorHelpersUnchanged':True,'originalSourceAuthor':info(original_author),
 'currentSourceAuthor':author_copy,'currentEngineSourceEnvelopeMiB':[64,256],'includedOnceInCurrentCore40HoldMiB':[2624,2304],
 'newTaskStreamNativeAllocated':False,'futureNativeBudgetMiB':[2048,1536],'heldPeerFloorsCurrent':peers,
 'actualAllocationAndExecutionPathsAbsent':True,'physicalOldFailuresUnchangedAndNotReusable':True,'raw67feStillProtectedAndCounted':True,
 'futureMacPaths':{'control':ns['control'],'work':WORK,'attempt':ATTEMPT},
 'outputHashes':{'controller':CH,'spec':NH,'supervisor':SH,'bootstrap':BH,'cancel':CAH,'closure':CLH,'launcher':LH,
 'allocationTemplate':sha(allocation.encode()),'launchTemplate':sha(js(newls))}}
for x in protected:assert info(x['path'])==x
freeze=write(N9/'complete-original-source-freeze-r1.json',js(proof))
summary={k:v for k,v in proof.items() if k not in ('freshScope','outputs','fullForwardReverseChains','functionGroups','protectedOriginals','historical20ReviewInputs','reviewInputs','original32Inputs','historicalOwnerCorrection')}
summary.update(freeze=freeze,outputFileCount=len(written),outputBytes=sum(x['bytes'] for x in written),fullInverses=len(chains),protectedCount=len(protected),historicalReviewCount=20,currentReviewCount=1,currentAuthorityReferences=2)
proposal=write(N9/'SOURCE_PROPOSAL.json',js(summary))
print(json.dumps({'freeze':freeze,'proposal':proposal,'author':author_copy,'outputs':len(written),'outputBytes':sum(x['bytes'] for x in written),'fullInverses':len(chains),'protected':len(protected),'functionGroups':[{k:v for k,v in x.items() if k!='unchangedFunctionHashes'} for x in functionProof],'hashes':proof['outputHashes']}))
