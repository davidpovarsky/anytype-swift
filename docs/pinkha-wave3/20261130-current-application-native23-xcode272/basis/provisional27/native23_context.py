"""Inactive current-product context; original owners retain every child process."""
from __future__ import annotations
import ast
import importlib.util
import json
import os
from pathlib import Path
import platform
import pwd
import re
import shutil
import sys
import time
import types

sys.dont_write_bytecode = True
PREFIX = 'Tools/PinkhaDualEngineRuntime/hosted_application_native23'
COMMON = 'Tools/PinkhaDualEngineRuntime/hosted_application_components'
REPOSITORY = 'davidpovarsky/anytype-swift'
WORKFLOW = '.github/workflows/pinkha-current-application-native23.yml'
BRANCH = 'refs/heads/codex/chatgpt-wave15-final-20261125'
DEVELOPER = '/Applications/Xcode_27.app/Contents/Developer'
LEGACY_DEVELOPER = Path('/Applications/Xcode.app/Contents/Developer')
PROTECTED = '2F225B23-3149-4384-906F-8865483CBE41'
MIB, GIB = 1024**2, 1024**3
POLICY = {'inputSeconds':1800, 'phaseSeconds':14400, 'cleanupSeconds':600,
    'providerSeconds':15600, 'maximumDirectCommands':256, 'maximumCommandsPerJob':256,
    'liveFloorBytes':2*GIB, 'concurrentReserveBytes':128*MIB,
    'memoryAdmissionBytes':512*MIB, 'memoryLiveBytes':256*MIB}
OWN_FILES = ('run.py','native23_context.py','application_bridge.py','control.py',
             'runtime_inverse.json','source_witnesses.json','source-contract.json')
QUERY_CONTEXT = 'Tools/PinkhaHostedNativeUI/native_ui_context.py'
QUERY_PIN = {'bytes':19590,'sha256':'4db87354b010e7e729016b86d9860aec29eb24323a00be516e797a270be2ba80',
             'gitBlob':'e1793de2b10adc0121cbe6419b188dbaa0ecd67d'}
QUERY_RUN = 'Tools/PinkhaHostedNativeUI/run.py'
QUERY_RUN_PIN = {'bytes':14259,'sha256':'ed2977c7e037c85ba9dfcd41b9c3e004138fe54b686d4cc0f5d5d681f51116f4',
                 'gitBlob':'88376319251c150bf9587317aa5d476f79e8ebe3'}
READER = 'Tools/PinkhaDualEngineRuntime/hosted_native23/current_application_receipts.py'
READER_PIN = {'bytes':40417,'sha256':'aad9fc685dea74fcaab252c4e912cff62498bb13c177294e99a7f23e9558506d',
              'gitBlob':'d9c05ef2fc5b83e026e3d182c28fa41b8b9af38a'}


def require(value, message):
    if not value:
        raise ValueError(message)


def identity(raw):
    import hashlib
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'gitBlob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}


def physical(value, directory=False):
    path=Path(value)
    require(path.is_absolute() and path.resolve(strict=True)==path and not path.is_symlink()
            and (path.is_dir() if directory else path.is_file()), 'Physical exact path required')
    return path


def read(path, pin, maximum=4*MIB):
    path=physical(path); before=path.stat()
    require(before.st_nlink==1 and before.st_size==pin['bytes'] and before.st_size<=maximum,
            'Finite whole regular source required')
    raw=path.read_bytes(); after=path.stat()
    fields=('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')
    require(all(getattr(before,k)==getattr(after,k) for k in fields)
            and all(identity(raw)[k]==pin[k] for k in ('bytes','sha256','gitBlob') if k in pin),
            'Whole source or metadata changed')
    return raw


def load(path, pin, name):
    raw=read(path,pin)
    require(name not in sys.modules,'Private original module name already occupied')
    value=types.ModuleType(name);value.__file__=str(path);sys.modules[name]=value
    exec(compile(raw,str(path),'exec'),value.__dict__)
    return value


