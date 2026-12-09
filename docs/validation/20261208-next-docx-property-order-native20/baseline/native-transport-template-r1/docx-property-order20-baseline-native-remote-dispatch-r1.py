import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256="UNBOUND_ORIGINAL_DOCX20_BASELINE_NATIVE_GRANT"
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/docx-property-order20-baseline-native')
runner=r/'run-docx-property-order20-baseline-mac1-cold-r1.py'
spec=r/'native-spec-docx-property-order20-baseline-cold-r1.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='f4b7bb4ecd6e38226ef0c3f088bfadd55795175cdc710bc87bcb5425f81686d8'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='9d227dff60d0aa528494b3c52b002877bdefafaa9369a0157e69c660ac28eb20'
assert not os.path.lexists(r/'mac1-docx-property-order20-baseline-cold-r1')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'f4b7bb4ecd6e38226ef0c3f088bfadd55795175cdc710bc87bcb5425f81686d8','specSHA256':'9d227dff60d0aa528494b3c52b002877bdefafaa9369a0157e69c660ac28eb20','source':'49030cddaa025a06b8bdab859d8b47a6a1a24708','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-docx-property-order20-baseline-cold-r1-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
