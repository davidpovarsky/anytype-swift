import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256="eefdc09de3fde9fa6021ab80c7eb030816a45f1ea0314c9ea42d6a0bb7c338a6"
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/callout10-baseline-native')
runner=r/'run-callout10-baseline-mac1-cold-r1.py'
spec=r/'native-spec-callout10-baseline-cold-r1.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='8318f0d185c1ea252f35a8a6232b88e1318e16555b5d412e95ae72b87f6783eb'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='63776fd4f60e8479b14ae494d930c493d48941037186ab514ca6878e4fe9c709'
assert not os.path.lexists(r/'mac1-callout10-baseline-cold-r1')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'8318f0d185c1ea252f35a8a6232b88e1318e16555b5d412e95ae72b87f6783eb','specSHA256':'63776fd4f60e8479b14ae494d930c493d48941037186ab514ca6878e4fe9c709','source':'5a0dab7db1830ae961924e913ed2722567fbfe87','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-callout10-baseline-cold-r1-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
