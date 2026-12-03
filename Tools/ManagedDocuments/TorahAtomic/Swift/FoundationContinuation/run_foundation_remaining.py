#!/usr/bin/env python3
"""SOURCE ONLY until a fresh root admission: original c9 remaining phases.

Reuses exact passed Engine4 and failed first-run custody. No resolver, original
c9 main, native runtime, source installation or reversion, cache fallback, or automatic retry.
"""
from pathlib import Path
from datetime import datetime, timezone
import argparse
import fcntl
import hashlib
import importlib.util
import io
import json
import os
import platform
import pwd
import re
import shutil
import stat
import subprocess
import sys
import time
import zipfile

BASE_SOURCE = '5e1067b06e7ad5f9e274bca7af7aea8f0e73ee63'
CORRECTED_SOURCE = '5704ac85a9b543f97ace473bc967aa5c6b79e4c5'
CORRECTED_PARENT = 'c9c57567b5e941977e2854829407f155ae350414'
C9_SHA = 'ba688a791cc5d5a0c3c6008cc4a90cd2132805b83e9a0f0571682951883f21ef'
PARTIAL_SHA = '4793e6ac94f5e9376381e9833b016cef1f33303d6f9c676c40d81c8f68ed4896'
DELTA_PATH = 'Modules/PinkhaAnyIntegration/Sources/PinkhaAnyIntegration/AnyTorahAssociationRepository.swift'
BEFORE_SHA = 'b57535d2afc1bf533fd143bdfef7306678eb5d413e4e3aabad0e6c6d7d5dcfb5'
AFTER_SHA = 'ca80e46b030789ffb3434e524dda523af6e5933cc4a635470978f98036a62f0b'
LOCK_SHA = 'b48cae09736b43b12b728a5d73e48a78dd833219e8570fb44fb7cb132e347839'
WORKSPACE = Path('/Users/m1/builds/pro02-unified-documents-sdk-20261201')
EVIDENCE_PARENT = Path('/Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor')
MAX_JSON = 8 * 1024 * 1024
SUCCESS = 'PASS_REMAINING_TWELVE_AND_THREE_SSE_REQUIRES_ROOT_JOIN'
RECEIPT_ROLES = ('admission', 'result', 'enginePhase', 'engineProcess', 'engineLog',
                 'failedIntegrationProcess', 'failedIntegrationLog', 'closedCustody', 'closedArchive')
IMPORT_ROLES = (
    ('PinkhaAnyHost', 'PinkhaAnyHostTests', 'ExternalTorahQuoteCompileFixture', 'host-seven'),
    ('PinkhaAnyHost', 'PinkhaAnyHostTests', 'ExternalStructuralHostScopeCompileFixture', 'host-seven'),
    ('PinkhaAnyHost', 'PinkhaAnyHostTests', 'ExternalStructuralCompleteWindowCompileFixture', 'host-seven'),
    ('PinkhaAnyEngine', 'PinkhaAnyEngineTests', 'AnyTorahQuoteWireTests', 'engine-four-reused'),
    ('PinkhaAnyIntegration', 'PinkhaAnyIntegrationTests', 'AnyTorahTaggedListingTests', 'integration-five'),
    ('PinkhaAnyIntegration', 'PinkhaAnyIntegrationTests', 'AnyTorahJoinedListingTests', 'integration-five'))


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def sha(body):
    return hashlib.sha256(body).hexdigest()


def read_owned(path, maximum=MAX_JSON):
    p = Path(path)
    require(p.is_absolute() and p.resolve() == p, 'input-path-not-canonical')
    s = p.lstat()
    require(stat.S_ISREG(s.st_mode) and s.st_uid == 501 and s.st_size <= maximum,
            'input-not-owned-regular-bounded-file')
    body = p.read_bytes()
    require(len(body) == s.st_size and len(body) <= maximum, 'input-changed-during-read')
    return body


def pinned(row, expected=None, maximum=MAX_JSON):
    require(type(row) is dict and set(row) == {'path', 'bytes', 'sha256'}, 'invalid-file-pin')
    require(type(row['bytes']) is int and row['bytes'] > 0 and
            re.fullmatch('[0-9a-f]{64}', row['sha256']) is not None, 'invalid-file-pin-values')
    if expected is not None:
        require(all(row[k] == expected[k] for k in ('bytes', 'sha256')), 'wrong-exact-proof-pin')
    body = read_owned(row['path'], maximum)
    require(len(body) == row['bytes'] and sha(body) == row['sha256'], 'file-pin-mismatch')
    return body


def load_c9(row):
    require(row['bytes'] == 46866 and row['sha256'] == C9_SHA, 'wrong-original-c9-helper')
    pinned(row)
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location('original_c9_remaining_helpers', row['path'])
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)  # Original __main__ guard; never call its main.
    require(module.SOURCE == BASE_SOURCE and module.WORKSPACE == WORKSPACE and
            module.EVIDENCE_PARENT == EVIDENCE_PARENT and module.DRAIN_RESERVE_SECONDS == 125 and
            module.MAX_RECEIPT_BYTES == MAX_JSON and module.RECEIPT_RESERVE_BYTES == 16 * 1024**2,
            'original-helper-constants-changed')
    return module


