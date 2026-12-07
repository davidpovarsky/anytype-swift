from pathlib import Path
import ast,base64,difflib,hashlib,json
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a');D=B/'pdf-hebrew-punctuation-source-stage-r3/postflight-r1'
D.mkdir(exist_ok=True)
assert not any(p.name in {'source-success-observer.py','source-success-readback-ssh.py','derivation-r1.json'} for p in D.iterdir())
PARENT=B/'pdf-numbered-root-candidate-source-preparation-r1/postflight-r1'
op=PARENT/'source-success-observer.py';sp=PARENT/'source-success-readback-ssh.py'
o=op.read_text();s=sp.read_text()
H=lambda x:hashlib.sha256(x if isinstance(x,bytes) else x.encode()).hexdigest()
assert H(o)=='bd23634fcc10b0f5a8221ee498604d8bfc19d7b830e0ed83c98b492e1145548d'
assert H(s)=='e9836cee27da20e8810c80330ebe0ccf434ab1bde846e2ae5cf6cd5dac49d29a'
R3=D.parent
transport=json.loads((R3/'hebrew-punctuation-source-stage-r3-transport.json').read_bytes())
assert H((R3/'hebrew-punctuation-source-stage-r3-transport.json').read_bytes())=='b95ec11b0e5d8e84f98e7ffc42fadd5bbf001c55a279c0333e9aa2b26ad7ffa7'
expected=transport['remoteSourceResult']
assert expected['status']=='SOURCE_FROZEN_PUBLISHED_COMMIT' and expected['controllerExit']==0
ops=[]
def change(old,new,count=1):
 global o
 assert o.count(old)==count,(old[:100],o.count(old),count)
 ops.append({'old':old,'new':new,'count':count});o=o.replace(old,new)
change("BASELINE=BASE/'baseline';REPO=BASE/'candidate-with-original-references'","BASELINE=BASE/'baseline';REPO=BASE/'hebrew-punctuation-baseline'\nACCEPTED_CANDIDATE=BASE/'candidate-with-original-references'\nBASELINE_HEAD='27759903b7abe28c75f732c30aea1fcfbc585099'")
for old,new,c in [
 ('coordination/numbered-root-candidate-source-stage-r1','coordination/hebrew-punctuation-source-stage-r3',5),
 ('coordination/numbered-root-candidate-source-r1-independent-closure.json','coordination/hebrew-punctuation-source-r3-independent-closure.json',1),
 ('coordination/numbered-root-candidate-source-freeze-r1.json','coordination/hebrew-punctuation-source-freeze-r3.json',1),
 ('pinkha-next-numbered-root-255b921a-candidate-reference-source-r1.json','pinkha-next-pdf-255b921a-hebrew-punctuation-source-r3.json',2),
 ('coordination/candidate-reference-source-mutation.lock','coordination/hebrew-punctuation-source-mutation.lock',1),
 ('pinkha-numbered-root-candidate-source-success-closure/1','pinkha-hebrew-punctuation-source-success-closure/1',1),
 ('pinkha-numbered-root-candidate-source-freeze/1','pinkha-hebrew-punctuation-source-freeze/1',1)]:
 change(old,new,c)
