#!/usr/bin/env python3
"""Source derivation only. Does not import, parse as Python, or execute candidates."""
from pathlib import Path
import copy
import difflib
import hashlib
import json
import re

HERE = Path(__file__).resolve().parent
LANE_ROOT = HERE.parent
SHARED = LANE_ROOT / 'shared-application-adapter-prepared1'
APPLE = LANE_ROOT.parent / 'apple_release/current-application-toolchain272-prepared1/packet/after'
COMMON = 'Tools/PinkhaDualEngineRuntime/hosted_application_components'
PREFIX = 'Tools/PinkhaDualEngineRuntime/hosted_application_account_runtime'
LEGACY = 'Tools/PinkhaDualEngineRuntime/hosted_account_runtime'
ACCOUNT = 'account-startup-stop-retry-hosted'
AFTER = HERE / 'after'
PAIRS = []

def identity(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'gitBlob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()

def write(relative, raw):
    p = AFTER / relative
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(raw)
    return identity(raw)

def source(name):
    p = APPLE / name
    if not p.is_file():
        p = SHARED / 'after' / name
    raw = p.read_bytes()
    q = HERE / 'before' / name
    q.parent.mkdir(parents=True, exist_ok=True)
    q.write_bytes(raw)
    return raw

def replace(text, before, after):
    assert text.count(before) == 1, before[:160]
    return text.replace(before, after, 1)

def declaration(text, name):
    found = list(re.finditer(r'^(?:def|class) ' + re.escape(name) + r'[(:]', text, re.M))
    assert len(found) == 1, name
    start = found[0].start()
    following = re.search(r'^(?:def|class) ', text[found[0].end():], re.M)
    end = found[0].end() + following.start() if following else len(text)
    return text[start:end].rstrip('\n') + '\n'

def pair(before_path, after_path, before, after, reason):
    write(after_path, after)
    ops = []
    for tag, a0, a1, b0, b1 in difflib.SequenceMatcher(None, before.decode(), after.decode(), autojunk=False).get_opcodes():
        if tag == 'equal':
            continue
        a, b = before.decode(), after.decode()
        old, new = a[a0:a1].encode(), b[b0:b1].encode()
        ops.append({'beforeOffset': len(a[:a0].encode()), 'beforeBytes': len(old), 'beforeUTF8': old.decode(),
                    'beforeSHA256': identity(old)['sha256'], 'afterOffset': len(b[:b0].encode()),
                    'afterBytes': len(new), 'afterUTF8': new.decode(), 'afterSHA256': identity(new)['sha256']})
    forward = before
    for op in reversed(ops):
        at = op['beforeOffset']
        assert forward[at:at + op['beforeBytes']] == op['beforeUTF8'].encode()
        forward = forward[:at] + op['afterUTF8'].encode() + forward[at + op['beforeBytes']:]
    assert forward == after
    inverse = after
    for op in reversed(ops):
        at = op['afterOffset']
        assert inverse[at:at + op['afterBytes']] == op['afterUTF8'].encode()
        inverse = inverse[:at] + op['beforeUTF8'].encode() + inverse[at + op['afterBytes']:]
    assert inverse == before
    PAIRS.append({'beforeRepositoryPath': before_path, 'afterRepositoryPath': after_path,
                  'before': identity(before), 'after': identity(after), 'mode': '100644',
                  'reason': reason, 'operations': ops, 'wholeForwardAndInverse': True})

parent = json.loads(source(COMMON + '/original_sources.json'))
request = json.loads(source(COMMON + '/requests/core13.inactive.json'))
common_pins = request['controlFiles']
for name, pin in common_pins.items():
    assert identity(source(name)) == pin, name

legacy_dir = LANE_ROOT / 'editor-application-audit1/current' / LEGACY
legacy_rows = {}
for name in ('profile.py', 'profile.json', 'source-inverse.json'):
    p = legacy_dir / name
    if not p.is_file():
        p = HERE / 'originals' / LEGACY / name
    raw = p.read_bytes()
    q = HERE / 'originals' / LEGACY / name
    q.parent.mkdir(parents=True, exist_ok=True)
    q.write_bytes(raw)
    legacy_rows[LEGACY + '/' + name] = identity(raw)
profile = json.loads((HERE / 'originals' / LEGACY / 'profile.json').read_bytes())
source_row = profile['sources']['account']
test_path = source_row['path']
old_test = (HERE / 'before-source' / test_path).read_bytes()
current_test = (HERE / 'current-source' / test_path).read_bytes()
assert identity(old_test) == {k: source_row[k] for k in ('bytes', 'sha256', 'gitBlob')}
assert current_test == old_test.replace(b'original.status = .active', b'original.status.statusType = .active')
assert old_test.count(b'original.status = .active') == 1
lineage_ops = []
for tag, a0, a1, b0, b1 in difflib.SequenceMatcher(None, old_test.decode(), current_test.decode(), autojunk=False).get_opcodes():
    if tag != 'equal':
        a, b = old_test.decode(), current_test.decode()
        lineage_ops.append({'beforeOffset': len(a[:a0].encode()), 'beforeBytes': len(a[a0:a1].encode()),
            'beforeUTF8': a[a0:a1], 'beforeSHA256': identity(a[a0:a1].encode())['sha256'],
            'afterOffset': len(b[:b0].encode()), 'afterBytes': len(b[b0:b1].encode()),
            'afterUTF8': b[b0:b1], 'afterSHA256': identity(b[b0:b1].encode())['sha256']})
method_spans = {}
for name, row in source_row['methodDeclarations'].items():
    header = row['headerUTF8'].encode()
    before_at, after_at = old_test.index(header), current_test.index(header)
    size = row['declaration']['bytes']
    a, b = old_test[before_at:before_at + size], current_test[after_at:after_at + size]
    assert a == b and identity(a)['sha256'] == row['declaration']['sha256']
    method_spans[name] = {'beforeOffset': before_at, 'afterOffset': after_at,
                          'bytes': size, 'sha256': identity(a)['sha256']}
lineage = {'schema': 'pinkha-current-component-test-source-lineage-v1', 'compilerInputsRewritten': False,
    'runtimeTestsExecuted': 0, 'sourceProposal': '202d977d536f23aa90cf691c530ec26b510570cd',
    'rows': {test_path: {'before': identity(old_test), 'after': identity(current_test),
        'operations': lineage_ops, 'selectedMethodSpans': method_spans,
        'fixtureChanges': [{'kind': 'ORIGINAL_SCHEMA_TYPED_STATUS_FIELD',
            'beforeUTF8': 'original.status = .active', 'afterUTF8': 'original.status.statusType = .active',
            'selectedMethodBodiesChanged': False, 'productionSourceChangedHere': False}]}}}
lineage_pin = write(PREFIX + '/test-source-lineage.json', encoded(lineage))

# Keep the shared lineage reader's complete methods; only its named data input changes.
raw = source(COMMON + '/source_lineage.py')
s = raw.decode()
s = replace(s, 'specification["testSourceLineage"]', 'specification["accountTestSourceLineage"]')
s = replace(s, 'Path(controls)/PREFIX/"test-source-lineage.json"',
            'Path(controls)/"' + PREFIX + '/test-source-lineage.json"')
pair(COMMON + '/source_lineage.py', PREFIX + '/account_lineage.py', raw, s.encode(),
     'Only the exact Account test-lineage data reference/path changes; actual current compiler source remains whole.')

# The original component profile remains on disk whole. Only its two source/compiler
# seams are supplied by the current Application adapter, just as in Common.
raw = source(COMMON + '/profile_binding.py')
s = raw.decode()
s = replace(s, 'from source_lineage import TestSourceLineage', 'from account_lineage import TestSourceLineage')
s = replace(s, '        self.kind, self.current, self.commands = kind, current, commands\n',
    '        require(kind == "account-runtime", "Only original AccountRuntime4/5 is admitted")\n'
    '        self.kind, self.current, self.commands = kind, current, commands\n')
s = replace(s,
    '        view, projection = m._declaration_view(raw, key, inverse)\n'
    '        complete = originals.core_declarations.inspect_declarations(view.decode("utf-8"))\n',
    '        require(key == "account", "One original Account test source is required")\n'
    '        complete, projection = m._account_declarations(originals, raw, source)\n')
pair(COMMON + '/profile_binding.py', PREFIX + '/account_profile.py', raw, s.encode(),
     'Explicit account kind and original _account_declarations parser; all selector/enumeration/result/owner callbacks stay whole.')

# Reuse the original component execution and finalization bodies. The account
# profile owns its explicit120s test /180s enumeration /600s entire-suite policy.
route = 'Tools/PinkhaDualEngineRuntime/hosted_attachment_components/run.py'
raw = (SHARED / 'originals' / route).read_bytes()
p = HERE / 'before' / route;p.parent.mkdir(parents=True, exist_ok=True);p.write_bytes(raw)
s = raw.decode()
s = replace(s, 'Only the two fixed original component lanes are permitted', 'Only the exact AccountRuntime4/5 lane is permitted')
s = replace(s, 'Original exact attachment components8/28 method and argument scope differs', 'Original exact AccountRuntime4/5 method and argument scope differs')
s = replace(s, 'methods, {}, allowance=300, host_contract=before',
            'methods, ' + repr(profile['requiredEnvironment']) + ', allowance=120, host_contract=before')
s = s.replace('PASS_ORIGINAL_HOSTED_ATTACHMENT_COMPONENTS_SUITE', 'PASS_ORIGINAL_ACCOUNT_RUNTIME4_SUITE')
runtime_path = PREFIX + '/original_lane.py'
pair(route, runtime_path, raw, s.encode(),
     'Same original command, descriptor, enumeration, result and cleanup flow; exact Account scope label/preparation flags/test120 limit.')
runtime_pin = identity(s.encode())
base_scope = copy.deepcopy(parent['profiles']['attachment'])
names = base_scope['runtimeMethods']
for name in names:
    assert identity(declaration(raw.decode(), name).encode()) == base_scope['originalRuntimeDeclarations'][name], name
scope = {k: v for k, v in base_scope.items() if k != 'originalProfile'}
scope.update(methods=4, cases=5, lanes=[ACCOUNT], laneScope={ACCOUNT: [4,5]},
    laneSuccessStatus='PASS_ORIGINAL_ACCOUNT_RUNTIME4_SUITE',
    currentNativeUIRequired=False, profileDirectory=LEGACY, originalTargets={ACCOUNT: 'AnytypeTests'},
    requiredTestSources={test_path: identity(current_test)['sha256']}, originalRoute=runtime_path,
    originalRuntimeDeclarations={name: identity(declaration(s, name).encode()) for name in names})
own_controls = [PREFIX + '/' + name for name in ('account_context.py','account_profile.py','account_lineage.py',
                                                'run.py','test-source-lineage.json','source-contract.json')]
contract = {'schema': 'pinkha-current-application-account-source-contract-v1', 'ready': False,
    'currentProductRefs': None, 'sourceProposal': '202d977d536f23aa90cf691c530ec26b510570cd',
    'parentCommonManifest': common_pins[COMMON + '/original_sources.json'],
    'commonControlFiles': common_pins, 'originalAccountProfileFiles': legacy_rows,
    'originalAccountProfile': profile, 'newRuntimeSource': {runtime_path: runtime_pin},
    'accountControlFiles': own_controls, 'accountTestSourceLineage': lineage_pin,
    'scope': scope, 'legacyPathsModified': False, 'commonPathsModified': False,
    'processContract': profile['processContract'], 'requiredEnvironment': profile['requiredEnvironment'],
    'compiledMembership': {'currentNative': 64, 'currentUI': 10, 'legacyNative62Claimed': False},
    'currentSupport': {p:{**{k:v[k] for k in ('bytes','sha256','gitBlob')},'mode':v['gitMode'],
        'origin':'current-compiled-source'} for p,v in profile['supportSources'].items()},
    'scopeExclusions': profile['notAccepted'], 'runtimeTestsExecuted': 0}
contract_pin = write(PREFIX + '/source-contract.json', encoded(contract))

# A separate request/context composes one exact named profile with the parent
# manifest. It cannot replace any existing Common profile, source or gate.
raw = source(COMMON + '/context.py')
s = raw.decode()
s = replace(s, 'PREFIX = "' + COMMON + '"', 'PREFIX = "' + PREFIX + '"')
s = replace(s, 'pinkha-current-application-components.yml', 'pinkha-current-application-account-runtime.yml')
s = re.sub(r'^MANIFEST_SHA = "[0-9a-f]{64}"$', 'MANIFEST_SHA = "' + contract_pin['sha256'] + '"', s, flags=re.M)
old_manifest = declaration(s, 'manifest')
new_manifest = '''def manifest(controls):
    import context as common_context
    path = physical(Path(controls) / PREFIX / "source-contract.json")
    raw = stable(path, {"bytes": %d, "sha256": MANIFEST_SHA}, maximum=2*MIB)
    value = decode(raw)
    require(value["schema"] == "pinkha-current-application-account-source-contract-v1"
            and value["ready"] is False and value["currentProductRefs"] is None
            and value["legacyPathsModified"] is False and value["commonPathsModified"] is False
            and value["runtimeTestsExecuted"] == 0, "Exact inactive Account source proposal required")
    parent = common_context.manifest(controls)
    parent_path = Path(controls) / common_context.PREFIX / "original_sources.json"
    parent_raw = stable(parent_path, value["parentCommonManifest"], maximum=4*MIB)
    require(git_blob(parent_raw) == value["parentCommonManifest"]["gitBlob"]
            and decode(parent_raw) == parent, "Exact whole Common parent manifest required")
    require(set(value["commonControlFiles"]) == set(parent["executingControls"]),
            "Complete unmodified Common executing closure required")
    for name, pin in value["commonControlFiles"].items():
        body = stable(Path(controls) / relative(name), pin, maximum=4*MIB)
        require(git_blob(body) == pin["gitBlob"], "Whole Common control changed: " + name)
    result = copy.deepcopy(parent)
    require("account-runtime" not in result["profiles"], "Existing Common profile cannot be replaced")
    additions = {**value["originalAccountProfileFiles"], **value["newRuntimeSource"]}
    require(not set(additions).intersection(result["sources"]), "Original source cannot be replaced")
    result["sources"].update(additions)
    result["profiles"]["account-runtime"] = value["scope"]
    result["executingControls"] = [*parent["executingControls"], *value["accountControlFiles"]]
    require(len(result["executingControls"]) == len(set(result["executingControls"])),
            "Duplicate original/current control path")
    result["accountTestSourceLineage"] = value["accountTestSourceLineage"]
    result["accountSourceContract"] = value
    return result
''' % contract_pin['bytes']
s = replace(s, old_manifest, new_manifest)
if 'import copy\n' not in s:
    s = replace(s, 'import ast\n', 'import ast\nimport copy\n')
s = replace(s, 'path.name == "current-components.json"', 'path.name == "current-account.json"')
s = replace(s, 'value["schema"] == "pinkha-hosted-application-components-request-v1"\n            and value["cohort"] in spec["profiles"]',
    'value["schema"] == "pinkha-hosted-application-account-runtime-request-v1"\n'
    '            and value["cohort"] == "account-runtime" and value["cohort"] in spec["profiles"]')
s = replace(s, '    application_control_rows(value)\n',
    '    require(value["currentSupport"] == spec["accountSourceContract"]["currentSupport"]\n'
    '            and value["productContract"]["componentSourceWitnesses"] == scope["requiredTestSources"]\n'
    '            and value["processContract"] == spec["accountSourceContract"]["processContract"]\n'
    '            and value["requiredEnvironment"] == spec["accountSourceContract"]["requiredEnvironment"],\n'
    '            "Exact original Account support, selectors and120/180/600 bounds required")\n'
    '    application_control_rows(value)\n')
s = s.replace('os.environ.get("GITHUB_JOB") == "components"', 'os.environ.get("GITHUB_JOB") == "account-runtime"')
s = s.replace('"job": "components"', '"job": "account-runtime"')
pair(COMMON + '/context.py', PREFIX + '/account_context.py', raw, s.encode(),
     'Separate fixed Account request/workflow with exact inherited Common manifest plus one named scope and fixed current source lineage.')

raw = source(COMMON + '/run.py')
s = raw.decode()
s = replace(s, 'import context as C\n',
    'COMMON_DIRECTORY = Path(__file__).resolve().parents[3] / "' + COMMON + '"\n'
    'if not COMMON_DIRECTORY.is_dir() or COMMON_DIRECTORY.resolve() != COMMON_DIRECTORY:\n'
    '    raise ValueError("Exact installed Common directory required")\n'
    'sys.path.insert(0, str(COMMON_DIRECTORY))\n'
    'import account_context as C\n')
s = replace(s, 'from profile_binding import ApplicationBindings', 'from account_profile import ApplicationBindings')
s = replace(s, 'SUCCESS = "PASS_ORIGINAL_CURRENT_APPLICATION_COMPONENT_PROFILE"',
            'SUCCESS = "PASS_ORIGINAL_CURRENT_APPLICATION_ACCOUNT_RUNTIME4_CASES5"')
s = replace(s, '"pinkha-current-components-"', '"pinkha-current-account-runtime-"')
s = replace(s, '"schema":"pinkha-current-application-component-runtime-v1"',
            '"schema":"pinkha-current-application-account-runtime-v1"')
pair(COMMON + '/run.py', PREFIX + '/run.py', raw, s.encode(),
     'Only explicit Account context/profile/bootstrap namespace and receipt labels; all original runtime/materialization/cleanup functions retained.')

request['schema'] = 'pinkha-hosted-application-account-runtime-request-v1'
request['cohort'] = 'account-runtime'
request['status'] = 'INACTIVE_CURRENT_APPLICATION_ACCOUNT_RUNTIME4_CASES5_NO_PRODUCT_OR_RUNTIME_CREDIT'
request['sourceProposal'] = '202d977d536f23aa90cf691c530ec26b510570cd'
request['scope'] = {k:scope[k] for k in ('lanes','laneScope','methods','cases','selectedTarget','deviceFamily',
                                       'appLanguage','appearance','currentNativeUIRequired')}
request['currentSupport'] = contract['currentSupport']
request['processContract'] = profile['processContract']
request['requiredEnvironment'] = profile['requiredEnvironment']
request['productContract']['profile'] = 'account-runtime'
request['productContract']['componentScope'] = {k:scope[k] for k in ('lanes','laneScope','methods','cases')}
request['productContract']['componentSourceWitnesses'] = scope['requiredTestSources']
request['productContract']['status'] = 'INACTIVE_ORIGINAL_ACCOUNT_CURRENT_APPLICATION_PRODUCTS_REQUIRED'
request['productContract']['scopeExclusions'] = profile['notAccepted']
request['controlFiles'] = {**common_pins, **{name:identity((AFTER/name).read_bytes()) for name in own_controls}}
request['resources']['allocationBasis']['currentNativeUIInputs'] = 0
assert request['ready'] is False and request['appSource'] == {'commit':None,'tree':None}
assert request['allocationEvidence'] is None and request['currentNativeUI'] is None
write(PREFIX + '/requests/current-account.json', encoded(request))

inverse = {'schema':'pinkha-account-current-application-full-source-inverse-v1',
    'sourceOnly':True,'legacyFilesModified':False,'commonFilesModified':False,
    'pairs':PAIRS,'pairCount':len(PAIRS),'spanCount':sum(len(p['operations']) for p in PAIRS),
    'allForwardAndReverseWhole':True,'ASTParses':0,'candidateImports':0,'testsExecuted':0,'runtimeExecuted':False}
(HERE/'full-source-inverse.json').write_bytes(encoded(inverse))
(HERE/'current-source-lineage.original.json').write_bytes(encoded(lineage))
(HERE/'scope.json').write_bytes(encoded({'scope':scope,'currentSupportCount':len(contract['currentSupport']),
    'currentTestSource':identity(current_test),'wholeSelectedMethodsUnchanged':method_spans,
    'originalProfile':legacy_rows,'parentCommonManifest':contract['parentCommonManifest'],
    'newRuntimeSource':runtime_pin,'processContract':profile['processContract'],
    'allProductsAndAllocationsUnbound':True,'noExistingSharedSourcesModified':True}))
print(json.dumps({'pairs':len(PAIRS),'spans':inverse['spanCount'],'files':len(list(AFTER.rglob('*'))),
    'scope':[4,5],'candidateImports':0,'ASTParses':0,'tests':0,'runtime':False}))
