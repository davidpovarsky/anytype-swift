import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256="UNBOUND_ORIGINAL_CALLOUT10_CANDIDATE_NATIVE_GRANT"
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/callout10-candidate-native')
runner=r/'run-callout10-candidate-mac1-cold-r1.py'
spec=r/'native-spec-callout10-candidate-cold-r1.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='1437b9637261938043f1b26a001f5b2492bfa9d01521362a30ac74454aa8573a'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='b96584c16b4fd5e2319840a0df1d8aa2b3bec8481da4236e2ce7815b9cc7c57d'
assert not os.path.lexists(r/'mac1-callout10-candidate-cold-r1')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'1437b9637261938043f1b26a001f5b2492bfa9d01521362a30ac74454aa8573a','specSHA256':'b96584c16b4fd5e2319840a0df1d8aa2b3bec8481da4236e2ce7815b9cc7c57d','source':'b77cf4eecfd4e21b0fe6d501a974def950fea6bc','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-callout10-candidate-cold-r1-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
