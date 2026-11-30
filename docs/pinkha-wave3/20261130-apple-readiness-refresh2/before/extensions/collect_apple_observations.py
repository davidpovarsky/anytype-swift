#!/usr/bin/env python3
"""Three mapped Anytype extension profiles; original auth and process owner stay exact."""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import signal
import stat
import sys
import time

sys.dont_write_bytecode = True
MIB = 1024**2
FLOOR = 2 * 1024**3
CONTROL = Path('/Users/m1/builds/pinkha-apple-release-readonly-controls-20261130-1/extensions')
ROOTS = {
    'apple-get': Path('/Users/m1/builds/pinkha-apple-extensions-readonly-20261130-1'),
}
SECONDS = {'apple-get': 300, 'devices': 30}
ALLOWANCE = {'apple-get': 72*MIB, 'devices': 8*MIB}
LOG_BOUNDARY = {'apple-get': 64*MIB, 'devices': 4*MIB}
PINS = {
    'custody.py': 'b95ff4cc498236db7c92447d37fe3952f3212b9cdd15d09536d209dc23a5ba4c',
    'combined_heart_semantics_owned_outcomes.py': '73bb6a4f6dde58faa723c38fddd322b6a6ff356fbbee44ecdeb949a77d358e1a',
    'apple-mapped-extension-profiles.py': '94510198fbddaf89477540396ae9e7145ff041966d68bbed485c3655616060cd',
}
EXTENSIONS = [{'bundle': 'io.anytype.app.NA6HPWARQ2.AnytypeShareExtension',
  'profileName': 'iTorah Integration App Store Pinkha Share 20261126 4ce34f33',
  'profileUUID': '87260B2C-E4A1-4282-B22F-05A21BED7B07',
  'record': 'SQCVS5F3BA',
  'requiredEntitlements': {'com.apple.security.application-groups': ['group.io.anytype.app.NA6HPWARQ2']},
  'role': 'share',
  'target': 'AnytypeShareExtension'},
 {'bundle': 'io.anytype.app.NA6HPWARQ2.AnytypeNotificationExtension',
  'profileName': 'iTorah Integration App Store Pinkha Notification 20261126 4ce34f33',
  'profileUUID': 'E4EED30F-DD96-4CDD-BE87-C7A0F5444403',
  'record': 'F234VTD7KH',
  'requiredEntitlements': {'com.apple.security.application-groups': ['group.io.anytype.app.NA6HPWARQ2']},
  'role': 'notification',
  'target': 'AnytypeNotificationServiceExtension'},
 {'bundle': 'io.anytype.app.NA6HPWARQ2.homewidget',
  'profileName': 'MiniApps owner readback anytype_widget 45297066926',
  'profileUUID': '96311b3b-ceb3-461d-9f28-b343ca780c75',
  'record': '4Y4ZRZD6LF',
  'requiredEntitlements': {},
  'role': 'widget',
  'target': 'AnytypeWidgetExtension'}]
SOURCE_SCOPE_SHA = '3dbf17491cd26e4401bb03701c4eba694c73b0a1d072d11d24487f962c27943d'
SOURCE_COMMIT = '110974b4ac1a29b9a3076af7f71df2220520c4b5'
ENV = Path('/Users/m1/.config/apple-signing/env.sh')
HELPER = Path('/Users/m1/builds/_preflight/miniapps-owner-signing-20261125T222254Z/verified-source/audit_release_resources.py')
HELPER_SHA = '7e32c559616e9525ab630ce2fde5924037323a679ec3e2c893f0274b3e2480da'
MAP = HELPER.parent.parent / 'verified-release-signing-map.json'
MAP_SHA = 'e3bb406527d152e18b5870fa7f412561eb0f5e716d537ed6af9cce4328a7e3f9'
SHELL = """unsetopt XTRACE VERBOSE
source /Users/m1/.config/apple-signing/env.sh >/dev/null 2>&1
apple_env_code=$?
if (( apple_env_code != 0 )); then
  print -u2 -- APPLE_EXISTING_ENV_LOAD_FAILED
  exit "$apple_env_code"
fi
exec /opt/homebrew/bin/python3.12 -B /Users/m1/builds/pinkha-apple-release-readonly-controls-20261130-1/extensions/apple-mapped-extension-profiles.py
"""
STATUSES = {
    'apple-get': 'PASS_READ_ONLY_APPLE_RESOURCE_OBSERVATION',
    'devices': 'PASS_READ_ONLY_DEVICE_INVENTORY',
}


