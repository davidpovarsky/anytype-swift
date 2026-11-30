from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent / 'hosted-mini8/offline12-control1/run_pure_boundaries.py'
OUT = ROOT.parent / 'receiver-scoped-transport-offline6-control1'
OUT.mkdir(mode=0o700)
old = BASE.read_text()
s = old
ops = []


def replace(before, after):
    global s
    assert s.count(before) == 1, before[:100]
    ops.append({'before': before, 'after': after, 'count': 1})
    s = s.replace(before, after, 1)


def identity(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'gitBlob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


plan_raw = (ROOT / 'validation-plan.json').read_bytes()
plan = json.loads(plan_raw)
methods = plan['methods']
pins = {row['path'].removeprefix('Tools/PinkhaHostedMiniApps/'): {k: row[k] for k in ('bytes', 'sha256', 'gitBlob')}
        for row in plan['exactSourceInputs']}
frozen = {name: str(ROOT / ('originals/' + name if name == 'hosted_context.py'
    else 'after/Tools/PinkhaHostedMiniApps/' + name)) for name in pins}
replace('One local, same-process invocation of twelve newly authored hosted boundaries.',
        'One local, same-process invocation of six newly authored scoped transport boundaries.')
start = s.index("ROOT = Path('")
end = s.index('POLICY = ', start)
replace(s[start:end], "ROOT = Path('/workspace/scratch/ae335eba85e3/miniapps_otzaria/receiver-scoped-transport-offline6-actual1')\n" +
        'FROZEN = ' + repr(frozen) + '\n' + 'PLAN = Path(' + repr(str(ROOT / 'validation-plan.json')) + ')\n' +
        'PLAN_PIN = ' + repr(identity(plan_raw)) + '\nPINS = ' + repr(pins) + '\nMETHODS = ' + repr(methods) + '\n')
replace("POLICY = {'wallSeconds':60, 'cpuSeconds':15, 'addressSpaceBytes':256*1024**2,\n          'fileBytes':16*1024**2, 'ownedBytes':16*1024**2, 'maximumOwnedEntries':512,\n          'freshFreeBytes':1024**3+128*1024**2+16*1024**2,\n          'liveFreeBytes':1024**3+128*1024**2,\n          'expectedMethods':12, 'candidateChildren':0, 'networkOperations':0}",
        "POLICY = {'wallSeconds':30, 'cpuSeconds':20, 'addressSpaceBytes':256*1024**2,\n          'fileBytes':8*1024**2, 'ownedBytes':16*1024**2, 'maximumOwnedEntries':512,\n          'freshFreeBytes':1024**3+128*1024**2+16*1024**2,\n          'liveFreeBytes':1024**3+128*1024**2, 'openFiles':64,\n          'expectedMethods':6, 'candidateChildren':0, 'networkOperations':0}")
replace("'schema':'pinkha-hosted-miniapps-offline-twelve-actual-v1'", "'schema':'pinkha-scoped-transport-offline-six-actual-v1'")
replace("'fixtureScope':'Twelve new pure hosted-boundary fixtures only; no Darwin, original journeys, network, product or native acceptance.'",
        "'fixtureScope':'Six new pure capability/expiry/origin/refusal fixtures only; no real secrets, downloads, Darwin, original journeys or product acceptance.'")
replace("require(selected_plan['newMethods']==METHODS and selected_plan['newMethodCount']==12,\n                'Exact sealed twelve-method validation plan')",
        "require(selected_plan['methods']==METHODS and len(METHODS)==6,\n                'Exact sealed six-method validation plan')")
replace("resource.setrlimit(resource.RLIMIT_CORE,(0,0))", "resource.setrlimit(resource.RLIMIT_CORE,(0,0))\n        resource.setrlimit(resource.RLIMIT_NOFILE,(POLICY['openFiles'],POLICY['openFiles']))")
replace("row,raw=original(FROZEN/name,pin);before[name]=row", "row,raw=original(Path(FROZEN[name]),pin);before[name]=row")
replace("os.environ['PINKHA_HOSTED_MINIAPPS_TEST_ROOT']=str(ROOT/'tmp')", "os.environ['PINKHA_TRANSPORT_SOURCE_ROOT']=str(ROOT/'source')")
replace("test_path=ROOT/'source/tests/test_hosted_miniapps_boundaries.py'", "test_path=ROOT/'source/tests/test_scoped_artifact_capability.py'")
replace("classes=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='HostedBoundaryTests']",
        "classes=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='ScopedArtifactCapabilityBoundaries']")
replace("require(declared==METHODS,'Exact twelve-method source membership')", "require(declared==METHODS,'Exact six-method source membership')")
replace("spec=importlib.util.spec_from_file_location('test_hosted_miniapps_boundaries',test_path)",
        "spec=importlib.util.spec_from_file_location('test_scoped_artifact_capability',test_path)")
replace("suite=unittest.TestSuite(module.HostedBoundaryTests(name) for name in METHODS)",
        "suite=unittest.TestSuite(module.ScopedArtifactCapabilityBoundaries(name) for name in METHODS)")
replace("expected_ids=['test_hosted_miniapps_boundaries.HostedBoundaryTests.'+n for n in METHODS]",
        "expected_ids=['test_scoped_artifact_capability.ScopedArtifactCapabilityBoundaries.'+n for n in METHODS]")
replace("require(actual.testsRun==12 and actual.wasSuccessful() and not actual.skipped\n                and not actual.expectedFailures and not actual.unexpectedSuccesses,'All twelve actual new boundaries must pass')",
        "require(actual.testsRun==6 and actual.wasSuccessful() and not actual.skipped\n                and not actual.expectedFailures and not actual.unexpectedSuccesses,'All six actual new boundaries must pass')")
replace("and [e['id'] for e in EVENTS if e['event']=='passed']==expected_ids,'Exact twelve complete terminal events')",
        "and [e['id'] for e in EVENTS if e['event']=='passed']==expected_ids,'Exact six complete terminal events')")
replace("receipt['status']='PASS_TWELVE_NEW_PURE_HOSTED_BOUNDARIES_ONLY';code=0",
        "receipt['status']='PASS_SIX_NEW_PURE_SCOPED_TRANSPORT_BOUNDARIES_ONLY';code=0")
replace("after={name:original(FROZEN/name,pin)[0] for name,pin in PINS.items()}",
        "after={name:original(Path(FROZEN[name]),pin)[0] for name,pin in PINS.items()}")
value = old
for op in ops:
    assert value.count(op['before']) == 1
    value = value.replace(op['before'], op['after'], 1)
assert value == s
for op in reversed(ops):
    assert value.count(op['after']) == 1
    value = value.replace(op['after'], op['before'], 1)
assert value == old
with (OUT / 'run_pure_boundaries.before.py').open('x') as stream: stream.write(old)
with (OUT / 'run_pure_boundaries.py').open('x') as stream: stream.write(s)
inverse = {'schema':'pinkha-scoped-transport-six-owner-whole-inverse-v1',
           'before':identity(old.encode()),'after':identity(s.encode()),'operations':ops,
           'wholeForwardReverse':True,'candidateTestsExecuted':False}
with (OUT / 'full-owner-inverse.json').open('x') as stream:
    json.dump(inverse,stream,ensure_ascii=False,indent=2);stream.write('\n')
print(json.dumps({'wrapper':identity(s.encode()),'operations':len(ops),'inputs':pins,'testInvocation':False}))