def validate_prior(c9, a, plan):
    require(set(a['prior']) == set(RECEIPT_ROLES), 'prior-proof-role-closure')
    bodies = {role: pinned(a['prior'][role], plan['prior'][role]) for role in RECEIPT_ROLES}
    review_body = pinned(a['partialRootReview'], plan['partialRootReview'])
    require(sha(review_body) == PARTIAL_SHA, 'wrong-root-partial-review')
    review = json.loads(review_body)
    require(review['contract'] == 'pro02-root-foundation-partial-result-review-v1' and
            review['state'] == 'ENGINE_FOUR_PASS_INTEGRATION_COMPILE_FAILED_NO_AUTO_RETRY' and
            review['engineFourReuseAcceptedForUnchangedEngineSourcesDependenciesToolchainAndInputs'] is True and
            review['productSourceCommit'] == BASE_SOURCE and review['controllerSHA256'] == C9_SHA and
            review['integrationMethodsExecuted'] == review['hostMethodsExecuted'] ==
            review['SSEScenariosExecuted'] == 0 and review['ordinaryImportClosureQualified'] is False,
            'partial-review-not-exact-reuse-authority')
    mapping = {'admission': 'actualAdmission', 'result': 'actualResult',
               'enginePhase': 'originalEnginePhase', 'engineProcess': 'originalEngineProcess',
               'engineLog': 'originalEngineLog', 'failedIntegrationProcess': 'originalFailedIntegrationProcess',
               'failedIntegrationLog': 'originalFailedIntegrationLog', 'closedArchive': 'actualClosedOutputArchive'}
    for role, key in mapping.items():
        require(all(review[key][k] == plan['prior'][role][k] for k in ('bytes', 'sha256')),
                'partial-review-proof-disagreement')
    prior = json.loads(bodies['admission'])
    result = json.loads(bodies['result'])
    phase = json.loads(bodies['enginePhase'])
    process = json.loads(bodies['engineProcess'])
    failed = json.loads(bodies['failedIntegrationProcess'])
    custody = json.loads(bodies['closedCustody'])
    require(prior['contract'] == 'pinkha-torah-foundation-admission-v1' and prior['mode'] == 'test' and
            prior['state'] == 'ROOT_ADMITTED_SINGLE_INVOCATION' and prior['runnerSHA256'] == C9_SHA and
            result['contract'] == 'pinkha-torah-foundation-result-v1' and
            result['state'] == 'FAIL_RETAINED_NO_RETRY' and result['sourceCommit'] == BASE_SOURCE and
            result['runnerSHA256'] == C9_SHA and result['admissionSHA256'] == sha(bodies['admission']) and
            result['phases'] == [phase], 'actual-partial-run-not-exact')
    require(set(phase) == set(process) | {'selection', 'sourceAfter'} and
            all(phase[key] == value for key, value in process.items()), 'engine-process-phase-disagreement')
    for observed, log_role, exit_code in ((process, 'engineLog', 0), (failed, 'failedIntegrationLog', 1)):
        require(observed['exitCode'] == exit_code and observed['ownedGroupGone'] is True and
                observed['timedOut'] is False and observed['termination'] == [] and
                observed['executionError'] is None and observed['executionErrors'] == [] and
                type(observed['pid']) is int and observed['pid'] > 0 and
                observed['processGroup'] == observed['pid'] and
                observed['logBytes'] == len(bodies[log_role]) and observed['logSHA256'] == sha(bodies[log_role]),
                'original-process-or-log-not-closed')
        require(len(observed['resources']) >= 2, 'original-process-resources-missing')
        for sample in observed['resources']:
            c9.require_resource_observation(sample)
    engine_selection = c9.selected_results(bodies['engineLog'].decode(), c9.PHASES[0][2], c9.PHASES[0][3])
    require(engine_selection == phase['selection'] == review['engineSelection'], 'engine-four-proof-disagrees')
    # The exact retained log includes Swift's ANSI SGR highlighting inside the
    # source expression. Remove only those display codes for this diagnostic
    # predicate; custody and every digest still use the original raw bytes.
    failure_text = re.sub(r'\x1b\[[0-9;]*m', '', bodies['failedIntegrationLog'].decode())
    require("actor-isolated property 'generation' cannot be accessed from outside of the actor" in failure_text and
            'let generation = session.generation' in failure_text and
            not re.search(r"Test Case '[^']+' started|Test [A-Za-z_][A-Za-z_0-9]*\(\) started", failure_text),
            'retained-integration-failure-not-the-reviewed-compile-boundary')
    require(custody['contract'] == 'pro02-foundation-components-failure-custody-v1' and
            custody['originalJobID'] == review['actualJob']['id'] and
            custody['currentSource'] == review['sourceAfterReadonlyVerification'] == phase['sourceAfter'] and
            custody['currentDependencies'] == review['dependenciesAfterReadonlyVerification'] == result['dependenciesBefore'],
            'original-post-failure-custody-disagrees')
    expected_members = {plan['prior'][role]['name']: bodies[role] for role in RECEIPT_ROLES
                        if role != 'closedArchive'}
    with zipfile.ZipFile(io.BytesIO(bodies['closedArchive'])) as archive:
        require(len(archive.namelist()) == len(expected_members) and set(archive.namelist()) == set(expected_members),
                'original-closed-archive-member-closure')
        for name, body in expected_members.items():
            require(archive.read(name) == body, 'original-archive-member-body-mismatch')
    members = {row['path']: row for row in custody['members']}
    require(set(members) == set(expected_members) - {'closed-custody.json'}, 'custody-member-closure')
    for name, row in members.items():
        require(row['bytes'] == len(expected_members[name]) and row['sha256'] == sha(expected_members[name]),
                'custody-member-digest-mismatch')
    require(prior['toolchain'] == result['toolchain'] == plan['toolchain'] and
            prior['native'] == plan['native'] and prior['sourceArchive'] == plan['sourceArchive'] and
            prior['sourceManifest'] == plan['sourceManifest'] and
            prior['resolverResult'] == plan['resolverResult'] and
            prior['resolverRootReview'] == plan['resolverRootReview'] and prior['resolverRootReviewAccepted'] is True,
            'original-toolchain-native-resolver-inputs-changed')
    reuse = {'state': 'REUSED_EXACT_ORIGINAL_FOUR_NO_NEW_ENGINE_TEST_INVOCATION',
             'partialRootReviewSHA256': sha(review_body), 'originalAdmissionSHA256': sha(bodies['admission']),
             'originalFailedResultSHA256': sha(bodies['result']), 'originalJob': review['actualJob'],
             'phaseSHA256': sha(bodies['enginePhase']), 'processSHA256': sha(bodies['engineProcess']),
             'logSHA256': sha(bodies['engineLog']), 'selection': engine_selection,
             'sourceAfter': phase['sourceAfter'], 'dependencies': result['dependenciesBefore'],
             'originalPID': process['pid'], 'originalGroupDrained': True,
             'failedIntegrationProcessSHA256': sha(bodies['failedIntegrationProcess']),
             'failedIntegrationLogSHA256': sha(bodies['failedIntegrationLog']),
             'closedCustodySHA256': sha(bodies['closedCustody']), 'closedArchiveSHA256': sha(bodies['closedArchive'])}
    return prior, result, review, reuse


