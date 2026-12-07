#!/usr/bin/env python3
"""Prepare only the separately reviewed candidate10 sources; never execute native/SSH."""
import ast, copy, difflib, hashlib, json, pathlib, re
P = pathlib.Path
HERE = P(__file__).resolve().parent
OLD = HERE / 'original-reference-native-plan-r1'
INPUT = HERE / 'candidate-native10-inputs'
OUT = HERE / 'numbered-candidate-native10-plan-r1'
OUT.mkdir(exist_ok=False)
MAC = '/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a'
GCP = '/mnt/development/projects/evidence/pinkha-next-255b921a'
SOURCE = 'dd3724011258f5a8a748fee179ef511d71ecee02'
ORIGINAL = '0434644ea14d526e5e4583237deaa2022a9332f9'
PHASE = 'candidate-numbered-root-r1'
WRITER = 'b670d1d99478e73280ef4247380abc44255bed4ed35fe2af24ddb5ca7ed08ae1'
CONTEXT = '743682c59393dca9a0e0e58b1cc9a6fe62fb83b7bc9ec3c7955cb4c281a2ac2c'
ORACLE = '70a6183b05b8b9605ee6755094865cfdcf787a206c739ae9a5ef92831de13402'
MIB = 1024**2
def sha(data): return hashlib.sha256(data).hexdigest()
def load(p): return json.loads(p.read_text())
def dump(v): return json.dumps(v, indent=2, sort_keys=True) + '\n'
def emit(name, content):
    b = content.encode(); (OUT/name).write_bytes(b)
    return {'bytes':len(b),'sha256':sha(b)}
