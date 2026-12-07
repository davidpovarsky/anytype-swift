import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256="UNBOUND_ROOT_SINGLE_COLD_NATIVE_GRANT"
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/heading-destination-native')
runner=r/'run-heading-destination10-mac1-cold-r1.py'
spec=r/'native-spec-cold-r1.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='123e5318fbd6c9bbbe62e09ccfe7f1beb002bf5232bd0d3ef16f99638e1e8aef'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='9141fdbd5ef33c1b667865046ddf6843d37d4cbeafaa4dacb2560d8eb998d280'
assert not os.path.lexists(r/'mac1-heading-destination-cold-r1')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'123e5318fbd6c9bbbe62e09ccfe7f1beb002bf5232bd0d3ef16f99638e1e8aef','specSHA256':'9141fdbd5ef33c1b667865046ddf6843d37d4cbeafaa4dacb2560d8eb998d280','source':'d4712b7042d0928f902e1b06a5cf114c685291bd','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-cold-r1-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
