import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256="UNBOUND_ORIGINAL_CALLOUT10_CANDIDATE_NATIVE_GRANT"
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/callout10-candidate-native')
runner=r/'run-callout10-candidate-mac1-cold-r1.py'
spec=r/'native-spec-callout10-candidate-cold-r1.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='8559f6e0e7957d760a54712feb7650ebe0c3de2bbda40fccb159ed84d75bc847'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='9abbb7c59b19e62729f6948e5fc5076355d9d0ee1133ef4eebf3a77e3332bc2e'
assert not os.path.lexists(r/'mac1-callout10-candidate-cold-r1')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'8559f6e0e7957d760a54712feb7650ebe0c3de2bbda40fccb159ed84d75bc847','specSHA256':'9abbb7c59b19e62729f6948e5fc5076355d9d0ee1133ef4eebf3a77e3332bc2e','source':'b77cf4eecfd4e21b0fe6d501a974def950fea6bc','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-callout10-candidate-cold-r1-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
