import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256="09828f55f4d4c59c86428a0974391fb96663c84bb832c7e180edb555ab288ce9"
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/source-study27-native')
runner=r/'run-source-study27-mac1-cold-r1.py'
spec=r/'native-spec-source-study27-cold-r1.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='f11539dd33591cfe68b059d1af48f18fa4b35d0862a4ce500e1c35b4d27da369'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='8fae3f022f615bd5c22310e7516e0d39cbf149da5a6367d2c359897f0f57ab1a'
assert not os.path.lexists(r/'mac1-source-study27-cold-r1')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'f11539dd33591cfe68b059d1af48f18fa4b35d0862a4ce500e1c35b4d27da369','specSHA256':'8fae3f022f615bd5c22310e7516e0d39cbf149da5a6367d2c359897f0f57ab1a','source':'993f00c343dd4336cc7f0c693007935e65a7687c','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-source-study27-cold-r1-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
