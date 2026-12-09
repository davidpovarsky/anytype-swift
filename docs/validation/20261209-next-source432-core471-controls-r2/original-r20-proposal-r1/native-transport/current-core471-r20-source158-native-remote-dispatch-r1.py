import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256='UNBOUND_ORIGINAL_CURRENT_CORE471_R20_SOURCE158_NATIVE_GRANT_R1'
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/current-core471-r20-source158-native')
runner=r/'run-current-core471-r20-source158-mac1-cold-r1.py'
spec=r/'native-spec-current-core471-r20-source158-cold-r1.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='05984c9fe2f53a85ecd6c92294563df5075106802a56cc465c877d58baf6772b'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='cd12c0333773c450f90846048cc4d8281f87ac6ed2b605cd030665bafb7dd8bc'
assert not os.path.lexists(r/'mac1-current-core471-r20-source158-cold-r1')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'05984c9fe2f53a85ecd6c92294563df5075106802a56cc465c877d58baf6772b','specSHA256':'cd12c0333773c450f90846048cc4d8281f87ac6ed2b605cd030665bafb7dd8bc','source':'UNBOUND_ROOT_ACTUAL_NORMAL_MERGE_SOURCE158','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-current-core471-r20-source158-cold-r1-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
