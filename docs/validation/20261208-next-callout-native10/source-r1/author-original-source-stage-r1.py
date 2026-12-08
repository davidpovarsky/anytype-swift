import pathlib,json,hashlib,ast,copy,re,datetime
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
D=B/'pdf-original-callout-native10-preparation-r1'
S=B/'source-study-navigation-preclaim/native27-original-route-r1'
G=D/'git-inputs-r1'
AGENT='agent-8af61d3d52e94198b2d2a0e250635bbb'
RUN='chat-f4487ab8e6b34c8dabbdda5d676e76ed'
ROOT_ROLE=B/'current-native-role-dispositions-20261208-0724-r1/root-current-source-role-floor-after-study27-r1.json'
ROOT_ROLE_SHA='a50a0f403d5f089ed83700d96889b704053c09a99f7ca30ebda8dfe870f91c86'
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
roleRaw=ROOT_ROLE.read_bytes();assert hashlib.sha256(roleRaw).hexdigest()==ROOT_ROLE_SHA
assert json.loads(roleRaw)['rolesMiB']=={'root':{'source':[256,256],'native':[0,0],'combined':[256,256]},'engine':{'source':[64,256],'native':[0,0],'combined':[64,256]},'research':{'source':[64,256],'native':[0,0],'combined':[64,256]},'pdf':{'source':[160,256],'native':[0,0],'combined':[160,256]}}
parents=[S/'source-freeze-template-r1/source-full-package-freeze-r1.py',S/'source-freeze-template-r1/source-full-package-freeze-r1-body.py',S/'source-freeze-template-r1/launch-source-full-package-freeze-r1.py',ROOT_ROLE]
protected=[desc(p) for p in parents]
parentText=parents[0].read_text();cfgNode=ast.parse(parentText).body[2];assert isinstance(cfgNode,ast.Assign)
originalCFG=json.loads(ast.literal_eval(cfgNode.value.args[0]))
oldCFGLine=parentText.splitlines()[cfgNode.lineno-1]
oldPeers=parentText[parentText.index(" peers=["):parentText.index("\n for peer in peers:",parentText.index(" peers=["))]
scopePaths=[
 'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaDocumentExportSnapshot.swift',
 'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaDOCXExport.swift',
 'Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaDOCXCalloutExportTests.swift',
 'Anytype/Sources/Pinkha/Authoring/Native/PinkhaNativeExportSnapshot.swift',
 'Anytype/Sources/Pinkha/Authoring/Native/PinkhaNativeExportTextColor.swift',
 'Anytype/Sources/Pinkha/Authoring/Native/PinkhaNativeImageExportCapture.swift'
]
contractsProof=json.loads((G/'complete-original-six-canonical-contracts-r1.json').read_bytes())
phases={'baseline':'5a0dab7db1830ae961924e913ed2722567fbfe87','candidate':'b77cf4eecfd4e21b0fe6d501a974def950fea6bc'}
chains=[];profiles=[];functionGroups=[]
for phase,source in phases.items():
 label='callout10-'+phase
 target=D/phase/'source-stage-template-r1'
 target.mkdir(parents=True,exist_ok=False)
 gitMapPath=G/(phase+'-original-full-package-git-map-r1.json')
 gitMap=json.loads(gitMapPath.read_bytes());assert gitMap['source']==source and gitMap['totalTrackedInputs']==302 and gitMap['wholePackageBlobs']==299
 cfg=copy.deepcopy(originalCFG)
 cfg.update(allocationSHA='UNBOUND_ORIGINAL_CALLOUT10_'+phase.upper()+'_SOURCE_STAGE_GRANT',
  apps=scopePaths[3:],branch='UNBOUND_CALLOUT10_CONTROL_SOURCE_BRANCH',claim='1221279543708837',
  gitOnlyMapSHA256=hashlib.sha256(gitMapPath.read_bytes()).hexdigest(),
  localBranch='codex/chatgpt-wave15-callout10-'+phase+'-mac1-r1',source=source,trackedInputs=gitMap['trackedInputs'])
 cfg['expected']={}
 for name in scopePaths:
  b=(G/phase/name).read_bytes();v=next(x for x in gitMap['trackedInputs'] if x['path']==name)
  assert v['bytes']==len(b) and v['oid']==hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
  cfg['expected'][name]={'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'gitBlob':v['oid']}
 cfg['contracts']={x['path']:{'bytes':x['bytes'],'sha256':x['sha256'],'gitBlob':x['gitBlob'],'ref':source} for x in contractsProof['rows'] if x['phase']==phase}
 assert len(cfg['contracts'])==6 and cfg['sourceBudget']==64*1024**2 and cfg['memoryBudget']==256*1024**2
 peers=[
  {'agent_id':'agent-47d24eb4e77347f6a89ad79ed46edd17','owner':'Root source256/256 under current '+ROOT_ROLE_SHA,'disk':256*1024**2,'memory':256*1024**2},
  {'agent_id':'agent-e5f3e53795564c35a8d9e0db3f7368b4','owner':'Engine source64/256 under current '+ROOT_ROLE_SHA+'; no Native forecast','disk':64*1024**2,'memory':256*1024**2},
  {'agent_id':'agent-30674a23edc04dc3b3771c6d255c64dd','owner':'Research source64/256 under current '+ROOT_ROLE_SHA+'; ended Study27 future-only dispositionc137; physical originals retained','disk':64*1024**2,'memory':256*1024**2},
  {'agent_id':AGENT,'owner':'Own PDF continuing source remainder96MiB/0MiB; this original stage64/256 is inside total160/256 once; no extra allocation','disk':96*1024**2,'memory':0}
 ]
 a=Derivative(parents[0]);a.replace(oldCFGLine,'CFG=json.loads('+repr(json.dumps(cfg,sort_keys=True,separators=(',',':')))+')',1)
 a.replace(oldPeers,' peers='+repr(peers),1)
 a.replace('source-study27',label)
 a.replace('Study27','Callout10 '+phase)
 a.replace("'agent_id':'agent-30674a23edc04dc3b3771c6d255c64dd','conversation_id'","'agent_id':"+repr(AGENT)+",'conversation_id'",1)
 c=a.write(target/'source-full-package-freeze-r1.py');chains.append(c)
 originalFunctions=functions(a.original);currentFunctions=functions(a.text);assert originalFunctions==currentFunctions and len(originalFunctions)==8
 functionGroups.append({'phase':phase,'kind':'source-stage','functions':sorted(originalFunctions),'all8ByteExact':True})
 body=Derivative(parents[1]);body.replace('source-study27',label);body.replace('Study27','Callout10 '+phase)
 bc=body.write(target/'source-full-package-freeze-r1-body.py',parse=False);chains.append(bc)
 assert body.text in a.text,'exact original materialization body remains embedded'
 launcher=Derivative(parents[2]);launcher.replace(str(parents[2].parent),str(target),1)
 launcher.replace('f663ec913e196cf44b74953070d9d65cef1a5ed43140c18f8fa7a934477987af',c['candidate']['sha256'],1)
 launcher.replace('source-study27',label)
 launcher.replace('993f00c343dd4336cc7f0c693007935e65a7687c',source,1)
 lc=launcher.write(target/'launch-source-full-package-freeze-r1.py');chains.append(lc)
 lf=functions(launcher.original);assert lf==functions(launcher.text) and len(lf)==4
 functionGroups.append({'phase':phase,'kind':'source-transport','functions':sorted(lf),'all4ByteExact':True})
 profile={'phase':phase,'source':source,'sourceStage':c['candidate'],'body':bc['candidate'],'launcher':lc['candidate'],
  'actualAuthority':'UNBOUND','sourceOnly':True,'Native':False,'App':False,'sourceCount':302,'wholePackageInputs':299,'originalAppGrammarInputs':3,
  'scope':cfg['expected'],'contracts':cfg['contracts'],'sourceMap':desc(gitMapPath),
  'currentRoleAuthority':desc(ROOT_ROLE),'currentOwnTotalMiB':[160,256],'sourceStageWithinOwnTotalMiB':[64,256],'continuingOwnRemainderMiB':[96,0],
  'allOriginalResourceFormulasAndCanonicalGuardsUnchanged':True,'originalLimitsSeconds':[150,180,210],
  'proposedSentinelSeconds':240,'parentExcerptOriginalOwnershipRetained':True,
  'parentRequiredAtFutureGrant':{'path':'/Users/m1/builds/pinkha-next-255b921a/excerpt-find','source':'307b962d3c1e3dcd0543b8fdbd61b6147735f366','pinSHA256':'43761d81cbb40922b4534c493581725fd0966f3ec7c15b903eb50cb1f8ced189','freshActualRead':'NOT_PERFORMED'},
  'classification':'Own source and hash descriptors only; actual future raw lease inventory stays private'}
 profileFile=dump(target/'source-stage-profile-r1.json',profile);profiles.append({**profile,'profileFile':profileFile})
assert [desc(p) for p in parents]==protected
proof={'schema':'pinkha-callout-original-source-stage-whole-inverses/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'sourceOwner':AGENT,'run':RUN,'currentSourceAuthority':desc(ROOT_ROLE),'phaseProfiles':profiles,'chains':chains,
 'functionGroups':functionGroups,'protectedOriginals':protected,'originalsUnchanged':True,
 'execution':'NONE; source-only templates, no Mac, SSH, staging, Native or allocation'}
q=dump(D/'whole-original-two-phase-source-stage-inverse-r1.json',proof)
print(json.dumps({'proof':q,'profiles':[{'phase':x['phase'],'source':x['source'],'stage':x['sourceStage'],'launcher':x['launcher'],'profile':x['profileFile']} for x in profiles],'chains':len(chains),'functionsExact':functionGroups}))
