import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256="bddb7f5918f56a66044d379a024eb2e49f652064fe6f5b3cae3221116e05b828"
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/source-study-native')
runner=r/'run-source-study10-mac1-r2-pointer-types.py'
spec=r/'native-spec-r2-pointer-types.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='8cf9eb12ef11348c9ec57a39cb67d3be4803d8c5778e6f6a5ab19d50d8bdd262'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='ead7ede942581ebca473e388a2861c4f7dc748213048f8d525db6c86bb060608'
assert not (r/'mac1-source-study-r1-warm').exists()
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'8cf9eb12ef11348c9ec57a39cb67d3be4803d8c5778e6f6a5ab19d50d8bdd262','specSHA256':'ead7ede942581ebca473e388a2861c4f7dc748213048f8d525db6c86bb060608','source':'22302a3bc44717d13f1d65f14658fd886d0a40a8','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-r1-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
