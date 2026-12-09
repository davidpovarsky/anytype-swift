import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256="UNBOUND_ORIGINAL_RESEARCH_STUDY_CORE112_NATIVE_GRANT"
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/research-study-core112-native')
runner=r/'run-research-study-core112-mac1-cold-r1.py'
spec=r/'native-spec-research-study-core112-cold-r1.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='c022d08af5e20a6486c4c51131e6c5b8b2f6e07f26a409decb8f876c611de761'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='9a06d6a5d2d1ae80102d1c1e6ca05e3b9efa13dac0a35931cfd6f915a8659c4f'
assert not os.path.lexists(r/'mac1-research-study-core112-cold-r1')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'c022d08af5e20a6486c4c51131e6c5b8b2f6e07f26a409decb8f876c611de761','specSHA256':'9a06d6a5d2d1ae80102d1c1e6ca05e3b9efa13dac0a35931cfd6f915a8659c4f','source':'8f9a623294a98d8f1779e1c0ba721e0eebd84651','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-research-study-core112-cold-r1-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
