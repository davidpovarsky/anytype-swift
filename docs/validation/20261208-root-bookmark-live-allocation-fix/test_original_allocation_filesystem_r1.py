import ast,os,pathlib,tempfile,types,json,hashlib,datetime,errno
from unittest.mock import patch
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
D=B/'root-bookmark-live-allocation-fix-r1/source-r1'
OLD=B/'engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r5-candidate-nested-framing/candidate/run_original_revision_bookmarks.py'
NEW=D/'run_original_revision_bookmarks.py'
old=OLD.read_bytes();new=NEW.read_bytes()
assert hashlib.sha256(old).hexdigest()=='b55291a793ce3b60de1307eea8b7ed07d45b8eeca1691009624f2ce623fbf36c'
assert hashlib.sha256(new).hexdigest()=='2564ec02bfe500e8e515beac9a29810071152ff3ab91877c032e0f3c1565c7c2'
results=[]
def run(name,original=False,state='active',location='cache',error=None,directory=False,limit=False):
 with tempfile.TemporaryDirectory(prefix='source-control-',dir=str(D)) as tmp:
  root=pathlib.Path(tmp);work=root/'work';control=root/'control';mutable=work/'component/.build'
  control.mkdir();mutable.mkdir(parents=True)
  child=types.SimpleNamespace(returncode=0 if state=='closed' else None)
  ns={'P':pathlib.Path,'os':os,'WORK':work,'control':control,'children':[('other' if state=='other' else 'original-native15',child)],'retired_popen_identities':{id(child):True} if state=='retired' else {},'child_rows':{} if state=='unregistered' else {id(child):{'launchStarted':True}},'r':{}}
  raw=old if original else new
  node=next(n for n in ast.parse(raw.decode()).body if isinstance(n,ast.FunctionDef) and n.name=='allocated_owned_bytes')
  exec(compile(ast.Module(body=[node],type_ignores=[]),name,'exec'),ns)
  fn=ns['allocated_owned_bytes']
  base=control if location=='control' else work/'component' if location=='source' else mutable if location=='cache' else mutable/location
  base.mkdir(parents=True,exist_ok=True)
  target=base/'volatile'
  if directory:target.mkdir()
  else:target.write_bytes(b'actual-owned-temporary'*100)
  if limit:
   targets={base/('node'+str(i)) for i in range(257)}
   for p in targets:p.write_bytes(b'x')
  else:targets={target}
  real_stat=pathlib.Path.lstat;real_scan=os.scandir;observed=set()
  def stat(p,*a,**kw):
   if p in targets and p not in observed and not directory:
    observed.add(p)
    if error:raise error(errno.EACCES,'explicit-source-control',str(p))
    p.unlink()
   return real_stat(p,*a,**kw)
  def scan(p):
   p=pathlib.Path(p)
   if directory and p==target and p not in observed:
    observed.add(p);p.rmdir()
   return real_scan(p)
  caught=None;value=None
  try:
   with patch.object(pathlib.Path,'lstat',stat),patch.object(os,'scandir',scan):value=fn()
  except BaseException as e:caught=type(e).__name__
  expected=error.__name__ if error else 'AssertionError' if limit else 'FileNotFoundError' if original or state!='active' or location!='cache' else None
  assert caught==expected,(name,caught,expected)
  assert len(observed)==(257 if limit else 1),(name,len(observed))
  if expected is None:
   assert value>0 and ns['r']['transientAllocationObservations']['totalMissingObservations']==1
   child.returncode=0;fn()
   assert ns['r']['transientAllocationObservations']['activeOwnedNative'] is False
   assert ns['r']['transientAllocationObservations']['lastSampleMissingCount']==0
   assert ns['r']['transientAllocationObservations']['totalMissingObservations']==1
  results.append({'name':name,'expectedException':expected,'observedException':caught,'realFilesystemRemovals':len(observed) if not error else 0,'pass':True})
run('original-real-unlink-reproduces-ENOENT',original=True)
run('active-private-file-disappearance')
run('active-private-directory-disappearance',directory=True)
for state in ['closed','retired','unregistered','other']:run(state+'-child-remains-strict',state=state)
for place in ['control','source','checkouts','repositories','artifacts','downloads','configuration','security','workspace-state.json']:run(place+'-remains-strict',location=place)
run('protected-scandir-remains-strict',location='checkouts',directory=True)
run('closed-scandir-remains-strict',state='closed',directory=True)
run('permission-error-propagates',error=PermissionError)
run('non-directory-error-propagates',error=NotADirectoryError)
run('257-missing-nodes-fails-closed',limit=True)
with tempfile.TemporaryDirectory(prefix='accounting-control-',dir=str(D)) as tmp:
 root=pathlib.Path(tmp);control=root/'control';work=root/'work';control.mkdir();work.mkdir()
 p=work/'original';p.write_bytes(b'x'*65536);os.link(p,work/'hardlink')
 outside=root/'outside';outside.mkdir();(outside/'large').write_bytes(b'y'*131072)
 (work/'nonfollow').symlink_to(outside,target_is_directory=True)
 amounts=[]
 for raw in [old,new]:
  node=next(n for n in ast.parse(raw.decode()).body if isinstance(n,ast.FunctionDef) and n.name=='allocated_owned_bytes')
  ns={'P':pathlib.Path,'os':os,'WORK':work,'control':control,'children':[],'retired_popen_identities':{},'child_rows':{},'r':{}}
  exec(compile(ast.Module(body=[node],type_ignores=[]),'accounting','exec'),ns);amounts.append(ns['allocated_owned_bytes']())
 assert amounts[0]==amounts[1]
 results.append({'name':'original-inode-physical-block-accounting-and-symlink-nonfollow-preserved','amounts':amounts,'pass':True})
assert OLD.read_bytes()==old and NEW.read_bytes()==new
result={'schema':'pinkha-original-allocation-filesystem-source-controls/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'checks':results,'passed':len(results),'failed':0,'originalUnchanged':True,'candidateUnchanged':True,'scope':'Actual extracted allocation helpers on owned GCP temporary filesystem; genuine unlink/rmdir races and explicit OS error controls. Synthetic child lifecycle records only. No Swift, Mac or Native execution.','NativeInvocations':0,'MacCalls':0}
p=D/'original-allocation-filesystem-controls-r1.json';b=(json.dumps(result,sort_keys=True,indent=2)+'\n').encode()
with p.open('xb') as f:f.write(b)
print(json.dumps({'path':str(p),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'passed':len(results),'failed':0,'Native':False}))
