import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256='UNBOUND_ROOT_NATIVE752_EXECUTION_GRANT_SHA256'
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/current-core752-r37-source238-native')
runner=r/'run-current-core752-r37-source238-mac1-cold-r1.py'
spec=r/'native-spec-current-core752-r37-source238-cold-r1.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='7e6e1fd1cb1375bd5f8dda0b2ac2a4188840ff58007681efca818659e2e9bc03'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='588f61921e5f948463207836d320f26a530f9de492e22870b16a76ae75ab17a4'
assert not os.path.lexists(r/'mac1-current-core752-r37-source238-cold-r1')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'7e6e1fd1cb1375bd5f8dda0b2ac2a4188840ff58007681efca818659e2e9bc03','specSHA256':'588f61921e5f948463207836d320f26a530f9de492e22870b16a76ae75ab17a4','source':'417c17a4c6636ce48648e7d4785171060133a116','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-current-core752-r37-source238-cold-r1-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
