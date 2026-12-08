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

B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
N=B/'pdf-shared-documents-core18-native-preparation-r1'
I=N/'source-stage-bound-r1/independent-r1'
N1=N/'native-template-r1';T1=N/'native-transport-template-r1'
N2=N/'native-source-bound-r2';T2=N/'native-transport-source-bound-r2'
assert not N2.exists() and not T2.exists()
rootProof=B/'root-shared18-actual-source-custody-review-r1/root-complete-original-shared18-source-custody-disposition-r1.json'
rootChecker=rootProof.parent/'verify-complete-original-shared18-source-custody-r2.py'
role=B/'current-native-role-dispositions-20261208-0724-r1/root-current-source-only-role-floor-after-bookmark-r5-baseline-r1.json'
assert desc(rootProof)['sha256']=='facf006bbb3457f47b318fd861c24903e8774af647092428d440dd7a8f242999'
assert desc(rootChecker)['sha256']=='0d250d4fb95348f2a66f58b890b065e66bf7ec06a69bf3868ed6c7a2cbbd5565'
assert desc(role)['sha256']=='19d6880b15b7173d3f6bfdbdfa2ad73791282516fce850735cae55eb713dc247'
review=json.loads(rootProof.read_bytes());assert review['verdict']=='ORIGINAL_FULL_SOURCE_STAGE_AND_POSTSTAGE_CUSTODY_QUALIFIED' and not review['NativeAuthorizedByThisReview']
parents=[N1/'run-shared-documents-core18-mac1-cold-r1.py',N1/'native-spec-shared-documents-core18-cold-r1.json',T1/'shared-documents-core18-native-remote-dispatch-r1.py',T1/'launch-shared-documents-core18-native-r1.py']
expected=['ac0be10333245029e042eb0972eb7faccb8e81376ca845eff6761ff75b23207e','ffd9375b12a6a06f1eddf18d2e51193abb27411986893a9ff34c28ece2096369','82b68c0ba848ee8687c8b2edb5c4ce9eb92f1356ca85bf969556c1627cd288bf','5ee9b34bf426ff6f6511ee6f719e59a70a5249f1a617574d06978c97ccb6acda']
assert [desc(p)['sha256'] for p in parents]==expected
protectedPaths={x['path']:pathlib.Path(x['path']) for x in review['fullOriginalInputs']}
for p in parents+[rootProof,rootChecker,role,N/'SOURCE_ENTRY_R1.json',N/'complete-original-shared18-source-conservation-r1.json',N/'independent-source-peer-r1/independent-original-shared18-source-review-r1.json']:
 protectedPaths[str(p)]=p
protectedBefore={k:desc(p) for k,p in protectedPaths.items()}
for x in review['fullOriginalInputs']:
 assert protectedBefore[x['path']]['bytes']==x['bytes'] and protectedBefore[x['path']]['sha256']==x['sha256']
