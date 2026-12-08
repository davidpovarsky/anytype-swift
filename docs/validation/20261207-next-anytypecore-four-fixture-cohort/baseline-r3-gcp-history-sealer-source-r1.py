import json,os,stat,hashlib,tarfile,time,shutil,resource,datetime
from pathlib import Path
V=json.loads('{"D":"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/baseline-r3-complete-gcp-failure-custody-r1","roots":{"gcp-native-attempt":"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-cohort40-native-execution/core40-baseline-r3-20261208","gcp-native-controls":"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline","gcp-raw-diagnostic":"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/baseline-r3-actual-failure-observation-r1","gcp-independent-custody":"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/baseline-r3-independent-custody-r1"},"scripts":{}}')
D=Path(V['D']);assert not D.exists();D.mkdir();(D/'invocation-inputs').mkdir()
for name,content in V['scripts'].items():
 assert isinstance(content,str) and content
 with(D/'invocation-inputs'/name).open('x')as f:f.write(content)
roots={k:Path(v)for k,v in V['roots'].items()};roots['retained-invocation-code']=D/'invocation-inputs';START=time.monotonic();DEADLINE=START+90
assert shutil.disk_usage(D).free>4*1024**3+64*1024**2

def check():assert time.monotonic()<DEADLINE,'Finite GCP custody deadline'
def stable(s):return(s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def digest(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(1024**2),b''):check();h.update(b)
 return h.hexdigest()
def snapshot():
 rows={};count=0;total=0
 def visit(p,n):
  nonlocal count,total
  check();count+=1;assert count<=2048;s=p.lstat();row={'mode':stat.S_IMODE(s.st_mode),'uid':s.st_uid,'gid':s.st_gid,'size':s.st_size,'mtime_ns':s.st_mtime_ns,'ctime_ns':s.st_ctime_ns,'dev':s.st_dev,'ino':s.st_ino}
  assert s.st_uid==0
  if stat.S_ISDIR(s.st_mode):row['type']='directory';row['size']=0
  elif stat.S_ISREG(s.st_mode):
   assert s.st_size<=16*1024**2;row['type']='file';row['sha256']=digest(p);total+=s.st_size;assert total<=64*1024**2
  elif stat.S_ISLNK(s.st_mode):row['type']='symlink';row['target']=os.readlink(p)
  else:raise AssertionError('Unsupported owned evidence node')
  rows[n]=row
  if row['type']=='directory':
   for c in sorted(p.iterdir(),key=lambda q:q.name):visit(c,n+'/'+c.name)
  assert stable(p.lstat())==stable(s)
 for prefix,p in roots.items():visit(p,prefix)
 return rows
rows=snapshot();manifest={'schema':'pinkha.core40-complete-gcp-failure-custody/1','roots':{k:str(v)for k,v in roots.items()},'rows':rows,'members':len(rows),'fileBytes':sum(x['size']for x in rows.values()if x['type']=='file'),'nativeOrMacInvocation':False,'MacCustodyComplete':False,'manualHoldReleased':False}
b=(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode();mp=D/'complete-manifest.json'
with mp.open('xb')as f:f.write(b)
archive=D/'complete-gcp-failure.tar.gz'
with tarfile.open(archive,'x:gz',format=tarfile.PAX_FORMAT,compresslevel=3)as tf:
 for name,row in sorted(rows.items()):
  check();prefix,*rest=name.split('/');p=roots[prefix].joinpath(*rest);ti=tarfile.TarInfo(name);ti.mode=row['mode'];ti.uid=row['uid'];ti.gid=row['gid'];ti.mtime=row['mtime_ns']//1000000000;ti.pax_headers={'mtime':str(row['mtime_ns']//1000000000)+'.'+str(row['mtime_ns']%1000000000).zfill(9)}
  if row['type']=='directory':ti.type=tarfile.DIRTYPE;tf.addfile(ti)
  elif row['type']=='symlink':ti.type=tarfile.SYMTYPE;ti.linkname=row['target'];tf.addfile(ti)
  else:
   ti.type=tarfile.REGTYPE;ti.size=row['size']
   with p.open('rb')as f:tf.addfile(ti,f)
  assert archive.stat().st_size<=8*1024**2
seen=set();total=0
with tarfile.open(archive,'r|gz')as tf:
 for m in tf:
  check();assert m.name in rows and m.name not in seen;seen.add(m.name);row=rows[m.name]
  assert (m.mode,m.uid,m.gid)==(row['mode'],row['uid'],row['gid'])
  assert m.pax_headers['mtime']==str(row['mtime_ns']//1000000000)+'.'+str(row['mtime_ns']%1000000000).zfill(9)
  if row['type']=='directory':assert m.isdir()
  elif row['type']=='symlink':assert m.issym()and m.linkname==row['target']
  else:
   assert m.isfile()and m.size==row['size'];h=hashlib.sha256();count=0
   with tf.extractfile(m)as f:
    for data in iter(lambda:f.read(1024**2),b''):check();h.update(data);count+=len(data)
   assert count==row['size']and h.hexdigest()==row['sha256'];total+=count
assert seen==set(rows)and snapshot()==rows
receipt={'schema':'pinkha.core40-gcp-failure-custody-readback/1','status':'FULL_GCP_HISTORY_SEALED_NO_MAC_CUSTODY_CLAIM','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'archive':{'path':str(archive),'bytes':archive.stat().st_size,'sha256':digest(archive),'gitBlob':hashlib.sha1(('blob '+str(archive.stat().st_size)+'\0').encode()+archive.read_bytes()).hexdigest()},'manifest':{'path':str(mp),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()},'members':len(seen),'files':sum(x['type']=='file'for x in rows.values()),'fileBytes':total,'everyMemberReadBack':True,'allOriginalRowsExactAfter':True,'nativeInvocationCount':0,'MacInvocationCount':0,'manualHoldReleased':False,'elapsed':time.monotonic()-START,'kernelSelfMaxRSSBytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024}
assert receipt['kernelSelfMaxRSSBytes']<=256*1024**2
rb=(json.dumps(receipt,sort_keys=True,indent=2)+'\n').encode();rp=D/'seal-readback.json'
with rp.open('xb')as f:f.write(rb)
print(json.dumps({'receipt':receipt,'receiptFile':{'path':str(rp),'bytes':len(rb),'sha256':hashlib.sha256(rb).hexdigest()}}))