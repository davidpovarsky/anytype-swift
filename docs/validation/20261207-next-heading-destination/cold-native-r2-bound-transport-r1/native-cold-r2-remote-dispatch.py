import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256="3b74a295f9d23bd31b17bcd9ada00979bb963d605fea466cc7dc225091a7e371"
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/heading-destination-native')
runner=r/'run-heading-destination10-mac1-cold-r2.py'
spec=r/'native-spec-cold-r2.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='0f08493b13da56655b5d5b8773c37c9e060e88fa8aad6d070dc1e43f3b81b161'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='6b93ebfcd67f67f406d9c8e20f673924208f70df14eba11fe80d5269378a6ecc'
assert not os.path.lexists(r/'mac1-heading-destination-cold-r2')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'0f08493b13da56655b5d5b8773c37c9e060e88fa8aad6d070dc1e43f3b81b161','specSHA256':'6b93ebfcd67f67f406d9c8e20f673924208f70df14eba11fe80d5269378a6ecc','source':'d4712b7042d0928f902e1b06a5cf114c685291bd','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-cold-r2-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
