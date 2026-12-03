import base64
import collections
import gzip
import hashlib
import json
from pathlib import Path
import re
import zipfile

ROOT = Path('/workspace/scratch/ae335eba85e3/apple_release/full-application-original-custody-2')
ARCHIVE = ROOT / 'application.evidence.original.zip'
EVIDENCE = '/Users/runner/work/_temp/pinkha-application-46437443045-1/evidence/'
SOURCE = '2a989413bf5f5c85c90c00a1d0f290e19dcf560e'
SDK = '9e35545895e5da16fc7f8e961ee6d42cc75e2140'


def sha(body):
    return hashlib.sha256(body).hexdigest()


def ref(name, body):
    return {'member': name, 'bytes': len(body), 'sha256': sha(body),
            'git': hashlib.sha1(b'blob ' + str(len(body)).encode() + b'\0' + body).hexdigest()}


def put(name, body):
    path = ROOT / name
    with path.open('xb') as stream:
        stream.write(body)
    assert path.read_bytes() == body
    return ref(name, body)


def json_bytes(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + '\n').encode()


with zipfile.ZipFile(ARCHIVE) as archive:
    def raw(name):
        return archive.read(name)

    def data(name):
        return json.loads(raw(name))

    def original_ref(value):
        assert value['path'].startswith(EVIDENCE)
        name = value['path'][len(EVIDENCE):]
        body = raw(name)
        assert len(body) == value['bytes'] and sha(body) == value['sha256']
        return ref(name, body)

    failure = data('failure.json')
    assert failure['status'] == 'FAIL' and failure['sourceCommit'] == SOURCE
    direct, observed = [], []
    original_results = []
    for command in failure['commands']:
        name = command['name']
        if 'originalResult' in command:
            result_ref = original_ref(command['originalResult'])
            result = data(result_ref['member'])
            assert result['status'] == result['commandStatus'] == command['status'] == 'PASS_COMMAND'
            assert result['exitCode'] == 0 and result['ownedGroupPresentAfterExit'] is False
            assert result['ownedGroupObservationStatus'] == 'ABSENT_ESRCH'
            assert not result['cleanupErrors'] and not result['termination']
            closure_name = 'application-owned/' + name + '/witnessed-descendant-closure.json'
            closure = data(closure_name)
            assert closure['closed'] and not closure['failures']
            assert all(row['closed'] for row in closure['processes'])
            assert all(row['positiveAbsence'] for row in closure['observedGroups'])
            assert all(row['positiveAbsence'] and not row['signalAuthority'] for row in closure['unadmittedObservations'])
            assert not any(row['signals'] for row in closure['processes'])
            observed.append({'name': name, 'result': result_ref,
                             'closure': ref(closure_name, raw(closure_name)),
                             'rootPID': result['pid'], 'rootPGID': result['pgid'],
                             'ownedProcesses': len(closure['processes']),
                             'provisionalObservations': len(closure['unadmittedObservations']),
                             'observedGroups': len(closure['observedGroups']),
                             'closed': True, 'signals': 0,
                             'accounting': closure['processRecordAccounting']})
        else:
            prefix = 'commands/' + name + '/'
            result_bytes = raw(prefix + 'result.json')
            result = json.loads(result_bytes)
            assert result == command
            exit_bytes = raw(prefix + 'process-exit.json')
            assert sha(exit_bytes) == result['processExitReceiptSHA256']
            assert result['sourceCommit'] == SOURCE and result['ownedGroupAbsent'] is True
            assert not result['cleanupErrors'] and not result['termination']
            assert result['controllerError'] is None and result['stopReason'] is None
            log = raw(prefix + 'original.log')
            assert len(log) == result['logBytes'] and sha(log) == result['logSHA256']
            assert (result['status'], result['exitCode']) == (('FAIL', 65) if name == 'app' else ('PASS_EXIT_0', 0))
            direct.append({'name': name, 'result': ref(prefix + 'result.json', result_bytes),
                           'processExit': ref(prefix + 'process-exit.json', exit_bytes),
                           'log': ref(prefix + 'original.log', log), 'pid': result['pid'],
                           'pgid': result['pgid'], 'ownedGroupAbsent': True,
                           'exitCode': result['exitCode'], 'status': result['status']})
            for leaf in ('command.json', 'result.json', 'process-exit.json'):
                member = prefix + leaf
                body = raw(member)
                original_results.append({**ref(member, body), 'base64': base64.b64encode(body).decode('ascii')})
    assert len(direct) == 177 and len(observed) == 3
    assert len(failure['commands']) == 180

    marker = data('application-originals/after-resolve.marker.json')
    physical = data('application-source-after-resolve.json')
    assert marker['revision'] == physical['revision'] == SDK
    assert marker['applicationSourceCount'] == 533
    assert marker['inventory'] == physical['inventory']
    catalog = data('application-originals/committed-native-catalog.original.json')
    assert sha(raw('application-originals/committed-native-catalog.original.json')) == 'add212d25fd778de3fa12d9293baa1ea2e0505cd61167bb8e7d9755ade9625d7'
    installed = data('application-originals/after-resolve.native-installation.json')
    modules = []
    for target in ('ExpoUI', 'ExpoAsset'):
        item = next(row for row in catalog['artifacts'] if row['target'] == target)
        assert installed['paths'][item['installPath']] == item['checksum']
        prefix = item['installPath'] + '/'
        module_rows = {k:v for k,v in marker['inventory'].items()
                       if k.startswith(prefix) and '/Modules/' in k}
        interface_rows = {k:v for k,v in marker['inventory'].items()
                          if k.startswith(prefix) and k.endswith('.swiftinterface')}
        assert not interface_rows
        simulator = prefix + 'ios-arm64_x86_64-simulator/' + target + '.framework/Modules/' + target + '.swiftmodule/'
        assert simulator + 'arm64-apple-ios-simulator.swiftmodule' in module_rows
        modules.append({'target': target, 'catalogOriginalRow': item,
                        'physicalModuleRows': module_rows, 'swiftinterfaceRows': interface_rows,
                        'absenceScope': 'Complete actual installed inventory under this exact XCFramework; no external archive fetched',
                        'producerCompiler': None, 'producerSDK': None,
                        'compilerAndSDKAbsenceReason': 'The retained catalog and physical inventory do not record the compiler/SDK which serialized these modules.'})

    before, effective = data('source-before.json'), data('source-after-resolve.json')
    assert before['commit'] == effective['commit'] == SOURCE
    assert before['tree'] == effective['tree'] == '9400dbb9d8ad22cfb8539bbf93d990cc291254e0'
    assert before['status'] == ''
    changed = [name for name in set(before['files']) | set(effective['files']) if before['files'].get(name) != effective['files'].get(name)]
    assert changed == ['Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved']
    checkout = data('application-checkouts-after-resolve.json')
    assert len(checkout['checkouts']) == 78 and checkout['localPackages'] == {'hanlin':'Dependencies/Hanlin'}
    assert checkout['workspaceState']['bytes'] == checkout['workspaceStateOriginal']['bytes']
    assert checkout['workspaceState']['sha256'] == checkout['workspaceStateOriginal']['sha256']
    assert checkout['actualResolvedLock']['bytes'] == checkout['actualResolvedLockOriginal']['bytes']
    assert checkout['actualResolvedLock']['sha256'] == checkout['actualResolvedLockOriginal']['sha256']
    workspace_ref = original_ref(checkout['workspaceStateOriginal'])
    lock_ref = original_ref(checkout['actualResolvedLockOriginal'])
    head_commands = [row for row in failure['commands'] if re.fullmatch(r'application-after-resolve-\d+-head', row['name'])]
    assert len(head_commands) == 78
    actual_paths = set()
    for head_command in head_commands:
        argv = head_command['argv']
        assert argv[:7] == ['git', '-c', 'core.fsmonitor=false', '-c', 'core.trustctime=true', '--no-replace-objects', '-C']
        assert argv[8:] == ['rev-parse', 'HEAD'] and len(argv) == 10
        path = argv[7]
        assert path not in actual_paths
        actual_paths.add(path)
        matches = [(identity, row) for identity, row in checkout['checkouts'].items() if row['path'] == path]
        assert len(matches) == 1
        identity, row = matches[0]
        name = head_command['name']
        assert raw('commands/' + name + '/original.log').decode().strip() == row['revision']
        status_name = name[:-4] + 'status'
        status = data('commands/' + status_name + '/result.json')
        assert status['argv'] == argv[:8] + ['status', '--porcelain=v1', '--untracked-files=all']
        assert raw('commands/' + status_name + '/original.log') == b''
    assert actual_paths == {row['path'] for row in checkout['checkouts'].values()}
    resolution = data('application-resolution-before-compiler.json')
    assert resolution['status'] == 'PASS_GENUINE_FULL_APPLICATION_RESOLUTION_PENDING_COMPILER'
    assert resolution['genuineResolverInvocations'] == 1 and resolution['sourceFilesOtherThanLockUnchanged'] is True

    log = raw('commands/app/original.log')
    lines = log.decode().splitlines()
    errors = [{'line':i+1,'text':s} for i,s in enumerate(lines) if re.match(r'^/[^\n]+:\d+:\d+: error:',s)]
    assert len(errors) == 2 and {x['line'] for x in errors} == {93214, 93225}
    candidates = [{'line':i+1,'text':s,'genuineCompilerError':bool(re.match(r'^/[^\n]+:\d+:\d+: error:',s))}
                  for i,s in enumerate(lines) if 'error:' in s]
    warnings = [{'line':i+1,'text':s} for i,s in enumerate(lines) if re.search(r'(^|:\d+:\d+: |: )warning:',s)]
    copy_blocks = []
    for index, line in enumerate(lines):
        if line.startswith('ProcessXCFramework ') and any('/' + target + '.xcframework ' in line for target in ('ExpoUI','ExpoAsset')):
            copy_blocks.append({'startLine':index+1,'endLine':index+3,'text':'\n'.join(lines[index:index+3])+'\n'})
    assert len(copy_blocks) == 4
    log_gzip = gzip.compress(log, mtime=0)
    assert gzip.decompress(log_gzip) == log
    log_packed = put('app.compiler.original.log.gz', log_gzip)
    log_packed['uncompressedOriginal'] = ref('commands/app/original.log', log)
    warning_ref = put('compiler-warning-lines.json', json_bytes({'source':ref('commands/app/original.log',log),'rows':warnings}))
    direct_bundle = put('direct-command-originals.base64.json', json_bytes({'schema':'whole-original-command-leaves-base64-v1','originals':original_results}))
    closure_ref = put('whole-command-closure-review.json', json_bytes({
        'status':'WHOLE_ORIGINAL_RESULTS_AND_POSITIVE_OWNED_CLOSURES_VERIFIED',
        'originalFailure':ref('failure.json',raw('failure.json')),
        'directResults':direct,'observedOriginalPhases':observed,
        'directCount':177,'observedPhaseCount':3,'commandTotal':180,
        'signals':0,'appSuccess':False,
        'unobservedXcodeDescendantClosureClaimed':False,
        'originalDirectCommandBundle':direct_bundle}))
    review = {
        'schema':'pinkha-full-application2-original-causal-review-v1',
        'status':'ACTUAL_APP_COMPILE_FAILURE_SDK_MISMATCH_NOT_PRODUCT_ACCEPTANCE',
        'run':{'id':46437443045,'attempt':1,'job':141913116342,'workflow':435703486,'sourceCommit':SOURCE},
        'artifact':{'id':15391862817,'bytes':455121415,'sha256':'3798e36ea41e9bc081730fa4410204ace9efdb1d8db50f88d3ae3d0a9726446d'},
        'originalFailure':ref('failure.json',raw('failure.json')),
        'wholeCompilerLog':log_packed,'genuineErrors':errors,'allErrorStringCandidates':candidates,
        'warnings':warning_ref,'firstCausalModule':'HanlinExpoRuntime',
        'literalCause':'ARM64 ExpoUI and ExpoAsset serialized Swift modules: SDK does not match. x86_64 alternatives separately report built for incompatible target.',
        'compilerCommand':ref('commands/app/command.json',raw('commands/app/command.json')),
        'compilerResult':ref('commands/app/result.json',raw('commands/app/result.json')),
        'compilerExit':ref('commands/app/process-exit.json',raw('commands/app/process-exit.json')),
        'consumerToolchain':{name: {'original':ref('commands/'+name+'/original.log',raw('commands/'+name+'/original.log')),'text':raw('commands/'+name+'/original.log').decode()}
                             for name in ('xcode-version','swift-version','xcode-sdks')},
        'modules':modules,'originalXCFrameworkProcessingBlocks':copy_blocks,
        'physicalMarker':ref('application-originals/after-resolve.marker.json',raw('application-originals/after-resolve.marker.json')),
        'physicalSnapshot':ref('application-source-after-resolve.json',raw('application-source-after-resolve.json')),
        'catalog':ref('application-originals/committed-native-catalog.original.json',raw('application-originals/committed-native-catalog.original.json')),
        'producerToolchainKnown':False,'later5faHostToolchainAttributedToOriginalModules':False,
        'buildProductCopiesSeparatelyHashedAfterFailure':False,
        'successfulEarlierStages':{'a2uiApproval':ref('a2ui-plugin-approval-before-app.json',raw('a2ui-plugin-approval-before-app.json')),
                                  'selected13Installation':ref('application-materialization-before-compiler.json',raw('application-materialization-before-compiler.json')),
                                  'genuineResolution':ref('application-resolution-before-compiler.json',raw('application-resolution-before-compiler.json')),
                                  'actualRemotePins':78,'actualLocalPackages':checkout['localPackages'],
                                  'all78PhysicalHEADAndCleanLogsVerified':True,'resolvedLock':lock_ref,'workspaceState':workspace_ref},
        'sourceChangedPathsBeforeCompiler':changed,'commandClosures':closure_ref,
        'applicationTestsExecuted':0,'fullApplicationBuildPassed':False,'stage1UIBuildExecuted':False,
        'sourceMutationByQualification':False,'newCompileOrDownloadByQualification':False,
        'scope':'Read original immutable ZIP only. Native framework producer toolchain remains unknown; no new binary, source fix, native rebuild, full App, runtime, or release acceptance.'}
    result = put('causal-qualification.json', json_bytes(review))
    print(json.dumps({'qualification':result,'closure':closure_ref,'wholeCompilerLog':log_packed,'warningCount':len(warnings),
                      'errors':len(errors),'commands':180,'moduleCount':2,'interfaceFiles':0}))
