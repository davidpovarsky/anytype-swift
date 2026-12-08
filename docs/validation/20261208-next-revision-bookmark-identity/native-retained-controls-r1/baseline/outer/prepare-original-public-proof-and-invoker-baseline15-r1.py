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
A=B/'anytypecore-four-fixture-cohort-preclaim'
N=B/'engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r1';D=N/'baseline/outer'
cfg=json.loads(sys.argv[1]);assert cfg['publicCommit']=='a47f7639fc7558f872456dcfb2fa190182675bd4' and len(cfg['publicRows'])==10
for r in cfg['publicRows']:
 b=read(r['localPath']);assert len(b)==r['bytes'] and sha(b)==r['sha256'] and row(r['localPath'],b)['gitBlobSHA']==r['gitBlobSHA'] and r['fullBodyEqual'] and r['gitBlobEqual']
payload=read(D/'actual-control-payload-baseline15-r1.json');assert sha(payload)=='c659f296b639d2ce3848bf99a98118e500f544ba27b81ea6f7c6a4752c3034a3'
pp=json.loads(read(D/'actual-payload-double-read-baseline15-r1.json'));files=json.loads(payload)['files'];assert len(files)==len(pp['inputs'])==27
fresh=[]
for x in pp['inputs']:
 b=read(x['path']);assert len(b)==x['bytes'] and sha(b)==x['sha256'] and base64.b64decode(files[x['payloadPath']]['base64'],validate=True)==b
 fresh.append(x)
binding=json.loads(read(D/'actual-root-binding-inverse-baseline15-r1.json'))
protected=binding.get('protectedBodies',binding.get('protectedOriginals'));assert len(protected)==116
for x in protected:
 b=read(x['path']);assert len(b)==x['bytes'] and sha(b)==x['sha256']
