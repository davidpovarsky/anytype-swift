import platform,subprocess,pathlib,json,os,hashlib,fcntl,resource,re,datetime,signal,contextlib
assert platform.node()=='109bcd84-6a7a-475f-9c53-0cf427912d04'
root=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a');w=root/'defaults-preservation';e=root/'defaults-preservation-evidence';c=w/'Modules/AnytypeCore'
d=pathlib.Path('/Users/m1/caches/managed/derived/4ee751f99d99d279d094e0a8');s=pathlib.Path('/Users/m1/caches/managed/sources/4ee751f99d99d279d094e0a8');p=pathlib.Path('/Users/m1/caches/managed/packages/5c6a74b407fb0599192dc16c')
expected=json.loads("{\"pulse\":\"c102aaa266ac69a26d08ee6861da710283988e3b\",\"swift-log\":\"96a2f8a0fa41e9e09af4585e2724c4e825410b91\",\"swift-protobuf\":\"c6fe6442e6a64250495669325044052e113e990c\"}")
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def run(a,cwd=None,timeout=25):
 r=subprocess.run(a,cwd=cwd,text=True,capture_output=True,timeout=timeout)
 return r
def git(*a):
 r=run(['git','-C',str(w),*a]);assert r.returncode==0,r.stderr;return r.stdout
def inputs():
 paths=git('ls-files','Modules/AnytypeCore','Modules/Logger','Modules/AppTarget').splitlines()
 paths=[q for q in paths if q.endswith(('.swift','Package.resolved'))]
 paths.append('Modules/AnytypeCore/Package.resolved')
 return {q:sha(w/q) for q in sorted(set(paths))}
def dependencies():
 out={}
 for identity,revision in expected.items():
  cp=s/'checkouts'/identity
  h=run(['git','-C',str(cp),'rev-parse','HEAD']);assert h.returncode==0 and h.stdout.strip()==revision,(identity,h.stdout,h.stderr)
  status=run(['git','-C',str(cp),'status','--porcelain','--untracked-files=no']);assert status.returncode==0 and status.stdout=='',(identity,status.stdout,status.stderr)
  out[identity]={'head':revision,'tracked_dirty':''}
 return out
def admission(phase):
 ps=run(['/bin/ps','-axo','uid=,pid=,comm='],timeout=15);assert ps.returncode==0,ps.stderr
 procs=ps.stdout.splitlines();uid=os.getuid();count=sum(1 for z in procs if z.split() and z.split()[0]==str(uid))
 mr=run(['/usr/bin/memory_pressure','-Q'],timeout=15);assert mr.returncode==0,mr.stderr
 percent=int(re.search(r'free percentage: (\d+)%',mr.stdout).group(1))
 total=int(run(['/usr/sbin/sysctl','-n','hw.memsize'],timeout=10).stdout)
 st=os.statvfs('/System/Volumes/Data');free=st.f_bavail*st.f_frsize
 a={'at':now(),'phase':phase,'uid':uid,'uid_processes':count,'limit':resource.getrlimit(resource.RLIMIT_NPROC)[0],'memory_free_percent':percent,'memory_total':total,'disk_free':free,'own_increment_memory':1536*1024**2,'concurrent_memory':1536*1024**2,'margin_memory':768*1024**2,'own_increment_disk':2*1024**3,'concurrent_disk':4*1024**3,'archive_and_os_disk':3*1024**3,'own_process_forecast':85,'concurrent_process_margin':100,'simulator_boot':False,'native':[z.strip() for z in procs if any(t in z for t in ['xcodebuild','swift-frontend','swift-test','xctest'])][:35]}
 a['fits']=count+85+100<a['limit'] and total*percent/100>sum(a[k] for k in ['own_increment_memory','concurrent_memory','margin_memory']) and free>sum(a[k] for k in ['own_increment_disk','concurrent_disk','archive_and_os_disk'])
 (e/('candidate8-r2-admission-'+phase+'.json')).write_text(json.dumps(a,indent=2)+'\n')
 return a
