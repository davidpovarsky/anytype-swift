import pathlib,subprocess,json,hashlib,datetime,sys
base=pathlib.Path('/Users/m1/builds/pinkha-next-pdf-footnote-reservation-255b921a')
specPath=base/'candidate-r3-final-spec.json'
assert hashlib.sha256(specPath.read_bytes()).hexdigest()=='ee3f7e1ff47426bfb808e1836208544c88a005e0b162bac55babd21533791b59'
spec=json.loads(specPath.read_text())
priorCompile=spec['previousCompileOnly']
assert priorCompile['source']=='11df03ea87340412ff4b1691bec33f2201e1ca3f' and priorCompile['methodsExecuted']==0
for item in priorCompile['files']:
    assert hashlib.sha256(pathlib.Path(item['path']).read_bytes()).hexdigest()==item['sha256']
priorNoDispatch=spec['previousNoDispatch']
assert priorNoDispatch['phase']=='candidate-r2' and priorNoDispatch['source']==spec['source']
assert priorNoDispatch['outcome']=='NO_DISPATCH' and priorNoDispatch['methodsExecuted']==0
assert priorNoDispatch['nativeLeaseNeverCreated'] is True
for item in priorNoDispatch['files']:
    assert pathlib.Path(item['path']).stat().st_size==item['bytes']
    assert hashlib.sha256(pathlib.Path(item['path']).read_bytes()).hexdigest()==item['sha256']
controller=pathlib.Path(spec['repository'])/'docs/validation/20261206-next-pdf-footnote-reservation/candidate-controller.py'
assert hashlib.sha256(controller.read_bytes()).hexdigest()=='22fb6872340c51e94d76b6308c9726292ea84341518af0245b3b32855ecd1098'
for key,hashKey in [('closedPacket','closedPacketSHA256'),('reconciliation','reconciliationSHA256')]:
    assert hashlib.sha256(pathlib.Path(spec['previous'][key]).read_bytes()).hexdigest()==spec['previous'][hashKey]
out=base/'coordination'
assert all(not (out/name).exists() for name in ['candidate-r3-controller.stdout','candidate-r3-controller.stderr','candidate-r3-launch-result.json'])
started=datetime.datetime.now(datetime.timezone.utc).isoformat()
r=subprocess.run(['/usr/bin/python3',str(controller),json.dumps(spec)],capture_output=True,text=True)
(out/'candidate-r3-controller.stdout').write_text(r.stdout)
(out/'candidate-r3-controller.stderr').write_text(r.stderr)
receipt={'started':started,'finished':datetime.datetime.now(datetime.timezone.utc).isoformat(),'returncode':r.returncode,'specSHA256':hashlib.sha256(specPath.read_bytes()).hexdigest(),'controllerSHA256':hashlib.sha256(controller.read_bytes()).hexdigest(),'stdoutSHA256':hashlib.sha256(r.stdout.encode()).hexdigest(),'stderrSHA256':hashlib.sha256(r.stderr.encode()).hexdigest()}
(out/'candidate-r3-launch-result.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(receipt),flush=True)
sys.exit(r.returncode)