def require(value, message):
    if not value:
        raise ValueError(message)


def err(exc):
    return {'type': type(exc).__name__, 'message': str(exc), 'notes': list(getattr(exc, '__notes__', []))}


def stable_read(path, expected=None, maximum=MIB):
    path = Path(path)
    require(path.is_absolute() and str(path) == os.path.normpath(str(path)), 'Canonical path required')
    require(all(not p.is_symlink() for p in (path, *path.parents)), 'Symbolic input refused')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    primary, raw = None, None
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and 0 <= before.st_size <= maximum, 'Input bound/kind differs')
        parts, remaining = [], before.st_size + 1
        while remaining:
            part = os.read(fd, min(remaining, MIB))
            if not part:
                break
            parts.append(part)
            remaining -= len(part)
        raw = b''.join(parts)
        after, named = os.fstat(fd), path.lstat()
        keys = ('st_dev','st_ino','st_mode','st_uid','st_gid','st_size','st_mtime_ns','st_ctime_ns','st_nlink')
        require(all(getattr(before,k) == getattr(after,k) == getattr(named,k) for k in keys)
                and len(raw) == before.st_size, 'Input identity changed during read')
        digest = hashlib.sha256(raw).hexdigest()
        require(expected is None or digest == expected, 'Input hash differs: ' + str(path))
    except BaseException as exc:
        primary = exc
    try:
        os.close(fd)
    except BaseException as exc:
        if primary is None:
            primary = exc
        else:
            primary.add_note('Input descriptor close also failed: ' + repr(exc))
    if primary is not None:
        raise primary
    return raw, {'path': str(path), 'bytes': len(raw), 'sha256': digest}


def module(path, expected, label):
    raw, ref = stable_read(path, expected)
    spec = importlib.util.spec_from_file_location('apple_readonly_' + label, str(path))
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    stable_read(path, expected)
    return loaded, ref


