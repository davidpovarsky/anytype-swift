import platform,subprocess,pathlib,json,os,hashlib,fcntl,resource,re,datetime,signal
assert platform.node()=='109bcd84-6a7a-475f-9c53-0cf427912d04'
root=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a');w=root/'quick-capture-storage';e=root/'quick-capture-storage-evidence';c=w/'Tools/OriginalQuickCaptureStorageValidation'
d=pathlib.Path('/Users/m1/caches/managed/derived/4ee751f99d99d279d094e0a8');s=pathlib.Path('/Users/m1/caches/managed/sources/4ee751f99d99d279d094e0a8');p=pathlib.Path('/Users/m1/caches/managed/packages/5c6a74b407fb0599192dc16c')
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def run(a,cwd=None,timeout=25):return subprocess.run(a,cwd=cwd,text=True,capture_output=True,timeout=timeout)
def git(*a):
 r=run(['git','-C',str(w),*a]);assert r.returncode==0,r.stderr;return r.stdout
def inputs():
 paths=git('ls-files','Modules/AnytypeCore','Modules/Logger','Modules/AppTarget','Tools/OriginalQuickCaptureStorageValidation','AnyTypeTests/Services/QuickCaptureDraftStorageTests.swift','Anytype/Sources/ServiceLayer/QuickCapture/QuickCaptureDraftStorage.swift').splitlines()
 paths=[q for q in paths if q.endswith(('.swift','Package.resolved'))]
 paths.append('Tools/OriginalQuickCaptureStorageValidation/Package.resolved')
 return {q:sha(w/q)for q in sorted(set(paths))}
