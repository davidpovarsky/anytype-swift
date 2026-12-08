import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256="e1be58a35d383fdcdaa223580d3eac814e3d48602ab54c3f2837de135ea8d1d2"
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/callout10-candidate-native')
runner=r/'run-callout10-candidate-mac1-cold-r1.py'
spec=r/'native-spec-callout10-candidate-cold-r1.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='67905ddc2f42c8f155c8faf04d6044d48c5337b3335f80e084c02e5eb3a31478'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='10a92281df8708d94a1c742fb402f472bf818cd81ac06c434f380c47cebf9662'
assert not os.path.lexists(r/'mac1-callout10-candidate-cold-r1')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'67905ddc2f42c8f155c8faf04d6044d48c5337b3335f80e084c02e5eb3a31478','specSHA256':'10a92281df8708d94a1c742fb402f472bf818cd81ac06c434f380c47cebf9662','source':'b77cf4eecfd4e21b0fe6d501a974def950fea6bc','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-callout10-candidate-cold-r1-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