def functions(s):
    lines=s.splitlines(keepends=True)
    return [(n.name,''.join(lines[n.lineno-1:n.end_lineno])) for n in ast.walk(ast.parse(s))
            if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
changes={}
def replace(s, old, new, label):
    assert old != new and s.count(old)>0, (label,old[:100],s.count(old))
    changes.setdefault(label,[]).append({'old':old,'new':new,'count':s.count(old)})
    return s.replace(old,new)
originals={n:(OLD/n).read_text() for n in [
 'original-numbered-root-reference-controller-r1.py','original-context-reference-r1-spec.json',
 'run-original-context-reference-r1.py','original-context-reference-r1-remote.py',
 'original-context-reference-r1-strict-ssh.py']}
assert sha(originals['original-numbered-root-reference-controller-r1.py'].encode())=='a09d9629435394b1017d30a143153c397fb03fc8daf3fccce29f1a0712b099bc'
baseSpec=json.loads(originals['original-context-reference-r1-spec.json']); spec=copy.deepcopy(baseSpec)
freeze=load(INPUT/'candidate-source-freeze-r1.json')
assert freeze['source']==SOURCE and freeze['packageTrackedInputCount']==294
assert freeze['referenceCount']==71 and freeze['referenceBytes']==239563156
mapping=load(INPUT/'candidate-reference-materialization-map.json')
assert mapping['count']==71 and mapping['bytes']==239563156
assert len(mapping['files'])==71 and sum(x['bytes'] for x in mapping['files'].values())==239563156
assert sha((INPUT/'candidate-reference-materialization-map.json').read_bytes())=='7677ffc511cf6053be42e7e20092fd0374c7be1a52c776b57ef15cc2693df1b6'
actual=load(INPUT/'original-reference-result-controller.json')
assert sha((INPUT/'original-reference-result-controller.json').read_bytes())=='cbfc5dc56516ddeab3a8fd8712d556d6c37b310dc129360f027bde69a8c4addc'
assert actual['source']==ORIGINAL and actual['nativeAcceptance'] is True
assert actual['binary']['members']==38 and len(actual['artifactFiles'])==37
assert sum(x['bytes'] for x in actual['artifactFiles'].values())==131937072
referencePrefix='docs/validation/20261206-next-pdf-long-numbered-root-footnote/'
for name,row in actual['artifactFiles'].items():
    got=mapping['files'][referencePrefix+name]
    assert all(got[k]==row[k] for k in ['bytes','sha256','mode'])
assert sum(not x['alreadyTracked'] for x in mapping['files'].values())==37
pairs=[
 ('PinkhaPDFLongNumberedRootFootnoteTests','testOriginalLongSingleDigitRootPreservesGeneratedPrefixAndLinks'),
 ('PinkhaPDFLongNumberedRootFootnoteTests','testOriginalLongTwoDigitRootPreservesGeneratedPrefixAndLinks'),
 ('PinkhaPDFNumberedRootContextTests','testBoundedGeneratedRootsMatchImmutableOriginalContextAndPainting'),
 ('PinkhaPDFNumberedRootContextTests','testUnprovedGeneratedRootPrefixesAndContinuationContextsRemainExcluded'),
 ('PinkhaPDFLongStyledFootnoteTests','testOriginalLongStyledDescendantFootnoteExportsWithImageAndReciprocalLinks'),
 ('PinkhaPDFLongStyledFootnoteTests','testOriginalLongStyledTableInsideFootnoteExportsCanonicalRowsAndImages'),
 ('PinkhaPDFLongStyledFootnoteTests','testBoundedOriginalStyledFootnotesMatchOriginalGlyphsAndNativePainting'),
 ('PinkhaPDFLongStyledParagraphTests','testUnprovedFontAndDecorationContextsRemainExcluded'),
 ('PinkhaPDFLongBodyParagraphTests','testUnprovedBodyProfilesAndSourceContextsRemainExcluded'),
 ('PinkhaPDFBoundedParagraphTests','testUnprovedContextsNeverSelectBoundedParagraphLayout')]
public=load(INPUT/'public-protected-source-records.json')
for cls,method in pairs:
    rec=public['Modules/PinkhaKit/Tests/PinkhaKitTests/'+cls+'.swift']
    assert sha(rec['content'].encode())==rec['expectedSHA256']
    assert len(re.findall(r'func '+method+r'\(',rec['content']))==1
assert len({x[1] for x in pairs})==10
spec.update(source=SOURCE, repository=MAC+'/candidate-with-original-references', phase=PHASE,
 writerSHA256=WRITER, contextFixtureSHA256=CONTEXT, sourceFreeze=freeze,
 originalReferenceCaptureOnly=False, captureOriginalNumberedRootOracle=False,
 classes=list(dict.fromkeys(x[0] for x in pairs)), methods=[x[1] for x in pairs],
 filter='|'.join('/'.join(x) for x in pairs),
 additionalInputFiles={k:{'bytes':v['bytes'],'sha256':v['sha256']} for k,v in mapping['files'].items()},
 additionalInputGitBlobs={k:v['gitBlob'] for k,v in mapping['files'].items()},
 retainedOriginalNumberedBaseline=copy.deepcopy(baseSpec['previous']),
 sourceFreezeFile={'path':MAC+'/coordination/numbered-root-candidate-source-freeze-r1.json',
                  'bytes':2467,'sha256':'ee78defc583ba480c661f3c3ea0765d42c8ce908e6afe0c6608eafd273946563'},
 frozenSourceReceiptSHA256='2057ad909740e3c350fd598d5f8e09a90328ae2f02a8b4c93ea27f56ef2005cd',
 originalNumberedOracle={'path':referencePrefix+'numbered-root-original-oracle.json','bytes':1866,'sha256':ORACLE,
   'referenceFiles':37,'referenceBytes':131937072,'nativeBitmapFiles':32,
   'originalSource':ORIGINAL,'originalWriterSHA256':actual['writerSHA256'],
   'originalContextFixtureSHA256':actual['contextFixtureSHA256']},
 qualifiedSourceDisposition={'path':GCP+'/pdf-numbered-root-candidate-source-preparation-r1/root-candidate-source-actual-disposition-r1.json',
   'bytes':2873,'sha256':'452ba5a7761f26e65e6ec0f3caab56da41d01fb0a6db2be1ad057054ebbbd540'},
 methodPairs=[{'class':c,'method':m} for c,m in pairs],
 acceptanceBoundary='Candidate10 only if all exact methods actually pass with unchanged sources, dependency, references and owned closure. No full PDF copy/color/App/dynamic-reserve claim. Original red baseline2/8 remains immutable; no capture method selected.',
 executionStatus='SOURCE_ONLY_NATIVE_NOT_ALLOCATED')
spec['peers'][1].update(diskBytes=2112*MIB,memoryBytes=1792*MIB,reason='Conservative announced TaskStream proposal2GiB disk/1.5GiB RAM plus Engine source64MiB/256MiB; not a claim of actual native dispatch. Root sequences its actual baseline before this candidate. Exact canonical live overlap deduction remains unchanged; all foreign owners retained.')
spec['peers'][2].update(diskBytes=576*MIB,memoryBytes=1792*MIB,reason='Conservative retained Study native+source footprint576MiB/1792MiB; actual Study native closed with remaining success custody at preparation. This is a conservative forecast, not a running-phase claim. Exact canonical peer overlap accounting remains unchanged.')
packet=MAC+'/delivery/pinkha-pdf-numbered-root-original-reference-r1-20261207.tar.gz'
spec['previous']={
 'source':ORIGINAL,'receipt':MAC+'/original-context-reference-r1/result-controller.json',
 'receiptSHA256':'cbfc5dc56516ddeab3a8fd8712d556d6c37b310dc129360f027bde69a8c4addc',
 'closedPacket':packet,'closedPacketSHA256':'14173ef544b95aaa55973169009b056dd591be369ed18f440fe38a98d3bccf92',
 'completePacket':packet,'completePacketSHA256':'14173ef544b95aaa55973169009b056dd591be369ed18f440fe38a98d3bccf92',
 'reconciliation':MAC+'/coordination/original-context-reference-r1-outer.json',
 'reconciliationSHA256':'c0cea5a4a8af8a6597769073f0b32655d67a8cd0479139839298b3798fd9d662',
 'independentClosure':MAC+'/coordination/original-context-reference-r1-full-custody-independent-closure.json',
 'independentClosureSHA256':'0fa4d2b1e85fc5ad4295a308537f29ba19bde0ec69899f50da0a4f239780c016',
 'nativeIndependentClosure':MAC+'/coordination/original-context-reference-r1-independent-closure.json',
 'nativeIndependentClosureSHA256':'d7780f7178e3fc674599a696389ecc5abf32cceb4c7d7feb9323f855dd445c3a',
 'archiveManifest':MAC+'/delivery/pinkha-pdf-numbered-root-original-reference-r1-manifest.json',
 'archiveManifestSHA256':'2fdfdcfe958bd360c07e5b120bde89a3ed5efb88f81922a331a3df322bc34193',
 'sealResult':MAC+'/coordination/original-context-reference-r1-full-seal-result.json',
 'sealResultSHA256':'4612c458023124979912d0ec69b48327d9260446e5dc251438209431a5c04a89',
 'bundle':actual['binary']['sealed'],'liveBinary':actual['binary']['original'],
 'manifest':MAC+'/original-context-reference-r1/binary-manifest.json',
 'manifestSHA256':actual['binary']['manifestSHA256'],'members':38,'actualMethods':1,
 'passedMethods':1,'failedMethods':0,'assertionFailures':0,'unexpectedFailures':0,
 'artifacts':MAC+'/original-context-reference-r1/artifacts','artifactFiles':37,'artifactBytes':131937072,
 'captureMethod':'testCaptureImmutableOriginalNumberedRootOracle',
 'methodAcceptanceIsReferenceOnly':True}
scope='Exactly ten candidate numbered-root and unchanged styled-footnote/context controls on source dd372, Writer b670. Full original PinkhaKit/fc4; all71 immutable original references (37 numbered/32 bitmaps and34 styled/23 bitmaps), old26 and styled25 controls retained. Original baseline2/8 remains red; prior043 reference1PASS is the actual current38 bundle. No capture method/environment, no copy/color/App/full-PDF/dynamic first-note acceptance.'
controller=originals['original-numbered-root-reference-controller-r1.py']; label='controller'
controller=replace(controller,'One separately admitted finite ORIGINAL numbered-root context capture; no candidate/product acceptance.','One separately admitted finite numbered-root candidate10 comparison; all original references immutable.',label)
oldScope="Exactly one finite original numbered-root reference capture on unchanged Writer fa657. Four genuine prefix shapes and two fixed component geometries; full original PinkhaKit/fc4. Explicit whole-context option stays inside the guarded test method only. Original baseline2/8 remains red; no candidate, copy/color/App, full-PDF or dynamic first-note acceptance."
controller=replace(controller,oldScope,scope,label)
controller=replace(controller,"'originalReferenceCaptureOnly':True","'originalReferenceCaptureOnly':False",label)
controller=replace(controller,"assert spec['contextFixtureSHA256']=='3c93085c44b68e8468d33b70bd18a998ad5d7f9374bcbc8ad91ade6e2031c5ab'","assert spec['contextFixtureSHA256']=='"+CONTEXT+"'",label)
controller=replace(controller,"assert spec['writerSHA256']=='fa65771d932849f2d17dec2388672b03b12f793a20a704d3c8e30b57c7140e79'","assert spec['writerSHA256']=='"+WRITER+"'",label)
begin="   previousMethods=['testOriginalLongSingleDigitRootPreservesGeneratedPrefixAndLinks','testOriginalLongTwoDigitRootPreservesGeneratedPrefixAndLinks']\n"
end="   assert sha(pathlib.Path(previous['closedPacket']))==previous['closedPacketSHA256']\n"
a=controller.index(begin);b=controller.index(end,a)
priorBlock=controller[a:b]
newPrior="""   previousMethods=['testCaptureImmutableOriginalNumberedRootOracle']
   assert prior['source']=='0434644ea14d526e5e4583237deaa2022a9332f9'
   assert prior['nativeAcceptance'] is True and prior['resolveExit']==0 and prior['testExit']==0
   assert prior['originalReferenceCaptureOnly'] is True and prior['productAcceptance']=='NOT_ASSERTED'
   assert prior['startedMethods']==prior['passedMethods']==previousMethods and prior['failedMethods']==[]
   assert prior['nativeCaseSummaries']==[['1','0','0'],['1','0','0'],['1','0','0']]
   assert prior['inputCount']==292 and prior['dependencyCount']==417 and prior['binary']['members']==38
   assert len(prior['artifactFiles'])==37 and sum(v['bytes'] for v in prior['artifactFiles'].values())==131937072
   assert sum(name.endswith('.rgba.deflate') for name in prior['artifactFiles'])==32
   assert bundleManifest(pathlib.Path(previous['artifacts']))==prior['artifactFiles']
   assert sha(pathlib.Path(previous['nativeIndependentClosure']))==previous['nativeIndependentClosureSHA256']
"""
controller=replace(controller,priorBlock,newPrior,label)
oldEnd="   write(work/'previous-cache-custody.json',previous)\n"
redBlock="""   write(work/'previous-cache-custody.json',previous)
   # Historical red baseline stays sealed and separately labelled; its older
   # binary is never substituted for the actual latest reference live bundle.
   red=spec['retainedOriginalNumberedBaseline']
   assert red['source']=='27759903b7abe28c75f732c30aea1fcfbc585099'
   for key,hashKey in [('receipt','receiptSHA256'),('closedPacket','closedPacketSHA256'),
       ('completePacket','completePacketSHA256'),('reconciliation','reconciliationSHA256'),
       ('independentClosure','independentClosureSHA256'),('archiveManifest','archiveManifestSHA256'),
       ('sealResult','sealResultSHA256'),('manifest','manifestSHA256')]:
    assert sha(pathlib.Path(red[key]))==red[hashKey]
   redResult=json.loads(pathlib.Path(red['receipt']).read_text())
   redMethods=['testOriginalLongSingleDigitRootPreservesGeneratedPrefixAndLinks','testOriginalLongTwoDigitRootPreservesGeneratedPrefixAndLinks']
   assert redResult['source']==red['source'] and redResult['nativeAcceptance'] is False
   assert redResult['ownedClosureVerified'] and redResult['inputsStable'] and redResult['dependencyStable']
   assert redResult['resolveExit']==0 and redResult['testExit']==1
   assert redResult['startedMethods']==redResult['failedMethods']==redMethods and redResult['passedMethods']==[]
   assert redResult['nativeCaseSummaries']==[['2','8','0'],['2','8','0'],['2','8','0']]
   assert redResult['inputCount']==289 and redResult['dependencyCount']==417 and redResult['binary']['members']==38
   assert len(redResult['artifactFiles'])==24
   assert sum(n.endswith('-short.pdf') for n in redResult['artifactFiles'])==8
   assert sum(n.endswith('-short-fidelity.json') for n in redResult['artifactFiles'])==8
   assert sum(n.endswith('-long-error.json') for n in redResult['artifactFiles'])==8
   assert bundleManifest(pathlib.Path(red['bundle']))==json.loads(pathlib.Path(red['manifest']).read_text())
   assert bundleManifest(pathlib.Path(red['receipt']).parent/'artifacts')==redResult['artifactFiles']
   write(work/'retained-original-red-baseline.json',red)
"""
controller=replace(controller,oldEnd,redBlock,label)
start="  before=packageManifest();write(work/'inputs-before.json',before)\n"
stop="  assert sha(repo/'Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFLongStyledParagraphTests.swift')"
a=controller.index(start);b=controller.index(stop,a);oldInputs=controller[a:b]
newInputs="""  before=packageManifest();write(work/'inputs-before.json',before)
  assert len(before)==spec['sourceFreeze']['packageTrackedInputCount']==294
  frozenReceipt=pathlib.Path(spec['sourceFreeze']['receipt'])
  assert sha(frozenReceipt)==spec['frozenSourceReceiptSHA256']
  frozenSource=json.loads(frozenReceipt.read_text())
  assert frozenSource['newSource']==spec['source'] and frozenSource['sourceCount']==294
  assert before=={n:{'bytes':v['bytes'],'sha256':v['sha256']} for n,v in frozenSource['sourceManifest'].items()}
  additionalExpected=spec.get('additionalInputFiles',{})
  assert len(additionalExpected)==71 and sum(v['bytes'] for v in additionalExpected.values())==239563156
  assert additionalExpected=={n:{'bytes':v['bytes'],'sha256':v['sha256']} for n,v in frozenSource['referenceInputs'].items()}
  assert spec['additionalInputGitBlobs']=={n:v['gitBlob'] for n,v in frozenSource['referenceInputs'].items()}
  oracle=spec['originalNumberedOracle']
  assert oracle['sha256']=='70a6183b05b8b9605ee6755094865cfdcf787a206c739ae9a5ef92831de13402'
  assert additionalExpected[oracle['path']]=={'bytes':1866,'sha256':oracle['sha256']}
  assert not any(spec.get(key,False) for key in ['captureOriginalStyledOracle','captureOriginalFootnoteOracle','captureOriginalBodyOracle','captureOriginalNumberedRootOracle'])
  assert not any(key.startswith('PINKHA_CAPTURE_') for key in os.environ), 'Capture environment forbidden in candidate comparison'
  expectedPairs=__PAIRS__
  assert spec['classes']==list(dict.fromkeys(c for c,m in expectedPairs))
  assert spec['methods']==[m for c,m in expectedPairs]
  assert spec['filter']=='|'.join(c+'/'+m for c,m in expectedPairs)
""".replace('__PAIRS__',repr(pairs))
controller=replace(controller,oldInputs,newInputs,label)
controller=replace(controller,"  additionalBefore=additionalManifest();write(work/'additional-inputs-before.json',additionalBefore)\n","  additionalBefore=additionalManifest();write(work/'additional-inputs-before.json',additionalBefore)\n  assert {n:v['gitBlob'] for n,v in additionalBefore.items()}==spec['additionalInputGitBlobs']\n",label)
controller=replace(controller,"  env=dict(os.environ,DEVELOPER_DIR=str(developer),PINKHA_AUTHORING_ARTIFACTS=str(work/'artifacts'),\n           PINKHA_CAPTURE_NUMBERED_ROOT_ORACLE='20261206')","  env=dict(os.environ,DEVELOPER_DIR=str(developer),PINKHA_AUTHORING_ARTIFACTS=str(work/'artifacts'))",label)
assert functions(controller)==functions(originals['original-numbered-root-reference-controller-r1.py'])
controllerName='numbered-root-candidate-controller-r1.py'
controllerMeta=emit(controllerName,controller)
specName=PHASE+'-spec.json';specText=dump(spec);specMeta=emit(specName,specText)
wrapper=originals['run-original-context-reference-r1.py'];label='wrapper'
for old,new in [('original-context-reference-r1',PHASE),(ORIGINAL,SOURCE),('==292','==294'),
 ('7493524bf56350981133eed11726e5a0ae682bb57ec172b286340dd5ec098844',specMeta['sha256']),
 ('original-numbered-root-reference-controller-r1.py',controllerName),
 ('a09d9629435394b1017d30a143153c397fb03fc8daf3fccce29f1a0712b099bc',controllerMeta['sha256'])]:
    wrapper=replace(wrapper,old,new,label)
wrapper=replace(wrapper,"freeze=spec['sourceFreeze']\n","freezeFile=spec['sourceFreezeFile']\nfreezePath=pathlib.Path(freezeFile['path'])\nassert freezePath.stat().st_size==freezeFile['bytes'] and hashlib.sha256(freezePath.read_bytes()).hexdigest()==freezeFile['sha256']\nfreeze=spec['sourceFreeze']\nassert json.loads(freezePath.read_text())==freeze\n",label)
wrapper=replace(wrapper,"assert sourceStage['parents']==freeze['parents']\n","assert sourceStage['parents']==freeze['parents']\nassert sourceStage['mergeHead']==freeze['mergeHead'] and sourceStage['mergeParents']==freeze['mergeParents']\nassert sourceStage['referenceCount']==freeze['referenceCount']==71 and sourceStage['referenceBytes']==freeze['referenceBytes']==239563156\n",label)
wrapper=replace(wrapper,"r,controllerOwnership=ownedController(['/usr/bin/python3',str(controller),json.dumps(spec)])","specArgument=json.dumps(spec)\nassert len(specArgument.encode())<112*1024, 'Bounded original controller argv contract exceeded'\nr,controllerOwnership=ownedController(['/usr/bin/python3',str(controller),specArgument])",label)
assert functions(wrapper)==functions(originals['run-original-context-reference-r1.py'])
wrapperName='run-'+PHASE+'.py';wrapperMeta=emit(wrapperName,wrapper)
remote=originals['original-context-reference-r1-remote.py'];label='remote'
for old,new in [(ORIGINAL,SOURCE),('original-context-reference-r1',PHASE),
 ('original-numbered-root-reference-controller-r1.py',controllerName),
 ('b9bd4576f27561a78cb74f9d95cd9cb62853f5cb895d5265cb03f3c575af330a',wrapperMeta['sha256']),
 ('7493524bf56350981133eed11726e5a0ae682bb57ec172b286340dd5ec098844',specMeta['sha256']),
 ('a09d9629435394b1017d30a143153c397fb03fc8daf3fccce29f1a0712b099bc',controllerMeta['sha256']),
 ("BASE/'original-context-reference'","BASE/'candidate-with-original-references'")]:
    remote=replace(remote,old,new,label)
remoteName=PHASE+'-remote.py';remoteMeta=emit(remoteName,remote)
ssh=originals['original-context-reference-r1-strict-ssh.py'];label='ssh'
for old,new in [(ORIGINAL,SOURCE),('original-context-reference-r1',PHASE),
 ('87de0a0d1f0d30e2e449194ef07e0d019ef36aad1318d5c4a8771d52edc8af33',remoteMeta['sha256']),
 ('REMOTE_BYTES=12505','REMOTE_BYTES='+str(remoteMeta['bytes'])),
 ('7493524bf56350981133eed11726e5a0ae682bb57ec172b286340dd5ec098844',specMeta['sha256']),
 ('b9bd4576f27561a78cb74f9d95cd9cb62853f5cb895d5265cb03f3c575af330a',wrapperMeta['sha256'])]:
    ssh=replace(ssh,old,new,label)
assert functions(ssh)==functions(originals['original-context-reference-r1-strict-ssh.py'])
sshName=PHASE+'-strict-ssh.py';sshMeta=emit(sshName,ssh)
assert len(json.dumps(spec).encode())<112*1024
argv=['/usr/bin/python3',MAC+'/coordination/'+controllerName,json.dumps(spec)]
assert len(json.dumps(argv).encode())<128*1024
outputs={'controller':(controllerName,controller),'wrapper':(wrapperName,wrapper),'remote':(remoteName,remote),'ssh':(sshName,ssh)}
oldNames={'controller':'original-numbered-root-reference-controller-r1.py','wrapper':'run-original-context-reference-r1.py','remote':'original-context-reference-r1-remote.py','ssh':'original-context-reference-r1-strict-ssh.py'}
inverseProof={}
for label,(name,s) in outputs.items():
    ast.parse(s)
    inverse=s
    for row in reversed(changes[label]):
        assert inverse.count(row['new'])==row['count'],(label,row['new'][:60],inverse.count(row['new']),row['count'])
        inverse=inverse.replace(row['new'],row['old'])
    assert inverse==originals[oldNames[label]],label
    diff=''.join(difflib.unified_diff(originals[oldNames[label]].splitlines(True),s.splitlines(True),fromfile='accepted/'+oldNames[label],tofile='candidate/'+name))
    emit(label+'-binding.diff',diff)
    inverseProof[label]={'oldName':oldNames[label],'newName':name,'oldSHA256':sha(inverse.encode()),'newSHA256':sha(s.encode()),'fullInverseExact':True,'replacements':changes[label]}
specDiff=''.join(difflib.unified_diff(originals['original-context-reference-r1-spec.json'].splitlines(True),specText.splitlines(True),fromfile='accepted/original-context-reference-r1-spec.json',tofile='candidate/'+specName))
emit('spec-binding.diff',specDiff)
inverseProof['spec']={'oldSHA256':sha(originals['original-context-reference-r1-spec.json'].encode()),'newSHA256':specMeta['sha256'],
 'oldText':originals['original-context-reference-r1-spec.json'],'changedTopLevelKeys':sorted(k for k in spec.keys()|baseSpec.keys() if spec.get(k)!=baseSpec.get(k)),
 'retainedOriginalNumberedBaselineEqualsPriorPrevious':spec['retainedOriginalNumberedBaseline']==baseSpec['previous']}
metas={controllerName:controllerMeta,specName:specMeta,wrapperName:wrapperMeta,remoteName:remoteMeta,sshName:sshMeta}
derivation={'schema':'pinkha-numbered-candidate10-native-source-derivation/1','source':SOURCE,'execution':'SOURCE_ONLY_NOT_EXECUTED',
 'baseReferenceController':'a09d9629435394b1017d30a143153c397fb03fc8daf3fccce29f1a0712b099bc',
 'files':metas,'inverse':inverseProof,'functionsUnchanged':{'controller':len(functions(controller)),'wrapper':len(functions(wrapper)),'ssh':len(functions(ssh))},
 'remoteFunctions':{'total':len(functions(remote)),'onlyBindingChanged':['reconcile'],'allLifecycleSourceUnchanged':True},
 'specArgumentBytes':len(json.dumps(spec).encode()),'samePIDEnvelopeArgumentBytes':len(json.dumps(argv).encode()),
 'methodCount':10,'classCount':len(spec['classes']),'referenceCount':71,'referenceBytes':239563156,
 'originalReferenceCurrentLiveBundle':{'source':ORIGINAL,'manifestSHA256':actual['binary']['manifestSHA256'],'members':38},
 'redBaselinePreservedSeparately':spec['retainedOriginalNumberedBaseline'],'capturesFalse':True,
 'noNativeOrSourceOrCacheExecution':True,'nativeAllocationRequired':True}
for (oldName,oldBody),(newName,newBody) in zip(functions(originals['original-context-reference-r1-remote.py']),functions(remote)):
    assert oldName==newName
    if oldName!='reconcile': assert oldBody==newBody,(oldName,newName)
emit('native-bindings.json',dump(derivation))
emit('candidate-source-freeze-r1.json',(INPUT/'candidate-source-freeze-r1.json').read_text())
emit('README.md',f'''# Numbered-root candidate10: source-only native plan

This tuple is prepared for review and has not been allocated or executed. It consumes actual candidate source `{SOURCE}` /294 full PinkhaKit inputs, the original fc4 dependency /417 inputs, and all71 immutable original references /239,563,156 bytes. The source phase is actually closed; Root disposition452ba5 qualifies source preparation only.

The last live+sealed38 bundle is the original reference capture `{ORIGINAL}` /1PASS, manifestaf88, complete packet14173. Historical baseline277599 remains2FAIL/8 assertions with all8 short and8 refusal controls; its sealed38 is checked separately and never asserted equal to the newer live reference bundle. No oracle capture method or capture environment is allowed.

The exact10 methods are:\n\n'''+''.join('- `'+c+'/'+m+'`\n' for c,m in pairs)+f'''
Original two document methods and all old26/styled25 assertions remain byte-identical. The numbered context fixture only statically pins original oracle70a618; all37 numbered references/32 bitmaps and34 prior styled references/23 bitmaps are required before/after and copied in full. Zero RGBA tolerance,1e-6 original origins and0.05 document geometry remain unchanged. The generated root admission candidate b670 and fixture743682 are frozen; this plan changes no product/test code.

The cooperative controller18 functions, wrapper4 functions and SSH9 functions are byte-exact to the actual original capture tuple. Remote supervisor lifecycle remains byte-exact; only source/phase/workspace/hash bindings change. Existing flag-only cancellation, masked Popen registration and retirement,35-second wrapper drainage,40-second supervisor grace,840/900-second remote limits and930-second strict SSH limit remain. Inner resolve180/test480, jobs1/no simulator, full original package/cache/Kit/header/owner/resource guards remain. Native1GiB disk/1.5GiB RAM is proposed only; source160MiB/256MiB and wrapper allocation stay separate. The conservative peer forecast covers Engine TaskStream proposal2112/1792MiB and retained Research576/1792MiB, with exact canonical live dedup; neither forecast claims an actual running phase.

Root sequences TaskStream's actual native and lease closure before any separate candidate10 grant. No native, resolver, cache, Mac source copy, reference mutation or qualification is performed by this preparation. The later copy and actual run each require the applicable Root authorization and fresh unchanged admission. Copy804/color69/full-PDF/dynamic first-note/App gates remain open.

`native-bindings.json` preserves all exact replacement rows and complete inverses to accepted a09/749/b9bd/87de/2d71, plus actual source bindings. Compact spec argv is {len(json.dumps(spec).encode())} bytes; its nested same-PID launch argv is {len(json.dumps(argv).encode())} bytes, each below the retained finite contract. Source metadata errors and all historical refusals remain untouched.
''')
print(json.dumps({'output':str(OUT),'files':metas,'derivation':{'bytes':(OUT/'native-bindings.json').stat().st_size,'sha256':sha((OUT/'native-bindings.json').read_bytes())},'methods':pairs,'functionsUnchanged':derivation['functionsUnchanged'],'argvBytes':derivation['specArgumentBytes'],'envelopeBytes':derivation['samePIDEnvelopeArgumentBytes']},sort_keys=True))