def validate_compiled_discovery(c9, a, plan, prior):
    # The archive contains original failure/discovery metadata, never a new
    # test pass or a substitute test binary. It is already root-custodied.
    pins = a['invocationPrerequisites']
    expected = plan['invocationPrerequisites']
    require(set(pins) == {'closedArchive', 'rootImportReadback'}, 'compiled-proof-pin-closure')
    packet = pinned(pins['closedArchive'], expected['closedArchive'])
    imported = json.loads(pinned(pins['rootImportReadback'], expected['rootImportReadback']))
    members = {row['name']: row for row in expected['members']}
    with zipfile.ZipFile(io.BytesIO(packet)) as archive:
        require(len(archive.namelist()) == len(members) == 13 and
                set(archive.namelist()) == set(members), 'compiled-proof-member-closure')
        bodies = {name: archive.read(name) for name in members}
    for name, body in bodies.items():
        require(len(body) == members[name]['bytes'] and sha(body) == members[name]['sha256'],
                'compiled-proof-member-mismatch')
    custody = json.loads(bodies['closed-custody.json'])
    result = json.loads(bodies['continuation-r1/result.json'])
    old_admission = json.loads(bodies['continuation-r1/admission.json'])
    discovery = json.loads(bodies['discovery-r1/result.json'])
    process = json.loads(bodies['continuation-r1/integration-five-process.json'])
    require(imported['contract'] == 'pro02-foundation-compile-discovery-import-v1' and
            imported['state'] == 'ACTUAL_MAC_FAILURE_AND_DISCOVERY_BYTES_IMPORTED_NO_NEW_TEST_PASS' and
            all(imported['packet'][k] == expected['closedArchive'][k] for k in ('bytes', 'sha256')) and
            imported['compilerInvoked'] is False and imported['testInvoked'] is False,
            'compiled-proof-import-not-original')
    require(custody['contract'] == 'pro02-foundation-corrected-compile-discovery-custody-v1' and
            custody['productSource'] == CORRECTED_SOURCE and custody['sourceFiles'] == 496 and
            custody['sourceInventorySHA256'] == plan['effectiveInventoryAfterSHA256'] and
            custody['dependencies'] == plan['dependencies'] and custody['noHostOrSSEExecution'] is True and
            custody['futureRerun'] is None, 'compiled-custody-scope-mismatch')
    require({r['path']: (r['bytes'], r['sha256']) for r in custody['members']} ==
            {name: (row['bytes'], row['sha256']) for name, row in members.items()
             if name != 'closed-custody.json'}, 'compiled-custody-member-disagreement')
    require(result['contract'] == 'pinkha-torah-foundation-continuation-result-v1' and
            result['state'] == 'FAIL_RETAINED_NO_RETRY' and result['productSourceCommit'] == CORRECTED_SOURCE and
            result['runnerSHA256'] == plan['previousControllerSHA256'] and
            result['admissionSHA256'] == sha(bodies['continuation-r1/admission.json']) and
            result['failure'] == {'type': 'RuntimeError', 'message': 'integration-test-framework-mismatch'} and
            result['phases'] == [] and result['newMethodCount'] == result['newSSEScenarioCount'] == 0 and
            result['finalSourceCheck'] == plan['existingCorrectedSource'] and
            result['sourceDelta']['sourceAfter'] == result['finalSourceCheck'] and
            result['dependenciesBefore'] == result['finalDependenciesCheck'] == custody['dependencies'] and
            result['toolchain'] == prior['toolchain'], 'compiled-attempt-not-the-retained-zero-selection')
    require(set(old_admission['prior']) == set(a['prior']) and
            all(old_admission['prior'][role][key] == a['prior'][role][key]
                for role in a['prior'] for key in ('bytes', 'sha256')) and
            all(old_admission['partialRootReview'][key] == a['partialRootReview'][key]
                for key in ('bytes', 'sha256')) and
            result['nativeInputSHA256'] == prior['native']['input']['sha256'] and
            result['nativeResultSHA256'] == prior['native']['result']['sha256'] and
            result['nativeRootReviewSHA256'] == prior['native']['rootReview']['sha256'] and
            result['quoteVectorsManifestSHA256'] == prior['native']['vectorsManifest']['sha256'] and
            result['completeVectorsManifestSHA256'] == prior['native']['completeVectorsManifest']['sha256'],
            'compiled-inputs-disagree-with-original-engine-reuse')
    require(discovery['contract'] == 'pro02-original-swift-discovery-only-v1' and
            discovery['state'] == 'DISCOVERY_COMMANDS_COMPLETE_NOT_TEST_PASS' and
            discovery['productSource'] == CORRECTED_SOURCE and discovery['expectedTestExecutions'] == 0 and
            discovery['sourceBeforeSHA256'] == custody['sourceInventorySHA256'] and
            discovery['sourceAfterUnchanged'] is True and discovery['dependenciesAfterUnchanged'] is True and
            discovery['dependenciesBefore'] == custody['dependencies'] and
            [x['name'] for x in discovery['commands']] == ['default-list', 'swift-testing-list'],
            'discovery-is-not-original-list-only-proof')
    process_rows = [('continuation-r1/integration-five', process)]
    for command in discovery['commands']:
        name = 'discovery-r1/' + command['name']
        observed = json.loads(bodies[name + '-process.json'])
        require(command['process'] == observed and command['stdout'].encode() == bodies[name + '.log'],
                'discovery-result-process-log-disagreement')
        process_rows.append((name, observed))
    for name, observed in process_rows:
        require(observed['exitCode'] == 0 and observed['ownedGroupGone'] is True and
                observed['timedOut'] is False and observed['termination'] == [] and
                observed['executionError'] is None and observed['executionErrors'] == [] and
                observed['processGroup'] == observed['pid'] and observed['pid'] > 0 and
                observed['logBytes'] == len(bodies[name + '.log']) and
                observed['logSHA256'] == sha(bodies[name + '.log']), 'compiled-proof-process-not-closed')
        for sample in observed['resources']:
            c9.require_resource_observation(sample)
    failure_log = bodies['continuation-r1/integration-five.log'].decode()
    require('Build complete!' in failure_log and 'warning: No matching test cases were run' in failure_log and
            not re.search(r"Test Case '[^']+' started|Test [A-Za-z_][A-Za-z_0-9]*\(\) started", failure_log),
            'compiled-attempt-did-not-retain-exact-zero-selection')
    lists = [bodies['discovery-r1/' + name + '.log'] for name in ('default-list', 'swift-testing-list')]
    require(lists[0] == lists[1], 'original-discovery-outputs-differ')
    identifiers = [line for line in lists[0].decode().splitlines() if line.startswith('PinkhaAnyIntegrationTests.')]
    wanted = plan['integrationInvocation']['discoveredIdentifiers']
    require(len(identifiers) == len(set(identifiers)) == 178 and
            all(identifiers.count(x) == 1 for x in wanted), 'exact-five-identifiers-not-discovered')
    return {'state': 'REUSE_ACTUAL_COMPLETED_BUILD_ZERO_PREVIOUS_METHODS',
            'closedArchiveSHA256': sha(packet), 'closedCustodySHA256': sha(bodies['closed-custody.json']),
            'rootImportReadbackSHA256': pins['rootImportReadback']['sha256'],
            'failedResultSHA256': sha(bodies['continuation-r1/result.json']),
            'processSHA256': sha(bodies['continuation-r1/integration-five-process.json']),
            'logSHA256': sha(bodies['continuation-r1/integration-five.log']),
            'discoveryResultSHA256': sha(bodies['discovery-r1/result.json']),
            'discoveryLogSHA256': sha(lists[0]), 'discoveredIdentifiers': wanted,
            'source': result['finalSourceCheck'], 'testBundle': custody['testBundle'],
            'ordinaryIntegrationObjects': custody['ordinaryIntegrationObjects'],
            'testExecutionQualifiedByThesePrerequisites': False}


