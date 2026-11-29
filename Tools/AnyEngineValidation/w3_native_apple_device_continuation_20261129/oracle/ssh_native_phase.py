#!/usr/bin/env python3
"""Four finite foreground SSH roles for the reviewed Runtime18 native phase owner.

This transport owns only its newly spawned local ssh processes. A closed local
SSH group is never evidence that a remote child group is closed. The original
remote receipt must be retrieved separately before product acceptance or a
later phase; no follow-on SSH read, retry, detach, or historical PID probe exists.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import resource
import shlex
import signal
import stat
import sys
import time

sys.dont_write_bytecode = True
MIB, GIB = 1024**2, 1024**3
MAC_FLOOR = 2 * GIB
FLOOR, CONCURRENT_RESERVE, ALLOWANCE, FILE_CAP = 512 * MIB, 128 * MIB, 8 * MIB, 2 * MIB
MANIFEST_SHA = 'e30582913f15cecee4732b9cc41ad23662c8d38832b97389ea991ad17d01fb07'
OVERLAY_SHA = '38028c6869f6654989dd0033d7311241b29571928efcccca9f6231a64c5d6bf1'
REMOTE_SHA = 'ac2f7bc8dd3080d84b2706dad935c738f9badb0b095348ade243ed338f12f0ff'
REMOTE_BYTES = 19448
CUSTODY_SHA = 'b95ff4cc498236db7c92447d37fe3952f3212b9cdd15d09536d209dc23a5ba4c'
OWNER_SHA = '73bb6a4f6dde58faa723c38fddd322b6a6ff356fbbee44ecdeb949a77d358e1a'
MAC_CONTROLS = Path('/Users/m1/builds/pinkha-native64-device-resource-controls-20261129-1')
NATIVE_PARENT = Path('/Users/m1/development/anytype-d-active-20261125/native64-apple-20261128')
INNER = {'materialize-simulator':120, 'materialize-device':120, 'simulator':3000, 'device':3000}
SSH_SECONDS = {'materialize-simulator':240, 'materialize-device':240, 'simulator':3300, 'device':3300}
ORACLE_SECONDS = {'materialize-simulator':360, 'materialize-device':360, 'simulator':3600, 'device':3600}
MAC_ROOTS = {role:Path('/Users/m1/builds')/('pinkha-native64-'+role+'-owner-resource-20261129-1') for role in INNER}
STATUSES = {role:('PASS_RUNTIME18_MATERIALIZE_WRAPPER_NOT_BUILT' if role.startswith('materialize-') else 'PASS_RUNTIME18_NATIVE_WRAPPER_NOT_ACCEPTED') for role in INNER}
NATIVE_CONTROLLERS = {'build_apple_runtime18.py': {'bytes': 48528, 'sha256': '8716942b411c3525993d2e969f0d8307ba3a5133ccdf9f734ebc9f2847d3acfa'}, 'runtime18_inputs.py': {'bytes': 24471, 'sha256': 'a094b6963e1193fa6f34986ec711e179e1a148ca58a51f514e11798d51c9ff55'}}
SSH = '/usr/bin/ssh'
PYTHON = '/opt/homebrew/bin/python3.12'
SSH_OPTIONS = ['-T', '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes',
    '-o', 'ConnectTimeout=15', '-o', 'ControlMaster=no', '-o', 'ControlPath=none',
    '-o', 'ControlPersist=no', '-o', 'ClearAllForwardings=yes', '-o', 'PermitLocalCommand=no']
SSH_ALIAS = 'scaleway-mac'
PINNED_SSH = {'user': 'm1', 'hostname': '62.210.195.226', 'port': '22',
    'hostkeyalias': '62.210.195.226',
    'userknownhostsfile': '/root/.ssh/known_hosts /root/.ssh/known_hosts2'}

REMOTE_START = "\nimport hashlib,os,stat,sys\nfrom pathlib import Path\ndef need(value,message):\n    if not value: raise ValueError(message)\ndef physical(name):\n    path=Path(name)\n    need(path.is_absolute() and str(path)==os.path.normpath(str(path)), 'canonical input required')\n    need(not any(p.is_symlink() for p in (path,*path.parents)), 'symbolic input refused')\n    need(path.resolve(strict=True)==path and path.is_file(), 'physical original input required')\n    return path\nneed(sys.platform=='darwin' and os.geteuid()==501, 'existing m1 Mac required')\ncontroller,cb,ch,plan,pb,ph=sys.argv[1:]\nkeys=('st_dev','st_ino','st_mode','st_uid','st_gid','st_size','st_mtime_ns','st_ctime_ns','st_nlink')\nfor name,size,wanted in ((controller,int(cb),ch),(plan,int(pb),ph)):\n    path=physical(name)\n    need(0<size<=65536, 'bounded exact control required')\n    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW),'rb') as stream:\n        before=os.fstat(stream.fileno());raw=stream.read(size+1);after=os.fstat(stream.fileno())\n    named=path.lstat()\n    need(stat.S_ISREG(before.st_mode) and before.st_uid==501 and before.st_size==size\n         and len(raw)==size and hashlib.sha256(raw).hexdigest()==wanted\n         and all(getattr(before,k)==getattr(after,k)==getattr(named,k) for k in keys),\n         'exact fd/hash input changed')\nos.execv(sys.executable,[sys.executable,'-B',controller,'--plan',plan,'--plan-sha256',ph])\n"

def require(value, message):
    if not value:
        raise ValueError(message)



def bootstrap_module(path, expected, name):
    """Only co-located, whole-byte-pinned source; no user module search path."""
    require(path.is_absolute() and path.resolve(strict=True) == path
            and not any(p.is_symlink() for p in (path, *path.parents)), 'Physical control path required')
    raw = path.read_bytes()
    require(len(raw) <= MIB and hashlib.sha256(raw).hexdigest() == expected, 'Control source differs: ' + name)
    spec = importlib.util.spec_from_loader('hanlin_cd674_' + name, loader=None)
    module = importlib.util.module_from_spec(spec)
    module.__file__ = str(path)
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    return module



def closed_receipt(value, count=None):
    commands = value['commands']
    require(value['firstFailure'] is None and value['secondaryErrors'] == []
            and value['commandCustodyBlocked'] is False
            and (count is None or len(commands) == count), 'Original receipt is not positively closed')
    groups = []
    for row in commands:
        result = row['result']
        require(result['status'] == 'PASS_COMMAND' and result['exitCode'] == 0
                and result['ownedGroupObservationStatus'] == 'ABSENT_ESRCH'
                and result['ownedGroupPresentAfterExit'] is False
                and result['cleanupErrors'] == [] and result['termination'] == [],
                'Original command is not an unassisted positive exit/absence')
        require(result['pid'] == result['pgid'] and type(result['pid']) is int and result['pid'] > 1,
                'Original command has no exact newly owned process group')
        groups.append(result['pgid'])
    require(groups == value['ownedGroups'] and set(groups) == set(value['latchedAbsentGroups']),
            'Original receipt command/group closure differs')



def remote_command(code, arguments):
    # Every shell word is quoted. The existing remote shell is replaced; no
    # local shell, pipeline, background process or credential interpolation.
    return 'exec ' + shlex.join([PYTHON, '-B', '-c', code, *map(str, arguments)])



def selected_ssh(raw):
    keys = (*PINNED_SSH, 'stricthostkeychecking', 'batchmode', 'controlmaster', 'controlpersist',
            'controlpath', 'clearallforwardings', 'permitlocalcommand', 'requesttty',
            'forkafterauthentication', 'proxycommand', 'proxyjump')
    observed = {}
    for line in raw.decode('utf-8').splitlines():
        key, separator, value = line.partition(' ')
        if separator and key in keys:
            require(key not in observed, 'Duplicate effective SSH setting')
            observed[key] = value
    require(all(observed.get(key) == value for key, value in PINNED_SSH.items()),
            'Existing pinned SSH alias/host/user/known-host identity differs')
    require(observed.get('stricthostkeychecking') in ('true', 'yes')
            and observed.get('batchmode') in ('true', 'yes')
            and observed.get('controlmaster') in ('false', 'no')
            and observed.get('controlpersist') in ('false', 'no', '0')
            and observed.get('controlpath', 'none') == 'none'
            and observed.get('clearallforwardings') in ('true', 'yes')
            and observed.get('permitlocalcommand') in ('false', 'no')
            and observed.get('requesttty') in ('false', 'no')
            and observed.get('forkafterauthentication', 'no') in ('false', 'no')
            and observed.get('proxycommand', 'none') == 'none'
            and observed.get('proxyjump', 'none') == 'none',
            'One foreground direct pinned SSH connection is required')
    return {key: observed.get(key) for key in keys}




def resources(root, *, terminal=False):
    require(root.parent == Path('/tmp') and root.parent.stat().st_dev == Path('/').stat().st_dev,
            'Fresh root-volume /tmp evidence is required')
    info = os.statvfs('/')
    available = info.f_bavail * info.f_frsize
    required = FLOOR + CONCURRENT_RESERVE + (0 if terminal else ALLOWANCE)
    require(available >= required, 'Oracle transport 512 MiB live plus 128 MiB concurrent and finite evidence allowance unavailable')
    return {'path': '/', 'freeBytes': available, 'liveFloorBytes': FLOOR,
            'concurrentReserveBytes': CONCURRENT_RESERVE,
            'admissionAllowanceBytes': ALLOWANCE, 'requiredBytes': required,
            'developmentVolumeReadOrRequired': False}


def local_output(root, custody):
    logical = allocated = files = 0
    for path in root.rglob('*'):
        item = path.lstat()
        require(not stat.S_ISLNK(item.st_mode) and item.st_dev == root.stat().st_dev,
                'Only this owned physical transport tree is allowed')
        if stat.S_ISDIR(item.st_mode):
            continue
        require(stat.S_ISREG(item.st_mode) and item.st_uid == 0 and item.st_size <= FILE_CAP,
                'Bounded root-owned ordinary transport file required')
        files += 1
        logical += item.st_size
        allocated += item.st_blocks * 512
        require(files <= 64 and max(logical, allocated) <= ALLOWANCE - FILE_CAP,
                'Finite local transport output envelope exceeded')
    return {'files': files, 'logicalBytes': logical, 'allocatedBytes': allocated,
            'aggregateCapBytes': ALLOWANCE, 'perFileKernelCapBytes': FILE_CAP,
            'terminalReceiptReserveBytes': FILE_CAP,
            'measurement': 'BOUNDARY_ONE_SECOND_OWNER_POLL_AND_TERMINAL_NOT_KERNEL_AGGREGATE_QUOTA'}



class TransportResourcePoll:
    """Private module adapter; return actual disk values and preserve owner cleanup."""
    def __init__(self, original, root, custody):
        self.original, self.root, self.custody = original, root, custody

    def disk_usage(self, path):
        require(Path(path) == self.root / 'commands',
                'Only the exact owned transport command tree may use this adapter')
        resources(self.root)
        local_output(self.root, self.custody)
        return self.original.disk_usage(path)


def exact_ref(row, path, maximum=MIB):
    require(isinstance(row, dict) and set(row) == {'path', 'bytes', 'sha256'}
            and row['path'] == str(path) and type(row['bytes']) is int
            and 0 < row['bytes'] <= maximum and re.fullmatch('[0-9a-f]{64}', row['sha256']),
            'Explicit exact bounded file reference required')


def predecessor(row, role, custody):
    """Read only the actual fresh materialization receipt for this same slice."""
    raw = custody.read(row, 2 * MIB)
    value = json.loads(raw)
    kind = role.removeprefix("materialize-")
    native_root = NATIVE_PARENT / ("pinkha-dual-native-v1-" + MANIFEST_SHA[:12] + "-" + kind)
    require(value["status"] == "SOURCE_MATERIALIZED_NOT_BUILT"
            and value["sourceManifestSHA256"] == MANIFEST_SHA
            and value["sourceOverlaySHA256"] == OVERLAY_SHA
            and value["sourceFiles"] == 4930 and len(value["sourceModes"]) == 4930
            and value["childrenStarted"] == 0 and value["nativeBuilds"] == 0
            and value["applicationBuilds"] == 0 and value["runtimeAcceptance"] is False
            and value["firstFailure"] is None and value["secondaryErrors"] == [],
            "Actual new Runtime18 materialization is required before native bind")
    return value


def admit(plan, custody, self_ref):
    require(sys.platform.startswith("linux") and os.geteuid() == 0,
            "Existing Oracle root context required")
    require(plan["schema"] == "pinkha-runtime18-owned-ssh-phase-plan-v1"
            and plan["readyToExecute"] is True and plan["controllerSHA256"] == self_ref["sha256"]
            and plan["role"] in INNER and plan["sourceManifestSHA256"] == MANIFEST_SHA
            and plan["sourceOverlaySHA256"] == OVERLAY_SHA,
            "Finite root-authorized native transport remains unbound")
    role = plan["role"]
    require(role == "device", "bounded_resource_transport_is_device_only")
    require(plan["innerDeadlineSeconds"] == INNER[role]
            and plan["sshTimeoutSeconds"] == SSH_SECONDS[role]
            and plan["oracleExecutionTimeoutSeconds"] == ORACLE_SECONDS[role] <= 3600,
            "Exact native whole-operation and transport deadlines are mandatory")
    require(plan["automaticRetry"] is False and plan["currentAppAcceptance"] is False
            and plan["sharedAppBuildAuthorized"] is False and plan["runtimeActivation"] is False
            and plan["finalSourceSDKNativeProductTuple"] is None,
            "Unrelated acceptance, retry and App activation are outside this transport")
    require(plan["localResourceContract"] == {"liveFloorBytes": FLOOR,
            "concurrentReserveBytes": CONCURRENT_RESERVE, "growthAllowanceBytes": ALLOWANCE,
            "perFileBytes": FILE_CAP, "developmentVolumeRequired": False},
            "Exact reviewed Oracle-only transport envelope required")
    exact_ref(plan["remoteController"], MAC_CONTROLS / "native_phase.py", 65536)
    require(plan["remoteController"]["bytes"] == REMOTE_BYTES
            and plan["remoteController"]["sha256"] == REMOTE_SHA,
            "Exact source-reviewed native same-process wrapper required")
    exact_ref(plan["remotePhasePlan"], MAC_CONTROLS / (role + ".wrapper.json"), 65536)
    phase_raw = custody.read(plan["phasePlanOriginal"], 65536)
    require(len(phase_raw) == plan["remotePhasePlan"]["bytes"]
            and hashlib.sha256(phase_raw).hexdigest() == plan["remotePhasePlan"]["sha256"],
            "Local review copy must equal the actual uploaded wrapper plan")
    phase = json.loads(phase_raw)
    kind = role.removeprefix("materialize-")
    native_root = NATIVE_PARENT / ("pinkha-dual-native-v1-" + MANIFEST_SHA[:12] + "-" + kind)
    require(phase["schema"] == "runtime18-native-foreground-wrapper-plan-v1"
            and phase["readyToExecute"] is True and phase["role"] == role
            and phase["controllerSHA256"] == REMOTE_SHA
            and phase["sourceManifestSHA256"] == MANIFEST_SHA and phase["sourceOverlaySHA256"] == OVERLAY_SHA
            and phase["outputRoot"] == str(MAC_ROOTS[role]) and phase["nativeRoot"] == str(native_root)
            and phase["innerDeadlineSeconds"] == INNER[role]
            and phase["sshTimeoutSeconds"] == SSH_SECONDS[role]
            and phase["oracleExecutionTimeoutSeconds"] == ORACLE_SECONDS[role]
            and phase["applicationBuilds"] == 0 and phase["runtimeAcceptance"] is False
            and phase["finalNativeTuple"] is None,
            "Exact fixed native wrapper admission is required")
    controller_name = "runtime18_inputs.py" if role.startswith("materialize-") else "build_apple_runtime18.py"
    expected = NATIVE_CONTROLLERS[controller_name]
    exact_ref(phase["nativeController"], MAC_CONTROLS / controller_name, 65536)
    require(phase["nativeController"]["bytes"] == expected["bytes"]
            and phase["nativeController"]["sha256"] == expected["sha256"],
            "Unchanged reviewed native phase controller required")
    exact_ref(phase["nativeAdmission"], MAC_CONTROLS / (role + ".phase.json"), 65536)
    native_raw = custody.read(plan["nativeAdmissionOriginal"], 65536)
    require(len(native_raw) == phase["nativeAdmission"]["bytes"]
            and hashlib.sha256(native_raw).hexdigest() == phase["nativeAdmission"]["sha256"],
            "Local original native admission must equal the remote bytes")
    native = json.loads(native_raw)
    require(native["schema"] == "pinkha-runtime18-apple-phase-v1" and native["ready"] is True
            and native["phase"] == role and native["controllerSHA256"] == expected["sha256"]
            and native["sourceManifestSHA256"] == MANIFEST_SHA and native["sourceOverlaySHA256"] == OVERLAY_SHA
            and native["targetRoot"] == str(native_root)
            and native["applicationBuilds"] == 0 and native["runtimeAcceptance"] is False,
            "Actual original native controller admission is mandatory")
    if role.startswith("materialize-"):
        require(plan["materializeReceiptOriginal"] is None and native["materializationReceipt"] is None,
                "Materialization does not consume invented future evidence")
    else:
        predecessor(plan["materializeReceiptOriginal"], role, custody)
        require(native["materializationReceipt"]["path"] == str(native_root / "materialization.json")
                and native["materializationReceipt"]["sha256"] == plan["materializeReceiptOriginal"]["sha256"],
                "Original phase must consume this same actual materialization")
    window_raw = custody.read(plan["phaseWindowOriginal"], 65536)
    require(len(window_raw) == phase["rootWindow"]["bytes"]
            and hashlib.sha256(window_raw).hexdigest() == phase["rootWindow"]["sha256"]
            and native["rootWindow"]["path"] == phase["rootWindow"]["path"]
            and native["rootWindow"]["sha256"] == phase["rootWindow"]["sha256"],
            "Exact original shared native phase grant is required")
    grant = json.loads(window_raw)
    require(grant["status"] == "AUTHORIZED_RUNTIME18_C13_NATIVE_PHASE" and grant["phase"] == role
            and grant["sourceManifestSHA256"] == MANIFEST_SHA and grant["controllerSHA256"] == expected["sha256"]
            and grant["targetRoot"] == str(native_root)
            and grant["foregroundWrapperSHA256"] == REMOTE_SHA
            and grant["foregroundOutputRoot"] == str(MAC_ROOTS[role])
            and grant["activeSeconds"] == INNER[role]
            and grant["sshTimeoutSeconds"] == SSH_SECONDS[role]
            and grant["oracleExecutionTimeoutSeconds"] == ORACLE_SECONDS[role]
            and grant["originalLiveFloorBytes"] == MAC_FLOOR and grant["maxInvocations"] == 1
            and grant["applicationBuilds"] == 0 and grant["runtimeAcceptance"] is False,
            "Transport cannot create or expand the original native phase grant")
    transport_window = json.loads(custody.read(plan["rootWindow"], 65536))
    require(transport_window["status"] == "ROOT_AUTHORIZED_RUNTIME18_FOREGROUND_SSH_PHASE"
            and transport_window["role"] == role and transport_window["controllerSHA256"] == self_ref["sha256"]
            and transport_window["remotePhasePlan"] == plan["remotePhasePlan"]
            and transport_window["outputRoot"] == plan["outputRoot"]
            and transport_window["innerDeadlineSeconds"] == INNER[role]
            and transport_window["sshTimeoutSeconds"] == SSH_SECONDS[role]
            and transport_window["oracleExecutionTimeoutSeconds"] == ORACLE_SECONDS[role]
            and transport_window["localResourceContract"] == plan["localResourceContract"]
            and transport_window["automaticRetry"] is False,
            "Separate exact root foreground transport grant required")
    require(plan["lifecycle"]["bytes"] == 63344 and plan["lifecycle"]["sha256"] == OWNER_SHA,
            "Unchanged original73bb lifecycle is mandatory")
    return phase, transport_window


def command(owner, writes, record, custody, root, argv, label, seconds):
    require(record['firstFailure'] is None and not owner.cancelled
            and set(owner.groups) <= owner.absent_groups,
            'An earlier failure or unresolved owned local group bars every later command')
    resources(root)
    local_output(root, custody)
    writes.begin(owner.root / label)
    try:
        # Deliberately no timeout min/clamp:600/1200 are the remote owner's
        # deadlines; this exact local SSH command retains660/1260.
        # The private disk_usage adapter above supplies the explicit Oracle
        # envelope on the unchanged one-second owner loop. Actual disk values
        # are returned unchanged; the generic 2 GiB guard remains for Mac work.
        log, outcome = owner.run(argv, label, seconds, checked=False, capacity=False)
        record['commands'].append({'label': label, 'result': outcome,
                                   'mergedOutput': custody.file_ref(log, MIB)})
        require(outcome['status'] == 'PASS_COMMAND' and outcome['exitCode'] == 0
                and outcome['ownedGroupObservationStatus'] == 'ABSENT_ESRCH'
                and not outcome['termination'] and not outcome['cleanupErrors'],
                'Original foreground command did not complete positively: ' + label)
        require(set(owner.groups) <= owner.absent_groups and not owner.cancelled,
                'Original local owned-group custody remains unresolved')
        local_output(root, custody)
        return log.read_bytes()
    except BaseException as exc:
        if record['firstFailure'] is None:
            record['firstFailure'] = custody.error(exc)
        raise
    finally:
        writes.end()


def reported_terminal(raw, role):
    require(len(raw) <= MIB, 'Bounded original foreground SSH output required')
    found = []
    for line in raw.splitlines():
        if line.startswith(b'{'):
            try:
                value = json.loads(line)
            except (ValueError, UnicodeError):
                continue
            if isinstance(value, dict) and set(value) == {'status', 'receipt', 'firstFailure', 'allKnownGroupsClosed'}:
                found.append(value)
    require(len(found) == 1, 'Exactly one original Mac terminal summary is required')
    value = found[0]
    require(value['status'] == STATUSES[role] and value['firstFailure'] is None
            and value['allKnownGroupsClosed'] is True, 'Mac did not report its original successful closed phase')
    exact_ref(value['receipt'], MAC_ROOTS[role] / 'receipt.json', 8 * MIB)
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', required=True)
    parser.add_argument('--plan-sha256', required=True)
    args = parser.parse_args()
    directory = Path(__file__).absolute().parent
    custody = bootstrap_module(directory / 'custody.py', CUSTODY_SHA, 'transport_custody')
    self_ref = custody.file_ref(Path(__file__).absolute(), MIB)
    plan_ref = custody.file_ref(Path(args.plan), 65536)
    require(plan_ref['sha256'] == args.plan_sha256, 'Exact original transport plan required')
    plan = json.loads(custody.read(plan_ref, 65536))
    phase, window = admit(plan, custody, self_ref)
    root = custody.physical(Path(plan['outputRoot']), exists=False)
    require(root.parent == Path('/tmp')
            and root.name == 'pinkha-native64-' + plan['role'] + '-ssh-resource-20261129-1',
            'Exact fresh root-owned transport namespace required')
    before = resources(root)
    lifecycle = custody.load(plan['lifecycle'], 'transport_owned73bb', OWNER_SHA)
    require(lifecycle.FLOOR == MAC_FLOOR, 'Original owner 2 GiB guard source differs')
    original_shutil = lifecycle.shutil
    previous_limit = resource.getrlimit(resource.RLIMIT_FSIZE)
    ceiling = FILE_CAP if previous_limit[1] == resource.RLIM_INFINITY else min(FILE_CAP, previous_limit[1])
    resource.setrlimit(resource.RLIMIT_FSIZE, (ceiling, ceiling))
    root.mkdir(mode=0o700)
    record = {'schema': 'pinkha-runtime18-owned-ssh-phase-receipt-v1', 'status': 'STARTED',
        'controller': self_ref, 'plan': plan_ref, 'role': plan['role'], 'rootWindow': plan['rootWindow'],
        'sourceManifestSHA256': MANIFEST_SHA, 'sourceOverlaySHA256': OVERLAY_SHA, 'remoteController': plan['remoteController'],
        'remotePhasePlan': plan['remotePhasePlan'], 'resourcesBefore': before,
        'innerDeadlineSeconds': INNER[plan['role']], 'sshTimeoutSeconds': SSH_SECONDS[plan['role']],
        'oracleExecutionTimeoutSeconds': ORACLE_SECONDS[plan['role']], 'commands': [],
        'ownedGroups': [], 'latchedAbsentGroups': [], 'commandCustodyBlocked': False,
        'firstFailure': None, 'secondaryErrors': [], 'remoteCustody': 'NOT_CONTACTED',
        'remoteReceiptOriginalVerified': False, 'automaticRetry': False,
        'currentAppAcceptance': False, 'runtimeActivation': False, 'sharedAppBuildAuthorized': False,
        'finalSourceSDKNativeProductTuple': None, 'startedAt': time.time()}
    owner = None
    primary = None
    def interrupted(signum, _frame):
        raise InterruptedError('Owned foreground SSH transport interrupted: ' + str(signum))
    for signum in (signal.SIGTERM, signal.SIGINT):
        signal.signal(signum, interrupted)
    try:
        custody.write(root / 'admitted-plan.original.json', custody.read(plan_ref, 65536))
        custody.write(root / 'mac-phase-plan.original.json', custody.read(plan['phasePlanOriginal'], 65536))
        owner = lifecycle.Commands(root / 'commands', root)
        lifecycle.shutil = TransportResourcePoll(original_shutil, root, custody)
        writes = custody.OriginalOutcomeWrites(lifecycle.write, owner, record)
        lifecycle.write = writes
        raw = command(owner, writes, record, custody, root,
                      [SSH, '-G', *SSH_OPTIONS, SSH_ALIAS], '1-effective-pinned-ssh', 15)
        record['effectiveNonsecretSSHSettings'] = selected_ssh(raw)
        controller, remote_plan = plan['remoteController'], plan['remotePhasePlan']
        launch = remote_command(REMOTE_START, [controller['path'], controller['bytes'], controller['sha256'],
                                               remote_plan['path'], remote_plan['bytes'], remote_plan['sha256']])
        record['remoteCustody'] = 'UNKNOWN_UNTIL_EXACT_REMOTE_ORIGINAL_RECEIPT'
        raw = command(owner, writes, record, custody, root,
                      [SSH, *SSH_OPTIONS, SSH_ALIAS, launch], '2-one-foreground-mac-phase', SSH_SECONDS[plan['role']])
        record['remoteReportedTerminal'] = reported_terminal(raw, plan['role'])
        record['remoteCustody'] = 'SSH_EXIT0_REMOTE_REPORTS_CLOSED_ORIGINAL_RECEIPT_PENDING'
        record['requiredRemoteOriginalReceipt'] = record['remoteReportedTerminal']['receipt']
        require(custody.file_ref(Path(__file__).absolute(), MIB) == self_ref
                and custody.file_ref(Path(args.plan), 65536) == plan_ref, 'Transport source/plan changed')
        custody.read(plan['rootWindow'], 65536)
        custody.read(plan['phasePlanOriginal'], 65536)
        custody.read(plan['phaseWindowOriginal'], 65536)
        custody.read(plan['nativeAdmissionOriginal'], 65536)
        record['status'] = 'PASS_FOREGROUND_SSH_TRANSPORT_ONLY_REMOTE_RECEIPT_PENDING'
    except BaseException as exc:
        primary = exc
        if record['firstFailure'] is None:
            record['firstFailure'] = custody.error(exc)
    finally:
        lifecycle.shutil = original_shutil
        if owner is not None:
            record['ownedGroups'] = list(owner.groups)
            record['latchedAbsentGroups'] = sorted(owner.absent_groups)
            record['commandCustodyBlocked'] = owner.cancelled or not set(owner.groups) <= owner.absent_groups
            if record['commandCustodyBlocked'] and record['firstFailure'] is None:
                record['firstFailure'] = {'type': 'OriginalOwnedGroupOutcome',
                    'message': 'Original local SSH group closure remains unresolved'}
        try:
            record['resourcesAfter'] = resources(root, terminal=True)
            record['outputFootprint'] = local_output(root, custody)
        except BaseException as exc:
            if record['firstFailure'] is None:
                record['firstFailure'], primary = custody.error(exc), exc
            else:
                record['secondaryErrors'].append({'phase': 'terminal-file-resource-observation', **custody.error(exc)})
        if record['firstFailure'] is not None or record['secondaryErrors'] or record['commandCustodyBlocked']:
            record['status'] = 'FAIL_FOREGROUND_SSH_TRANSPORT'
            if record['remoteCustody'] != 'NOT_CONTACTED':
                record['remoteCustody'] = 'UNKNOWN_UNTIL_EXACT_REMOTE_ORIGINAL_RECEIPT'
        record['finishedAt'] = time.time()
        try:
            receipt = custody.write(root / 'receipt.json', record)
            print(json.dumps({'status': record['status'], 'receipt': receipt,
                'firstFailure': record['firstFailure'], 'remoteCustody': record['remoteCustody'],
                'commandCustodyBlocked': record['commandCustodyBlocked']}, sort_keys=True))
        except BaseException as exc:
            if record['firstFailure'] is None:
                record['firstFailure'], primary = custody.error(exc), exc
            else:
                record['secondaryErrors'].append({'phase': 'terminal-receipt-write', **custody.error(exc)})
            record['status'] = 'FAIL_FOREGROUND_SSH_TRANSPORT'
            if record['remoteCustody'] != 'NOT_CONTACTED':
                record['remoteCustody'] = 'UNKNOWN_UNTIL_EXACT_REMOTE_ORIGINAL_RECEIPT'
            print(json.dumps(record, sort_keys=True))
    return 0 if record['status'] == 'PASS_FOREGROUND_SSH_TRANSPORT_ONLY_REMOTE_RECEIPT_PENDING' else 1


if __name__ == '__main__':
    raise SystemExit(main())
