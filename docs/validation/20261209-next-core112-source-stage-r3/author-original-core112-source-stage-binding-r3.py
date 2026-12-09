import pathlib,json,hashlib,ast,datetime,sys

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
T=B/'native-capacity-evidence-r3/core112-source-r3-forecast-refresh-r1'
W=D/'source-stage-bound-r3'
assert len(sys.argv)==2 and len(sys.argv[1])==64 and all(c in '0123456789abcdef' for c in sys.argv[1]),'Exact new Root grant SHA256 argument required'
grant=D/'root-one-original-core112-source-stage-grant-r3.json'
assert not W.exists()
g=json.loads(grant.read_bytes())
assert desc(grant)['sha256']==sys.argv[1]
assert g['authorized'] is True and g['attempts']==1
assert g['operator']=='agent-47d24eb4e77347f6a89ad79ed46edd17' and g['run']=='chat-244d5457ef784b1384cfaa7e4fc4d880'
assert g['conversation']=='conv-255b921ab603498188a57fe1ea49dfdb'
assert g['source']=='8f9a623294a98d8f1779e1c0ba721e0eebd84651'
assert g['sourceOnly'] is True and g['nativeAuthorized'] is False
assert g['originalLimitsSeconds']==[150,180,210] and g['sentinelSeconds']==240
assert g['operatorOwnTotalMiB']==[256,256] and g['sourceStageWithinOwnTotalMiB']==[64,256] and g['continuingOwnRemainderMiB']==[192,0]
assert g['independentPeerAccepted'] is True and g['foreignOwnersReleased'] is False and g['noReplay'] is True
assert g['sourceCount']==313 and g['sourceBytes']==3917396 and g['contracts']==26 and g['packageBlobs']==306 and g['appGrammarBodies']==7
assert g['newNativeMiB']==[0,0]
protected=[]
for key in ['originalStage','originalBody','originalLauncher','originalSourceEntry','packageMap','scope','methodMap','wholeSourceInverse','wholeTerminalInverse','independentPeer','currentRole','currentPhaseAuthority','rootVReaderDisposition','currentStageAdmissionInverse','currentSourceR3WholeTemplateInverse','currentSourceR3IndependentReview','originalSourceR3TerminalInverse','originalSourceR3TerminalReader','originalSourceR3TerminalOuter']:
 row=g[key];p=pathlib.Path(row['path']);z=desc(p)
 assert z['bytes']==row['bytes'] and z['sha256']==row['sha256'],key
 protected.append(z)
protected.append(desc(grant))
entry=json.loads(pathlib.Path(g['originalSourceEntry']['path']).read_bytes())
assert entry['source']==g['source'] and entry['counts']=={'allInputs':313,'appGrammar':7,'bytes':3917396,'contracts':26,'fixtures':12,'methods':112,'package':306}
role=pathlib.Path(g['currentRole']['path']);roles=json.loads(role.read_bytes())
assert desc(role)['sha256']=='3a7e0cc00d515a39fff3a116dd54394b3f1f6b44db607bdcf36e3d2c710f3781'
assert roles['rolesMiB']['root']['combined']==[256,256]
assert [roles['totalDiskMiB'],roles['totalMemoryMiB']]==[544,1024]
assert roles['Mac1NativeFutureMiB']==[0,0] and roles['Mac2NativeFutureMiB']==[0,0]
a=Derivative(pathlib.Path(g['originalStage']['path']))
assert desc(a.parent)['sha256']=='2f69956fdf7421a771204be438f6af8abb165701c32424d009f37388e20aa708'
a.replace('UNBOUND_ORIGINAL_RESEARCH_STUDY_CORE112_SOURCE_STAGE_GRANT_R3',desc(grant)['sha256'],1)
assert functions(a.original)==functions(a.text) and len(functions(a.text))==8
node=next(n for n in ast.parse(a.text).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='CFG' for t in n.targets))
cfg=json.loads(ast.literal_eval(node.value.args[0]))
assert cfg['allocationSHA']==desc(grant)['sha256'] and cfg['source']==g['source']
assert cfg['localBranch']==g['localBranch'] and cfg['branch']==g['sourceBranch']
assert cfg['sourceBudget']==64*1024**2 and cfg['memoryBudget']==256*1024**2
assert len(cfg['trackedInputs'])==313 and sum(x['bytes'] for x in cfg['trackedInputs'])==3917396
assert len(cfg['contracts'])==26 and len(cfg['expected'])==26 and len(cfg['apps'])==7
body=Derivative(pathlib.Path(g['originalBody']['path']))
assert body.text in a.text and desc(body.parent)['sha256']==g['originalBody']['sha256']
l=Derivative(pathlib.Path(g['originalLauncher']['path']))
l.replace(str(pathlib.Path(g['originalBody']['path']).parent),str(W),1)
newHash=hashlib.sha256(a.text.encode()).hexdigest()
l.replace(desc(a.parent)['sha256'],newHash,1)
assert functions(l.original)==functions(l.text) and len(functions(l.text))==4
assert [desc(pathlib.Path(x['path'])) for x in protected]==protected
W.mkdir()
c=a.write(W/'source-full-package-freeze-r3.py')
bc=body.write(W/'source-full-package-freeze-r3-body.py',parse=False)
lc=l.write(W/'launch-source-full-package-freeze-r3.py')
copies=[]
for p in [grant,role]:
 q=W/p.name;q.open('xb').write(p.read_bytes());assert q.read_bytes()==p.read_bytes();copies.append(desc(q))
