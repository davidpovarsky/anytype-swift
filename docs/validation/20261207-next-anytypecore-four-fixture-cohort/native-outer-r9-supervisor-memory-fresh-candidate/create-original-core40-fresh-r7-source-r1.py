#!/usr/bin/env python3
import ast,datetime,hashlib,json,os,re,stat,subprocess,sys
from pathlib import Path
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

B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a');A=B/'anytypecore-four-fixture-cohort-preclaim'
OLDN=A/'native-controller-r7-supervisor-memory-lifetime';OLDO=A/'native-outer-r8-supervisor-memory-lifetime';OLDP=OLDO/'candidate'
N=A/'native-controller-r8-supervisor-memory-fresh-candidate';O=A/'native-outer-r9-supervisor-memory-fresh-candidate';P=O/'candidate'
I=json.loads(sys.argv[1]);assert I['gitHead']=='7fa33c7a21f53a6bb466e2173c1c2113979f5ac1'
assert not os.path.lexists(N) and not os.path.lexists(O)
proc=subprocess.run(['ps','-eo','pid,ppid,pgid,args'],capture_output=True,text=True,timeout=5);assert proc.returncode==0
matches=[l for l in proc.stdout.splitlines() if any(str(p) in l for p in (N,O))];assert matches==[],matches
HB=Path('/var/lib/project-heartbeat/sessions/7853a1da0910baa288f733d9bac9188b--chat-3c33b21eeb3f4aae90058dc1f3074308.json')
hb=json.loads(rd(HB));assert hb['agent_id']=='agent-e5f3e53795564c35a8d9e0db3f7368b4' and hb['run']=='chat-3c33b21eeb3f4aae90058dc1f3074308'
protected=[]
for root in (OLDN,OLDO):
 for p in sorted(root.rglob('*')):
  assert not p.is_symlink()
  if p.is_file():protected.append(info(p))
assert len(protected)<=2048 and sum(x['bytes'] for x in protected)<=64*1024**2
rolepath=B/'current-native-role-dispositions-20261208-0724-r1/root-current-bookmark-baseline15-role-floor-r1.json'
role=rd(rolepath,'3abfada6352c85633378410d435f7edd0f2fbb40795450e2463c35a7e8d060f1');roleobj=json.loads(role)
assert roleobj['totalDiskMiB']==3104 and roleobj['totalMemoryMiB']==3072
ct='UNBOUND_ROOT_CORE40_CANDIDATE_R7_SOURCE_REVIEW';ot='UNBOUND_ROOT_CORE40_CANDIDATE_R7_OUTER_REVIEW'
oldController=OLDN/'candidate/run_original_anytypecore_cohort.py';oc=rd(oldController,'8709baa5013fbe6dab69e727edf06ea4c5331b8bd90be9131e45633dcea3cbae')
oldNS=rd(OLDP/'native-spec.execution-bound.json','3fad1fbde013007c2d88179f64d84c313cb326820a771a73eedf92a14156923c')
oldAlloc=rd(OLDP/'root-allocation.review-bound.template.json','97cd08ae3eda5f8269b7f334a89796ab3dd8430e74656ed25b0801895f17eaf3')
oldLaunch=rd(OLDP/'launch-spec.review-bound.template.json','ab3ecf688dd7cae40a7bb15b4d812b773453681bba9bea344f73f30d4b5d8a35')
planned={};chains=[];functionProof=[]
controller=derivative(oldController,N/'candidate/run_original_anytypecore_cohort.py',[('candidate-r6','candidate-r7',3)])
CH=sha(controller.encode());assert funcs(controller)==funcs(oc.decode()) and len(funcs(controller))==43
outerExpected={'remote_supervisor.py':'af4ea0ec7cdceb83decd37ea09798ca965c7ba119827067d0af8c67ff5c40505','control_bootstrap.py':'a62333b033f0b12c722c894a9392dc26aff7aab635a8d6027d547cc4b2db61a5','cancel_native.py':'b485d1418b376d4600ffcd1ccf6b0de170cb243821460ebd508df66ef4486062','read_native_closure.py':'2c8c27df7092c221a6cf5858e7a54460e4286882528e451aae5bf9ae8b7a4a82'}
outerNew={}
for name,expected in outerExpected.items():
 text=rd(OLDP/name,expected).decode();maps=[('candidate-r6','candidate-r7',{'remote_supervisor.py':3,'control_bootstrap.py':3,'cancel_native.py':2,'read_native_closure.py':3}[name])]
 n=text.count(sha(oc));assert n in (0,1)
 if n:maps.append((sha(oc),CH,n))
 new=derivative(OLDP/name,P/name,maps);outerNew[name]=sha(new.encode())
 assert funcs(text)==funcs(new)
