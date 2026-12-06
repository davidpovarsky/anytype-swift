import pathlib,platform,subprocess,json,hashlib,datetime,fcntl,contextlib,resource,os,re,uuid,signal,tarfile
assert platform.node()=='109bcd84-6a7a-475f-9c53-0cf427912d04'
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a');w=r/'defaults-preservation';e=r/'defaults-preservation-evidence'
d=pathlib.Path('/Users/m1/caches/managed/derived/4ee751f99d99d279d094e0a8');products=d/'Build/Products/Debug-maccatalyst'
build=d/'DefaultsColdProbe-candidate8-r3';phase=e/'cold-candidate8-r3'
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def run(a,timeout=25):return subprocess.run(a,text=True,capture_output=True,timeout=timeout)
def must(a,timeout=25):
 x=run(a,timeout);assert x.returncode==0,(a,x.stdout,x.stderr);return x.stdout
def native(a,log_path,timeout):
 with open(log_path,'w') as log:
  p=subprocess.Popen(a,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
  record={'command':a,'pid':p.pid,'start':now()}
  try:record['exit']=p.wait(timeout=timeout)
  except subprocess.TimeoutExpired:
   record['timeout']=True;os.killpg(p.pid,signal.SIGTERM)
   try:record['exit']=p.wait(timeout=10)
   except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);record['exit']=p.wait(timeout=10)
  record['finish']=now();record['log_sha256']=sha(log_path);return record
def inputs():
 a=json.loads((e/'candidate8-r2-start.json').read_text())['source_before']
 return {p:sha(w/p) for p in a}
