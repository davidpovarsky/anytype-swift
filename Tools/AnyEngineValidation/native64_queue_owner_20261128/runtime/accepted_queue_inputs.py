#!/usr/bin/env python3
"""Admit the exact accepted queue component and compose its two source actions.

Import-only. All reads are caller-pinned public controls or source bytes. No
process/cache/account access, new test execution, cloud claim or installation.
Raw historical primary and terminal statuses remain provisional; acceptance
requires the exact qualified stdout and independent Root composite together.
"""
import json
from pathlib import Path
import re

SDK_PREFIX = '.runtime-artifacts/sdk-source/'
PROTOCOL = 'pinkha-native64-accepted-queue-source-admission-v1'
ASSETS = json.loads("{\"ADOPTION_MAP.json\":{\"bytes\":5078,\"sha256\":\"3de271fd46b9bc789d9e9faceaf7dd15b3e48b6bd8e1f2dec8b9c9337a8570b4\",\"mode\":384},\"actual/candidate-compilation.json\":{\"bytes\":4635,\"sha256\":\"96d79fbd918e6b7adb8bb3bb6222772e5c6c13e24b7b729e8e1325e1f9f1fc3d\",\"mode\":384},\"actual/candidate-ten.log\":{\"bytes\":2038,\"sha256\":\"9b6b10e56dc1a921dea32e8eebbeed67136a85d3a78633c3de7b1548eed1a950\",\"mode\":384},\"actual/candidate-testmain.go\":{\"bytes\":2191,\"sha256\":\"9c89ab47bfedaa6097b3c796df7259c48d9a41ddbaa2dc0a1535cae5b947a3d5\",\"mode\":384},\"actual/original-negative.log\":{\"bytes\":547,\"sha256\":\"663724f03314d50a06d67868b30be25842750563a49272e9705295e78cb44a22\",\"mode\":384},\"actual/qualified-stdout.json\":{\"bytes\":5752,\"sha256\":\"206e560a110127df6b370747992dc820c3d8d4e6753ce0a4543f2ed5863da1e4\",\"mode\":384},\"actual/result.json\":{\"bytes\":15175,\"sha256\":\"70dbb6b9987aff064b5acd29505d50cee910ad5f2dead14afc04e31947c35f7d\",\"mode\":384},\"actual/root-composite-qualification.json\":{\"bytes\":12019,\"sha256\":\"9133d3220e1d59b06ccd741f4a1b77d66824c7630005b66f5b785d11a2dd7ada\",\"mode\":384},\"actual/terminal-candidate.json\":{\"bytes\":1454,\"sha256\":\"75a62d0856fad641f40415bb88ba3d1d2443152ec727b0b1d998d8686adc50bf\",\"mode\":384},\"before/queue.go\":{\"bytes\":15094,\"sha256\":\"eecc2056e398e2ce31ffa017ca377f5a88b5e34fd650bfc8c677d946f303ce8c\",\"mode\":384},\"before/queue_test.go\":{\"bytes\":14366,\"sha256\":\"e0107a618d626cfa1f06cefea58edbeaad361a77d2313ac21e2d522fd872ffe7\",\"mode\":384},\"maps/native-production-source.json\":{\"bytes\":372320,\"sha256\":\"c948a53320f45cbfebb942c119256a92d323104bae0ec9578011b39953d1e8d6\",\"mode\":384},\"maps/native-qualification-source.json\":{\"bytes\":374737,\"sha256\":\"4a31ca1a1179347edb5eb45c2b2784b96312c1d44808ba117edbd0b0e32a628e\",\"mode\":384},\"maps/sdk-production-source.json\":{\"bytes\":148000,\"sha256\":\"7cac078bba4b77c7cfff2403ca2f146b662e8c5644644ac68d6efd9bc3995ca9\",\"mode\":384},\"maps/sdk-qualification-source.json\":{\"bytes\":148696,\"sha256\":\"434a3cff65edaeb48944ef5328621a131068f36be73326c825cccfbbed72a9ce\",\"mode\":384},\"payloads/queue.go\":{\"bytes\":16661,\"sha256\":\"1cd616f5a0b6b99c4ea1e39197a971787e69ff9cf73f25206a53405884a16378\",\"mode\":384},\"payloads/queue_retry_generation_test.go\":{\"bytes\":8907,\"sha256\":\"78bf66cc15a8a60e399d3500bac9949a494010ea21024adf9b4d3eee9e40c257\",\"mode\":384}}")
ACTIONS = json.loads("[{\"action\":\"replace\",\"scope\":\"production-and-qualification\",\"targetPath\":\".runtime-artifacts/sdk-source/internal/files/status/queue.go\",\"mode\":384,\"before\":{\"carrierPath\":\"before/queue.go\",\"gitBlob\":\"d3709091d751d3d08f8a78dca74c47cb808ac77d\",\"bytes\":15094,\"sha256\":\"eecc2056e398e2ce31ffa017ca377f5a88b5e34fd650bfc8c677d946f303ce8c\"},\"after\":{\"carrierPath\":\"sources/queue.go\",\"gitBlob\":\"bb51b481a41a4b4bf36443a804debb08686a3919\",\"bytes\":16661,\"sha256\":\"1cd616f5a0b6b99c4ea1e39197a971787e69ff9cf73f25206a53405884a16378\"}},{\"action\":\"add\",\"scope\":\"qualification-only\",\"targetPath\":\".runtime-artifacts/sdk-source/internal/files/status/queue_retry_generation_test.go\",\"mode\":384,\"priorPathMustBeAbsent\":true,\"after\":{\"carrierPath\":\"sources/queue_retry_generation_test.go\",\"gitBlob\":\"6f14e1470313235163e52293721b3b01290a0933\",\"bytes\":8907,\"sha256\":\"78bf66cc15a8a60e399d3500bac9949a494010ea21024adf9b4d3eee9e40c257\"}}]")
EXPECTED_MAPS = json.loads("{\"nativeProduction\":{\"bytes\":372320,\"sha256\":\"c948a53320f45cbfebb942c119256a92d323104bae0ec9578011b39953d1e8d6\",\"files\":1648},\"nativeQualification\":{\"bytes\":374737,\"sha256\":\"4a31ca1a1179347edb5eb45c2b2784b96312c1d44808ba117edbd0b0e32a628e\",\"files\":1658},\"sdkProduction\":{\"bytes\":148000,\"sha256\":\"7cac078bba4b77c7cfff2403ca2f146b662e8c5644644ac68d6efd9bc3995ca9\",\"files\":755},\"sdkQualification\":{\"bytes\":148696,\"sha256\":\"434a3cff65edaeb48944ef5328621a131068f36be73326c825cccfbbed72a9ce\",\"files\":758}}")
METHODS = json.loads("[\"TestQueueKickDuringLimitedAttemptKeepsRetryDue\",\"TestQueueEnqueueDuringFailureKeepsRetryDue\",\"TestQueueActiveRetryRequestsCoalesce\",\"TestQueueRemovedAttemptCannotSettleReplacement\",\"TestQueueAcknowledgedRetrySurvivesReopen\",\"TestQueueRetryDuringSuccessCompletesOnce\",\"TestQueueBackoffAndManualKick\",\"TestQueueLimited\",\"TestQueueRemoveCancelsRunningJob\",\"TestQueueRunnerNilAfterJobContextEndedKeepsJob\"]")
QUEUE = SDK_PREFIX+'internal/files/status/queue.go'
NEW_TEST = SDK_PREFIX+'internal/files/status/queue_retry_generation_test.go'
OLD_TEST = SDK_PREFIX+'internal/files/status/queue_test.go'
HISTORICAL_ROOT = '/var/lib/pinkha-w1-files-queue-component-20261128-attempt1'
PASS = 'PASS_QUEUE_RETRY_TEN_AND_ORIGINAL_NEGATIVE_CONTROL'
CONTROLLER = {'bytes': 396693, 'sha256': 'c1e97e7d01a362cbd2f0666432a4e8c424b49aced8f4a010634630febb632be1'}
SOURCE_PACKET_SHA = 'b9b7843b59d5a5a8df583085c5fd64cdc14eaa226f8536b356a891d765b5697e'
SOURCE_MANIFEST_SHA = '44e569defe3fc7e96efc3fbdc22778147484e4fdf3547d809bc43a7ab3785192'