assert CH in planned[P/'remote_supervisor.py'].decode() and CH in planned[P/'control_bootstrap.py'].decode()
ns=json.loads(oldNS);originalNS=json.loads(oldNS);ns['attempt']='core40-candidate-r7-20261208'
ns['work']=ns['work'].replace('candidate-r6','candidate-r7');ns['control']=ns['control'].replace('candidate-r6','candidate-r7');ns['controllerSHA256']=CH
ns['sourceReview']['newControllerReview']=ct;ns['executionBinding']['currentRoleAuthority']=info(rolepath,role)
notes={'root':'Current Root source256/256 under Root3abfada6; CoreR7 preparation is source only and does not reuse the separately held Bookmark baseline Native allocation.','research':'Current original Research source64/256 under Root3abfada6. Physical evidence and historical ownership remain protected.','pdf':'Current original PDF/Atomic source160/256 under Root3abfada6. Physical evidence and historical ownership remain protected.'}
for peer in ns['peers']:peer['note']=notes[peer['label']]
assert ns['executionBinding']['sourceAuthority']==originalNS['executionBinding']['sourceAuthority']
native=derivative(OLDP/'native-spec.execution-bound.json',P/'native-spec.execution-bound.json',[(oldNS.decode(),js(ns).decode(),1)])
NH=sha(native.encode())
launcherPath=OLDP/'gcp_launcher.review-bound.py';oldLauncher=rd(launcherPath,'365e8f93ce32cfcc3c5c8ee70f532436077767424f591d2fbab4fb2b0314d1db')
maps=[('candidate-r6','candidate-r7',3),(OLDN.name,N.name,2),(OLDO.name,O.name,2),
('bb45bbe0357dc35cffb663650f178db5ee652737495c06409bd124de0bf1c03b',ct,1),
('794ef3f86be5344d1d9bc38d522d96d8e3b95425fcbf3efdbe12359dde189e4a',ot,1)]
for oldsha,newsha in [(sha(oc),CH),(sha(oldNS),NH)]+[(outerExpected[k],outerNew[k]) for k in outerExpected]:
 n=oldLauncher.decode().count(oldsha);assert n in (0,1),(oldsha,n)
 if n:maps.append((oldsha,newsha,n))
launcher=derivative(launcherPath,P/'gcp_launcher.template.py',maps);LH=sha(launcher.encode())
assert funcs(launcher)==funcs(oldLauncher.decode()) and len(funcs(launcher))==18
assert 'NATIVE_SPEC_SHA="'+NH+'"' in launcher
alloc=json.loads(oldAlloc);alloc.update(attempt=ns['attempt'],controllerSHA256=CH,specSHA256=NH,supervisorSHA256=outerNew['remote_supervisor.py'],rootSourceReviewSHA256=ct)
allocation=derivative(OLDP/'root-allocation.review-bound.template.json',P/'root-allocation.template.json',[(oldAlloc.decode(),js(alloc).decode(),1)])
AH=sha(allocation.encode())
launch=json.loads(oldLaunch);launch.update(attempt=ns['attempt'],workspace=ns['work'],control=ns['control'],allocationGCPPath=str(P/'root-allocation.json'),allocationSHA256=AH,controllerSHA256=CH,nativeSpecSHA256=NH,supervisorSHA256=outerNew['remote_supervisor.py'],bootstrapSHA256=outerNew['control_bootstrap.py'],cancelReaderSHA256=outerNew['cancel_native.py'],closureReaderSHA256=outerNew['read_native_closure.py'],launcherSHA256=LH,rootSourceReviewSHA256=ct,peers=ns['peers'],gcpExecutionDirectory=str(B/'anytypecore-cohort40-native-execution/core40-candidate-r7-20261208'))
launch['reviewInputs']['controller']={'path':str(N/'root-controller-source-review-r1.json'),'sha256':ct}
launch['reviewInputs']['whole-new-outer-review']={'path':str(O/'root-whole-outer-source-review-r1.json'),'sha256':ot}
launchText=derivative(OLDP/'launch-spec.review-bound.template.json',P/'launch-spec.template.json',[(oldLaunch.decode(),js(launch).decode(),1)])
assert len(chains)==9
assert ns['resultPolicy']['candidateAuthorized'] is alloc['authorized'] is alloc['candidateAuthorized'] is launch['candidateAuthorized'] is launch['nativeAllocation'] is False
assert ns['executionBinding']['MacActionsAuthorized'] is ns['executionBinding']['NativeAuthorized'] is ns['executionBinding']['currentMac24MiBMemoryAcceptance'] is False
assert alloc['rootAuthorizationReference']==launch['rootAuthorizationReference']==ns['executionBinding']['actualNativeGrant']=='UNBOUND_SEPARATE_ROOT_NATIVE_GRANT'
assert ns['methods']==40 and len(ns['expectedCases'])==40 and ns['originalPackage']['phaseFiles']==72 and len(ns['inputs'])==16
assert ns['dependencies']['pins']==3 and ns['dependencies']['trackedEntries']==1028
assert ns['source']=='0af837576d9632f208adab56ce87892be64113cc' and ns['baselineOutcomeDispositionSHA256']=='ccc44b2a01ba4c4767e367b80946edbfd396b161ac623510a18be387c94c5448'
assert (ns['nativeDiskBytes'],ns['nativeMemoryBytes'],ns['sourceDiskBytes'],ns['sourceMemoryBytes'])==(2684354560,2147483648,67108864,268435456)
assert all(ns[k]==originalNS[k] for k in ('expectedCases','inputs','dependencies','originalPackage','resultPolicy','timeoutsSeconds','lifecycle','ownership'))
assert alloc['baselineOutcomeDispositionSHA256']==launch['baselineOutcomeDispositionSHA256']==ns['baselineOutcomeDispositionSHA256']
assert json.loads(rd(OLDN/'inputs/qualified-baseline-disposition.json'))['baseline']['comparativeBaselineQualified'] is False
historical=[]
for k,x in launch['reviewInputs'].items():
 if k in ('controller','whole-new-outer-review'):continue
 b=rd(x['path'],x['sha256']);historical.append({'label':k,**info(x['path'],b)})
