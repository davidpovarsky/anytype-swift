import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256="e7af6ef6d52a219e6655ca71fa02c5a4c00cf7cfe15c33fb9a0a8eccae7c1409"
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/heading-destination-native')
runner=r/'run-heading-destination10-mac1-cold-r3-native-backend.py'
spec=r/'native-spec-cold-r3-native-backend.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='2ddd3d11742ff65acfc7746e40bc898cea0d406fc01dc5426bef79925574ce0f'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='f860620d0eefd99d30d4ac5a8dbc74d0f198ec3dd490e6293bdbacef701261f0'
assert not os.path.lexists(r/'mac1-heading-destination-cold-r3-native-backend')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'2ddd3d11742ff65acfc7746e40bc898cea0d406fc01dc5426bef79925574ce0f','specSHA256':'f860620d0eefd99d30d4ac5a8dbc74d0f198ec3dd490e6293bdbacef701261f0','source':'d4712b7042d0928f902e1b06a5cf114c685291bd','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-cold-r3-native-backend-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