def require(value, message):
    if not value:
        raise RuntimeError(message)


def byte_row(value):
    return {key: value[key] for key in ('bytes', 'sha256')}


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2)+'\n').encode()


def projected_sdk(value):
    return {
        'files': {name[len(SDK_PREFIX):]: row for name, row in value['files'].items()
                  if name.startswith(SDK_PREFIX)},
        'modes': {name[len(SDK_PREFIX):]: mode for name, mode in value['modes'].items()
                  if name.startswith(SDK_PREFIX)}}


def apply_actions(value, qualification, inverse=False):
    changed = {'files': dict(value['files']), 'modes': dict(value['modes'])}
    actions = list(reversed(ACTIONS)) if inverse else ACTIONS
    for action in actions:
        if action['scope'] == 'qualification-only' and not qualification:
            continue
        name = action['targetPath']
        if inverse:
            require(changed['files'].get(name) == byte_row(action['after']) and
                    changed['modes'].get(name) == action['mode'],
                    'exact queue inverse postimage and mode')
            if action['action'] == 'add':
                del changed['files'][name]
                del changed['modes'][name]
            else:
                changed['files'][name] = byte_row(action['before'])
                changed['modes'][name] = action['mode']
        else:
            if action['action'] == 'add':
                require(name not in changed['files'] and name not in changed['modes'],
                        'one new queue test is absent in original full map')
            else:
                require(changed['files'].get(name) == byte_row(action['before']) and
                        changed['modes'].get(name) == action['mode'],
                        'exact original queue source preimage and mode')
            changed['files'][name] = byte_row(action['after'])
            changed['modes'][name] = action['mode']
    return changed


