import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256="845b20a091e4efe9796e84da51aa53aa23e271ad61892e9f757efe81faa855b1"
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/heading-destination-native')
runner=r/'run-heading-destination10-mac1-cold-r4-unique-profile.py'
spec=r/'native-spec-cold-r4-unique-profile.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='571d263a6f45eb381d246e93b27eb45b57f2d7114e1033791ca517db84d2286f'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='61b2e7e357c6eff529e39b21e7aa8b1f325b562be0de38fccd20781b63dcbe51'
assert not os.path.lexists(r/'mac1-heading-destination-cold-r4-unique-profile')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'571d263a6f45eb381d246e93b27eb45b57f2d7114e1033791ca517db84d2286f','specSHA256':'61b2e7e357c6eff529e39b21e7aa8b1f325b562be0de38fccd20781b63dcbe51','source':'d4712b7042d0928f902e1b06a5cf114c685291bd','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-cold-r4-unique-profile-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
