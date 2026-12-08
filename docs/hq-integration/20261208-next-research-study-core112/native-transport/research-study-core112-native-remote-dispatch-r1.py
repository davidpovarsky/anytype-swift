import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256="UNBOUND_ORIGINAL_RESEARCH_STUDY_CORE112_NATIVE_GRANT"
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/research-study-core112-native')
runner=r/'run-research-study-core112-mac1-cold-r1.py'
spec=r/'native-spec-research-study-core112-cold-r1.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='6f9b889e4905c9a3f57998eee8b18decd96d63205e397dd98d7e78fb8511b8d8'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='d2c5c32b52fd63568ca359963217a7b12fd5431927eb26ac7903a45519502eec'
assert not os.path.lexists(r/'mac1-research-study-core112-cold-r1')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'6f9b889e4905c9a3f57998eee8b18decd96d63205e397dd98d7e78fb8511b8d8','specSHA256':'d2c5c32b52fd63568ca359963217a7b12fd5431927eb26ac7903a45519502eec','source':'8f9a623294a98d8f1779e1c0ba721e0eebd84651','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-research-study-core112-cold-r1-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
