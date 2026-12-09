import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256="UNBOUND_ORIGINAL_CURRENT_CORE400_R13_NATIVE_GRANT_R1"
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/current-core400-r13-native')
runner=r/'run-current-core400-r13-mac1-cold-r1.py'
spec=r/'native-spec-current-core400-r13-cold-r1.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='8f44a59abc4350f0fa6ac309005968fd267e8b2552b5c370582715c0c2220c2b'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='2f986818ef9fb658b516163604a44e1e3167a27eafc6cd3b52a515091371be77'
assert not os.path.lexists(r/'mac1-current-core400-r13-cold-r1')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'8f44a59abc4350f0fa6ac309005968fd267e8b2552b5c370582715c0c2220c2b','specSHA256':'2f986818ef9fb658b516163604a44e1e3167a27eafc6cd3b52a515091371be77','source':'45c5465f0ff3292ab1e3f5aaab100981d2825133','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-current-core400-r13-cold-r1-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
