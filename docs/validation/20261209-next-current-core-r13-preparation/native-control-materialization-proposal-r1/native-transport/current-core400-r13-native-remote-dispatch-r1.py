import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256="UNBOUND_ORIGINAL_CURRENT_CORE400_R13_NATIVE_GRANT_R1"
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/current-core400-r13-native')
runner=r/'run-current-core400-r13-mac1-cold-r1.py'
spec=r/'native-spec-current-core400-r13-cold-r1.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='1ab2f2437358d3c381a239248c2f8c37721e8170f07d6823baa6f204c51767cb'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='f0fbad564b54667faaddb2a6b75fda856f62bbe1e49d38d7a58c4422b27fd1f0'
assert not os.path.lexists(r/'mac1-current-core400-r13-cold-r1')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'1ab2f2437358d3c381a239248c2f8c37721e8170f07d6823baa6f204c51767cb','specSHA256':'f0fbad564b54667faaddb2a6b75fda856f62bbe1e49d38d7a58c4422b27fd1f0','source':'45c5465f0ff3292ab1e3f5aaab100981d2825133','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-current-core400-r13-cold-r1-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
