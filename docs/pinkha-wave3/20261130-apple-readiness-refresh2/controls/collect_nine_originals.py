import os,sys,stat,time,json,hashlib,base64,zlib,signal
from pathlib import Path
REFS=json.loads("[{\"role\":\"main\",\"bytes\":6471,\"path\":\"/Users/m1/builds/pinkha-apple-main-readonly-20261130-2/receipt.json\",\"sha256\":\"c764038dc1aa78fa285b60868952c24d0812b8f0a184c5d59d22612b898fd9a3\"},{\"role\":\"extensions\",\"bytes\":23621,\"path\":\"/Users/m1/builds/pinkha-apple-extensions-readonly-20261130-2/receipt.json\",\"sha256\":\"527c7ba6bfd7897c8ba85c7f8af61421276908933cc60c1c3ee5172a212730a8\"},{\"role\":\"identities\",\"bytes\":4021,\"path\":\"/Users/m1/builds/pinkha-apple-identities-readonly-20261130-2/receipt.json\",\"sha256\":\"d49a1c1b6f4aefb30bd52ee39e7d80bec29cb1effc79d7759cac65a974479013\"}]")
signal.alarm(25);start=time.time();rows=[];seen=set();total=0
def need(ok,msg):
 if not ok:raise RuntimeError(msg)
def meta(s):return {k:str(getattr(s,k)) if k.endswith('_ns') else getattr(s,k) for k in ('st_dev','st_ino','st_mode','st_nlink','st_uid','st_gid','st_size','st_mtime_ns','st_ctime_ns')}
def read(ref,role):
 global total
 path=Path(ref['path']);need(str(path) not in seen,'No duplicate source read');seen.add(str(path))
 s=path.lstat();old=meta(s);need(path.resolve()==path and stat.S_ISREG(s.st_mode) and s.st_uid==501 and s.st_gid==20 and s.st_nlink==1 and s.st_size==ref['bytes'] and s.st_size<=131072,'Exact original observation file')
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
 try:
  need(meta(os.fstat(fd))==old,'Descriptor before');b=b''
  while len(b)<=s.st_size:
   x=os.read(fd,min(65536,s.st_size+1-len(b)))
   if not x:break
   b+=x
  need(len(b)==ref['bytes'] and hashlib.sha256(b).hexdigest()==ref['sha256'] and meta(os.fstat(fd))==old and meta(path.lstat())==old,'Original whole hash/stat after')
 finally:os.close(fd)
 total+=len(b);need(total<=524288 and time.time()-start<25,'Original finite custody bounds')
 rows.append({'role':role,'path':str(path),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'before':old,'after':meta(path.lstat()),'content':b.decode()})
 return b
need(sys.platform=='darwin' and (os.geteuid(),os.getegid())==(501,20),'Original Mac identity')
s=os.statvfs('/System/Volumes/Data');before=s.f_bavail*s.f_frsize;need(before>=688*1024**2,'Source custody floor')
for r in REFS:
 b=read(r,r['role']+'-receipt');d=json.loads(b)
 need(d['firstFailure'] is None and d['secondaryErrors']==[] and d['allKnownGroupsClosed'] is True and len(d['commands'])==1,'Original terminal closure')
 c=d['commands'][0];read(c['mergedOutput'],r['role']+'-output');read(c['result']['processExitReceipt'],r['role']+'-process-exit')
s=os.statvfs('/System/Volumes/Data');after=s.f_bavail*s.f_frsize;need(after>=640*1024**2,'Source custody live floor')
raw=json.dumps({'schema':'pinkha-current-apple-observation-whole-original-custody-v1','startedAt':start,'finishedAt':time.time(),'freeBefore':before,'freeAfter':after,'files':rows,'children':0,'targetWrites':0,'AppleGETs':0,'traversal':False}).encode()
print(json.dumps({'encoding':'base64-zlib','bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'payload':base64.b64encode(zlib.compress(raw,9)).decode()}),flush=True);signal.alarm(0)
