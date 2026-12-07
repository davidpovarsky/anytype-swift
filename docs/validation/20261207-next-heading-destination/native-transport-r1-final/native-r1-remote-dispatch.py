import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256="55a01f023c26cab26867e55d402591919a408f6ac1ded59668ecfde53acf54d9"
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/heading-destination-native')
runner=r/'run-heading-destination10-mac1-r1.py'
spec=r/'native-spec-r1.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='18c5070557cee00f77bd30db65bd3e8cda1f487c756095fa666bcf76110a9e52'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='5bf7963771392dff321b958805c02475d33beb483ed567e386838040bbd9cacb'
assert not (r/'mac1-heading-destination-r1-warm').exists()
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'18c5070557cee00f77bd30db65bd3e8cda1f487c756095fa666bcf76110a9e52','specSHA256':'5bf7963771392dff321b958805c02475d33beb483ed567e386838040bbd9cacb','source':'d4712b7042d0928f902e1b06a5cf114c685291bd','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-r1-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
