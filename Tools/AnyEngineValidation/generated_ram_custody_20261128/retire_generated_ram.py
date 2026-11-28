#!/usr/bin/env python3
"""Retire only two generated RAM cohorts after independently verifying durable custody."""
import os, stat, json, hashlib, base64, time, sys, resource, signal
from pathlib import Path
sys.dont_write_bytecode=True
START=time.monotonic(); DEADLINE=START+180
CUSTODY=Path('/mnt/development/projects/evidence/pinkha-w1-generated-ram-custody-20261128-attempt2')
MANIFEST=CUSTODY/'CUSTODY.json'
MANIFEST_BYTES=4038483
MANIFEST_SHA='175a9df7229080d73826061235ad72ae737f812c768ad16eed179f508d05dcd1'
OUT=Path('/mnt/development/projects/evidence/pinkha-w1-generated-ram-retirement-20261128-attempt1')
SPECS=[
 ('structural','/run/pinkha-w1-structural-component-20261128-attempt1',[28,3044325,16832,0,0],3294,877,217767455,229289984),
 ('queue-candidate','/run/pinkha-w1-files-queue-component-20261128-attempt1/cache-upper/candidate',[28,2997207,16832,0,0],2528,256,152332703,161349632),
]
removed_files=[]; removed_directories=[]; rows_all=[]; journal_fd=None; out_created=False
def need(v,m):
 if not v: raise RuntimeError(m)
def ident(s):
 return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]
def tick():
 need(time.monotonic()<DEADLINE,'wall limit')
 for p in ('/','/mnt/development'):
  s=os.statvfs(p); need(s.f_bavail*s.f_frsize>2*1024**3,'safe disk floor')
def physical(p):
 for a in reversed(p.parents):
  need(stat.S_ISDIR(a.lstat().st_mode),'physical ancestor')
def attrs(p):
 rows=[]
 for name in sorted(os.listxattr(p,follow_symlinks=False)):
  need(name in ('trusted.overlay.impure','trusted.overlay.origin','trusted.overlay.uuid'),'unexpected xattr namespace')
  b=os.getxattr(p,name,follow_symlinks=False);need(len(b)<=65536,'bounded xattr')
  rows.append({'name':name,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'base64':base64.b64encode(b).decode('ascii')})
 return rows
def read(p,expected,keep=False):
 before=p.lstat(); need(ident(before)==expected,'exact read identity')
 need(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_size<=512*1024**2,'regular bounded private file')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME)
 h=hashlib.sha256(); n=0; chunks=[]
 try:
  need(ident(os.fstat(fd))==expected,'descriptor identity')
  while True:
   b=os.read(fd,65536)
   if not b: break
   h.update(b);n+=len(b);need(n<=expected[6],'exact size bound')
   if keep:chunks.append(b)
  need(n==expected[6] and ident(os.fstat(fd))==expected,'whole stable read')
 finally:os.close(fd)
 need(ident(p.lstat())==expected,'path stable read')
 return h.hexdigest(),b''.join(chunks) if keep else None
def names(p,expected,full=True):
 s=p.lstat();need(stat.S_ISDIR(s.st_mode),'physical directory')
 need((ident(s)==expected) if full else (ident(s)[:5]==expected[:5]),'directory identity')
 fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME)
 try:
  need(ident(os.fstat(fd))==ident(s),'directory descriptor')
  with os.scandir(fd) as it: result=sorted(e.name for e in it)
  need(ident(os.fstat(fd))==ident(s)==ident(p.lstat()),'directory stable')
 finally:os.close(fd)
 return result
def write_all(fd,b):
 v=memoryview(b)
 while v:
  n=os.write(fd,v);need(n>0,'write progress');v=v[n:]
def event(row,flush=False):
 write_all(journal_fd,(json.dumps(row,sort_keys=True,separators=(',',':'))+'\n').encode())
 if flush:os.fsync(journal_fd)
def fresh_dir(p):
 os.mkdir(p,0o700);fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME)
 try:os.fchown(fd,0,0);os.fchmod(fd,0o700);os.fsync(fd)
 finally:os.close(fd)
