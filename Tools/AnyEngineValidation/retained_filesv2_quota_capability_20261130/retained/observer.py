#!/usr/bin/env python3
"""Observe the retained production account's quota once.

Ordinary native startup may resume existing upload jobs. No controller call
creates an account/file, uploads, retries, redeems a code, or changes a role.
This source is not permission to run: the caller must hold the native window.
"""
import argparse
import ast
import calendar
from contextlib import contextmanager
from datetime import datetime
import hashlib
import http.client
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import signal
import socket
import stat
import sys
import time
import types

sys.dont_write_bytecode = True
HERE = Path(__file__).absolute().parent
PLAN_SHA = 'b231fa2f6fc13261e352bb525a693e2a00a36f8c08dd566e175af7876646689d'
OUTPUT = Path('/mnt/development/projects/evidence/pinkha-n-retained-cloud-quota-20261128-attempt1')
MIB = 1024**2
ROOT_FLOOR, DEV_FLOOR = 2*1024**3, 512*MIB
ROOT_RESERVE, DEV_RESERVE = 128*MIB, 32*MIB
OUTPUT_CAP, LOG_CAP = 32*MIB, 8*MIB
MAIN_SECONDS, PHASE_SECONDS, FINAL_SECONDS = 360, 240, 60
STOP_SIGNALS = {signal.SIGTERM, signal.SIGINT}


def require(value, message):
    if not value:
        raise AssertionError(message)


