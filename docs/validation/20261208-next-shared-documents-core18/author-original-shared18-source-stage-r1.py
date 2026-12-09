import pathlib,json,hashlib,ast,copy,re,datetime
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
P=B/'pdf-original-callout-native10-preparation-r1'
C=P/'candidate'
E=B/'pdf-shared-documents-core18-native-preparation-r1'
G=E/'git-inputs-r1'
helperTree=ast.parse((P/'author-original-source-stage-r1.py').read_text())
exec(compile(ast.Module(body=[n for n in helperTree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))],type_ignores=[]),'original-indexed-author-helpers','exec'))
ROLE=B/'current-native-role-dispositions-20261208-0724-r1/root-current-source-only-role-floor-after-bookmark-r3-callout-candidate-r1.json'
assert desc(ROLE)['sha256']=='f97c625809d973d9781a3a81f3d746fc1459a5955cb9b66b3b918b5fe235c21e'
AGENT='agent-8af61d3d52e94198b2d2a0e250635bbb'
RUN='chat-f4487ab8e6b34c8dabbdda5d676e76ed'
SOURCE='9585573de71ff804c0f8ac39e442761c23e2340a'
LABEL='shared-documents-core18'
BRANCH='codex/chatgpt-wave15-next-shared-documents-core18-20261208'
D=E/'source-stage-template-r1'
assert not D.exists()
parents=[C/'source-stage-bound-r1/source-full-package-freeze-r1.py',C/'source-stage-bound-r1/source-full-package-freeze-r1-body.py',C/'source-stage-bound-r1/launch-source-full-package-freeze-r1.py']
expected=['fd804da2729c33d4e40d215365595c7536afe0d3cb596055df1bb38fd66ce77b','0df99040982f6ecb7f558ffbd68e29a8eabb408daf86a834f4d29b8e02e53c81','486f7fd1b794b402a0da77fde690239862d454e5ecd7a293f4266bb53c855b16']
for p,h in zip(parents,expected):assert desc(p)['sha256']==h
protected=[desc(p) for p in parents+[ROLE,P/'author-original-source-stage-r1.py']]
mappingPath=G/'candidate-original-full-package-git-map-r1.json'
mapping=json.loads(mappingPath.read_bytes())
assert desc(mappingPath)['sha256']=='cbf9096c65f04e83913bd827786df6614fbb71b20d6167e3e0cd5e5e29d99b6d'
assert mapping['source']==SOURCE and mapping['totalTrackedInputs']==302 and mapping['wholePackageBlobs']==299 and mapping['totalLiteralBytes']==3670768
contractPath=G/'complete-six-original-shared-contracts-r1.json'
contracts=json.loads(contractPath.read_bytes())
assert len(contracts['rows'])==6
scope=[
 'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchSharedDocuments.swift',
 'Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSharedDocumentsTests.swift',
 'Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSharedDocumentsRetryTests.swift',
 'Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchSharedDocumentsView.swift',
 'Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceModel.swift',
 'Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceView.swift']
a=Derivative(parents[0])
nodes=ast.parse(a.original).body
cfgNode=next(n for n in nodes if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='CFG' for t in n.targets))
cfg=json.loads(ast.literal_eval(cfgNode.value.args[0]))
oldCFGLine=a.original.splitlines()[cfgNode.lineno-1]
cfg.update(allocationSHA='UNBOUND_ORIGINAL_SHARED_DOCUMENTS_CORE18_SOURCE_STAGE_GRANT',apps=scope[3:],branch=BRANCH,claim='1221293779665760',
 gitOnlyMapSHA256=desc(mappingPath)['sha256'],localBranch='codex/chatgpt-wave15-shared-documents-core18-mac1-r1',source=SOURCE,trackedInputs=mapping['trackedInputs'])
cfg['expected']={}
for name in scope:
 p=G/SOURCE/name;b=p.read_bytes();d=desc(p);row=next(x for x in mapping['trackedInputs'] if x['path']==name)
 assert row['bytes']==len(b) and row['oid']==d['gitBlob']
 cfg['expected'][name]={'bytes':len(b),'sha256':d['sha256'],'gitBlob':d['gitBlob']}
 protected.append(d)
cfg['contracts']={x['path']:{k:x[k] for k in ['bytes','sha256','gitBlob','ref']} for x in contracts['rows']}
assert cfg['sourceBudget']==64*1024**2 and cfg['memoryBudget']==256*1024**2
peers=[
 {'agent_id':'agent-47d24eb4e77347f6a89ad79ed46edd17','owner':'Root source256/256 under current f97c6258; Native0','disk':256*1024**2,'memory':256*1024**2},
 {'agent_id':'agent-e5f3e53795564c35a8d9e0db3f7368b4','owner':'Engine source64/256 under current f97c6258; ended native forecasts retired, physical originals retained','disk':64*1024**2,'memory':256*1024**2},
 {'agent_id':'agent-30674a23edc04dc3b3771c6d255c64dd','owner':'Research source64/256 under current f97c6258; Native0 and original product/cache ownership retained','disk':64*1024**2,'memory':256*1024**2},
 {'agent_id':AGENT,'owner':'Own PDF continuing source remainder96MiB/0MiB; this original stage64/256 is inside total160/256 once; no extra allocation','disk':96*1024**2,'memory':0}]
