import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256='UNBOUND_ORIGINAL_CURRENT_CORE471_R20_SOURCE158_NATIVE_GRANT_R1'
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/current-core471-r20-source158-native')
runner=r/'run-current-core471-r20-source158-mac1-cold-r1.py'
spec=r/'native-spec-current-core471-r20-source158-cold-r1.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='e2b4c57736b8c625fbf468271a0716dcf524f82b0fc9756bec8e8f4079e52428'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='0ee5ce28773990426fe2000e9091c215c1af4a6a84388ea338da277fba13bbf1'
assert not os.path.lexists(r/'mac1-current-core471-r20-source158-cold-r1')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'e2b4c57736b8c625fbf468271a0716dcf524f82b0fc9756bec8e8f4079e52428','specSHA256':'0ee5ce28773990426fe2000e9091c215c1af4a6a84388ea338da277fba13bbf1','source':'3c4e290d60d0805402ce32e484008fdadff0453e','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-current-core471-r20-source158-cold-r1-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
