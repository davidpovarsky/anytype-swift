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
N=B/'engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r3-anonymous-compact'
D=N/'baseline/outer/execution-bound-r1'
cfg=json.loads(read(D/'actual-public-response-intake-baseline15-r3.private.json'))
assert cfg['publicCommit']=='25d5539ee11baa9540ce905f6f5b00aa04cc92fb' and len(cfg['files'])==15
publicRows=[]
for x in cfg['files']:
 b=read(x['path']);actual=x['git']['content'].encode()
 assert actual==b and len(b)==x['bytes'] and sha(b)==x['sha256']
 git=row(x['path'],b)['gitBlobSHA'];assert git==x['git']['sha']
 publicRows.append({'localPath':x['path'],'path':x['publicPath'],'bytes':len(b),'sha256':sha(b),'gitBlobSHA':git,'fullBodyEqual':True,'gitBlobEqual':True})
payload=read(D/'actual-control-payload-baseline15-r3.private.json')
assert sha(payload)=='23d5ac2ae62cab1c2edfea19e04ffb284346f2b4b4f51c82f72e5e9d47e2641c'
pp=json.loads(read(D/'actual-payload-double-read-baseline15-r3.json'));files=json.loads(payload)['files']
assert len(files)==len(pp['inputs'])==27
fresh=[]
for x in pp['inputs']:
 b=read(x['path']);assert len(b)==x['bytes'] and sha(b)==x['sha256'] and base64.b64decode(files[x['payloadPath']]['base64'],validate=True)==b
 fresh.append(x)
binding=json.loads(read(D/'actual-root-binding-inverse-baseline15-r3.json'));protected=binding['protectedBodies'];assert len(protected)==215
for x in protected:
 b=read(x['path']);assert len(b)==x['bytes'] and sha(b)==x['sha256']
intent=json.loads(read(D/'one-use-invocation-intent-baseline15-r3.json'))
assert intent['maximumInvocations']==1 and intent['automaticRetry'] is False and intent['candidateAuthorized'] is False
assert not os.path.lexists(intent['gcpExecutionDirectory'])
names=['actual-native-public-full-readback-baseline15-r3.json','sentinel-one-use-invoker-baseline15-r3.template.py','complete-original-one-use-invoker-inverse-baseline15-r3.json','prepare-original-public-proof-and-invoker-baseline15-r3.py','one-use-dispatch-start-baseline15-r3.json','actual-sentinel-one-use-invoker-baseline15-r3.py','invoker-publication-inputs-baseline15-r3.json']
for name in names:assert not os.path.lexists(D/name),name
proof={'schema':'pinkha.bookmark15.actual-public-input-readback/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'status':'ALL_ACTUAL_GRANT_CONTROLS_PAYLOAD_FULLY_READ_BACK_BEFORE_DISPATCH','publicCommit':cfg['publicCommit'],
 'allFullBodyAndGitBlobEqual':True,'fullPublicBodyCount':15,'fullPublicBodyBytes':sum(x['bytes'] for x in publicRows),'fullPublicRows':publicRows,
 'fresh27PayloadInputs':fresh,'fullPayloadDecodedBytes':sum(x['bytes'] for x in fresh),
 'payloadReadbackBoundary':'All27 actual decoded payload bodies fully compared on GCP. Entire raw canonical payload stays private; public source controls and own metadata only.',
 'privatePayload':row(D/'actual-control-payload-baseline15-r3.private.json'),'privateCanonicalBodiesPublished':False,
 'originalRootGrantSHA256':'9eafb41ad11b6dbe14b699d7b4fa4ff37a61ccd21230acadb47ccc11eb1a27c9',
 'currentRoleSHA256':'441772ef3c7a9c3b8e1d8037f4f663164ef23187d880a6465d70b71428cedb6a',
 'nativeSubmitted':False,'originalDynamicAdmissionStillRequired':True,'fullForeignRuntimeReceiptsPublication':'PRIVATE_GCP_MAC_ONLY_NOT_INCLUDED'}
