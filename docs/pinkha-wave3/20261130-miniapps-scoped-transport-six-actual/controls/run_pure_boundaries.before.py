#!/usr/bin/env python3
"""One local, same-process invocation of twelve newly authored hosted boundaries."""
import ast
import contextlib
import errno
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import resource
import shutil
import signal
import stat
import sys
import time
import traceback
import unittest

sys.dont_write_bytecode = True
ROOT = Path('/workspace/scratch/ae335eba85e3/miniapps_otzaria/hosted-mini8/offline12-actual1')
FROZEN = ROOT.parent / 'prepared1/after/Tools/PinkhaHostedMiniApps'
PLAN = ROOT.parent / 'prepared1/validation-plan.ready-false.json'
PLAN_PIN = {'bytes': 3161, 'sha256': '28845a9986ae4968e10ca9cd07873b5e36af3e289a3a66f43bd2db5648e4f000', 'gitBlob': '57caff4c1872be191aed007b07a65f3d81619b09'}
PINS = {'hosted_context.py': {'bytes': 14237, 'sha256': '84604dc2eca27b960e5d0100191a878315131c876e3d998d8010f4fe0abf763b', 'gitBlob': '75495d1593c12d1713978ff3aa3e0b5a681d6625'}, 'hosted_inputs.py': {'bytes': 36629, 'sha256': 'e23295d860f2697eb82f2b414bc05630050d87e01a6c067289d40f122682879a', 'gitBlob': '29e79746d7655b1bff743ddc91f4ae59f48e8b64'}, 'hosted_runtime.py': {'bytes': 16416, 'sha256': 'e0e84846b47836548f3a6d1dbd5899876a5361c14259618e2a4337b6f17d9af2', 'gitBlob': '4c100193423ff7de24c08c4aa75db15a44b1ba89'}, 'tests/test_hosted_miniapps_boundaries.py': {'bytes': 13021, 'sha256': 'fad3e41ad1d85d6ae030f0fcde877fade2b5ae33915210d5c7fe3dd59d0644cd', 'gitBlob': 'a753ca87417ab522b3bfb0748cb805051c66edb2'}}
METHODS = ['test_complete_journey_keeps_original_timeouts_and_accounts_for_owner_closure', 'test_unbound_inventory_cannot_activate_or_assume_small_product', 'test_capacity_counts_whole_originals_and_both_product_clones', 'test_original_child_owner_changes_only_bound_developer_and_owned_tmp', 'test_transport_credential_is_refused_before_child_owner_use', 'test_full_timeout_refuses_instead_of_silently_shortening_command', 'test_unresolved_original_group_blocks_every_later_child_without_reprobe', 'test_companion_cannot_fall_back_to_anytype_workflow_token', 'test_whole_companion_zip_reaches_only_exact_original_extractor_after_preflight', 'test_companion_content_mode_case_alias_and_link_parent_drift_stop_before_extraction', 'test_protected_or_preexisting_uuid_never_becomes_cleanup_owned', 'test_later_companion_aggregate_failure_is_retained_without_app_success_relabel']
POLICY = {'wallSeconds':60, 'cpuSeconds':15, 'addressSpaceBytes':256*1024**2,
          'fileBytes':16*1024**2, 'ownedBytes':16*1024**2, 'maximumOwnedEntries':512,
          'freshFreeBytes':1024**3+128*1024**2+16*1024**2,
          'liveFreeBytes':1024**3+128*1024**2,
          'expectedMethods':12, 'candidateChildren':0, 'networkOperations':0}
META = ('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')
START = time.monotonic()
START_UNIX = time.time()
AUDIT = {'denied':[], 'writeChecks':0, 'processAttempts':0, 'networkAttempts':0}
EVENTS = []
CHILD_OBSERVATIONS = []


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def identity(data):
    return {'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),
            'gitBlob':hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()}


def metadata(path):
    value = path.lstat()
    return {key:getattr(value,key) for key in META}


