from pathlib import Path
import json,hashlib,os,stat,datetime,ast,sys,base64
A=Path('/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim');D=A/'native-outer-r8-supervisor-memory-lifetime/candidate';OLD=A/'native-outer-r7-protoc-extraction-candidate/candidate'
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):
 p=Path(p);s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and p.resolve()==p
 b=p.read_bytes();z=p.lstat();assert(s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(z.st_dev,z.st_ino,z.st_mode,z.st_uid,z.st_gid,z.st_size,z.st_mtime_ns,z.st_ctime_ns)
 return b
def meta(p,b):
 return {'path':str(p),'bytes':len(b),'sha256':sha(b),'gitBlobSHA':hashlib.sha1(('blob '+str(len(b))+'\0').encode()+b).hexdigest()}
def write(p,b):
 with p.open('xb') as f:f.write(b)
 assert read(p)==b
 return meta(p,b)
def funcs(t):
 l=t.splitlines(keepends=True);return {n.name:''.join(l[n.lineno-1:n.end_lineno]) for n in ast.parse(t).body if isinstance(n,ast.FunctionDef)}

rows=json.loads(sys.argv[1]);assert len(rows)==12
for x in rows:
 b=read(x['path']);assert len(b)==x['bytes'] and sha(b)==x['sha256'] and meta(x['path'],b)['gitBlobSHA']==x['gitBlobSHA'] and x['fullBodyEqual'] is True and x['publicCommit']=='4ca55c5339d62ee7bcd705fd34ae747d61e14f94'
pp=json.loads(read(D/'actual-payload-double-read-r6.json'));payload=json.loads(read(D/'actual-control-payload-r6.json'));fresh=[]
for x in pp['inputs']:
 b=read(x['path']);assert len(b)==x['bytes'] and sha(b)==x['sha256'];assert base64.b64decode(payload['files'][x['payloadPath']]['base64'],validate=True)==b;fresh.append(x)
assert len(fresh)==20 and sum(x['bytes'] for x in fresh)==853356
proof={'schema':'pinkha.core40-candidate-r6-actual-public-full-readback/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'ALL_ACTUAL_GRANT_CONTROLS_PAYLOAD_FULLY_READ_BACK_BEFORE_DISPATCH','allFullBodyAndGitBlobEqual':True,'publicCommit':'4ca55c5339d62ee7bcd705fd34ae747d61e14f94','normalParent':'a292c94bb1189909ba095dea123205c4d7a0fd86','rows':rows,'fullBodies':12,'totalBytes':sum(x['bytes'] for x in rows),'fresh20PayloadInputs':fresh,'nativeSubmissionYet':False,'candidateAuthorized':True,'maximumInvocations':1,'actualGrantSHA256':'e7111237cf34ef863df33a1eb3d03072e2ed42c89c9130a996645a107bad259f','liveCanonicalCapacityAdmissionStillRequired':True,'unchangedOriginal24MiBSupervisorGuard':True,'completePublicResponseEqualsLocalPacket':meta(D/'complete-actual-publication-inputs-r6.json',read(D/'complete-actual-publication-inputs-r6.json'))}
pb=(json.dumps(proof,sort_keys=True,indent=2)+'\n').encode();PH=sha(pb)
old=read(OLD/'sentinel-one-use-invoker-r5.template.py').decode();assert sha(old.encode())=='273d79e13d2926bdd9f97ed58445b25644f32020a69659286df523e2afd82a38'
ops=[
 ('native-outer-r7-protoc-extraction-candidate/candidate','native-outer-r8-supervisor-memory-lifetime/candidate',1),
 ('root-one-original-core40-independent-candidate-grant-r5.json',str(D.parent/'root-one-original-candidate-r6-native-grant-r1.json'),1),
 ('ca46ecb600d19ddec1c271cddab49527dae0f5b1a320daff855951df92f62106','10ca155e53fc1a2b649c100a46de6411d343ff5d92c206a6e61c2d5a37207661',2),
 ('f33fe57c44ce1f68c5a582a7096ee6467fa27fbd207c179ae83aa456010e2040',PH,2),
 ('6b8376c98d5d6563b27000e33397627696ceb951452b68d298257eb51e5c2d66','e7111237cf34ef863df33a1eb3d03072e2ed42c89c9130a996645a107bad259f',1),
 ('fb778455b30863c3cb066bfa6ce35aa39b3fabbf56cdfc6e3d80283e0690c681','8947a19b9b1f6342ba3294a8bca972dba9d3f0b8e30a0d5503f3f0769adb3638',1),
 ('74aa30eede1dcd3a79e2fb07ca375e45bd725b9274f4e76772750d59e0d5dbca','6e71f45b69e98bd2a73a7a6708b09e2e265fb7e534a1136f0f07e53dd230fdf1',2),
 ('gcp_launcher.execution-bound.py','gcp_launcher.review-bound.py',2),
 ('82c776ab31b422a4070109ada5a72b640a37cf3c7a954ec33fad5079d9b8375a','365e8f93ce32cfcc3c5c8ee70f532436077767424f591d2fbab4fb2b0314d1db',2),
 ('25f08323431db8f2161611b815edebeedc9d6a88dd3dcb76e7a277297581143e','d45c461b6c52a392f4db0058984c19796f016dae5d406fe515a4c8e2bd271036',1),
 ('f345c4cd6e2b73b9ef6ea901244eb467dd465584','4ca55c5339d62ee7bcd705fd34ae747d61e14f94',1),
 ('-r5.json','-r6.json',4),('-r5.py','-r6.py',1)]
s=old;steps=[]
for a,b,count in ops:
 assert s.count(a)==count,(a,s.count(a),count)
 before=sha(s.encode());ix=[];i=0
 while True:
  j=s.find(a,i)
  if j<0:break
  ix.append(j);i=j+len(a)
 edits=[{'beforeOffset':j,'afterOffset':j+k*(len(b)-len(a)),'old':a,'new':b} for k,j in enumerate(ix)]
 s=s.replace(a,b);steps.append({'old':a,'new':b,'count':count,'edits':edits,'beforeSHA256':before,'afterSHA256':sha(s.encode())})
back=s
for op in reversed(steps):
 assert sha(back.encode())==op['afterSHA256']
 for e in reversed(op['edits']):
  j=e['afterOffset'];assert back[j:j+len(e['new'])]==e['new'];back=back[:j]+e['old']+back[j+len(e['new']):]
 assert sha(back.encode())==op['beforeSHA256']
assert back==old and funcs(old)==funcs(s) and len(funcs(s))==1
originalAuthor=OLD/'bind-one-use-candidate-invoker-r5-author-r1.py';authorRaw=Path(__file__).read_bytes()
assert funcs(read(originalAuthor).decode())==funcs(authorRaw.decode()) and len(funcs(authorRaw.decode()))==5
intent=json.loads(read(D/'one-use-invocation-intent-r6.json'));assert not os.path.lexists(intent['gcpExecutionDirectory'])
assert not os.path.lexists(D/'one-use-dispatch-start-r6.json') and not os.path.lexists(D/'actual-sentinel-one-use-invoker-r6.py')
for n in ['actual-native-public-full-readback-r6.json','sentinel-one-use-invoker-r6.template.py','one-use-invoker-original-inverse-r6.json','bind-one-use-candidate-invoker-r6-author-r1.py']:assert not os.path.lexists(D/n)
inv={'schema':'pinkha.core40-candidate-r6-original-one-use-invoker-inverse/1','original':meta(OLD/'sentinel-one-use-invoker-r5.template.py',old.encode()),'derivative':meta(D/'sentinel-one-use-invoker-r6.template.py',s.encode()),'operations':steps,'wholeForwardReverseExact':True,'oneOriginalExactHelperUnchanged':True,'fiveOriginalAuthorHelpersUnchanged':True,'actualAuthority':'e7111237cf34ef863df33a1eb3d03072e2ed42c89c9130a996645a107bad259f','publicReadbackSHA256':PH,'executionStillAbsent':True,'sourceCaptureAndExclusiveDispatchMarkerLogicUnchanged':True,'automaticRetry':False,'candidateAuthorized':True}
outputs=[(D/'actual-native-public-full-readback-r6.json',pb),(D/'sentinel-one-use-invoker-r6.template.py',s.encode()),(D/'one-use-invoker-original-inverse-r6.json',(json.dumps(inv,sort_keys=True,indent=2)+'\n').encode()),(D/'bind-one-use-candidate-invoker-r6-author-r1.py',authorRaw)]
written=[write(p,b) for p,b in outputs]
print(json.dumps({'written':written,'bodies':[{'path':str(p),'body':b.decode()} for p,b in outputs],'nativeInvoked':False}))
