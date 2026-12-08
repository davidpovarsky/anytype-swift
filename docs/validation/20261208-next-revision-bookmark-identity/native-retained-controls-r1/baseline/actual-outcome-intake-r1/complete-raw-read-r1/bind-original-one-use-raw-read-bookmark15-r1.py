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

B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a');P=B/'engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r1/baseline/actual-outcome-intake-r1/complete-raw-read-r1'
old=B/'anytypecore-four-fixture-cohort-preclaim/candidate-r5-actual-outcome-intake-r1/authorized-one-raw-read-invocation-r5.template.py'
assert sha(read(old))=='7a422baf4df8fe6eb34e7dc0d1a0a7f6a0db7588a1cbcba52ab3cb3dded8f357'
grant=P/'root-one-original-complete-raw-read-grant-r1.json';gb=read(grant);assert sha(gb)=='33d4ad545e985b79c336d5068f5f37cf9e281fad356a0116eec88527dfbb9073'
g=json.loads(gb);assert g['agent']=='agent-e5f3e53795564c35a8d9e0db3f7368b4' and g['nativeInvocationsAuthorized']==0 and not g['candidateAuthorized']
for k in ('review','source','launcher'):
 x=g[k];b=read(x['path']);assert len(b)==x['bytes'] and sha(b)==x['sha256']
for n in ['authorized-one-raw-read-invocation-bookmark15-r1.template.py','authorized-one-raw-read-invocation-r1.py','root-one-read-invocation-intent-r1.json','actual-failure-mac1-r2.stdout','actual-failure-mac1-r2.stderr','actual-failure-mac1-r2.json','actual-failure-audit-transport-r2.json','bind-original-one-use-raw-read-bookmark15-r1.py','whole-one-use-invoker-literal-inverse-r1.json','one-use-publication-inputs-r1.json']:assert not os.path.lexists(P/n),n
plans={};chains=[]
t=deriv(old,P/'authorized-one-raw-read-invocation-bookmark15-r1.template.py',[
(str(old.parent),str(P),1),
('5459baf61e4b1544cf08f46c23656586fde92f6a58bb7b219df11a23adf0d0d2','634169173d4c9f9c888f1aabee9133123a37c8d91326f5e0ecb076651fe2e471',1),
('8dccfe10817bbe372fe588622d33218b69679da85407e05559e14144c3cde2ee','8f76878b9059b747703377f5c3aa5324eea8d05d6b8818c3e98faf936bec7d9d',1),
('8dcfeac5e9dbf35ac4b0f34c6ee4d9fca474f582cfa99ea49e26398769cbd0ee','29abf5e40114dfab783db696242a31349a9c42e4b296a61c4e79353d5ef2ae07',1),
('root-one-original-full-candidate-raw-read-grant-r5.json','root-one-original-complete-raw-read-grant-r1.json',1),
('ad2a88860e87a44dc5eb8f7ab1b90e06d0c9d90f8fd806d9e532cef0b6b11211','33d4ad545e985b79c336d5068f5f37cf9e281fad356a0116eec88527dfbb9073',3),
('job_f1c47ee3e366','job_02b99b6412d8',1)])
ast.parse(t);assert funcs(t)==funcs(read(old).decode())
inv=write(P/'authorized-one-raw-read-invocation-bookmark15-r1.template.py',t.encode())
author=write(P/'bind-original-one-use-raw-read-bookmark15-r1.py',Path(__file__).read_bytes())
proof={'schema':'pinkha.bookmark15.original-one-use-raw-invoker-literal-inverse/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'original':row(old),'invoker':inv,'chains':chains,'wholeForwardReverseExact':True,'originalCreateOnlyOneUseMechanismUnchanged':True,'rootGrant':row(grant),'readerUnchanged':g['source'],'launcherUnchanged':g['launcher'],'actualMacInvocationsYet':0,'nativeInvocationsAuthorized':0,'automaticRetry':False,'author':author}
ir=write(P/'whole-one-use-invoker-literal-inverse-r1.json',(json.dumps(proof,sort_keys=True,indent=2)+'\n').encode())
rows=[row(grant),row(g['review']['path']),inv,ir,author]
prefix='docs/validation/20261208-next-revision-bookmark-identity/native-retained-controls-r1/baseline/actual-outcome-intake-r1/complete-raw-read-r1/'
packet={'base':'1e10927ade66c6b2f1fea27c722825335f6a22d2','entries':[dict(x,localPath=x['path'],path=prefix+Path(x['path']).name,content=read(x['path']).decode()) for x in rows]}
pr=write(P/'one-use-publication-inputs-r1.json',(json.dumps(packet,sort_keys=True)+'\n').encode())
print(json.dumps({'invoker':inv,'inverse':ir,'author':author,'publicationPacket':pr,'fullBodyBytes':sum(x['bytes'] for x in rows)}))