def interrupted(signum,frame):
 raise RuntimeError('handled termination '+str(signum))
def attributed_effect(operation,path,inventory,record):
 # Block handled termination only across the successful syscall and effect attribution.
 prior=signal.pthread_sigmask(signal.SIG_BLOCK,{signal.SIGINT,signal.SIGTERM,signal.SIGHUP})
 try:
  operation(path)
  inventory.append(record)
 finally:
  signal.pthread_sigmask(signal.SIG_SETMASK,prior)
def partial_membership():
 attributed={(x['cohort'],x['relativePath']) for x in removed_files+removed_directories}
 counts={'absentAttributed':0,'absentUnattributed':0,'presentOriginalInode':0,'presentChangedInode':0,'observationErrors':0}
 for cohort,row in rows_all:
  p=Path(cohort['source'])/row['relativePath']
  try:
   s=p.lstat()
   counts['presentOriginalInode' if ident(s)[:2]==row['identity'][:2] else 'presentChangedInode']+=1
  except FileNotFoundError:
   counts['absentAttributed' if (cohort['name'],row['relativePath']) in attributed else 'absentUnattributed']+=1
  except OSError:
   counts['observationErrors']+=1
 return counts
def memory():
 with open('/proc/meminfo') as f:
  values={line.split(':',1)[0]:int(line.split()[1])*1024 for line in f}
 return {k:values[k] for k in ('MemAvailable','MemFree','Shmem','SwapFree')}
