import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256='366ba513c5de538bbc1d09643a66e4b1383496971a18de62102f45b98dcf6589'
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/current-core400-r18-native')
runner=r/'run-current-core400-r18-mac1-cold-r1.py'
spec=r/'native-spec-current-core400-r18-cold-r1.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='5a39685f16f670fe77fe6f96614c724a26b66f8cf628252f403eb6199f412fca'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='2556aee182ac46e73435330970305a0e3732884a2aa2b40047a6e566da97467d'
assert not os.path.lexists(r/'mac1-current-core400-r18-cold-r1')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'5a39685f16f670fe77fe6f96614c724a26b66f8cf628252f403eb6199f412fca','specSHA256':'2556aee182ac46e73435330970305a0e3732884a2aa2b40047a6e566da97467d','source':'74f21f940631f7377a28ac5e33aa5210801c256f','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-current-core400-r18-cold-r1-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
