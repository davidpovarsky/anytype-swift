import pathlib,json,hashlib,ast,copy,re,datetime
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
P=B/'pdf-shared-documents-core18-native-preparation-r1'
E=B/'pdf-docx-original-property-order-native-preparation-r1'
G=E/'git-inputs-r1'
helper=B/'pdf-original-callout-native10-preparation-r1/author-original-source-stage-r1.py'
tree=ast.parse(helper.read_text())
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))],type_ignores=[]),'original-indexed-author-helpers','exec'))
ROLE=B/'current-native-role-dispositions-20261208-0724-r1/root-current-source-role-after-bookmark15-r6-qualified-r1.json'
assert desc(ROLE)['sha256']=='3a7e0cc00d515a39fff3a116dd54394b3f1f6b44db607bdcf36e3d2c710f3781'
AGENT='agent-8af61d3d52e94198b2d2a0e250635bbb';RUN='chat-f4487ab8e6b34c8dabbdda5d676e76ed'
BRANCH='codex/chatgpt-wave15-next-docx-property-order-native20-20261208'
parents=[P/'source-stage-template-r1/source-full-package-freeze-r1.py',P/'source-stage-template-r1/source-full-package-freeze-r1-body.py',P/'source-stage-template-r1/launch-source-full-package-freeze-r1.py']
assert desc(parents[0])['sha256']=='67ce0eb13f78c4a928a52c43c515df98a32a8ac72b2d73fd0349d0426063d09a'
protected=[desc(p) for p in parents+[ROLE,helper,E/'root-message-original-source-allocation-r1.json']]
cfgNode=next(n for n in ast.parse(parents[0].read_text()).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='CFG' for t in n.targets))
originalCFG=json.loads(ast.literal_eval(cfgNode.value.args[0]))
contracts=json.loads((G/'complete-six-original-docx-contracts-r1.json').read_bytes())
scoped=[
'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaDocumentExportSnapshot.swift',
'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaDOCXExport.swift',
'Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaDOCXCalloutExportTests.swift',
'Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaDOCXPropertyOrderingTests.swift',
'Anytype/Sources/Pinkha/Authoring/Native/PinkhaNativeExportSnapshot.swift',
'Anytype/Sources/Pinkha/Authoring/Native/PinkhaNativeExportTextColor.swift',
'Anytype/Sources/Pinkha/Authoring/Native/PinkhaNativeImageExportCapture.swift']
phases={'baseline':'49030cddaa025a06b8bdab859d8b47a6a1a24708','candidate':'b27db2a5a0d45ee0822afc4ec23538b638730b0b'}
chains=[];profiles=[];groups=[]
for phase,source in phases.items():
 target=E/phase/'source-stage-template-r1';assert not target.exists()
 label='docx-property-order20-'+phase
 mp=G/(phase+'-original-full-package-git-map-r1.json');mapping=json.loads(mp.read_bytes())
 assert mapping['source']==source and mapping['wholePackageBlobs']==301 and mapping['totalTrackedInputs']==304
 cfg=copy.deepcopy(originalCFG)
 cfg.update(allocationSHA='UNBOUND_ORIGINAL_DOCX20_'+phase.upper()+'_SOURCE_STAGE_GRANT',apps=scoped[4:],branch=BRANCH,claim='1221303547326484',
 gitOnlyMapSHA256=desc(mp)['sha256'],localBranch='codex/chatgpt-wave15-'+label+'-mac1-r1',source=source,trackedInputs=mapping['trackedInputs'])
 cfg['expected']={}
 for name in scoped:
  p=G/phase/name;d=desc(p);row=next(x for x in mapping['trackedInputs'] if x['path']==name)
  assert row['bytes']==d['bytes'] and row['oid']==d['gitBlob']
  cfg['expected'][name]={k:d[k] for k in ['bytes','sha256','gitBlob']};protected.append(d)
 cfg['contracts']={x['path']:{k:x[k] for k in ['bytes','sha256','gitBlob','ref']} for x in contracts['rows'] if x['phase']==phase}
 assert len(cfg['contracts'])==6 and cfg['sourceBudget']==64*1024**2 and cfg['memoryBudget']==256*1024**2
 peers=[
 {'agent_id':'agent-47d24eb4e77347f6a89ad79ed46edd17','owner':'Root source256/256 under current3a7e0cc0; Native0','disk':256*1024**2,'memory':256*1024**2},
 {'agent_id':'agent-e5f3e53795564c35a8d9e0db3f7368b4','owner':'Engine source64/256 under current3a7e0cc0; ended Bookmark R6 Native forecast retired, physical originals retained','disk':64*1024**2,'memory':256*1024**2},
 {'agent_id':'agent-30674a23edc04dc3b3771c6d255c64dd','owner':'Research source64/256 under current3a7e0cc0; Native0 and original product/cache ownership retained','disk':64*1024**2,'memory':256*1024**2},
 {'agent_id':AGENT,'owner':'Own PDF source remainder96MiB/0MiB; this stage64/256 is inside total160/256 once. Native0; no additional allocation.','disk':96*1024**2,'memory':0}]
 a=Derivative(parents[0]);oldLine=a.original.splitlines()[cfgNode.lineno-1]
 oldPeers=a.original[a.original.index(' peers='):a.original.index('\n for peer in peers:',a.original.index(' peers='))]
 a.replace(oldLine,'CFG=json.loads('+repr(json.dumps(cfg,sort_keys=True,separators=(',',':')))+')',1)
 a.replace(oldPeers,' peers='+repr(peers),1)
 a.replace('shared-documents-core18',label)
 a.replace('SharedDocuments Core18 candidate','DOCX20 '+phase)
 a.replace('len(manifest)==302','len(manifest)==304',1)
 assert functions(a.original)==functions(a.text) and len(functions(a.text))==8
 body=Derivative(parents[1]);body.replace('shared-documents-core18',label);body.replace('SharedDocuments Core18 candidate','DOCX20 '+phase);body.replace('len(manifest)==302','len(manifest)==304',1)
 assert body.text in a.text
 ast.parse(a.text)
 rc=a.write(target/'source-full-package-freeze-r1.py')
 bc=body.write(target/'source-full-package-freeze-r1-body.py',parse=False)
 launcher=Derivative(parents[2]);launcher.replace(str(parents[2].parent),str(target),1)
 launcher.replace(desc(parents[0])['sha256'],rc['candidate']['sha256'],1)
 launcher.replace('shared-documents-core18',label)
 launcher.replace('9585573de71ff804c0f8ac39e442761c23e2340a',source,1)
 assert functions(launcher.original)==functions(launcher.text) and len(functions(launcher.text))==4
 lc=launcher.write(target/'launch-source-full-package-freeze-r1.py')
 profile={'schema':'pinkha-original-docx20-source-stage-profile/1','phase':phase,'source':source,'sourceStage':rc['candidate'],'body':bc['candidate'],'launcher':lc['candidate'],
 'sourceAuthority':desc(E/'root-message-original-source-allocation-r1.json'),'actualSourceStageAuthority':'UNBOUND','Native':False,'sourceOnly':True,
 'sourceCount':304,'sourceBytes':mapping['totalLiteralBytes'],'wholePackageInputs':301,'originalAppGrammarInputs':3,'scope':cfg['expected'],'contracts':cfg['contracts'],'sourceMap':desc(mp),
 'currentRoleAuthority':desc(ROLE),'currentOwnTotalMiB':[160,256],'sourceStageWithinOwnTotalMiB':[64,256],'continuingOwnRemainderMiB':[96,0],
 'resourceFormulasAndCanonicalGuardsUnchanged':True,'originalLimitsSeconds':[150,180,210],'proposedSentinelSeconds':240,
 'all8StageAnd4TransportFunctionsByteExact':True,'parentExcerptOriginalOwnershipRetained':True,
 'parentRequiredAtFutureGrant':{'path':'/Users/m1/builds/pinkha-next-255b921a/excerpt-find','source':'307b962d3c1e3dcd0543b8fdbd61b6147735f366','pinSHA256':'43761d81cbb40922b4534c493581725fd0966f3ec7c15b903eb50cb1f8ced189','freshActualRead':'NOT_PERFORMED'},
 'routeChoice':'Original proven Mac1 cold whole-package source proposal only; no Mac2 or original cache ownership inferred.',
 'classification':'Own source and hash descriptors only; actual raw lease inventories and foreign ownership remain private.'}
 pp=dump(target/'source-stage-profile-r1.json',profile)
 chains.extend([rc,bc,lc]);profiles.append({'phase':phase,'profile':pp,'source':source,'stage':rc['candidate'],'launcher':lc['candidate']})
 groups.append({'phase':phase,'stage8':sorted(functions(a.text)),'transport4':sorted(functions(launcher.text)),'allFunctionsByteExact':True})
for row in protected:assert desc(pathlib.Path(row['path']))==row
pd=dump(E/'whole-original-docx20-source-stage-inverse-r1.json',{'schema':'pinkha-original-docx20-stage-whole-inverses/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'chains':chains,'profiles':profiles,'functionGroups':groups,'protectedOriginals':protected,'allProtectedUnchanged':True,'sourceExecution':'GCP source construction only; no stage/Mac/Native'})
print(json.dumps({'proof':pd,'profiles':profiles,'functions':groups,'Native':False}))
