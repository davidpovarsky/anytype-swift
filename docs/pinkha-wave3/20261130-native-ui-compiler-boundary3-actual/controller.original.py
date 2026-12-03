#!/usr/bin/env python3
"""One local, same-process invocation of three new Native UI archive/allocation boundaries."""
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
ROOT = Path("/workspace/scratch/ae335eba85e3/apple_release/native-ui-compiler-boundary3-actual1")
FROZEN = {'native_ui_context.py': '/workspace/scratch/ae335eba85e3/apple_release/hosted-native-ui-compiler-prepared1/after/Tools/PinkhaHostedNativeUI/native_ui_context.py', 'run.py': '/workspace/scratch/ae335eba85e3/apple_release/hosted-native-ui-compiler-prepared1/after/Tools/PinkhaHostedNativeUI/run.py', 'native_ui_build.py': '/workspace/scratch/ae335eba85e3/apple_release/hosted-native-ui-compiler-prepared1/after/Tools/PinkhaHostedNativeUI/native_ui_build.py', 'Tests/test_native_ui_transport.py': '/workspace/scratch/ae335eba85e3/apple_release/hosted-native-ui-compiler-prepared1/after/Tools/PinkhaHostedNativeUI/Tests/test_native_ui_transport.py', 'native_ui_build_contract.json': '/workspace/scratch/ae335eba85e3/apple_release/hosted-native-ui-compiler-prepared1/after/Tools/PinkhaHostedNativeUI/native_ui_build_contract.json', 'basis/owned73bb.original.py': '/workspace/scratch/ae335eba85e3/apple_release/hosted-native-ui-compiler-prepared1/basis/current/Tools/CurrentAppleValidation/combined_heart_semantics/build14/combined_heart_semantics_owned_outcomes.py'}
PLAN = Path('/workspace/scratch/ae335eba85e3/apple_release/hosted-native-ui-compiler-prepared1/after/Tools/PinkhaHostedNativeUI/validation-plan.json')
PLAN_PIN = {'bytes': 4190, 'sha256': '7740651c57e7f2f061c7bced309867bdb5ef544c4463edf688c2c3ff389cb78c', 'gitBlob': '857e531175ffa1678d2c998e8a31d157eff42221'}
PINS = {'native_ui_context.py': {'bytes': 19590, 'sha256': '4db87354b010e7e729016b86d9860aec29eb24323a00be516e797a270be2ba80', 'gitBlob': 'e1793de2b10adc0121cbe6419b188dbaa0ecd67d'}, 'run.py': {'bytes': 14259, 'sha256': 'ed2977c7e037c85ba9dfcd41b9c3e004138fe54b686d4cc0f5d5d681f51116f4', 'gitBlob': '88376319251c150bf9587317aa5d476f79e8ebe3'}, 'native_ui_build.py': {'bytes': 38917, 'sha256': '2e3747f8676989d4c418ac9245646369fdd21e5210ace5ea2103f3fcd783ec27', 'gitBlob': 'cc24684017dd8c039cc704cbb4a15ad883731a62'}, 'Tests/test_native_ui_transport.py': {'bytes': 5640, 'sha256': '5d7c56c13bcd04a3e4e3a71a70b2fd0b9e9b555b05b465fd8668a17956079074', 'gitBlob': '9846ef507dcd2e68264132052de5eb54c31e51f0'}, 'native_ui_build_contract.json': {'bytes': 38722, 'sha256': '008d64d8b9ca9fd364294cf8ecd41f9dfda22ebfaeec3e70173d9d1b0973c10b', 'gitBlob': 'd4fd6471e74493bac950b73da49ac6d8628400c2'}, 'basis/owned73bb.original.py': {'bytes': 63344, 'sha256': '73bb6a4f6dde58faa723c38fddd322b6a6ff356fbbee44ecdeb949a77d358e1a', 'gitBlob': '84d83377bf23fa25e7b4cd598bcf3a6fd9159187'}}
METHODS = ['test_one_family_archive_preserves_real_inventory_and_retained_headers', 'test_new_archive_refuses_a_link_outside_its_exact_product_family', 'test_new_allocation_envelope_keeps_complete_inputs_and_original_compiler_cap']
POLICY = {'wallSeconds':60, 'cpuSeconds':20, 'addressSpaceBytes':512*1024**2,
          'fileBytes':8*1024**2, 'ownedBytes':8*1024**2, 'maximumOwnedEntries':512,
          'freshFreeBytes':1024**3+128*1024**2+16*1024**2,
          'liveFreeBytes':1024**3+128*1024**2, 'openFiles':64,
          'expectedMethods':3, 'candidateChildren':0, 'networkOperations':0}
