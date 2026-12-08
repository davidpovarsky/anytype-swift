from pathlib import Path
import os,stat,ast,hashlib,json,datetime,time
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a');A=B/'anytypecore-four-fixture-cohort-preclaim'
S=A/'baseline-r3-gcp-history-sealer-source-r1.py';E=A/'baseline-r3-gcp-history-source-preparation-r1';D=A/'baseline-r3-complete-gcp-failure-custody-r1'
oldpath=A/'baseline-r1-gcp-history-sealer-source-r1.py'
START=time.monotonic()
def stable(s):return(s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024**2),b''):assert time.monotonic()-START<30;h.update(b)
 return h.hexdigest()
roots={'gcp-native-attempt':B/'anytypecore-cohort40-native-execution/core40-baseline-r3-20261208','gcp-native-controls':A/'native-outer-r4-current-pdf-identity/baseline','gcp-raw-diagnostic':A/'baseline-r3-actual-failure-observation-r1','gcp-independent-custody':A/'baseline-r3-independent-custody-r1'}
for p in (S,E,D):assert not os.path.lexists(p)
nodes={};identities=set();allocated=0;logical=0
for prefix,root in roots.items():
 assert root.is_dir() and not root.is_symlink() and root.resolve()==root
 for p in [root,*sorted(root.rglob('*'))]:
  a=p.lstat();assert a.st_uid==0
  name=prefix if p==root else prefix+'/'+p.relative_to(root).as_posix()
  r={'path':str(p),'mode':stat.S_IMODE(a.st_mode),'uid':a.st_uid,'gid':a.st_gid,'dev':a.st_dev,'ino':a.st_ino,'size':a.st_size,'mtime_ns':a.st_mtime_ns,'ctime_ns':a.st_ctime_ns,'blocks512':a.st_blocks}
  key=(a.st_dev,a.st_ino)
  if key not in identities:allocated+=a.st_blocks*512;identities.add(key)
  if stat.S_ISREG(a.st_mode):
   assert a.st_size<=16*1024**2;logical+=a.st_size;assert logical<=64*1024**2
   r.update(type='file',sha256=digest(p))
  elif stat.S_ISDIR(a.st_mode):r.update(type='directory',size=0)
  elif stat.S_ISLNK(a.st_mode):r.update(type='symlink',target=os.readlink(p))
  else:raise AssertionError(str(p))
  assert stable(p.lstat())==stable(a)
  nodes[name]=r;assert len(nodes)<=2048
recon=json.loads((roots['gcp-raw-diagnostic']/'complete-raw-reconstruction-r3.json').read_bytes())
rawrows=[]
for x in recon['files']:
 p=Path(x['gcpPath']);a=p.lstat();assert stat.S_ISREG(a.st_mode) and a.st_size==x['bytes'] and digest(p)==x['sha256']
 assert stable(a)==stable(p.lstat());rawrows.append({'path':str(p),'nativePath':x['path'],'bytes':x['bytes'],'sha256':x['sha256']})
assert len(rawrows)==115 and sum(x['bytes'] for x in rawrows)==11492047
old=oldpath.read_text();assert len(old.encode())==5633 and hashlib.sha256(old.encode()).hexdigest()=='ee91826e9bf6b6fc83495970943844c3af3306039bdcc0facd8d07d17ab70334'
oldline=next(x for x in old.splitlines() if x.startswith('V=json.loads('))
config={'D':str(D),'roots':{k:str(v) for k,v in roots.items()},'scripts':{}}
newline='V=json.loads('+repr(json.dumps(config,separators=(',',':')))+')'
assert old.count(oldline)==1;new=old.replace(oldline,newline)
assert new.replace(newline,oldline)==old
def funcs(t):
 lines=t.splitlines(keepends=True)
 return {n.name:''.join(lines[n.lineno-1:n.end_lineno]) for n in ast.parse(t).body if isinstance(n,ast.FunctionDef)}
assert funcs(old)==funcs(new)
for name,r in nodes.items():
 p=Path(r['path']);z=p.lstat()
 assert (z.st_dev,z.st_ino,stat.S_IMODE(z.st_mode),z.st_uid,z.st_gid,z.st_mtime_ns,z.st_ctime_ns)==(r['dev'],r['ino'],r['mode'],r['uid'],r['gid'],r['mtime_ns'],r['ctime_ns'])
 if r['type']=='file':assert z.st_size==r['size'] and digest(p)==r['sha256']
