#!/usr/bin/env python3
"""Create source only: copy the frozen candidate10 launch controls, without native/cache work."""
import ast,difflib,hashlib,json,pathlib
P=pathlib.Path;HERE=P(__file__).resolve().parent
OLD=HERE/'reference-launch-copy-r1';NATIVE=HERE/'numbered-candidate-native10-plan-r1'
OUT=HERE/'candidate-launch-copy-r2';OUT.mkdir(exist_ok=False)
PHASE='candidate-launch-copy-r2';PUBLIC='d4fbf4ffd24b2cbac09d02f2fb3ff56fa25f0b69'
SOURCE='dd3724011258f5a8a748fee179ef511d71ecee02';ROOT='ea0e5a6933b84704b931cc100fdf966cc6fe8d07'
SPEC='candidate-numbered-root-r1-spec.json'
def sha(b):return hashlib.sha256(b).hexdigest()
def funcs(s):
 return {n.name:ast.get_source_segment(s,n) for n in ast.parse(s).body if isinstance(n,ast.FunctionDef)}
changes={}
def rep(s,a,b,role):
 assert a!=b and s.count(a)>0,(role,a[:80])
 changes.setdefault(role,[]).append({'old':a,'new':b,'count':s.count(a)})
 return s.replace(a,b)
names=['numbered-root-candidate-controller-r1.py',SPEC,'run-candidate-numbered-root-r1.py','candidate-numbered-root-r1-remote.py']
files={n:(NATIVE/n).read_text() for n in names};expected={n:(sha(b.encode()),len(b.encode())) for n,b in files.items()}
spec=json.loads(files[SPEC]);assert spec['source']==SOURCE and spec['sourceFreeze']['packageTrackedInputCount']==294
peers=spec['peers']
referenceRoots=['docs/validation/20261206-next-pdf-long-numbered-root-footnote/','docs/validation/20261206-next-pdf-long-styled-footnote/']
referenceRootCounts={root:sum(name.startswith(root) for name in spec['additionalInputFiles']) for root in referenceRoots}
assert list(referenceRootCounts.values())==[37,34]
assert len(spec['additionalInputFiles'])==71 and all(sum(name.startswith(root) for root in referenceRoots)==1 for name in spec['additionalInputFiles'])
payload={'files':files,'publicReadback':{'leaf':PUBLIC,'files':18,'sha256':'83745f4656f6750617bfed3c4ad879560b6c65adb1d27894b2fbe0a8f5d546e4'},'sourceCopyPeers':peers}
payloadText=json.dumps(payload,indent=2)+'\n';assert len(payloadText.encode())<512*1024
old=(OLD/'original-reference-launch-copy-r1.py').read_text();assert sha(old.encode())=='62dd2f6c14f2a3e65d17b71a1216dab0449c8ebb306ac92677dd43d1ce8177ec'
s=old;role='stage'
for a,b in [
 ("REPO=P('/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/original-context-reference')","REPO=P('/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/candidate-with-original-references')"),
 ("BRANCH='codex/chatgpt-wave15-next-pdf-numbered-root-original-context-20261206'","BRANCH='codex/chatgpt-wave15-next-pdf-numbered-root-real-oracle-candidate-20261207'"),
 ("OLD='0434644ea14d526e5e4583237deaa2022a9332f9'","OLD='"+SOURCE+"'"),
 ("NEW='065c3e893bdcf9765ab3890e5bb2236a33393aff'","NEW='"+ROOT+"'"),
 ('original-reference-launch-copy-r1',PHASE),
 ("'publicLeaf':'fd75a9e5ea7d9c1d8c95ec92ba99cac3790c6d2f'","'publicLeaf':'"+PUBLIC+"'"),
 ('assert len(source)==292','assert len(source)==294'),
 ("'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaPDFExport.swift':'fa65771d932849f2d17dec2388672b03b12f793a20a704d3c8e30b57c7140e79'","'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaPDFExport.swift':'b670d1d99478e73280ef4247380abc44255bed4ed35fe2af24ddb5ca7ed08ae1'"),
 ("'Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFNumberedRootContextTests.swift':'3c93085c44b68e8468d33b70bd18a998ad5d7f9374bcbc8ad91ade6e2031c5ab'","'Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFNumberedRootContextTests.swift':'743682c59393dca9a0e0e58b1cc9a6fe62fb83b7bc9ec3c7955cb4c281a2ac2c'"),
 ("prior=BASE/'baseline-r1/binary-manifest.json'","prior=BASE/'original-context-reference-r1/binary-manifest.json'"),
 ("assert fs(prior)=='fc4a2baee1958c742d31d8272cc0a68bc25c50d4211000c00932edaeed8f0160'","assert fs(prior)=='af88e32f6729cff004f8e3fc0e892f78d42a9447a1e8fbc2dbde03a179ebabaf'"),
 ("payload['files']['original-context-reference-r1-spec.json']","payload['files']['"+SPEC+"']"),
 ("EXPECTED['original-context-reference-r1-spec.json']","EXPECTED['"+SPEC+"']"),
 ("name=='original-context-reference-r1-spec.json'","name=='"+SPEC+"'"),
 ("for n in ['original-context-reference-r1','original-context-reference-r1-admission.json']:","for n in ['candidate-numbered-root-r1','candidate-numbered-root-r1-admission.json']:"),
 ('allSource292Unchanged=True','allSource294Unchanged=True')]:s=rep(s,a,b,role)