assert len(historical)==26
inputRows=[]
for x in ns['inputs']:
 p=OLDN/'inputs'/x['path'];b=rd(p,x['sha256']);assert len(b)==x['bytes'];planned[N/'inputs'/x['path']]=b;inputRows.append({'payloadPath':x['path'],'original':info(p,b),'successor':info(N/'inputs'/x['path'],b)})
route=OLDP/'existing-ubuntu-mac1-route-r3.json';routeRaw=rd(route,launch['routeBindingSHA256']);planned[P/route.name]=routeRaw
assert len(planned)==26
for name in ('root-allocation.json','launch-spec.json','one-use-dispatch-start-r7.json'):assert not os.path.lexists(P/name)
assert not os.path.lexists(Path(launch['gcpExecutionDirectory']))
authorBody=Path(__file__).read_bytes();authorOriginal=OLDO/'create-original-reviewed-current-role-binding-r1.py'
assert sha(rd(authorOriginal))=='1f683e093e3d601e29f5a52c8b5140192a1d90d9debf25af8ef20abc9432f372'
assert funcs(authorBody.decode())==funcs(rd(authorOriginal).decode()) and len(funcs(authorBody.decode()))==9
jsonChanges={}
for label,before,after in [('nativeSpec',originalNS,ns),('allocation',json.loads(oldAlloc),alloc),('launch',json.loads(oldLaunch),launch)]:
 stack=[('',before,after)];changes=[]
 while stack:
  at,a,b=stack.pop()
  if isinstance(a,dict) and isinstance(b,dict):
   assert set(a)==set(b),(label,at,set(a)^set(b));stack.extend((at+'/'+str(k),a[k],b[k]) for k in sorted(a))
  elif isinstance(a,list) and isinstance(b,list):
   assert len(a)==len(b),(label,at);stack.extend((at+'/'+str(i),x,y) for i,(x,y) in enumerate(zip(a,b)))
  elif a!=b:changes.append({'path':at,'before':a,'after':b})
 jsonChanges[label]=changes