actual=json.loads((I/'source-independent-closure-r1.json').read_bytes())
freeze=actual['sourceFreeze'];receipt=actual['receipt']
closure={'path':'/Users/m1/builds/pinkha-next-255b921a/shared-documents-core18-preclaim/source-full-package-freeze-r1-independent-closure.json','bytes':13549,'sha256':'cc99a84bd537b4174946e6717596ebc500bb305785b4dc1159f587beeb1b13ed'}
assert freeze=={'path':'/Users/m1/builds/pinkha-next-255b921a/shared-documents-core18-preclaim/native-source-freeze-r1.json','bytes':188287,'sha256':'154fd9a84de677309322033456bba864800d8845265dd754c132067fbf99655a'}
assert receipt=={'path':'/Users/m1/builds/pinkha-next-255b921a/shared-documents-core18-preclaim/source-full-package-freeze-r1.json','bytes':2421654,'sha256':'0e4edc6f423dddd845fa5a71867ee671925542472d52ae5f1fe7ee4cd3d66da8'}
sourceBinding={'freeze':freeze,'receipt':receipt,'closure':closure,'children':23,'observations':24,'closureChildrenField':'historicalAll23ChildrenClosed'}
c=Derivative(parents[0]);tree=ast.parse(c.text)
assignments={x.targets[0].id:ast.get_source_segment(c.text,x) for x in tree.body if isinstance(x,ast.Assign) and len(x.targets)==1 and isinstance(x.targets[0],ast.Name)}
c.replace(assignments['SOURCE_STAGE_BINDINGS'],'SOURCE_STAGE_BINDINGS='+repr(sourceBinding),1)
announced=assignments['announced'];assert announced.count('f97c6258')==4
c.replace(announced,announced.replace('f97c6258','19d6880b'),1)
assert functions(c.original)==functions(c.text) and len(functions(c.text))==35
assert 'COLD_GRANT_SHA256="UNBOUND_ORIGINAL_SHARED_DOCUMENTS_CORE18_NATIVE_GRANT"' in c.text
controllerPath=N2/parents[0].name
controllerDesc={'path':str(controllerPath),'bytes':len(c.text.encode()),'sha256':hashlib.sha256(c.text.encode()).hexdigest(),'gitBlob':hashlib.sha1(b'blob '+str(len(c.text.encode())).encode()+b'\0'+c.text.encode()).hexdigest()}
s=Derivative(parents[1]);j=json.loads(s.original);new=copy.deepcopy(j)
new['runner']=controllerDesc
qs=new['qualifiedSourceStage'];qs.update({'physicalSourceFreeze':freeze,'receipt':receipt,'independentClosure':closure,'children':23,'currentObservations':24,'closureChildrenField':'historicalAll23ChildrenClosed','sourcePrepared':True,'allOwnedChildrenClosed':True,'rootAcceptance':desc(rootProof),'status':'SOURCE_PREPARED_AND_FULL_POSTSTAGE_CUSTODY_QUALIFIED; NATIVE_NOT_RUN'})
allocation=new['sourceAllocation']
allocation.update({'currentRoleAuthority':desc(role),'currentSourceOnlyAuthority':desc(role),'sourceStageAuthority':desc(N/'root-one-original-shared18-source-stage-grant-r1.json'),'originalPostStageReadAuthority':desc(N/'root-original-full-source-read-lossless-disposition-r1.json'),'rootSourceAcceptance':desc(rootProof)})
assert allocation['nativeGrant']=='UNBOUND'
for k in ['currentRoleForecastAuthority','currentContinuingBaselineHoldAuthority','currentPDFForecastAuthority']:new[k]=desc(role)
new['currentRoleScope']='Current source-only 19d6880b: Root256/256 Engine64/256 Research64/256 PDF160/256 MiB; total544/1024. Native0 both hosts. Proposed future2560/2048 is not allocated.'
for row in new['peerForecasts']:row['owner']=row['owner'].replace('f97c6258','19d6880b')
new['resourceObservationBoundary']='Actual source stage and one full poststage read are complete under979ff6ed/8b2d848d and independently qualified by Rootfacf006b. Current19d6880b is SOURCE_ONLY: Root256/256, Engine64/256, Research64/256, PDF160/256, total544/1024. Proposed Native2560/2048 is UNALLOCATED. Future current role and original live-plus-max-difference, OS/foreign/unknown-owner admission remain mandatory; no global-idle, physical cleanup or ownership release inference.'
new['reviewStateAtFreeze']='ACTUAL_SOURCE_CUSTODY_QUALIFIED; NATIVE_GRANT_UNBOUND_NOT_RUN'
new['attemptNumberScope']='First proposed SharedDocuments Core18 candidate cold Native phase; Native not allocated or invoked. Exactly one original source stage002de303 and one full poststage readc7eb completed; their grants are consumed and may not be replayed. Every historical Callout/Study/Heading grant remains consumed.'
new['orderedExecutionAuthority']=['SOURCE_STAGE_AND_ONE_POSTSTAGE_READ_COMPLETE_AND_QUALIFIED; NO_REPLAY','Rootfacf006b qualifies only full actual source-stage custody and original closure, not product acceptance.','Future Native requires a separate exact Root allocation/current role, original25-file create-only control materialization/full independent read and unchanged live canonical admission.','Necessary original terminal reader will preserve complete selected originals/closures; full archive remains a separate actual gate.']
new['currentQualifiedRootObserved']['observationBoundary']='Fixed original Git source remains958557/current shared ancestry83e. Actual source stage parent/pin/four-pointer observation and full302+6 source custody are qualified by Rootfacf006b. This is not a fresh future execution Git/resource observation; original live gates remain required.'
new['currentQualifiedRootObserved']['actualSourceCustodyDisposition']=desc(rootProof)
new['newControllerChanges'][-1]='Current19d6880b source-only peers and actual full source-stage/receipt/closure bindings. Native grant remainsUNBOUND; all35 functions and all control flow/numeric guards remain byte-identical to the frozen Core18 R1 controller.'
new['coldGrant']['source']['path']=str(N2/'root-one-shared-documents-core18-native-allocation-r1.json')
assert new['executionAllowed'] is False and new['coldGrant']['state']=='UNBOUND'
changed=[k for k in sorted(new) if new[k]!=j[k]]
assert set(new)==set(j)
for k in changed:
 oldToken=json.dumps({k:j[k]},sort_keys=True,indent=2,ensure_ascii=False)[2:-2]
 newToken=json.dumps({k:new[k]},sort_keys=True,indent=2,ensure_ascii=False)[2:-2]
 s.replace(oldToken,newToken,1)
