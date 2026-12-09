#!/usr/bin/env python3
"""Independent source/byte review only. Never imports or runs Swift/product code."""
import base64
import datetime
import hashlib
import json
import pathlib
import re
import stat
import time

E = pathlib.Path(__file__).resolve().parent
B = E.parent
S = B / 'engine-cross-space-participants-lifecycle-preclaim-r1/source-r1'
P = 'Anytype/Sources/ServiceLayer/CrossSpaceParticipants/CrossSpaceParticipantsStorage.swift'
T = 'AnytypeTests/Services/CrossSpaceParticipantsStorageLifecycleTests.swift'
audit = {}
stable_reads = 0

def sha(b):
    return hashlib.sha256(b).hexdigest()

def blob(b):
    return hashlib.sha1(('blob ' + str(len(b)) + '\0').encode() + b).hexdigest()

def metadata(s):
    return [s.st_dev, s.st_ino, s.st_size, s.st_mode, s.st_uid, s.st_gid, s.st_mtime_ns, s.st_ctime_ns]

def read(p):
    global stable_reads
    p = pathlib.Path(p)
    before = p.lstat()
    assert stat.S_ISREG(before.st_mode), str(p)
    b = p.read_bytes()
    after = p.lstat()
    assert metadata(before) == metadata(after), ('unstable', str(p))
    assert len(b) == before.st_size
    row = {'path': str(p), 'bytes': len(b), 'sha256': sha(b), 'gitBlob': blob(b)}
    if str(p) in audit:
        assert audit[str(p)] == row, ('changed', str(p))
    audit[str(p)] = row
    stable_reads += 1
    return b

def jread(p):
    return json.loads(read(p))

def check(p, expected):
    b = read(p)
    assert len(b) == expected['bytes'], (str(p), 'length')
    assert sha(b) == expected['sha256'], (str(p), 'sha')
    if expected.get('gitBlob'):
        assert blob(b) == expected['gitBlob'], (str(p), 'git blob')
    return b

def descriptor(p):
    read(p)
    return audit[str(pathlib.Path(p))]

def decode(response):
    assert response['encoding'] == 'base64'
    return base64.b64decode(''.join(response['content'].split()), validate=True)

def swift_block(text, start):
    opening = text.index('{', start)
    depth = 0
    i = opening
    quoted = False
    line_comment = False
    block_comment = 0
    while i < len(text):
        a = text[i:i+2]
        c = text[i]
        if line_comment:
            if c == '\n':
                line_comment = False
            i += 1
            continue
        if block_comment:
            if a == '/*':
                block_comment += 1
                i += 2
            elif a == '*/':
                block_comment -= 1
                i += 2
            else:
                i += 1
            continue
        if quoted:
            if c == '\\':
                i += 2
            elif c == '"':
                quoted = False
                i += 1
            else:
                i += 1
            continue
        if a == '//':
            line_comment = True
            i += 2
            continue
        if a == '/*':
            block_comment = 1
            i += 2
            continue
        if c == '"':
            quoted = True
        elif c == '{':
            depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0:
                return text[start:i+1]
        i += 1
    raise AssertionError(('unterminated Swift declaration', start))

started = time.monotonic()
entry_path = S/'docs/SOURCE_REVIEW_ENTRY_R1.json'
entry_raw = read(entry_path)
assert len(entry_raw) == 14404
assert sha(entry_raw) == 'b0b7c52af86eb48b22a9ab692524965eda9c72c9e9cab9d96d0840785df237bc'
entry = json.loads(entry_raw)
assert entry['task'] == '1221305610297138'
assert entry['agent'] == 'agent-e5f3e53795564c35a8d9e0db3f7368b4'
assert entry['run'] == 'chat-3c33b21eeb3f4aae90058dc1f3074308'

source = {}
for phase, row in zip(['original', 'baseline', 'candidate'], entry['sourceRows']):
    assert row['path'] == str(S/phase/P)
    source[phase] = check(row['path'], row)
for row in entry['fixtureRows']:
    check(row['path'], row)