def environment():
    require(platform.system()=='Darwin' and platform.machine()=='arm64' and sys.version_info[:2]==(3,12),
            'Actual hosted Darwin arm64 Python3.12 required')
    env=os.environ
    require(env.get('GITHUB_ACTIONS')=='true' and env.get('RUNNER_OS')=='macOS'
            and env.get('RUNNER_ARCH')=='ARM64' and env.get('RUNNER_ENVIRONMENT')=='github-hosted'
            and env.get('GITHUB_REPOSITORY')==REPOSITORY and env.get('GITHUB_EVENT_NAME')=='workflow_dispatch'
            and env.get('GITHUB_REF')==BRANCH and env.get('GITHUB_JOB')=='native23'
            and env.get('GITHUB_WORKFLOW_REF')==REPOSITORY+'/'+WORKFLOW+'@'+BRANCH,
            'One exact Root-dispatched current Native23 job required')
    for key in ('GITHUB_RUN_ID','GITHUB_RUN_ATTEMPT'):
        require(re.fullmatch(r'[1-9][0-9]*',env.get(key,'')), 'Actual run/attempt required')
    require(re.fullmatch(r'[0-9a-f]{40}',env.get('GITHUB_SHA','')), 'Actual workflow source required')
    uid,gid=os.getuid(),os.getgid()
    require(uid>0 and uid==os.geteuid() and gid==os.getegid(),'Actual non-root owner required')
    home=physical(pwd.getpwuid(uid).pw_dir,True)
    workspace=physical(env['GITHUB_WORKSPACE'],True);temporary=physical(env['RUNNER_TEMP'],True)
    require(home==physical(Path.home(),True) and all(x.stat().st_uid==uid for x in (home,workspace,temporary)),
            'Actual hosted owner roots differ')
    selected=physical(DEVELOPER,True)
    require(env.get('DEVELOPER_DIR')==str(selected) and LEGACY_DEVELOPER.is_dir()
            and LEGACY_DEVELOPER.resolve(strict=True)==selected,
            'Existing original Xcode.app must already resolve to admitted Xcode27; no alias is created')
    return {'repository':REPOSITORY,'workflowPath':WORKFLOW,'workflowSourceCommit':env['GITHUB_SHA'],
        'runID':env['GITHUB_RUN_ID'],'runAttempt':env['GITHUB_RUN_ATTEMPT'],'job':'native23',
        'runnerName':env.get('RUNNER_NAME'),'runnerUID':uid,'runnerGID':gid,'home':str(home),
        'workspace':str(workspace),'runnerTemp':str(temporary),'developerDir':str(selected),
        'originalRunDeveloperDir':str(LEGACY_DEVELOPER),'pythonExecutable':str(Path(sys.executable).resolve())}


def request_input(path, controls):
    path=physical(path);controls=physical(controls,True)
    require(path==controls/PREFIX/'requests/current-native23.json','Exact separate Native23 request required')
    raw=path.read_bytes();require(len(raw)<=16*MIB,'Bounded request required')
    value=json.loads(raw)
    require(value['schema']=='pinkha-current-application-native23-request-v1' and value['ready'] is True
            and re.fullmatch(r'[A-Za-z0-9-]{12,160}',value.get('rootWindow') or ''),
            'CLOSED_CURRENT_NATIVE23_PENDING_ROOT_PRODUCT_AND_RESOURCE_BINDINGS')
    require(value['applicationBuilds']==value['nativeLibraryBuilds']==value['uiRunnerBuilds']==0
            and value['packageResolution']==0 and value['companion'] is None
            and value['combinedAppBookmarkAcceptance'] is False, 'Only original ten prebuilt Native23 plans admitted')
    require(all(re.fullmatch(r'[0-9a-f]{40}',value['appSource'].get(k) or '') for k in ('commit','tree')),
            'Actual successful Application source unbound')
    require(all(value['resources'][k]==v for k,v in POLICY.items()), 'Original owner/time/resource policy differs')
    import control
    plans=value['plans']
    require(isinstance(plans,list) and 0<len(plans)<=len(control.PLANS)==10
            and all(set(x)=={'stage','cell'} and x['stage'] in control.PLANS for x in plans)
            and len({x['stage'] for x in plans})==len(plans), 'Unique finite original Native23 plans required')
    require(set(value['controlFiles'])=={PREFIX+'/'+n for n in OWN_FILES},'Complete explicit new controls required')
    for relative,pin in value['controlFiles'].items():read(controls/relative,pin,16*MIB)
    specification=json.loads(read(controls/(PREFIX+'/source-contract.json'),value['controlFiles'][PREFIX+'/source-contract.json']))
    require(specification['status']=='SOURCE_ONLY_NOT_RUNTIME_ACCEPTANCE'
            and specification['sourceProposal']=='e8d6a83ef292b31a9f3c5de7efff3bbb87860393'
            and value['commonControlFiles']==specification['commonControlFiles'], 'Closed current source contract differs')
    for relative,pin in specification['commonControlFiles'].items():read(controls/relative,pin)
    require(value['nativeUIReader']==dict(READER_PIN,repositoryPath=READER,repository=REPOSITORY,mode='100644'),
            'Exact Root-owned original receipt reader differs')
    read(controls/READER,READER_PIN)
    require(value['productContract']['profile']=='native-ui-compiler-input'
            and value['productContract']['componentScope']=={'lanes':[],'laneScope':{},'methods':0,'cases':0},
            'Product-only common purpose is distinct from Native23 runtime selection')
    return value,raw,specification


