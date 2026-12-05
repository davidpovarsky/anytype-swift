"""Explicit current-source cache input for a new genuine Debug execution.

This transfers no build or runtime acceptance. The original resolver, actual
xcodebuild, source/binary/export and EN/HE consumer gates all execute again.
"""
from pathlib import Path
import hashlib,json,subprocess
SOURCE='f34d0ffecf613c1219ac5bab00ae2bde2ca03507'
SCHEMA='otzaria.original-editor.application-debug-control/1'
def require(value,message):
    if not value:raise ValueError(message)
def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_bytes())
def source_facts(value):
    return {k:v for k,v in value.items() if k not in {'execution_identity','run_id','run_attempt'}}
def validate_source_pair(before,after,current,execution,build):
    require(before==after,'Prior source changed during the actual original build')
    require(before['head_sha']==current['head_sha']==execution.get('source_sha')==SOURCE,
            'Retained compiler source is outside the explicit application cohort')
    require(source_facts(before)==source_facts(current),'Retained complete source/lock/SDK closure differs')
    require(before['execution_identity']['producer_kind']==current['execution_identity']['producer_kind']=='local-mac'
            and before['run_id']!=current['run_id']
            and execution.get('execution_identity')==before['execution_identity'],
            'Current execution cannot borrow the previous producer identity')
    require(execution.get('status')=='FAIL'
            and execution.get('error')=='Missing or ambiguous genuine framework products'
            and execution.get('original_framework_build')=='PASS'
            and execution.get('external_consumer_build')=='NOT_RUN'
            and execution.get('verified_runtime_observations')==[]
            and execution.get('strict_dependency_resolution')=='PASS_EXACT_COMMITTED_LOCK_UNCHANGED'
            and bool(execution.get('finished_at')),'Different or unfinished original cache producer')
    require(build.get('returncode')==0 and build.get('timed_out') is False
            and build.get('timeout_seconds')==6000,'Retained original compiler did not complete successfully')
def observe_control(control_root):
    from release_contract import controller_observation
    root=Path(control_root).resolve(strict=True);control=controller_observation(root)
    runner='Tools/OriginalEditor/ApplicationRelease/run_application_debug_requalification.py'
    exporter='Tools/OriginalEditor/ApplicationRelease/application_framework_products.py'
    cache='Tools/OriginalEditor/ApplicationRelease/application_debug_cache.py'
    require(all(p in control['files'] for p in (runner,exporter,cache)),'Incomplete actual Debug control closure')
    return {'schema':SCHEMA,'source_sha':SOURCE,'controller':{'repository':'davidpovarsky/anytype-swift',**control},
            'actual_runner':{'path':runner,'sha256':control['files'][runner]['sha256']},
            'original_source_runner':{'path':'Tools/OriginalEditor/run_application_framework_acceptance.py',
             'sha256':'20c0d3cce6045ec45d665b07e5bff670d151fccaf4b3f59233c0b6d6c3dd2342'},
            'original_local_descriptor_runner_is_source_guard':True,
            'actual_runtime_assertions_removed':False,'native_abi_verifiers_changed':False,
            'retained_cache_grants_acceptance':False}