fixture = read(S/'candidate'/T)
assert fixture == read(S/'baseline'/T)
assert len(fixture) == 25800 and sha(fixture) == '83798cd3acec70c5236e0c76771f07c0745782f9453ab0bd779c36a4418085db'
inverse = json.loads(check(entry['wholeInverse']['path'], entry['wholeInverse']))
assert [(x['from'], x['to'], len(x['operations'])) for x in inverse['chains']] == [
    ('original', 'baseline', 3), ('baseline', 'candidate', 2)]
chain_proof = []
for chain in inverse['chains']:
    parent, child = source[chain['from']], source[chain['to']]
    assert parent.isascii() and child.isascii()
    assert sha(parent) == chain['fromSHA256'] and sha(child) == chain['toSHA256']
    current = parent
    operations = []
    for op in chain['operations']:
        n = op['index']
        before, after = op['before'].encode(), op['after'].encode()
        assert current[n:n+len(before)] == before, ('forward', chain['to'], n)
        current = current[:n] + after + current[n+len(before):]
        operations.append({'index': n, 'beforeBytes': len(before), 'afterBytes': len(after),
                           'beforeSHA256': sha(before), 'afterSHA256': sha(after)})
    assert current == child
    for op in reversed(chain['operations']):
        n = op['index']
        before, after = op['before'].encode(), op['after'].encode()
        assert current[n:n+len(after)] == after, ('inverse', chain['to'], n)
        current = current[:n] + before + current[n+len(after):]
    assert current == parent
    chain_proof.append({'from': chain['from'], 'to': chain['to'], 'operations': operations,
                        'completeForwardEqual': True, 'completeReverseEqual': True})

protocols = [b[:b.index(b'actor CrossSpaceParticipantsStorage:')] for b in source.values()]
assert protocols[0] == protocols[1] == protocols[2]
getters = []
for b in source.values():
    a = b.index(b'    var allParticipantsSequence:', b.index(b'actor CrossSpaceParticipantsStorage:'))
    z = b.index(b'\n    init()', a)
    getters.append(b[a:z])
assert getters[0] == getters[1] == getters[2]
baseline_text, candidate_text = source['baseline'].decode(), source['candidate'].decode()
baseline_initializers = baseline_text[baseline_text.index('    init()'):baseline_text.index('    func startSubscription()')]
candidate_initializers = candidate_text[candidate_text.index('    init()'):candidate_text.index('    func startSubscription()')]
assert baseline_initializers == candidate_initializers
for phase, b in source.items():
    assert re.findall(rb'Container\.shared\.(\w+)\(\)', b) == [
        b'crossSpaceParticipantsSubscriptionBuilder', b'subscriptionStorageProvider']
    assert b'private let subscriptionStorageProvider: any SubscriptionStorageProviderProtocol' in b
    assert b'compactMap { try? Participant(details: $0) }' in b
default_init = swift_block(candidate_text, candidate_text.index('    init()'))
assert default_init.count('createSubscriptionStorage(subId: subscriptionBuilder.subscriptionId)') == 1
assert candidate_text.count('func startSubscription() async') == 2
assert candidate_text.count('func stopSubscription() async') == 2

contracts = []
contract_content = {}
response_contracts = []
for p in sorted(E.glob('fixed-protected-response-batch-*-r1.private.json')):
    response_contracts.extend(jread(p))
response_contracts.sort(key=lambda x: x['index'])
assert [r['index'] for r in response_contracts] == list(range(24))
for expected, response in zip(entry['originalContracts']['files'], response_contracts):
    assert response['descriptor'] == expected
    p = pathlib.Path(entry['originalContractRoot'])/expected['repoPath']
    b = check(p, expected)
    actual = response['result']['content'].encode()
    assert actual == b
    assert blob(actual) == expected['gitBlob']
    contracts.append({**audit[str(p)], 'repoPath': expected['repoPath'], 'ref': expected['ref'],
                      'independentCompleteGitBlobEqual': True})
    contract_content[expected['repoPath']] = b
assert len(contracts) == 24

