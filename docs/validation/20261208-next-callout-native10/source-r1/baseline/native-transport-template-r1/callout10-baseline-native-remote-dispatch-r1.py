import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256="UNBOUND_ORIGINAL_CALLOUT10_BASELINE_NATIVE_GRANT"
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/callout10-baseline-native')
runner=r/'run-callout10-baseline-mac1-cold-r1.py'
spec=r/'native-spec-callout10-baseline-cold-r1.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='a4a4638205495b894d01813a5d1ba6aa8677bf65f5b8461a867b2d88d3f68203'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='3a407efbad81ff455eb934f282fae707d692093ec046ddb3c2fe85ed1da3a16e'
assert not os.path.lexists(r/'mac1-callout10-baseline-cold-r1')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'a4a4638205495b894d01813a5d1ba6aa8677bf65f5b8461a867b2d88d3f68203','specSHA256':'3a407efbad81ff455eb934f282fae707d692093ec046ddb3c2fe85ed1da3a16e','source':'5a0dab7db1830ae961924e913ed2722567fbfe87','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-callout10-baseline-cold-r1-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
