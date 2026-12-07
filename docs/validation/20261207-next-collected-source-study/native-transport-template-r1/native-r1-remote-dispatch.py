import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256="UNBOUND_SOURCE_STUDY_NATIVE_GRANT"
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/source-study-native')
runner=r/'run-source-study10-mac1-r1.py'
spec=r/'native-spec-r1.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='2b0a9ac56f3696f1287f1205536e27816d5c09a3c81e1802d6aa9885ffcb557e'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='9c75ee3c729cef495dfd91ef3956fd43f771029d93fa80a30a176fed34fee374'
assert not (r/'mac1-source-study-r1-warm').exists()
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'2b0a9ac56f3696f1287f1205536e27816d5c09a3c81e1802d6aa9885ffcb557e','specSHA256':'9c75ee3c729cef495dfd91ef3956fd43f771029d93fa80a30a176fed34fee374','source':'22302a3bc44717d13f1d65f14658fd886d0a40a8','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-r1-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