assert json.loads(s.text)==new
specPath=N2/parents[1].name
specSHA=hashlib.sha256(s.text.encode()).hexdigest()
remote=Derivative(parents[2]);remote.replace(expected[0],controllerDesc['sha256'],2);remote.replace(expected[1],specSHA,2)
assert functions(remote.original)==functions(remote.text)=={}
remoteSHA=hashlib.sha256(remote.text.encode()).hexdigest()
outer=Derivative(parents[3]);outer.replace(str(T1),str(T2),1);outer.replace(expected[2],remoteSHA,1)
assert functions(outer.original)==functions(outer.text) and len(functions(outer.text))==4
assert 'UNBOUND_ORIGINAL_SHARED_DOCUMENTS_CORE18_NATIVE_GRANT' in remote.text and 'UNBOUND_ORIGINAL_SHARED_DOCUMENTS_CORE18_NATIVE_GRANT' in outer.text
chains=[c.write(controllerPath),s.write(specPath,False),remote.write(T2/parents[2].name),outer.write(T2/parents[3].name)]
protectedAfter={k:desc(p) for k,p in protectedPaths.items()};assert protectedAfter==protectedBefore
proof={'schema':'pinkha-shared18-original-actual-source-receipt-binding-r2/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'agent':'agent-8af61d3d52e94198b2d2a0e250635bbb','run':'chat-f4487ab8e6b34c8dabbdda5d676e76ed','sourceOnly':True,'NativeAuthorized':False,'NativeInvocations':0,'rootActualSourceAcceptance':desc(rootProof),'currentSourceOnlyRole':desc(role),'wholeChains':chains,'allFourWholeForwardAndInverseExact':True,'specChangedRootFields':changed,'protectedFullFiles':len(protectedBefore),'protectedFullBytes':sum(x['bytes'] for x in protectedBefore.values()),'protectedOriginals':list(protectedBefore.values()),'allProtectedOriginalBytesStillEqual':True,'originalNativeFunctions':{'count':35,'allCompleteOriginalFunctionBodiesByteEqual':True},'originalRemoteFunctions':0,'originalOuterFunctions':{'count':4,'allCompleteOriginalFunctionBodiesByteEqual':True},'actualSourceStageBindings':sourceBinding,'originalAll18MethodsUnchanged':True,'originalParserAndLimitsUnchanged':True,'runtimeExecutionGuards':'All three original Native grant literals remain UNBOUND; executionAllowed false; current source role160/256 only','classification':'Safe original code/hash references only; actual raw receipt/wire/foreign canonical data remain PRIVATE','boundary':'Only original top-level actual source/role data and strict dependent digest/path changes; no new runtime helper or control suite'}
pr=dump(N/'whole-original-shared18-actual-source-binding-r2.json',proof)
entry={'schema':'pinkha-shared18-native-source-stage-qualified-r2-entry/1','scope':'Actual original source-stage receipt binding; not Native authorization','source':'9585573de71ff804c0f8ac39e442761c23e2340a','task':'1221293779665760','controller':desc(controllerPath),'spec':desc(specPath),'remoteDispatch':desc(T2/parents[2].name),'outerLauncher':desc(T2/parents[3].name),'wholeInverse':pr,'rootSourceAcceptance':desc(rootProof),'rootSourceChecker':desc(rootChecker),'actualOutcome':desc(I/'complete-original-full-source-read-outcome-r1.json'),'actualPublicReadback':desc(I/'actual-source-read-full-public-readback-r1.json'),'currentSourceOnlyRole':desc(role),'methods':18,'Native':'NOT_RUN_UNALLOCATED','requiredNext':'Separate exact Root Native allocation/current role, original data binding/25-file materialization/readback, then single original Native under unchanged live admission; no stage replay or extra observer','rootProductOwnership':'Research30674/b757 remains owner; operator8af/f448 only acceptance controls'}
en=dump(N/'SOURCE_ENTRY_R2.json',entry)
print(json.dumps({'entry':en,'proof':pr,'controller':entry['controller'],'spec':entry['spec'],'remote':entry['remoteDispatch'],'outer':entry['outerLauncher'],'operations':[len(x['operations']) for x in chains],'protected':len(protectedBefore),'nativeFunctions':35,'outerFunctions':4,'Native':False}))
