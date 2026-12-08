from pathlib import Path
import json,hashlib,ast,base64,os,stat,datetime,sys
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


B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
N=B/'root-bookmark-candidate-r6-live-allocation-integration-r1'
R=B/'engine-bookmark-candidate-r6-runtime-binding-r1';D=R/'execution-bound-r1'
cfg=json.loads(read(R/'complete-actual30-fixed-git-read-responses-r1.private.json'))
assert cfg['commit']=='f07eec8d9e9d402b17933dbfd05388a205fd3934' and len(cfg['rows'])==30
publicRows=[]
for x in cfg['rows']:
 r=x['row'];b=read(r['path']);z=x['response'];actual=base64.b64decode(''.join(z['content'].split()),validate=True)
 assert actual==b and len(b)==r['bytes'] and sha(b)==r['sha256']
 git=row(r['path'],b)['gitBlobSHA'];assert git==z['sha']==r['gitBlobSHA']
 publicRows.append({'localPath':r['path'],'path':cfg['prefix']+r['name'],'bytes':len(b),'sha256':sha(b),'gitBlobSHA':git,'fullBodyEqual':True,'gitBlobEqual':True})
payload=read(D/'actual-control-payload-candidate15-r6.private.json')
assert sha(payload)=='4197a6d1723fbc5d31a3330501d732bbb43ddb497cdae56930417a7c0d4172f0'
pp=json.loads(read(D/'actual-payload-double-read-candidate15-r6.json'));files=json.loads(payload)['files'];assert len(files)==len(pp['inputs'])==27
fresh=[]
for x in pp['inputs']:
 b=read(x['path']);assert len(b)==x['bytes'] and sha(b)==x['sha256'] and base64.b64decode(files[x['payloadPath']]['base64'],validate=True)==b;fresh.append(x)
binding=json.loads(read(D/'actual-root-binding-inverse-candidate15-r6.json'));protected=binding['protectedBodies'];assert len(protected)==97
for x in protected:
 b=read(x['path']);assert len(b)==x['bytes'] and sha(b)==x['sha256']