with open(e/'native-lane.lock','a')as lock,open(root/'url-identity-evidence/native-lane.lock','a')as oldlock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);fcntl.flock(oldlock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 assert git('rev-parse','HEAD').strip()=='5db8343fe6497055c3a5876e69d5fcfda5622920'
 assert git('diff','--name-only')==''
 assert sha(w/'AnyTypeTests/Services/QuickCaptureDraftStorageTests.swift')=='70e0b5248fb0e7f0f3723892bba260657985f6ea20b3540c6ae00753185fcb97'
 assert not (e/'baseline7-r1.xcresult').exists()
 plan=json.loads((e/'plan.json').read_text());expected=plan['expected_remote_pins']
 def dependencies():
  out={}
  for identity,revision in expected.items():
   cp=s/'checkouts'/identity
   r=run(['git','-C',str(cp),'rev-parse','HEAD']);assert r.returncode==0 and r.stdout.strip()==revision,(identity,r.stdout,r.stderr)
   dirty=run(['git','-C',str(cp),'status','--porcelain','--untracked-files=no']).stdout;assert dirty=='',(identity,dirty)
   out[identity]={'head':revision,'tracked_dirty':dirty}
  return out
 before_deps=dependencies()
 uid=os.getuid();procs=run(['ps','-axo','uid=,pid=,comm=']).stdout.splitlines();n=sum(1for z in procs if z.split()and z.split()[0]==str(uid))
 mem=run(['memory_pressure','-Q']).stdout;percent=int(re.search(r'free percentage: (\d+)%',mem).group(1));total=int(run(['sysctl','-n','hw.memsize']).stdout)
 st=os.statvfs('/System/Volumes/Data');free=st.f_bavail*st.f_frsize
 admission={'at':now(),'uid':uid,'uid_processes':n,'limit':resource.getrlimit(resource.RLIMIT_NPROC)[0],'memory_free_percent':percent,'disk_free':free,'own_increment_memory':1536*1024**2,'root_concurrent_memory':1536*1024**2,'margin_memory':768*1024**2,'own_increment_disk':2*1024**3,'concurrent_disk':2*1024**3,'margin_disk':1024**3,'simulator_boot':False,'native':[z.strip()for z in procs if any(t in z for t in ['xcodebuild','swift-frontend','swift-test','xctest'])][:30]}
 admission['fits']=n+85+100<admission['limit'] and total*percent/100>sum(admission[k]for k in ['own_increment_memory','root_concurrent_memory','margin_memory'])and free>5*1024**3
 (e/'baseline7-r1-admission.json').write_text(json.dumps(admission,indent=2)+'\n')
 if not admission['fits']:print(json.dumps({'status':'NO_DISPATCH','admission':admission}));raise SystemExit(0)
 opts=['-scheme','OriginalQuickCaptureStorageValidation-Package','-derivedDataPath',str(d),'-clonedSourcePackagesDirPath',str(s),'-packageCachePath',str(p),'-disableAutomaticPackageResolution','-onlyUsePackageVersionsFromResolvedFile']
 dest_cmd=['xcodebuild','-showdestinations',*opts]
 dr=run(dest_cmd,cwd=c,timeout=70);dest_text=dr.stdout+dr.stderr;(e/'destinations-r2.log').write_text(dest_text)
 assert dr.returncode==0,dest_text[-6000:]
 choices=[line for line in dest_text.splitlines()if 'platform:macOS'in line and 'variant:Mac Catalyst'in line and 'arch:arm64'in line and 'placeholder'not in line and 'error:'not in line]
 assert choices,dest_text[-6000:]
 device=re.search(r'id:([^,} ]+)',choices[0]).group(1)
 destination='platform=macOS,variant=Mac Catalyst,arch=arm64,id='+device
 command=['xcodebuild','test',*opts,'-destination',destination,'-jobs','1','-parallel-testing-enabled','NO','-test-timeouts-enabled','YES','-default-test-execution-time-allowance','30','-maximum-test-execution-time-allowance','60','-only-testing:OriginalQuickCaptureStorageValidationTests/QuickCaptureDraftStorageTests','-resultBundlePath',str(e/'baseline7-r1.xcresult'),'CODE_SIGNING_ALLOWED=NO','OTHER_SWIFT_FLAGS=$(inherited) -j1']
 before=inputs()
 start={'source_head':git('rev-parse','HEAD').strip(),'source_before':before,'command':command,'cwd':str(c),'started':now(),'admission':admission,'destination_observed':choices[0],'destination_command':dest_cmd,'dependencies_before':before_deps,'scope':'Named exact-source original storage component with full original AnytypeCore. Seven native storage/defaults tests; App/service/SDK/device integration NOT_RUN. Constructor key-injection adaptation only, original storage operation bodies unchanged.'}
 (e/'baseline7-r1-start.json').write_text(json.dumps(start,indent=2)+'\n')
 timeout=False
 with open(e/'baseline7-r1.log','w')as log:
  proc=subprocess.Popen(command,cwd=c,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
  start['pid']=proc.pid;(e/'baseline7-r1-start.json').write_text(json.dumps(start,indent=2)+'\n')
  try:code=proc.wait(timeout=420)
  except subprocess.TimeoutExpired:
   timeout=True;os.killpg(proc.pid,signal.SIGTERM)
   try:code=proc.wait(timeout=20)
   except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);code=proc.wait(timeout=10)
 after=inputs()
 result={k:v for k,v in start.items()if k not in ['source_before','command','admission']}
 result.update({'exit':code,'timed_out':timeout,'finished':now(),'input_count':len(before),'inputs_unchanged':before==after,'dependencies_unchanged':before_deps==dependencies(),'log_sha256':sha(e/'baseline7-r1.log')})
 if (e/'baseline7-r1.xcresult').exists():
  xr=run(['xcrun','xcresulttool','get','test-results','summary','--path',str(e/'baseline7-r1.xcresult')],timeout=35)
  result['summary_command_exit']=xr.returncode
  try:result['summary']=json.loads(xr.stdout)
  except:result['summary_error']=(xr.stdout+xr.stderr)[-6000:]
 (e/'baseline7-r1-result.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps(result))
 print((e/'baseline7-r1.log').read_text()[-11000:])