def verify_integration_artifacts(reuse):
    bundle = reuse['testBundle']
    root = WORKSPACE / '.build-sdk/out/Products/Debug/PinkhaAnyIntegrationTests.xctest'
    require(bundle['path'] == str(root) and root.resolve() == root and root.is_dir() and
            root.stat().st_uid == 501 and len(bundle['files']) == 16, 'compiled-bundle-root-mismatch')
    wanted = {row['relativePath']: row for row in bundle['files']}
    actual = set()
    directories = 0
    # Only the exact retained bundle is inventoried, never a cache fallback.
    for base, dirs, files in os.walk(root, followlinks=False):
        directories += 1
        require(directories <= 32, 'compiled-bundle-directory-bound')
        for name in dirs:
            directory = Path(base) / name
            require(not directory.is_symlink() and directory.resolve() == directory and
                    directory.stat().st_uid == 501, 'compiled-bundle-directory-changed')
        actual.update(str((Path(base) / name).relative_to(root)) for name in files)
        require(len(actual) <= 16, 'compiled-bundle-file-bound')
    require(actual == set(wanted) and len(wanted) == 16, 'compiled-bundle-file-closure')
    for row in bundle['files'] + reuse['ordinaryIntegrationObjects']:
        path = Path(row['path'])
        if 'relativePath' in row:
            require(path == root / row['relativePath'], 'compiled-bundle-member-path')
        body = read_owned(path, 32 * 1024 * 1024)
        info = path.lstat()
        require(len(body) == row['bytes'] and sha(body) == row['sha256'] and
                info.st_mtime_ns == row['mtimeNS'], 'compiled-artifact-changed')
        if 'mode' in row:
            require(oct(stat.S_IMODE(info.st_mode)) == row['mode'], 'compiled-bundle-mode-changed')
    return {'state': 'EXACT_ORIGINAL_BUILD_ARTIFACTS_REUSED', 'bundleFiles': 16,
            'ordinaryIntegrationObjects': 2, 'bundleInventorySHA256': sha(json.dumps(bundle, sort_keys=True).encode()),
            'executableSHA256': wanted['Contents/MacOS/PinkhaAnyIntegrationTests']['sha256'],
            'emptyCodeSignatureMarkersRetained': True}


