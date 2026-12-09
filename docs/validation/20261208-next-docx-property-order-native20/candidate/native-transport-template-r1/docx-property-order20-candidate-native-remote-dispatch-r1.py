import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256="UNBOUND_ORIGINAL_DOCX20_CANDIDATE_NATIVE_GRANT"
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/docx-property-order20-candidate-native')
runner=r/'run-docx-property-order20-candidate-mac1-cold-r1.py'
spec=r/'native-spec-docx-property-order20-candidate-cold-r1.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='f99ce4cc4f22d0f93fdd83b0227c9c4711197051bcb57f39fc36322026de7cce'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='02119531e4c8e6d58d6e501ab8f56cc2a707102d6cd03a8d5a2911ee5cd96174'
assert not os.path.lexists(r/'mac1-docx-property-order20-candidate-cold-r1')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'f99ce4cc4f22d0f93fdd83b0227c9c4711197051bcb57f39fc36322026de7cce','specSHA256':'02119531e4c8e6d58d6e501ab8f56cc2a707102d6cd03a8d5a2911ee5cd96174','source':'b27db2a5a0d45ee0822afc4ec23538b638730b0b','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-docx-property-order20-candidate-cold-r1-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
