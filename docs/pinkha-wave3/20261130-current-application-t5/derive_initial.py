#!/usr/bin/env python3
"""Whole-source derivation only; never import, parse or execute a candidate."""
from pathlib import Path
import copy
import difflib
import hashlib
import json
import re

HERE = Path(__file__).resolve().parent
LANE = HERE.parent
ACCOUNT = LANE / 'account-runtime-application-prepared1/after/Tools/PinkhaDualEngineRuntime/hosted_application_account_runtime'
COMMON = 'Tools/PinkhaDualEngineRuntime/hosted_application_components'
LEGACY = 'Tools/PinkhaDualEngineRuntime/hosted_t5'
PREFIX = 'Tools/PinkhaDualEngineRuntime/hosted_application_t5'
AFTER = HERE / 'after' / PREFIX
AFTER.mkdir(parents=True, exist_ok=True)

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'gitBlob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()

def write(name, raw):
    path = AFTER / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return pin(raw)

def replace(text, before, after):
    assert text.count(before) == 1, before[:150]
    return text.replace(before, after, 1)

def declaration(text, name):
    found = list(re.finditer(r'^(?:def|class) ' + re.escape(name) + r'[(:]', text, re.M))
    assert len(found) == 1, name
    later = re.search(r'^(?:def|class) ', text[found[0].end():], re.M)
    end = found[0].end() + later.start() if later else len(text)
    return text[found[0].start():end].rstrip('\n') + '\n'

def before(path, body):
    dest = HERE / 'before' / path
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(body)
    return body

legacy_files = {}
for name in ('run.py', 'profile.py', 't5_originals.py', 'publication.py', 'run_controls.py',
             'job_binding.py', 'activation.json', 'original_sources.json', 'custody_crypto.mjs',
             'recipient-public.pem'):
    path = LEGACY + '/' + name
    candidates = [LANE/'editor-application-audit1/current'/path, HERE/'current'/path, HERE/'originals'/path]
    selected = next(p for p in candidates if p.is_file())
    legacy_files[path] = pin(before(path, selected.read_bytes()))

old_manifest_raw = (HERE/'before'/LEGACY/'original_sources.json').read_bytes()
old_manifest = json.loads(old_manifest_raw)
current_manifest = copy.deepcopy(old_manifest)
lineage = {}
for name, original in old_manifest['files'].items():
    old = (HERE/'originals'/name).read_bytes()
    assert pin(old) == {k:original[k] for k in ('bytes','sha256','gitBlob')}, name
    current = (HERE/'current'/name).read_bytes() if (HERE/'current'/name).is_file() else old
    current_manifest['files'][name] = dict(original, **pin(current))
    if old != current:
        a, b = old.decode(), current.decode()
        operations=[]
        for tag,a0,a1,b0,b1 in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
            if tag != 'equal':
                operations.append({'beforeOffset':len(a[:a0].encode()),'beforeUTF8':a[a0:a1],
                  'afterOffset':len(b[:b0].encode()),'afterUTF8':b[b0:b1]})
        restored=current
        for op in reversed(operations):
            at=op['afterOffset']; new=op['afterUTF8'].encode()
            assert restored[at:at+len(new)]==new
            restored=restored[:at]+op['beforeUTF8'].encode()+restored[at+len(new):]
        assert restored==old
        lineage[name]={'before':pin(old),'after':pin(current),'operations':operations,
                       'wholeInverseToOriginal':True,'actualCompiledAfterimageRequired':True}
assert set(lineage)=={
 'Modules/PinkhaKit/Sources/PinkhaKit/Torah/T5NativeRelatedLookupCapability.swift',
 'PinkhaStage1Acceptance/Tests/PinkhaT5NativeAcceptanceUITests.swift'}
current_manifest['currentSourceLineage']={
 'schema':'pinkha-current-t5-whole-source-lineage-v1',
 'originalManifest':pin(old_manifest_raw),'selectedSourceBasis':'6dc7b34563acee0b6834e1589870bde57447a4a5',
 'changes':lineage,'currentSourcesCompiledWhole':True,'historicalTestsReplayed':False,
 'runtimeAcceptance':False,'remainingOriginalFilesUnchanged':13}
manifest_pin=write('original_sources.json',encoded(current_manifest))

# Preserve all original installation/runtime-binding/crypto/publication functions.
for name in ('t5_originals.py','publication.py'):
    text=(HERE/'before'/LEGACY/name).read_text()
    text=replace(text,'from profile import ','from t5_profile import ')
    write(name,text.encode())
for name in ('custody_crypto.mjs','recipient-public.pem'):
    write(name,(HERE/'before'/LEGACY/name).read_bytes())

parent_contract=json.loads((ACCOUNT/'source-contract.json').read_bytes())
for name,row in parent_contract['commonControlFiles'].items():
    raw=(LANE/'account-runtime-application-prepared1/before'/name).read_bytes()
    assert pin(raw)==row,name
    before(name,raw)
for name in ('account_context.py','run.py'):
    before('Tools/PinkhaDualEngineRuntime/hosted_application_account_runtime/'+name,(ACCOUNT/name).read_bytes())

method_list=[
 'AnytypeTests/TorahT5UIAcceptancePreparationTests/prepareFreshNativeUIFixture()',
 'PinkhaStage1AcceptanceUITests/PinkhaT5NativeAcceptanceUITests/testCurrentSpaceRowsAndExactBlockNavigation',
 'PinkhaStage1AcceptanceUITests/PinkhaT5NativeAcceptanceUITests/testAddNoteEditOpenUnlinkAndRetainAfterRelaunch',
 'PinkhaStage1AcceptanceUITests/PinkhaT5NativeAcceptanceUITests/testHebrewRelatedRowsLongTitlesAndReadOnlyNavigation',
 'AnytypeTests/TorahT5RemainingFreshnessTests/nativeQuoteMoveAndBlockDeletion()']