try:
 resource.setrlimit(resource.RLIMIT_AS,(256*1024**2,256*1024**2))
 resource.setrlimit(resource.RLIMIT_FSIZE,(16*1024**2,16*1024**2))
 need(os.geteuid()==0 and os.uname().nodename=='torah-social','authorized Oracle host')
 for sig in (signal.SIGINT,signal.SIGTERM,signal.SIGHUP): signal.signal(sig,interrupted)
 tick();physical(CUSTODY);physical(OUT)
 need(ident(CUSTODY.lstat())[:5]==[2064,964791,16832,0,0],'custody physical owner')
 try:OUT.lstat()
 except FileNotFoundError:pass
 else:raise RuntimeError('fresh retirement output')
 mi=ident(MANIFEST.lstat());need(mi[6]==MANIFEST_BYTES,'exact custody size')
 mh,raw=read(MANIFEST,mi,True);need(mh==MANIFEST_SHA,'whole original custody manifest')
 receipt=json.loads(raw)
 need(receipt['status']=='PASS_TWO_GENERATED_RAM_COHORTS_PRESERVED_NO_RETIREMENT' and receipt['schema']=='pinkha-generated-ram-byte-custody-v2','actual qualified custody')
 need(receipt['sourceMutations']==0 and receipt['originalFullMetadataAndHashesUnchanged'] is True,'unchanged originals')
 need(receipt['sourceXattrsPreservedVerbatimInManifest'] is True and receipt['destinationOverlayXattrsApplied'] is False,'explicit xattr custody')
 need(receipt['sourceXattrCounts']=={'trusted.overlay.impure':515,'trusted.overlay.origin':3855,'trusted.overlay.uuid':3} and receipt['sourceXattrBytes']==126750,'original overlay xattr closure')
 need(len(receipt['cohorts'])==2 and receipt['preservedFiles']==5822 and receipt['preservedLogicalBytes']==370100158 and receipt['originalAllocatedFileBytes']==390639616,'closed exact cohort')
 rows_all=[]
 for cohort,spec in zip(receipt['cohorts'],SPECS):
  name,source,owner,file_count,dir_count,logical,allocated=spec
  need([cohort[k] for k in ('name','source','owner','files','directories','logicalBytes','allocatedFileBytes')]==list(spec),'fixed allowed source cohort')
  need(cohort['destination']==str(CUSTODY/name),'fixed custody descendant')
  physical(Path(source));need(ident(Path(source).lstat())[:5]==owner,'original source owner')
  rows=cohort['entries'];need(len(rows)==file_count+dir_count+1,'closed row count')
  seen=set();files=dirs=bytes_seen=allocation_seen=0
  for i,row in enumerate(rows):
   rel=row['relativePath'];need(isinstance(rel,str) and '\x00' not in rel and not rel.startswith('/') and all(x not in ('.','..') for x in rel.split('/')),'safe relative path')
   need(rel not in seen,'unique relative path');seen.add(rel)
   src=Path(source)/rel;dst=CUSTODY/name/rel;si=row['identity'];di=row['destinationIdentity']
   need(si[:2]!=di[:2] and si[0]==owner[0] and di[0]==2064,'new inode lineage')
   need(attrs(src)==row['xattrs'] and attrs(dst)==[],'exact xattr custody')
   for a in row['xattrs']:
    b=base64.b64decode(a['base64'],validate=True);need(len(b)==a['bytes'] and hashlib.sha256(b).hexdigest()==a['sha256'],'recoverable xattr bytes')
   if row['kind']=='directory':
    dirs+=1;need(names(src,si)==row['names'] and names(dst,di)==row['names'],'complete directory membership')
   else:
    need(row['kind']=='file' and rel!='','regular file kind')
    files+=1;bytes_seen+=si[6];allocation_seen+=row['allocatedBytes']
    need(si[2:5]==di[2:5] and si[6:9]==di[6:9],'restorable metadata preserved')
    need(read(src,si)[0]==row['sha256']==read(dst,di)[0],'independent complete source and durable copy hashes')
   rows_all.append((cohort,row))
   if i%64==0:tick()
  need((files,dirs-1,bytes_seen,allocation_seen)==(file_count,dir_count,logical,allocated),'recomputed cohort totals')
  need('' in seen,'original root included')
 # No source mutation has happened before all 5822 source/copy hashes and all names/xattrs close.
 before_memory=memory()
 fresh_dir(OUT);out_created=True
 journal_fd=os.open(OUT/'journal.jsonl',os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 event({'event':'all_sources_and_custody_verified','custodySHA256':MANIFEST_SHA,'sourceFiles':5822,'sourceLogicalBytes':370100158,'sourceAllocatedBytes':390639616,'sourceRootOwners':[x[2] for x in SPECS]},True)
 for i,(cohort,row) in enumerate(x for x in rows_all if x[1]['kind']=='file'):
  if i%64==0:tick()
  src=Path(cohort['source'])/row['relativePath'];dst=Path(cohort['destination'])/row['relativePath']
  need(ident(Path(cohort['source']).lstat())[:5]==cohort['owner'],'original owner at each unlink')
  need(read(src,row['identity'])[0]==row['sha256'] and attrs(src)==row['xattrs'],'exact immediate owned source')
  need(ident(dst.lstat())==row['destinationIdentity'] and attrs(dst)==[],'durable copy remains exact identity')
  attributed_effect(os.unlink,src,removed_files,{'cohort':cohort['name'],'relativePath':row['relativePath'],'sha256':row['sha256'],'originalIdentity':row['identity'][:2]})
  try:src.lstat()
  except FileNotFoundError:pass
  else:raise RuntimeError('unlinked source must be absent')
  event({'event':'generated_file_retired','cohort':cohort['name'],'relativePath':row['relativePath'],'sha256':row['sha256']},i%64==0)
 for cohort in receipt['cohorts']:
  dirs=sorted((x for x in cohort['entries'] if x['kind']=='directory'),key=lambda x:(x['relativePath'].count('/'),x['relativePath']),reverse=True)
  for row in dirs:
   src=Path(cohort['source'])/row['relativePath']
   need(names(src,row['identity'],False)==[] and attrs(src)==row['xattrs'],'only exact emptied original directory')
   attributed_effect(os.rmdir,src,removed_directories,{'cohort':cohort['name'],'relativePath':row['relativePath'],'originalIdentity':row['identity'][:2]})
   event({'event':'generated_directory_retired','cohort':cohort['name'],'relativePath':row['relativePath']})
 for i,(cohort,row) in enumerate(rows_all):
  dst=Path(cohort['destination'])/row['relativePath']
  need(attrs(dst)==[],'new standalone custody has no overlay xattrs')
  if row['kind']=='file':need(read(dst,row['destinationIdentity'])[0]==row['sha256'],'final complete custody hash')
  else:need(names(dst,row['destinationIdentity'])==row['names'],'final custody directory names')
  if i%64==0:tick()
 for _,source,_,_,_,_,_ in SPECS:
  try:Path(source).lstat()
  except FileNotFoundError:pass
  else:raise RuntimeError('retired original root remains')
 need(read(MANIFEST,mi)[0]==MANIFEST_SHA,'original custody manifest retained unchanged')
 need(len(removed_files)==5822 and len(removed_directories)==1135,'exact retirement counts')
 event({'event':'all_custody_verified_after_retirement','files':len(removed_files),'directories':len(removed_directories)},True)
 os.close(journal_fd);journal_fd=None
 result={'schema':'pinkha-generated-ram-retirement-v1','status':'PASS_EXACT_GENERATED_RAM_RETIRED_AFTER_VERIFIED_CUSTODY','custodyPath':str(MANIFEST),'custodyBytes':MANIFEST_BYTES,'custodySHA256':MANIFEST_SHA,'custodyRootOwner':[2064,964791,16832,0,0],'standaloneByteCustodyNotOverlayRestore':True,'sourceRoots':[x[1] for x in SPECS],'retiredFiles':len(removed_files),'retiredDirectories':len(removed_directories),'retiredLogicalBytes':370100158,'retiredAllocatedFileBytes':390639616,'originalOverlayXattrsPreservedInCustodyManifest':True,'originalCohortBeforeAndAfterCopiesVerified':True,'allOriginalRootsAbsent':True,'allCustodyFilesAndMetadataUnchanged':True,'historicalRuntimeReceiptsModified':False,'accountDataTouched':False,'sharedT2CacheTouched':False,'compilerInvocations':0,'nativeInvocations':0,'processSignals':0,'children':0,'memoryBefore':before_memory,'memoryAfter':memory(),'retiredFileInventory':removed_files,'retiredDirectoryInventory':removed_directories,'elapsedSeconds':time.monotonic()-START,'endedAtUTC':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())}
 body=(json.dumps(result,sort_keys=True,separators=(',',':'))+'\n').encode();need(len(body)<8*1024**2,'bounded retirement evidence')
 rp=OUT/'result.json';fd=os.open(rp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 try:write_all(fd,body);os.fsync(fd)
 finally:os.close(fd)
 rh=hashlib.sha256(body).hexdigest();need(read(rp,ident(rp.lstat()))[0]==rh,'complete result readback')
 fd=os.open(OUT,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME)
 try:os.fsync(fd)
 finally:os.close(fd)
 print(json.dumps({'status':result['status'],'resultPath':str(rp),'resultBytes':len(body),'resultSHA256':rh,'custodySHA256':MANIFEST_SHA,'retiredFiles':len(removed_files),'retiredDirectories':len(removed_directories),'retiredAllocatedFileBytes':390639616,'memoryBefore':before_memory,'memoryAfter':result['memoryAfter'],'elapsedSeconds':result['elapsedSeconds'],'noNativeLaunchGrantInferred':True},sort_keys=True))
except BaseException as exc:
 partial=partial_membership()
 if journal_fd is not None:
  try:event({'event':'stopped','errorType':type(exc).__name__,'error':str(exc),'retiredFiles':len(removed_files),'retiredDirectories':len(removed_directories),'partialMembership':partial,'partialRetirementQualified':False},True)
  finally:os.close(journal_fd)
 print(json.dumps({'status':'FAIL_GENERATED_RAM_RETIREMENT','outputCreated':out_created,'retiredFiles':len(removed_files),'retiredDirectories':len(removed_directories),'errorType':type(exc).__name__,'error':str(exc),'custodyPath':str(MANIFEST),'partialMembership':partial,'partialRetirementQualified':False,'custodyFinalVerificationOnFailure':False,'custodyRetentionNotRequalifiedOnFailure':True},sort_keys=True))
 raise
