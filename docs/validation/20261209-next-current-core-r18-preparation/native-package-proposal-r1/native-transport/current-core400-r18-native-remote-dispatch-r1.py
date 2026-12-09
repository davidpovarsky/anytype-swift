import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256='UNBOUND_ORIGINAL_CURRENT_CORE400_R18_NATIVE_GRANT_R1'
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/current-core400-r18-native')
runner=r/'run-current-core400-r18-mac1-cold-r1.py'
spec=r/'native-spec-current-core400-r18-cold-r1.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='291b5f94429b6dbd301a911d864fd2b763ec1d295c4108f72557beb65a1c74ad'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='ab34fd595ad468e4c2235a6a48e4760e4aee7d3850a2d066d5c6dee24acc1e56'
assert not os.path.lexists(r/'mac1-current-core400-r18-cold-r1')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'291b5f94429b6dbd301a911d864fd2b763ec1d295c4108f72557beb65a1c74ad','specSHA256':'ab34fd595ad468e4c2235a6a48e4760e4aee7d3850a2d066d5c6dee24acc1e56','source':'74f21f940631f7377a28ac5e33aa5210801c256f','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-current-core400-r18-cold-r1-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
