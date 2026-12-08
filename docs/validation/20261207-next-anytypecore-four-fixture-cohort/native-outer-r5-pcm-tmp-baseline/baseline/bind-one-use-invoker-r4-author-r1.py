from pathlib import Path
import json,hashlib,os,stat,datetime,ast,sys,base64
A=Path('/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim');D=A/'native-outer-r5-pcm-tmp-baseline/baseline';OLD=A/'native-outer-r4-current-pdf-identity/baseline'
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
rows=json.loads(sys.argv[1]);assert len(rows)==13
for x in rows:
 b=read(x['path']);assert len(b)==x['bytes'] and sha(b)==x['sha256'] and meta(x['path'],b)['gitBlobSHA']==x['gitBlobSHA'] and x['fullBodyEqual'] is True and x['publicCommit']=='f1c535cd0b30f12da681d9abf91fe16431a287a6'
pp=json.loads(read(D/'actual-payload-double-read-r4.json'));payload=json.loads(read(D/'actual-control-payload-r4.json'));fresh=[]
for x in pp['inputs']:
 b=read(x['path']);assert len(b)==x['bytes'] and sha(b)==x['sha256'];assert base64.b64decode(payload['files'][x['payloadPath']]['base64'],validate=True)==b;fresh.append(x)
assert len(fresh)==19 and sum(x['bytes'] for x in fresh)==842706
proof={'schema':'pinkha.core40-r4-actual-public-full-readback/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'ALL_ACTUAL_GRANT_CONTROLS_PAYLOAD_FULLY_READ_BACK_BEFORE_DISPATCH','allFullBodyAndGitBlobEqual':True,'publicCommit':'f1c535cd0b30f12da681d9abf91fe16431a287a6','normalParent':'8535ce8fb08b18850bb7aa57b9383fd00510dba2','rows':rows,'fullBodies':13,'totalBytes':sum(x['bytes'] for x in rows),'fresh19PayloadInputs':fresh,'nativeSubmissionYet':False,'candidateAuthorized':False,'maximumInvocations':1,'actualGrantSHA256':'1cf2e600cd3dcb43c0ce0558b1c56c242c9133a4db530fbcb6015458e66f4918','liveCanonicalCapacityAdmissionStillRequired':True}
pb=(json.dumps(proof,sort_keys=True,indent=2)+'\n').encode();PH=sha(pb)
old=read(OLD/'sentinel-one-use-invoker-r3.template.py').decode();assert sha(old.encode())=='819c81de36a2c92b0f8b5a8ae68bb7f03a4f5fcbf2813f4743b288a146e9f156'
ops=[
 ('native-outer-r4-current-pdf-identity/baseline','native-outer-r5-pcm-tmp-baseline/baseline',1),
 ('one-use-invocation-intent-r3.json','one-use-invocation-intent-r4.json',1),
 ('actual-native-public-full-readback-r3.json','actual-native-public-full-readback-r4.json',1),
 ('root-one-original-baseline40-grant-r3.json','root-one-original-baseline40-grant-r4-bound-paths-r1.json',1),
 ('actual-control-payload-r3.json','actual-control-payload-r4.json',1),
 ('one-use-dispatch-start-r3.json','one-use-dispatch-start-r4.json',1),
 ('actual-sentinel-one-use-invoker-r3.py','actual-sentinel-one-use-invoker-r4.py',1),
 ('6021cbdd9f4554129fe884810d277cf2344bc80613726f6f7334fa103209779e','f9d81ff22672129b004b6d5089621348a7b286d94fe8a6116582ce9192d4bd48',2),
 ('9d5db3337b58c22de9cea76b7fe73a9a6323f38af55e8ff38afd5cad2db01741',PH,2),
 ('0be85a855fe1f075f60dcfb2adb25f2197cabfb03e43d060e5b80cd3748c253d','1cf2e600cd3dcb43c0ce0558b1c56c242c9133a4db530fbcb6015458e66f4918',1),
 ('80ae13a41336a9ae5fa6961c681695da447c34a56e6907329fa941108e704557','8ba2cf7883fcff70fbbd0eff9b36b7dbc48b937f393836ee811ab15bf5b825e6',1),
 ('207037d9795504d74c31c8fa3bb36ae8a9e64bd8430502ad2edc0ec5f7cfa6d2','8b91edc3f8aa1be6228ce6ab3d671ecbae2a9c1d9721a6a356124682114ece13',2),
 ('b0427609bbcce473e391e0416e28e4c37a91071e0993871559209d6ffdc709c0','47cc433d59e82892d59d265f6412e130083ad0aa86ed8e5e68a0a6ad21fc9265',2),
 ('88178208a90f08b713d326762bcd8de9fc4f89320655448e02d2de11136f9a35','f74df67cec57b62110ea8fd7bf2ba94afa6ae9f0225aebfe464bd9227e9843f9',1),
 ('658dbe0e3d4454671b5a80961ca4f8b9327fc376','f1c535cd0b30f12da681d9abf91fe16431a287a6',1)]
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
intent=json.loads(read(D/'one-use-invocation-intent-r4.json'));assert not os.path.lexists(intent['gcpExecutionDirectory'])
assert not os.path.lexists(D/'one-use-dispatch-start-r4.json') and not os.path.lexists(D/'actual-sentinel-one-use-invoker-r4.py')
for n in ['actual-native-public-full-readback-r4.json','sentinel-one-use-invoker-r4.template.py','one-use-invoker-original-inverse-r4.json','bind-one-use-invoker-r4-author-r1.py']:assert not os.path.lexists(D/n)
inv={'schema':'pinkha.core40-r4-original-one-use-invoker-inverse/1','original':meta(OLD/'sentinel-one-use-invoker-r3.template.py',old.encode()),'derivative':meta(D/'sentinel-one-use-invoker-r4.template.py',s.encode()),'operations':steps,'wholeForwardReverseExact':True,'oneOriginalExactHelperUnchanged':True,'actualAuthority':'1cf2e600cd3dcb43c0ce0558b1c56c242c9133a4db530fbcb6015458e66f4918','publicReadbackSHA256':PH,'executionStillAbsent':True,'sourceCaptureAndExclusiveDispatchMarkerLogicUnchanged':True,'automaticRetry':False,'candidateAuthorized':False}
outputs=[(D/'actual-native-public-full-readback-r4.json',pb),(D/'sentinel-one-use-invoker-r4.template.py',s.encode()),(D/'one-use-invoker-original-inverse-r4.json',(json.dumps(inv,sort_keys=True,indent=2)+'\n').encode()),(D/'bind-one-use-invoker-r4-author-r1.py',Path(__file__).read_bytes())]
written=[write(p,b) for p,b in outputs]
print(json.dumps({'written':written,'bodies':[{'path':str(p),'body':b.decode()} for p,b in outputs],'nativeInvoked':False}))