def identity(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def signature(info):
    return tuple(getattr(info, name) for name in (
        'st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_uid', 'st_gid',
        'st_size', 'st_blocks', 'st_atime_ns', 'st_mtime_ns', 'st_ctime_ns'))


def physical_directory(path):
    require(path.is_absolute() and path.resolve()==path and not path.is_symlink(),
            'fixed physical directory')
    info = path.lstat()
    require(stat.S_ISDIR(info.st_mode), 'directory required')
    return info


def public_read(path, maximum=8*MIB, check=lambda: None):
    check()
    require(path.is_absolute() and path.resolve()==path, 'physical public input')
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and
            before.st_size<=maximum, 'bounded independent regular public input')
    fd = os.open(path, os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as stream:
        require(signature(os.fstat(stream.fileno()))==signature(before), 'opened public identity')
        raw = stream.read(before.st_size+1)
        require(signature(os.fstat(stream.fileno()))==signature(before), 'public input changed while read')
    require(signature(path.lstat())==signature(before) and len(raw)==before.st_size, 'public input changed after read')
    return raw


def public_hash(path, maximum, check):
    check()
    require(path.is_absolute() and path.resolve()==path, 'physical public hash input')
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_size<=maximum,
            'bounded independent public hash input')
    digest = hashlib.sha256()
    count = 0
    fd = os.open(path, os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as stream:
        require(signature(os.fstat(stream.fileno()))==signature(before), 'public hash opened identity')
        while True:
            check()
            block = stream.read(min(1024*1024, before.st_size-count+1))
            if not block:
                break
            count += len(block)
            require(count<=before.st_size, 'public hash size grew')
            digest.update(block)
        require(signature(os.fstat(stream.fileno()))==signature(before), 'public hash final descriptor identity')
    require(signature(path.lstat())==signature(before) and count==before.st_size, 'public hash final path identity')
    return {'bytes': count, 'sha256': digest.hexdigest()}, before


def object_json(raw):
    def unique(items):
        result = {}
        for key, value in items:
            require(key not in result, 'duplicate JSON key')
            result[key] = value
        return result
    value = json.loads(raw, object_pairs_hook=unique)
    require(isinstance(value, dict), 'JSON object required')
    return value


def fsync_dir(path):
    fd = os.open(path, os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def timestamp_ns(value):
    require(isinstance(value, str), 'raw RFC3339 timestamp string')
    match = re.fullmatch(r'(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.(\d{1,9}))?(Z|[+-]\d{2}:\d{2})', value)
    require(match is not None, 'bounded RFC3339 nanosecond timestamp')
    year, month, day, hour, minute, second = [int(match[i]) for i in range(1, 7)]
    datetime(year, month, day, hour, minute, second)
    zone = match[8]
    offset = 0
    if zone!='Z':
        zh, zm = int(zone[1:3]), int(zone[4:6])
        require(zh<=23 and zm<=59, 'RFC3339 offset range')
        offset = (1 if zone[0]=='+' else -1)*(zh*3600+zm*60)
    return (calendar.timegm((year,month,day,hour,minute,second))-offset)*10**9+int((match[7] or '').ljust(9,'0'))


def unsigned(value, maximum):
    require(type(value) is int and 0<=value<=maximum, 'exact unsigned integer')
    return value


def normal(row):
    return row.get('exitCode')==0 and row.get('processGroupAbsent') is True and \
        row.get('forcedCleanup') is False and row.get('cleanupErrors')==[] and \
        row.get('signals')==[] and row.get('unreapedLeaderDuringGroupCleanup') is True


def main():
    require(not sys.flags.optimize, 'assertions must remain enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--self-sha256', required=True)
    parser.add_argument('--plan-sha256', required=True)
    args = parser.parse_args()
    require(os.geteuid()==0 and os.uname().nodename=='torah-social', 'fixed authorized Oracle host')
    require(re.fullmatch(r'[0-9a-f]{64}', args.self_sha256) and args.plan_sha256==PLAN_SHA,
            'caller-pinned source and fixed plan')
    own_path = Path(__file__).absolute()
    own_raw = public_read(own_path)
    require(identity(own_raw)['sha256']==args.self_sha256, 'exact caller-pinned controller')
    plan_path = HERE/'QUOTA_OBSERVATION_PLAN.json'
    plan_raw = public_read(plan_path)
    require(identity(plan_raw)['sha256']==PLAN_SHA, 'exact plan bytes')
    plan = object_json(plan_raw)
    require(plan['protocol']=='pinkha-retained-cloud-quota-observation-plan-v1' and
            plan['output']==str(OUTPUT) and plan['sourceFiles']==1638 and plan['sdkSourceFiles']==750,
            'fixed one-account quota plan')
    policy = plan['resourcePolicy']
    require(policy=={
        'rootFloorBytes':ROOT_FLOOR,'developmentFloorBytes':DEV_FLOOR,
        'rootAdmissionReserveBytes':ROOT_RESERVE,'developmentAdmissionReserveBytes':DEV_RESERVE,
        'ownedOutputCapBytes':OUTPUT_CAP,'logCapBytes':LOG_CAP,'controllerSeconds':MAIN_SECONDS,
        'phaseSeconds':PHASE_SECONDS,'finalSeconds':FINAL_SECONDS,'outerSeconds':480,
        'maximumNativeProcesses':1,'maximumQuotaGETs':1,'maximumHTTPRequests':80,
        'maximumResponseBytes':65536,'memoryAdmissionBytes':2*1024**3,
        'nativeGoMemoryLimit':'512MiB','nativeWorkers':2}, 'unchanged finite native resource policy')
    account_id, tech_id = plan['account']['id'], plan['account']['techSpaceId']
    account_dir = Path(plan['account']['dataDir'])
    source_root = Path(plan['sourceRoot'])
    binary = Path(plan['native']['path'])
    network_id, space_id, object_id = plan['networkId'], plan['spaceId'], plan['objectId']
    prefix = '/v1/spaces/'+space_id
    file_route = prefix+'/files?objectId='+object_id
    member_route = prefix+'/members/me'
    pending_ids = plan['pendingFileIds']
    status_routes = {fid:prefix+'/files/'+fid+'/status' for fid in pending_ids}
    allowed_paths = {'/v1/health','/v1/account','/v1/account/limits',member_route,file_route,*status_routes.values()}
    require(len(pending_ids)==2 and len(set(pending_ids))==2 and len(allowed_paths)==7,
            'exact one quota route, two original jobs and fixed identity routes')
    require(set(plan['publicInputs'])=={
        'quotaHistory','healthHistory','accountHistory','memberHistory','config','nodeconf',
        'producer','compiledInputs','actualHTTP4','ownership','ownerProof','timerSource','timerProof'},
        'closed public control allowlist')
    physical_directory(HERE)
    physical_directory(OUTPUT.parent)
    require(not os.path.lexists(OUTPUT), 'exclusive new quota observation output')
    os.umask(0o077)
    started = time.monotonic()
    main_deadline = started+MAIN_SECONDS
    final_deadline = None
    active_deadline = None
    owned_output = False
    next_serial = 0
    last_census = 0.0
    public_inputs = {
        str(own_path):{'identity':identity(own_raw),'maximum':8*MIB},
        str(plan_path):{'identity':identity(plan_raw),'maximum':8*MIB}}
    expected_source = None
    binary_before = None
    account_directory_before = None
    result = {
        'protocol':'pinkha-retained-cloud-quota-observation-v1','status':'RUNNING',
        'controller':identity(own_raw),'plan':identity(plan_raw),'resourcePolicy':policy,
        'accountFileReadsByController':0,'accountCopies':0,'privateRecordExports':0,
        'newAccountCalls':0,'newFileCreateOrUploadCalls':0,'explicitRetryCalls':0,
        'redeemAccessCodeCalls':0,'paymentCalls':0,'roleOrInviteCalls':0,
        'compilerInvocations':0,'oldTestMethodsReexecuted':0,'nativeStarts':0,'nativeStartAttempts':0,
        'storageQuotaGETDispatches':0,'nativeOperationalStoreWritesPossible':True,
        'existingUploadResetOrResumePossible':True,
        'freshAccountByteCustodyClaim':False,'cloudCustodyRecoveryAccepted':False,
        'processes':[],'requests':[],'errors':[],'completionErrors':[],
        'scope':{'accountId':account_id,'techSpaceId':tech_id,'networkId':network_id,
                 'spaceId':space_id,'objectId':object_id,'originalPendingFileIds':pending_ids}}

    def save_json(path, value):
        nonlocal next_serial
        require(owned_output and path.is_relative_to(OUTPUT), 'owned receipt destination')
        next_serial += 1
        tmp = path.with_name(path.name+'.next-'+str(next_serial))
        raw = (json.dumps(value,sort_keys=True,indent=2)+'\n').encode()
        require(len(raw)<=4*MIB, 'bounded evidence document')
        fd = os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
        with os.fdopen(fd,'wb') as stream:
            stream.write(raw);stream.flush();os.fsync(stream.fileno())
        os.replace(tmp,path);fsync_dir(path.parent)

    def save():
        result['seconds'] = round(time.monotonic()-started,3)
        save_json(OUTPUT/'result.json',result)

    def measure_output():
        if not owned_output:
            return 0
        total = 0
        count = 0
        stack = [OUTPUT]
        while stack:
            path = stack.pop()
            info = path.lstat()
            require(not stat.S_ISLNK(info.st_mode), 'no owned output alias')
            total += info.st_blocks*512
            count += 1
            require(count<=1000 and total<=OUTPUT_CAP, 'whole owned output allocation bound')
            if stat.S_ISDIR(info.st_mode):
                fd = os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC)
                try:
                    names = os.listdir(fd)
                finally:
                    os.close(fd)
                stack.extend(path/name for name in names)
            else:
                require(stat.S_ISREG(info.st_mode) and info.st_nlink==1, 'ordinary owned evidence file')
                require(info.st_size<=LOG_CAP if path.name=='original.log' else info.st_size<=4*MIB,
                        'per-file owned evidence bound')
        result['peakOwnedBytes'] = max(total,result.get('peakOwnedBytes',0))
        return total

    def guard(admit=False, force=False):
        nonlocal last_census
        now = time.monotonic()
        require(now < (final_deadline if final_deadline is not None else main_deadline),
                'finite quota controller or final audit deadline')
        if active_deadline is not None:
            require(now<active_deadline, 'absolute active native phase deadline')
        if owned_output:
            require(not (OUTPUT/'abort').exists(), 'owned abort requested')
        free = {'root':shutil.disk_usage('/').free,'development':shutil.disk_usage('/mnt/development').free}
        for name,floor,reserve in [('root',ROOT_FLOOR,ROOT_RESERVE),('development',DEV_FLOOR,DEV_RESERVE)]:
            result.setdefault('minimumFreeBytes',{})[name] = min(free[name],result.get('minimumFreeBytes',{}).get(name,free[name]))
            require(free[name]>=floor+(reserve if admit else 0), name+' unchanged quota storage gate')
        if force or now-last_census>=1:
            last_census=now
            measure_output()
        return free

    def pin(path, sha, size=None, maximum=8*MIB):
        raw = public_read(path,maximum,guard)
        require(identity(raw)['sha256']==sha and (size is None or len(raw)==size),
                'exact public control: '+str(path))
        public_inputs[str(path)] = {'identity':identity(raw),'maximum':maximum}
        return raw

    def read_spec(label):
        spec=plan['publicInputs'][label]
        return pin(Path(spec['path']),spec['sha256'],spec.get('bytes'))

    def validate_source_map(value):
        require(set(value)=={'files','modes'} and isinstance(value['files'],dict) and isinstance(value['modes'],dict),
                'full source/permission map')
        require(len(value['files'])==1638 and set(value['files'])==set(value['modes']) and
                sum(n.startswith('.runtime-artifacts/sdk-source/') for n in value['files'])==750,
                'complete actual 1638/SDK750 public source closure')
        for name,row in value['files'].items():
            p=PurePosixPath(name)
            require(not p.is_absolute() and str(p)==name and '..' not in p.parts and '.' not in p.parts,
                    'safe relative public source name')
            require(set(row)=={'bytes','sha256'} and type(row['bytes']) is int and 0<=row['bytes']<=8*MIB and
                    re.fullmatch(r'[0-9a-f]{64}',row['sha256']) and
                    type(value['modes'][name]) is int and 0<=value['modes'][name]<=0o7777,
                    'bounded public source row')
        return value

    def inventory_source():
        require(expected_source is not None, 'source allowlist established before leaf reads')
        physical_directory(source_root)
        found={}
        modes={}
        stack=[source_root]
        count=0
        while stack:
            guard()
            directory=stack.pop()
            fd=os.open(directory,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC)
            try:
                names=sorted(os.listdir(fd))
            finally:
                os.close(fd)
            for name in names:
                guard()
                path=directory/name;info=path.lstat();count+=1
                require(count<=10000 and not stat.S_ISLNK(info.st_mode),'finite physical public source tree')
                if stat.S_ISDIR(info.st_mode):
                    stack.append(path)
                    continue
                rel=path.relative_to(source_root).as_posix()
                require(rel in expected_source['files'] and stat.S_ISREG(info.st_mode),
                        'only declared public source leaves')
                found[rel]=identity(public_read(path,8*MIB,guard))
                modes[rel]=stat.S_IMODE(info.st_mode)
        require({'files':found,'modes':modes}==expected_source,'complete current native source bytes and modes')
        return {'files':len(found),'sdkFiles':sum(n.startswith('.runtime-artifacts/sdk-source/') for n in found)}

    def no_competing_account_process():
        began=time.monotonic();found=[];examined=0
        prefix_bytes=os.fsencode(str(account_dir))
        for directory in Path('/proc').iterdir():
            if not directory.name.isdecimal() or int(directory.name)==os.getpid():
                continue
            guard();examined+=1
            require(examined<=100000 and time.monotonic()-began<10,'bounded current process metadata census')
            try:
                with (directory/'cmdline').open('rb') as stream:
                    raw=stream.read(131073)
            except (FileNotFoundError,ProcessLookupError):
                continue
            require(len(raw)<=131072,'bounded process metadata')
            if prefix_bytes in raw:
                found.append(int(directory.name))
        require(not found,'another current process names the retained account directory')
        return {'processesExamined':examined,'matchingProcesses':0,'accountContentsRead':False}

    def save_command(path,value):
        require(path.parent==OUTPUT/'alice-quota' and path.name in ('started.json','result.json'),
                'sole owned native command receipts')
        save_json(path,value);save()

    def preserve_response(row,raw):
        require(len(raw)<=65536,'bounded raw quota/identity response')
        path=OUTPUT/'responses'/(str(row['ordinal']).zfill(3)+'.json')
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
        with os.fdopen(fd,'wb') as stream:
            stream.write(raw);stream.flush();os.fsync(stream.fileno())
        fsync_dir(path.parent)
        row['response']=identity(raw);row['responsePath']=str(path)
        require(public_read(path,65536,guard)==raw,'exact complete raw response retention')

    def interrupted(number,_frame):
        raise RuntimeError('quota controller interrupted by signal '+str(number))

    for number in STOP_SIGNALS:
        signal.signal(number,interrupted)
    signal.pthread_sigmask(signal.SIG_UNBLOCK,STOP_SIGNALS)
    try:
        result['admissionFreeBytes']=guard(True,True)
        mem=int(next(line.split()[1] for line in Path('/proc/meminfo').read_text().splitlines() if line.startswith('MemAvailable:')))*1024
        require(mem>=2*1024**3,'unchanged native memory admission')
        result['memAvailableBefore']=mem
        previous_mask=signal.pthread_sigmask(signal.SIG_BLOCK,STOP_SIGNALS)
        try:
            OUTPUT.mkdir(mode=0o700,exist_ok=False)
            owned_output=True
            os.chmod(OUTPUT,0o700)
            fsync_dir(OUTPUT);fsync_dir(OUTPUT.parent)
            fd=os.open(OUTPUT/'result.json',os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
            with os.fdopen(fd,'wb') as stream:
                stream.write(b'{}\n');stream.flush();os.fsync(stream.fileno())
            fsync_dir(OUTPUT)
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK,previous_mask)
        save()
        controls={name:read_spec(name) for name in plan['publicInputs']}
        history=object_json(controls['quotaHistory'])
        old_health=object_json(controls['healthHistory'])
        old_account=object_json(controls['accountHistory'])
        old_member=object_json(controls['memberHistory'])
        require(history['status']=='OBSERVED_CLOUD_ACCOUNT_LIMITS_NO_EXPLICIT_RETRY' and
                history['allOwnedGroupsAbsent'] is True and history['process']['exitCode']==0 and
                history['process']['groupAbsent'] is True and history['cloudQuotaRecoveryAccepted'] is False,
                'historical closed quota observation, not current capacity')
        require(history['limits']==plan['historicalLimits'] and history['configSHA256']==plan['publicInputs']['config']['sha256'] and
                history['accountCreates']==history['fileCreates']==history['fileRetryCalls']==history['inviteCalls']==0,
                'original read-only controller scope')
        require(old_health['networkId']==network_id and old_health['account']==account_id and
                old_account=={'id':account_id,'techSpaceId':tech_id} and
                old_member=={'identity':account_id,'permission':'owner','status':'active'},
                'original public account/network/member identity correspondence')
        expected_files={row['fileId']:row for row in plan['expectedFiles']}
        require(len(expected_files)==4 and
                {row['fileId']:{k:v for k,v in row.items() if k not in ('cached','durable')} for row in history['files']}==expected_files and
                {row['fileId'] for row in history['limitedFileStatuses']}==set(pending_ids) and
                all(row['state']=='limited' and row['objectId']==object_id for row in history['limitedFileStatuses']),
                'exact four historical identities and two queued quota failures')
        require(re.findall(rb'^networkId: ([^\r\n]+)$',controls['nodeconf'],re.MULTILINE)==[network_id.encode()],
                'expected original network from retained public config')
        require(controls['config']==(
            'network:\n  nodeconfPath: '+plan['publicInputs']['nodeconf']['path']+
            '\nindex:\n  embedder: none\np2p:\n  enabled: false\n  localDiscovery: false\n  global:\n    enabled: false\n').encode(),
                'original p2p-disabled production config unchanged')
        producer=object_json(controls['producer'])
        prior_http=object_json(controls['actualHTTP4'])
        require(producer['status']=='PASS_RUNTIME_STATE18_AND_ONE_C13_RUNTIME_NATIVE_PRODUCT' and
                producer['errors']==producer['completionErrors']==[] and
                producer['allOwnedGroupsPositivelyAbsent'] is True and len(producer['processes'])==6 and
                all(normal(row) for row in producer['processes']) and
                producer['finalIntegrity']=={'compiledSource':True,'declaredInputsAndProducts':True,'originalC13Source':True},
                'qualified actual native18 producer remains historical')
        require(producer['sourceRoot']==str(source_root) and producer['sourceFiles']==1638 and producer['sdkSourceFiles']==750 and
                producer['compiledSourceInputSHA256']==plan['publicInputs']['compiledInputs']['sha256'] and
                producer['nativeBinary']==plan['native'] and producer['actualMethods']=={
                    'parents':14,'subcases':4,'runs':18,'passes':18,'skips':0,'oldMethodsRerun':0,'freshSDKMethods':1},
                'exact existing native binary and public source map')
        require(prior_http['status']=='PASS_CURRENT_AUTHORITY_RUNTIME_GET4_ONLY' and
                prior_http['errors']==prior_http['completionErrors']==[] and
                prior_http['allOwnedGroupsPositivelyAbsent'] is True and
                prior_http['runtimeNativeProducer']['binary']==plan['native'] and
                prior_http['runtimeNativeProducer']['receiptSHA256']==plan['publicInputs']['producer']['sha256'],
                'same native product already admitted for actual HTTP4')
        expected_source=validate_source_map(object_json(controls['compiledInputs']))
        result['sourceBefore']=inventory_source()
        desc,binary_before=public_hash(binary,128*MIB,guard)
        require(desc=={k:plan['native'][k] for k in ('bytes','sha256')} and
                stat.S_IMODE(binary_before.st_mode)==plan['native']['mode'],'exact physical native84a bytes and mode')
        result['nativeProduct']=plan['native']
        result['historicalQuota']={'receiptSHA256':plan['publicInputs']['quotaHistory']['sha256'],
            'limits':plan['historicalLimits'],'currentCapacityClaim':False}
        owner_proof=object_json(controls['ownerProof'])
        require(owner_proof['status']=='PASS_FIVE_ACTUAL_OWNED_PROCESS_LIFECYCLE_CONTROLS' and
                owner_proof['helperSHA256']==plan['publicInputs']['ownership']['sha256'] and
                owner_proof['allOwnedGroupsPositivelyAbsent'] is True and len(owner_proof['methods'])==5 and
                all(row['status']=='PASS' for row in owner_proof['methods']), 'original actual owner controls')
        owned=types.ModuleType('quota_owned_commands')
        owned.__file__=plan['publicInputs']['ownership']['path']
        exec(compile(controls['ownership'],owned.__file__,'exec'),owned.__dict__)
        timer_text=controls['timerSource'].decode()
        timer_tree=ast.parse(timer_text)
        nodes=[node for node in timer_tree.body if isinstance(node,ast.FunctionDef) and node.name=='absolute_http_deadline']
        require(len(nodes)==1 and len(nodes[0].decorator_list)==1,'one exact original decorated absolute HTTP timer')
        node=nodes[0]
        timer_raw=''.join(timer_text.splitlines(keepends=True)[node.decorator_list[0].lineno-1:node.end_lineno]).encode()
        require(identity(timer_raw)==plan['timerFunction'],'unchanged timer function bytes')
        timer_proof=object_json(controls['timerProof'])
        require(timer_proof['status']=='PASS_TWO_ACTUAL_HTTP_DEADLINES_AND_OWNED_CLOSURE' and
                timer_proof['errors']==timer_proof['completionErrors']==[] and
                timer_proof['allOwnedGroupsPositivelyAbsent'] is True and
                timer_proof['actualControls']['actualMethods']=={'runs':2,'failures':0,'errors':0,'skips':0},
                'actual historical absolute header/body deadline controls')
        timer_namespace={'contextmanager':contextmanager,'signal':signal,'time':time,'require':require}
        exec(compile(timer_raw,plan['publicInputs']['timerSource']['path'],'exec'),timer_namespace)
        absolute_http_deadline=timer_namespace['absolute_http_deadline']
        account_directory_before=physical_directory(account_dir)
        result['closedAccountProcessAdmission']=no_competing_account_process()
        (OUTPUT/'responses').mkdir(mode=0o700)
        os.chmod(OUTPUT/'responses',0o700)
        fsync_dir(OUTPUT/'responses');fsync_dir(OUTPUT)
        config=Path(plan['publicInputs']['config']['path'])
        for path in (config,Path(plan['publicInputs']['nodeconf']['path'])):
            admitted=public_inputs[str(path)]
            require(identity(public_read(path,admitted['maximum'],guard))==admitted['identity'],
                    'unchanged startup config')
        with socket.socket() as reservation:
            reservation.bind(('127.0.0.1',0))
            port=reservation.getsockname()[1]
        argv=[str(binary),'run','--config',str(config),'--data-dir',str(account_dir),'--addr','127.0.0.1:'+str(port)]
        environment={key:value for key,value in os.environ.items() if not key.startswith('ANY_')}
        environment.update(ANY_DATA_DIR=str(account_dir),GOMAXPROCS='2',GOMEMLIMIT='512MiB')
        phase={'name':'alice-quota','stepsCompleted':[],'stopRequested':False,
               'jobsBefore':{},'jobsAfter':{},'membership':[],'nativeStartedWallNS':time.time_ns()}
        result['phase']=phase
        steps=[('health',None),('account-before',None),('member-before',None),('files-before',None)]
        steps += [('job-before',fid) for fid in pending_ids]
        steps += [('limits',None)]
        steps += [('job-after',fid) for fid in pending_ids]
        steps += [('files-after',None),('member-after',None),('account-after',None),('health-after',None)]
        step_index=0
        phase_began=time.monotonic()
        active_deadline=phase_began+PHASE_SECONDS

        def live_native():
            require(len(result['processes'])==1,'sole recorded current native process')
            row=result['processes'][0]
            require('pid' in row and row.get('exitCode') is None and row.get('processGroupAbsent') is False,
                    'only live unreaped native identity is eligible')
            pid=row['pid']
            require(os.waitid(os.P_PID,pid,os.WEXITED|os.WNOHANG|os.WNOWAIT) is None,
                    'native exited before expected stop')
            require(os.getpgid(pid)==pid and os.getsid(pid)==pid,'owned current native session/group')
            executable=Path('/proc')/str(pid)/'exe'
            info=executable.stat()
            require((info.st_dev,info.st_ino,info.st_size)==
                    (binary_before.st_dev,binary_before.st_ino,binary_before.st_size),
                    'current child executes exact admitted native inode')
            return pid,row

        def request(path,readiness=False):
            require(path in allowed_paths and len(result['requests'])<80,'fixed GET-only bounded route allowlist')
            live_native()
            if path=='/v1/account/limits':
                require(result['storageQuotaGETDispatches']==0,'one quota GET, no automatic resend')
                result['storageQuotaGETDispatches']=1
            row={'ordinal':len(result['requests'])+1,'method':'GET','path':path,
                 'stage':'dispatching','startedWallNS':time.time_ns(),'bodyReadInvocations':0}
            result['requests'].append(row);save();guard()
            connection=None;response=None
            try:
                remaining=min(main_deadline,active_deadline)-time.monotonic()
                require(remaining>0,'HTTP operation has remaining absolute phase budget')
                with absolute_http_deadline(min(2 if readiness else 15,remaining)):
                    connection=http.client.HTTPConnection('127.0.0.1',port,timeout=2 if readiness else 15)
                    connection.request('GET',path,headers={'Connection':'close'})
                    response=connection.getresponse()
                    row['status']=response.status
                    row['headers']={k:str(response.getheader(k) or '')[:1024] for k in ('Content-Type','Content-Length','Content-Range')}
                    row['bodyReadInvocations']+=1
                    raw=response.read(65537)
                    require(len(raw)<=65536,'complete bounded HTTP envelope')
                row['completedWallNS']=time.time_ns()
                preserve_response(row,raw)
                require(row['status']==200,'unexpected quota/identity/status response retained')
                value=object_json(raw)
                row['stage']='complete-response-retained';save()
                return value,row
            except BaseException as error:
                row.setdefault('failure',{'type':type(error).__name__,'message':str(error)})
                row['stage']='failed-once-no-resend' if path=='/v1/account/limits' else 'failed'
                save()
                raise
            finally:
                if response is not None:response.close()
                if connection is not None:connection.close()

        def check_health(value,final=False):
            require(value.get('status')=='ok' and value.get('networkId')==network_id,'same original native network')
            if value.get('bootstrapping') is True and not final:
                return False
            require(value.get('bootstrapping') is False and value.get('account')==account_id,
                    'same opened original native account')
            born=timestamp_ns(value.get('startedAt'))
            require(phase['nativeStartedWallNS']<=born<=time.time_ns(),'health belongs to this startup')
            if 'healthStartedAt' in phase:
                require(value['startedAt']==phase['healthStartedAt'],'same native run start timestamp')
            else:
                phase['healthStartedAt']=value['startedAt']
            return True

        def check_files(value,stage):
            require(isinstance(value.get('files'),list),'original file-list object envelope')
            rows=value['files']
            require(len(rows)==4 and all(isinstance(row,dict) for row in rows),'exact original four metadata rows')
            found={row.get('fileId'):row for row in rows}
            require(len(found)==4 and set(found)==set(expected_files),'same original four native file IDs')
            for fid,wanted in expected_files.items():
                row=found[fid]
                require({k:row.get(k) for k in wanted}==wanted,'same original file CID/name/size/object/variant')
                require(('variant' in row)==('variant' in wanted) and ('variantOf' in row)==('variantOf' in wanted),
                        'exact variant association presence')
                require(type(row.get('inline')) is bool and row['inline'] is False and
                        type(row.get('size')) is int and type(row.get('cached')) is bool and
                        type(row.get('durable')) is bool, 'exact native file field types and actual current cache/custody booleans')
            phase['files'+stage]=rows

        def classify_limits(value,row):
            require(set(value)<= {'storage','sharedSpaces'},'closed account limits parts')
            observation={'receivedAtWallNS':row['completedWallNS'],'nativeStartedWallNS':phase['nativeStartedWallNS'],
                         'rawResponse':row['response'],'rawResponsePath':row['responsePath'],
                         'storageClassification':'UNAVAILABLE_NO_ANSWER','currentCapacityEstablished':False}
            for label,keys,maximum in [('storage',{'limitBytes','usageBytes','fetchedAt'},2**64-1),
                                       ('sharedSpaces',{'limit','fetchedAt'},2**32-1)]:
                if label not in value:
                    observation[label]={'present':False}
                    continue
                part=value[label]
                require(isinstance(part,dict) and set(part)==keys,'exact typed limits part')
                fetched=timestamp_ns(part['fetchedAt'])
                require(fetched>0 and fetched<=row['completedWallNS'],'valid nonfuture fetchedAt')
                for name in keys-{'fetchedAt'}:unsigned(part[name],maximum)
                fresh=fetched>=phase['nativeStartedWallNS']
                observation[label]={'present':True,'raw':part,'fetchedAtNS':fetched,
                                    'freshSinceThisStartup':fresh,
                                    'ageAtResponseNS':row['completedWallNS']-fetched}
                if label=='storage':
                    remaining=max(part['limitBytes']-part['usageBytes'],0)
                    observation['storageClassification']='FRESH_FILE_NODE_ACCOUNT_POOL' if fresh else 'CACHED_OLDER_FILE_NODE_ACCOUNT_POOL'
                    observation['currentCapacityEstablished']=fresh
                    observation['reportedRemainingBytes']=remaining
                    observation['reportedCapacityCoversOriginalLogicalBytes']=fresh and remaining>=8437971
                    observation['pendingOriginalLogicalBytes']=8437971
                    observation['uploadSuccessOrCloudCustodyClaim']=False
            result['quotaObservation']=observation

        def observe():
            nonlocal step_index
            try:
                guard()
                if not result['processes']:
                    return None
                process_row=result['processes'][0]
                if process_row.get('exitCode') is not None or process_row.get('processGroupAbsent'):
                    return None
                if 'pid' not in process_row or phase['stopRequested']:
                    return None
                pid,process_row=live_native()
                result['nativeStarts']=1
                if step_index==len(steps):
                    phase['gracefulStopIntent']={'pid':pid,'signal':int(signal.SIGTERM),'leaderUnreaped':True}
                    save()
                    os.killpg(pid,signal.SIGTERM)
                    phase['stopRequested']=True
                    process_row['expectedServiceShutdown']=True
                    save()
                    return None
                action,argument=steps[step_index]
                if action in ('health','health-after'):
                    try:
                        value,_=request('/v1/health',readiness=action=='health')
                    except (OSError,http.client.HTTPException):
                        require(action=='health' and time.monotonic()-phase_began<60,'bounded initial native readiness')
                        return None
                    if not check_health(value,final=action=='health-after'):
                        require(time.monotonic()-phase_began<60,'bounded original account startup')
                        return None
                elif action.startswith('account-'):
                    value,_=request('/v1/account')
                    require(value.get('id')==account_id and value.get('techSpaceId')==tech_id,
                            'same exact original account and techSpace')
                    phase[action]={'id':value['id'],'techSpaceId':value['techSpaceId']}
                elif action.startswith('member-'):
                    value,_=request(member_route)
                    require(value=={'identity':account_id,'permission':'owner','status':'active'},
                            'current original owner membership')
                    phase['membership'].append({'step':action,**value})
                elif action.startswith('files-'):
                    value,_=request(file_route)
                    check_files(value,'Before' if action=='files-before' else 'After')
                elif action.startswith('job-'):
                    value,_=request(status_routes[argument])
                    require(value.get('objectId')==object_id and value.get('fileId')==argument and
                            isinstance(value.get('state'),str),'same original job identity')
                    phase['jobsBefore' if action=='job-before' else 'jobsAfter'][argument]=value
                elif action=='limits':
                    value,row=request('/v1/account/limits')
                    classify_limits(value,row)
                else:
                    raise AssertionError('unknown fixed quota step')
                phase['stepsCompleted'].append(action if argument is None else action+':'+argument)
                step_index+=1;save()
                return None
            except BaseException as error:
                phase.setdefault('error',{'type':type(error).__name__,'message':str(error)})
                return type(error).__name__+': '+str(error)

        result['nativeStartAttempts']=1
        save()
        try:
            _,process_row=owned.run(OUTPUT/'alice-quota',argv,OUTPUT,environment,PHASE_SECONDS,
                observe,save_command,lambda p:identity(public_read(p,LOG_CAP,guard))['sha256'],result['processes'])
        finally:
            active_deadline=None
        require(step_index==len(steps) and phase['stopRequested'] and len(result['processes'])==1 and
                normal(process_row),'one fully observed native phase and clean ownership closure')
        require(result['nativeStarts']==1 and result['nativeStartAttempts']==1 and
                result['storageQuotaGETDispatches']==1 and
                sum(row['path']=='/v1/account/limits' for row in result['requests'])==1 and
                set(phase['jobsBefore'])==set(phase['jobsAfter'])==set(pending_ids),
                'exactly one quota answer and both original job observations')
        result['status']='PASS_RETAINED_ACCOUNT_QUOTA_OBSERVATION_ONLY'
    except BaseException as error:
        result['status']='FAIL_RETAINED_ACCOUNT_QUOTA_OBSERVATION_PRESERVED'
        result['errors'].append({'type':type(error).__name__,'message':str(error)})
    finally:
        for number in STOP_SIGNALS:
            signal.signal(number,signal.SIG_IGN)
        active_deadline=None
        final_deadline=min(time.monotonic()+FINAL_SECONDS,started+MAIN_SECONDS+FINAL_SECONDS)
        result['nativeStarts']=sum('pid' in row for row in result['processes'])
        result['allOwnedGroupsPositivelyAbsent']=all(row.get('processGroupAbsent') is True for row in result['processes'])
        audits=[]
        def audit_inputs():
            for name,row in public_inputs.items():
                guard()
                require(identity(public_read(Path(name),row['maximum'],guard))==row['identity'],'public input unchanged')
            return True
        audits.append(('publicInputsUnchanged',True,audit_inputs))
        audits.append(('completeNativeSourceUnchanged',expected_source is not None,lambda:bool(inventory_source())))
        def audit_binary():
            desc,info=public_hash(binary,128*MIB,guard)
            invariant=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,
                s.st_size,s.st_blocks,s.st_mtime_ns,s.st_ctime_ns)
            require(desc=={k:plan['native'][k] for k in ('bytes','sha256')} and
                    invariant(info)==invariant(binary_before),'same physical native bytes/inode/mode and non-access metadata')
            result['nativeExecutableAccessTime']={'beforeNS':binary_before.st_atime_ns,
                'afterNS':info.st_atime_ns,'ordinaryKernelExecAccessMayAdvance':True}
            return True
        audits.append(('nativeProductUnchanged',binary_before is not None,audit_binary))
        def audit_account_dir():
            info=physical_directory(account_dir)
            require((info.st_dev,info.st_ino,info.st_mode,info.st_uid,info.st_gid)==
                    (account_directory_before.st_dev,account_directory_before.st_ino,
                     account_directory_before.st_mode,account_directory_before.st_uid,account_directory_before.st_gid),
                    'same original account directory identity; ordinary native writes remain permitted')
            return True
        audits.append(('originalAccountDirectoryIdentityUnchanged',account_directory_before is not None,audit_account_dir))
        for label,available,action in audits:
            if not available:
                result[label]='NOT_ADMITTED'
                continue
            try:
                guard();require(action(),label);result[label]=True
            except BaseException as error:
                result['status']='FAIL_RETAINED_ACCOUNT_QUOTA_OBSERVATION_PRESERVED'
                result['completionErrors'].append({'scope':label,'type':type(error).__name__,'message':str(error)})
        try:
            for row in result['requests']:
                if 'responsePath' in row:
                    guard()
                    require(identity(public_read(Path(row['responsePath']),65536,guard))==row['response'],
                            'raw API response unchanged')
            result['responsesUnchanged']=True
            if result['status'].startswith('PASS_'):
                require(len(result['processes'])==1 and result['allOwnedGroupsPositivelyAbsent'] and
                        all(normal(row) for row in result['processes']) and
                        result['errors']==result['completionErrors']==[],
                        'final one-process normal closure and all integrity gates')
            result['freeAfter']=guard(force=True)
        except BaseException as error:
            result['status']='FAIL_RETAINED_ACCOUNT_QUOTA_OBSERVATION_PRESERVED'
            result['completionErrors'].append({'scope':'final-responses-resources-closure','type':type(error).__name__,'message':str(error)})
        if owned_output:
            try:
                save()
            except BaseException as error:
                result['status']='FAIL_RETAINED_ACCOUNT_QUOTA_OBSERVATION_PRESERVED'
                result['completionErrors'].append({'scope':'terminal-receipt','type':type(error).__name__,'message':str(error)})
                print(json.dumps(result,sort_keys=True),flush=True)
                raise
        else:
            print(json.dumps(result,sort_keys=True),flush=True)
    if owned_output:
        raw=public_read(OUTPUT/'result.json',4*MIB)
        print(json.dumps({'status':result['status'],'result':str(OUTPUT/'result.json'),**identity(raw),
            'nativeStarts':result['nativeStarts'],'storageQuotaGETDispatches':result['storageQuotaGETDispatches'],
            'allOwnedGroupsPositivelyAbsent':result['allOwnedGroupsPositivelyAbsent'],
            'errors':result['errors'],'completionErrors':result['completionErrors']},sort_keys=True),flush=True)
    return 0 if result['status'].startswith('PASS_') else 1


if __name__=='__main__':
    raise SystemExit(main())