sourceRows=[write(p,b) for p,b in planned.items()]
authorRow=write(O/'create-original-core40-fresh-r7-source-r1.py',authorBody)
for x in protected:assert info(x['path'])==x
assert all(not os.path.lexists(p) for p in (P/'root-allocation.json',P/'launch-spec.json',Path(launch['gcpExecutionDirectory']),N/'root-controller-source-review-r1.json',O/'root-whole-outer-source-review-r1.json'))
proof={'schema':'pinkha.core40.original-fresh-candidate-r7-source-freeze/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'agent':'agent-e5f3e53795564c35a8d9e0db3f7368b4','run':'chat-3c33b21eeb3f4aae90058dc1f3074308','rootInstruction':'Root authorized a distinct original CoreR7 namespace/data successor after consumed R6/e711 refusal; source only. Original24MiB supervisor limit, accepted memory-lifetime fix, e784 sampler, all40 methods/72 files and original guards remain. No new harness, tests or Native allocation.','freshAsana':I['asana'],'freshGitHead':I['gitHead'],'freshHB':{'path':str(HB),'agent_id':hb['agent_id'],'run':hb['run'],'stage':hb.get('stage')},'freshGCPNewScopeWriters':matches,'currentRoleAuthority':info(rolepath,role),'ownExistingHeldNativeBelongsOnlyToBookmark':True,'newCoreNativeGranted':False,'sourceMiB':[64,256],'historicalSources':{'controller':info(oldController,oc),'nativeSpec':info(OLDP/'native-spec.execution-bound.json',oldNS),'launcher':info(launcherPath,oldLauncher),'author':info(authorOriginal)},'outputs':sourceRows,'protectedOriginals':protected,'protectedCount':len(protected),'protectedBytes':sum(x['bytes'] for x in protected),'chains':chains,'indexedWholeForwardReverse':True,'functionGroups':functionProof,'all43NativeFunctionsExact':True,'all12SupervisorFunctionsIncludingMemoryFixExact':True,'all18LauncherAndFiveBootstrapAndFiveClosureHelpersExact':True,'originalNineAuthorHelpersExact':True,'jsonFieldChanges':jsonChanges,'original16Inputs':inputRows,'original26HistoricalReviews':historical,'exactOriginal40Cases':ns['expectedCases'],'samplerFromAcceptedOriginalR6Unchanged':sha(funcs(controller)['allocated_owned_bytes'].encode()),'originalSupervisorMemoryLimitBytes':25165824,'original40Methods72SourceFilesThreePins1028EntriesUnchanged':True,'comparativeBaselineQualified':False,'actualRootReviewHashes':'UNBOUND','actualAllocationPathsAbsent':True,'MacInvocations':0,'nativeInvocations':0,'newProbes':0,'physicalDeletion':False,'author':authorRow,'publicationClassification':'Only source/input code and own source-derived evidence are included. No raw runtime foreign lease bodies, wire envelopes or archives.'}
fr=write(O/'complete-original-fresh-candidate-r7-source-freeze-r1.json',js(proof))
delivery={'schema':'pinkha.core40.original-fresh-candidate-r7-source-delivery/1','atUTC':proof['atUTC'],'attempt':ns['attempt'],'source':ns['source'],'controller':info(N/'candidate/run_original_anytypecore_cohort.py'),'nativeSpec':info(P/'native-spec.execution-bound.json'),'launcher':info(P/'gcp_launcher.template.py'),'supervisor':info(P/'remote_supervisor.py'),'freeze':fr,'author':authorRow,'outputCount':26,'originalInputCount':16,'methods':40,'phaseFiles':72,'allRuntimeFunctionsUnchanged':True,'sourceOnly':True,'CoreNativeAllocation':False,'candidateGrant':'UNBOUND','currentRoleAuthority':info(rolepath,role),'original24MiBPreserved':True,'comparativeBaselineQualified':False,'retainedConsumedFailure':'R6/e711 and job_aff582e212e3 remain immutable; no replay/reuse.'}
dr=write(O/'SOURCE_DELIVERY.json',js(delivery));pubRows=sourceRows+[authorRow,fr,dr]
prefix='docs/validation/20261207-next-anytypecore-four-fixture-cohort/'
entries=[]
for x in pubRows:
 p=Path(x['path']);b=rd(p);entries.append({**x,'localPath':str(p),'path':prefix+str(p.relative_to(A)),'gitBlobSHA':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest(),'content':b.decode()})
packet=write(O/'source-publication-inputs-r7.json',js({'base':I['gitHead'],'entries':entries}))
print(json.dumps({'freeze':fr,'delivery':dr,'author':authorRow,'publicationPacket':packet,'fullPublicBodies':len(pubRows),'fullPublicBytes':sum(x['bytes'] for x in pubRows),'controller':delivery['controller'],'nativeSpec':delivery['nativeSpec'],'launcher':delivery['launcher'],'supervisor':delivery['supervisor'],'protected':len(protected),'functionGroups':[{'functionCount':x['functionCount'],'unchangedCount':x['unchangedCount']} for x in functionProof],'NativeInvocations':0}))
