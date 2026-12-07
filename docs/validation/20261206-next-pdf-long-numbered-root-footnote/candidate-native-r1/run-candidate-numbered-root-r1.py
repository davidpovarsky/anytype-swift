import pathlib,subprocess,json,hashlib,datetime,sys,signal,os,time
CANCEL=None
def requestCancellation(signum,frame):
    global CANCEL
    CANCEL=signum  # Keep the wrapper alive while the original controller drains its own native group.
for cancellationSignal in (signal.SIGTERM,signal.SIGHUP,signal.SIGINT):
    signal.signal(cancellationSignal,requestCancellation)
def ownedController(argv):
    # A signal observed during creation is forwarded to this exact unreaped
    # handle. communicate and retirement are masked; handlers only set CANCEL.
    mask={signal.SIGTERM,signal.SIGHUP,signal.SIGINT}
    child=None; retired=False; captured=False; identity=None
    def forward(signum):
        previous=signal.pthread_sigmask(signal.SIG_BLOCK,mask)
        try:
            assert child is not None and not retired and child.returncode is None
            assert identity['pid']==child.pid and identity['futureSignalAuthority'] is True
            try:os.kill(child.pid,signum)
            except ProcessLookupError:pass
            identity['forwardedSignals'].append(int(signum))
        finally:signal.pthread_sigmask(signal.SIG_SETMASK,previous)
    def consume():
        nonlocal retired
        previous=signal.pthread_sigmask(signal.SIG_BLOCK,mask)
        try:
            try:return child.communicate(timeout=0.1)
            except subprocess.TimeoutExpired:return None
            finally:
                if child.returncode is not None and not retired:
                    retired=True
                    identity.update(retired=True,futureSignalAuthority=False,
                                    returncode=child.returncode,
                                    reapedByExactPopenHandle=True)
        finally:signal.pthread_sigmask(signal.SIG_SETMASK,previous)
    try:
        previous=signal.pthread_sigmask(signal.SIG_BLOCK,mask)
        try:
            assert CANCEL is None, 'Cancellation arrived before controller creation'
            # Exec preserves the actual child PID. Reset the inherited signal
            # mask in a fresh interpreter; no inherited Python flag handler can
            # consume and lose cancellation between fork and the actual exec.
            envelope="import json,os,signal,sys;signal.pthread_sigmask(signal.SIG_SETMASK,set(json.loads(sys.argv[1])));a=json.loads(sys.argv[2]);os.execvpe(a[0],a,os.environ)"
            child=subprocess.Popen([sys.executable,'-c',envelope,
                json.dumps(sorted(int(x) for x in previous)),json.dumps(argv)],
                stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
            identity={'pid':child.pid,'registered':True,'retired':False,
                      'futureSignalAuthority':True,'forwardedSignals':[],
                      'samePIDExec':True,'separateSession':False}
        finally:signal.pthread_sigmask(signal.SIG_SETMASK,previous)
        while True:
            if CANCEL is not None and not retired and not identity['forwardedSignals']:
                forward(CANCEL)
            value=consume()
            if value is not None:
                captured=True
                assert retired and not identity['futureSignalAuthority']
                return subprocess.CompletedProcess(argv,child.returncode,*value),identity
    finally:
        # Unexpected local errors still request cooperative cancellation before
        # leaving. Never KILL this controller while it may own a native session.
        # The reviewed remote supervisor retains its own 40-second outer grace.
        if child is not None and not captured:
            if not retired and child.returncode is None:forward(signal.SIGTERM)
            deadline=time.monotonic()+35
            while time.monotonic()<deadline:
                value=consume()
                if value is not None:
                    captured=True
                    break
            assert captured, 'Controller communication/closure pending after cooperative cleanup; remote reservation remains held'
base=pathlib.Path('/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a')
specPath=base/'candidate-numbered-root-r1-spec.json'
assert hashlib.sha256(specPath.read_bytes()).hexdigest()=='68d3dd1b005cacb78deb1330fc967071a810d859833df63ed3373cb01fe00282'
spec=json.loads(specPath.read_text())
freezeFile=spec['sourceFreezeFile']
freezePath=pathlib.Path(freezeFile['path'])
assert freezePath.stat().st_size==freezeFile['bytes'] and hashlib.sha256(freezePath.read_bytes()).hexdigest()==freezeFile['sha256']
freeze=spec['sourceFreeze']
assert json.loads(freezePath.read_text())==freeze
assert freeze['source']==spec['source']=='dd3724011258f5a8a748fee179ef511d71ecee02'
assert freeze['packageTrackedInputCount']==294
for item in freeze['files']:
    p=pathlib.Path(item['path'])
    assert p.stat().st_size==item['bytes']
    assert hashlib.sha256(p.read_bytes()).hexdigest()==item['sha256']
sourceStage=json.loads(pathlib.Path(freeze['receipt']).read_text())
assert sourceStage['status']=='SOURCE_NORMAL_MERGE_PUBLISHED'
assert sourceStage['newSource']==spec['source'] and sourceStage['sourceCount']==294
assert sourceStage['parents']==freeze['parents']
assert sourceStage['mergeHead']==freeze['mergeHead'] and sourceStage['mergeParents']==freeze['mergeParents']
assert sourceStage['referenceCount']==freeze['referenceCount']==71 and sourceStage['referenceBytes']==freeze['referenceBytes']==239563156
assert sourceStage['nativeExecuted'] is False and sourceStage['cacheMutation'] is False
assert sourceStage['ownActiveCount']==0
priorCompile=spec['previousCompileOnly']
assert priorCompile['source']=='11df03ea87340412ff4b1691bec33f2201e1ca3f' and priorCompile['methodsExecuted']==0
for item in priorCompile['files']:
    assert hashlib.sha256(pathlib.Path(item['path']).read_bytes()).hexdigest()==item['sha256']
priorNoDispatch=spec['previousNoDispatch']
assert priorNoDispatch['phase']=='candidate-r2' and priorNoDispatch['source']==spec['retainedReservationQualification']['nativeSource']
assert priorNoDispatch['outcome']=='NO_DISPATCH' and priorNoDispatch['methodsExecuted']==0
assert priorNoDispatch['nativeLeaseNeverCreated'] is True
for item in priorNoDispatch['files']:
    assert pathlib.Path(item['path']).stat().st_size==item['bytes']
    assert hashlib.sha256(pathlib.Path(item['path']).read_bytes()).hexdigest()==item['sha256']
controller=base/'coordination/numbered-root-candidate-controller-r1.py'
assert hashlib.sha256(controller.read_bytes()).hexdigest()=='ee1c0c46b37c12a3a0238e98967f1808191b6f52e44855f9695cddd3358961a4'
for key,hashKey in [('closedPacket','closedPacketSHA256'),('reconciliation','reconciliationSHA256')]:
    assert hashlib.sha256(pathlib.Path(spec['previous'][key]).read_bytes()).hexdigest()==spec['previous'][hashKey]
out=base/'coordination'
assert all(not (out/name).exists() for name in ['candidate-numbered-root-r1-controller.stdout','candidate-numbered-root-r1-controller.stderr','candidate-numbered-root-r1-launch-result.json'])
started=datetime.datetime.now(datetime.timezone.utc).isoformat()
assert CANCEL is None, 'Cancellation arrived before the original controller was spawned'
specArgument=json.dumps(spec)
assert len(specArgument.encode())<112*1024, 'Bounded original controller argv contract exceeded'
r,controllerOwnership=ownedController(['/usr/bin/python3',str(controller),specArgument])
wrapperOutcomeExit=125 if CANCEL is not None or r.returncode<0 else r.returncode
(out/'candidate-numbered-root-r1-controller.stdout').write_text(r.stdout)
(out/'candidate-numbered-root-r1-controller.stderr').write_text(r.stderr)
receipt={'controllerOwnership':controllerOwnership,'started':started,'finished':datetime.datetime.now(datetime.timezone.utc).isoformat(),'returncode':wrapperOutcomeExit,'controllerReturncode':r.returncode,'cancellationSignal':CANCEL,'specSHA256':hashlib.sha256(specPath.read_bytes()).hexdigest(),'controllerSHA256':hashlib.sha256(controller.read_bytes()).hexdigest(),'stdoutSHA256':hashlib.sha256(r.stdout.encode()).hexdigest(),'stderrSHA256':hashlib.sha256(r.stderr.encode()).hexdigest()}
(out/'candidate-numbered-root-r1-launch-result.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(receipt),flush=True)
sys.exit(wrapperOutcomeExit)
