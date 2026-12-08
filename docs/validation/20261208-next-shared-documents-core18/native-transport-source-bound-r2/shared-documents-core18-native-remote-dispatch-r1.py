import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256="UNBOUND_ORIGINAL_SHARED_DOCUMENTS_CORE18_NATIVE_GRANT"
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/shared-documents-core18-native')
runner=r/'run-shared-documents-core18-mac1-cold-r1.py'
spec=r/'native-spec-shared-documents-core18-cold-r1.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='03516a579263a5fa46c1bfd3a6e3db6a006b28e7fd0bc78b722587e5cce2abff'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='5b741170171e905de796df14f82c49e07aa4a2bced6f76106988ca1abc802ff5'
assert not os.path.lexists(r/'mac1-shared-documents-core18-cold-r1')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'03516a579263a5fa46c1bfd3a6e3db6a006b28e7fd0bc78b722587e5cce2abff','specSHA256':'5b741170171e905de796df14f82c49e07aa4a2bced6f76106988ca1abc802ff5','source':'9585573de71ff804c0f8ac39e442761c23e2340a','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-shared-documents-core18-cold-r1-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