def admit_retained_cache(root,current,evidence,derived):
    root,evidence,derived=map(Path,(root,evidence,derived))
    require(root.is_absolute() and root.resolve()==root
            and evidence.is_absolute() and evidence.resolve()==evidence
            and evidence.is_relative_to(root/'build') and not evidence.is_symlink()
            and derived.is_absolute() and derived.resolve()==derived and not derived.is_symlink(),
            'Retained original cache paths must be actual owned paths')
    names=['source-before.json','source-after.json','execution.json','preflight/preflight.json',
           'local-execution.json','framework-build.command.json','framework-build.stdout.log','framework-build.stderr.log']
    require(all((evidence/n).is_file() and not(evidence/n).is_symlink() for n in names),'Missing immutable original cache receipts')
    before,after,execution,preflight,local,build=[read(evidence/n) for n in names[:6]]
    validate_source_pair(before,after,current,execution,build)
    require(local==before['execution_identity']['local_execution']
            and digest(evidence/'local-execution.json')==before['execution_identity']['local_execution_sha256']
            and local['root']==str(root) and local['evidence_root']==str(evidence)
            and derived==Path(local['work_root'])/'producer-derived'
            and derived.is_dir(),'Retained cache owner or exact original directory differs')
    require(preflight.get('status')=='PREFLIGHT_PASS_UI_NOT_RUN'
            and preflight.get('source_sha')==SOURCE and preflight.get('run_id')==local['execution_id']
            and preflight.get('xcode')=='Xcode 27.2\nBuild version 27B52',
            'Retained original Xcode identity differs')
    expected=['xcodebuild','build','-project',str(root/'Anytype.xcodeproj'),'-scheme','AnytypeOriginalEditor',
       '-configuration','Debug-Anytype','-destination','platform=iOS Simulator,id='+preflight['selected']['ipad']['udid'],
       '-derivedDataPath',str(derived),'-resultBundlePath',str(evidence/'framework-build.xcresult'),
       '-onlyUsePackageVersionsFromResolvedFile',
       'OTHER_SWIFT_FLAGS=$(inherited) -D PINKHA_NATIVE_DERIVED $(ORIGINAL_EDITOR_SYMBOL_GRAPH_FLAGS)',
       'ONLY_ACTIVE_ARCH=YES','ARCHS=arm64','SWIFT_OPTIMIZATION_LEVEL=-Onone',
       'CODE_SIGN_IDENTITY=-','CODE_SIGNING_ALLOWED=YES','CODE_SIGNING_REQUIRED=YES','PROVISIONING_PROFILE_SPECIFIER=']
    require(build.get('command')==expected and build.get('cwd')==str(root)
            and digest(evidence/'framework-build.stdout.log')==build['stdout_sha256']
            and digest(evidence/'framework-build.stderr.log')==build['stderr_sha256']
            and (evidence/'framework-build.xcresult').is_dir(),'Original compiler command or raw bytes differ')
    require(not subprocess.check_output(['git','-C',str(root),'diff','--name-only','HEAD']).strip(),
            'Tracked source changed before warm validation')
    facts={n:{'bytes':(evidence/n).stat().st_size,'sha256':digest(evidence/n)} for n in names}
    return derived,{'schema':'otzaria.original-editor.same-source-warm-cache/1',
      'status':'CURRENT_COMPLETE_SOURCE_CACHE_ONLY','source_sha':SOURCE,
      'origin_evidence':str(evidence),'origin_execution_id':local['execution_id'],
      'current_execution_id':current['run_id'],'derived':str(derived),'receipts':facts,
      'prior_qualification_status':'FAIL','prior_framework_build':'PASS',
      'gives_native_or_sdk_acceptance':False,'actual_current_original_build_required':True,
      'original_framework_compile_timeout_seconds':6000}

def select_compiler_input(root,current,args,work):
    """A closed explicit choice; never silently downgrade cache reuse to fresh."""
    root,work=Path(root),Path(work)
    require(current.get('head_sha')==SOURCE,'Compiler input differs from source f34')
    require(root.is_absolute() and root.resolve()==root
            and work.is_absolute() and work.resolve()==work
            and work.is_relative_to(root/'build') and work.is_dir() and not work.is_symlink(),
            'Compiler work root is not the genuine current owned directory')
    mode=args.compiler_input
    require(mode in {'fresh','retained-same-source'},'Unknown current compiler input')
    if mode=='fresh':
        require(args.retained_build_evidence is None and args.retained_derived_data is None,
                'Fresh execution cannot borrow retained-cache identities')
        derived=work/'producer-derived'
        require(not derived.exists() and not derived.is_symlink(),'Fresh derived data already exists')
        return derived,{'schema':'otzaria.original-editor.fresh-compiler-input/1',
          'status':'ORIGINAL_FRESH_BUILD_REQUIRED','source_sha':SOURCE,
          'current_execution_id':current['run_id'],'derived':str(derived),
          'retained_cache_used':False,'gives_native_or_sdk_acceptance':False,
          'actual_current_original_build_required':True,'original_framework_compile_timeout_seconds':6000}
    require(args.retained_build_evidence is not None and args.retained_derived_data is not None,
            'Retained-cache execution needs its two exact original inputs')
    return admit_retained_cache(root,current,args.retained_build_evidence,args.retained_derived_data)
