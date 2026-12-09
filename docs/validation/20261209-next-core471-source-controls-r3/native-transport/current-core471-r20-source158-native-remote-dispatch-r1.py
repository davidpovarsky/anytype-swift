import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256='8f3ee23cd747e7245e446d7acdec96de300253781a2933d36ea9deb01cd39760'
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/current-core471-r20-source158-native')
runner=r/'run-current-core471-r20-source158-mac1-cold-r1.py'
spec=r/'native-spec-current-core471-r20-source158-cold-r1.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='bbf7348da5900048e76453aa5c0e386d134707db8903862a54d76f85cb182c51'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='e3ac611f705a350eb26d09fd50f926378de9ef80bba988c1874cdbfbf7ffa89a'
assert not os.path.lexists(r/'mac1-current-core471-r20-source158-cold-r1')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'bbf7348da5900048e76453aa5c0e386d134707db8903862a54d76f85cb182c51','specSHA256':'e3ac611f705a350eb26d09fd50f926378de9ef80bba988c1874cdbfbf7ffa89a','source':'3c4e290d60d0805402ce32e484008fdadff0453e','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-current-core471-r20-source158-cold-r1-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