swift_paths=[
 'AnyTypeTests/Pinkha/TorahT5UIAcceptancePreparationTests.swift',
 'AnyTypeTests/Pinkha/TorahT5RuntimePairTests.swift',
 'PinkhaStage1Acceptance/Tests/PinkhaT5NativeAcceptanceUITests.swift']
scope={
 'lanes':['t5-native-ui','t5-remaining-freshness'],
 'laneScope':{'t5-native-ui':[4,5],'t5-remaining-freshness':[1,1]},
 'methods':5,'cases':6,'selectedTarget':'ORIGINAL_NATIVE_AND_STAGE1_UI',
 'deviceFamily':'ipad','appLanguage':'en-plus-original-he-r08','appearance':'original-light-and-dark',
 'currentNativeUIRequired':True,
 'requiredTestSources':{p:current_manifest['files'][p]['sha256'] for p in swift_paths},
 'originalSelectors':method_list,
 'originalRoute':LEGACY+'/run.py',
 'runtimeMethods':['FirstFailure','execute_lane'],
 'lifetimeSource':'Tools/PinkhaDualEngineRuntime/hosted_core13/run.py',
 'lifetimeMethods':['CommandAdmission','select_runtime','verify_created_device']}
core_path=scope['lifetimeSource']
core_raw=(LANE/'shared-application-adapter-prepared1/originals'/core_path).read_bytes()
before(core_path,core_raw)
legacy_files[core_path]=pin(core_raw)
scope['originalRuntimeDeclarations']={n:pin(declaration((HERE/'before'/LEGACY/'run.py').read_text(),n).encode()) for n in scope['runtimeMethods']}
scope['originalLifetimeDeclarations']={n:pin(declaration(core_raw.decode(),n).encode()) for n in scope['lifetimeMethods']}
process={
 'enumerationSeconds':180,'startupSeconds':120,'nativePerMethodSeconds':300,
 'originalUIBudgetModule':'Tools/PinkhaSimulatorGate/run_ui27.py',
 'singleNativeSupervisorSeconds':600,'coreUISupervisorSeconds':900,'singleR08SupervisorSeconds':600,
 'cryptoPreflightSeconds':120,'cryptoSealSeconds':120,'parallelTestingEnabled':False,
 'freshSimulatorAndAccountPerPlan':True,'originalMethodsUnchanged':True,
 'currentW2NotesBlockCompiledAndExecutedWithinOriginalMethod':True,
 'newSeparateWorkflowAndInputAdapter':True,'legacySameJobReceiptRewritten':False}
contract={
 'schema':'pinkha-current-application-t5-source-contract-v1','ready':False,
 'sourceProposal':'6dc7b34563acee0b6834e1589870bde57447a4a5',
 'commonPathsModified':False,'legacyPathsModified':False,'currentProductRefs':None,'runtimeTestsExecuted':0,
 'parentCommonManifest':parent_contract['parentCommonManifest'],
 'commonControlFiles':parent_contract['commonControlFiles'],
 'originalT5ProfileFiles':legacy_files,
 't5ControlFiles':[PREFIX+'/'+n for n in ('t5_context.py','t5_profile.py','t5_bridge.py','t5_originals.py',
    'publication.py','custody_crypto.mjs','recipient-public.pem','run.py','original_sources.json','source-contract.json')],
 'currentT5Manifest':manifest_pin,'currentFixtureFiles':current_manifest['files'],
 'scope':scope,'processContract':process,
 'compiledMembership':{'currentNative':64,'currentUI':10,'separateNativeUI':2},
 'historicalMethodsNotReplayed':{'historical36':True,'pending9':True},
 'excludedClaims':['physical device','VoiceOver','full Space reader','index freshness','current NativeUI runtime','release delivery'],
 'privacy':{'ciphertextRequired':True,'originalCryptoWhole':True,'recipientPublicOnly':True,
    'noRawAccountOrXCResultUpload':True,'originalDataDeleted':False,'restoreVerificationSeparate':True,
    'plaintextMaximumBytes':8*1024**3,'singleFileMaximumBytes':4*1024**3,'maximumPrivateFiles':65536,
    'manifestMaximumBytes':16*1024**2,'cryptoConcurrentReserveBytes':512*1024**2},
 'native49d':{'manifestSHA256':'49d16088d17372efa88a26c6415013e65fdc6dd8932331bf42c606fa81d73b35',
    'assemblyReceipt':{'gitBlob':'c2cc8af83c206d97113bd4ea372bc6b2a393c83f','bytes':354352,
      'sha256':'50c5c1ab53d41f666520796222fd2703009aef226a3c4e6d40d16205f8c3871d'},
    'runtimeGate':'heartRuntimeVersion == runtimeIdentity.heartVersion; fullAnyRuntimeVersion retained separately',
    'nativeRebuiltHere':False,'nativeAcceptanceReplayed':False}}
write('source-contract.json',encoded(contract))
(HERE/'source-data.json').write_bytes(encoded({'manifest':manifest_pin,'contract':contract,'legacyFiles':legacy_files}))
print(json.dumps({'currentT5Manifest':manifest_pin,'sourceFiles':len(current_manifest['files']),
                  'changedWholeFixtureFiles':len(lineage),'uniqueMethods':5,'executions':6,'runtime':False}))