node=next(x for x in ast.parse(o).body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='EXPECTED' for t in x.targets))
change(ast.get_source_segment(o,node),'EXPECTED='+repr(expected))
change("assert r['status']=='SOURCE_NORMAL_MERGE_PUBLISHED' and r['newSource']==EXPECTED['newSource']\nassert r['mergeParents']==['e8ed840919ead3bd7b2cfe3e6f5b6c69aca93e84','ea0e5a6933b84704b931cc100fdf966cc6fe8d07']\nassert r['parents']==[r['mergeHead']] and r['newSource']!=r['mergeHead']",
"assert r['status']=='SOURCE_FROZEN_PUBLISHED_COMMIT' and r['newSource']==EXPECTED['newSource']=='546644d4984b371a4fe528d1060e59468e67bf81'\nassert r['parents']==['cdd66b2399dc5e9ffb65f2e96e4cf5f4a6cf1011']\nassert r['expectedRoot']==r['rootBefore']['head']==r['parents'][0]\nassert r['publicRefMutation'] is False and r['publicBefore']==r['publicAfter']\nassert r['acceptedCandidateBefore']==r['acceptedCandidateAfter']")
change("for path,digest in [(STAGE,'bb82180fcaf5a82ed542648d35f7bcd7a87e6db807e9c329c50c9c28bf217fda'),(SPEC,'74538cb61bc8340089839cee409e50a749f03ad9645dd4d5e258760df7e01186'),(INPUTS,'7886ae55196c4d8b60cbc371fdae9045e598b34fcbc72c05e56a454aa2c5a046')]:assert fs(path)==digest",
"for path,digest in [(STAGE,'384c2b715d529f9c3dbfd321eabd36601126219e91aa8e82f70f54f476f7439e'),(SPEC,'e0eee8b0df1c3fad2d893e0c421c005d7234ee2d632198cc33b345e1508931b6'),(INPUTS,'42e2277392bd568a74912f083bdcb93a99ca21320889a0369e51588d647fcb6e')]:assert fs(path)==digest\nspec=json.loads(SPEC.read_bytes())")
change("assert lease['sourceStatus']=='SOURCE_NORMAL_MERGE_PUBLISHED' and lease['workspace']==str(REPO)","assert lease['sourceStatus']=='SOURCE_FROZEN_PUBLISHED_COMMIT' and lease['workspace']==str(REPO)")
change("'rootSnapshotBeforeAfterExact':True,'baselineSnapshotBeforeAfterExact':True,'originalReferenceSnapshotBeforeAfterExact':True,",
"'rootSnapshotBeforeAfterExact':True,'baselineSnapshotBeforeAfterExact':True,'originalReferenceSnapshotBeforeAfterExact':True,'acceptedCandidateSnapshotBeforeAfterExact':True,'binaryCustodyScope':'MANIFEST_ONLY; actual live/sealed member preflight remains mandatory before native',")
change(" for repo,manifest in [(REPO,r['sourceManifest']),(BASELINE,r['baselinePackageBefore']),(ORIGINAL_REFERENCE,r['originalReferenceBefore']['package'])]:",
" assert git('rev-parse','HEAD',where=ACCEPTED_CANDIDATE).decode().strip()=='dd3724011258f5a8a748fee179ef511d71ecee02'\n assert git('status','--porcelain=v1','-z','--untracked-files=all',where=ACCEPTED_CANDIDATE)==b''\n for repo,manifest in [(REPO,r['sourceManifest']),(BASELINE,r['baselinePackageBefore']),(ORIGINAL_REFERENCE,r['originalReferenceBefore']['package']),(ACCEPTED_CANDIDATE,r['acceptedCandidateBefore']['package'])]:")
change(" assert counts[str(BASELINE)]==289 and counts[str(REPO)]==r['sourceCount'] and counts[str(ORIGINAL_REFERENCE)]==292",
" assert counts[str(BASELINE)]==289 and counts[str(REPO)]==r['sourceCount']==297 and counts[str(ORIGINAL_REFERENCE)]==292 and counts[str(ACCEPTED_CANDIDATE)]==294\n assert snapshot(ROOT,root=True)==r['rootBefore'] and snapshot(BASELINE)==r['baselineBefore']\n assert h(base64.b64decode(r['rootBefore']['status'],validate=True))=='3852ef91bbcba5f1bd20479010c7911185a6e10cac5f31082696dc3c819e79b3'\n for repo,prior in [(ORIGINAL_REFERENCE,r['originalReferenceBefore']),(ACCEPTED_CANDIDATE,r['acceptedCandidateBefore'])]:\n  assert git('for-each-ref','--format=%(refname) %(objectname)',where=repo).decode()==prior['refs']\n  index=P(git('rev-parse','--path-format=absolute','--git-path','index',where=repo).decode().strip())\n  config=P(git('rev-parse','--path-format=absolute','--git-common-dir',where=repo).decode().strip())/'config'\n  assert fs(index)==prior['indexSHA256'] and fs(config)==prior['configSHA256']\n proof.update(currentRootAndBaselineSnapshotsExact=True,currentOriginalReferenceAndAcceptedCandidateGitMetadataExact=True,exactSparseBaselineAbsences=24)")
change(" assert set(r['addedOriginalReferences'])=={name for name,row in refs.items() if not row['alreadyTracked']} and len(r['addedOriginalReferences'])==37",
" assert set(r['verifiedTrackedReferences'])==set(refs) and sum(not row['alreadyTracked'] for row in refs.values())==37")
change("  for path in (REPO/safe_rel(name),original):","  for path in (REPO/safe_rel(name),original,ACCEPTED_CANDIDATE/safe_rel(name)):")
change(" freeze={'schema':'pinkha-hebrew-punctuation-source-freeze/1','qualifiedRoot':r['mergeParents'][1],'parents':r['parents'],'mergeHead':r['mergeHead'],'mergeParents':r['mergeParents'],",
" freeze={'schema':'pinkha-hebrew-punctuation-source-freeze/1','qualifiedRoot':r['parents'][0],'parents':r['parents'],")
stage=(R3/'hebrew-punctuation-source-stage-r3.py').read_text()
snapshotNode=next(x for x in ast.parse(stage).body if isinstance(x,ast.FunctionDef) and x.name=='snapshot')
snapshot=ast.get_source_segment(stage,snapshotNode)
change('raw=SOURCE.read_bytes();',snapshot+'\n\nraw=SOURCE.read_bytes();')
# Bind the exact qualified Root status scalar from the already-pinned stage source.
expectedStatus=__import__('re').search(r"h\(base64\.b64decode\(rootBefore\['status'\]\)\)==('(?:[0-9a-f]{64})')",stage)
if expectedStatus is not None:
 assert expectedStatus.group(1)==repr('3852ef91bbcba5f1bd20479010c7911185a6e10cac5f31082696dc3c819e79b3')
ast.parse(o)
back=o
for q in reversed(ops):
 assert back.count(q['new'])==q['count'],q['new'][:100]
 back=back.replace(q['new'],q['old'])
