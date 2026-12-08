import ast,datetime,difflib,hashlib,json,os,stat,subprocess,re
from pathlib import Path
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
A=B/'atomic-storage-release-preclaim'
N=A/'native-acceptance-source-r6-protoc-extraction-candidate'
O=A/'native-outer-r6-protoc-extraction-candidate'
S=N/'candidate';D=O/'candidate'
PREFIX='docs/validation/20261207-next-atomic-storage-value-release/'

def sha(b): return hashlib.sha256(b).hexdigest()
def blob(b): return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def ident(s): return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def read(p):
 p=Path(p); s=p.lstat()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink(),str(p)
 b=p.read_bytes()
 assert len(b)==s.st_size and ident(s)==ident(p.lstat()),str(p)
 return b
def info(p,b=None):
 if b is None:b=read(p)
 return {'path':str(p),'bytes':len(b),'sha256':sha(b),'gitBlobSHA':blob(b)}
def encoded(j):return (json.dumps(j,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode()
def transform(p,b,ops):
 initial=b; records=[]
 for old,new,count in ops:
  x=old.encode(); y=new.encode()
  assert b.count(x)==count,(str(p),old,b.count(x),count)
  offsets=[]; start=0
  while True:
   i=b.find(x,start)
   if i<0:break
   offsets.append(i);start=i+len(x)
  before=sha(b);b=b.replace(x,y)
  records.append({'old':old,'new':new,'occurrences':count,'byteOffsetsBefore':offsets,'sha256Before':before,'sha256After':sha(b)})
 back=b
 for r in reversed(records):
  assert sha(back)==r['sha256After']
  assert back.count(r['new'].encode())==r['occurrences']
  back=back.replace(r['new'].encode(),r['old'].encode())
  assert sha(back)==r['sha256Before']
 assert back==initial
 return b,{'parent':info(p,initial),'childBytes':len(b),'childSHA256':sha(b),'operations':records,'wholeForwardAndReverseExact':True}
def functions(b):
 s=b.decode();t=ast.parse(s)
 return {n.name:ast.get_source_segment(s,n).encode() for n in t.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
def reviews(b):
 t=ast.parse(b); v=[n.value for n in t.body if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='expected_reviews' for x in n.targets)]
 assert len(v)==1
 return ast.literal_eval(v[0])




# Existing exact nine-helper authoring mechanism; this program only writes source.

ORIGINAL=A/'native-outer-r3-current-engine-identity/create-root-review-binding-r1.py'
ob=read(ORIGINAL);assert len(ob)==43985 and sha(ob)=='7852da99fe7eee5f66fc0361893fa81efcb43cb916d3f10f43c2d596fe8f82eb'
assert functions(ob)==functions(read(__file__)) and len(functions(ob))==9
authority_dir=B/'current-native-role-dispositions-20261208-0724-r1'
dp=authority_dir/'root-ended-core40-r5-native-forecast-disposition-r1.json';db=read(dp)
hp=authority_dir/'root-current-held-role-floor-after-core40-r5-r1.json';hb=read(hp)
assert len(db)==2926 and sha(db)=='fe25c8e16e6e414fa5083c7a59424dab07d68d7e8956320138aa0dead2c7e21c'
assert len(hb)==1852 and sha(hb)=='50d44d0cf1ad8ce191fcb130875f47e817cfb8009985e40465804f49703ed502'
disposition=json.loads(db);held=json.loads(hb)
assert disposition['ownerAgent']=='agent-e5f3e53795564c35a8d9e0db3f7368b4' and disposition['remainingHeldMiB']==[64,256]
assert disposition['endedNativeFutureGrowthAndMemoryMiB']==[0,0]
assert disposition['original90MacAnd2SSHClosed'] is True and disposition['overallNativeAcceptance'] is False
assert disposition['ownershipReleased'] is False and disposition['physicalBytesFreed']==0 and disposition['leaseMutationAuthorized'] is False
assert held['engineEndedDisposition']=={'path':str(dp),'bytes':len(db),'sha256':sha(db)}
roles={r['role']:r for r in held['roles']}
assert [(roles[k]['diskMiB'],roles[k]['memoryMiB']) for k in ['root','engine','research','atomic']]==[(256,256),(64,256),(2624,2304),(160,256)]
assert held['totalDiskMiB']==3104 and held['totalMemoryMiB']==3072
priorp=O/'root-review-binding-r6.json';priorb=read(priorp);assert len(priorb)==159616 and sha(priorb)=='a2a88ed5bf749844643c3bf935a83d7471f847f56bb7ef7b443879fc09df2f86'
prior=json.loads(priorb);assert len(prior['protectedBeforeAfterExact'])==373
protected={}
for row in prior['protectedBeforeAfterExact']:
 p=Path(row['path']);b=read(p);assert len(b)==row['bytes'] and sha(b)==row['sha256']
 assert blob(b)==row['gitBlobSHA']
 protected[str(p)]=info(p,b)
for c in prior['fullForwardReverseChains']:
 p=Path(c['childPath']);b=read(p);assert len(b)==c['childBytes'] and sha(b)==c['childSHA256'] and blob(b)==c['childGitBlobSHA']
 protected[str(p)]=info(p,b)
for p in [priorp,dp,hp,O/'root-review-binding-public-full-readback-r6.json',O/'root-review-binding-readback-only-leaf-delivery-r6.json',O/'create-root-review-binding-r6.py']:
 protected[str(p)]=info(p)
ancestors={os.getpid()};cur=os.getppid()
while cur>1 and cur not in ancestors:
 ancestors.add(cur)
 try:cur=int(Path('/proc/'+str(cur)+'/stat').read_text().split(') ',1)[1].split()[1])
 except (OSError,ValueError,IndexError):break
ps=subprocess.run(['ps','-eo','pid=,ppid=,args='],capture_output=True,text=True,check=True,timeout=5).stdout
matches=[]
for line in ps.splitlines():
 z=line.strip().split(None,2)
 if len(z)==3 and int(z[0]) not in ancestors and any(str(p) in z[2] for p in [N,O]):matches.append({'pid':int(z[0]),'ppid':int(z[1]),'args':z[2]})
assert not matches,matches
ownhb=Path('/var/lib/project-heartbeat/sessions/7853a1da0910baa288f733d9bac9188b--chat-f4487ab8e6b34c8dabbdda5d676e76ed.json')
ownhbraw=read(ownhb);own=json.loads(ownhbraw);assert own['agent_id']=='agent-8af61d3d52e94198b2d2a0e250635bbb' and own['run']=='chat-f4487ab8e6b34c8dabbdda5d676e76ed'
native=read(S/'native-spec.json');assert len(native)==10290 and sha(native)=='5e2581e2f91aa7e96c8e1b2e53422199156986b8dedbb6db78067045b348de7b'
assert read(D/'native-spec.json')==native
n0=json.loads(native);peers=json.loads(json.dumps(n0['peers']))
for row in peers:
 role=roles[row['label']]
 assert row['agent_id']==role['agent']
 row['diskBytes']=role['diskMiB']*1024**2;row['memoryBytes']=role['memoryMiB']*1024**2
 row['note']='Exact current Root 50d44d0c held-role authority, including original ended Core40 disposition fe25c8e1; original live canonical, unknown/foreign/OS and separate Native-allocation gates remain unchanged.'
assert [(p['diskBytes']//1024**2,p['memoryBytes']//1024**2) for p in peers]==[(256,256),(64,256),(2624,2304)]
binding=json.loads(json.dumps(n0['executionBinding']))
for row in binding['currentPeerEvidence']:
 assert row['agent_id'] in {r['agent_id'] for r in peers}
 row.update(path=str(hp),bytes=len(hb),sha256=sha(hb))
assert binding['sourceOnly'] is True and binding['resourceRelease'] is False and binding['state']=='BOUND_FOR_SEPARATE_ROOT_ALLOCATION'
nativeOps=[]
for key,value in [('executionBinding',binding),('peers',peers)]:
 old=json.dumps(n0[key],sort_keys=True,ensure_ascii=False,indent=2).replace('\n','\n  ')
 new=json.dumps(value,sort_keys=True,ensure_ascii=False,indent=2).replace('\n','\n  ')
 nativeOps.append((json.dumps(key)+': '+old,json.dumps(key)+': '+new,1))
newNative,np=transform(S/'native-spec.json',native,nativeOps)
n1=json.loads(newNative);en=json.loads(native);en.update(executionBinding=binding,peers=peers);assert n1==en
assert n1['baselinePrerequisite']==n0['baselinePrerequisite'] and n1['sourceReview']==n0['sourceReview'] and n1['inputs']==n0['inputs']
assert n1['methods']==10 and n1['sourceDiskBytes']==160*1024**2 and n1['sourceMemoryBytes']==256*1024**2
launcherp=D/'gcp_launcher.review-bound.py';oldLauncher=read(launcherp)
assert len(oldLauncher)==26428 and sha(oldLauncher)=='03ee23ce99ade01ced7c21103474ab35653bd324b2419b1f47244651adb87b23'
newLauncher,lp=transform(launcherp,oldLauncher,[
 ('NATIVE_SPEC_SHA="'+sha(native)+'"','NATIVE_SPEC_SHA="'+sha(newNative)+'"',1),
 ('TRANSPORT_ROOT/"native-spec.json"','TRANSPORT_ROOT/"native-spec.current-role-r1.json"',2)])
assert functions(newLauncher)==functions(oldLauncher) and len(functions(newLauncher))==18
assert reviews(newLauncher)==reviews(oldLauncher)
ap=D/'root-allocation.review-bound.template.json';oldAllocation=read(ap)
assert len(oldAllocation)==1228 and sha(oldAllocation)=='e0a79ae22644a40f3433d6b05ab86c51a86d6e42c6b71a49011d4a0d2912485f'
newAllocation,ai=transform(ap,oldAllocation,[
 ('"specSHA256": '+json.dumps(sha(native)),'"specSHA256": '+json.dumps(sha(newNative)),1)])
a0=json.loads(oldAllocation);a1=json.loads(newAllocation);ea=json.loads(oldAllocation);ea['specSHA256']=sha(newNative);assert a1==ea
assert a1['authorized'] is False and a1['rootAuthorizationReference'] is None and a1['candidateAuthorized'] is True
sp=D/'launch-spec.review-bound.template.json';oldLaunch=read(sp)
assert len(oldLaunch)==8263 and sha(oldLaunch)=='92e8a9f958119775381aa4ed4d5c6b32b8651278848a7c4268f8b09f1e85e6f4'
s0=json.loads(oldLaunch)
launchOps=[]
for key,value in [('executionBinding',binding),('peers',peers)]:
 old=json.dumps(s0[key],sort_keys=True,ensure_ascii=False,indent=2).replace('\n','\n  ')
 new=json.dumps(value,sort_keys=True,ensure_ascii=False,indent=2).replace('\n','\n  ')
 launchOps.append((json.dumps(key)+': '+old,json.dumps(key)+': '+new,1))
for key,old,new in [('nativeSpecSHA256',sha(native),sha(newNative)),('launcherSHA256',sha(oldLauncher),sha(newLauncher)),('allocationSHA256',sha(oldAllocation),sha(newAllocation))]:
 launchOps.append((json.dumps(key)+': '+json.dumps(old),json.dumps(key)+': '+json.dumps(new),1))
newLaunch,si=transform(sp,oldLaunch,launchOps)
s1=json.loads(newLaunch);es=json.loads(oldLaunch);es.update(executionBinding=binding,peers=peers,nativeSpecSHA256=sha(newNative),launcherSHA256=sha(newLauncher),allocationSHA256=sha(newAllocation));assert s1==es
assert s1['reviewInputs']==s0['reviewInputs'] and s1['rootSourceReviewSHA256']==s0['rootSourceReviewSHA256']
assert s1['nativeAllocation'] is False and s1['rootAuthorizationReference'] is None and s1['automaticRetry'] is False
assert s1['baselinePrerequisite']['sha256']=='0397f5efc93336faeeccd2662d4c5401a7045a3f5ced52fdd09b07acc94af549'
controller=read(S/'run_original_anytypecore_baseline.py');assert sha(controller)=='0267fe79e81af8a2e57c801faf817591edeb315ef49fcfb8d360482e2510ea26'
assert len(functions(controller))==44
supervisor=read(D/'remote_supervisor.py');assert sha(supervisor)=='d811d3ad195c25096c36a030a6e1209dfb852279376e80b876954d6ba9dcd328' and len(functions(supervisor))==12
for key,row in reviews(newLauncher).items():
 assert sha(read(row['path']))==row['sha256'],key
absent=[D/'root-allocation.json',D/'launch-spec.json',Path(s1['gcpExecutionDirectory'])]
for p in absent:assert not os.path.lexists(p),str(p)
outputs={};chains=[]
for p,b,parent,parentData,chain in [
 (S/'native-spec.current-role-r1.json',newNative,S/'native-spec.json',native,np),
 (D/'native-spec.current-role-r1.json',newNative,D/'native-spec.json',native,np),
 (D/'gcp_launcher.current-role-r1.py',newLauncher,launcherp,oldLauncher,lp),
 (D/'root-allocation.current-role-r1.template.json',newAllocation,ap,oldAllocation,ai),
 (D/'launch-spec.current-role-r1.template.json',newLaunch,sp,oldLaunch,si)]:
 outputs[p]=b;c=json.loads(json.dumps(chain));c.update(parent=info(parent,parentData),childPath=str(p),childGitBlobSHA=blob(b));chains.append(c)
 outputs[Path(str(p)+'.diff')]=''.join(difflib.unified_diff(parentData.decode().splitlines(True),b.decode().splitlines(True),fromfile=str(parent),tofile=str(p))).encode()
for p,row in protected.items():assert info(p)==row,('protected_changed',p)
proof={
 'schema':'pinkha.atomic-r6-current-role-literal-binding/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'status':'CURRENT_ROLE_DATA_BOUND_SEPARATE_NATIVE_GRANT_REQUIRED','agent':'agent-8af61d3d52e94198b2d2a0e250635bbb','run':'chat-f4487ab8e6b34c8dabbdda5d676e76ed',
 'rootCurrentRoleAuthority':info(hp),'rootOriginalEndedEngineDisposition':info(dp),'previousAcceptedReviewBinding':info(priorp),
 'originalNineHelperAuthor':info(ORIGINAL),'allNineAuthorFunctionsByteExact':{k:sha(v)for k,v in functions(ob).items()},
 'wholeForwardReverseChains':chains,'chainCount':5,'controllerUnchanged':info(S/'run_original_anytypecore_baseline.py'),
 'all44NativeFunctionsUnchanged':True,'all18LauncherFunctionsUnchanged':{k:sha(v)for k,v in functions(newLauncher).items()},
 'originalSupervisorUnchanged':info(D/'remote_supervisor.py'),'all12SupervisorFunctionsAnd48MiBUnchanged':True,
 'allOtherOriginalBootstrapClosureCancelBodiesUnchanged':True,'allNineSourceReviewsUnchanged':reviews(newLauncher),
 'allOriginal69Sources10Methods3Pins1028And80AppPinsUnchanged':True,'acceptedQualifiedFailingBaselineUnchanged':n1['baselinePrerequisite'],
 'roleFloorsMiB':{k:[roles[k]['diskMiB'],roles[k]['memoryMiB']]for k in roles},
 'onlyEngineEndedNativeForecastRetiredByRoot':True,'noReleaseInferredFromAge':True,
 'physicalFilesArchivesCachesLeasesOwnersUntouched':True,'allProtectedBeforeAfterExact':list(protected.values()),'protectedCount':len(protected),
 'actualAllocationAndExecutionAbsent':[str(p)for p in absent],
 'ownCurrentMiB':[160,256],'futureNativeMiB':[2560,2048],'futureCombinedMiB':[2720,2304],
 'actualNativeAuthorized':False,'MacActions':0,'runtimeInvocations':0,'newControlSuiteRuns':0,
 'freshSourceOwnership':{'atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'GitParent':'c368a00e17de80d4fff603fb6e9d6748698398dd','matchingProcesses':matches,'ancestors':sorted(ancestors),'ownHeartbeat':{'body':own,'source':info(ownhb,ownhbraw)},'asanaTask':'1221258535194862','RootSourceContinuation':'Explicit current-role-only continuation under50d/fe25; no control suite or Mac read.'}
}
proofp=O/'current-role-binding-r1.json';outputs[proofp]=encoded(proof)
outputs[O/'current-role-root-authority-r1/ended-core40-r5-disposition.json']=db
outputs[O/'current-role-root-authority-r1/held-role-floor.json']=hb
outputs[O/'CURRENT_ROLE_BINDING_R1.md']=("""# Atomic candidate: current original role accounting

Only Engine's ended native future-growth and RAM forecast changes: Root's exact fe25 disposition retains source64/256MiB and every physical file, archive, cache, lease and owner. The complete50d role record binds Root256/256,Engine64/256,Research2624/2304 and currentAtomic160/256. Its embedded Engine disposition reference is verified in full.

Five separate derivatives update the two identical native-spec data bodies, the original launcher's native-spec hash/local filename, and strictly dependent allocation/launch template fields. All44 native functions and18 launcher helpers stay byte-identical. The controller0267, original48MiB supervisor and all12 functions, qualified failing baseline0397, ten original methods,69 source files and dependency pins remain unchanged. Both current source review hashes remain exactly5d986/ac48.

The prior immutable source and bound controls are preserved. Actual authorized/nativeAllocation remain false and Root actual grant references null. No Native, Mac read, control rerun, lease mutation or physical cleanup occurred. A separate one-use Root candidate allocation and the original live canonical capacity/ownership/unused-namespace gates remain required.
""").encode()
authorp=O/'create-current-role-binding-r1.py';authorb=read(__file__)
publish={**outputs,authorp:authorb}
indexp=O/'current-role-publication-input-r1.json'
rows=[{'publicPath':PREFIX+str(p.relative_to(A)),**info(p,b)}for p,b in publish.items()]
index={'schema':'pinkha.atomic-r6-current-role-publication/1','parentCommit':'c368a00e17de80d4fff603fb6e9d6748698398dd','rows':rows,'fileCount':len(rows),'totalBytes':sum(x['bytes']for x in rows),'NativeAuthorized':False}
for p in [*outputs,authorp,indexp]:assert not os.path.lexists(p),str(p)
for p,b in {**outputs,authorp:authorb}.items():
 p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 with p.open('xb')as f:f.write(b);f.flush();os.fsync(f.fileno())
 assert read(p)==b
with indexp.open('xb')as f:f.write(encoded(index));f.flush();os.fsync(f.fileno())
for p,row in protected.items():assert info(p)==row,('final_protected_changed',p)
print(json.dumps({'proof':info(proofp),'index':info(indexp),'filesIncludingIndex':len(rows)+1,'bytesIncludingIndex':index['totalBytes']+len(read(indexp)),'controls':[info(Path(x['childPath']))for x in chains],'protectedCount':len(protected),'NativeAuthorized':False,'MacActions':0}))