def admit_retained_component(raw, identity):
    primary = json.loads(raw['actual/result.json'])
    terminal = json.loads(raw['actual/terminal-candidate.json'])
    stdout = json.loads(raw['actual/qualified-stdout.json'])
    composite = json.loads(raw['actual/root-composite-qualification.json'])
    compiled = json.loads(raw['actual/candidate-compilation.json'])
    require(primary['status'] == 'PROVISIONAL_NO_ACCEPTANCE' and
            primary['terminalReceiptQualified'] is False and primary['computedOutcome'] == PASS and
            terminal['status'] == 'QUALIFICATION_CANDIDATE_NO_STANDALONE_ACCEPTANCE' and
            terminal['terminalReceiptQualified'] is False and terminal['computedOutcome'] == PASS and
            terminal['requiresExactSuccessfulControllerStdout'] is True and
            stdout['status'] == composite['status'] == PASS and stdout['terminalReceiptQualified'] is True and
            stdout['failureFallback'] is None and stdout['errors'] == primary['errors'] == [],
            'original provisional receipts require qualified stdout and Root composite')
    require(stdout['controller'] == primary['controller'] == terminal['controller'] == CONTROLLER and
            byte_row(composite['controller']) == CONTROLLER and
            composite['controller']['gitBlob'] == 'dc1a562dd21cdcc3208ea51f0c422a53c8c6d359' and
            composite['actualJob']['id'] == 'job_734d6e7b9b41' and composite['actualJob']['exitCode'] == 0 and
            composite['originalStatusesPreserved'] is True,
            'one exact executed historical component controller and independent qualification')
    for owner in (terminal, stdout, composite):
        require(byte_row(owner['primary']) == identity(raw['actual/result.json']) and
                owner['primary']['path'] == HISTORICAL_ROOT+'/result.json',
                'all qualification layers join the same raw provisional primary')
    require(byte_row(stdout['terminalCandidate']) == identity(raw['actual/terminal-candidate.json']) and
            stdout['terminalCandidate'] == composite['terminalCandidate'] and
            byte_row(composite['qualifiedStdout']) == identity(raw['actual/qualified-stdout.json']),
            'same terminal candidate and exact qualified stdout')
    require(primary['commands'] == stdout['commands'] and len(stdout['commands']) == 4 and
            [row['exitCode'] for row in stdout['commands']] == [0, 1, 0, 0],
            'actual baseline build, negative1, candidate build and ten-pass execution')
    for row in stdout['commands']:
        require(row['processGroupAbsent'] is True and row['forcedCleanup'] is False and
                row['signals'] == row['cleanupErrors'] == [] and row.get('stopReason') is None and
                row.get('originalError') is None and row.get('retentionError') is None,
                'only already-recorded normally closed historical groups; no PID probe')
    for owner in (primary, stdout):
        require(all(owner[key] is True for key in ('controlInputAuditQualified',
                    'sourceInputAuditBeforeQualified', 'sourceInputAuditAfterQualified',
                    'stagedInputAuditQualified', 'negativeControlQualified')) and
                owner['buildsQualified'] == 2 and owner['candidateMethodsPassed'] == 10 and
                owner['nativeEngineInvocations'] == 0 and
                owner['sourcePacketSHA256'] == SOURCE_PACKET_SHA,
                'complete historical source/control audits and no native engine')
    require(primary['retainedAccountAccess'] is False and primary['externalNetworkOperationsRequested'] is False and
            stdout['sourceManifestSHA256'] == terminal['sourceManifestSHA256'] ==
                compiled['sourceManifestSHA256'] == SOURCE_MANIFEST_SHA and
            terminal['sourcePacketSHA256'] == SOURCE_PACKET_SHA,
            'historical isolated component and exact original dependency manifest')
    log = raw['actual/candidate-ten.log'].decode('utf-8')
    starts = re.findall(r'^=== RUN   (Test[^\s]+)$', log, re.M)
    passes = re.findall(r'^--- PASS: (Test[^\s]+) \(', log, re.M)
    require(len(starts) == len(passes) == len(set(starts)) == 10 and
            set(starts) == set(passes) == set(METHODS) and
            not re.search(r'^--- (?:FAIL|SKIP):', log, re.M) and log.endswith('PASS\n') and
            stdout['commands'][3]['logSHA256'] == identity(raw['actual/candidate-ten.log'])['sha256'] and
            primary['candidateTests']['rawLog'] == identity(raw['actual/candidate-ten.log']) and
            primary['candidateTests']['qualified'] is True and
            primary['candidateTests']['methods'] == METHODS and
            primary['candidateTests']['uniqueStarts'] == primary['candidateTests']['uniquePasses'] == 10 and
            primary['candidateTests']['failures'] == primary['candidateTests']['skips'] == 0,
            'exact original ten run/pass names independently read from the retained raw log')
    expected_argv = [HISTORICAL_ROOT+'/binaries/candidate.test', '-test.v', '-test.count=1',
                     '-test.timeout=90s', '-test.run=^('+'|'.join(METHODS)+')$']
    require(stdout['commands'][3]['argv'] == expected_argv and
            stdout['commands'][3]['cwd'] == HISTORICAL_ROOT+'/candidate',
            'actual selected component command, not a claimed source-only selection')
    negative = raw['actual/original-negative.log'].decode('utf-8')
    require(stdout['commands'][1]['logSHA256'] == identity(raw['actual/original-negative.log'])['sha256'] and
            primary['negativeControl']['rawLog'] == identity(raw['actual/original-negative.log']) and
            primary['negativeControl']['originalExitPreserved'] == 1 and
            primary['negativeControl']['originalFrameworkFailurePreserved'] is True and
            primary['negativeControl']['method'] == METHODS[0] and
            primary['negativeControl']['qualified'] is True and
            'next controlled attempt did not enter; pending=true' in negative and
            'Attempts:1 NextAt:'+primary['negativeControl']['observedNextAt'] in negative and
            negative.endswith('FAIL\n'),
            'the original active-Kick failure and persisted future due time remain failures')
    require(compiled['schema'] == 'pinkha-go-queue-actual-compile-inputs-v1' and
            compiled['phase'] == 'candidate' and compiled['compiledDeclaredTestMethods'] == 20 and
            compiled['executedTestMethodsByThisStep'] == 0 and
            compiled['originalTestsWhollyUnchanged'] is True and
            compiled['mainCompiler']['sources'] ==
                [HISTORICAL_ROOT+'/candidate/'+name for name in
                 ('queue.go', 'queue_test.go', 'queue_retry_generation_test.go')] and
            compiled['mainCompiler']['argv'][-3:] ==
                ['./queue.go', './queue_test.go', './queue_retry_generation_test.go'] and
            len(compiled['importConfigurations']) == 2 and
            {row['role'] for row in compiled['importConfigurations']} == {'queue', 'test-main'},
            'genuine explicit three-file compilation and both queue/main import configurations')
    testmain = raw['actual/candidate-testmain.go'].decode('utf-8')
    callbacks = re.findall(r'^\s*\{"(Test[^"]+)", _test\.(Test[^}]+)\},$', testmain, re.M)
    require(len(callbacks) == 20 and all(name == callback for name, callback in callbacks) and
            len({name for name, _ in callbacks}) == 20 and set(METHODS).issubset({name for name, _ in callbacks}) and
            byte_row(compiled['generatedTestCompiler']['source']) == identity(raw['actual/candidate-testmain.go']) and
            compiled['generatedTestCompiler']['source']['matchesMetadataReference'] is True and
            byte_row(primary['builds'][1]['compilation']['proof']) == identity(raw['actual/candidate-compilation.json']) and
            primary['builds'][1]['compilation']['binary'] == compiled['binary'],
            'twenty genuine generated callbacks and exact accepted candidate binary provenance')
    checks = composite['independentRootChecks']
    require(checks['actualExitCodes'] == [0, 1, 0, 0] and checks['allFourNormalGroups'] is True and
            checks['compiledOriginalAndGeneratedSourceProofsJoined'] is True and
            checks['baselineExactOriginalFailure'] is True and
            sorted(checks['actualSelectedStarts']) == sorted(checks['actualSelectedPasses']) == sorted(METHODS) and
            checks['failures'] == checks['skips'] == 0 and checks['noAdditionalCompilerOrTestInvocation'] is True,
            'Root independent retained-artifact qualification agrees with every retained event')
    files = {row['relativePath']: byte_row(row) for row in composite['files']}
    require(len(files) == len(composite['files']) == 41 and
            files['candidate/queue.go'] == identity(raw['payloads/queue.go']) and
            files['baseline/queue.go'] == identity(raw['before/queue.go']) and
            files['candidate/queue_test.go'] == files['baseline/queue_test.go'] ==
                identity(raw['before/queue_test.go']) and
            files['candidate/queue_retry_generation_test.go'] == files['baseline/queue_retry_generation_test.go'] ==
                identity(raw['payloads/queue_retry_generation_test.go']) and
            files['compiled-inputs/candidate-compilation.json'] == identity(raw['actual/candidate-compilation.json']) and
            files['binaries/candidate.test'] == byte_row(compiled['binary']),
            'accepted component sources are exactly the two adopted actions and unchanged original tests')
    return {
        'scope': 'RETAINED_ACTUAL_QUEUE_COMPONENT_ONLY',
        'actualJob': composite['actualJob'], 'primary': identity(raw['actual/result.json']),
        'terminalCandidate': identity(raw['actual/terminal-candidate.json']),
        'qualifiedStdout': identity(raw['actual/qualified-stdout.json']),
        'rootComposite': identity(raw['actual/root-composite-qualification.json']),
        'sourceController': CONTROLLER, 'candidateCompilation': identity(raw['actual/candidate-compilation.json']),
        'retainedCandidateBinary': byte_row(compiled['binary']),
        'actualMethods': list(METHODS), 'actualPasses': 10, 'reexecutedMethods': 0,
        'originalNegativeExit': 1, 'provisionalStatusesPreserved': True,
        'nativeOrCloudAcceptance': False, 'queueCacheOrRAMAccess': False,
        'historicalProcessIDsProbedOrSignaled': False,
        'orderlyReopenIsNotCrashProof': True}