start=None;terminal={'status':'PREPARING','started':now(),'controller_pid':os.getpid(),'native_dispatched':False}
try:
 with contextlib.ExitStack() as stack:
  for q in [e/'native-lane.lock',root/'url-identity-evidence/native-lane.lock',root/'quick-capture-storage-evidence/native-lane.lock']:
   lock=stack.enter_context(open(q,'a'));fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  assert git('rev-parse','HEAD').strip()=='bbb9a08f715870d02a0e612f4711e8d4a6cac4e0'
  assert git('diff','--name-only')==''
  assert not (e/'candidate8-r2.xcresult').exists()
  prior=json.loads((e/'baseline8-r1-result.json').read_text())
  assert prior['status']=='TERMINAL' and prior['exit']==65 and prior['inputs_unchanged'] and prior['dependencies_unchanged']
  assert prior['summary']['passedTests']==2 and prior['summary']['failedTests']==6 and prior['summary']['totalTestCount']==8
  assert sha(e/'original-cohort-baseline8-r1-catalyst.tar.gz')=='5cecd625f2dda1aed169ebc20980e28ce17ee7853525f43d74d484df9efd8fe6'
  assert sha(e/'original-cohort-baseline8-r1-runtime-sidecar.tar.gz')=='8cb2a1bf5d39d529ed34211f9136383a3a2c1cb644459373c7fe4d515a2851bb'
  assert sha(c/'Tests/AnytypeCoreTests/UserDefaultEncodingPreservationTests.swift')=='6c59a4ba3566e90ea6a7c8d6cc430ab1ef0f8f27e083d7b0dec2b6615eb829b4'
  resolved=json.loads((c/'Package.resolved').read_text())
  assert {q['identity']:q['state']['revision'] for q in resolved['pins']}==expected
  actual_app_lock=w/'Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved'
  app=json.loads(actual_app_lock.read_text());app_pins={q['identity']:q['state']['revision'] for q in app['pins']}
  assert all(app_pins.get(k)==v for k,v in expected.items())
  before_deps=dependencies()
  a=admission('before-destination')
  if not a['fits']:
   terminal.update({'status':'NO_DISPATCH','admission':a});raise SystemExit(0)
  opts=['-scheme','AnytypeCore','-derivedDataPath',str(d),'-clonedSourcePackagesDirPath',str(s),'-packageCachePath',str(p),'-disableAutomaticPackageResolution','-onlyUsePackageVersionsFromResolvedFile']
  dc=['xcodebuild','-showdestinations',*opts]
  dr=run(dc,cwd=c,timeout=70);dt=dr.stdout+dr.stderr;(e/'candidate8-r2-destinations.log').write_text(dt)
  assert dr.returncode==0,dt[-5000:]
  choices=[z for z in dt.splitlines() if 'platform:macOS' in z and 'variant:Mac Catalyst' in z and 'arch:arm64' in z and 'placeholder' not in z and 'error:' not in z]
  assert choices,dt[-5000:]
  device=re.search(r'id:([^,} ]+)',choices[0]).group(1);destination='platform=macOS,variant=Mac Catalyst,arch=arm64,id='+device
  a=admission('before-test')
  if not a['fits']:
   terminal.update({'status':'NO_DISPATCH','admission':a});raise SystemExit(0)
  command=['xcodebuild','test',*opts,'-destination',destination,'-jobs','1','-parallel-testing-enabled','NO','-test-timeouts-enabled','YES','-default-test-execution-time-allowance','30','-maximum-test-execution-time-allowance','60','-only-testing:AnytypeCoreTests/UserDefaultEncodingPreservationTests','-resultBundlePath',str(e/'candidate8-r2.xcresult'),'CODE_SIGNING_ALLOWED=NO','OTHER_SWIFT_FLAGS=$(inherited) -j1']
  before=inputs();tool=run(['xcodebuild','-version'],timeout=15);assert tool.returncode==0
  start={'source_head':git('rev-parse','HEAD').strip(),'source_before':before,'command':command,'cwd':str(c),'started':now(),'admission':a,'destination_observed':choices[0],'destination_command':dc,'dependencies_before':before_deps,'original_app_lock_sha256':sha(actual_app_lock),'original_consumed_lock_sha256':sha(c/'Package.resolved'),'toolchain':tool.stdout,'controller_pid':os.getpid(),'scope':'Full original AnytypeCore package; only the8 new XCTest methods selected. Candidate changes only two original encoding guards; all eight baseline fixtures byte-identical. Actual unique defaults keys; no App/SDK/multi-process acceptance.'}
  (e/'candidate8-r2-start.json').write_text(json.dumps(start,indent=2)+'\n')
  timeout=False
  with open(e/'candidate8-r2.log','w') as log:
   proc=subprocess.Popen(command,cwd=c,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
   start['pid']=proc.pid;(e/'candidate8-r2-start.json').write_text(json.dumps(start,indent=2)+'\n')
   terminal['native_dispatched']=True
   try:code=proc.wait(timeout=480)
   except subprocess.TimeoutExpired:
    timeout=True;os.killpg(proc.pid,signal.SIGTERM)
    try:code=proc.wait(timeout=20)
    except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);code=proc.wait(timeout=10)
  after=inputs();after_deps=dependencies()
  terminal.update({k:v for k,v in start.items() if k not in ['source_before','command','admission']})
  terminal.update({'status':'TERMINAL','exit':code,'timed_out':timeout,'finished':now(),'input_count':len(before),'inputs_unchanged':before==after,'dependencies_unchanged':before_deps==after_deps,'log_sha256':sha(e/'candidate8-r2.log')})
  if (e/'candidate8-r2.xcresult').exists():
   xr=run(['xcrun','xcresulttool','get','test-results','summary','--path',str(e/'candidate8-r2.xcresult')],timeout=40)
   terminal['summary_command_exit']=xr.returncode
   try:terminal['summary']=json.loads(xr.stdout)
   except:terminal['summary_error']=(xr.stdout+xr.stderr)[-6000:]
except SystemExit:pass
except BaseException as err:
 terminal.update({'status':'CONTROLLER_FAILED','error_type':type(err).__name__,'error':str(err),'finished':now()})
finally:
 (e/'candidate8-r2-result.json').write_text(json.dumps(terminal,indent=2)+'\n')
 print(json.dumps({k:v for k,v in terminal.items() if k!='summary'}))
 if 'summary' in terminal:print(json.dumps({k:v for k,v in terminal['summary'].items() if k not in ['testFailures','devicesAndConfigurations','statistics']}))