oldPeers=a.original[a.original.index(' peers='):a.original.index('\n for peer in peers:',a.original.index(' peers='))]
a.replace(oldCFGLine,'CFG=json.loads('+repr(json.dumps(cfg,sort_keys=True,separators=(',',':')))+')',1)
a.replace(oldPeers,' peers='+repr(peers),1)
a.replace('callout10-candidate',LABEL)
a.replace('Callout10 candidate','SharedDocuments Core18 candidate')
assert functions(a.original)==functions(a.text) and len(functions(a.text))==8
body=Derivative(parents[1]);body.replace('callout10-candidate',LABEL)
if 'Callout10 candidate' in body.text:body.replace('Callout10 candidate','SharedDocuments Core18 candidate')
assert body.text in a.text
# Validate every derivative before committing any new runtime source.
ast.parse(a.text)
rc=a.write(D/'source-full-package-freeze-r1.py')
bc=body.write(D/'source-full-package-freeze-r1-body.py',parse=False)
launcher=Derivative(parents[2]);launcher.replace(str(parents[2].parent),str(D),1)
launcher.replace(expected[0],rc['candidate']['sha256'],1)
launcher.replace('callout10-candidate',LABEL)
launcher.replace('b77cf4eecfd4e21b0fe6d501a974def950fea6bc',SOURCE,1)
assert functions(launcher.original)==functions(launcher.text) and len(functions(launcher.text))==4
lc=launcher.write(D/'launch-source-full-package-freeze-r1.py')
profile={'schema':'pinkha-original-shared-documents-core18-source-stage-profile/1','source':SOURCE,'sourceStage':rc['candidate'],'body':bc['candidate'],'launcher':lc['candidate'],
 'sourceAuthority':desc(E/'root-message-original-source-allocation-r1.json'),'actualSourceStageAuthority':'UNBOUND','Native':False,'App':False,'sourceOnly':True,
 'sourceCount':302,'sourceBytes':3670768,'wholePackageInputs':299,'originalAppGrammarInputs':3,'scope':cfg['expected'],'contracts':cfg['contracts'],'sourceMap':desc(mappingPath),
 'currentRoleAuthority':desc(ROLE),'currentOwnTotalMiB':[160,256],'sourceStageWithinOwnTotalMiB':[64,256],'continuingOwnRemainderMiB':[96,0],
 'resourceFormulasAndCanonicalGuardsUnchanged':True,'originalLimitsSeconds':[150,180,210],'proposedSentinelSeconds':240,
 'all8StageAnd4TransportFunctionsByteExact':True,'parentExcerptOriginalOwnershipRetained':True,
 'parentRequiredAtFutureGrant':{'path':'/Users/m1/builds/pinkha-next-255b921a/excerpt-find','source':'307b962d3c1e3dcd0543b8fdbd61b6147735f366','pinSHA256':'43761d81cbb40922b4534c493581725fd0966f3ec7c15b903eb50cb1f8ced189','freshActualRead':'NOT_PERFORMED'},
 'routeChoice':'Original proven Mac1 cold whole-package route only as source proposal. Mac2 current parent/dependency/harness ownership has not been established; neither host is allocated by this document.',
 'historicalNative8':'Research original warm worktree/cache remains owned and is not reused, modified or declared released. Candidate contains all original8 plus new10 exact methods.',
 'classification':'Own source and hash descriptors only; actual raw lease inventories and foreign ownership remain private.'}
pp=dump(D/'source-stage-profile-r1.json',profile)
for v in protected:assert desc(pathlib.Path(v['path']))==v,v['path']
proof={'schema':'pinkha-shared-documents-core18-original-source-stage-inverses/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'sourceOwner':AGENT,'run':RUN,'profile':pp,'chains':[rc,bc,lc],'protectedOriginals':protected,'allProtectedOriginalsUnchanged':True,
 'functionGroups':[{'kind':'stage','count':8,'names':sorted(functions(a.text)),'fullBodiesByteExact':True},{'kind':'transport','count':4,'names':sorted(functions(launcher.text)),'fullBodiesByteExact':True}],
 'sourceExecution':'GCP source construction and complete byte inverses only; no Mac/SSH/stage/Native.'}
pd=dump(E/'whole-original-shared18-source-stage-inverse-r1.json',proof)
print(json.dumps({'profile':pp,'proof':pd,'stage':rc['candidate'],'body':bc['candidate'],'launcher':lc['candidate'],'functions':[8,4],'currentRole':desc(ROLE),'Mac':False,'Native':False}))
