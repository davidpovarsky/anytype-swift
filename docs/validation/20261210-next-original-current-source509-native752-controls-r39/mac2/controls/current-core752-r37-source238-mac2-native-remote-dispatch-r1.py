import os,sys,pathlib,hashlib,json,datetime,socket
MAC2_NATIVE_BINDINGS={'qualificationSHA256': 'UNBOUND_ROOT_NATIVE752_MAC2_COMPLETE_HOST_HISTORY_PARENT_ADDENDUM_SHA256', 'hostname': 'b9c3396a-d75c-4700-870e-9cb7387c97ae', 'uid': 501, 'projectRoot': 'UNBOUND_ROOT_QUALIFIED_NATIVE752_MAC2_PROJECT_ROOT', 'historicalOriginalRoot': '/Users/m1/builds/pinkha-next-255b921a', 'completeOriginalCustodyQualificationSHA256': 'UNBOUND_ROOT_NATIVE752_EXACT_MAC2_ORIGINAL_CUSTODY_QUALIFICATION_SHA256', 'hostPolicySHA256': 'UNBOUND_ROOT_MAC2_CURRENT_AGENTS_SHA256', 'sourceParentBinding': {'path': 'UNBOUND_ROOT_QUALIFIED_EXISTING_MAC2_PARENT_PATH', 'role': 'EXISTING_QUALIFIED_MAC2_ROOT_PARENT', 'qualificationSHA256': 'UNBOUND_ROOT_FRESH_MAC2_HOST_PARENT_CUSTODY_ADDENDUM_SHA256'}}
assert 'UNBOUND' not in json.dumps(MAC2_NATIVE_BINDINGS,sort_keys=True), 'Source-only Mac2 Native successor: full actual host, historical custody and current Source parent binding remain required'
assert socket.gethostname()==MAC2_NATIVE_BINDINGS['hostname'] and os.getuid()==MAC2_NATIVE_BINDINGS['uid']==501
assert len(MAC2_NATIVE_BINDINGS['qualificationSHA256'])==64 and len(MAC2_NATIVE_BINDINGS['completeOriginalCustodyQualificationSHA256'])==64
# The unchanged historical original-path guards require exact custody at this original root on this host.
# This is an explicit pending capability, never an invented historical proof or path rewrite.
assert MAC2_NATIVE_BINDINGS['projectRoot']==MAC2_NATIVE_BINDINGS['historicalOriginalRoot']
ROOT_REVIEW_SHA256='UNBOUND_ROOT_NATIVE752_EXECUTION_GRANT_SHA256'
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path(MAC2_NATIVE_BINDINGS['projectRoot'])/'current-core752-r37-source238-mac2-native'
runner=r/'run-current-core752-r37-source238-mac2-cold-r1.py'
spec=r/'native-spec-current-core752-r37-source238-mac2-cold-r1.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='302a6ec1fcf5f0ef0a221ba87ac8c3f0954443a8221412eb0ce43232d8374359'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='5f1d5a158221653558ab87641d40d4f2c93fc0d389b93ddb3d8dc4788a8b38df'
assert not os.path.lexists(r/'mac2-current-core752-r37-source238-mac2-cold-r1')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'302a6ec1fcf5f0ef0a221ba87ac8c3f0954443a8221412eb0ce43232d8374359','specSHA256':'5f1d5a158221653558ab87641d40d4f2c93fc0d389b93ddb3d8dc4788a8b38df','source':'417c17a4c6636ce48648e7d4785171060133a116','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-current-core752-r37-source238-mac2-cold-r1-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