proofRow=write(D/names[0],(json.dumps(proof,sort_keys=True,indent=2)+'\n').encode());PH=proofRow['sha256']
original=B/'engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r1/baseline/outer/actual-sentinel-one-use-invoker-baseline15-r1.py'
ob=read(original);assert sha(ob)=='d30f3930ba4ee3d699663c46c01eb52823f50e590f60e88a4d8b9250b012618f'
plans={};chains=[]
ops=[
 ("D=Path("+repr(str(original.parent))+")","D=Path("+repr(str(D))+")",1),
 ('one-use-invocation-intent-baseline15-r1.json','one-use-invocation-intent-baseline15-r3.json',1),
 ('d8c9109ded4ce881d19967ef87425b73ed8f32d5229111189aad79f64b3a99ee','545d480e48ff1ad1312a625d41e8e1d61b9e10ce02fa2036b3cfbac5b32b18bd',2),
 ('actual-native-public-full-readback-baseline15-r1.json',names[0],1),
 ('b4f215a53c0a56176e3cd2e728febbacd68684968caf96e446e9e3f26ef5cd59',PH,2),
 (str(B/'engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r1/root-one-original-bookmark-baseline15-native-grant-r1.json'),str(N/'root-one-original-bookmark15-r3-native-grant-r1.json'),1),
 ('23a2e78f90141f4fb206b7c7d72dbee4c7ddd26e89bcaba5ecf9853def54860c','9eafb41ad11b6dbe14b699d7b4fa4ff37a61ccd21230acadb47ccc11eb1a27c9',1),
 ('cd6b19c0c79830fe3a6145beb8784448a00ad5ea607de1952e1c763c1b486d8a','e8bc399bb335c4d7c6b3fd14ae92023e97fce27e33f1f27a9772d7cbf4868dcb',1),
 ('8707cf8588dc3dd2614e05ca696918e7632ea69c682728a7ba4250f7504dbd7e','53a2e60a0863a8e83233171807acc2b8f2b704d7e7664e3536198817ff510897',2),
 ('8bcfcc1f4dd90a0563830178d75e22f09b9344b700867b473a5c90096cbe5aaa','254f0924a2e011a6f7acfb224fb4bf3da69a16503f5edfa5a36ec54698c3d81b',2),
 ('gcp_launcher.review-bound.py','gcp_launcher.execution-bound.py',2),
 ('actual-control-payload-baseline15-r1.json','actual-control-payload-baseline15-r3.private.json',1),
 ('c659f296b639d2ce3848bf99a98118e500f544ba27b81ea6f7c6a4752c3034a3','23d5ac2ae62cab1c2edfea19e04ffb284346f2b4b4f51c82f72e5e9d47e2641c',1),
 ('a47f7639fc7558f872456dcfb2fa190182675bd4',cfg['publicCommit'],1),
 ('one-use-dispatch-start-baseline15-r1.json','one-use-dispatch-start-baseline15-r3.json',1),
 ('actual-sentinel-one-use-invoker-baseline15-r1.py','actual-sentinel-one-use-invoker-baseline15-r3.py',1)]
new=deriv(original,D/names[1],ops)
assert funcs(new)==funcs(ob.decode()) and len(funcs(new))==1
oldTree=ast.parse(ob.decode());newTree=ast.parse(new);beforeNodes=list(ast.walk(oldTree));afterNodes=list(ast.walk(newTree));assert len(beforeNodes)==len(afterNodes)
literalMap={a:b for a,b,_ in ops};literalMap[str(original.parent)]=str(D);literalChanges=[]
for a,z in zip(beforeNodes,afterNodes):
 assert type(a) is type(z)
 if isinstance(a,ast.Constant) and a.value!=z.value:
  assert isinstance(a.value,str) and literalMap.get(a.value)==z.value,(a.value,z.value)
  literalChanges.append({'old':a.value,'new':z.value});a.value=z.value
assert ast.dump(oldTree,include_attributes=False)==ast.dump(newTree,include_attributes=False)
invRow=write(D/names[1],new.encode())
author=Path(__file__).read_bytes();originAuthor=B/'engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r1/baseline/outer/prepare-original-public-proof-and-invoker-baseline15-r1.py'
assert sha(read(originAuthor))=='70f1e0b0bb040505533b77d2063d1dbcca17cbc4f24abdee9f0f16b2a05c93fd'
assert funcs(author.decode())==funcs(read(originAuthor).decode()) and len(funcs(author.decode()))==6
authorRow=write(D/names[3],author)
for x in protected:
 b=read(x['path']);assert len(b)==x['bytes'] and sha(b)==x['sha256']
inverse={'schema':'pinkha.bookmark15.original-one-use-literal-inverse/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'sourceOriginal':row(original,ob),'chains':chains,'literalASTChanges':literalChanges,'allOtherASTNodesExact':True,
 'originalExactFunctionUnchanged':True,'sixOriginalAuthorHelpersUnchanged':True,'proof':proofRow,'invoker':invRow,'author':authorRow,
 'protectedCount':215,'allProtectedExactBeforeAfter':True,'nativeSubmitted':False,'maximumInvocations':1,'automaticRetry':False,
 'candidateAuthorized':False,'runtimeSourcesUnchanged':True,'publicCommit':cfg['publicCommit'],'actualNativeBudgetMiB':[2560,2048],
 'sourceIncludedOnceMiB':[64,256],'privateCanonicalPayloadPublished':False}
inverseRow=write(D/names[2],(json.dumps(inverse,sort_keys=True,indent=2)+'\n').encode())
rows=[proofRow,invRow,inverseRow,authorRow]
prefix='docs/validation/20261208-next-revision-bookmark-identity/native-retained-controls-r3-anonymous-compact/baseline/outer/execution-bound-r1/'
packet={'base':cfg['publicCommit'],'entries':[dict(x,localPath=x['path'],path=prefix+Path(x['path']).name,content=read(x['path']).decode()) for x in rows]}
packetRow=write(D/names[6],(json.dumps(packet,sort_keys=True)+'\n').encode())
print(json.dumps({'proof':proofRow,'invoker':invRow,'inverse':inverseRow,'author':authorRow,'publicationPacket':packetRow,'publicBodyBytes':sum(x['bytes'] for x in rows),'literalOperations':len(ops),'nativeSubmitted':False}))
