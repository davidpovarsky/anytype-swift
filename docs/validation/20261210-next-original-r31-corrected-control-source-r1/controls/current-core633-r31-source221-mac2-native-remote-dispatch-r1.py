import os,sys,pathlib,hashlib,json,datetime,socket
MAC2_NATIVE_BINDINGS={'qualificationSHA256': 'UNBOUND_ROOT_NATIVE633_MAC2_COMPLETE_HOST_HISTORY_PARENT_ADDENDUM_SHA256', 'hostname': 'b9c3396a-d75c-4700-870e-9cb7387c97ae', 'uid': 501, 'projectRoot': 'UNBOUND_ROOT_QUALIFIED_NATIVE633_MAC2_PROJECT_ROOT', 'historicalOriginalRoot': '/Users/m1/builds/pinkha-next-255b921a', 'completeOriginalCustodyQualificationSHA256': 'UNBOUND_ROOT_NATIVE633_EXACT_MAC2_ORIGINAL_CUSTODY_QUALIFICATION_SHA256', 'hostPolicySHA256': 'UNBOUND_ROOT_MAC2_CURRENT_AGENTS_SHA256', 'sourceParentBinding': {'path': 'UNBOUND_ROOT_QUALIFIED_EXISTING_MAC2_PARENT_PATH', 'role': 'EXISTING_QUALIFIED_MAC2_ROOT_PARENT', 'qualificationSHA256': 'UNBOUND_ROOT_FRESH_MAC2_HOST_PARENT_CUSTODY_ADDENDUM_SHA256'}}
assert 'UNBOUND' not in json.dumps(MAC2_NATIVE_BINDINGS,sort_keys=True), 'Source-only Mac2 Native successor: full actual host, historical custody and current Source parent binding remain required'
assert socket.gethostname()==MAC2_NATIVE_BINDINGS['hostname'] and os.getuid()==MAC2_NATIVE_BINDINGS['uid']==501
assert len(MAC2_NATIVE_BINDINGS['qualificationSHA256'])==64 and len(MAC2_NATIVE_BINDINGS['completeOriginalCustodyQualificationSHA256'])==64
# The unchanged historical original-path guards require exact custody at this original root on this host.
# This is an explicit pending capability, never an invented historical proof or path rewrite.
assert MAC2_NATIVE_BINDINGS['projectRoot']==MAC2_NATIVE_BINDINGS['historicalOriginalRoot']
ROOT_REVIEW_SHA256='UNBOUND_ROOT_NATIVE633_EXECUTION_GRANT_SHA256'
assert "UNBOUND" not in ROOT_REVIEW_SHA256,"Separate final Root native grant is not bound"
r=pathlib.Path(MAC2_NATIVE_BINDINGS['projectRoot'])/'current-core633-r31-source221-mac2-native'
runner=r/'run-current-core633-r31-source221-mac2-cold-r1.py'
spec=r/'native-spec-current-core633-r31-source221-mac2-cold-r1.json'
assert hashlib.sha256(runner.read_bytes()).hexdigest()=='4ec274098e0c86bb766bf8b6b5213673aa726be43db7426fb2f3f7e6b02f1b5f'
assert hashlib.sha256(spec.read_bytes()).hexdigest()=='d21823aee2c2643452b49589dc2b24d8c9186982f2a11e01571289d9f3a6d14d'
assert not os.path.lexists(r/'mac2-current-core633-r31-source221-mac2-cold-r1')
dispatch={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'runner':str(runner),'runnerSHA256':'4ec274098e0c86bb766bf8b6b5213673aa726be43db7426fb2f3f7e6b02f1b5f','specSHA256':'d21823aee2c2643452b49589dc2b24d8c9186982f2a11e01571289d9f3a6d14d','source':'da897b349d0caa7dffaf83b5d13ed622edb99caf','rootReviewSHA256':ROOT_REVIEW_SHA256,'nativeAdmission':'PENDING_RUNNER_FRESH_GUARDS'}
with (r/'controller-current-core633-r31-source221-mac2-cold-r1-dispatch.json').open('x') as f:json.dump(dispatch,f,indent=2,sort_keys=True)
print(json.dumps(dispatch),flush=True)
os.execv(sys.executable,[sys.executable,str(runner)])