assert back==op.read_text()
origdefs={x.name:ast.get_source_segment(op.read_text(),x) for x in ast.parse(op.read_text()).body if isinstance(x,(ast.FunctionDef,ast.ClassDef))}
newdefs={x.name:ast.get_source_segment(o,x) for x in ast.parse(o).body if isinstance(x,(ast.FunctionDef,ast.ClassDef))}
assert all(newdefs[n]==v for n,v in origdefs.items())
with (D/'source-success-observer.py').open('x') as f:f.write(o)
sshops=[]
def ss(old,new,count=1):
 global s
 assert s.count(old)==count,(old[:100],s.count(old),count)
 sshops.append({'old':old,'new':new,'count':count});s=s.replace(old,new)
ss(str(PARENT),str(D))
ss('pinkha-numbered-root-candidate-source-success-readback-transport/1','pinkha-hebrew-punctuation-source-success-readback-transport/1')
node=next(x for x in ast.parse(s).body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='REMOTE_B64' for t in x.targets))
ss(ast.get_source_segment(s,node),'REMOTE_B64='+repr(base64.b64encode(o.encode()).decode()))
ss("REMOTE_SHA='bd23634fcc10b0f5a8221ee498604d8bfc19d7b830e0ed83c98b492e1145548d'","REMOTE_SHA="+repr(H(o)))
ss("assert len(raw)==1967025 and hashlib.sha256(raw).hexdigest()=='2057ad909740e3c350fd598d5f8e09a90328ae2f02a8b4c93ea27f56ef2005cd'",
"assert len(raw)==2269705 and hashlib.sha256(raw).hexdigest()=='8c1275b6e11fe879b4f1110ff2d201a73a753d74f3cdff83b605df58c389e027'")
ss("frozen['source']=='dd3724011258f5a8a748fee179ef511d71ecee02' and frozen['packageTrackedInputCount']==294",
"frozen['source']=='546644d4984b371a4fe528d1060e59468e67bf81' and frozen['packageTrackedInputCount']==297")
ss('candidate-source-stage-r1-raw-receipt.json','punctuation-source-stage-r3-raw-receipt.json',2)
ss('candidate-source-stage-r1-independent-closure.json','punctuation-source-stage-r3-independent-closure.json')
ss('candidate-source-freeze-r1.json','punctuation-source-freeze-r3.json')
ast.parse(s);back=s
for q in reversed(sshops):
 assert back.count(q['new'])==q['count'],q['new'][:100]
 back=back.replace(q['new'],q['old'])
assert back==sp.read_text()
od={x.name:ast.get_source_segment(sp.read_text(),x) for x in ast.parse(sp.read_text()).body if isinstance(x,ast.FunctionDef)}
nd={x.name:ast.get_source_segment(s,x) for x in ast.parse(s).body if isinstance(x,ast.FunctionDef)}
assert od==nd
with (D/'source-success-readback-ssh.py').open('x') as f:f.write(s)
deriv={'schema':'pinkha-punctuation-source-closure-derivation/1','sourceOnly':True,'executed':False,'parentObserver':{'path':str(op),'bytes':op.stat().st_size,'sha256':H(op.read_bytes())},'parentSSH':{'path':str(sp),'bytes':sp.stat().st_size,'sha256':H(sp.read_bytes())},'observer':{'path':str(D/'source-success-observer.py'),'bytes':len(o.encode()),'sha256':H(o)},'ssh':{'path':str(D/'source-success-readback-ssh.py'),'bytes':len(s.encode()),'sha256':H(s)},'observerInverse':ops,'sshInverse':sshops,'parentObserverDefinitionsByteExact':sorted(origdefs),'parentSSHDefinitionsByteExact':sorted(od),'addedSnapshotFunctionExactFrom':{'path':str(R3/'hebrew-punctuation-source-stage-r3.py'),'sha256':H(stage),'functionSHA256':H(snapshot)},'actualExpected':expected,'nativeInvocations':0,'bounds':{'remoteSeconds':60,'sshSeconds':95,'memoryBytes':256*1024**2},'scope':'Read-only independent source/71 references/protected metadata/process/lease/lock proof; binary members still deferred to genuine native preflight.'}
for name,data in [('derivation-r1.json',(json.dumps(deriv,indent=2,sort_keys=True)+'\n').encode()),('observer.diff',''.join(difflib.unified_diff(op.read_text().splitlines(True),o.splitlines(True),fromfile=str(op),tofile='source-success-observer.py')).encode()),('ssh.diff',''.join(difflib.unified_diff(sp.read_text().splitlines(True),s.splitlines(True),fromfile=str(sp),tofile='source-success-readback-ssh.py')).encode())]:
 with (D/name).open('xb') as f:f.write(data)
print(json.dumps({'directory':str(D),'files':[{'name':p.name,'bytes':p.stat().st_size,'sha256':H(p.read_bytes())}for p in sorted(D.iterdir()) if p.is_file()],'observerDefinitionCount':len(origdefs),'sshDefinitionCount':len(od),'observerSubstitutions':len(ops),'sshSubstitutions':len(sshops)}))
