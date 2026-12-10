import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256='UNBOUND_ROOT_NATIVE683_EXECUTION_GRANT_SHA256'
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/current-core683-r34-source228-native')
runner=r/'run-current-core683-r34-source228-mac1-cold-r1.py'
spec=r/'native-spec-current-core683-r34-source228-cold-r1.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='848faf036d0874365decab382f844ed48e49e67599289ca4961c86c896fedcfb'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='e8018b45d6143548f973faf9fd41fc88f68ee59b9234f9b1cc03a05a988a419b'
assert not os.path.lexists(r/'mac1-current-core683-r34-source228-cold-r1')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'848faf036d0874365decab382f844ed48e49e67599289ca4961c86c896fedcfb','specSHA256':'e8018b45d6143548f973faf9fd41fc88f68ee59b9234f9b1cc03a05a988a419b','source':'db7856a911fb9b9c6682a257108c6b997eaf3e7a','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-current-core683-r34-source228-cold-r1-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
