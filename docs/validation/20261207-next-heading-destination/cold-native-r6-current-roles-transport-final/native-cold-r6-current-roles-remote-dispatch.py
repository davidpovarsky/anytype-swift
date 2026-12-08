import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256="106541c4ca24c79df27d4f85099ef6cf6a8e12d29f3df58564955e17a487a3b5"
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/heading-destination-native')
runner=r/'run-heading-destination10-mac1-cold-r6-current-roles.py'
spec=r/'native-spec-cold-r6-current-roles.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='50b2f7db1e450eb223dd45fcb34cd8d972b9c56b70380ea77726933b22652f8b'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='3aba6718a36c161bf5ed0310d163af39af0ab23e735e37ef2db7024d684004f5'
assert not os.path.lexists(r/'mac1-heading-destination-cold-r6-current-roles')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'50b2f7db1e450eb223dd45fcb34cd8d972b9c56b70380ea77726933b22652f8b','specSHA256':'3aba6718a36c161bf5ed0310d163af39af0ab23e735e37ef2db7024d684004f5','source':'d4712b7042d0928f902e1b06a5cf114c685291bd','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-cold-r6-current-roles-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