META = ('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')
START = time.monotonic()
START_UNIX = time.time()
AUDIT = {'denied':[], 'writeChecks':0, 'processAttempts':0, 'networkAttempts':0, 'allowedFixtureLinks':[]}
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
            require((stat.S_ISDIR(s.st_mode) or stat.S_ISREG(s.st_mode) or stat.S_ISLNK(s.st_mode)) and s.st_uid==os.getuid(),
                    'Owned fixture object changed type/owner')
            if stat.S_ISLNK(s.st_mode):
                fixture_link_guard(path, os.readlink(path))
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


def fixture_link_guard(path, target, dir_fd=None):
    # The two exact test-owned targets exercise real archive link admission.
    raw=Path(os.fsdecode(path))
    if not raw.is_absolute():
        base=Path(os.readlink('/proc/self/fd/'+str(dir_fd))) if dir_fd is not None and dir_fd>=0 else Path.cwd()
        raw=base/raw
    parent=raw.parent.resolve(strict=True)
    fixture=parent.parent.parent
    require(raw.name=='current' and parent.name=='Runner.app' and parent.parent.name=='products',
            'Only the exact original fixture link path is allowed')
    require(fixture.parent==(ROOT/'tmp/native-ui-fixtures').resolve(strict=True)
            and fixture.is_dir() and fixture.stat().st_uid==os.getuid(),
            'Fixture link must belong to one current test temporary tree')
    require(os.fsdecode(target) in ('Runner','../../outside'), 'Only the two original test link targets are allowed')
    require((parent/os.fsdecode(target)).resolve(strict=True).is_relative_to(fixture),
            'Fixture link target must remain inside its test-owned temporary tree')
    return parent/raw.name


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
    elif event=='os.symlink':
        destination=fixture_link_guard(args[1],args[0],args[2])
        audit_write(destination,args[2])
        AUDIT['allowedFixtureLinks'].append({'path':str(destination),'target':os.fsdecode(args[0])})
    elif event=='os.link':
        AUDIT['denied'].append({'kind':'link','event':event})
        raise PermissionError('Hard links are not required by the original tests')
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
    receipt={'schema':'pinkha-native-ui-compiler-offline-three-actual-v1','status':'FAIL',
             'startedAt':START_UNIX,'pid':os.getpid(),'ppid':os.getppid(),'policy':POLICY,
             'python':sys.version,'pythonExecutable':sys.executable,'selectedMethods':METHODS,
             'productAcceptance':False,'swiftTests':0,'simulatorTests':0,'remoteCalls':0,
             'fixtureScope':'Three new pure Native UI one-family archive/header, escaping-link refusal and allocation-envelope boundaries only. Original frozen tests and 73bb inventory; no real products, downloads, compiler, simulator or prior editor/transport test execution.'}
    code=1;root_created=False;before=None;staged_before=None
    try:
        require(sys.platform=='linux','Explicit local Linux owner')
        require(sys.version_info[:3]==(3,12,14),'Observed local Python3.12.14')
        require(ROOT.parent.resolve()==ROOT.parent and not ROOT.exists(),'Fresh exact source-test root')
        receipt['controllerOriginal']=original(Path(__file__).resolve())[0]
        receipt['validationPlan'],plan_raw=original(PLAN,PLAN_PIN)
        selected_plan=json.loads(plan_raw)
        require(selected_plan['methods']==['NativeUITransportTests.'+name for name in METHODS]
                and selected_plan['tests']==len(METHODS)==3, 'Exact sealed three-method validation plan')
        receipt['freeBefore']=shutil.disk_usage(ROOT.parent).free
        require(receipt['freeBefore']>=POLICY['freshFreeBytes'],'Fresh pure-test admission')
        receipt['childrenBefore']=children();require(receipt['childrenBefore']==[],'No inherited owned children')
        resource.setrlimit(resource.RLIMIT_AS,(POLICY['addressSpaceBytes'],POLICY['addressSpaceBytes']))
        resource.setrlimit(resource.RLIMIT_CPU,(POLICY['cpuSeconds'],POLICY['cpuSeconds']+1))
        resource.setrlimit(resource.RLIMIT_FSIZE,(POLICY['fileBytes'],POLICY['fileBytes']))
        resource.setrlimit(resource.RLIMIT_CORE,(0,0))
        resource.setrlimit(resource.RLIMIT_NOFILE,(POLICY['openFiles'],POLICY['openFiles']))
        os.umask(0o077);ROOT.mkdir(mode=0o700);root_created=True
        for name in ('source','source/Tests','source/basis','tmp'): (ROOT/name).mkdir(mode=0o700)
        before={};staged_before={}
        for name,pin in PINS.items():
            row,raw=original(Path(FROZEN[name]),pin);before[name]=row
            write(ROOT/'source'/name,raw)
            staged_before[name]=original(ROOT/'source'/name,pin)[0]
        write(ROOT/'source-before.json',{'frozen':before,'staged':staged_before})
        write(ROOT/'controller.original.py',Path(__file__).read_bytes())
        write(ROOT/'policy.json',POLICY)
        sys.path.insert(0,str(ROOT/'source'))
        os.environ['PINKHA_NATIVE_UI_TEST_ROOT']=str(ROOT/'tmp/native-ui-fixtures')
        os.environ['PINKHA_NATIVE_UI_ORIGINAL_OWNER']=str(ROOT/'source/basis/owned73bb.original.py')
        os.environ['TMPDIR']=str(ROOT/'tmp')
        os.chdir(ROOT)
        signal.signal(signal.SIGALRM,budget)
        signal.setitimer(signal.ITIMER_REAL,1,1)
        sys.addaudithook(audit)
        test_path=ROOT/'source/Tests/test_native_ui_transport.py'
        tree=ast.parse(test_path.read_bytes(),filename=str(test_path))
        classes=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='NativeUITransportTests']
        require(len(classes)==1,'Exact original boundary class')
        declared=[n.name for n in classes[0].body if isinstance(n,ast.FunctionDef) and n.name.startswith('test')]
        require(declared==METHODS,'Exact three-method source membership')
        spec=importlib.util.spec_from_file_location('test_native_ui_transport',test_path)
        module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
        suite=unittest.TestSuite(module.NativeUITransportTests(name) for name in METHODS)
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
        expected_ids=['test_native_ui_transport.NativeUITransportTests.'+n for n in METHODS]
        require(actual.testsRun==3 and actual.wasSuccessful() and not actual.skipped
                and not actual.expectedFailures and not actual.unexpectedSuccesses,'All three actual new boundaries must pass')
        require([e['id'] for e in EVENTS if e['event']=='started']==expected_ids
                and [e['id'] for e in EVENTS if e['event']=='passed']==expected_ids,'Exact three complete terminal events')
        require(AUDIT['processAttempts']==AUDIT['networkAttempts']==0 and not AUDIT['denied'],
                'Pure fixture attempted a prohibited operation')
        receipt['status']='PASS_THREE_NEW_NATIVE_UI_COMPILER_SOURCE_BOUNDARIES_ONLY';code=0
    except BaseException as exc:
        receipt['failure']={'type':type(exc).__name__,'message':str(exc),'traceback':traceback.format_exc()}
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)
        if root_created:
            try:
                after={name:original(Path(FROZEN[name]),pin)[0] for name,pin in PINS.items()}
                staged_after={name:original(ROOT/'source'/name,pin)[0] for name,pin in PINS.items()}
                write(ROOT/'source-after.json',{'frozen':after,'staged':staged_after})
                require(after==before and staged_after==staged_before,'Frozen or staged source bytes/metadata changed')
                require(original(PLAN,PLAN_PIN)[0]==receipt['validationPlan'],'Sealed validation plan changed')
                receipt['sourceUnchanged']=True
                receipt['childrenAfter']=children();require(receipt['childrenAfter']==[],'No candidate child process remains')
                receipt['owned']=budget()
                scaffold=ROOT/'tmp/native-ui-fixtures'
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