intent=json.loads(read(D/'one-use-invocation-intent-baseline15-r1.json'))
assert intent['maximumInvocations']==1 and intent['automaticRetry'] is False and intent['candidateAuthorized'] is False
assert not os.path.lexists(intent['gcpExecutionDirectory'])
names=['actual-native-public-full-readback-baseline15-r1.json','sentinel-one-use-invoker-baseline15-r1.template.py','complete-original-one-use-invoker-inverse-baseline15-r1.json','prepare-original-public-proof-and-invoker-baseline15-r1.py','one-use-dispatch-start-baseline15-r1.json','actual-sentinel-one-use-invoker-baseline15-r1.py','invoker-publication-inputs-baseline15-r1.json']
for name in names:assert not os.path.lexists(D/name),name
proof={'schema':'pinkha.bookmark15.actual-public-input-readback/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'ALL_ACTUAL_GRANT_CONTROLS_PAYLOAD_FULLY_READ_BACK_BEFORE_DISPATCH','publicCommit':cfg['publicCommit'],'allFullBodyAndGitBlobEqual':True,'fullPublicBodyCount':10,'fullPublicBodyBytes':sum(x['bytes'] for x in cfg['publicRows']),'fullPublicRows':cfg['publicRows'],'fresh27PayloadInputs':fresh,'fullPayloadDecodedBytes':sum(x['bytes'] for x in fresh),'originalRootGrantSHA256':'23a2e78f90141f4fb206b7c7d72dbee4c7ddd26e89bcaba5ecf9853def54860c','currentRoleSHA256':'3abfada6352c85633378410d435f7edd0f2fbb40795450e2463c35a7e8d060f1','nativeSubmitted':False,'originalDynamicAdmissionStillRequired':True,'fullForeignRuntimeReceiptsPublication':'PRIVATE_GCP_MAC_ONLY_NOT_INCLUDED'}
proofRow=write(D/names[0],(json.dumps(proof,sort_keys=True,indent=2)+'\n').encode());PH=proofRow['sha256']
original=A/'native-outer-r8-supervisor-memory-lifetime/candidate/sentinel-one-use-invoker-r6.template.py'
ob=read(original);assert sha(ob)=='1a9fd837df6b8f1b54a4361c5272eab4b8b2aa2ad19844f92af084d0d8e8d99c'
plans={};chains=[]
ops=[
(str(original.parent),str(D),1),
('one-use-invocation-intent-r6.json','one-use-invocation-intent-baseline15-r1.json',1),
('10ca155e53fc1a2b649c100a46de6411d343ff5d92c206a6e61c2d5a37207661','d8c9109ded4ce881d19967ef87425b73ed8f32d5229111189aad79f64b3a99ee',2),
('actual-native-public-full-readback-r6.json',names[0],1),
('9cfad638479ea05fb8fec55252e00f5bffd204e3ef4c9b03604eb29e7199faad',PH,2),
(str(A/'native-outer-r8-supervisor-memory-lifetime/root-one-original-candidate-r6-native-grant-r1.json'),str(N/'root-one-original-bookmark-baseline15-native-grant-r1.json'),1),
('e7111237cf34ef863df33a1eb3d03072e2ed42c89c9130a996645a107bad259f','23a2e78f90141f4fb206b7c7d72dbee4c7ddd26e89bcaba5ecf9853def54860c',1),
('8947a19b9b1f6342ba3294a8bca972dba9d3f0b8e30a0d5503f3f0769adb3638','cd6b19c0c79830fe3a6145beb8784448a00ad5ea607de1952e1c763c1b486d8a',1),
('6e71f45b69e98bd2a73a7a6708b09e2e265fb7e534a1136f0f07e53dd230fdf1','8707cf8588dc3dd2614e05ca696918e7632ea69c682728a7ba4250f7504dbd7e',2),
('365e8f93ce32cfcc3c5c8ee70f532436077767424f591d2fbab4fb2b0314d1db','8bcfcc1f4dd90a0563830178d75e22f09b9344b700867b473a5c90096cbe5aaa',2),
('actual-control-payload-r6.json','actual-control-payload-baseline15-r1.json',1),
('d45c461b6c52a392f4db0058984c19796f016dae5d406fe515a4c8e2bd271036','c659f296b639d2ce3848bf99a98118e500f544ba27b81ea6f7c6a4752c3034a3',1),
('4ca55c5339d62ee7bcd705fd34ae747d61e14f94',cfg['publicCommit'],1),
("len(proof['fresh20PayloadInputs'])==20","len(proof['fresh27PayloadInputs'])==27",1),
("intent['candidateAuthorized'] is True","intent['candidateAuthorized'] is False",1),
('one-use-dispatch-start-r6.json','one-use-dispatch-start-baseline15-r1.json',1),
('actual-sentinel-one-use-invoker-r6.py','actual-sentinel-one-use-invoker-baseline15-r1.py',1),
('pinkha.core40-one-use-dispatch/1','pinkha.bookmark15-one-use-dispatch/1',1)]
new=deriv(original,D/names[1],ops);assert funcs(new)==funcs(ob.decode()) and len(funcs(new))==1
ast.parse(new);invRow=write(D/names[1],new.encode())
author=Path(__file__).read_bytes();assert funcs(author.decode())==funcs(read(D/'bind-one-original-baseline15-actual-r1.py').decode())
authorRow=write(D/names[3],author)
for x in protected:
 b=read(x['path']);assert len(b)==x['bytes'] and sha(b)==x['sha256']
inverse={'schema':'pinkha.bookmark15.original-one-use-literal-inverse/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'sourceOriginal':row(original,ob),'chains':chains,'originalExactFunctionUnchanged':True,'sixOriginalAuthorHelpersUnchanged':True,'proof':proofRow,'invoker':invRow,'author':authorRow,'protectedCount':116,'allProtectedExactBeforeAfter':True,'nativeSubmitted':False,'maximumInvocations':1,'automaticRetry':False,'candidateAuthorized':False,'runtimeSourcesUnchanged':True,'publicCommit':cfg['publicCommit'],'actualNativeBudgetMiB':[2560,2048],'sourceIncludedOnceMiB':[64,256]}
inverseRow=write(D/names[2],(json.dumps(inverse,sort_keys=True,indent=2)+'\n').encode())
rows=[proofRow,invRow,inverseRow,authorRow];prefix='docs/validation/20261208-next-revision-bookmark-identity/native-retained-controls-r1/baseline/outer/'
packet={'base':cfg['publicCommit'],'entries':[dict(x,localPath=x['path'],path=prefix+Path(x['path']).name,content=read(x['path']).decode()) for x in rows]}
packetRow=write(D/names[6],(json.dumps(packet,sort_keys=True)+'\n').encode())
print(json.dumps({'proof':proofRow,'invoker':invRow,'inverse':inverseRow,'author':authorRow,'publicationPacket':packetRow,'publicBodyBytes':sum(x['bytes'] for x in rows),'literalOperations':len(ops),'nativeSubmitted':False}))
