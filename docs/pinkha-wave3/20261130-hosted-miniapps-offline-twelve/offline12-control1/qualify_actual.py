from pathlib import Path
import hashlib,json,stat,os
base=Path(__file__).resolve().parents[1];a=base/'offline12-actual1';c=base/'offline12-control1'
META=('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')
def meta(s):return {k:getattr(s,k) for k in META}
def whole(p):
 before=meta(p.lstat());assert stat.S_ISREG(before['st_mode']) and before['st_nlink']==1
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC)
 try:
  assert meta(os.fstat(fd))==before
  with os.fdopen(fd,'rb',closefd=False) as f:b=f.read(1024*1024+1)
  assert len(b)<=1024*1024 and meta(os.fstat(fd))==before and meta(p.lstat())==before
 finally:os.close(fd)
 return b
r=json.loads(whole(a/'receipt.json'));q=json.loads(whole(a/'result.json'));e=json.loads(whole(a/'process-exit.json'));provider=json.loads(whole(c/'actual.provider.json'));plan=json.loads(whole(c/'validation-plan.original.json'))
assert provider['exit_code']==0
assert r['status']=='PASS_TWELVE_NEW_PURE_HOSTED_BOUNDARIES_ONLY' and r['exitCode']==0 and r['sourceUnchanged'] is True
assert q['testsRun']==12 and q['successful'] and not any(q[k] for k in ['failures','errors','skipped','expectedFailures','unexpectedSuccesses'])
expected=['test_hosted_miniapps_boundaries.HostedBoundaryTests.'+x for x in plan['newMethods']]
assert [x['id'] for x in q['events'] if x['event']=='started']==expected
assert [x['id'] for x in q['events'] if x['event']=='passed']==expected
assert e['exitCode']==0 and e['actualMethods']==12 and e['children']==[]
assert r['audit']['processAttempts']==r['audit']['networkAttempts']==0 and not r['audit']['denied']
assert len(r['childObservations'])==2 and all(x['status']=='NO_CHILDREN_ECHILD' and x['errno']==10 and not x['reapingRequested'] for x in r['childObservations'])
assert whole(a/'source-before.json')==whole(a/'source-after.json')
assert r['fixtureDirectoriesRemaining']==[]
def ident(p):
 b=whole(p)
 return {'path':str(p.relative_to(base)),'mode':'100644','bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'gitBlob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
rows=[ident(p) for root in [a,c] for p in sorted(root.rglob('*')) if p.is_file()]
qualification={'schema':'pinkha-hosted-miniapps-offline-twelve-qualification-v1','status':'PASS_TWELVE_NEW_PURE_BOUNDARIES_ONLY','sourcePacketHandoff':'38ef5a1ae96a30adb1ec08e513266f3512eca923','validationPlan':'57caff4c1872be191aed007b07a65f3d81619b09','newMethods':plan['newMethods'],'actualMethodCount':12,'wholeFrozenAndStagedSourcesUnchanged':True,'candidateChildrenOrNetworkAttempts':0,'positiveChildObservations':r['childObservations'],'fixtureClosure':r['fixtureDirectoriesRemaining'],'ownerDurationSeconds':r['durationSeconds'],'rusage':r['rusage'],'resourcePolicy':r['policy'],'actualAudit':r['audit'],'ownedBeforeTerminalReceipt':r['owned'],'originalLog':next(x for x in rows if x['path'].endswith('original.log')),'originalReceipt':next(x for x in rows if x['path'].endswith('receipt.json')),'processExit':e,'providerExitCode':provider['exit_code'],'limitations':['No Darwin/App/native/compiler/simulator/transport invocation.','No prior accepted suite or original journey replay.','Same-process audit and non-reaping waitid observations; no process-group claim.','The frozen plan remains NOT_RUN as an immutable prepared-before artifact; this record is additive actual evidence.','A read-only full-stat observer refusal is retained separately; corrected nine-field O_NOATIME qualification did not rerun tests.'],'rows':rows}
with (c/'qualification.json').open('x') as f:f.write(json.dumps(qualification,ensure_ascii=False,indent=2)+'\n')
print(whole(a/'original.log').decode())
print(json.dumps({k:qualification[k] for k in ['status','actualMethodCount','ownerDurationSeconds','rusage','actualAudit','ownedBeforeTerminalReceipt','originalReceipt']},indent=2))
print('FILES',len(rows),'BYTES',sum(x['bytes'] for x in rows))