profile=dump(W/'source-stage-profile-r3.json',{
 'schema':'pinkha.original-core112-current-source-stage-profile/1',
 'grant':copies[0],'currentRole':copies[1],'source':g['source'],
 'sourceStage':c['candidate'],'body':bc['candidate'],'launcher':lc['candidate'],
 'sourceBranch':g['sourceBranch'],'controlBranch':g['controlBranch'],'localBranch':g['localBranch'],
 'sourceCount':313,'sourceBytes':3917396,'packageBlobs':306,'appGrammarBodies':7,'contracts':26,
 'sourceStageWithinOwnTotalMiB':[64,256],'continuingOwnRemainderMiB':[192,0],'operatorOwnTotalMiB':[256,256],
 'originalLimitsSeconds':[150,180,210],'sentinelSeconds':240,'sourceOnly':True,'nativeAuthorized':False,
 'actualSourceStageInvocations':0,'allNewNativeBindings':'UNBOUND',
 'freshOriginalParentAndResourceAdmission':'Required inside the unchanged original stage; current conditional grant is not a claimed physical observation.',
 'originalTerminalControls':g['originalSourceR3TerminalControls'],'terminalBindings':'UNBOUND until the actual one original source-stage result exists',
 'noCleanup':True,'noForeignOwnershipRelease':True})
assert [desc(pathlib.Path(x['path'])) for x in protected]==protected
proof=dump(W/'whole-original-core112-source-stage-binding-r3.json',{
 'schema':'pinkha.original-core112-source-stage-exact-current-binding/1',
 'atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'grant':copies[0],'currentRole':copies[1],'chains':[c,bc,lc],
 'functionGroups':[{'kind':'controller','count':8,'allCompleteBodiesByteExact':True},{'kind':'transport','count':4,'allCompleteBodiesByteExact':True}],
 'protectedOriginals':protected,'allProtectedOriginalsUnchanged':True,
 'onlyChanges':'One exact new Root allocation SHA literal and dependent original launcher namespace/controller SHA. Original stage body, all functions, source/fixture inputs, resource formulas, failure paths and limits unchanged.',
 'sourceStageBudgetMiB':[64,256],'currentOwnTotalMiB':[256,256],
 'sourceStageInvocations':0,'Native':False,'stageAuthorized':True,'nativeAuthorized':False,
 'privateOriginalBodiesEmbedded':False})
intent=dump(W/'exclusive-source-stage-intent-r3.json',{
 'schema':'pinkha.original-core112-exclusive-source-stage-intent/1',
 'grant':copies[0],'currentRole':copies[1],'controller':c['candidate'],'body':bc['candidate'],'launcher':lc['candidate'],
 'profile':profile,'bindingProof':proof,'source':g['source'],'count':1,'operator':g['operator'],'run':g['run'],
 'sourceOnly':True,'Native':False,'originalBounds':[150,180,210,240],
 'ambiguousDelivery':'Reconcile the original invocation/output files and actual recorded process identities; never automatically replay.',
 'classification':'Own source and safe references only; actual canonical lease/raw foreign records remain private.'})
print(json.dumps({'controller':c['candidate'],'body':bc['candidate'],'launcher':lc['candidate'],'profile':profile,'proof':proof,'intent':intent,'protectedCount':len(protected),'operations':[len(x['operations']) for x in [c,bc,lc]],'functionsExact':[8,4],'MacInvocations':0,'Native':False},ensure_ascii=False))
