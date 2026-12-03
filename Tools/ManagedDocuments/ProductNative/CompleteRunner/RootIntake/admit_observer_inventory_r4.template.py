"""Root-only one-use admission draft. All actual authority/stage pins remain null."""
ROOT_OBSERVATION_AUTHORIZED = None
STAGE_BYTES = None
STAGE_SHA256 = None
PHASE1_REVIEW_BYTES = None
PHASE1_REVIEW_SHA256 = None
INTAKE_REVIEW_BYTES = None
INTAKE_REVIEW_SHA256 = None

import datetime,hashlib,json,os,pathlib,stat,sys,time
assert ROOT_OBSERVATION_AUTHORIZED is True, 'source-template-has-no-observation-authority'
assert sys.platform=='darwin' and os.getuid()==os.geteuid()==501 and not sys.flags.optimize
os.umask(0o077)
B=pathlib.Path('/Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor')
I=B/'managed-complete-884-producer-input-r5';C=I/'root-controls'
P=I/'controller/Tools/ManagedDocuments/ProductNative/CompleteRunner'
started=time.monotonic()

def check(p,n,h):
 s=p.lstat();assert p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_uid==501 and s.st_nlink==1 and stat.S_IMODE(s.st_mode)==0o600
 b=p.read_bytes();t=p.lstat();assert (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(t.st_dev,t.st_ino,t.st_size,t.st_mtime_ns,t.st_ctime_ns)
 assert (len(b),hashlib.sha256(b).hexdigest())==(n,h)
 return b
def pin(p,n,h):check(p,n,h);return {'path':str(p),'bytes':n,'sha256':h}

assert type(STAGE_BYTES) is int and 0<STAGE_BYTES<=32768
stage=json.loads(check(C/'static-root-controls-stage-inventory-r4.json',STAGE_BYTES,STAGE_SHA256))
assert stage['schema']=='pro02-r5-root-static-controls-stage-v1'
assert stage['state']=='EXACT_TWELVE_ROOT_CONTROLS_STAGED_NO_CACHE_OR_PRODUCER_EXECUTION'
assert stage['nativeSourceFilesCopied']==0 and stage['original64Restaged'] is False
assert all(stage[k] is False for k in ('cacheCreated','mapInvoked','producerInvoked','rootAdmissionWritten'))
fixed={
 str(P/'run_managed_complete_inventory_r4.py'):(44769,'ac210bca47d904e5f5c01f6fbc58546d3297e614f7ff31fd8f341b255c8378f6'),
 str(P/'source-inputs-inventory-r4.json'):(50514,'4529b5c0013342a861c574839ffc2c08aef5c3cc16db6a4020c79b38318677ec'),
 str(P/'admission-inventory-r4.template.json'):(4874,'413e74b4456535e38782368ad38e7aaa09ed1d89bff201f47a72910a5541956d'),
 str(C/'observe_prepared_inventory_r4.py'):(17589,'4a97774af7547632c0800e6f90fb3844e4f9aa31ba7dafa21ae59a8ab7dbe984'),
 str(C/'prepare_r5_admission_inventory_r4.py'):(33644,'e4b8767e517d4f8ba2837736ea4b307b46f5bb57c0c96d3852cab9b4e0efcffe'),
 str(C/'dispatch_r5_inventory_r4.py'):(21900,'29e239b59ccd3d10d125eb2863b254c94146e0b59cf922f2781073a648b68295'),
 str(I/'source-proofs/r5-inventory-observer-independent-review-r4.json'):(PHASE1_REVIEW_BYTES,PHASE1_REVIEW_SHA256),
 str(I/'source-proofs/r5-inventory-revision-independent-source-review-r4.json'):(INTAKE_REVIEW_BYTES,INTAKE_REVIEW_SHA256),
 str(I/'source-proofs/r5-precontroller-refusals-root-review-r4.json'):(4071,'8e24c270ad182a9e6cf70ca503b7ba23386a2c1ddc0bfd1769ed36185543788c')}
root_paths={str(I/'source-proofs'/n) for n in (
 'r5-inventory-observer-root-review-r4.json','r5-inventory-revision-root-source-review-r4.json',
 'r5-inventory-revision-preparer-root-source-review-r4.json')}
assert len(stage['files'])==12
staged={q['path']:q for q in stage['files']}
assert len(staged)==12 and set(staged)==set(fixed)|root_paths
assert stage['payloadBytes']==sum(q['bytes'] for q in staged.values())
for path,q in staged.items():
 assert set(q)=={'path','bytes','sha256'} and type(q['bytes']) is int and 0<q['bytes']<=131072
 if path in fixed:assert (q['bytes'],q['sha256'])==fixed[path]
 check(pathlib.Path(path),q['bytes'],q['sha256'])
for p in (C,I/'source-proofs',I/'reuse-proofs'):
 s=p.lstat();assert p.resolve()==p and stat.S_ISDIR(s.st_mode) and s.st_uid==501 and stat.S_IMODE(s.st_mode)==0o700
observer=staged[str(C/'observe_prepared_inventory_r4.py')]
root=staged[str(I/'source-proofs/r5-inventory-observer-root-review-r4.json')]
independent=staged[str(I/'source-proofs/r5-inventory-observer-independent-review-r4.json')]
spec=pin(B/'r4-compiler-tmp-control-v3/source-spec.json',35838,'76913217bfbe61f73d68bd0d058067a2ae9e2e2be26b574b36f74e1e5fc361a0')
pin(B/'r4-compiler-tmp-control-v3/retire_and_map_r4_tmp.py',37255,'8dfed5a6a416a7cd3ad649fd05a8b0fd5a431140fd3781810ec7ff4899c6c14c')
mapping=pin(I/'reuse-proofs/root-r4-retention-mapping.json',2967,'237881785e8cd1fb26b06b967a390d77f3a84937a935e6e640e86140055e6fa8')
previous=pin(I/'reuse-proofs/r4-preparation-current-inventory-r3.json',10714,'44c7e0189f5ef1b924a41254c3dcedd4587076137f092274cd476330914fcdec')
refusal=json.loads(check(I/'source-proofs/r5-precontroller-refusals-root-review-r4.json',4071,'8e24c270ad182a9e6cf70ca503b7ba23386a2c1ddc0bfd1769ed36185543788c'))
assert refusal['schema']=='pro02-original-r5-no-producer-launch-refusals-v2'
assert refusal['state']=='ROOT_CONFIRMED_ORIGINAL_PRODUCER_UNINVOKED_BY_BOTH_CLOSED_LAUNCH_PATHS'
assert [x['job'] for x in refusal['jobs']]==['job_62ce8fbc1ec7','job_b7c43945097e']
assert all(x['exitCode']==1 and x['controllerInvocations']==x['producerInvocations']==0 for x in refusal['jobs'])
assert refusal['originalDispatcherInvocations']==1
assert [x['originalDispatcherEntered'] for x in refusal['jobs']]==[True,False]
assert refusal['originalProducerInvocations']==refusal['nativeCompilerInvocations']==0
assert refusal['futureR4RuntimeAdmitted'] is False and refusal['oldAdmissionReuseAuthorized'] is False
assert refusal['expiredInventory']['sha256']==previous['sha256']
ap=C/'observe-prepared-inventory-r4.admission.json'
for p in (ap,B/'r5-prepared-inventory-r4-evidence',I/'reuse-proofs/r4-preparation-current-inventory-r4.json',
          B/'managed-complete-884-producer-r5',I/'root-dispatch.json',I/'root-producer-admission-inventory-r4.json',
          pathlib.Path('/Users/m1/builds/notebook-managed-complete-v1-9b78060c-20261202-r3/slices/simulator')):
 assert not os.path.lexists(p),str(p)
sv=os.statvfs(B);free=sv.f_bavail*sv.f_frsize
assert free>=4*(1<<30)+16*(1<<20), 'metadata-only-capacity-refusal-before-admission'
assert time.monotonic()-started<10
python=pathlib.Path(sys.executable).resolve()
assert str(python)=='/opt/homebrew/Cellar/python@3.12/3.12.16/Frameworks/Python.framework/Versions/3.12/bin/python3.12'
now=datetime.datetime.now(datetime.timezone.utc)
admission={'schema':'pro02-retained-preparation-observation-admission-v1',
 'state':'ROOT_ADMITTED_ONE_RETAINED_PREPARATION_OBSERVATION','createdUTC':now.isoformat(),
 'expiresUTC':(now+datetime.timedelta(seconds=120)).isoformat(),'maximumSeconds':120,
 'observer':observer,'sourceSpec':spec,'rootSourceReview':root,'independentSourceReview':independent,
 'retentionMapping':mapping,'previousPreparedInventory':previous}
assert len(admission)==11
body=(json.dumps(admission,sort_keys=True,indent=2)+'\n').encode();assert len(body)<=65536
with os.fdopen(os.open(ap,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb') as f:
 f.write(body);f.flush();os.fsync(f.fileno())
check(ap,len(body),hashlib.sha256(body).hexdigest())
os.chdir(B)
os.execv(str(python),[str(python),'-I','-B',str(C/'observe_prepared_inventory_r4.py'),
 '--admission-sha256',hashlib.sha256(body).hexdigest()])