def dependencies(controls, specification):
    query=load(controls/QUERY_CONTEXT,QUERY_PIN,'native23_original_query_context')
    common_spec=json.loads(read(controls/(COMMON+'/original_sources.json'),specification['commonControlFiles'][COMMON+'/original_sources.json']))
    common,materialize,admission=query.load_common(controls,common_spec)
    import current_native_ui_materialize
    import execution
    common.application_control_rows(specification['applicationInputShape'])
    return query,common,materialize,admission,current_native_ui_materialize,execution,common_spec


def allocation_envelope(request):
    policy,facts=request['resources'],request['allocationEvidence']
    require(isinstance(facts,dict), 'Actual complete product allocation is still unbound')
    basis=policy['allocationBasis']
    keys={'originalPackedArtifacts','originalExpandedEvidence','originalInnerProductsArchive',
          'completeProductsAndClones','ownedSimulatorCaps','xcresultAndAttachmentCaps','privateWitnessCaps',
          'sourceAndControlCap','receiptAndTransportCap','currentNativeUIInputs'}
    require(set(basis)==keys and all(type(basis[k]) is int and basis[k]>=0 for k in keys),'Exact finite allocation operands required')
    artifacts=request['inputs']['artifacts'];native=request['nativeUIInputs'];n=len(request['plans'])
    require(set(artifacts)=={'appEvidence','appProducts'} and set(native['artifacts'])=={'nativeUIEvidence','nativeUIProducts'},
            'All four distinct genuine original artifacts required')
    require(facts['artifactIdentities']=={k:r['download'] for k,r in artifacts.items()}
            and facts['nativeUIArtifactIdentities']=={k:r['download'] for k,r in native['artifacts'].items()},
            'Allocation originals must identify actual whole artifacts')
    require(basis['originalPackedArtifacts']>=sum(r['download']['bytes'] for r in artifacts.values())
            and basis['originalExpandedEvidence']+basis['originalInnerProductsArchive']>=sum(x.get('bytes',0) for r in artifacts.values() for x in r['members']),
            'All packed and expanded Application originals must fit')
    app_bytes,native_bytes=facts['observedCompleteProductsAllocatedBytes'],facts['observedNativeUIProductsAllocatedBytes']
    require(type(app_bytes) is int and app_bytes>0 and type(native_bytes) is int and native_bytes>0
            and isinstance(facts['productAllocationOriginal'],dict) and isinstance(facts['currentNativeUIAllocationOriginal'],dict)
            and facts['completeProductCopies']==n+1 and facts['nativeUIProductCopies']==n+1
            and facts['retainedOwnedSimulatorCount']==n and basis['completeProductsAndClones']>=(n+1)*app_bytes,
            'All original products and every retained lane clone/device must be included')
    minimum=(sum(r['download']['bytes'] for r in native['artifacts'].values())
        +sum(x.get('bytes',0) for r in native['artifacts'].values() for x in r['members'])
        +sum(x['bytes'] for x in native['custody'] if x['mechanism']=='primary-source')+(n+1)*native_bytes+64*MIB)
    require(basis['currentNativeUIInputs']>=minimum and basis['ownedSimulatorCaps']>=n*4*GIB
            and basis['xcresultAndAttachmentCaps']>=n*2*GIB and basis['privateWitnessCaps']>=n*200*16*MIB
            and basis['sourceAndControlCap']>=GIB and basis['receiptAndTransportCap']>=64*MIB,
            'Original per-lane simulator/result/private-witness and complete NativeUI caps cannot be omitted')
    require(sum(basis.values())==policy['maximumOwnedBytes']
            and policy['allocationFactsAreActualProductsAndExplicitRuntimeCaps'] is True,
            'Whole numeric resource arithmetic differs')
    return sum(basis.values())


class QueryFacade:
    """Use unchanged 73bb query custody under the same finite global budget."""
    def __init__(self, query, owner, root, cwd, budget, observed):
        self.budget=budget;self.cleanup=False
        facade=self
        class Pulse:
            def pulse(self,label,force=False):
                return facade.budget.pulse(label,facade.cleanup)
        self.original=query.Queries(owner,root,cwd,Pulse(),observed)
    def closed(self):return self.original.closed()
    @property
    def rows(self):return self.original.rows
    def run(self,argv,label,timeout=30):
        self.budget.admit_command('native23-input',label,timeout,self.cleanup)
        return self.original.run(argv,label,timeout)


def current_toolchain(query_run, query_context, current, queries, runtime):
    """Select the exact existing observation function, without the compiler entry point."""
    raw=read(query_run,QUERY_RUN_PIN)
    found=[n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name=='actual_toolchain']
    require(len(found)==1,'One original actual-toolchain observer required')
    import plistlib
    namespace={'N':query_context,'Path':Path,'json':json,'plistlib':plistlib}
    exec(compile(ast.fix_missing_locations(ast.Module(body=found,type_ignores=[])),str(query_run),'exec'),namespace)
    return namespace['actual_toolchain'](current,queries,runtime)