a=s[s.index('EXPECTED={'):s.index('\nHELPER=')];s=rep(s,a,'EXPECTED='+repr(expected),role)
a=next(line for line in s.splitlines() if line.startswith('    assert peers=='))
s=rep(s,a,'    assert peers=='+repr(peers),role)
anchor="    for n,d in expected.items():assert source[n]['sha256']==d\n"
addition="""    for n,d in expected.items():assert source[n]['sha256']==d
    # Source-copy checks immutable input bytes only. It never opens native
    # cache output; actual live+sealed38 members stay mandatory in native preflight.
    freeze=spec['sourceFreezeFile'];regular_bytes(freeze['path'],freeze['sha256'],freeze['bytes'])
    assert json.loads(P(freeze['path']).read_text())==spec['sourceFreeze']
    tree={}
    for row in git('ls-tree','-rz',OLD,'--',DOCS,'docs/validation/20261206-next-pdf-long-styled-footnote/').split(b'\\0'):
        if not row:continue
        meta,name=row.split(b'\\t',1);mode,typ,oid=meta.split()
        if name.decode() in spec['additionalInputFiles']:tree[name.decode()]=(mode,typ,oid.decode())
    assert set(tree)==set(spec['additionalInputFiles']) and len(tree)==71
    refs={}
    for name,expectedRef in spec['additionalInputFiles'].items():
        safe_rel(name);p=REPO/name;st=p.lstat()
        assert stat.S_ISREG(st.st_mode) and not p.is_symlink() and st.st_uid==501 and p.resolve()==p
        assert st.st_mode & 0o777==0o644
        assert tree[name]==(b'100644',b'blob',spec['additionalInputGitBlobs'][name])
        actualRef={'bytes':st.st_size,'sha256':fs(p)};assert actualRef==expectedRef
        refs[name]={**actualRef,'gitBlob':tree[name][2],'mode':st.st_mode & 0o777}
    assert sum(v['bytes'] for v in refs.values())==239563156
    redManifest=BASE/'baseline-r1/binary-manifest.json'
    assert fs(redManifest)=='fc4a2baee1958c742d31d8272cc0a68bc25c50d4211000c00932edaeed8f0160'
"""
s=rep(s,anchor,addition,role)
s=rep(s,"'prior38ManifestSHA256':fs(prior)}","'prior38ManifestSHA256':fs(prior),'retainedRed38ManifestSHA256':fs(redManifest),'originalReferences':refs,'referenceCount':len(refs),'sourceFreezeSHA256':fs(freeze['path'])}",role)
assert funcs(old).keys()==funcs(s).keys() and [k for k in funcs(old) if funcs(old)[k]!=funcs(s)[k]]==['snapshots']
stageSHA=sha(s.encode());stageBytes=len(s.encode());assert stageBytes<64*1024
oldSSH=(OLD/'original-reference-launch-copy-r1-ssh.py').read_text();assert sha(oldSSH.encode())=='118b4ec3869ec690e4706062f961e232cfd26ba0e82d9a81681bba9b09b39a8f'
ssh=oldSSH;role='ssh'
for a,b in [
 ('One finite create-only copy of frozen original-reference launch files; no native, cache or Git mutation.','One finite create-only copy of frozen candidate10 launch files; no native, cache or Git mutation.'),
 ('pdf-numbered-root-reference-launch-copy-r1','pdf-numbered-root-candidate-launch-copy-r2'),
 ('original-reference-launch-copy-r1.py',PHASE+'.py'),
 ('original-reference-launch-copy-r1-payload.json',PHASE+'-payload.json'),
 ("STAGE_SHA='62dd2f6c14f2a3e65d17b71a1216dab0449c8ebb306ac92677dd43d1ce8177ec'","STAGE_SHA='"+stageSHA+"'"),
 ("PAYLOAD_SHA='e96d36516a6a214004b60846a6a52b444452f666d24a23a538b7f84aac6587a5'","PAYLOAD_SHA='"+sha(payloadText.encode())+"'"),
 ("'referenceSource':'0434644ea14d526e5e4583237deaa2022a9332f9'","'referenceSource':'"+SOURCE+"'"),
 ('assert REFERENCE.stat().st_size==24778','assert REFERENCE.stat().st_size=='+str(stageBytes)),
 ('assert PAYLOAD.stat().st_size==75175','assert PAYLOAD.stat().st_size=='+str(len(payloadText.encode())))]:ssh=rep(ssh,a,b,role)
