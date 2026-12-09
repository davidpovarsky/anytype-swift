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
D=B/'root-research-study-original-core112-preparation-r1'
T=D/'source-template-r1'
W=D/'source-correction-r1'
assert not W.exists()
protected=[]
for p,sha in [
 (T/'native/run-research-study-core112-mac1-cold-r1.py','6f9b889e4905c9a3f57998eee8b18decd96d63205e397dd98d7e78fb8511b8d8'),
 (T/'native/native-spec-research-study-core112-cold-r1.json','d2c5c32b52fd63568ca359963217a7b12fd5431927eb26ac7903a45519502eec'),
 (T/'native-transport/research-study-core112-native-remote-dispatch-r1.py','fa51afe10a7bc55f4cf162da2b22c359cbbf5aeaee1c8410a5c67d402045c247'),
 (T/'native-transport/launch-research-study-core112-native-r1.py','7a8e89e5833b13fd14da30dc1949b1c63cb66798185442ae0447f69d3d40907f'),
 (D/'source-terminal-template-r1/SOURCE_ENTRY_R2.json','a821a1a7db063d5fbf3c9a2df0c4cd9c67b3f2145b7cd6b0c404efab8e33ebe5')]:
 z=desc(p);assert z['sha256']==sha;protected.append(z)
a=Derivative(T/'native/run-research-study-core112-mac1-cold-r1.py')
old='receipt["coldOriginalPackage"]={"originalInputs":299,"AppGrammarOriginalInputs":3,"contracts":6,'
new='receipt["coldOriginalPackage"]={"originalInputs":306,"AppGrammarOriginalInputs":7,"contracts":26,'
a.replace(old,new,1)
priorFunctions=functions(a.original);currentFunctions=functions(a.text)
assert len(priorFunctions)==len(currentFunctions)==35
assert [k for k in priorFunctions if priorFunctions[k]!=currentFunctions[k]]==['cold_materialize_original_package']
assert priorFunctions['cold_materialize_original_package'].replace(old,new,1)==currentFunctions['cold_materialize_original_package']
assert 'assert len(package_rows)==306 and len(before)==313' in currentFunctions['cold_materialize_original_package']
assert a.text.count('UNBOUND_ORIGINAL_RESEARCH_STUDY_CORE112_NATIVE_GRANT')==a.original.count('UNBOUND_ORIGINAL_RESEARCH_STUDY_CORE112_NATIVE_GRANT')
W.mkdir()
c=a.write(W/'native/run-research-study-core112-mac1-cold-r1.py')
s=Derivative(T/'native/native-spec-research-study-core112-cold-r1.json')
oldSpec=json.loads(s.original);oldRunner=oldSpec['runner'];assert oldRunner==c['original']
for key in ['path','sha256','gitBlob']:s.replace(oldRunner[key],c['candidate'][key],1)
s.replace('"bytes": '+str(oldRunner['bytes']),'"bytes": '+str(c['candidate']['bytes']),1)
expectedSpec=copy.deepcopy(oldSpec);expectedSpec['runner']=c['candidate'];assert json.loads(s.text)==expectedSpec
sc=s.write(W/'native/native-spec-research-study-core112-cold-r1.json',parse=False)
d=Derivative(T/'native-transport/research-study-core112-native-remote-dispatch-r1.py')
d.replace(c['original']['sha256'],c['candidate']['sha256'],2)
d.replace(sc['original']['sha256'],sc['candidate']['sha256'],2)
dc=d.write(W/'native-transport/research-study-core112-native-remote-dispatch-r1.py')
l=Derivative(T/'native-transport/launch-research-study-core112-native-r1.py')
l.replace(str(T/'native-transport'),str(W/'native-transport'),1)
l.replace(dc['original']['sha256'],dc['candidate']['sha256'],1)
assert functions(l.original)==functions(l.text) and len(functions(l.text))==4
lc=l.write(W/'native-transport/launch-research-study-core112-native-r1.py')
assert [desc(pathlib.Path(x['path'])) for x in protected]==protected
finding=dump(W/'retained-independent-source-receipt-cardinality-finding-r1.json',{
 'schema':'pinkha.original-core112-independent-source-finding/1',
 'findingAgent':'agent-30674a23edc04dc3b3771c6d255c64dd',
 'findingRun':'chat-b7578f4c020e43849da5337f9fd906ab',
 'description':'Current native function correctly enforces 306 package and 313 complete inputs, but emits stale 299 package / 3 App grammar / 6 contracts receipt metadata.',
 'originalController':c['original'],'observedActualGuards':{'package':306,'allInputs':313},
 'priorReceiptMetadata':{'originalInputs':299,'AppGrammarOriginalInputs':3,'contracts':6},
 'correctedReceiptMetadata':{'originalInputs':306,'AppGrammarOriginalInputs':7,'contracts':26},
 'sourceCorrectionOnly':True,'nativeInvocations':0,'productFixtureMutations':0})
proof=dump(W/'whole-original-native-receipt-cardinality-correction-r1.json',{
 'schema':'pinkha.original-core112-native-receipt-cardinality-exact-inverse/1',
 'atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'finding':finding,'chains':[c,sc,dc,lc],
 'nativeFunctions':35,'nativeFunctionsByteExactAgainstPriorCurrent':34,
 'onlyChangedNativeFunction':'cold_materialize_original_package',
 'changedNativeFunctionOnlyThreeReceiptMetadataNumbers':True,
 'correctActual306And313GuardsUnchanged':True,'allFourOuterFunctionsByteExact':True,
 'specOnlyRunnerDescriptorChanged':True,
 'remoteDispatchOnlyTwoDependentHashesEachTwoOccurrences':True,
 'originalLimitsResourceGuardsParserClosureSourceFixturesUnchanged':True,
 'allRuntimeGrantsAndActualReceiptsRemainUnbound':True,
 'protectedOriginals':protected,'allProtectedOriginalsUnchanged':True,
 'nativeInvocations':0,'productFixtureMutations':0})
entryPath=D/'source-terminal-template-r1/SOURCE_ENTRY_R2.json'
entry=json.loads(entryPath.read_bytes())
entry.update(schema='pinkha.root.original-core112-complete-source-entry/3',
 previousImmutableEntry=desc(entryPath),
 nativeController=c['candidate'],nativeSpec=sc['candidate'],remoteDispatch=dc['candidate'],nativeLauncher=lc['candidate'],
 currentNativeCorrectionInverse=proof,currentNativeCorrectionFinding=finding,
 state='COMPLETE_ORIGINAL_SOURCE_WITH_TRUTHFUL_RECEIPT_CARDINALITY_PENDING_FINAL_PEER; ALL_EXECUTION_UNBOUND',
 independentPeer='IN_PROGRESS; one original receipt metadata finding corrected, no runtime or product failure inferred',
 currentCorrectionPublication='PENDING')
ep=dump(W/'SOURCE_ENTRY_R3.json',entry)
print(json.dumps({'entry':ep,'finding':finding,'proof':proof,'controller':c['candidate'],'spec':sc['candidate'],'dispatch':dc['candidate'],'launcher':lc['candidate'],'nativeFunctionsExact':34,'outerFunctionsExact':4,'onlyNativeChange':'three receipt metadata numbers','allGrants':'UNBOUND','Native':False,'Swift':False},ensure_ascii=False))