def durable_json(path, value):
    raw = (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()
    require(len(raw) <= 4*MIB, 'Finite metadata receipt bound exceeded')
    path = Path(path)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    primary, cleanup = None, []
    try:
        view = memoryview(raw)
        while view:
            count = os.write(fd, view)
            require(count > 0, 'Short receipt write')
            view = view[count:]
        os.fsync(fd)
    except BaseException as exc:
        primary = exc
    try:
        os.close(fd)
    except BaseException as exc:
        cleanup.append(err(exc))
        if primary is None:
            primary = exc
    directory = None
    try:
        directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        os.fsync(directory)
    except BaseException as exc:
        cleanup.append(err(exc))
        if primary is None:
            primary = exc
    finally:
        if directory is not None:
            try:
                os.close(directory)
            except BaseException as exc:
                cleanup.append(err(exc))
                if primary is None:
                    primary = exc
    if primary is not None:
        for item in cleanup:
            primary.add_note('Receipt cleanup: ' + json.dumps(item, sort_keys=True))
        raise primary
    actual, ref = stable_read(path, hashlib.sha256(raw).hexdigest(), 4*MIB)
    require(actual == raw, 'Receipt readback differs')
    return ref


def resources(role):
    free = shutil.disk_usage('/System/Volumes/Data').free
    require(free >= FLOOR + ALLOWANCE[role], 'Original live floor plus finite observation allowance unavailable')
    return {'freeBytes': free, 'liveFloorBytes': FLOOR, 'admissionAllowanceBytes': ALLOWANCE[role],
            'capacityGuardDuringCommand': 'unchanged original73bb 2 GiB',
            'boundaryLogBytes': LOG_BOUNDARY[role],
            'aggregateGrowthContinuousEnforcementClaimed': False}


def admit(plan, plan_ref, self_ref):
    expected = {'schema','role','readyForObservation','controller','rootWindow','outputRoot',
                'invocations','commandSeconds','outerSeconds','readOnly','readyForBuild',
                'readyForStaging','releaseAcceptance','ownerFinalBundleChoice','appleMutations'}
    require(set(plan) == expected and plan['schema'] == 'pinkha-apple-observation-invocation-v1', 'Exact plan schema required')
    role = plan['role']
    require(role in ROOTS and plan['readyForObservation'] is True, 'Explicit observation admission required')
    require(plan['controller'] == self_ref and plan['outputRoot'] == str(ROOTS[role])
            and plan['invocations'] == 1 and plan['commandSeconds'] == SECONDS[role]
            and plan['outerSeconds'] == (360 if role == 'apple-get' else 90), 'Fixed one-invocation path/budget differs')
    require(plan['readOnly'] is True and all(plan[k] is False for k in
            ('readyForBuild','readyForStaging','releaseAcceptance','ownerFinalBundleChoice'))
            and plan['appleMutations'] == 0, 'Observation cannot grant release/signing authority')
    row = plan['rootWindow']
    require(isinstance(row,dict) and set(row) == {'path','bytes','sha256'}, 'Exact root window required')
    raw, ref = stable_read(row['path'], row['sha256'])
    require(ref == row, 'Root window complete identity differs')
    grant = json.loads(raw)
    require(grant == {
        'schema':'pinkha-root-apple-readonly-window-v1',
        'authorized': True, 'author':'root', 'role':role, 'invocations':1,
        'controllerSHA256':self_ref['sha256'], 'wrapperSHA256':PINS['apple-mapped-extension-profiles.py'],
        'outputRoot':str(ROOTS[role]), 'commandSeconds':SECONDS[role],
        'outerSeconds':plan['outerSeconds'], 'liveFloorBytes':FLOOR,
        'observationAllowanceBytes':ALLOWANCE[role], 'noSecretOutput':True,
        'onlyOriginalAuth':True, 'keychainMutation':False, 'appleMutation':False,
        'pairBootInstall':False, 'buildOrTest':False, 'ownerFinalBundleChoice':False,
        'releaseAcceptance':False
    }, 'One exact root-scoped observation window required')
    require(Path(plan_ref['path']).parent == CONTROL and Path(row['path']).parent == CONTROL,
            'Plans belong to the selected private controls directory')
    return role, grant


def qualify_apple(raw):
    value = json.loads(raw.decode('utf-8'))
    require(isinstance(value,dict) and value.get('schema') == 'pinkha-three-existing-anytype-extensions-readonly-v1',
            'Exact three-extension sanitized result required')
    require(value.get('ownerFinalBundleChoice') == 'NOT_DETERMINED_BY_RESOURCE_API'
            and value.get('portalMulticastRequest') == {
                'id':'XQ2TUWC284','currentStatus':'UNKNOWN','portalObserved':False},
            'Resource API cannot select owner identity or infer portal request status')
    for name in ('appleMutations','profileInstallations','macFilesWritten','appSigningInvocations','archives','uploads'):
        require(value.get(name) == 0, 'Original read-only scope changed: ' + name)
    require(value.get('sourceBindingSHA256') == SOURCE_SCOPE_SHA
            and value.get('currentSourceCommit') == SOURCE_COMMIT
            and value.get('scope') == {
                'exactTargets':[row['target'] for row in EXTENSIONS],
                'maximumGETCalls':12,'maximumCMSDecodes':3,
                'unrelatedApplicationsQueried':0,'mainAppRequeried':False,
                'installedProfileFilesRead':0}, 'Literal current-source/profile scope differs')
    targets = value.get('targets')
    require(isinstance(targets,list) and len(targets) == len(EXTENSIONS),
            'Exact three mapped targets required')
    expected_requests = {}
    for target, expected in zip(targets,EXTENSIONS):
        require(all(target.get(key) == expected[field] for key,field in (
            ('role','role'),('target','target'),('bundleIdentifier','bundle'),
            ('bundleRecordID','record'),('mappedProfileUUID','profileUUID'),
            ('mappedProfileName','profileName'),('requiredEntitlements','requiredEntitlements'))),
            'Mapped extension identity or requested entitlements differ')
        role, bundle_record = expected['role'], expected['record']
        expected_requests[role+'-existing-bundle'] = ('/v1/bundleIds/'+bundle_record,{})
        expected_requests[role+'-existing-capabilities'] = ('/v1/bundleIds/'+bundle_record+'/bundleIdCapabilities',{})
        expected_requests[role+'-existing-profiles'] = ('/v1/bundleIds/'+bundle_record+'/profiles',
            {'limit':200,'fields[profiles]':'name,profileType,profileState,uuid,expirationDate'})
        selected = target.get('selectedProfileID')
        if selected is not None:
            require(isinstance(selected,str) and 1 <= len(selected) <= 64 and selected.isascii()
                    and selected.isalnum(), 'Exact observed profile ID required')
            expected_requests[role+'-exact-mapped-profile'] = ('/v1/profiles/'+selected,
                {'fields[profiles]':'name,profileType,profileState,uuid,expirationDate,profileContent'})
    requests = value.get('requests')
    require(isinstance(requests,list) and len(requests) <= 12
            and all(isinstance(item,dict) for item in requests), 'Finite GET scope differs')
    labels = [item.get('label') for item in requests]
    require(len(labels) == len(set(labels)) and all(label in expected_requests for label in labels),
            'Duplicate or out-of-scope GET request')
    for item in requests:
        path,parameters = expected_requests[item['label']]
        require(item.get('method') == 'GET' and item.get('path') == path
                and item.get('parameters') == parameters,
                'Exact original GET path/parameters differ')
    profiles = value.get('profiles')
    require(isinstance(profiles,list) and len(profiles) <= 3, 'Only three mapped profile decodes allowed')
    require(len({profile.get('target') for profile in profiles}) == len(profiles),
            'Duplicate mapped profile decode')
    by_target = {target['target']:target for target in targets}
    for profile in profiles:
        target = by_target.get(profile.get('target'))
        require(target is not None and profile.get('id') == target.get('selectedProfileID')
                and profile.get('bundleIdentifier') == target['bundleIdentifier']
                and str(profile.get('attributes',{}).get('uuid','')).lower() == target['mappedProfileUUID'].lower(),
                'Decoded profile is not the exact mapped record')
    complete = (value.get('status') == 'READ_ONLY_RESOURCE_OBSERVATION_COMPLETE_NOT_RELEASE_ACCEPTANCE'
        and value.get('errors') == [] and set(labels) == set(expected_requests)
        and all(item.get('status') == 'SUCCESS' for item in requests)
        and all(target.get('bundleIdentityMatches') is True
                and target.get('capabilities',{}).get('complete') is True
                and target.get('profileList',{}).get('complete') is True
                and target.get('profileObservation') in (
                    'EXACT_MAPPED_PROFILE_CMS_DECODED',
                    'EXACT_MAPPED_PROFILE_UUID_NOT_RETURNED_IN_COMPLETE_COLLECTION') for target in targets))
    summary = {
        'originalStatus':value.get('status'), 'allOriginalGETsSucceeded':complete,
        'requestsObserved':len(requests),'maximumGETCalls':12,'maximumCMSDecodes':3,
        'currentSourceCommit':SOURCE_COMMIT,'sourceBindingSHA256':SOURCE_SCOPE_SHA,
        'ownerFinalBundleChoice':value['ownerFinalBundleChoice'],
        'portalMulticastRequest':value['portalMulticastRequest'],
        'targets':targets,'profiles':profiles,
        'allThreeCurrentLiteralRequirementsCovered':all(target.get('requestedEntitlementsQualified') is True
                                                       for target in targets),
        'localInstalledProfilesQualified':False,'effectiveArchiveEntitlementsObserved':False,
        'releaseAcceptance':False,'errors':value.get('errors')}
    return complete, summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--plan', required=True)
    parser.add_argument('--plan-sha256', required=True)
    args = parser.parse_args()
    require(sys.platform == 'darwin' and os.geteuid() == 501, 'Original Mac UID501 execution required')
    require(Path(__file__).absolute().parent == CONTROL, 'Exact private controls namespace required')
    control_info = CONTROL.lstat()
    require(stat.S_ISDIR(control_info.st_mode) and control_info.st_uid == 501
            and stat.S_IMODE(control_info.st_mode) == 0o700, 'Private UID501 controls required')
    os.umask(0o077)
    _, self_ref = stable_read(Path(__file__).absolute())
    raw_plan, plan_ref = stable_read(Path(args.plan), args.plan_sha256)
    plan = json.loads(raw_plan)
    role, grant = admit(plan, plan_ref, self_ref)
    root = ROOTS[role]
    require(not root.exists() and not root.is_symlink() and root.parent.resolve(strict=True) == root.parent,
            'Fresh once-only observation output required')
    custody, custody_ref = module(CONTROL/'custody.py', PINS['custody.py'], 'custody')
    lifecycle, lifecycle_ref = module(CONTROL/'combined_heart_semantics_owned_outcomes.py',
                                     PINS['combined_heart_semantics_owned_outcomes.py'], 'owner73bb')
    require(lifecycle.FLOOR == FLOOR, 'Original live floor changed')
    before = resources(role)
    root.mkdir(mode=0o700)
    record = {'schema':'pinkha-apple-owned-observation-v1','status':'FAIL','role':role,
        'startedAt':time.time(),'controller':self_ref,'plan':plan_ref,'rootWindow':plan['rootWindow'],
        'outputRoot':str(root),'resourcesBefore':before,'firstFailure':None,'secondaryErrors':[],
        'commands':[],'ownedGroups':[],'latchedAbsentGroups':[],'allKnownGroupsClosed':True,
        'readyForBuild':False,'readyForStaging':False,'releaseAcceptance':False,
        'ownerFinalBundleChoice':False,'appleMutations':0,'keychainMutations':0,
        'devicePairBootInstall':0,'fullProcessCensus':0,
        'originalPinnedLifecycleImported':True,'helperMainImported':False}
    owner = outcome_writes = None
    def interrupted(signum, frame):
        raise InterruptedError('Read-only observation interrupted by signal ' + str(signum))
    for signum in (signal.SIGTERM, signal.SIGINT):
        signal.signal(signum, interrupted)
    try:
        if role == 'apple-get':
            _, helper_ref = stable_read(HELPER, HELPER_SHA)
            _, map_ref = stable_read(MAP, MAP_SHA)
            wrapper_raw, wrapper_ref = stable_read(CONTROL/'apple-mapped-extension-profiles.py',
                                                  PINS['apple-mapped-extension-profiles.py'])
            require(ENV.is_file() and not ENV.is_symlink(), 'Existing signing environment helper unavailable')
            info = ENV.lstat()
            require(info.st_uid == 501 and not info.st_mode & 0o022, 'Original environment owner/mode differs')
            record['originalInputs'] = {'wrapper':wrapper_ref,'helper':helper_ref,'map':map_ref,
                                       'environmentHelperPath':str(ENV),'environmentContentsReadByCaller':False}
            argv = ['/bin/zsh','-f','-c',SHELL]
        else:
            argv = ['/usr/bin/xcrun','xctrace','list','devices']
            record['deviceCommandScope'] = 'original native inventory only; no parsing-based acceptance'
        owner = lifecycle.Commands(root/'commands', root)
        for key in list(owner.environment):
            if key.startswith(('ASC_','APPLE_','GIT_','SWIFTPM_')):
                del owner.environment[key]
        owner.environment.update(PYTHONDONTWRITEBYTECODE='1',PYTHONUNBUFFERED='1')
        outcome_writes = custody.OriginalOutcomeWrites(lifecycle.write, owner, record)
        lifecycle.write = outcome_writes
        durable_json(root/'admitted-plan.original.json', plan)
        outcome_writes.begin(owner.root/'1-original-observation')
        record['allKnownGroupsClosed'] = False
        log, outcome = owner.run(argv,'1-original-observation',SECONDS[role],checked=False,capacity=True)
        record['commands'].append({'label':'1-original-observation','result':outcome})
        if outcome['exitCode'] != 0 or outcome['status'] != 'PASS_COMMAND':
            record['firstFailure'] = {'type':'OriginalCommandOutcome',
                'message':'Original read-only command failed','exitCode':outcome['exitCode'],
                'commandStatus':outcome['commandStatus']}
        require(set(owner.groups) <= owner.absent_groups and not owner.cancelled,
                'Original owned process group remains unresolved')
        raw, log_ref = stable_read(log, maximum=LOG_BOUNDARY[role])
        record['commands'][0]['mergedOutput'] = log_ref
        if role == 'apple-get':
            try:
                complete, result = qualify_apple(raw)
                record['resourceObservation'] = result
                require(complete, 'Original resource observation is incomplete or failed')
            except BaseException as exc:
                if record['firstFailure'] is None:
                    raise
                record['secondaryErrors'].append({'phase':'original-result-qualification',**err(exc)})
        require(record['firstFailure'] is None, 'Original invocation did not qualify')
        for name, expected in PINS.items():
            stable_read(CONTROL/name, expected)
        stable_read(self_ref['path'],self_ref['sha256'])
        stable_read(plan_ref['path'],plan_ref['sha256'])
        stable_read(plan['rootWindow']['path'],plan['rootWindow']['sha256'])
        if role == 'apple-get':
            stable_read(HELPER,HELPER_SHA)
            stable_read(MAP,MAP_SHA)
        record['resourcesAfter'] = resources(role)
        record['status'] = STATUSES[role]
    except BaseException as exc:
        if record['firstFailure'] is None:
            record['firstFailure'] = err(exc)
        else:
            record['secondaryErrors'].append({'phase':'invocation',**err(exc)})
    finally:
        if outcome_writes is not None:
            outcome_writes.end()
        if owner is not None:
            record['ownedGroups'] = list(owner.groups)
            record['latchedAbsentGroups'] = sorted(owner.absent_groups)
            record['allKnownGroupsClosed'] = (not owner.cancelled and set(owner.groups) <= owner.absent_groups)
        if record['firstFailure'] is not None or record['secondaryErrors'] or not record['allKnownGroupsClosed']:
            record['status'] = 'FAIL'
        record['finishedAt'] = time.time()
        try:
            ref = durable_json(root/'receipt.json',record)
            print(json.dumps({'status':record['status'],'receipt':ref,'firstFailure':record['firstFailure'],
                'secondaryErrors':record['secondaryErrors'],'allKnownGroupsClosed':record['allKnownGroupsClosed'],
                'readyForBuild':False,'releaseAcceptance':False},sort_keys=True))
        except BaseException as exc:
            if record['firstFailure'] is None:
                record['firstFailure'] = err(exc)
            else:
                record['secondaryErrors'].append({'phase':'terminal-receipt',**err(exc)})
            record['status'] = 'FAIL'
            print(json.dumps({'status':'FAIL','firstFailure':record['firstFailure'],
                'secondaryErrors':record['secondaryErrors'],'receiptComplete':False,
                'allKnownGroupsClosed':record['allKnownGroupsClosed']},sort_keys=True))
    return 0 if record['status'] == STATUSES[role] else 1


if __name__ == '__main__':
    raise SystemExit(main())
