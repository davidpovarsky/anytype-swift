import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256="UNBOUND_ROOT_HEADING_COLD_NATIVE_BACKEND_R3"
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/heading-destination-native')
runner=r/'run-heading-destination10-mac1-cold-r3-native-backend.py'
spec=r/'native-spec-cold-r3-native-backend.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='67e1980aef04748941b53b1a1023fb9ae8909fdc7d301915f489e9f18f7e58ed'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='2bf014e57ce6395d0180db9364f6866d57a453882032c8995f1bbf3d599b94c1'
assert not os.path.lexists(r/'mac1-heading-destination-cold-r3-native-backend')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'67e1980aef04748941b53b1a1023fb9ae8909fdc7d301915f489e9f18f7e58ed','specSHA256':'2bf014e57ce6395d0180db9364f6866d57a453882032c8995f1bbf3d599b94c1','source':'d4712b7042d0928f902e1b06a5cf114c685291bd','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-cold-r3-native-backend-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
