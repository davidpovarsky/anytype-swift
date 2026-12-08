import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256="UNBOUND_ORIGINAL_CALLOUT10_BASELINE_NATIVE_GRANT"
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/callout10-baseline-native')
runner=r/'run-callout10-baseline-mac1-cold-r1.py'
spec=r/'native-spec-callout10-baseline-cold-r1.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='b9f134faa95b70b90258613cfea15f34a4e8138b3d01c3bc1d62dda77524eaff'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='836fd867403e7ccbce932a1d6d2824081ab226154ad948fa1e599b26ff9b04a9'
assert not os.path.lexists(r/'mac1-callout10-baseline-cold-r1')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'b9f134faa95b70b90258613cfea15f34a4e8138b3d01c3bc1d62dda77524eaff','specSHA256':'836fd867403e7ccbce932a1d6d2824081ab226154ad948fa1e599b26ff9b04a9','source':'5a0dab7db1830ae961924e913ed2722567fbfe87','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-callout10-baseline-cold-r1-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
