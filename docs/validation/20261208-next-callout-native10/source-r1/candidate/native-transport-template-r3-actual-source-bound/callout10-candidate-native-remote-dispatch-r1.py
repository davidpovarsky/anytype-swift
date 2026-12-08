import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256="UNBOUND_ORIGINAL_CALLOUT10_CANDIDATE_NATIVE_GRANT"
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/callout10-candidate-native')
runner=r/'run-callout10-candidate-mac1-cold-r1.py'
spec=r/'native-spec-callout10-candidate-cold-r1.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='2296553910a3eb3210b5566a8d1f3da7e303930ed5245701829b5ae35887e84e'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='c7f38f1bd1dcfb23e0a944f1f97ba363c91512e72ab91a30cb995eedef51d605'
assert not os.path.lexists(r/'mac1-callout10-candidate-cold-r1')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'2296553910a3eb3210b5566a8d1f3da7e303930ed5245701829b5ae35887e84e','specSHA256':'c7f38f1bd1dcfb23e0a944f1f97ba363c91512e72ab91a30cb995eedef51d605','source':'b77cf4eecfd4e21b0fe6d501a974def950fea6bc','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-callout10-candidate-cold-r1-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
