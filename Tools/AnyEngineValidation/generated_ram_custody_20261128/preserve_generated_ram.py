#!/usr/bin/env python3
"""Preserve two exact, terminal generated-RAM cohorts. Never removes a source."""
import os, stat, json, hashlib, time, resource, sys, base64
from pathlib import Path
sys.dont_write_bytecode = True
START = time.monotonic()
DEADLINE = START + 180
OUT = Path('/mnt/development/projects/evidence/pinkha-w1-generated-ram-custody-20261128-attempt2')
SPECS = [
 {'name':'structural','source':'/run/pinkha-w1-structural-component-20261128-attempt1','owner':[28,3044325,16832,0,0],'files':3294,'directories':877,'logicalBytes':217767455,'allocatedFileBytes':229289984},
 {'name':'queue-candidate','source':'/run/pinkha-w1-files-queue-component-20261128-attempt1/cache-upper/candidate','owner':[28,2997207,16832,0,0],'files':2528,'directories':256,'logicalBytes':152332703,'allocatedFileBytes':161349632},
]
CAP = 512 * 1024 * 1024
result = {'schema':'pinkha-generated-ram-byte-custody-v2','status':'FAIL','sourceMutations':0,'sourceFilesRemoved':0,'nativeInvocations':0,'compilerInvocations':0,'childInvocations':0,'destination':str(OUT),'errors':[]}
created = False
def need(v,m):
 if not v: raise RuntimeError(m)
def ident(s):
 return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]
def disk(path):
 v=os.statvfs(path); return v.f_bavail*v.f_frsize
def tick():
 need(time.monotonic()<DEADLINE,'wall deadline')
 need(disk('/')>2*1024**3 and disk('/mnt/development')>2*1024**3,'unchanged safe disk floors')
def ancestors(p):
 for a in reversed(p.parents):
  need(stat.S_ISDIR(a.lstat().st_mode),'nonphysical ancestor '+str(a))
def fresh_dir(p):
 os.mkdir(p,0o700)
 fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME)
 try:
  os.fchown(fd,0,0); os.fchmod(fd,0o700); os.fsync(fd)
  need(ident(os.fstat(fd))[:5]==ident(p.lstat())[:5],'new directory identity')
 finally: os.close(fd)
def xattrs(p):
 values=[]
 for name in sorted(os.listxattr(p,follow_symlinks=False)):
  need(name in ('trusted.overlay.impure','trusted.overlay.origin','trusted.overlay.uuid'),'unreviewed source xattr '+name)
  raw=os.getxattr(p,name,follow_symlinks=False)
  need(len(raw)<=65536,'bounded xattr bytes')
  values.append({'name':name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'base64':base64.b64encode(raw).decode('ascii')})
 return values
def scan(root,expected_owner):
 ancestors(root)
 rs=root.lstat(); need(ident(rs)[:5]==expected_owner,'exact source owner')
 rows=[]; stack=[(root,'')]
 while stack:
  p,rel=stack.pop(); before=p.lstat()
  fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME)
  try:
   need(ident(os.fstat(fd))==ident(before),'directory open race')
   attrs=xattrs(p)
   with os.scandir(fd) as it: names=sorted(e.name for e in it)
   rows.append({'relativePath':rel,'kind':'directory','identity':ident(before),'names':names,'xattrs':attrs})
   for name in names:
    need(name not in ('.','..') and '/' not in name,'safe leaf')
    q=p/name; qr=(rel+'/' if rel else '')+name; s=q.lstat()
    need(s.st_dev==rs.st_dev,'source mount boundary')
    if stat.S_ISDIR(s.st_mode): stack.append((q,qr))
    else:
     need(stat.S_ISREG(s.st_mode) and s.st_nlink==1,'only private regular generated files')
     attrs_file=xattrs(q)
     rows.append({'relativePath':qr,'kind':'file','identity':ident(s),'allocatedBytes':s.st_blocks*512,'xattrs':attrs_file})
    need(len(rows)+len(stack)<12000,'bounded generated entries')
   need(ident(os.fstat(fd))==ident(before)==ident(p.lstat()),'source directory changed')
  finally: os.close(fd)
  if len(rows)%128==0: tick()
 return sorted(rows,key=lambda x:x['relativePath'])
