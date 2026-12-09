import pathlib,json,hashlib,ast,datetime,copy
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
N=B/'pdf-shared-documents-core18-native-preparation-r1';T=N/'source-stage-template-r1';W=N/'source-stage-bound-r1'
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

assert not W.exists()
grant=N/'root-one-original-shared18-source-stage-grant-r1.json';g=json.loads(grant.read_bytes())
assert desc(grant)['bytes']==7592 and desc(grant)['sha256']=='979ff6ed31fae26d9101c832c673584ca537339c8904b01ad09462bf2b983589'
assert g['authorized'] and g['attempts']==1 and g['operator']=='agent-8af61d3d52e94198b2d2a0e250635bbb' and g['run']=='chat-f4487ab8e6b34c8dabbdda5d676e76ed'
assert g['source']=='9585573de71ff804c0f8ac39e442761c23e2340a' and g['sourceOnly'] and not g['nativeAuthorized']
assert g['originalLimitsSeconds']==[150,180,210] and g['sentinelSeconds']==240 and g['operatorOwnTotalMiB']==[160,256] and g['sourceStageWithinOwnTotalMiB']==[64,256]
protected=[]
for k in ['originalStage','originalBody','originalLauncher','originalStageProfile','originalSourceMap','independentPeer','currentRole']:
 row=g[k];p=pathlib.Path(row['path']);z=desc(p);assert z['bytes']==row['bytes'] and z['sha256']==row['sha256'];protected.append(z)
con=json.loads((N/'complete-original-shared18-source-conservation-r1.json').read_bytes())
for row in con['protectedOriginals']:
 z=desc(pathlib.Path(row['path']));assert z==row;protected.append(z)
protected.append(desc(grant)); unique={x['path']:x for x in protected};protected=list(unique.values())
role=pathlib.Path(g['currentRole']['path']);roles=json.loads(role.read_bytes())
assert roles['rolesMiB']['pdf']['combined']==[160,256] and roles['rolesMiB']['engine']['combined']==[64,256] and [roles['totalDiskMiB'],roles['totalMemoryMiB']]==[544,1024]
a=Derivative(T/'source-full-package-freeze-r1.py')
a.replace('UNBOUND_ORIGINAL_SHARED_DOCUMENTS_CORE18_SOURCE_STAGE_GRANT',desc(grant)['sha256'],1)
a.replace('current f97c6258','current 19d6880b',3)
assert functions(a.original)==functions(a.text) and len(functions(a.text))==8
node=next(n for n in ast.parse(a.text).body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='CFG'for t in n.targets))
cfg=json.loads(ast.literal_eval(node.value.args[0]))
assert cfg['allocationSHA']==desc(grant)['sha256'] and cfg['localBranch']==g['localBranch'] and cfg['branch']==g['controlBranch'] and cfg['source']==g['source']
assert cfg['sourceBudget']==64*1024**2 and cfg['memoryBudget']==256*1024**2 and len(cfg['trackedInputs'])==302 and len(cfg['contracts'])==6
W.mkdir()
c=a.write(W/'source-full-package-freeze-r1.py')
body=Derivative(T/'source-full-package-freeze-r1-body.py');bc=body.write(W/'source-full-package-freeze-r1-body.py',parse=False)
assert not body.ops and body.text in a.text and bc['candidate']['sha256']==g['originalBody']['sha256']
l=Derivative(T/'launch-source-full-package-freeze-r1.py');l.replace(str(T),str(W),1);l.replace(c['original']['sha256'],c['candidate']['sha256'],1)
assert functions(l.original)==functions(l.text) and len(functions(l.text))==4
lc=l.write(W/'launch-source-full-package-freeze-r1.py')
copies=[]
for p in [grant,role]:
 q=W/p.name;q.open('xb').write(p.read_bytes());assert q.read_bytes()==p.read_bytes();copies.append(desc(q))
profile=json.loads((T/'source-stage-profile-r1.json').read_bytes())
profile.update(actualSourceStageAuthority=desc(grant)['sha256'],rootSourceStageGrant=copies[0],currentRoleAuthority=copies[1],sourceStage=c['candidate'],body=bc['candidate'],launcher=lc['candidate'],actualSourceStageInvocations=0,actualIsolatedBranch=g['controlBranch'])
profile['routeChoice']='ONE authorized original Mac1 cold whole-package source freeze under exact979ff6e, current19d688 source-only floor. Native18 remains unallocated; original live parent/resource/ownership guards remain mandatory.'
profile['parentRequiredAtFutureGrant']['freshActualRead']='Required inside unchanged original source stage; no stale parent or capacity observation is claimed by this binding.'
pf=Derivative(T/'source-stage-profile-r1.json');pf.replace(pf.original,json.dumps(profile,ensure_ascii=False,sort_keys=True,indent=2)+'\n',1);pc=pf.write(W/'source-stage-profile-r1.json',parse=False)
assert [desc(pathlib.Path(x['path']))for x in protected]==protected
proof=dump(W/'whole-original-shared18-source-stage-binding-r1.json',{'schema':'pinkha-original-shared18-source-stage-exact-binding/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'grant':copies[0],'originalAuthorHelpers':{'path':'/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-original-callout-native10-preparation-r1/author-original-source-stage-r1.py','sha256':'9eefb3c74b1b2054f5647fd9aea01f5a89d587f8d05742f133c3f792bdc94447'},'chains':[c,bc,lc,pc],'functionGroups':[{'kind':'controller','count':8,'allCompleteBodiesByteExact':True},{'kind':'transport','count':4,'allCompleteBodiesByteExact':True}],'protectedOriginals':protected,'allProtectedOriginalsUnchanged':True,'boundRole':copies[1],'onlyChanges':'Exact allocation literal, three current-role descriptive short hashes, dependent launcher namespace/hash and original profile data. No runtime/helper/source/fixture/resource formula change.','sourceStageBudgetMiB':[64,256],'currentOwnTotalMiB':[160,256],'sourceStageInvocations':0,'Native':False,'stageAuthorized':True,'nativeAuthorized':False,'privateOriginalBodiesEmbedded':False})
intent=dump(W/'exclusive-source-stage-intent-r1.json',{'schema':'pinkha-original-shared18-exclusive-source-stage-intent/1','grant':copies[0],'currentRole':copies[1],'controller':c['candidate'],'body':bc['candidate'],'launcher':lc['candidate'],'profile':pc['candidate'],'bindingProof':proof,'source':g['source'],'count':1,'operator':g['operator'],'run':g['run'],'sourceOnly':True,'Native':False,'originalBounds':[150,180,210,240],'ambiguousDelivery':'Reconcile exact original invocation/output files and recorded processes; never automatically replay.','classification':'Own source and safe hashes only; actual raw canonical leases and foreign records remain private.'})
print(json.dumps({'controller':c['candidate'],'body':bc['candidate'],'launcher':lc['candidate'],'profile':pc['candidate'],'proof':proof,'intent':intent,'protectedCount':len(protected),'operations':[len(x['operations'])for x in[c,bc,lc,pc]],'functionsExact':[8,4]},ensure_ascii=False))
