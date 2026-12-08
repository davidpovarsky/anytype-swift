import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256="86a8a1c5f9e4272f266886d7e803beb12053fa0e502ebaba83fa5395339dd98f"
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/heading-destination-native')
runner=r/'run-heading-destination10-mac1-cold-r5-current-peers.py'
spec=r/'native-spec-cold-r5-current-peers.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='cc7c4e6397c33fd6b288c2c1c63f785f94380c9e2b7f53cd9e1801c3e3411ebf'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='dd1eb9777184fd90ab7301aab1e279f833e378b8d053d609def484108a6ad380'
assert not os.path.lexists(r/'mac1-heading-destination-cold-r5-current-peers')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'cc7c4e6397c33fd6b288c2c1c63f785f94380c9e2b7f53cd9e1801c3e3411ebf','specSHA256':'dd1eb9777184fd90ab7301aab1e279f833e378b8d053d609def484108a6ad380','source':'d4712b7042d0928f902e1b06a5cf114c685291bd','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-cold-r5-current-peers-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
