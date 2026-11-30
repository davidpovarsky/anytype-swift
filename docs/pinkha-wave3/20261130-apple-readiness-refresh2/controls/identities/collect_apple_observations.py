#!/usr/bin/env python3
"""Two fixed read-only observations; original Apple GET and process owner stay exact."""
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
CONTROL = Path('/Users/m1/builds/pinkha-apple-release-readonly-controls-20261130-2/identities')
ROOTS = {
    'apple-get': Path('/Users/m1/builds/pinkha-apple-unused-get-not-authorized-20261130-2'),
    'identities': Path('/Users/m1/builds/pinkha-apple-identities-readonly-20261130-2'),
}
SECONDS = {'apple-get': 300, 'identities': 30}
ALLOWANCE = {'apple-get': 72*MIB, 'identities': 8*MIB}
LOG_BOUNDARY = {'apple-get': 64*MIB, 'identities': 4*MIB}
PINS = {
    'custody.py': 'b95ff4cc498236db7c92447d37fe3952f3212b9cdd15d09536d209dc23a5ba4c',
    'combined_heart_semantics_owned_outcomes.py': '73bb6a4f6dde58faa723c38fddd322b6a6ff356fbbee44ecdeb949a77d358e1a',
    'apple-readonly-controller79770.py': '79770ca8f986ac8be3961f36c8a2c2612fd7811cf28c727e7c6713db562d053b',
}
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
exec /opt/homebrew/bin/python3.12 -B /Users/m1/builds/pinkha-apple-release-readonly-controls-20261130-2/identities/apple-readonly-controller79770.py
"""
STATUSES = {
    'apple-get': 'PASS_READ_ONLY_APPLE_RESOURCE_OBSERVATION',
    'identities': 'PASS_READ_ONLY_IDENTITY_INVENTORY',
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
        'controllerSHA256':self_ref['sha256'], 'wrapperSHA256':PINS['apple-readonly-controller79770.py'],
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
    require(isinstance(value,dict) and value.get('schema') == 'pinkha-apple-existing-resources-readonly-refresh-v1',
            'Original sanitized resource result required')
    require(value.get('ownerFinalBundleChoice') == 'NOT_DETERMINED_BY_RESOURCE_API'
            and value.get('portalMulticastRequest') == {
                'id':'XQ2TUWC284','currentStatus':'UNKNOWN','portalObserved':False},
            'Resource API cannot select owner identity or infer portal request status')
    for name in ('appleMutations','profileInstallations','macFilesWritten','appSigningInvocations','archives','uploads'):
        require(value.get(name) == 0, 'Original read-only scope changed: ' + name)
    requests = value.get('requests')
    require(isinstance(requests,list) and 5 <= len(requests) <= 10
            and all(item.get('method') == 'GET' for item in requests), 'Original finite GET scope differs')
    capability = [item for item in requests if item.get('label') == 'existing-candidate-capabilities']
    require(len(capability) == 1 and capability[0].get('parameters') == {},
            'Original capability request has no unsupported limit')
    complete = (value.get('status') == 'READ_ONLY_RESOURCE_OBSERVATION_COMPLETE_NOT_RELEASE_ACCEPTANCE'
                and value.get('errors') == [] and all(item.get('status') == 'SUCCESS' for item in requests))
    summary = {
        'originalStatus':value.get('status'), 'allOriginalGETsSucceeded':complete,
        'requestsObserved':len(requests), 'app':value.get('app'), 'bundle':value.get('bundle'),
        'candidateMatchesApp':value.get('candidateMatchesApp'),
        'candidateRecordIdentityMatches':value.get('candidateRecordIdentityMatches'),
        'ownerFinalBundleChoice':value['ownerFinalBundleChoice'],
        'portalMulticastRequest':value['portalMulticastRequest'],
        'collectionCompleteness':{name:value.get(name,{}).get('complete') for name in
                                  ('builds','capabilities','profileList')},
        'allCurrentActiveMainProfilesWithinDecodeBound':value.get('allCurrentActiveMainProfilesWithinDecodeBound'),
        'profiles':[{'id':p.get('id'),'attributes':p.get('attributes'),
                     'requiredMulticastGranted':p.get('requiredMulticastGranted'),
                     'candidateApplicationIdentifierMatches':p.get('candidateApplicationIdentifierMatches'),
                     'isDistribution':p.get('isDistribution')} for p in value.get('profiles',[])],
        'errors':value.get('errors')}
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
            wrapper_raw, wrapper_ref = stable_read(CONTROL/'apple-readonly-controller79770.py',
                                                  PINS['apple-readonly-controller79770.py'])
            require(ENV.is_file() and not ENV.is_symlink(), 'Existing signing environment helper unavailable')
            info = ENV.lstat()
            require(info.st_uid == 501 and not info.st_mode & 0o022, 'Original environment owner/mode differs')
            record['originalInputs'] = {'wrapper':wrapper_ref,'helper':helper_ref,'map':map_ref,
                                       'environmentHelperPath':str(ENV),'environmentContentsReadByCaller':False}
            argv = ['/bin/zsh','-f','-c',SHELL]
        else:
            argv = ['/bin/zsh','-f','-c','unsetopt XTRACE VERBOSE\nsource /Users/m1/.config/apple-signing/env.sh >/dev/null 2>&1\napple_env_code=$?\nif (( apple_env_code != 0 )); then\n  print -u2 -- APPLE_EXISTING_ENV_LOAD_FAILED\n  exit "$apple_env_code"\nfi\nexec /usr/bin/security find-identity -v -p codesigning "$APPLE_SIGNING_KEYCHAIN"\n']
            record['identityCommandScope'] = 'configured existing signing keychain identity list only; no unlock, signing or mutation'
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