with S.open('x') as f:f.write(new)
E.mkdir(mode=0o700)
def row(p):
 b=p.read_bytes();return {'path':str(p),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
proof={'schema':'pinkha.core40.r3-held-gcp-exact-accounting-and-original-sealer-source/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'agent':'agent-e5f3e53795564c35a8d9e0db3f7368b4','run':'chat-3c33b21eeb3f4aae90058dc1f3074308','task':'1221258390677659','currentGit':'8535ce8fb08b18850bb7aa57b9383fd00510dba2','sourceOnlyAuthority':'Root current continuation: prepare exact original GCP sealer and already-held R3 accounting; no invocation.','roots':{k:str(v) for k,v in roots.items()},'originalSource':row(oldpath),'newSource':row(S),'wholeInverse':{'oldConfigLine':oldline,'newConfigLine':newline,'onlyOneConfigurationReplacement':True,'byteExactInverse':True},'unchangedFunctions':{k:hashlib.sha256(v.encode()).hexdigest() for k,v in funcs(new).items()},'nodes':nodes,'nodeCount':len(nodes),'files':sum(x['type']=='file' for x in nodes.values()),'logicalFileBytes':logical,'deduplicatedAllocatedBytes':allocated,'rootTotals':{prefix:{'nodes':sum(n==prefix or n.startswith(prefix+'/') for n in nodes),'files':sum((n==prefix or n.startswith(prefix+'/')) and r['type']=='file' for n,r in nodes.items()),'logicalFileBytes':sum(r['size'] for n,r in nodes.items() if (n==prefix or n.startswith(prefix+'/')) and r['type']=='file')} for prefix in roots},'largestFiles':sorted([{'path':r['path'],'bytes':r['size']} for r in nodes.values() if r['type']=='file'],key=lambda x:x['bytes'],reverse=True)[:10],'decodedOriginalRawFiles':rawrows,'decodedOriginalRawCount':115,'decodedOriginalRawBytes':11492047,'allFullBodiesRehashedTwice':True,'nativeNanosecondMetadataPreservedInExistingRawMap':True,'unchangedBounds':{'inputFileBytes':16*1024**2,'inputTotalBytes':64*1024**2,'nodes':2048,'archiveBytes':8*1024**2,'deadlineSeconds':90,'RSSBytes':256*1024**2},'projectedInvocationInputNodes':1,'projectedTotalNodes':len(nodes)+1,'archiveCompressedBytes':'UNKNOWN_UNTIL_SEPARATELY_AUTHORIZED_EXECUTION','archiveOutputExists':False,'sealerExecuted':False,'NativeActions':0,'MacActions':0,'archiveCopy':False,'retry':False,'boundWeakening':False,'resourceRelease':False,'R4SourceAltered':False,'notPrerequisiteForR4Native':True}
q=E/'complete-held-gcp-accounting-and-source-inverse-r1.json';q.write_text(json.dumps(proof,indent=2,sort_keys=True)+'\n')
summary={k:proof[k] for k in ('schema','atUTC','agent','run','task','currentGit','roots','originalSource','newSource','nodeCount','files','logicalFileBytes','deduplicatedAllocatedBytes','rootTotals','largestFiles','decodedOriginalRawCount','decodedOriginalRawBytes','allFullBodiesRehashedTwice','unchangedBounds','projectedTotalNodes','archiveCompressedBytes','archiveOutputExists','sealerExecuted','NativeActions','MacActions','archiveCopy','retry','boundWeakening','resourceRelease','R4SourceAltered','notPrerequisiteForR4Native')}
summary['inverseAndFullAccounting']=row(q);summary['unchangedFunctionCount']=len(funcs(new))
p=E/'SOURCE_PROPOSAL.json';p.write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n')
print(json.dumps({'source':row(S),'inverseAndAccounting':row(q),'proposal':row(p),'nodeCount':len(nodes),'files':proof['files'],'logicalFileBytes':logical,'allocatedBytes':allocated,'rootTotals':proof['rootTotals'],'maxInputFileBytes':proof['largestFiles'][0]['bytes'],'unchangedFunctions':len(funcs(new)),'archiveOutputAbsent':not D.exists(),'elapsed':time.monotonic()-START}))
