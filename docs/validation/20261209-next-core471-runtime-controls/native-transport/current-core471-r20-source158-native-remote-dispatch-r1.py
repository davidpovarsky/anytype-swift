import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256='ccfc0876a5daceb4ba14f578fe2bc72e73f6294c435d196784c6e9cc1576143a'
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/current-core471-r20-source158-native')
runner=r/'run-current-core471-r20-source158-mac1-cold-r1.py'
spec=r/'native-spec-current-core471-r20-source158-cold-r1.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='22bc927ef3a73083557378b8d8e7aad1c2749afa9920454f030b4985f0ab0e89'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='a36945025d068ce9ae193359355a36de39b4c4d3a0caec127171db5b4b3e0628'
assert not os.path.lexists(r/'mac1-current-core471-r20-source158-cold-r1')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'22bc927ef3a73083557378b8d8e7aad1c2749afa9920454f030b4985f0ab0e89','specSHA256':'a36945025d068ce9ae193359355a36de39b4c4d3a0caec127171db5b4b3e0628','source':'3c4e290d60d0805402ce32e484008fdadff0453e','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-current-core471-r20-source158-cold-r1-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
