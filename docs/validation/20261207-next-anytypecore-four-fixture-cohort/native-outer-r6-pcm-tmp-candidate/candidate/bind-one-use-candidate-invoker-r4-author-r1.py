from pathlib import Path
import json,hashlib,os,stat,datetime,ast,sys,base64
A=Path('/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim');D=A/'native-outer-r6-pcm-tmp-candidate/candidate';OLD=A/'native-outer-r5-pcm-tmp-baseline/baseline'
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
 b=read(x['path']);assert len(b)==x['bytes'] and sha(b)==x['sha256'] and meta(x['path'],b)['gitBlobSHA']==x['gitBlobSHA'] and x['fullBodyEqual'] is True and x['publicCommit']=='f1228586a6a2bd454dff98d2d792249e3a628900'
pp=json.loads(read(D/'actual-payload-double-read-r4.json'));payload=json.loads(read(D/'actual-control-payload-r4.json'));fresh=[]
for x in pp['inputs']:
 b=read(x['path']);assert len(b)==x['bytes'] and sha(b)==x['sha256'];assert base64.b64decode(payload['files'][x['payloadPath']]['base64'],validate=True)==b;fresh.append(x)
assert len(fresh)==20 and sum(x['bytes'] for x in fresh)==845833
proof={'schema':'pinkha.core40-candidate-r4-actual-public-full-readback/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'ALL_ACTUAL_GRANT_CONTROLS_PAYLOAD_FULLY_READ_BACK_BEFORE_DISPATCH','allFullBodyAndGitBlobEqual':True,'publicCommit':'f1228586a6a2bd454dff98d2d792249e3a628900','normalParent':'985f81600d13fcc21ac81b1f1d41c7d06e6af036','rows':rows,'fullBodies':12,'totalBytes':sum(x['bytes'] for x in rows),'fresh20PayloadInputs':fresh,'nativeSubmissionYet':False,'candidateAuthorized':True,'maximumInvocations':1,'actualGrantSHA256':'32c3b9fb662725151a4c34411b7a7bc6c5b9d22758bd03fb306e134330a2d99a','liveCanonicalCapacityAdmissionStillRequired':True}
pb=(json.dumps(proof,sort_keys=True,indent=2)+'\n').encode();PH=sha(pb)
old=read(OLD/'sentinel-one-use-invoker-r4.template.py').decode();assert sha(old.encode())=='46c6e3ec247b1ba43f6ac50b8f52cccacb4f6b6023f4b38a972f0249c3833323'
ops=[
 ('native-outer-r5-pcm-tmp-baseline/baseline','native-outer-r6-pcm-tmp-candidate/candidate',1),
 ('root-one-original-baseline40-grant-r4-bound-paths-r1.json','root-one-original-core40-independent-candidate-grant-r4.json',1),
 ('f9d81ff22672129b004b6d5089621348a7b286d94fe8a6116582ce9192d4bd48','18d09f8e9fecf4f05750ce5de94363130dd1a832f5f305171cce2c5a2b7fb1a5',2),
 ('e9b49660394da59f4b5aa7597662648f3fdce2d5f04a735fcefc2dda0104958e',PH,2),
 ('1cf2e600cd3dcb43c0ce0558b1c56c242c9133a4db530fbcb6015458e66f4918','32c3b9fb662725151a4c34411b7a7bc6c5b9d22758bd03fb306e134330a2d99a',1),
 ('8ba2cf7883fcff70fbbd0eff9b36b7dbc48b937f393836ee811ab15bf5b825e6','6c2a83d15e74099e5513566df122bed09d7407bbe2ae56440679149f38e8eeb7',1),
 ('8b91edc3f8aa1be6228ce6ab3d671ecbae2a9c1d9721a6a356124682114ece13','958d58fc5be2df19a8dfbfe2c79c7cd8f5f6682187c7e7dc1173843874f419c3',2),
 ('47cc433d59e82892d59d265f6412e130083ad0aa86ed8e5e68a0a6ad21fc9265','846ded0c9b5968eafd5f9bc618cd04c0acd5b479670e83c5080bc218f84d3197',2),
 ('f74df67cec57b62110ea8fd7bf2ba94afa6ae9f0225aebfe464bd9227e9843f9','2cafac57842506ee015aa6dce49577e3e647407da2f780ef7456a9ba9fc38481',1),
 ('f1c535cd0b30f12da681d9abf91fe16431a287a6','f1228586a6a2bd454dff98d2d792249e3a628900',1),
 ("proof['fresh19PayloadInputs']","proof['fresh20PayloadInputs']",1),
 ("len(proof['fresh20PayloadInputs'])==19","len(proof['fresh20PayloadInputs'])==20",1),
 ("intent['candidateAuthorized'] is False","intent['candidateAuthorized'] is True",1)]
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
for n in ['actual-native-public-full-readback-r4.json','sentinel-one-use-invoker-r4.template.py','one-use-invoker-original-inverse-r4.json','bind-one-use-candidate-invoker-r4-author-r1.py']:assert not os.path.lexists(D/n)
inv={'schema':'pinkha.core40-candidate-r4-original-one-use-invoker-inverse/1','original':meta(OLD/'sentinel-one-use-invoker-r4.template.py',old.encode()),'derivative':meta(D/'sentinel-one-use-invoker-r4.template.py',s.encode()),'operations':steps,'wholeForwardReverseExact':True,'oneOriginalExactHelperUnchanged':True,'actualAuthority':'32c3b9fb662725151a4c34411b7a7bc6c5b9d22758bd03fb306e134330a2d99a','publicReadbackSHA256':PH,'executionStillAbsent':True,'sourceCaptureAndExclusiveDispatchMarkerLogicUnchanged':True,'automaticRetry':False,'candidateAuthorized':True}
outputs=[(D/'actual-native-public-full-readback-r4.json',pb),(D/'sentinel-one-use-invoker-r4.template.py',s.encode()),(D/'one-use-invoker-original-inverse-r4.json',(json.dumps(inv,sort_keys=True,indent=2)+'\n').encode()),(D/'bind-one-use-candidate-invoker-r4-author-r1.py',Path(__file__).read_bytes())]
written=[write(p,b) for p,b in outputs]
print(json.dumps({'written':written,'bodies':[{'path':str(p),'body':b.decode()} for p,b in outputs[:2]],'nativeInvoked':False}))