assert funcs(ssh)==funcs(oldSSH) and len(funcs(ssh))==9
metadata={}
def emit(name,text):
 b=text.encode();
 if name.endswith('.py'):ast.parse(b)
 with (OUT/name).open('xb') as f:f.write(b)
 metadata[name]={'bytes':len(b),'sha256':sha(b)}
emit(PHASE+'.py',s);emit(PHASE+'-payload.json',payloadText);emit(PHASE+'-ssh.py',ssh)
proof={'schema':'pinkha-candidate10-launch-copy-source-proposal/1','status':'SOURCE_ONLY_NOT_EXECUTED','nativeInvocations':0,'cacheAccess':False,'GitMutation':False,
 'nativeSource':SOURCE,'qualifiedRoot':ROOT,'publicNativeControls':PUBLIC,'packageInputs':294,'referenceCount':71,'referenceBytes':239563156,
 'sourceAllocation':{'diskBytes':160*1024**2,'memoryBytes':256*1024**2},'bounds':{'sourceSeconds':300,'transportSeconds':340},
 'functions':{'totalSource':18,'unchangedSource':17,'onlyChangedSource':['snapshots'],'unchangedSSH':9},
 'referenceRoots':referenceRootCounts,'priorUnexecutedDraft':{'stageSHA256':'79a5ff42d0d6b8d0511cf8276c819b8f5b29b5aee40472de05f057e87ec88b33','finding':'One-directory ls-tree omitted the34 styled references and would refuse before mutation. R2 only adds that second exact input directory and distinct phase paths.'},
 'peerForecast':peers,'copies':expected,'originalHelper':'VERIFY_EXISTING_ONLY','baselineRed38':'MANIFEST_ONLY_PRESERVED',
 'currentReference38':'MANIFEST_ONLY_PRESERVED; ACTUAL_LIVE_AND_SEALED_MEMBERS_REQUIRED_BY_NATIVE_PREFLIGHT',
 'beforeAfter':'Root19/refs/pins, full294 input hashes/GitIDs,71 original refs fullbytes/hash/GitIDs/mode, actual freezeee78 and distinct two38 manifests',
 'files':metadata.copy(),'inverse':{}}
for role,before,after in [('stage',old,s),('ssh',oldSSH,ssh)]:
 v=after
 for c in reversed(changes[role]):
  assert v.count(c['new'])==c['count'];v=v.replace(c['new'],c['old'])
 assert v==before
 proof['inverse'][role]={'oldSHA256':sha(before.encode()),'newSHA256':sha(after.encode()),'fullInverseExact':True,'replacements':changes[role]}
 emit(role+'.diff',''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='accepted-'+role,tofile='candidate-copy-'+role)))
emit('proposal.json',json.dumps(proof,indent=2,sort_keys=True)+'\n')
emit('README.md','''# Candidate10 launch copy — source only

This unexecuted R2 successor to accepted62dd/118b creates only its own source-stage file and four frozen candidate10 launch files. Native/controller specification remains ee1c/68d3/fa8c/2b16. It preserves all18 original source functions except exact snapshot binding, and all9 strict-SSH functions. No native, resolver, cache, Git mutation, ref change, helper overwrite or evidence change is requested.

R1 remains preserved and unexecuted: its one-directory tree read omitted34 styled reference files and would refuse before mutation. R2 reads the two exact existing input directories (37 numbered +34 styled), with distinct phase/output/lease paths; the native tuple is unchanged.

Before and after it binds qualified Root ea0/19 exact status/refs/pins; actual candidate dd372/294 full source files; all71 immutable references239,563,156 bytes and exact Git IDs/mode; source freezeee78; original reference38af88 and separate red baseline38fc4a manifests. This copy phase deliberately claims only manifest custody for native binaries; actual live+sealed members are mandatory in the later native admission.

The grant required for this one finite copy remains separate from any candidate native grant. Temporary source allowance stays160MiB/256MiB,300/340s. Peer forecasts conservatively cover TaskStream2GiB/1.5GiB plus Engine source and retained Study576/1792MiB. All actual foreign owners/leases and canonical77ffe policy remain. Native sequencing remains TaskStream actual closure, then the separately admitted candidate10.

`proposal.json` includes all exact replacements/full inverses; the larger payload travels over the existing strict SSH file-backed stdin. It is not placed in an OS argument. No source or launch code is executed by this preparation.
''')
print(json.dumps({'directory':str(OUT),'files':metadata,'sourceFunctions':18,'changedFunctions':['snapshots'],'sshFunctionsUnchanged':9,'execution':'NONE'}))