intentPath=D/'one-use-invocation-intent-candidate15-r6.json';intentRaw=read(intentPath);IH=sha(intentRaw)
assert IH=='331a4ee1aaddb8c77f751c3073180cb4714fd5ba2aed6f0866f15b41e9149c33'
intent=json.loads(intentRaw);assert intent['maximumInvocations']==1 and intent['automaticRetry'] is False and intent['candidateAuthorized'] is True
assert not os.path.lexists(intent['gcpExecutionDirectory'])
slotPath=B/'topic-question-study-preclaim-r1/complete-original-exact-ownership-and-closure-r1.json'
slotRaw=read(slotPath);assert len(slotRaw)==3596 and sha(slotRaw)=='00b3f48941b019327ab970bbac9af699b04b0a5da8f408bd75f4828f5b61c720'
slot=json.loads(slotRaw);assert slot['job']=='job_b8e8a9854232' and slot['allOriginalChildrenAndTransportsClosed'] is True and sum(x['commandGroups'] for x in slot['hostSummaries'])==2272
closure=slot['closure'];b=read(closure['path']);assert len(b)==closure['bytes']==921 and sha(b)==closure['sha256']=='aa93f34bbe7c9475eea006d12dda0e1e95bc8fffda58f8ecac2a088d89192063'
names=['actual-native-public-full-readback-candidate15-r6.json','sentinel-one-use-invoker-candidate15-r6.template.py','complete-original-one-use-invoker-inverse-candidate15-r6.json','prepare-original-public-proof-and-invoker-candidate15-r6.py','one-use-dispatch-start-candidate15-r6.json','actual-sentinel-one-use-invoker-candidate15-r6.py','invoker-publication-inputs-candidate15-r6.json']
for name in names:assert not os.path.lexists(D/name),name
proof={'schema':'pinkha.bookmark15.actual-public-input-readback/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'ALL_ACTUAL_GRANT_CONTROLS_PAYLOAD_FULLY_READ_BACK_BEFORE_DISPATCH','publicCommit':cfg['commit'],'allFullBodyAndGitBlobEqual':True,'fullPublicBodyCount':30,'fullPublicBodyBytes':sum(x['bytes'] for x in publicRows),'fullPublicRows':publicRows,'fresh27PayloadInputs':fresh,'fullPayloadDecodedBytes':sum(x['bytes'] for x in fresh),'payloadReadbackBoundary':'All27 actual decoded payload bodies fully compared on GCP. Entire raw canonical payload stays private; public source controls and own metadata only.','privatePayload':row(D/'actual-control-payload-candidate15-r6.private.json'),'privateCanonicalBodiesPublished':False,'originalRootGrantSHA256':'3cb9bbbf8d41a29b3f14af9ba27ed6289d4660648251d7c489c4ac0b0073035a','currentRoleSHA256':'d9c2704145975d6bea6641bdba50266f03a94f7fa9b7609801056e93a4b24d54','nativeSubmitted':False,'originalDynamicAdmissionStillRequired':True,'fullForeignRuntimeReceiptsPublication':'PRIVATE_GCP_MAC_ONLY_NOT_INCLUDED','requiredAuditSlotPositiveClosure':row(slotPath),'requiredAuditOriginalGCPClosure':row(closure['path']),'auditFailureBoundary':'Earlier b829 failed before exec/SSH; Root explicitly accepted the original sudo-prefix correction. Exact same original audit successor b8e8 completed with positive2272-group/three-transport/controller closure. No Engine observer added.'}
proofRow=write(D/names[0],(json.dumps(proof,sort_keys=True,indent=2)+'\n').encode());PH=proofRow['sha256']
original=B/'engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r5-candidate-nested-framing/candidate/outer/execution-bound-r1/actual-sentinel-one-use-invoker-candidate15-r5.py'
ob=read(original);assert sha(ob)=='493cfc0d3cdbe139df998c27347ca7052ca5ab02eee13ae521f3ad14f8fe2716'
plans={};chains=[]
ops=[
 ("D=Path("+repr(str(original.parent))+")","D=Path("+repr(str(D))+")",1),
 ('one-use-invocation-intent-candidate15-r5.json','one-use-invocation-intent-candidate15-r6.json',1),
 ('05f0eee8d1cea882c497f271df9245a0ccf8ee9f9585a3b185f1ff00ad89d739',IH,2),
 ('actual-native-public-full-readback-candidate15-r5.json',names[0],1),
 ('da7d542941a94444c903bd1061ed22f28e41bbe4ccb2d08d6e263d1e26025a43',PH,2),
 (str(B/'engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r5-candidate-nested-framing/root-one-original-bookmark15-candidate-r5-native-grant-r1.json'),str(N/'root-one-original-bookmark15-r6-native-grant-r1.json'),1),
 ('e56eb235d3646db4eb41fbcfa4a6105ddc028e42f681ad6847a4761290649248','3cb9bbbf8d41a29b3f14af9ba27ed6289d4660648251d7c489c4ac0b0073035a',1),
 ('f878e6f0bbe3523e29bdafd25546af89e1df3975eb9d5a5aea43eddfe0187b85','f214bbb687198ff44394ae66f829fce54d2afa08e40fddf308c04aae2e096f9d',1),
 ('2090d0004f8cee879c90010a98722048e8e8458a1af08c5b7d3907d2a4dbdea4','8d8388b1ae64b59f839ceea7a957ce317fdcdae29deb6bb258543a242e111990',2),
 ('20547d863469ddf4ecf34641d3dde0745422067bdffcbca2d0921a326965e167','f448cba0afd9abb72ee4777e964d5b36f33c1317b790e7ea3f6e98b0fe813825',2),
 ('actual-control-payload-candidate15-r5.private.json','actual-control-payload-candidate15-r6.private.json',1),
 ('e120f107a4709e0ab95b3ed08113d8b48580ca357edd85e1df95dfe9ca2f2f4a','4197a6d1723fbc5d31a3330501d732bbb43ddb497cdae56930417a7c0d4172f0',1),
 ('82e27c259c54b1fa597e51e311780f13fc85887b',cfg['commit'],1),
 ('one-use-dispatch-start-candidate15-r5.json','one-use-dispatch-start-candidate15-r6.json',1),
 ('actual-sentinel-one-use-invoker-candidate15-r5.py','actual-sentinel-one-use-invoker-candidate15-r6.py',1)]
new=deriv(original,D/names[1],ops)
assert funcs(new)==funcs(ob.decode()) and len(funcs(new))==1
oldTree=ast.parse(ob.decode());newTree=ast.parse(new);before=list(ast.walk(oldTree));after=list(ast.walk(newTree));assert len(before)==len(after)
literalMap={a:b for a,b,_ in ops};literalMap[str(original.parent)]=str(D);changes=[]
for a,z in zip(before,after):
 assert type(a) is type(z)
 if isinstance(a,ast.Constant) and a.value!=z.value:
  assert isinstance(a.value,str) and literalMap.get(a.value)==z.value,(a.value,z.value)
  changes.append({'old':a.value,'new':z.value});a.value=z.value
assert ast.dump(oldTree,include_attributes=False)==ast.dump(newTree,include_attributes=False)
invRow=write(D/names[1],new.encode())
originAuthor=B/'engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r5-candidate-nested-framing/prepare-original-public-proof-and-invoker-candidate15-r5.py'
assert sha(read(originAuthor))=='8128676aee0a5953724b3940fe0dc39c558a8ca9089040285e4d0ffd32f34ef8'
author=read(__file__);assert funcs(author.decode())==funcs(read(originAuthor).decode()) and len(funcs(author.decode()))==6
authorRow=write(D/names[3],author)
for x in protected:
 b=read(x['path']);assert len(b)==x['bytes'] and sha(b)==x['sha256']
inverse={'schema':'pinkha.bookmark15.original-one-use-literal-inverse/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'sourceOriginal':row(original,ob),'chains':chains,'literalASTChanges':changes,'allOtherASTNodesExact':True,'originalExactFunctionUnchanged':True,'sixOriginalAuthorHelpersUnchanged':True,'proof':proofRow,'invoker':invRow,'author':authorRow,'protectedCount':97,'allProtectedExactBeforeAfter':True,'nativeSubmitted':False,'maximumInvocations':1,'automaticRetry':False,'candidateAuthorized':True,'runtimeSourcesUnchanged':True,'publicCommit':cfg['commit'],'actualNativeBudgetMiB':[2560,2048],'sourceIncludedOnceMiB':[64,256],'privateCanonicalPayloadPublished':False,'positiveRequiredAuditClosure':row(slotPath)}
inverseRow=write(D/names[2],(json.dumps(inverse,sort_keys=True,indent=2)+'\n').encode())
rows=[proofRow,invRow,inverseRow,authorRow]
prefix=cfg['prefix']+'execution-bound-r1/'
packet={'base':cfg['commit'],'entries':[dict(x,localPath=x['path'],path=prefix+Path(x['path']).name,content=read(x['path']).decode()) for x in rows]}
packetRow=write(D/names[6],(json.dumps(packet,sort_keys=True)+'\n').encode())
print(json.dumps({'proof':proofRow,'invoker':invRow,'inverse':inverseRow,'author':authorRow,'publicationPacket':packetRow,'publicBodyBytes':sum(x['bytes'] for x in rows),'literalOperations':len(ops),'nativeSubmitted':False}))
