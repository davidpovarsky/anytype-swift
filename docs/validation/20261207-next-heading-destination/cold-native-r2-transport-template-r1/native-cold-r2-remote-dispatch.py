import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256="UNBOUND_ROOT_HEADING_COLD_NATIVE_R2"
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/heading-destination-native')
runner=r/'run-heading-destination10-mac1-cold-r2.py'
spec=r/'native-spec-cold-r2.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='09f225c30bbe5fa04d7b3beff40ef6c262cf85b7ec8b62db265f073497a25b98'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='fe05a2068b7496a384569709c58aa9e28c529f9ac256032264778e64f4fb8385'
assert not os.path.lexists(r/'mac1-heading-destination-cold-r2')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'09f225c30bbe5fa04d7b3beff40ef6c262cf85b7ec8b62db265f073497a25b98','specSHA256':'fe05a2068b7496a384569709c58aa9e28c529f9ac256032264778e64f4fb8385','source':'d4712b7042d0928f902e1b06a5cf114c685291bd','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-cold-r2-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
