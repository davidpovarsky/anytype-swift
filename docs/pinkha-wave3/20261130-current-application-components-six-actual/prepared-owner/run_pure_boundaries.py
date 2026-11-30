#!/usr/bin/env python3
"""One local, same-process invocation of six newly authored Application component boundaries."""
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
ROOT = Path('/workspace/scratch/ae335eba85e3/miniapps_otzaria/shared-application-components-offline6-actual1')
FROZEN = {'candidate/context.py': '/workspace/scratch/ae335eba85e3/miniapps_otzaria/shared-application-adapter-prepared1/after/Tools/PinkhaDualEngineRuntime/hosted_application_components/context.py', 'candidate/current_native_ui_materialize.py': '/workspace/scratch/ae335eba85e3/miniapps_otzaria/shared-application-adapter-prepared1/after/Tools/PinkhaDualEngineRuntime/hosted_application_components/current_native_ui_materialize.py', 'candidate/source_lineage.py': '/workspace/scratch/ae335eba85e3/miniapps_otzaria/shared-application-adapter-prepared1/after/Tools/PinkhaDualEngineRuntime/hosted_application_components/source_lineage.py', 'candidate/test-source-lineage.json': '/workspace/scratch/ae335eba85e3/miniapps_otzaria/shared-application-adapter-prepared1/after/Tools/PinkhaDualEngineRuntime/hosted_application_components/test-source-lineage.json', 'current-tests/AnyTypeTests/Pinkha/TorahAssociationNativeRepositoryTests.swift': '/workspace/scratch/ae335eba85e3/miniapps_otzaria/shared-application-adapter-prepared1/current-tests/AnyTypeTests/Pinkha/TorahAssociationNativeRepositoryTests.swift', 'current-tests/Modules/PinkhaAnyUI/Tests/PinkhaAnyUITests/AnyLibrarySearchPublicationTests.swift': '/workspace/scratch/ae335eba85e3/miniapps_otzaria/shared-application-adapter-prepared1/current-tests/Modules/PinkhaAnyUI/Tests/PinkhaAnyUITests/AnyLibrarySearchPublicationTests.swift', 'current-tests/Modules/PinkhaAnyUI/Tests/PinkhaAnyUITests/AnyNativeAttachmentIntentStoreTests.swift': '/workspace/scratch/ae335eba85e3/miniapps_otzaria/shared-application-adapter-prepared1/current-tests/Modules/PinkhaAnyUI/Tests/PinkhaAnyUITests/AnyNativeAttachmentIntentStoreTests.swift', 'current-tests/Modules/PinkhaAnyUI/Tests/PinkhaAnyUITests/AnyNativeTextRendererTests.swift': '/workspace/scratch/ae335eba85e3/miniapps_otzaria/shared-application-adapter-prepared1/current-tests/Modules/PinkhaAnyUI/Tests/PinkhaAnyUITests/AnyNativeTextRendererTests.swift', 'original/owned73bb.original.py': '/workspace/scratch/ae335eba85e3/miniapps_otzaria/shared-application-adapter-prepared1/originals/Tools/PinkhaCurrentProductEditor/basis/owned73bb.original.py', 'fixture-inputs.json': '/workspace/scratch/ae335eba85e3/miniapps_otzaria/shared-application-adapter-prepared1/validation/fixture-inputs.json', 'tests/test_application_component_boundaries.py': '/workspace/scratch/ae335eba85e3/miniapps_otzaria/shared-application-adapter-prepared1/validation/test_application_component_boundaries.py'}
PLAN = Path('/workspace/scratch/ae335eba85e3/miniapps_otzaria/shared-application-adapter-prepared1/validation/validation-plan.json')
PLAN_PIN = {'bytes': 7168, 'sha256': '414caee48dbd78564eb2aad01ee8c79a963296c404ce656585387fb33a29cc49', 'gitBlob': '39d3a9ec0ee11a58ce08b6bcc85340df964baf60'}
PINS = {'candidate/context.py': {'bytes': 16130, 'gitBlob': '40b16e685a2599afe6e1fe0ffee0d37a620b961c', 'sha256': '5b0526c26b3b6907a38f4d74511e094b169350ca0a4aad3b4c2aef43d6eb662b'}, 'candidate/current_native_ui_materialize.py': {'bytes': 23517, 'gitBlob': '9d00a8ce63461ddf9f77d4f93184b063ac6aacd6', 'sha256': '474ea7d77eb4ab138be9c4050604c7fb3d7cf141f2b2c0158bbf7c5fedb08350'}, 'candidate/source_lineage.py': {'bytes': 3479, 'gitBlob': '39a79f8e3d4b0c74ce7b139d16cb3dc3e29cde06', 'sha256': '5e6f5d542aba61ad0fd6b357cde3a8b6d9463af08897c30ffb027b83c3f2d72f'}, 'candidate/test-source-lineage.json': {'bytes': 155133, 'gitBlob': '8e369f270f770275534bae39b9a43ab5c57c2d70', 'sha256': 'fb7bd630c44a4340eb26345475d34fe1da263ab15c98a2a2c0408c02cab8d243'}, 'current-tests/AnyTypeTests/Pinkha/TorahAssociationNativeRepositoryTests.swift': {'bytes': 98718, 'gitBlob': 'e187f8a307a79705010058cc4f21238398d72927', 'sha256': '5c992907c09ab5a1fb249cb4d70d8e132735981709a030f1b3c3bba62e851e53'}, 'current-tests/Modules/PinkhaAnyUI/Tests/PinkhaAnyUITests/AnyLibrarySearchPublicationTests.swift': {'bytes': 45731, 'gitBlob': 'd5e24d03a800cc845d438c05a76b8e277cd733f6', 'sha256': '69b0ecc771343caecc6d135ee684b8433c3da6c573d9be6ceee585593ddcd99e'}, 'current-tests/Modules/PinkhaAnyUI/Tests/PinkhaAnyUITests/AnyNativeAttachmentIntentStoreTests.swift': {'bytes': 47302, 'gitBlob': '290284dd21b3fe9ec17814b865819b03d6c6a6f0', 'sha256': 'a02e081d56d58b3fa964c601e712fd969901096755daf67bffb22499b5c7aa25'}, 'current-tests/Modules/PinkhaAnyUI/Tests/PinkhaAnyUITests/AnyNativeTextRendererTests.swift': {'bytes': 77680, 'gitBlob': '3164d75258f27e59f618209a98baaf66ee9c06a5', 'sha256': 'f16cf8dbc9f4b9b86a1385ac13e48ba817e1bcb6e250923666fa762993b861f6'}, 'original/owned73bb.original.py': {'bytes': 63344, 'gitBlob': '84d83377bf23fa25e7b4cd598bcf3a6fd9159187', 'sha256': '73bb6a4f6dde58faa723c38fddd322b6a6ff356fbbee44ecdeb949a77d358e1a'}, 'fixture-inputs.json': {'bytes': 2246, 'sha256': 'daa81f78ec8389aa766dc4111b5ac8bd0d382cb2a4f3d64fcb6eeec4cbd4aed5', 'gitBlob': '86b4d5ab0fad0d648fcd3fb972dec42ff4185d23'}, 'tests/test_application_component_boundaries.py': {'bytes': 8789, 'sha256': '921b19642b855a477cc1472aea79915edb091d7c6edc2253c8ce057f64737ba4', 'gitBlob': 'a756580bdd9f3b4295ae91e6a1e113d9b509137e'}}
METHODS = ['test_exact_four_current_sources_restore_only_in_memory', 'test_changed_current_source_is_refused', 'test_changed_selected_method_span_is_refused', 'test_native_ui_mixed_run_refuses_before_materialization', 'test_app_product_archive_cannot_replace_native_ui_archive', 'test_one_native_ui_family_keeps_original_inventory_and_modes']
POLICY = {'wallSeconds':60, 'cpuSeconds':30, 'addressSpaceBytes':512*1024**2,
          'fileBytes':8*1024**2, 'ownedBytes':16*1024**2, 'maximumOwnedEntries':512,
          'freshFreeBytes':1024**3+128*1024**2+16*1024**2,
          'liveFreeBytes':1024**3+128*1024**2, 'openFiles':64,
          'expectedMethods':6, 'candidateChildren':0, 'networkOperations':0}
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
    receipt={'schema':'pinkha-application-components-offline-six-actual-v1','status':'FAIL',
             'startedAt':START_UNIX,'pid':os.getpid(),'ppid':os.getppid(),'policy':POLICY,
             'python':sys.version,'pythonExecutable':sys.executable,'selectedMethods':METHODS,
             'productAcceptance':False,'swiftTests':0,'simulatorTests':0,'remoteCalls':0,
             'fixtureScope':'Six new pure source-lineage and NativeUI archive/identity refusal boundaries only; synthetic tiny tar only; no downloads, Darwin, original journeys or product acceptance.'}
    code=1;root_created=False;before=None;staged_before=None
    try:
        require(sys.platform=='linux','Explicit local Linux owner')
        require(sys.version_info[:3]==(3,12,14),'Observed local Python3.12.14')
        require(ROOT.parent.resolve()==ROOT.parent and not ROOT.exists(),'Fresh exact source-test root')
        receipt['controllerOriginal']=original(Path(__file__).resolve())[0]
        receipt['validationPlan'],plan_raw=original(PLAN,PLAN_PIN)
        selected_plan=json.loads(plan_raw)
        require(selected_plan['methods']==METHODS and len(METHODS)==6,
                'Exact sealed six-method validation plan')
        require(selected_plan['limits']=={
            'wallSeconds':POLICY['wallSeconds'],'cpuSeconds':POLICY['cpuSeconds'],
            'addressSpaceBytes':POLICY['addressSpaceBytes'],'singleFileBytes':POLICY['fileBytes'],
            'ownedAllowanceBytes':POLICY['ownedBytes']},'Exact reviewed resource profile')
        receipt['freeBefore']=shutil.disk_usage(ROOT.parent).free
        require(receipt['freeBefore']>=POLICY['freshFreeBytes'],'Fresh pure-test admission')
        receipt['childrenBefore']=children();require(receipt['childrenBefore']==[],'No inherited owned children')
        resource.setrlimit(resource.RLIMIT_AS,(POLICY['addressSpaceBytes'],POLICY['addressSpaceBytes']))
        resource.setrlimit(resource.RLIMIT_CPU,(POLICY['cpuSeconds'],POLICY['cpuSeconds']+1))
        resource.setrlimit(resource.RLIMIT_FSIZE,(POLICY['fileBytes'],POLICY['fileBytes']))
        resource.setrlimit(resource.RLIMIT_CORE,(0,0))
        resource.setrlimit(resource.RLIMIT_NOFILE,(POLICY['openFiles'],POLICY['openFiles']))
        os.umask(0o077);ROOT.mkdir(mode=0o700);root_created=True
        for name in ('inputs','tmp'): (ROOT/name).mkdir(mode=0o700)
        before={};staged_before={}
        for name,pin in PINS.items():
            row,raw=original(Path(FROZEN[name]),pin);before[name]=row
            target=ROOT/'inputs'/name
            target.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
            write(target,raw)
            staged_before[name]=original(target,pin)[0]
        write(ROOT/'source-before.json',{'frozen':before,'staged':staged_before})
        write(ROOT/'controller.original.py',Path(__file__).read_bytes())
        write(ROOT/'policy.json',POLICY)
        sys.path.insert(0,str(ROOT/'inputs/candidate'))
        os.environ['PINKHA_APPLICATION_COMPONENT_FIXTURE_ROOT']=str(ROOT)
        os.environ['TMPDIR']=str(ROOT/'tmp')
        os.chdir(ROOT)
        signal.signal(signal.SIGALRM,budget)
        signal.setitimer(signal.ITIMER_REAL,1,1)
        sys.addaudithook(audit)
        test_path=ROOT/'inputs/tests/test_application_component_boundaries.py'
        tree=ast.parse(test_path.read_bytes(),filename=str(test_path))
        classes=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='ApplicationComponentBoundaryTests']
        require(len(classes)==1,'Exact original boundary class')
        declared=[n.name for n in classes[0].body if isinstance(n,ast.FunctionDef) and n.name.startswith('test')]
        require(declared==METHODS,'Exact six-method source membership')
        spec=importlib.util.spec_from_file_location('test_application_component_boundaries',test_path)
        module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
        suite=unittest.TestSuite(module.ApplicationComponentBoundaryTests(name) for name in METHODS)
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
        expected_ids=['test_application_component_boundaries.ApplicationComponentBoundaryTests.'+n for n in METHODS]
        require(actual.testsRun==6 and actual.wasSuccessful() and not actual.skipped
                and not actual.expectedFailures and not actual.unexpectedSuccesses,'All six actual new boundaries must pass')
        require([e['id'] for e in EVENTS if e['event']=='started']==expected_ids
                and [e['id'] for e in EVENTS if e['event']=='passed']==expected_ids,'Exact six complete terminal events')
        require(AUDIT['processAttempts']==AUDIT['networkAttempts']==0 and not AUDIT['denied'],
                'Pure fixture attempted a prohibited operation')
        receipt['status']='PASS_SIX_NEW_PURE_APPLICATION_COMPONENT_BOUNDARIES_ONLY';code=0
    except BaseException as exc:
        receipt['failure']={'type':type(exc).__name__,'message':str(exc),'traceback':traceback.format_exc()}
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)
        if root_created:
            try:
                after={name:original(Path(FROZEN[name]),pin)[0] for name,pin in PINS.items()}
                staged_after={name:original(ROOT/'inputs'/name,pin)[0] for name,pin in PINS.items()}
                write(ROOT/'source-after.json',{'frozen':after,'staged':staged_after})
                require(after==before and staged_after==staged_before,'Frozen or staged source bytes/metadata changed')
                require(original(PLAN,PLAN_PIN)[0]==receipt['validationPlan'],'Sealed validation plan changed')
                receipt['sourceUnchanged']=True
                receipt['childrenAfter']=children();require(receipt['childrenAfter']==[],'No candidate child process remains')
                receipt['owned']=budget()
                scaffold=ROOT/'temporary'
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