def verified_source(c9, rows, derived, corrected):
    actual = c9.inventory()  # Original owner, regular-file, roots and mode checks unchanged.
    require(len(actual) == 496 and len({x['path'] for x in actual}) == 496 and
            {x['path'] for x in actual} == set(rows), 'effective-496-source-path-closure')
    for row in actual:
        wanted = derived if row['path'] == c9.LOCK else rows[row['path']]
        if corrected and row['path'] == DELTA_PATH:
            wanted = {'bytes': 36216, 'sha256': AFTER_SHA, 'mode': '100644'}
        require(all(row[key] == wanted[key] for key in ('bytes', 'sha256', 'mode')),
                'effective-source-drift:' + row['path'])
    report = {'sourceCommit': CORRECTED_SOURCE if corrected else BASE_SOURCE,
              'baseProductSourceCommit': BASE_SOURCE, 'verifiedFiles': 496,
              'derivedIntegrationLockSHA256': derived['sha256'],
              'inventorySHA256': sha(json.dumps(actual, sort_keys=True).encode())}
    return report, actual


def import_observation(c9, rows, optional=False):
    result = []
    for package, target, stem, phase in IMPORT_ROLES:
        relative = f'Modules/{package}/Tests/{target}/{stem}.swift'
        require(relative in rows, 'import-witness-source-not-in-original-closure')
        path = WORKSPACE / f'.build-sdk/out/Intermediates.noindex/{package}.build/Debug/{target}-p.build/Objects-normal/arm64/{stem}.o'
        row = {'role': stem, 'sourcePath': relative, 'sourceSHA256': rows[relative]['sha256'],
               'package': package, 'testTarget': target, 'qualificationPhase': phase, 'path': str(path)}
        if optional and not path.exists():
            row['state'] = 'ABSENT_BEFORE_CONTINUATION'
        else:
            body = read_owned(path, 32 * 1024 * 1024)
            require(len(body) > 0, 'ordinary-import-object-empty')
            row.update(state='OBJECT_PRESENT_AT_EXACT_NATIVE_BACKEND_PATH', bytes=len(body),
                       sha256=sha(body), mtimeNS=path.stat().st_mtime_ns)
        result.append(row)
    return result


