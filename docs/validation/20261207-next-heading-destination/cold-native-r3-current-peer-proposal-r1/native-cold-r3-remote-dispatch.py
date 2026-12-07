import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256="UNBOUND_ROOT_COLD_R3_GRANT"
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/heading-destination-native')
runner=r/'run-heading-destination10-mac1-cold-r3.py'
spec=r/'native-spec-cold-r3.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='643aa4572965450149da929d6dc81d72e91b7efc2b2d7623888a87dc1e5875e9'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='34b1bad831053f895642e2124d01dc03ea7d9ec93a84d26a10a0934f540c3951'
assert not os.path.lexists(r/'mac1-heading-destination-cold-r3')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'643aa4572965450149da929d6dc81d72e91b7efc2b2d7623888a87dc1e5875e9','specSHA256':'34b1bad831053f895642e2124d01dc03ea7d9ec93a84d26a10a0934f540c3951','source':'d4712b7042d0928f902e1b06a5cf114c685291bd','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-cold-r3-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