out={'status':'PREPARING','at':now(),'native_dispatched':False,'scope':'Real separate-process consumer of complete original AnytypeCore dynamic library; only synthetic defaults keys; no full App, SDK, crash/power-loss or multi-writer atomicity claim.'}
try:
 with contextlib.ExitStack() as stack:
  for p in [e/'native-lane.lock',r/'url-identity-evidence/native-lane.lock',r/'quick-capture-storage-evidence/native-lane.lock']:
   f=stack.enter_context(open(p,'a'));fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
  prior=json.loads((e/'candidate8-r2-result.json').read_text())
  assert prior['status']=='TERMINAL' and prior['exit']==0 and prior['inputs_unchanged'] and prior['dependencies_unchanged']
  assert prior['summary']['passedTests']==8 and prior['summary']['failedTests']==0 and prior['summary']['totalTestCount']==8
  assert must(['git','-C',str(w),'rev-parse','HEAD']).strip()=='bbb9a08f715870d02a0e612f4711e8d4a6cac4e0'
  before=inputs();assert before==json.loads((e/'candidate8-r2-start.json').read_text())['source_before']
  assert sha(e/'OriginalDefaultsPreservationProbe.swift')=='5ff54db8b12d6de7fff623a5012f655eec6a23ce68610de72eb8ed7c4f3db4e9'
  candidate_packet=json.loads((e/'candidate8-r2-packet.json').read_text())
  assert candidate_packet['verified_every_member'] and sha(candidate_packet['path'])==candidate_packet['sha256']
  core=products/'PackageFrameworks/AnytypeCore.framework/Versions/A/AnytypeCore'
  logger=products/'PackageFrameworks/Logger.framework/Versions/A/Logger'
  with tarfile.open(candidate_packet['path'],'r:gz') as t:
   manifest=json.loads(t.extractfile('manifest.json').read())
  assert manifest['files']['products/PackageFrameworks/AnytypeCore.framework/Versions/A/AnytypeCore']['sha256']==sha(core)
  assert manifest['files']['products/PackageFrameworks/Logger.framework/Versions/A/Logger']['sha256']==sha(logger)
  log=(e/'candidate8-r2.log').read_text()
  assert 'Ld '+str(core) in log,'candidate dynamic Core product must be actually relinked from measured source'
  ps=must(['/bin/ps','-axo','uid=,pid=,comm='],15);count=sum(1 for z in ps.splitlines() if z.split() and z.split()[0]==str(os.getuid()))
  mem=must(['/usr/bin/memory_pressure','-Q'],15);percent=int(re.search(r'free percentage: (\d+)%',mem).group(1))
  total=int(must(['/usr/sbin/sysctl','-n','hw.memsize'],10));fs=os.statvfs('/System/Volumes/Data');free=fs.f_bavail*fs.f_frsize
  leases=[]
  active_states={'running','reserved','queued','building'}
  for lp in sorted(pathlib.Path('/Users/m1/.local/state/mac-storage/leases').glob('*.json')):
   lv=json.loads(lp.read_text())
   if lv.get('state',lv.get('status')) in active_states:
    estimate=lv.get('estimate_incremental_bytes')
    assert isinstance(estimate,int) and estimate>=0,(str(lp),estimate)
    leases.append({'path':str(lp),'sha256':sha(lp),'state':lv.get('state',lv.get('status')),'project':lv.get('project'),'workspace':lv.get('workspace'),'pid':lv.get('pid'),'child_pid':lv.get('child_pid'),'estimate_incremental_bytes':estimate})
  live_disk=sum(v['estimate_incremental_bytes'] for v in leases)
  admission={'at':now(),'live_leases':leases,'retained_lease_bytes':live_disk,'announced_pdf_probe':512*1024**2,'uid_processes':count,'process_limit':resource.getrlimit(resource.RLIMIT_NPROC)[0],'own_processes':25,'concurrent_processes':100,'free_memory_percent':percent,'total_memory':total,'own_memory':512*1024**2,'concurrent_memory':1536*1024**2,'memory_margin':768*1024**2,'disk_free':free,'own_disk':512*1024**2,'concurrent_disk':live_disk+512*1024**2,'disk_margin':4*1024**3}
  admission['fits']=count+25+100<admission['process_limit'] and total*percent/100>sum(admission[k] for k in ['own_memory','concurrent_memory','memory_margin']) and free>sum(admission[k] for k in ['own_disk','concurrent_disk','disk_margin'])
  phase.mkdir();(phase/'admission.json').write_text(json.dumps(admission,indent=2)+'\n')
  out['admission']=admission
  if not admission['fits']:out['status']='NO_DISPATCH';raise SystemExit(0)
  assert not build.exists();build.mkdir()
  sdk=must(['xcrun','--sdk','macosx','--show-sdk-path']).strip();compiler=must(['xcrun','--find','swiftc']).strip()
  assert sdk=='/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX27.0.sdk'
  toolchain=must([compiler,'--version'])
  executable=build/'OriginalDefaultsPreservationProbe'
  command=[compiler,'-parse-as-library','-swift-version','6','-j1','-sdk',sdk,'-target','arm64-apple-ios17.0-macabi','-I',str(products),'-F',str(products/'PackageFrameworks'),'-Fsystem',sdk+'/System/iOSSupport/System/Library/Frameworks','-Fsystem',sdk+'/System/iOSSupport/System/Library/SubFrameworks','-framework','AnytypeCore','-framework','Logger','-Xlinker','-rpath','-Xlinker',str(products/'PackageFrameworks'),'-module-cache-path',str(d/'ModuleCache.noindex'),str(e/'OriginalDefaultsPreservationProbe.swift'),'-o',str(executable)]
  out.update({'head':prior['source_head'],'source_before':before,'core_sha256_before':sha(core),'logger_sha256_before':sha(logger),'compiler':compiler,'sdk':sdk,'toolchain':toolchain,'native_dispatched':True})
  out['compile']=native(command,phase/'compile.log',180)
  if out['compile']['exit']!=0:out['status']='COMPILE_FAILED';raise SystemExit(0)
  out['executable_sha256']=sha(executable);out['binary_dependencies']=must(['otool','-L',str(executable)])
  key='Pinkha.Next.DefaultEncoding.Cold.'+str(uuid.uuid4());record=phase/'saved-record.json'
  out['synthetic_key']=key
  for mode in ['write','read']:
   out[mode]=native([str(executable),mode,key,str(record)],phase/(mode+'.log'),30)
   try:out[mode]['observed']=json.loads((phase/(mode+'.log')).read_text())
   except BaseException as err:out[mode]['parse_error']=str(err)
  out['inputs_unchanged']=before==inputs()
  out['binaries_unchanged']=out['core_sha256_before']==sha(core) and out['logger_sha256_before']==sha(logger)
  out['status']='PASS' if all(out[k]['exit']==0 and out[k].get('observed',{}).get('passed') is True for k in ['write','read']) and out['inputs_unchanged'] and out['binaries_unchanged'] else 'FAIL'
except SystemExit:pass
except BaseException as err:out.update({'status':'CONTROLLER_FAILED','error_type':type(err).__name__,'error':str(err)})
finally:
 out['finished']=now();(e/'cold-candidate8-r3-result.json').write_text(json.dumps(out,indent=2)+'\n')
 print(json.dumps({k:v for k,v in out.items() if k not in ['source_before','binary_dependencies']}))