def file_hash(p,expected):
 before=p.lstat(); need(ident(before)==expected,'exact file before read')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME)
 h=hashlib.sha256(); n=0
 try:
  need(ident(os.fstat(fd))==expected,'file open race')
  while True:
   b=os.read(fd,65536)
   if not b: break
   h.update(b); n+=len(b); need(n<=expected[6],'bounded exact file read')
  need(n==expected[6] and ident(os.fstat(fd))==expected,'exact whole file metadata')
 finally: os.close(fd)
 need(ident(p.lstat())==expected,'file path unchanged')
 return h.hexdigest()
def copy_file(src,dst,original):
 sf=os.open(src,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME)
 df=None; h=hashlib.sha256(); n=0
 try:
  need(ident(os.fstat(sf))==original,'source identity before copy')
  df=os.open(dst,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
  while True:
   b=os.read(sf,65536)
   if not b: break
   h.update(b); n+=len(b); need(n<=original[6],'source copy bound')
   view=memoryview(b)
   while view:
    k=os.write(df,view); need(k>0,'copy progress'); view=view[k:]
  need(n==original[6] and ident(os.fstat(sf))==original==ident(src.lstat()),'source exact complete copy')
  os.fchown(df,original[3],original[4]); os.fchmod(df,stat.S_IMODE(original[2]))
  os.utime(df,ns=(original[7],original[8])); os.fsync(df)
 finally:
  if df is not None: os.close(df)
  os.close(sf)
 target=ident(dst.lstat())
 need(target[2:5]==original[2:5] and target[5]==1 and target[6:9]==original[6:9],'preserved bytes and restorable metadata')
 need(file_hash(dst,target)==h.hexdigest(),'independent destination whole hash')
 return h.hexdigest(),target
try:
 resource.setrlimit(resource.RLIMIT_AS,(256*1024**2,256*1024**2))
 resource.setrlimit(resource.RLIMIT_FSIZE,(CAP,CAP))
 need(os.geteuid()==0 and os.uname().nodename=='torah-social','authorized Oracle host')
 tick(); ancestors(OUT)
 try: OUT.lstat()
 except FileNotFoundError: pass
 else: raise RuntimeError('fresh destination required')
 inventories=[]
 for spec in SPECS:
  rows=scan(Path(spec['source']),spec['owner'])
  files=[x for x in rows if x['kind']=='file']
  need(len(files)==spec['files'] and len(rows)-len(files)-1==spec['directories'],'exact source cohort count')
  need(sum(x['identity'][6] for x in files)==spec['logicalBytes'],'exact logical cohort bytes')
  need(sum(x['allocatedBytes'] for x in files)==spec['allocatedFileBytes'],'exact source allocation')
  inventories.append((spec,rows))
 attr_counts={}; attr_bytes=0; attr_objects=0
 for _,rows in inventories:
  for row in rows:
   if row['xattrs']: attr_objects+=1
   for attr in row['xattrs']:
    attr_counts[attr['name']]=attr_counts.get(attr['name'],0)+1
    attr_bytes+=attr['bytes']
 need(attr_counts=={'trusted.overlay.impure':515,'trusted.overlay.origin':3855,'trusted.overlay.uuid':3} and attr_bytes==126750 and attr_objects==3858,'closed actual source xattr cohort')
 need(sum(s['allocatedFileBytes'] for s in SPECS)+12*1024**2<CAP,'destination capacity')
 fresh_dir(OUT); created=True
 result['destinationRootIdentity']=ident(OUT.lstat())[:5]
 result['startedAtUTC']=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())
 cohorts=[]; allocated=0
 for spec,rows in inventories:
  srcroot=Path(spec['source']); dstroot=OUT/spec['name']; fresh_dir(dstroot)
  dirs=sorted([x for x in rows if x['kind']=='directory'],key=lambda x:(x['relativePath'].count('/'),x['relativePath']))
  for row in dirs:
   if row['relativePath']: fresh_dir(dstroot/row['relativePath'])
  for i,row in enumerate(x for x in rows if x['kind']=='file'):
   if i%64==0: tick()
   src=srcroot/row['relativePath']; dst=dstroot/row['relativePath']
   h,di=copy_file(src,dst,row['identity'])
   row['sha256']=h; row['destinationIdentity']=di
   allocated+=dst.lstat().st_blocks*512
   need(allocated+8*1024**2<CAP,'strict destination allocation cap')
  for row in sorted(dirs,key=lambda x:(x['relativePath'].count('/'),x['relativePath']),reverse=True):
   dst=dstroot/row['relativePath']; si=row['identity']
   fd=os.open(dst,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME)
   try:
    os.fchown(fd,si[3],si[4]); os.fchmod(fd,stat.S_IMODE(si[2])); os.utime(fd,ns=(si[7],si[8])); os.fsync(fd)
   finally: os.close(fd)
   row['destinationIdentity']=ident(dst.lstat())
  after=scan(srcroot,spec['owner'])
  stripped=[{k:v for k,v in row.items() if k not in ('sha256','destinationIdentity')} for row in rows]
  need(after==stripped,'entire original source tree and full metadata unchanged')
  for i,row in enumerate(x for x in rows if x['kind']=='file'):
   if i%64==0: tick()
   need(file_hash(srcroot/row['relativePath'],row['identity'])==row['sha256'],'final original source whole hash')
   need(file_hash(dstroot/row['relativePath'],row['destinationIdentity'])==row['sha256'],'final complete preserved copy whole hash')
  destscan=scan(dstroot,ident(dstroot.lstat())[:5])
  need([ (x['relativePath'],x['kind']) for x in destscan]==[(x['relativePath'],x['kind']) for x in rows],'complete destination names')
  for row,actual in zip(rows,destscan):
   need(row['destinationIdentity']==actual['identity'] and actual['xattrs']==[],'destination final metadata unchanged and no applied overlay state')
  cohorts.append(dict(spec,destination=str(dstroot),entries=rows))
 result.update({'status':'PASS_TWO_GENERATED_RAM_COHORTS_PRESERVED_NO_RETIREMENT','cohorts':cohorts,'preservedFiles':sum(s['files'] for s in SPECS),'preservedDirectoriesIncludingRoots':sum(s['directories']+1 for s in SPECS),'preservedLogicalBytes':sum(s['logicalBytes'] for s in SPECS),'originalAllocatedFileBytes':sum(s['allocatedFileBytes'] for s in SPECS),'newAllocatedFileBytes':allocated,'maximumNewAllocationBytes':CAP,'originalFullMetadataAndHashesUnchanged':True,'restorableModeOwnerAtimeMtimePreserved':True,'newDeviceInodeCtimeExplicitlyDistinct':True,'sourceXattrsPreservedVerbatimInManifest':True,'sourceXattrCounts':attr_counts,'sourceXattrBytes':attr_bytes,'sourceXattrObjects':attr_objects,'destinationOverlayXattrsApplied':False,'destinationIsStandaloneByteCustodyNotOverlayRestore':True,'elapsedSeconds':time.monotonic()-START,'endedAtUTC':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())})
 payload=(json.dumps(result,sort_keys=True,separators=(',',':'))+'\n').encode()
 need(len(payload)<8*1024**2,'bounded complete manifest')
 rp=OUT/'CUSTODY.json'; fd=os.open(rp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 try:
  v=memoryview(payload)
  while v: n=os.write(fd,v); need(n>0,'manifest progress'); v=v[n:]
  os.fsync(fd)
 finally: os.close(fd)
 ri=ident(rp.lstat()); rh=hashlib.sha256(payload).hexdigest()
 need(file_hash(rp,ri)==rh,'whole custody manifest readback')
 fd=os.open(OUT,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME)
 try: os.fsync(fd)
 finally: os.close(fd)
 print(json.dumps({'status':result['status'],'custodyPath':str(rp),'custodyBytes':len(payload),'custodySHA256':rh,'destinationRootIdentity':result['destinationRootIdentity'],'preservedFiles':result['preservedFiles'],'preservedLogicalBytes':result['preservedLogicalBytes'],'originalAllocatedFileBytes':result['originalAllocatedFileBytes'],'originalSourcesUnchanged':True,'sourceMutations':0,'elapsedSeconds':result['elapsedSeconds']},sort_keys=True))
except BaseException as exc:
 result['errors'].append({'type':type(exc).__name__,'message':str(exc)})
 print(json.dumps({'status':'FAIL_GENERATED_RAM_CUSTODY_NO_SOURCE_RETIREMENT','destination':str(OUT),'destinationCreated':created,'sourceMutations':0,'sourceFilesRemoved':0,'error':result['errors'][-1],'elapsedSeconds':time.monotonic()-START},sort_keys=True))
 raise
