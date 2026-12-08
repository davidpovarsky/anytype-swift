import ast,datetime,difflib,hashlib,json,pathlib
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
E=B/'engine-original-bookmark-live-allocation-source-peer-r1'
S=B/'root-bookmark-live-allocation-fix-r1/source-r1'
OLD=B/'engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r5-candidate-nested-framing/candidate/run_original_revision_bookmarks.py'
NEW=S/'run_original_revision_bookmarks.py'
def read(path,expected=None):
 before=path.stat();b=path.read_bytes();after=path.stat()
 identity=lambda st:(st.st_dev,st.st_ino,st.st_mode,st.st_uid,st.st_gid,st.st_nlink,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
 assert identity(before)==identity(after)
 h=hashlib.sha256(b).hexdigest()
 if expected:assert h==expected,(str(path),h)
 return b,{'path':str(path),'bytes':len(b),'sha256':h,'stableIdentity':list(identity(after))}
old,oi=read(OLD,'b55291a793ce3b60de1307eea8b7ed07d45b8eeca1691009624f2ce623fbf36c')
new,ni=read(NEW,'2564ec02bfe500e8e515beac9a29810071152ff3ab91877c032e0f3c1565c7c2')
def functions(b):
 ls=b.decode().splitlines(keepends=True);tree=ast.parse(b.decode(),feature_version=(3,9))
 return {n.name:''.join(ls[n.lineno-1:n.end_lineno]).encode() for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
of,nf=functions(old),functions(new)
assert set(of)==set(nf) and len(of)==36
changed=[name for name in of if of[name]!=nf[name]]
assert changed==['allocated_owned_bytes']
unchanged=[{'name':name,'bytes':len(of[name]),'sha256':hashlib.sha256(of[name]).hexdigest()} for name in of if name not in changed]
oldf,newf=of['allocated_owned_bytes'],nf['allocated_owned_bytes']
assert old.count(oldf)==new.count(newf)==1
assert old.replace(oldf,newf,1)==new
assert new.replace(newf,oldf,1)==old
patch,pmi=read(S/'allocation-helper-only.patch','95e6af8124648624b910babf252a1b61938bdac48a9b3159bda395bb8bd0c970')
expected=''.join(difflib.unified_diff(old.decode().splitlines(True),new.decode().splitlines(True),fromfile='original-b552/run_original_revision_bookmarks.py',tofile='root-source-only/run_original_revision_bookmarks.py')).encode()
assert patch==expected
change,ci=read(S/'source-change-r1.json','a98da93214241492e5fa733e2a60ea7110ed14165f6d8a92b07b6972ffa8b0bc')
change=json.loads(change)
assert sorted(change['unchangedTopLevelFunctions'])==sorted(x['name'] for x in unchanged)
assert change['original']['sha256']==oi['sha256'] and change['noNative'] is True and change['noMacCalls'] is True
oldhelper,ohi=read(S/'original-allocated-owned-bytes.py','210396d3d487769aca0430c265f9efe2c5d7a554aa1757522b5d7442f0ec2f45')
assert oldhelper==oldf
test,ti=read(S/'test_original_allocation_filesystem_r1.py','9ca1a316814267a97ec7e60cca62670bb960fa0e78fd65da3cd86e712e6b1248')
controls,coi=read(S/'original-allocation-filesystem-controls-r1.json','701b4e3dd38131a0c6ba98d6a2a9750f06e0a4a15287f21ed2423286575f64fa')
controls=json.loads(controls)
assert controls['passed']==len(controls['checks'])==22 and controls['failed']==0
assert all(x['pass'] is True for x in controls['checks'])
assert controls['MacCalls']==controls['NativeInvocations']==0
assert controls['originalUnchanged'] is controls['candidateUnchanged'] is True
names={x['name'] for x in controls['checks']}
required={'original-real-unlink-reproduces-ENOENT','active-private-file-disappearance','active-private-directory-disappearance','closed-child-remains-strict','retired-child-remains-strict','unregistered-child-remains-strict','other-child-remains-strict','control-remains-strict','source-remains-strict','checkouts-remains-strict','repositories-remains-strict','artifacts-remains-strict','downloads-remains-strict','configuration-remains-strict','security-remains-strict','workspace-state.json-remains-strict','protected-scandir-remains-strict','closed-scandir-remains-strict','permission-error-propagates','non-directory-error-propagates','257-missing-nodes-fails-closed','original-inode-physical-block-accounting-and-symlink-nonfollow-preserved'}
assert names==required
assert sum(x.get('realFilesystemRemovals',0) for x in controls['checks'])==275
for literal in ['count<=150000','st.st_blocks*512','seen.add(key)','followlinks=False']:
 assert literal.encode() in oldf and literal.encode() in newf
for literal in ['len(missing) < 256','label == "original-native15"','child.returncode is None','id(child) not in retired_popen_identities','.get("launchStarted") is True','mutable in path.parents','path == root or root in path.parents','completeMissingPathHistoryClaimed']:
 assert literal.encode() in newf,literal
assert nf['observe_budget']==of['observe_budget']
assert b'OWN_DISK, OWN_MEMORY = 2560*MIB, 2048*MIB' in new
assert b'SOURCE_DISK, SOURCE_MEMORY = 64*MIB, 256*MIB' in new
assert b'DEADLINE, HARD_DEADLINE = START+900, START+1020' in new
assert b'compile(ast.Module(body=[node]' in test
assert b"types.SimpleNamespace(returncode=0 if state=='closed' else None)" in test
for p,i in [(OLD,oi),(NEW,ni),(S/'source-change-r1.json',ci),(S/'allocation-helper-only.patch',pmi),(S/'test_original_allocation_filesystem_r1.py',ti),(S/'original-allocation-filesystem-controls-r1.json',coi)]:
 assert read(p)[1]['sha256']==i['sha256']
proof={'schema':'engine-independent-original-allocation-mechanical-review/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'reviewer':'agent-e5f3e53795564c35a8d9e0db3f7368b4','reviewerRun':'chat-3c33b21eeb3f4aae90058dc1f3074308','owner':'agent-47d24eb4e77347f6a89ad79ed46edd17','original':oi,'candidate':ni,'changeRecord':ci,'patch':pmi,'oldHelper':ohi,'wholeFunctionInverse':{'originalBytes':len(oldf),'originalSHA256':hashlib.sha256(oldf).hexdigest(),'candidateBytes':len(newf),'candidateSHA256':hashlib.sha256(newf).hexdigest(),'forwardFullBodyExact':True,'reverseFullBodyExact':True,'outsideFunctionFullBytesExact':True},'unchangedTopLevelFunctions':unchanged,'topLevelFunctionCount':36,'onlyChangedFunction':'allocated_owned_bytes','sourceDeltaBytes':len(new)-len(old),'allOriginalTopLevelDataAndOtherStatementsExact':True,'retainedProducerControls':{'source':ti,'actualResult':coi,'count':22,'reviewerDidNotExecuteOrRerun':True,'realFilesystemRemovalsInRetainedControls':275,'childLifecycleRecordsSynthetic':True},'gcpMechanicalOnly':True,'MacCalls':0,'NativeCalls':0,'newRuntimeTests':0,'invariants':['physical st_blocks/inode deduplication','150000-node bound','non-following original symlink traversal','all observe_budget allocation/RSS predicates','all original process authority/reaping/closure functions','original native argv and15fixture selector','original source/custody/result predicates','no original physical/source mutation']}
p=E/'whole-original-allocation-source-mechanical-review-r1.json';data=(json.dumps(proof,ensure_ascii=False,indent=2)+'\n').encode();p.open('xb').write(data)
print(json.dumps({'path':str(p),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'fullFunctions':36,'unchanged':35,'retainedControlsReviewed':22,'newRuntimeTests':0}))
