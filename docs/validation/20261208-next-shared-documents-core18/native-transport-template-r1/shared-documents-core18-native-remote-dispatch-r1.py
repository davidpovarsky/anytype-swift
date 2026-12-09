import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256="UNBOUND_ORIGINAL_SHARED_DOCUMENTS_CORE18_NATIVE_GRANT"
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/shared-documents-core18-native')
runner=r/'run-shared-documents-core18-mac1-cold-r1.py'
spec=r/'native-spec-shared-documents-core18-cold-r1.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='ac0be10333245029e042eb0972eb7faccb8e81376ca845eff6761ff75b23207e'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='ffd9375b12a6a06f1eddf18d2e51193abb27411986893a9ff34c28ece2096369'
assert not os.path.lexists(r/'mac1-shared-documents-core18-cold-r1')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'ac0be10333245029e042eb0972eb7faccb8e81376ca845eff6761ff75b23207e','specSHA256':'ffd9375b12a6a06f1eddf18d2e51193abb27411986893a9ff34c28ece2096369','source':'9585573de71ff804c0f8ac39e442761c23e2340a','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-shared-documents-core18-cold-r1-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
