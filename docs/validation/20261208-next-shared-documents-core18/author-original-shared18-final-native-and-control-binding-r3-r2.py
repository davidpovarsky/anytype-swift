import pathlib,json,hashlib,ast,datetime,copy
def desc(p):
 b=p.read_bytes()
 return {'path':str(p),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'gitBlob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def dump(p,obj):
 b=(json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode()
 assert not p.exists(),str(p)
 p.parent.mkdir(parents=True,exist_ok=True)
 p.write_bytes(b)
 return desc(p)
class Derivative:
 def __init__(self,p):
  self.parent=p;self.original=p.read_text();self.text=self.original;self.ops=[]
 def replace(self,old,new,count=None):
  assert old!=new and old
  positions=[];i=0
  while True:
   i=self.text.find(old,i)
   if i<0:break
   positions.append(i);i+=len(old)
  assert positions,(str(self.parent),'missing',old[:200])
  if count is not None:assert len(positions)==count,(str(self.parent),'count',old[:100],len(positions),count)
  for pos in reversed(positions):
   assert self.text[pos:pos+len(old)]==old
   self.text=self.text[:pos]+new+self.text[pos+len(old):]
   self.ops.append({'offset':pos,'old':old,'new':new})
 def write(self,p,parse=True):
  if parse:ast.parse(self.text)
  replay=self.original
  for op in self.ops:
   i=op['offset'];assert replay[i:i+len(op['old'])]==op['old']
   replay=replay[:i]+op['new']+replay[i+len(op['old']):]
  assert replay==self.text
  for op in reversed(self.ops):
   i=op['offset'];assert replay[i:i+len(op['new'])]==op['new']
   replay=replay[:i]+op['old']+replay[i+len(op['new']):]
  assert replay==self.original
  assert not p.exists(),str(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(self.text)
  return {'original':desc(self.parent),'candidate':desc(p),'operations':self.ops,'wholeForwardEqual':True,'wholeInverseEqual':True}
def functions(s):
 lines=s.splitlines(keepends=True)
 return {n.name:''.join(lines[n.lineno-1:n.end_lineno]) for n in ast.walk(ast.parse(s)) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}

import base64,difflib
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
N=B/'pdf-shared-documents-core18-native-preparation-r1';N2=N/'native-source-bound-r2';T2=N/'native-transport-source-bound-r2'
N3=N/'native-bound-r3';T3=N/'native-transport-bound-r3';M=N/'control-materialization-bound-r1';J=M/'independent-template-r1'
C=B/'pdf-original-callout-native10-preparation-r1/candidate/control-materialization-bound-r1'
grant=N2/'root-one-shared-documents-core18-native-allocation-r1.json'
role=B/'current-native-role-dispositions-20261208-0724-r1/root-current-role-floor-shared18-native-after-bookmark-failure-r1.json'
g=desc(grant);rr=desc(role)
assert g['bytes']==7715 and g['sha256']=='e6ec8a13cf6846aec4fe5a557eb2358d81841d8df8aff8b5f6eea5f3009cc669'
assert rr['bytes']==4673 and rr['sha256']=='6a41cb0b93087ebe38811588af3291355a02a9a4851e4f2966a908290321b266'
authority=json.loads(grant.read_bytes());assert authority['authorized'] and authority['attempts']==1 and authority['source']=='9585573de71ff804c0f8ac39e442761c23e2340a'
assert authority['operatorCombinedMiB']==[2720,2304] and authority['wholeTeamMiB']==[3104,3072] and authority['sourceIncludedExactlyOnce'] is True
for p in [N3,T3,M]:assert not p.exists(),str(p)
parents=[N2/'run-shared-documents-core18-mac1-cold-r1.py',N2/'native-spec-shared-documents-core18-cold-r1.json',T2/'shared-documents-core18-native-remote-dispatch-r1.py',T2/'launch-shared-documents-core18-native-r1.py']
expected=['03516a579263a5fa46c1bfd3a6e3db6a006b28e7fd0bc78b722587e5cce2abff','5b741170171e905de796df14f82c49e07aa4a2bced6f76106988ca1abc802ff5','8656e9a4cbaf11c83dec7501d8aa356dea64a883799161a2811370537629124a','4bbff5190a08eef057b0d1b36e040a0cade34182714bd808345be0e8093a2ede']
assert [desc(p)['sha256'] for p in parents]==expected
mp=C/'materialize-callout10-candidate-native-controls-r1.py';ml=C/'launch-materialize-callout10-candidate-controls-r1.py'
rp=C/'independent-r1/callout10-candidate-control-independent-read-r1.py';rl=C/'independent-r1/launch-callout10-candidate-control-independent-read-r1.py'
assert desc(mp)['sha256']=='4464830b6cd2677905bef8dd83ec7112612f7bf476a9204143d3c4f03d1633be'
assert desc(ml)['sha256']=='eceec8d5d1763d125eb33de8be7da3cd40f3af699f03d67fa6a288af6ea089d5'
assert desc(rp)['sha256']=='5b383a5373ef08dd2a5ffbc88f61f4f6d9a4ad06d9dcc4d240ebd92c7ccd3f22'
assert desc(rl)['sha256']=='801ca229927cf2fb5e36be46dc1f60b9ec5437992d25fe3236c1da765433bced'
W=N/'source-stage-bound-r1';I=W/'independent-r1'
actualPaths=[I/'source-full-package-freeze-r1.json',W/'native-source-freeze-r1.json',I/'source-independent-closure-r1.json']
actualExpected=['0e4edc6f423dddd845fa5a71867ee671925542472d52ae5f1fe7ee4cd3d66da8','154fd9a84de677309322033456bba864800d8845265dd754c132067fbf99655a','cc99a84bd537b4174946e6717596ebc500bb305785b4dc1159f587beeb1b13ed']
assert [desc(p)['sha256'] for p in actualPaths]==actualExpected
stageSource=W/'source-full-package-freeze-r1.py'
oldProof=json.loads((N/'whole-original-shared18-actual-source-binding-r2.json').read_bytes())
protected={x['path']:pathlib.Path(x['path']) for x in oldProof['protectedOriginals']}
for p in parents+[mp,ml,rp,rl,stageSource,grant,role,*actualPaths,N/'SOURCE_ENTRY_R2.json',N/'whole-original-shared18-actual-source-binding-r2.json']:protected[str(p)]=p
before={str(p):desc(p) for p in protected.values()}
def assignment(s,name,walk=False):
 nodes=ast.walk(ast.parse(s)) if walk else ast.parse(s).body
 hits=[x for x in nodes if isinstance(x,ast.Assign) and len(x.targets)==1 and isinstance(x.targets[0],ast.Name) and x.targets[0].id==name]
 assert len(hits)==1,(name,len(hits))
 return hits[0],ast.get_source_segment(s,hits[0])
def data_value(node):
 if isinstance(node,ast.Call):
  assert ast.unparse(node.func)=='json.loads' and len(node.args)==1 and not node.keywords
  return json.loads(ast.literal_eval(node.args[0]))
 return ast.literal_eval(node)
def textdesc(p,text):
 b=text.encode();return {'path':str(p),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'gitBlob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def verify_derivative(d):
 ast.parse(d.text)
 replay=d.original
 for op in d.ops:
  pos=op['offset'];assert replay[pos:pos+len(op['old'])]==op['old'];replay=replay[:pos]+op['new']+replay[pos+len(op['old']):]
 assert replay==d.text
 for op in reversed(d.ops):
  pos=op['offset'];assert replay[pos:pos+len(op['new'])]==op['new'];replay=replay[:pos]+op['old']+replay[pos+len(op['new']):]
 assert replay==d.original

c=Derivative(parents[0]);c.replace('UNBOUND_ORIGINAL_SHARED_DOCUMENTS_CORE18_NATIVE_GRANT',g['sha256'],1)
node,oldAnn=assignment(c.text,'announced')
ann=copy.deepcopy(json.loads(parents[1].read_bytes())['peerForecasts'])
newOwners={
 'agent-47d24eb4e77347f6a89ad79ed46edd17':'Root current source256/256 under6a41cb0b; Native0',
 'agent-e5f3e53795564c35a8d9e0db3f7368b4':'Engine current source64/256 under6a41cb0b; ended Bookmark candidate future retired, all physical originals retained',
 'agent-8af61d3d52e94198b2d2a0e250635bbb':'Own PDF continuing source160/256 under6a41cb0b; separately added granted Native2560/2048 makes total2720/2304 once undere6ec8a13',
 'agent-30674a23edc04dc3b3771c6d255c64dd':'Research current source64/256 under6a41cb0b; Native0 and original product/cache ownership retained'}
assert len(ann)==4
newAnn=oldAnn
for row in ann:
 assert newAnn.count(row['owner'])==1,(row['agent_id'],row['owner'])
 newAnn=newAnn.replace(row['owner'],newOwners[row['agent_id']],1)
 row['owner']=newOwners[row['agent_id']]
c.replace(oldAnn,newAnn,1)
assert functions(c.original)==functions(c.text) and len(functions(c.text))==35
cd=textdesc(N3/parents[0].name,c.text)
s=Derivative(parents[1]);old=json.loads(s.original);new=copy.deepcopy(old)
new['runner']=cd
new['executionAllowed']=True
new['coldGrant'].update({'literal':g['sha256'],'source':g,'state':'BOUND_ONE_ORIGINAL_ATTEMPT_PENDING_ORIGINAL_MATERIALIZATION_READBACK_AND_LIVE_ADMISSION'})
new['sourceAllocation']['nativeGrant']=g;new['sourceAllocation']['currentRoleAuthority']=rr
for key in ['currentRoleForecastAuthority','currentContinuingBaselineHoldAuthority','currentPDFForecastAuthority']:new[key]=rr
new['peerForecasts']=copy.deepcopy(ann)
new['currentRoleScope']='Current6a41cb0b: Root256/256, Engine64/256, Research64/256, PDF2720/2304 including source160/256 plus one Native2560/2048, team3104/3072 MiB. The announced own source160/256 is counted once; COLD_DISK/COLD_MEMORY add the granted future2560/2048. Historical19d source-only authority remains immutable.'
new['resourceObservationBoundary']='Root e6ec8a13 authorizes one original Core18 candidate attempt after original25-file create-only materialization and full independent readback. Current6a41cb0b allocation is not live admission: original canonical foreign/unknown-owner, OS, disk/RAM, source/pointer/custody and locks remain mandatory. Full actual source-stage custody is Rootfacf006b qualified; consumed979ff/8b2d source stage/read are not replayed.'
new['reviewStateAtFreeze']='ACTUAL_SOURCE_CUSTODY_QUALIFIED; ONE_NATIVE_GRANT_BOUND; MATERIALIZATION_READBACK_AND_NATIVE_NOT_RUN'
new['attemptNumberScope']='First authorized SharedDocuments Core18 candidate cold Native phase under e6ec8a13, maximum one attempt. No prior Core18 Native invocation. Original source stage002de303 and full poststage readc7eb are consumed; every historical Callout/Study/Heading attempt remains retained.'
new['orderedExecutionAuthority']=copy.deepcopy(authority['requiredOriginalOrder'])
new['pendingConditions']=['Safe full exact binding publication/readback, original25-file create-only materialization and complete independent source/control/closure readback.','At original Native boundary unchanged fresh canonical/foreign/unknown-owner/OS disk/RAM and exact source/custody/lock admission must pass.','Exactly one original Native18 plus3Appgrammar command; any refusal/failure retained without automatic retry.','Complete original terminal/custody reader preserves actual selected originals/closures; App/provider/device and fullarchive gates remain separate.']
new['newControllerChanges'][-1]='Only top-level exact e6ec8a13 grant and current6a41cb0b peer data are bound, plus strict dependent digests. All35 Native functions and4outer helpers, original18methods, parser, numeric guards and actual source-stage bindings remain byte-identical to reviewed R2.'
assert new['sourceAllocation']['currentSourceOnlyAuthority']==old['sourceAllocation']['currentSourceOnlyAuthority']
changed=[k for k in sorted(new) if old[k]!=new[k]];assert set(old)==set(new)
for k in changed:
 s.replace(json.dumps({k:old[k]},sort_keys=True,indent=2,ensure_ascii=False)[2:-2],json.dumps({k:new[k]},sort_keys=True,indent=2,ensure_ascii=False)[2:-2],1)
assert json.loads(s.text)==new
sd=textdesc(N3/parents[1].name,s.text)
remote=Derivative(parents[2]);remote.replace('UNBOUND_ORIGINAL_SHARED_DOCUMENTS_CORE18_NATIVE_GRANT',g['sha256'],1);remote.replace(expected[0],cd['sha256'],2);remote.replace(expected[1],sd['sha256'],2)
rd=textdesc(T3/parents[2].name,remote.text)
outer=Derivative(parents[3]);outer.replace('UNBOUND_ORIGINAL_SHARED_DOCUMENTS_CORE18_NATIVE_GRANT',g['sha256'],1);outer.replace(str(T2),str(T3),1);outer.replace(expected[2],rd['sha256'],1)
assert functions(remote.original)==functions(remote.text)=={} and functions(outer.original)==functions(outer.text) and len(functions(outer.text))==4

stageText=stageSource.read_text();cfg=data_value(assignment(stageText,'CFG')[0].value);cfg['allocationSHA']=g['sha256']
assert cfg['source']==authority['source'] and len(cfg['trackedInputs'])==302 and len(cfg['contracts'])==6 and cfg['sourceBudget']==64*1024**2 and cfg['memoryBudget']==256*1024**2
actualClosure=json.loads(actualPaths[2].read_bytes());actualReceipt=json.loads(actualPaths[0].read_bytes());actualFreeze=json.loads(actualPaths[1].read_bytes())
phaseBindings={'sourcePhase':actualClosure['receipt'],'sourceClosure':{'path':'/Users/m1/builds/pinkha-next-255b921a/shared-documents-core18-preclaim/source-full-package-freeze-r1-independent-closure.json','bytes':13549,'sha256':actualExpected[2]},'sourceFreeze':actualClosure['sourceFreeze']}
assert actualClosure['storagePin']['bytes']==463 and actualClosure['storagePin']['sha256']=='080567c02e7b667e38f06f1246e9ada6f3277dd7725ab5c79388f978f3271c09'
oldMat=mp.read_text();payload=data_value(assignment(oldMat,'CONTROL_FILES')[0].value)
assert len(payload)==21
historical=[]
for item in payload:
 raw=base64.b64decode(item['contentBase64'],validate=True)
 assert len(raw)==item['bytes'] and hashlib.sha256(raw).hexdigest()==item['sha256'] and hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==item['gitBlob']
 if item['name']=='run-callout10-candidate-mac1-cold-r1.py':data=c.text.encode()
 elif item['name']=='native-spec-callout10-candidate-cold-r1.json':data=s.text.encode()
 elif item['name'].endswith('/root-one-callout10-candidate-native-allocation-r1.json'):data=grant.read_bytes()
 else:historical.append({k:v for k,v in item.items() if k!='contentBase64'});data=raw
 item['name']=item['name'].replace('callout10-candidate','shared-documents-core18')
 item.update(bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),gitBlob=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest(),contentBase64=base64.b64encode(data).decode())
assert len(historical)==18 and len({x['name'] for x in payload})==21
mat=Derivative(mp)
mat.replace(assignment(mat.text,'CFG')[1],'CFG='+repr(cfg),1)
mat.replace(assignment(mat.text,'CONTROL_FILES')[1],'CONTROL_FILES='+repr(payload),1)
mat.replace('e1be58a35d383fdcdaa223580d3eac814e3d48602ab54c3f2837de135ea8d1d2',g['sha256'],2)
node,oldPeers=assignment(mat.text,'peers',True)
peers=data_value(node.value)
for row in peers:
 if row['agent_id']=='agent-8af61d3d52e94198b2d2a0e250635bbb':
  row.update(owner='Own PDF remainder2656MiB/2048MiB under6a41cb0b; original64/256 control stage is inside total2720/2304 once, including granted Native2560/2048',disk=2656*1024**2,memory=2048*1024**2)
 else:
  original=next(x for x in ann if x['agent_id']==row['agent_id']);row.update(owner=original['owner'],disk=original['disk'],memory=original['memory'])
mat.replace(oldPeers,'peers='+repr(peers),1)
mat.replace(assignment(mat.text,'phaseBindings',True)[1],'phaseBindings='+repr(phaseBindings),1)
mat.replace(assignment(mat.text,'pins',True)[1],'pins='+repr({'parent':actualClosure['parentStoragePin'],'workspace':actualClosure['storagePin']}),1)
mat.replace('callout10-candidate','shared-documents-core18')
mat.replace("frozen['sourceBytes']==3577819","frozen['sourceBytes']==3670768",1)
mat.replace('Create-only original Callout10 baseline cold controls','Create-only original SharedDocuments Core18 cold controls',1)
assert functions(mat.original)==functions(mat.text) and len(functions(mat.text))==8
matpath=M/'materialize-shared-documents-core18-native-controls-r1.py';md=textdesc(matpath,mat.text)
launch=Derivative(ml);launch.replace(str(C),str(M),1);launch.replace('callout10-candidate','shared-documents-core18');launch.replace('b77cf4eecfd4e21b0fe6d501a974def950fea6bc',cfg['source'],1);launch.replace('4464830b6cd2677905bef8dd83ec7112612f7bf476a9204143d3c4f03d1633be',md['sha256'],1);launch.replace('3577819','3670768',1)
assert functions(launch.original)==functions(launch.text) and len(functions(launch.text))==4

reader=Derivative(rp);reader.replace('f6e366ccd5110b507e76949d9746b8f9d4a895ce65faaedd681e2779249b68d2','UNBOUND_SHARED18_CONTROL_MATERIALIZATION_RECEIPT_SHA256',1);reader.replace('EXPECTED_CONTROLLER_PID=80971','EXPECTED_CONTROLLER_PID="UNBOUND_SHARED18_CONTROL_MATERIALIZER_PID"',1)
reader.replace('callout10-candidate','shared-documents-core18')
reader.replace('b77cf4eecfd4e21b0fe6d501a974def950fea6bc',cfg['source'],1)
reader.replace('63967f3d757e98fd7905d90458f328677c98531e05b2672947cf5c79bf6fffd1',actualExpected[1],1)
reader.replace('3577819','3670768',2)
reader.replace('pinStat.st_size==450','pinStat.st_size==463',1);reader.replace('76ccac1111b31733e34fc736bf49337e5dfcc595401f067883f38d36e923290c',actualClosure['storagePin']['sha256'],1)
reader.replace('1221279543708837','1221293779665760',1)
reader.replace('67905ddc2f42c8f155c8faf04d6044d48c5337b3335f80e084c02e5eb3a31478',cd['sha256'],1);reader.replace('10a92281df8708d94a1c742fb402f472bf818cd81ac06c434f380c47cebf9662',sd['sha256'],1)
reader.replace('e80ca1ccf0651252457048331961ba277d45464c69c876e1bc7c91373dde386d',actualExpected[0],1);reader.replace('e413fb9cca24afa13f102c209a1f00e8ae72855d7e96d2516e6a09d52999232a',actualExpected[2],1)
assert functions(reader.original)==functions(reader.text) and len(functions(reader.text))==2
readerpath=J/'shared-documents-core18-control-independent-read-r1.py';readdesc=textdesc(readerpath,reader.text)
readlaunch=Derivative(rl);readlaunch.replace(str(C/'independent-r1'),str(J),1);readlaunch.replace('callout10-candidate','shared-documents-core18');readlaunch.replace('b77cf4eecfd4e21b0fe6d501a974def950fea6bc',cfg['source'],1);readlaunch.replace('f6e366ccd5110b507e76949d9746b8f9d4a895ce65faaedd681e2779249b68d2','UNBOUND_SHARED18_CONTROL_MATERIALIZATION_RECEIPT_SHA256',1);readlaunch.replace('EXPECTED_STAGE_RECEIPT_BYTES=2088816','EXPECTED_STAGE_RECEIPT_BYTES="UNBOUND_SHARED18_CONTROL_RECEIPT_BYTES"',1);readlaunch.replace('5b383a5373ef08dd2a5ffbc88f61f4f6d9a4ad06d9dcc4d240ebd92c7ccd3f22',readdesc['sha256'],1);readlaunch.replace('3577819','3670768',1)
assert functions(readlaunch.original)==functions(readlaunch.text) and len(functions(readlaunch.text))==4

planned=[(c,N3/parents[0].name,True),(s,N3/parents[1].name,False),(remote,T3/parents[2].name,True),(outer,T3/parents[3].name,True),(mat,matpath,True),(launch,M/'launch-materialize-shared-documents-core18-controls-r1.py',True),(reader,readerpath,True),(readlaunch,J/'launch-shared-documents-core18-control-independent-read-r1.py',True)]
for d,p,parse in planned:
 assert not p.exists()
 if parse:verify_derivative(d)
 else:json.loads(d.text)
assert ast.literal_eval(assignment(c.text,'COLD_GRANT_SHA256')[0].value)==g['sha256']
assert ast.literal_eval(assignment(remote.text,'ROOT_REVIEW_SHA256')[0].value)==g['sha256']
assert ast.literal_eval(assignment(outer.text,'ROOT_COLD_GRANT_SHA256')[0].value)==g['sha256']
assert data_value(assignment(mat.text,'CFG')[0].value)==cfg
assert data_value(assignment(mat.text,'CONTROL_FILES')[0].value)==payload
assert data_value(assignment(mat.text,'phaseBindings',True)[0].value)==phaseBindings
assert c.text.count('--build-system')==c.original.count('--build-system') and '"native"' in c.text
assert {str(p):desc(p) for p in protected.values()}==before
chains=[d.write(p,parse) for d,p,parse in planned]
assert {str(p):desc(p) for p in protected.values()}==before
for dest in [N3/grant.name,M/grant.name]:
 with dest.open('xb') as f:f.write(grant.read_bytes())
nativeProof={'schema':'pinkha-original-shared18-final-grant-data-binding-r3/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'grant':g,'currentRole':rr,'source':cfg['source'],'wholeChains':chains[:4],'wholeForwardAndInverseExact':True,'specChangedRootFields':changed,'all35NativeAnd4OuterFunctionsByteExact':True,'methodCount':18,'AppGrammarCount':3,'ownSourceMiB':[160,256],'ownNativeMiB':[2560,2048],'ownTotalMiB':[2720,2304],'teamMiB':[3104,3072],'ownAnnouncedSourceCountedOnce':True,'actualSourceBindingsUnchanged':True,'protectedOriginals':list(before.values()),'allProtectedFullBytesUnchanged':True,'NativeInvocations':0,'materializationInvocations':0,'originalSourceStageAndReaderConsumedNoReplay':True,'classification':'Own safe source/data descriptors only; private raw historical payloads excluded'}
np=dump(N3/'whole-original-shared18-final-grant-binding-r3.json',nativeProof)
privateProof={'schema':'pinkha-original-shared18-control-materialization-complete-inverse/1','wholeChains':chains[4:6],'retainedOriginalPayloads':historical,'all18HistoricalPayloadBodiesByteEqual':True,'all8Materializer4LauncherFunctionsByteEqual':True,'protectedOriginals':list(before.values()),'allProtectedFullBytesUnchanged':True,'classification':'PRIVATE contains complete historical original payload bodies; never public Git'}
pp=dump(M/'whole-original-private-materialization-inverse-r1.private.json',privateProof)
safeChains=[]
for chain in chains[4:6]:
 row=copy.deepcopy(chain)
 for op in row['operations']:
  if op['old'].startswith('CONTROL_FILES='):
   op['oldPrivateOriginalData']={'bytes':len(op['old'].encode()),'sha256':hashlib.sha256(op['old'].encode()).hexdigest()}
   op['newPrivateOriginalData']={'bytes':len(op['new'].encode()),'sha256':hashlib.sha256(op['new'].encode()).hexdigest()}
   del op['old'];del op['new'];op['classification']='Exact full indexed operation retained only in PRIVATE whole inverse'
 safeChains.append(row)
sp=dump(M/'public-original-materialization-binding-proof-r1.json',{'schema':'pinkha-original-shared18-materialization-safe-proof/1','classification':'Clearly labeled safe derivative; complete private payload operation omitted, exact hashes and private-original reference retained','privateCompleteProof':pp,'wholeSafeChains':safeChains,'all18HistoricalPayloadBodiesByteEqual':True,'original8Plus4HelpersByteExact':True,'payloadDescriptors':[{k:v for k,v in x.items() if k!='contentBase64'} for x in payload],'canonicalCopies':4,'totalFiles':25,'sourceCount':302,'sourceBytes':3670768,'currentRole':rr,'grant':g,'sourceRoleMiB':[64,256],'ownRemainderMiB':[2656,2048],'ownTotalMiB':[2720,2304],'Native':'NOT_RUN','controlMaterialization':'NOT_RUN'})
node,assignmentText=assignment(mat.text,'CONTROL_FILES')
public=mat.text.replace(assignmentText,'# PRIVATE ORIGINAL CONTROL_FILES payload assignment omitted. This is a non-executable classified-safe source derivative; exact original private source is hash-bound by public-original-materialization-binding-proof-r1.json.',1)
publicPath=M/'public-materializer-source-with-private-payload-omitted.txt'
with publicPath.open('x') as f:f.write(public)
readProof=dump(J/'whole-original-control-reader-template-inverse-r1.json',{'schema':'pinkha-original-shared18-control-read-template-inverse/1','wholeChains':chains[6:],'all2ReaderAnd4LauncherFunctionsByteExact':True,'sourceCount':302,'sourceBytes':3670768,'controls':25,'grantedParent':g,'readerState':'UNBOUND_ACTUAL_MATERIALIZATION_RECEIPT_AND_PID; NO_INVOCATION','originalBoundsSeconds':[150,180,210,240],'originalOutputCapBytes':4194304})
plan=dump(M/'original-control-materialization-plan-r1.json',{'schema':'pinkha-original-shared18-control-materialization/1','source':cfg['source'],'grant':g,'currentRole':rr,'sourceAcceptance':authority['rootSourceAcceptance'],'sourceFiles':302,'sourceBytes':3670768,'contracts':6,'coldPayloads':21,'retainedHistoricalPayloads':18,'canonicalCopies':4,'totalStagedFiles':25,'totalStagedNodesIncludingNativeRoot':28,'sourceStageMiB':[64,256],'ownRemainderMiB':[2656,2048],'ownTotalMiB':[2720,2304],'engineTotalMiB':[64,256],'teamTotalMiB':[3104,3072],'sourceStageSeconds':[150,180,210,240],'nativeSeconds':[1200,1500,1530,1560],'all8Source4StageSSH4NativeSSHHelpersExact':True,'independentOriginalReadRequiredBeforeNative':True,'rawStageAdmissionAndHistoricalPayloadsPrivateOnly':True,'stage':'NOT_RUN','Native':'NOT_RUN'})
entry=dump(N3/'SOURCE_ENTRY_R3.json',{'schema':'pinkha-original-shared18-final-bound-entry/1','source':cfg['source'],'task':'1221293779665760','grant':g,'currentRole':rr,'controller':desc(N3/parents[0].name),'spec':desc(N3/parents[1].name),'remote':desc(T3/parents[2].name),'outer':desc(T3/parents[3].name),'nativeWholeInverse':np,'privateMaterializer':desc(matpath),'safeMaterializerDerivative':desc(publicPath),'materializerLauncher':desc(M/'launch-materialize-shared-documents-core18-controls-r1.py'),'safeMaterializationProof':sp,'materializationPlan':plan,'controlReaderTemplate':desc(readerpath),'controlReaderLauncherTemplate':desc(J/'launch-shared-documents-core18-control-independent-read-r1.py'),'controlReaderWholeInverse':readProof,'originalHelpers':{'native':35,'nativeOuter':4,'materializer':8,'materializerOuter':4,'reader':2,'readerOuter':4},'allOriginalHelperBodiesByteExact':True,'Native':'AUTHORIZED_ONE_PENDING_EXACT25_CONTROLS_READBACK_AND_LIVE_ADMISSION','materialization':'NOT_RUN','productOwner':'Research30674/b757 unchanged','operator':'agent-8af61d3d52e94198b2d2a0e250635bbb','noNewRuntimeHelperOrSuite':True})
print(json.dumps({'entry':entry,'nativeProof':np,'safeMaterializationProof':sp,'privateMaterializationProof':pp,'readerTemplateProof':readProof,'plan':plan,'outputs':[desc(p) for d,p,parse in planned],'operations':[len(d.ops) for d,p,parse in planned],'protectedFiles':len(before),'protectedBytes':sum(x['bytes'] for x in before.values()),'allOriginalFunctionsByteEqual':True,'NativeInvocations':0}))