public_manifest = jread(S/'full-public-source-readback-r1.json')
assert len(public_manifest['files']) == 14 and public_manifest['completeBytes'] == 121277
response_public = []
for p in sorted(E.glob('fixed-public-response-batch-*-r1.private.json')):
    response_public.extend(jread(p))
response_public.sort(key=lambda x: x['index'])
assert [r['index'] for r in response_public] == list(range(14))
public = []
for expected, response in zip(public_manifest['files'], response_public):
    assert expected['ref'] == response['ref'] and expected['repoPath'] == response['path']
    body = decode(response['result'])
    local = check(expected['local']['path'], expected['local'])
    assert body == local
    assert blob(body) == expected['gitBlob'] == response['result']['sha']
    public.append({'ref': expected['ref'], 'repoPath': expected['repoPath'],
                   'bytes': len(body), 'sha256': sha(body), 'gitBlob': blob(body),
                   'completePhysicalAndFixedGitBodyEqual': True})
assert sum(r['bytes'] for r in public) == 121277

leaf = jread(E/'leaf-readback-r1.private.json')['response']
leaf_body = decode(leaf)
assert leaf_body == read(S/'full-public-source-readback-r1.json')
assert blob(leaf_body) == leaf['sha']
leaf_proof = {'ref': '9ac7ef5d0fef2869bcbc32b41289c156f9067528',
              'bytes': len(leaf_body), 'sha256': sha(leaf_body), 'gitBlob': blob(leaf_body),
              'completeBodyEqual': True}
graphs = []
refs = ['0714a6456f7792d1e6ef965b51a0f18821e9bc6f', '6ad2382278c20043c5700f9a4acabf78f7c68215',
        'da5fab9ba7a69a3aaaa957c980fcb3c0b05f999e', '9ac7ef5d0fef2869bcbc32b41289c156f9067528']
parents = ['83eac610282470663ef9ae493070ee4576f07d49'] + refs[:-1]
expected_changes = [
    {P:'modified', T:'added'}, {P:'modified'},
    {r['repoPath']:'added' for r in public_manifest['files'] if r['phase']=='docs'},
    {'docs/validation/20261209-next-cross-space-participants-lifecycle/full-public-source-readback-r1.json':'added'}]
for ref, parent, paths in zip(refs, parents, expected_changes):
    packet = jread(E/('commit-'+ref+'-r1.private.json'))
    actual = json.loads(packet['responseBody'])
    assert actual['sha'] == ref and [p['sha'] for p in actual['parents']] == [parent]
    assert {p['filename']:p['status'] for p in actual['files']} == paths
    graphs.append({'ref': ref, 'parent': parent, 'actualExactPaths': paths})
branch = json.loads(jread(E/'current-branch-r1.private.json')['responseBody'])
assert branch['name'] == entry['branch'] and branch['commit']['sha'] == refs[-1]

methods_descriptor = json.loads(check(entry['fixtureMethods']['path'], entry['fixtureMethods']))
fixture_text = fixture.decode()
matches = list(re.finditer(r'^    func (test[A-Za-z0-9_]+)\(', fixture_text, re.M))
assert len(matches) == len({m.group(1) for m in matches}) == 15
methods = []
for match, expected in zip(matches, methods_descriptor['methods']):
    declaration = swift_block(fixture_text, match.start())
    end = match.start() + len(declaration)
    # The producer hashes the complete declaration line through its physical LF.
    assert fixture_text[end:end+1] == '\n'
    body = fixture_text[match.start():end+1].encode()
    assert match.group(1) == expected['name']
    assert len(body) == expected['bytes'] and sha(body) == expected['sha256'], expected['name']
    assert expected['status'] == 'NOT_RUN'
    methods.append({'name': match.group(1), 'bytes': len(body), 'sha256': sha(body),
                    'assertionCallCount': len(re.findall(rb'\b(?:XCTAssert\w*|XCTFail|XCTUnwrap)\(', body)),
                    'status': 'NOT_RUN'})
