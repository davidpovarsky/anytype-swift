import os,sys,pathlib,hashlib,json,datetime
ROOT_REVIEW_SHA256="UNBOUND_ROOT_HEADING_COLD_R5_CURRENT_PEERS"
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a/heading-destination-native')
runner=r/'run-heading-destination10-mac1-cold-r5-current-peers.py'
spec=r/'native-spec-cold-r5-current-peers.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='c34ed8ead059a2d40ae85d9cd284033ba2e8ccfd64140e9b46cf3366607e5c27'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='42f811f785e4ed4fad4490eef7d77496e970d7dbcf2eb96f748d013c00936ba6'
assert not os.path.lexists(r/'mac1-heading-destination-cold-r5-current-peers')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'c34ed8ead059a2d40ae85d9cd284033ba2e8ccfd64140e9b46cf3366607e5c27','specSHA256':'42f811f785e4ed4fad4490eef7d77496e970d7dbcf2eb96f748d013c00936ba6','source':'d4712b7042d0928f902e1b06a5cf114c685291bd','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-cold-r5-current-peers-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