def run_remaining(c9, a, plan, prior, rows, derived, evidence, result, resources, budget, corpus, complete):
    environment = os.environ.copy()
    environment['GIT_OPTIONAL_LOCKS'] = '0'
    environment['PYTHONDONTWRITEBYTECODE'] = '1'
    for key in ('PINKHA_MANAGED_STRUCTURAL_NATIVE_ACCEPTANCE', 'PINKHA_ANY_NATIVE_ARTIFACT'):
        environment.pop(key, None)
    environment.update(PINKHA_TORAH_NATIVE_VECTORS=prior['native']['vectorsManifest']['path'],
        PINKHA_TORAH_NATIVE_VECTORS_SHA256=prior['native']['vectorsManifest']['sha256'],
        PINKHA_TORAH_NATIVE_SOURCE_COMMIT=corpus['sourceCommit'],
        PINKHA_TORAH_NATIVE_GATE_INPUT_SHA256=corpus['gateInputSHA256'],
        PINKHA_STRUCTURAL_COMPLETE_NATIVE_VECTORS=prior['native']['completeVectorsManifest']['path'],
        PINKHA_STRUCTURAL_COMPLETE_NATIVE_VECTORS_SHA256=prior['native']['completeVectorsManifest']['sha256'],
        PINKHA_STRUCTURAL_COMPLETE_NATIVE_SOURCE_COMMIT=complete['sourceCommit'],
        PINKHA_STRUCTURAL_COMPLETE_NATIVE_SOURCE_MANIFEST_SHA256=complete['sourceManifestSHA256'],
        PINKHA_STRUCTURAL_COMPLETE_NATIVE_GATE_INPUT_SHA256=complete['gateInputSHA256'],
        PINKHA_STRUCTURAL_COMPLETE_NATIVE_RESULT_SHA256=prior['native']['result']['sha256'],
        PINKHA_STRUCTURAL_COMPLETE_ROOT_QUALIFICATION_SHA256=prior['native']['rootReview']['sha256'])
    result['ordinaryImportObjectsBefore'] = import_observation(c9, rows, optional=True)
    for name, package, kind, selectors in c9.PHASES[1:]:
        integration = name == 'integration-five'
        selected_ids = plan['integrationInvocation']['discoveredIdentifiers'] if integration else selectors
        selector = ('^(?:' + '|'.join(re.escape(x) for x in selected_ids) + ')(?:/|$)' if integration else
                    '(?:' + '|'.join(re.escape(x) for x in selectors) + r')(?:\(\))?$')
        command = ['/usr/bin/xcrun', 'swift', 'test', '--package-path', str(WORKSPACE / 'Modules' / package),
                   '--scratch-path', str(WORKSPACE / '.build-sdk'), '--jobs', '1', '--skip-update',
                   '--force-resolved-versions']
        if integration:
            command += ['--enable-swift-testing', '--skip-build']
        command += ['--filter', selector]
        if integration:
            result['integrationArtifactsBefore'] = verify_integration_artifacts(result['integrationBuildReuse'])
        try:
            text, phase = c9.wait_owned_process(command, evidence, name, environment,
                c9.remaining(budget.deadline, 1200), resources, budget)
        finally:
            if integration:
                result['integrationArtifactsAfter'] = verify_integration_artifacts(result['integrationBuildReuse'])
        phase['selection'] = c9.selected_results(text, kind, selectors)
        if integration:
            phase['discoveredIdentifiers'] = selected_ids
            phase['reusedCompletedBuild'] = result['integrationBuildReuse']
        phase['sourceAfter'], _ = verified_source(c9, rows, derived, True)
        phase['dependenciesAfter'] = c9.dependency_inventory()
        require(phase['dependenciesAfter'] == result['dependenciesBefore'], 'dependency-drift-after-phase')
        c9.write_json(evidence / (name + '-result.json'), phase)
        result['phases'].append(phase)
    common = ['/usr/bin/xcrun', 'swift', 'build', '--package-path', str(WORKSPACE / 'Modules/PinkhaAnyEngine'),
              '--scratch-path', str(WORKSPACE / '.build-sdk'), '--jobs', '1', '--skip-update', '--force-resolved-versions']
    _, result['probeBuild'] = c9.wait_owned_process(common + ['--product', 'PinkhaAnyEngineProbe'],
        evidence, 'original-engine-probe', environment, c9.remaining(budget.deadline, 1200), resources, budget)
    output, result['probePathProcess'] = c9.wait_owned_process(common + ['--show-bin-path'],
        evidence, 'original-engine-probe-bin-path', environment, c9.remaining(budget.deadline, 30), resources, budget)
    candidates = [line for line in output.splitlines() if line.startswith(str(WORKSPACE / '.build-sdk') + '/')]
    expected_bin = WORKSPACE / '.build-sdk/out/Products/Debug'
    require(candidates == [str(expected_bin)] and expected_bin.resolve() == expected_bin and
            expected_bin.is_dir() and expected_bin.stat().st_uid == 501, 'unreviewed-swift-build-backend-layout')
    binary = expected_bin / 'PinkhaAnyEngineProbe'
    body = read_owned(binary, 64 * 1024 * 1024)
    require(binary.stat().st_mode & 0o111, 'original-probe-not-executable')
    result['probe'] = {'path': str(binary), 'bytes': len(body), 'sha256': sha(body)}
    fixture = WORKSPACE / 'Modules/PinkhaAnyEngine/Tests/Fixtures/check_sse_transport.py'
    command = ['/usr/bin/python3', str(fixture), '--probe', str(binary),
               '--scenario', 'normal', '--scenario', 'redirect', '--scenario', 'generation']
    text, result['sseProcess'] = c9.wait_owned_process(command, evidence, 'original-sse-three', environment,
        c9.remaining(budget.deadline, 180), resources, budget)
    proof = json.loads(text)
    require(proof['status'] == 'PASS_REAL_HTTP_SSE_BOUNDARIES' and
            proof['checks'] == ['normal', 'redirect', 'generation'], 'original-sse-selection-mismatch')
    result['sse'] = proof
    result['ordinaryImportObjects'] = import_observation(c9, rows)
    result['ordinaryImportEvidenceScope'] = ('Exact native-backend target objects observed after the successful original target builds; '
        'unchanged cached objects are recorded as reused, not claimed newly compiled; Engine4 is separately reused.')
    for before, after in zip(result['ordinaryImportObjectsBefore'], result['ordinaryImportObjects']):
        after['newOrChangedSinceContinuation'] = any(before.get(k) != after.get(k) for k in ('bytes', 'sha256', 'mtimeNS'))
    result['sourceAfter'], final_rows = verified_source(c9, rows, derived, True)
    result['dependenciesAfter'] = c9.dependency_inventory()
    require(result['dependenciesAfter'] == result['dependenciesBefore'], 'dependency-body-changed-during-continuation')
    c9.write_json(evidence / 'effective-source-after.json', final_rows)
    c9.write_json(evidence / 'locks-after.json', [x for x in final_rows if x['path'].endswith('/Package.resolved')])
    result['state'] = SUCCESS


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--admission', required=True)
    parser.add_argument('--admission-sha256', required=True)
    args = parser.parse_args()
    require(platform.system() == 'Darwin' and os.getuid() == os.geteuid() == 501 and
            pwd.getpwuid(501).pw_name == 'm1', 'normal-original-darwin-owner-required')
    raw = read_owned(args.admission, 2 * 1024 * 1024)
    require(sha(raw) == args.admission_sha256, 'admission-hash-mismatch')
    a = json.loads(raw)
    require(set(a) == {'contract', 'state', 'runnerSHA256', 'plan', 'originalController', 'partialRootReview',
                      'prior', 'invocationPrerequisites', 'reservation', 'evidencePath', 'sourceReview'}, 'admission-field-closure')
    require(a['contract'] == 'pinkha-torah-foundation-continuation-admission-v1' and
            a['state'] == 'ROOT_ADMITTED_SINGLE_INVOCATION' and
            a['runnerSHA256'] == sha(read_owned(Path(__file__).resolve())), 'source-packet-is-not-runtime-admission')
    pinned(a['sourceReview'])  # Independent review, pinned by this invocation's root admission.
    plan = json.loads(pinned(a['plan']))
    require(plan['contract'] == 'pinkha-torah-foundation-continuation-plan-v1' and
            plan['productFixCommit'] == CORRECTED_SOURCE and plan['productFixParent'] == CORRECTED_PARENT and
            plan['baseProductSourceCommit'] == BASE_SOURCE and plan['originalControllerSHA256'] == C9_SHA and
            plan['executedDuringSourcePreparation'] is False, 'wrong-continuation-plan')
    c9 = load_c9(a['originalController'])
    require(plan['remainingPhases'] == [{'id': n, 'package': p, 'framework': k, 'selectors': list(s)}
            for n, p, k, s in c9.PHASES[1:]] and plan['sseScenarios'] == ['normal', 'redirect', 'generation'],
            'remaining-selection-drift')
    wanted_ids = ['PinkhaAnyIntegrationTests.' + name + '()' for name in c9.PHASES[1][3]]
    require(plan['integrationInvocation']['discoveredIdentifiers'] == wanted_ids and
            plan['integrationInvocation']['flags'] == ['--enable-swift-testing', '--skip-build'] and
            plan['integrationInvocation']['filter'] == '^(?:' + '|'.join(re.escape(x) for x in wanted_ids) + ')(?:/|$)',
            'integration-invocation-is-not-exact-five')
    reservation = a['reservation']
    now = datetime.now(timezone.utc)
    end = datetime.fromisoformat(reservation['deadlineUTC']).timestamp()
    require(datetime.fromisoformat(reservation['approvedUTC']) <= now <=
            datetime.fromisoformat(reservation['latestStartUTC']) and
            time.time() < end <= time.time() + 3600 and reservation['jobs'] == 1 and
            reservation['incrementalDiskBytes'] == 1536 * 1024**2 and
            reservation['memoryForecastBytes'] == 2 * 1024**3 and
            reservation['systemMarginBytes'] >= 10 * 1024**3 and reservation['remainingPeerGrowthBytes'] >= 0,
            'fresh-bounded-capacity-admission-required')
    pinned(reservation['ownerCoordinationReceipt'])
    require(shutil.disk_usage('/System/Volumes/Data').free >= reservation['systemMarginBytes'] +
            reservation['incrementalDiskBytes'] + reservation['remainingPeerGrowthBytes'], 'current-disk-budget-refusal')
    prior, old_result, review, reuse = validate_prior(c9, a, plan)
    compiled_reuse = validate_compiled_discovery(c9, a, plan, prior)
    # Keep original proof parsers and every native input. No receipt is manufactured.
    corpus, complete = c9.native_corpus(prior)
    _, rows = c9.source_packet(prior)
    resolver = json.loads(c9.pinned(prior['resolverResult']))
    c9.pinned(prior['resolverRootReview'])
    derived = resolver['derivedIntegrationLock']
    require(resolver['state'] == 'RESOLVER_COMPLETE_REQUIRES_SEPARATE_ROOT_REVIEW' and
            resolver['sourceCommit'] == BASE_SOURCE and resolver['toolchain'] == prior['toolchain'] and
            derived == plan['derivedIntegrationLock'] and derived['sha256'] == LOCK_SHA,
            'actual-original-resolver-proof-not-reusable')
    swift_path = Path(subprocess.check_output(['/usr/bin/xcrun', '--find', 'swift'], text=True, timeout=10).strip()).resolve()
    swift_body = read_owned(swift_path, 256 * 1024 * 1024) if swift_path.stat().st_uid == 501 else c9.read_file(swift_path, 256 * 1024 * 1024)
    toolchain = {'path': str(swift_path), 'bytes': len(swift_body), 'sha256': sha(swift_body),
                 'version': subprocess.check_output(['/usr/bin/xcrun', 'swift', '--version'], text=True, timeout=10).strip()}
    del swift_body
    require(toolchain == prior['toolchain'], 'original-toolchain-drift')
    r1 = c9.load_original('original_resource_reader_r1', WORKSPACE / 'run-source-swift-r1.py', c9.R1_SHA)
    evidence = Path(a['evidencePath'])
    require(evidence.parent == EVIDENCE_PARENT and evidence.resolve() == evidence and
            re.fullmatch('torah-foundation-components-continuation-r[0-9]+', evidence.name) is not None and
            not evidence.exists(), 'fresh-owned-continuation-evidence-required')
    lock_path = WORKSPACE / 'pro02-source-component.lock'
    lockfd = os.open(lock_path, os.O_RDWR | os.O_NOFOLLOW)
    require(os.fstat(lockfd).st_uid == 501 and stat.S_ISREG(os.fstat(lockfd).st_mode), 'original-lock-owner-or-type-changed')
    fcntl.flock(lockfd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    evidence.mkdir(mode=0o700)
    os.environ['GIT_OPTIONAL_LOCKS'] = '0'
    result = {'contract': 'pinkha-torah-foundation-continuation-result-v1', 'state': 'RUNNING',
              'productSourceCommit': CORRECTED_SOURCE, 'sourceCommit': CORRECTED_SOURCE,
              'baseProductSourceCommit': BASE_SOURCE, 'productFixParent': CORRECTED_PARENT,
              'runnerSHA256': a['runnerSHA256'], 'originalControllerSHA256': C9_SHA,
              'planSHA256': a['plan']['sha256'], 'admissionSHA256': sha(raw),
              'sourceReviewSHA256': a['sourceReview']['sha256'], 'startedUTC': c9.utc(),
              'toolchain': toolchain, 'phases': [], 'reusedEngineFour': reuse,
              'integrationBuildReuse': compiled_reuse, 'sourceInstallations': 0, 'sourceReversions': 0,
              'integrationBuildRequested': False, 'discoveryInvocations': 0,
              'nativeInputSHA256': prior['native']['input']['sha256'],
              'nativeResultSHA256': prior['native']['result']['sha256'],
              'nativeRootReviewSHA256': prior['native']['rootReview']['sha256'],
              'quoteVectorsManifestSHA256': prior['native']['vectorsManifest']['sha256'],
              'completeVectorsManifestSHA256': prior['native']['completeVectorsManifest']['sha256'],
              'baseSourceArchiveSHA256': c9.ARCHIVE_SHA, 'baseSourceManifestSHA256': c9.MANIFEST_SHA,
              'resolverResultSHA256': prior['resolverResult']['sha256'],
              'resolverRootReviewSHA256': prior['resolverRootReview']['sha256'],
              'derivedIntegrationLock': derived, 'newEngineTestInvocations': 0, 'resolverInvocations': 0,
              'nativeRuntimeInvocations': 0, 'nativeBuildInvocations': 0,
              'uiAcceptance': False, 'keyboardActivated': False, 'rootWholeClosureQualification': None}
    budget = c9.OwnedDiskBudget(reservation, evidence)
    try:
        result['resourcesBefore'] = c9.observed_resources(r1.resources, budget, 'continuation-baseline')
        c9.require_resource_observation(result['resourcesBefore'])
        c9.write_json(evidence / 'admission.json', a)
        result['sourceBefore'], initial_rows = verified_source(c9, rows, derived, True)
        require(result['sourceBefore'] == plan['existingCorrectedSource'] == compiled_reuse['source'] and
                result['sourceBefore']['inventorySHA256'] == plan['effectiveInventoryBeforeSHA256'] ==
                plan['effectiveInventoryAfterSHA256'], 'existing-corrected-source-is-not-exact-preimage')
        result['dependenciesBefore'] = c9.dependency_inventory()
        require(result['dependenciesBefore'] == review['dependenciesAfterReadonlyVerification'] == old_result['dependenciesBefore'] ==
                plan['dependencies'], 'original-engine-reuse-dependencies-changed')
        c9.write_json(evidence / 'effective-source-before.json', initial_rows)
        c9.write_json(evidence / 'locks-before.json', [x for x in initial_rows if x['path'].endswith('/Package.resolved')])
        result['sourceAdoption'] = {'state': 'EXISTING_CORRECTED_496_NO_INSTALL_OR_REVERSION',
            'productFixCommit': CORRECTED_SOURCE, 'sourceBefore': result['sourceBefore'],
            'previousFailedResultSHA256': compiled_reuse['failedResultSHA256']}
        run_remaining(c9, a, plan, prior, rows, derived, evidence, result, r1.resources, budget, corpus, complete)
    except BaseException as error:
        result['state'] = 'FAIL_RETAINED_NO_RETRY'
        result['failure'] = {'type': type(error).__name__, 'message': str(error)[:1200]}
    finally:
        result['finishedUTC'] = c9.utc()
        for key, action in (
            ('finalSourceCheck', lambda: verified_source(c9, rows, derived, True)[0]),
            ('finalDependenciesCheck', c9.dependency_inventory),
            ('finalOriginalControllerCheck', lambda: sha(pinned(a['originalController']))),
            ('finalOriginalResourceReaderCheck', lambda: sha(c9.read_file(WORKSPACE / 'run-source-swift-r1.py')))):
            try:
                result[key] = action()
                if key == 'finalDependenciesCheck':
                    require(result[key] == result.get('dependenciesBefore'), 'final-dependency-drift')
                elif key == 'finalOriginalResourceReaderCheck':
                    require(result[key] == c9.R1_SHA, 'original-resource-reader-drift')
            except BaseException as error:
                result['state'] = 'FAIL_RETAINED_NO_RETRY'
                result[key + 'Error'] = {'type': type(error).__name__, 'message': str(error)[:1200]}
        result['resourcesAfter'] = c9.observed_resources(r1.resources, budget, 'final-before-result-receipt')
        try:
            c9.require_resource_observation(result['resourcesAfter'])
        except BaseException as error:
            result['state'] = 'FAIL_RETAINED_NO_RETRY'
            result['finalResourceError'] = {'type': type(error).__name__, 'message': str(error)[:1200]}
        result['newMethodCount'] = sum(len(x['selection']['passed']) for x in result['phases'])
        result['newSSEScenarioCount'] = len(result.get('sse', {}).get('checks', []))
        try:
            c9.write_json(evidence / 'result.json', result)
        finally:
            os.close(lockfd)
    return 0 if result['state'] == SUCCESS else 1


if __name__ == '__main__':
    raise SystemExit(main())
