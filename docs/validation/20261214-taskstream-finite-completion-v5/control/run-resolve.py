import pathlib,subprocess,json,hashlib,datetime,os,signal,time,shutil,fcntl,re
p=pathlib.Path('/Users/m1/builds/pinkha-noam-v5-taskstream-56df3cb9')
phase='resolve'
cmd=['/usr/bin/swift','package','--package-path',str(p/'Modules/AsyncTools'),'--scratch-path',str(p/'.build'),'--cache-path',str(p/'.swiftpm-cache'),'--force-resolved-versions','--skip-update','resolve']
limit=180
with (p/'owner.lock').open('a+') as ownerlock:
 fcntl.flock(ownerlock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 assert json.loads((p/'owner.json').read_text())['agent']=='agent-1f52697d54344dd9aa6a7ca42e490a25'
 manifest=json.loads((p/'baseline-source-manifest.json').read_text())
 for f in manifest['files']:
  assert hashlib.sha256((p/f['path']).read_bytes()).hexdigest()==f['sha256'],f['path']
 pin=p/'Modules/AsyncTools/Package.resolved'
 pinhash=hashlib.sha256(pin.read_bytes()).hexdigest()
 assert pinhash==manifest['original_resolved']['sha256']
 resource={}
 for name,args in [('vm_stat',['vm_stat']),('pressure',['sysctl','kern.memorystatus_vm_pressure_level']),('memory_free_percent',['memory_pressure','-Q'])]:
  r=subprocess.run(args,capture_output=True,text=True,timeout=15);assert r.returncode==0
  resource[name]=r.stdout
 assert resource['pressure'].strip().endswith(': 1'),'Current pressure requires reevaluation'
 free=shutil.disk_usage(p).free
 assert free>12*1024**3,'OS and our/known peer disk reserve'
 log=p/(phase+'.log');receipt=p/(phase+'.result.json')
 assert not log.exists() and not receipt.exists()
 started=datetime.datetime.now(datetime.timezone.utc).isoformat();start=time.monotonic()
 with log.open('w') as output:
  job=subprocess.Popen(cmd,stdout=output,stderr=subprocess.STDOUT,start_new_session=True)
  entry={'phase':phase,'pid':job.pid,'pgid':os.getpgid(job.pid),'started':started,'command':cmd,'pins_sha256':pinhash,'free_before':free,'resource':resource,'manual_swiftpm_reason':'mac-storage build supports xcodebuild; original plan passed; owned private source/scratch/cache and exclusive owner lock','forecast_ram_gib':1.5,'forecast_new_disk_gib':2,'known_peer_future_reservations':'Gilad UIKit4GiB RAM/5GiB NEW; Yael separate export phase; current foreign actual work preserved'}
  (p/(phase+'.entry.json')).write_text(json.dumps(entry,indent=2))
  print('ENTRY '+json.dumps(entry),flush=True)
  timeout=False
  try:code=job.wait(timeout=limit)
  except subprocess.TimeoutExpired:
   timeout=True
   if job.poll() is None and os.getpgid(job.pid)==job.pid:os.killpg(job.pid,signal.SIGTERM)
   try:code=job.wait(timeout=10)
   except subprocess.TimeoutExpired:
    if job.poll() is None and os.getpgid(job.pid)==job.pid:os.killpg(job.pid,signal.SIGKILL)
    code=job.wait(timeout=10)
 result={'phase':phase,'returncode':code,'timeout':timeout,'duration_seconds':round(time.monotonic()-start,3),'started':started,'finished':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':job.pid,'command':cmd,'pins_sha256':pinhash,'pins_unchanged':hashlib.sha256(pin.read_bytes()).hexdigest()==pinhash,'log_sha256':hashlib.sha256(log.read_bytes()).hexdigest(),'free_before':free,'free_after':shutil.disk_usage(p).free}
 receipt.write_text(json.dumps(result,indent=2))
 print('RESULT '+json.dumps(result))
