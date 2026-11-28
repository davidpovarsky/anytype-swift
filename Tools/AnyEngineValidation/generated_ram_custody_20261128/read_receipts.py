import os,stat,json,hashlib,time
from pathlib import Path
def ident(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]
if os.geteuid()!=0 or os.uname().nodename!='torah-social':raise RuntimeError('host')
pins=[('/mnt/development/projects/evidence/pinkha-w1-generated-ram-custody-20261128-attempt2/CUSTODY.json',4038483,'175a9df7229080d73826061235ad72ae737f812c768ad16eed179f508d05dcd1'),('/mnt/development/projects/evidence/pinkha-w1-generated-ram-retirement-20261128-attempt1/result.json',1463248,'8c6d04df0d32e76b867dc6d7272352079cd4f285d0904cebdc7d0b7c0fe2eaa9')]
rows=[]
for path,size,sha in pins:
 p=Path(path);s=p.lstat()
 for a in p.parents:
  if not stat.S_ISDIR(a.lstat().st_mode):raise RuntimeError('physical ancestor')
 if not stat.S_ISREG(s.st_mode) or s.st_size!=size or s.st_nlink!=1:raise RuntimeError('shape')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME);parts=[];n=0;h=hashlib.sha256()
 try:
  if ident(os.fstat(fd))!=ident(s):raise RuntimeError('race')
  while True:
   b=os.read(fd,65536)
   if not b:break
   n+=len(b);h.update(b);parts.append(b)
   if n>size:raise RuntimeError('bound')
  if n!=size or h.hexdigest()!=sha or ident(os.fstat(fd))!=ident(s):raise RuntimeError('whole source')
 finally:os.close(fd)
 if ident(p.lstat())!=ident(s):raise RuntimeError('mutation')
 obj=json.loads(b''.join(parts));row={'path':path,'bytes':size,'sha256':sha,'identity':ident(s),'directoryIdentity':ident(p.parent.lstat()),'status':obj['status']}
 if 'cohorts' in obj:row['cohorts']=[{'source':x['source'],'destination':x['destination'],'owner':x['owner'],'destinationRootIdentity':next(r['destinationIdentity'] for r in x['entries'] if r['relativePath']==''),'files':x['files'],'directories':x['directories']} for x in obj['cohorts']]
 else:row['qualifiedSummary']={k:v for k,v in obj.items() if k not in ('retiredFileInventory','retiredDirectoryInventory')}
 rows.append(row)
absent=[]
for path in ['/run/pinkha-w1-structural-component-20261128-attempt1','/run/pinkha-w1-files-queue-component-20261128-attempt1/cache-upper/candidate']:
 try:Path(path).lstat()
 except FileNotFoundError:absent.append(path)
 else:raise RuntimeError('retired root exists')
print(json.dumps({'status':'PASS_EXACT_DURABLE_CUSTODY_AND_RETIREMENT_RECEIPT_READBACK','receipts':rows,'retiredRAMRootsAbsent':absent,'mutations':0,'atUTC':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())},sort_keys=True))