def admit_composition(admitted, asset_root, pin, identity, result):
    asset_root = Path(asset_root)
    raw = {}
    for name, row in ASSETS.items():
        require(name and not name.startswith('/') and '..' not in Path(name).parts,
                'closed fixed queue public asset path')
        value = pin(asset_root/name, row['sha256'], row['bytes'], mode=row['mode'])
        require(identity(value) == byte_row(row), 'whole exact accepted queue asset')
        raw[name] = value
    adoption = json.loads(raw['ADOPTION_MAP.json'])
    require(adoption['protocol'] == 'FILES_QUEUE_ACTIVE_RETRY_EXACT_ADOPTION_V1' and
            adoption['sourceParentCommit'] == '412d8e77e54ddd4c8f138643d4d4bab18c684aec' and
            adoption['actions'] == ACTIONS and adoption['appliesAutomatically'] is False,
            'preserved prospective two-action plan is not itself execution acceptance')
    retained = admit_retained_component(raw, identity)
    production = json.loads(raw['maps/native-production-source.json'])
    candidate = json.loads(raw['maps/native-qualification-source.json'])
    sdk_production = json.loads(raw['maps/sdk-production-source.json'])
    sdk_candidate = json.loads(raw['maps/sdk-qualification-source.json'])
    for key, value in (('nativeProduction', production), ('nativeQualification', candidate),
                       ('sdkProduction', sdk_production), ('sdkQualification', sdk_candidate)):
        expected = EXPECTED_MAPS[key]
        require(set(value) == {'files', 'modes'} and set(value['files']) == set(value['modes']) and
                len(value['files']) == expected['files'] and
                identity(canonical(value)) == byte_row(expected),
                'complete exact final queue-adopted source map')
    require(identity(canonical(admitted['production'])) == byte_row(adoption['maps']['nativeProduction']['base']) and
            identity(canonical(admitted['candidate'])) == byte_row(adoption['maps']['nativeQualification']['base']) and
            apply_actions(admitted['production'], False) == production and
            apply_actions(admitted['candidate'], True) == candidate and
            apply_actions(production, False, inverse=True) == admitted['production'] and
            apply_actions(candidate, True, inverse=True) == admitted['candidate'] and
            projected_sdk(production) == sdk_production and projected_sdk(candidate) == sdk_candidate,
            'two exact forward/inverse actions and full SDK projections preserve the entire native64 composition')
    old_test = adoption['retainedOriginalTests']
    require(identity(raw['before/queue.go']) == byte_row(ACTIONS[0]['before']) and
            identity(raw['before/queue_test.go']) == byte_row(old_test) and
            candidate['files'][OLD_TEST] == byte_row(old_test) and candidate['modes'][OLD_TEST] == old_test['mode'] and
            result['combinedSourceSelection']['counts'] == {'parents': 31, 'children': 33, 'events': 64},
            'original queue tests and all64 selected events remain unchanged')
    overlay = dict(admitted['overlay'])
    require(len(overlay) == 30 and QUEUE not in overlay and NEW_TEST not in overlay,
            'exact prior thirty native64 overlays do not overlap the two queue paths')
    overlay[QUEUE] = raw['payloads/queue.go']
    overlay[NEW_TEST] = raw['payloads/queue_retry_generation_test.go']
    require(len(overlay) == 32 and all(identity(value) == candidate['files'][name]
            for name, value in overlay.items()), 'all thirty-two final full source bodies match qualification')
    selected_names = {row['test'] for row in result['combinedSourceSelection']['events']}
    require(not selected_names.intersection(METHODS), 'retained queue10 are not selected as new64 evidence')
    proof = {
        'protocol': PROTOCOL, 'completeForwardAndInverse': True, 'fullSDKProjections': True,
        'sourceActions': ACTIONS, 'productionMap': EXPECTED_MAPS['nativeProduction'],
        'qualificationMap': EXPECTED_MAPS['nativeQualification'],
        'sdkProductionMap': EXPECTED_MAPS['sdkProduction'],
        'sdkQualificationMap': EXPECTED_MAPS['sdkQualification'],
        'sourceFiles': 1658, 'productionFiles': 1648, 'sdkSourceFiles': 758, 'sdkProductionFiles': 755,
        'effectiveOverlayPaths': 32, 'unchangedNewSelectedEvents': 64, 'queueMethodsSelectedAgain': 0,
        'retainedComponent': retained, 'publicAssets': ASSETS}
    result['queueSourceAdmission'] = proof
    result['retainedQueueComponent'] = retained
    manifest = {
        'protocol': 'pinkha-native64-plus-accepted-queue-source-manifest-v1',
        'status': 'SOURCE_COMPOSED_REQUIRES_ACTUAL_NATIVE64_QUALIFICATION',
        'priorNative64Manifest': admitted['manifest'], 'acceptedQueue': proof,
        'fullSourceCounts': {'base': 1638, 'production': 1648, 'qualification': 1658,
                            'sdkProduction': 755, 'sdkQualification': 758}}
    return dict(admitted, production=production, candidate=candidate, overlay=overlay, manifest=manifest)
