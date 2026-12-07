import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256="4b9d9a77665041a1a4e94b32d4d538e907e0f776e7c74d173c78183ea67b4e1a"
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native')
runner=r/'run-excerpt-find10-mac1-r1.py'
spec=r/'native-spec-r2-compact-admission.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='ca7b322f851b7f1f819907d19a7509c0ee1e8265bca9b34c7dea5e304776a5b5'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='6b7fcfe9d967654130bddf7722a13914581e81a17519932e41fdf2832faf290b'
assert not (r/'mac1-excerpt-find-r1-warm').exists()
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'ca7b322f851b7f1f819907d19a7509c0ee1e8265bca9b34c7dea5e304776a5b5','specSHA256':'6b7fcfe9d967654130bddf7722a13914581e81a17519932e41fdf2832faf290b','source':'307b962d3c1e3dcd0543b8fdbd61b6147735f366','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-r1-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
