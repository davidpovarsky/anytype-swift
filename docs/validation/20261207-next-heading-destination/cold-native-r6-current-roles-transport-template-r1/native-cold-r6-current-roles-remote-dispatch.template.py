import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256="UNBOUND_ROOT_HEADING_COLD_R6_CURRENT_ROLES"
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/heading-destination-native')
runner=r/'run-heading-destination10-mac1-cold-r6-current-roles.py'
spec=r/'native-spec-cold-r6-current-roles.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='66e4ca893336fa547972fb7af6ddd044ecedcfb96f6e721ee8484df3108d755c'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='4520d2075b93cdda0838fb4ece52167bd376c8bd39cedd57f5f37d0ad3c8b462'
assert not os.path.lexists(r/'mac1-heading-destination-cold-r6-current-roles')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'66e4ca893336fa547972fb7af6ddd044ecedcfb96f6e721ee8484df3108d755c','specSHA256':'4520d2075b93cdda0838fb4ece52167bd376c8bd39cedd57f5f37d0ad3c8b462','source':'d4712b7042d0928f902e1b06a5cf114c685291bd','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-cold-r6-current-roles-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