assert 'XCTSkip' not in fixture_text
assert 'SubscriptionStorage(' in fixture_text and 'ObjectDetailsStorage()' in fixture_text
assert 'EventsBunch(contextId: "", middlewareEvents: [message]).send()' in fixture_text
assert fixture_text.count('timeout: 0.05') == 2
assert 'timeout: 2' in fixture_text
assert fixture_text.count('Task.sleep(nanoseconds: 5_000_000_000)') == 2

target = json.loads(check(entry['appTarget']['path'], entry['appTarget']))
pbx = check(target['originalProject']['path'], target['originalProject'])
project_parts = [jread(p) for p in sorted(E.glob('fixed-project-content-part-*-r1.private.json'))]
assert [p['index'] for p in project_parts] == list(range(4))
project_content = ''.join(p['content'] for p in project_parts).encode()
assert project_content == pbx and blob(pbx) == '88772019f5aa881432cc6b1bea1fc4bb2a63c108'
pbx_text = pbx.decode()
native_target = swift_block(pbx_text, pbx_text.index('03C5C53F22DFD90C00DD91DE /* AnytypeTests */ ='))
assert '3D0DC0E12DFC9BC000E555FD /* AnytypeTests */' in native_target
assert 'name = AnytypeTests;' in native_target
assert 'CrossSpaceParticipantsStorageLifecycleTests.swift' not in pbx_text
configuration_list = swift_block(pbx_text, pbx_text.index('03C5C54722DFD90C00DD91DE /* Build configuration list for PBXNativeTarget "AnytypeTests" */ ='))
configuration_ids = re.findall(r'^\s{4}([A-F0-9]{24}) /\*', configuration_list, re.M)
assert len(configuration_ids) == 6
target_configurations = []
for config_id in configuration_ids:
    match = re.search(r'^\s{2}' + config_id + r' /\*[^\n]+\*/ = \{', pbx_text, re.M)
    assert match is not None
    declaration = swift_block(pbx_text, match.start())
    assert 'TEST_HOST = "$(BUILT_PRODUCTS_DIR)/Anytype.app/Anytype";' in declaration
    assert 'BUNDLE_LOADER = "$(TEST_HOST)";' in declaration
    target_configurations.append({'id': config_id, 'bytes': len(declaration.encode()), 'sha256': sha(declaration.encode()), 'originalHost': '$(BUILT_PRODUCTS_DIR)/Anytype.app/Anytype'})

owner_path = S.parent/'complete-original-exact-ownership-and-closure-r2.json'
owner_raw = read(owner_path)
assert sha(owner_raw) == entry['privateOwnerGateSHA256']
owner = json.loads(owner_raw)
assert owner['scope'] == [P,T] and owner['agent'] == entry['agent'] and owner['run'] == entry['run']
assert all(h['dirtyExactScopeRows'] == 0 for h in owner['hosts'])
assert sum(h['commands'] for h in owner['hosts']) == 2600
role_path = B/'current-native-role-dispositions-20261208-0724-r1/root-current-source-role-after-bookmark15-r6-qualified-r1.json'
role_raw = read(role_path)
assert sha(role_raw) == entry['currentRoleSHA256'] == '3a7e0cc00d515a39fff3a116dd54394b3f1f6b44db607bdcf36e3d2c710f3781'

# Exact anchors are source conservation assertions, not simulated behavioral tests.
login = contract_content['Anytype/Sources/ServiceLayer/Auth/LoginStateService.swift'].decode()
assert 'await owner?.tasks.drain()' in login
assert login.index('await owner?.tasks.drain()') < login.index('await stopSubscriptions()')
assert 'if FeatureFlags.unifiedSearch {' in login
assert 'await crossSpaceParticipantsStorage.startSubscription()' in login
assert 'await crossSpaceParticipantsStorage.stopSubscription()' in login
provider = contract_content['Anytype/Sources/ServiceLayer/SubscriptionsToggler/Internals/SubscriptionStorage.swift'].decode()
assert 'guard self.data != data else {' in provider
assert 'self.update = update\n            await update(state)' in provider
assert 'try await toggler.stopSubscription(id: data.identifier)\n        self.data = nil' in provider
stream = contract_content['Modules/AsyncTools/Sources/AsyncTools/AsyncToManyStream.swift'].decode()
assert 'lastValue = value' in stream and 'continuation.yield(lastValue)' in stream
di = contract_content['Anytype/Sources/ServiceLayer/ServicesDI.swift'].decode()
assert 'self { CrossSpaceParticipantsStorage() }.singleton' in di