def original(path, expected=None):
    before = metadata(path)
    require(stat.S_ISREG(before['st_mode']) and before['st_nlink']==1, 'Whole regular original required')
    fd = os.open(path, os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        require({key:getattr(os.fstat(fd),key) for key in META}==before, 'Opened original identity changed')
        pieces=[]
        while True:
            data=os.read(fd,65536)
            if not data:break
            pieces.append(data)
            require(sum(map(len,pieces)) <= POLICY['fileBytes'], 'Finite original read bound')
        require({key:getattr(os.fstat(fd),key) for key in META}==before, 'Read original changed')
    finally:
        os.close(fd)
    require(metadata(path)==before, 'Original path changed')
    raw=b''.join(pieces)
    current=identity(raw)
    if expected is not None:require(current==expected, 'Exact frozen source identity differs: '+str(path))
    return {'path':str(path),**current,'metadata':before},raw


def write(path, value):
    data=value if isinstance(value,bytes) else (json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
    require(len(data)<=POLICY['fileBytes'],'Finite evidence write')
    with path.open('xb') as stream:
        stream.write(data);stream.flush();os.fsync(stream.fileno())
    return {'path':str(path),**identity(data)}


def owned_snapshot():
    entries=[];allocated=0
    for directory,dirs,files in os.walk(ROOT,followlinks=False):
        for name in dirs+files:
            path=Path(directory)/name;s=path.lstat()
            require((stat.S_ISDIR(s.st_mode) or stat.S_ISREG(s.st_mode)) and s.st_uid==os.getuid(),
                    'Owned fixture object changed type/owner')
            require(not path.is_symlink(),'Owned fixture symlink refused')
            allocated+=s.st_blocks*512
            entries.append(str(path.relative_to(ROOT)))
            require(len(entries)<=POLICY['maximumOwnedEntries'] and allocated<=POLICY['ownedBytes'],
                    'Owned fixture allocation bound')
    return {'allocatedBytes':allocated,'entries':len(entries)}


def budget(*_):
    require(time.monotonic()-START<POLICY['wallSeconds'],'Pure-test wall deadline')
    require(shutil.disk_usage(ROOT).free>=POLICY['liveFreeBytes'],'Pure-test live free floor')
    return owned_snapshot()


def resolve_audit_path(path, dir_fd=None):
    if isinstance(path,int):
        return Path(os.readlink('/proc/self/fd/'+str(path))).resolve()
    path=Path(os.fsdecode(path))
    if not path.is_absolute():
        base=Path(os.readlink('/proc/self/fd/'+str(dir_fd))) if dir_fd is not None and dir_fd>=0 else Path.cwd()
        path=base/path
    return path.resolve()


def audit_write(path, dir_fd=None):
    resolved=resolve_audit_path(path,dir_fd)
    AUDIT['writeChecks']+=1
    if not resolved.is_relative_to(ROOT):
        AUDIT['denied'].append({'kind':'outside-owned-write','path':str(resolved)})
        raise PermissionError('Pure fixture write escaped its owned root')


def audit(event,args):
    if event.startswith('socket.'):
        AUDIT['networkAttempts']+=1
        AUDIT['denied'].append({'kind':'network','event':event})
        raise PermissionError('No network operation in pure fixture owner')
    if event in ('subprocess.Popen','os.system','os.fork','os.forkpty','os.exec','os.posix_spawn','os.spawn'):
        AUDIT['processAttempts']+=1
        AUDIT['denied'].append({'kind':'process','event':event})
        raise PermissionError('No child process in pure fixture owner')
    if event=='open':
        path,mode,flags=args
        if (isinstance(mode,str) and any(c in mode for c in 'wax+')) or flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND):
            audit_write(path)
    elif event in ('os.remove','os.rmdir','os.mkdir'):
        audit_write(args[0],args[2] if event=='os.mkdir' else args[1])
    elif event in ('os.rename','os.replace'):
        audit_write(args[0],args[2]);audit_write(args[1],args[3])
    elif event in ('os.link','os.symlink'):
        AUDIT['denied'].append({'kind':'link','event':event})
        raise PermissionError('Pure fixture links are not required')
    elif event=='os.chdir':
        audit_write(args[0])


class Result(unittest.TextTestResult):
    def startTest(self,test):
        budget();EVENTS.append({'event':'started','id':test.id(),'at':time.time()})
        super().startTest(test)
    def addSuccess(self,test):
        EVENTS.append({'event':'passed','id':test.id(),'at':time.time()})
        super().addSuccess(test)
    def addFailure(self,test,err):
        EVENTS.append({'event':'failed','id':test.id(),'at':time.time()})
        super().addFailure(test,err)
    def addError(self,test,err):
        EVENTS.append({'event':'error','id':test.id(),'at':time.time()})
        super().addError(test,err)
    def stopTest(self,test):
        super().stopTest(test);budget()


def children():
    row={'pid':os.getpid(),'at':time.time(),'interface':'waitid(P_ALL,0,WEXITED|WSTOPPED|WCONTINUED|WNOHANG|WNOWAIT)',
         'reapingRequested':False}
    try:
        value=os.waitid(os.P_ALL,0,os.WEXITED|os.WSTOPPED|os.WCONTINUED|os.WNOHANG|os.WNOWAIT)
    except ChildProcessError as exc:
        require(exc.errno==errno.ECHILD,'Child observation error is unresolved')
        row.update(status='NO_CHILDREN_ECHILD',errno=exc.errno)
        CHILD_OBSERVATIONS.append(row)
        return []
    row.update(status='CHILD_STATE_PRESENT_OR_UNRESOLVED',value=None if value is None else tuple(value))
    CHILD_OBSERVATIONS.append(row)
    raise RuntimeError('No positive current-child absence observation')


def main():
    receipt={'schema':'pinkha-hosted-miniapps-offline-twelve-actual-v1','status':'FAIL',
             'startedAt':START_UNIX,'pid':os.getpid(),'ppid':os.getppid(),'policy':POLICY,
             'python':sys.version,'pythonExecutable':sys.executable,'selectedMethods':METHODS,
             'productAcceptance':False,'swiftTests':0,'simulatorTests':0,'remoteCalls':0,
             'fixtureScope':'Twelve new pure hosted-boundary fixtures only; no Darwin, original journeys, network, product or native acceptance.'}
    code=1;root_created=False;before=None;staged_before=None
    try:
        require(sys.platform=='linux','Explicit local Linux owner')
        require(sys.version_info[:3]==(3,12,14),'Observed local Python3.12.14')
        require(ROOT.parent.resolve()==ROOT.parent and not ROOT.exists(),'Fresh exact source-test root')
        receipt['controllerOriginal']=original(Path(__file__).resolve())[0]
        receipt['validationPlan'],plan_raw=original(PLAN,PLAN_PIN)
        selected_plan=json.loads(plan_raw)
        require(selected_plan['newMethods']==METHODS and selected_plan['newMethodCount']==12,
                'Exact sealed twelve-method validation plan')
        receipt['freeBefore']=shutil.disk_usage(ROOT.parent).free
        require(receipt['freeBefore']>=POLICY['freshFreeBytes'],'Fresh pure-test admission')
        receipt['childrenBefore']=children();require(receipt['childrenBefore']==[],'No inherited owned children')
        resource.setrlimit(resource.RLIMIT_AS,(POLICY['addressSpaceBytes'],POLICY['addressSpaceBytes']))
        resource.setrlimit(resource.RLIMIT_CPU,(POLICY['cpuSeconds'],POLICY['cpuSeconds']+1))
        resource.setrlimit(resource.RLIMIT_FSIZE,(POLICY['fileBytes'],POLICY['fileBytes']))
        resource.setrlimit(resource.RLIMIT_CORE,(0,0))
        os.umask(0o077);ROOT.mkdir(mode=0o700);root_created=True
        for name in ('source','source/tests','tmp'): (ROOT/name).mkdir(mode=0o700)
        before={};staged_before={}
        for name,pin in PINS.items():
            row,raw=original(FROZEN/name,pin);before[name]=row
            write(ROOT/'source'/name,raw)
            staged_before[name]=original(ROOT/'source'/name,pin)[0]
        write(ROOT/'source-before.json',{'frozen':before,'staged':staged_before})
        write(ROOT/'controller.original.py',Path(__file__).read_bytes())
        write(ROOT/'policy.json',POLICY)
        sys.path.insert(0,str(ROOT/'source'))
        os.environ['PINKHA_HOSTED_MINIAPPS_TEST_ROOT']=str(ROOT/'tmp')
        os.environ['TMPDIR']=str(ROOT/'tmp')
        os.chdir(ROOT)
        signal.signal(signal.SIGALRM,budget)
        signal.setitimer(signal.ITIMER_REAL,1,1)
        sys.addaudithook(audit)
        test_path=ROOT/'source/tests/test_hosted_miniapps_boundaries.py'
        tree=ast.parse(test_path.read_bytes(),filename=str(test_path))
        classes=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='HostedBoundaryTests']
        require(len(classes)==1,'Exact original boundary class')
        declared=[n.name for n in classes[0].body if isinstance(n,ast.FunctionDef) and n.name.startswith('test')]
        require(declared==METHODS,'Exact twelve-method source membership')
        spec=importlib.util.spec_from_file_location('test_hosted_miniapps_boundaries',test_path)
        module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
        suite=unittest.TestSuite(module.HostedBoundaryTests(name) for name in METHODS)
        with (ROOT/'original.log').open('x',encoding='utf-8') as log:
            with contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
                actual=unittest.TextTestRunner(stream=log,verbosity=2,resultclass=Result).run(suite)
            log.flush();os.fsync(log.fileno())
        result={'testsRun':actual.testsRun,'failures':[(t.id(),detail) for t,detail in actual.failures],
                'errors':[(t.id(),detail) for t,detail in actual.errors],
                'skipped':[(t.id(),reason) for t,reason in actual.skipped],
                'expectedFailures':len(actual.expectedFailures),'unexpectedSuccesses':len(actual.unexpectedSuccesses),
                'successful':actual.wasSuccessful(),'events':EVENTS}
        receipt['result']=write(ROOT/'result.json',result)
        expected_ids=['test_hosted_miniapps_boundaries.HostedBoundaryTests.'+n for n in METHODS]
        require(actual.testsRun==12 and actual.wasSuccessful() and not actual.skipped
                and not actual.expectedFailures and not actual.unexpectedSuccesses,'All twelve actual new boundaries must pass')
        require([e['id'] for e in EVENTS if e['event']=='started']==expected_ids
                and [e['id'] for e in EVENTS if e['event']=='passed']==expected_ids,'Exact twelve complete terminal events')
        require(AUDIT['processAttempts']==AUDIT['networkAttempts']==0 and not AUDIT['denied'],
                'Pure fixture attempted a prohibited operation')
        receipt['status']='PASS_TWELVE_NEW_PURE_HOSTED_BOUNDARIES_ONLY';code=0
    except BaseException as exc:
        receipt['failure']={'type':type(exc).__name__,'message':str(exc),'traceback':traceback.format_exc()}
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)
        if root_created:
            try:
                after={name:original(FROZEN/name,pin)[0] for name,pin in PINS.items()}
                staged_after={name:original(ROOT/'source'/name,pin)[0] for name,pin in PINS.items()}
                write(ROOT/'source-after.json',{'frozen':after,'staged':staged_after})
                require(after==before and staged_after==staged_before,'Frozen or staged source bytes/metadata changed')
                require(original(PLAN,PLAN_PIN)[0]==receipt['validationPlan'],'Sealed validation plan changed')
                receipt['sourceUnchanged']=True
                receipt['childrenAfter']=children();require(receipt['childrenAfter']==[],'No candidate child process remains')
                receipt['owned']=budget()
                scaffold=ROOT/'tmp/tmp'
                if scaffold.exists():
                    require(scaffold.is_dir() and not scaffold.is_symlink() and scaffold.stat().st_uid==os.getuid()
                            and list(scaffold.iterdir())==[], 'Only the exact empty setUpClass scaffold may close')
                    scaffold.rmdir()
                    receipt['closedEmptySetupScaffold']=str(scaffold)
                receipt['fixtureDirectoriesRemaining']=[str(p) for p in (ROOT/'tmp').iterdir()]
                require(receipt['fixtureDirectoriesRemaining']==[],'Original tearDown did not close fixture trees')
            except BaseException as exc:
                receipt['closureFailure']={'type':type(exc).__name__,'message':str(exc),'traceback':traceback.format_exc()}
                receipt['status']='FAIL_SOURCE_OR_PURE_OWNER_CLOSURE';code=1
            receipt['audit']=AUDIT
            receipt['childObservations']=CHILD_OBSERVATIONS
            receipt['durationSeconds']=time.monotonic()-START
            receipt['freeAfter']=shutil.disk_usage(ROOT).free
            receipt['rusage']=dict(zip(('userCPUSeconds','systemCPUSeconds','maximumRSSKiB'),
                                       (resource.getrusage(resource.RUSAGE_SELF).ru_utime,
                                        resource.getrusage(resource.RUSAGE_SELF).ru_stime,
                                        resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)))
            receipt['exitCode']=code
            receipt['finishedAt']=time.time()
            write(ROOT/'process-exit.json',{'pid':os.getpid(),'exitCode':code,'finishedAt':receipt['finishedAt'],
                                          'children':receipt.get('childrenAfter'),'actualMethods':sum(e['event']=='started' for e in EVENTS)})
            write(ROOT/'receipt.json',receipt)
            print(json.dumps({'status':receipt['status'],'exitCode':code,'receipt':original(ROOT/'receipt.json')[0],
                              'durationSeconds':receipt['durationSeconds'],'actualMethods':sum(e['event']=='started' for e in EVENTS)}),flush=True)
        else:
            print(json.dumps(receipt,ensure_ascii=False),flush=True)
    return code


if __name__=='__main__':
    raise SystemExit(main())
