import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256="e6ec8a13cf6846aec4fe5a557eb2358d81841d8df8aff8b5f6eea5f3009cc669"
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/shared-documents-core18-native')
runner=r/'run-shared-documents-core18-mac1-cold-r1.py'
spec=r/'native-spec-shared-documents-core18-cold-r1.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='b049cc0a87117bf6297cf08b5ac0a5f503b6e13c13da58b8c6fa8e40b2f1603e'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='82bf0c3e908d1246a5bc966b2c3a8cf56dbf7aa1f00854ad62cc793d1b5d273c'
assert not os.path.lexists(r/'mac1-shared-documents-core18-cold-r1')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'b049cc0a87117bf6297cf08b5ac0a5f503b6e13c13da58b8c6fa8e40b2f1603e','specSHA256':'82bf0c3e908d1246a5bc966b2c3a8cf56dbf7aa1f00854ad62cc793d1b5d273c','source':'9585573de71ff804c0f8ac39e442761c23e2340a','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-shared-documents-core18-cold-r1-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