# Final full reread verifies all producer/control/contract inputs stayed unchanged.
protected_paths = [pathlib.Path(p) for p in audit if not pathlib.Path(p).is_relative_to(E)]
for p in protected_paths:
    read(p)
protected_rows = [audit[str(p)] for p in protected_paths]
report = {
    'schema':'independent-original-cross-space-source-mechanical-review-r3',
    'atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'reviewer':{'agent':'agent-8af61d3d52e94198b2d2a0e250635bbb','run':'chat-f4487ab8e6b34c8dabbdda5d676e76ed'},
    'producer':{'agent':entry['agent'],'run':entry['run'],'task':entry['task']},
    'sourceEntry':audit[str(entry_path)],
    'wholeChains':chain_proof,
    'operationCount':sum(len(x['operations']) for x in chain_proof),
    'sources':[audit[str(S/phase/P)] for phase in ['original','baseline','candidate']],
    'sameCompleteFixture':audit[str(S/'candidate'/T)],
    'methods':methods,
    'originalProtocolAndCompleteGetterByteExact':True,
    'candidateBaselineDefaultAndInjectedInitializersByteExact':True,
    'defaultFactoryOrderProviderRetentionAndParticipantConversionPreserved':True,
    'originalContracts':contracts,
    'originalContractCount':len(contracts),
    'originalContractBytes':sum(r['bytes'] for r in contracts),
    'fixedPublicBodies':public,
    'fixedPublicBodyCount':len(public),
    'fixedPublicBodyBytes':sum(r['bytes'] for r in public),
    'fullLeafReadback':leaf_proof,
    'actualCommitGraphs':graphs,
    'freshBranchHead':branch['commit']['sha'],
    'originalAppProject':audit[str(pathlib.Path(target['originalProject']['path']))],
    'appTargetStaticMembershipOnly':True,
    'originalAppTargetConfigurations':target_configurations,
    'actualTestDiscovery':'NOT_RUN',
    'ownerQualification':audit[str(owner_path)],
    'currentRole':audit[str(role_path)],
    'fullStableReadCount':stable_reads,
    'protectedFullBeforeAfterCount':len(protected_rows),
    'protectedFullBeforeAfterBytes':sum(r['bytes'] for r in protected_rows),
    'protectedFullBeforeAfter':protected_rows,
    'sourceCheckWallSeconds':round(time.monotonic()-started,6),
    'privateInputPacketReferences':[v for k,v in audit.items() if pathlib.Path(k).is_relative_to(E)],
    'producerEdits':0, 'MacActions':0, 'NativeInvocations':0,
    'SwiftTypecheck':'NOT_RUN','App15':'NOT_RUN','MountedAccountLifecycle':'NOT_RUN',
    'verdict':'MECHANICAL_SOURCE_CLEAR',
    'scope':'Complete byte/inverse/publication/source-contract validation only; no Swift runtime or test outcome inferred.'
}
output = E/'whole-original-source-and-publication-mechanical-review-r3.json'
b=(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
with output.open('xb') as f:
    f.write(b)
print(json.dumps({'verdict':report['verdict'],'path':str(output),'bytes':len(b),'sha256':sha(b),
                  'publicBodies':len(public),'publicBytes':report['fixedPublicBodyBytes'],
                  'contracts':len(contracts),'contractBytes':report['originalContractBytes'],
                  'fullStableReads':stable_reads,'protectedCount':len(protected_rows),
                  'protectedBytes':report['protectedFullBeforeAfterBytes'],'methods':len(methods),
                  'wallSeconds':report['sourceCheckWallSeconds']},ensure_ascii=False))
