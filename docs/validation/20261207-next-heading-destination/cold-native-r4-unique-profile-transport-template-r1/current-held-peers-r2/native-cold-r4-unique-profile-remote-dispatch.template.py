import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256="UNBOUND_ROOT_HEADING_COLD_R4_UNIQUE_PROFILE"
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/heading-destination-native')
runner=r/'run-heading-destination10-mac1-cold-r4-unique-profile.py'
spec=r/'native-spec-cold-r4-unique-profile.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='8ec559b5883243f194c43dc261925da0bc40200f80877e303fc25a2aee75cb6a'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='9847e6c6ff4aa25532d723a12ca68b8703793b800379f3e1d8b40e6f98f883f8'
assert not os.path.lexists(r/'mac1-heading-destination-cold-r4-unique-profile')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'8ec559b5883243f194c43dc261925da0bc40200f80877e303fc25a2aee75cb6a','specSHA256':'9847e6c6ff4aa25532d723a12ca68b8703793b800379f3e1d8b40e6f98f883f8','source':'d4712b7042d0928f902e1b06a5cf114c685291bd','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-cold-r4-unique-profile-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
