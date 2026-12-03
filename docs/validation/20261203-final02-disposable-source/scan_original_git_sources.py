import subprocess,json,pathlib,os,time,hashlib,datetime
root='/Users/m1/builds/pinkha-final02-20261203/source';commit='c2ab7fbb5b3e932f7a50cad0baf203903d54f428'
env=dict(os.environ);env['GIT_NO_LAZY_FETCH']='1';env['GIT_OPTIONAL_LOCKS']='0'
started=datetime.datetime.now(datetime.timezone.utc).isoformat()
def git(args,timeout=10,input=None):
 r=subprocess.run(['git','-C',root,*args],capture_output=True,env=env,timeout=timeout,input=input)
 if r.returncode: raise RuntimeError(r.stderr.decode('utf-8','replace')[-1000:])
 return r.stdout
def state():
 out={'head':git(['rev-parse','HEAD']).decode().strip()}
 try: out['dirty']=git(['diff','--name-only',commit,'--','Anytype','Modules'],timeout=6).decode().splitlines()
 except subprocess.TimeoutExpired: out['dirtyRead']='TIMED_OUT'
 return out
before=state();print(json.dumps({'phase':'before','state':before}),flush=True)
tree=git(['rev-parse',commit+'^{tree}']).decode().strip()
entries=[]
for raw in git(['ls-tree','-r','-l','-z',commit,'--','Anytype','Modules']).split(b'\0'):
 if not raw: continue
 header,p=raw.split(b'\t',1);fields=header.decode().split();path=p.decode();suffix=pathlib.PurePosixPath(path).suffix
 source=path.startswith('Anytype/Sources/') or (path.startswith('Modules/') and '/Sources/' in path)
 localization=suffix in ('.strings','.stringsdict','.xcstrings') and path.startswith('Anytype/')
 if fields[1]=='blob' and suffix in ('.swift','.m','.mm','.h','.strings','.stringsdict','.xcstrings') and (source or localization): entries.append((path,fields[2],int(fields[3])))
print(json.dumps({'phase':'inventory','files':len(entries),'bytes':sum(x[2] for x in entries)}),flush=True)
t=time.monotonic()
raw=git(['cat-file','--batch'],timeout=20,input=('\n'.join(x[1] for x in entries)+'\n').encode())
print(json.dumps({'phase':'originalGitObjects','seconds':time.monotonic()-t,'bytes':len(raw)}),flush=True)
offset=0;manifest=[];matches=[];errors=[];encodings={}
for path,sha,size in entries:
 end=raw.index(b'\n',offset);header=raw[offset:end].decode().split();offset=end+1
 if header!=[sha,'blob',str(size)]: raise RuntimeError('unexpected original Git object '+path)
 b=raw[offset:offset+size];offset+=size+1
 actual=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
 if actual!=sha: errors.append({'path':path,'error':'blob content mismatch'})
 encoding='utf-16' if b.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig'
 try:
  decoded=b.decode(encoding)
  if '\0' in decoded: errors.append({'path':path,'error':'unexpected NUL after decoding'})
  encodings[encoding]=encodings.get(encoding,0)+1
  for line_no,line in enumerate(decoded.splitlines(),1):
   if 'disposable' in line.casefold(): matches.append({'path':path,'line':line_no,'text':line})
 except UnicodeError as err: errors.append({'path':path,'error':str(err)})
 manifest.append({'path':path,'gitBlob':sha,'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)})
if offset!=len(raw): errors.append({'error':'unconsumed Git object bytes'})
after=state();selected={x[0] for x in entries}
for s in (before,after):
 if 'dirty' in s:
  s['dirtySelectedProductionPaths']=[p for p in s['dirty'] if p in selected]
manifest_bytes=json.dumps(manifest,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
print(json.dumps({'startedAt':started,'finishedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'root':root,'immutableCommit':commit,'tree':tree,'before':before,'after':after,'selectedFiles':len(entries),'readFiles':len(manifest),'bytesRead':sum(x['bytes'] for x in manifest),'encodings':encodings,'scope':'All tracked Anytype/Sources and Modules/**/Sources code (Swift,C,ObjC,headers) and localization strings, plus app localization; includes separate diagnostic/probe sources and classifies them without deleting acceptance guards','scanner':'Original local Git blob batch; strict UTF-8/BOM-UTF16 casefold line scan; no lazy fetch','matches':matches,'errors':errors,'manifestSHA256':hashlib.sha256(manifest_bytes).hexdigest(),'headStable':before.get('head')==after.get('head')==commit,'selectedWorkingTreeCleanBeforeAndAfter':all('dirtySelectedProductionPaths' in s and not s['dirtySelectedProductionPaths'] for s in (before,after)),'runtimeAcceptance':'NOT_RUN'},ensure_ascii=False),flush=True)
