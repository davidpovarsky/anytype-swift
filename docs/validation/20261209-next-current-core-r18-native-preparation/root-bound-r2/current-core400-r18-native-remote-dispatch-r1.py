import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256='662da4701086b55f1204927af34e4dc80b3faa3ef68609c7cfc7da77dc235e79'
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/current-core400-r18-native')
runner=r/'run-current-core400-r18-mac1-cold-r1.py'
spec=r/'native-spec-current-core400-r18-cold-r1.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='6d507cbfcd7a9f851e8c8425c93dd0f57d4f1da8df8d72e53c2a11847d949ed8'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='ead224410f71436a6f4e8caf027b9899318558493dbb76a6c34e8ee4389bf438'
assert not os.path.lexists(r/'mac1-current-core400-r18-cold-r1')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'6d507cbfcd7a9f851e8c8425c93dd0f57d4f1da8df8d72e53c2a11847d949ed8','specSHA256':'ead224410f71436a6f4e8caf027b9899318558493dbb76a6c34e8ee4389bf438','source':'74f21f940631f7377a28ac5e33aa5210801c256f','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-current-core400-r18-cold-r1-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
