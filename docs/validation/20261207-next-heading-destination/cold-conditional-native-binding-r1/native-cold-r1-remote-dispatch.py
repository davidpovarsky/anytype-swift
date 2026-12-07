import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256="cbb6ae5fa5dd5a16a3ea438a2eaf72a483278457c9de3fc29976c3c92cbdfe2b"
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/heading-destination-native')
runner=r/'run-heading-destination10-mac1-cold-r1.py'
spec=r/'native-spec-cold-r1.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='9f8c1e7c1e1e02fe1d1f1f4f98b722f2b49ce8bb7cdde3029eb12c20b30f8ba7'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='a2413a72c5f3326a095a1f0b8b6845e7ff071dc3451b80d9f6719297ed20f87c'
assert not os.path.lexists(r/'mac1-heading-destination-cold-r1')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'9f8c1e7c1e1e02fe1d1f1f4f98b722f2b49ce8bb7cdde3029eb12c20b30f8ba7','specSHA256':'a2413a72c5f3326a095a1f0b8b6845e7ff071dc3451b80d9f6719297ed20f87c','source':'d4712b7042d0928f902e1b06a5cf114c685291bd','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-cold-r1-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
