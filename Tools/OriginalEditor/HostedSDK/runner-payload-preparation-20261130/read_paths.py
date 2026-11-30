import os,pathlib,json,hashlib,subprocess,datetime,stat
P=pathlib.Path
archive=P('/Users/m1/actions-runner-anytype/actions-runner-osx-arm64-2.338.2.tar.gz')
reserved=P('/Users/m1/builds/otzaria-system-integration-runner-77df16aa-20261130')
proposed=P('/Users/m1/builds/otzaria-original-sdk-runner-20261130')
evidence=P('/Users/m1/builds/otzaria-system-integration-20261130/verification/sdk-runner-payload-preparation-20261130')
refs=[str(archive),str(reserved),str(proposed),str(evidence)]
def ident(p):
 s=p.lstat();return {'device':s.st_dev,'inode':s.st_ino,'mode':s.st_mode,'uid':s.st_uid,'gid':s.st_gid,'bytes':s.st_size,'mtimeNS':str(s.st_mtime_ns),'ctimeNS':str(s.st_ctime_ns),'blocks512':s.st_blocks}
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(8388608),b''):h.update(b)
 return h.hexdigest()
tool=P('/usr/bin/tar');before=ident(tool)
version=subprocess.run([str(tool),'--version'],capture_output=True,text=True,timeout=10)
ps=subprocess.run(['/bin/ps','-axo','pid=,ppid=,pgid=,comm=,args='],capture_output=True,text=True,timeout=10)
assert ps.returncode==0
process=[]
for line in ps.stdout.splitlines():
 matched=[p for p in refs if p in line]
 if matched:process.append({'identityColumns':line.split(None,4)[:4],'matchedExactScopes':matched})
leases=[];scanned=0;root=P('/Users/m1/.local/state/mac-storage/leases')
if root.exists():
 files=[p for p in root.iterdir() if p.is_file() and not p.is_symlink()]
 assert len(files)<=128
 for p in files:
  assert p.stat().st_size<=1048576
  raw=p.read_bytes();scanned+=1
  matched=[q for q in refs if q.encode() in raw]
  if matched:leases.append({'path':str(p),'sha256':hashlib.sha256(raw).hexdigest(),'matchedExactScopes':matched})
pins=[]
for p in [archive.parent/'.storage-pin',reserved/'.storage-pin',proposed/'.storage-pin',evidence/'.storage-pin']:
 pins.append({'path':str(p),'exists':os.path.lexists(p)})
parents=[]
for p in [P('/Users/m1/builds'),evidence.parent,archive.parent]:
 parents.append({'path':str(p),'realPath':str(p.resolve()),'identity':ident(p)})
print(json.dumps({'schema':'otzaria.runner-preparation-path-observation/1','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'tar':{'path':str(tool),'sha256':digest(tool),'identity':before,'identityUnchanged':before==ident(tool),'version':{'returncode':version.returncode,'stdout':version.stdout,'stderr':version.stderr}},'parents':parents,'evidenceDestinationExists':os.path.lexists(evidence),'pins':pins,'matchingProcesses':process,'leases':{'filesRead':scanned,'matches':leases,'partial':False},'credentialsRead':False,'mutations':0},sort_keys=True))

