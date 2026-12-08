"""Exact local runtime continuation of the closed fresh05 simulator boot failure.

Both original framework and independent consumer really compiled before this
continuation. Their immutable failure, source, signed bytes and original
controllers stay bound; only fresh owned-device runtime gates execute here.
"""
from pathlib import Path
from types import SimpleNamespace
import json,os,platform,subprocess,sys,uuid
from application_framework_profile import source_observation,sha256
from application_framework_products import inventory
from application_local_execution import current_identity,machine_identity
from application_debug_cache import observe_control
from release_contract import controller_observation
from application_fresh_postbuild_input import (read,write_new,stamp,prepare_evidence_root,
    prepare_runtime as prepare_original_runtime,verify_end as verify_original_postbuild)
from pbx_source import require

SOURCE='f34d0ffecf613c1219ac5bab00ae2bde2ca03507'
COMPILE_CONTROL='ab611fb9341e7c4f68db22b13f9b43c1b985fa27'
POSTBUILD_CONTROL='134ffefae8edc7e8c14f5c06b6b5fe2f06f72aba'
COMPILED_OWNER='local-aa4e2f40-6080-4afa-87f9-dbb4e3d74951'
POSTBUILD_OWNER='local-4e4f69d1-c0d2-43b8-bd3b-9d860c675817'
SCHEMA='otzaria.original-editor.fresh-runtime-execution/1'
ANCHOR=Path(__file__).with_name('fresh05-runtime-inputs.json')

def validate_failed_runtime(execution,before,after,build,signature,boot,anchor):
    require(before==after and before.get('head_sha')==SOURCE
            and before.get('execution_identity')==anchor['compiled_owner'],
            'Original compiled source/owner changed before runtime recovery')
    require(execution.get('status')=='FAIL'
            and execution.get('phase')=='ACTUAL_EXTERNAL_RESOURCE_RUNTIME'
            and execution.get('error_type')=='TimeoutExpired'
            and execution.get('original_framework_build')=='PASS'
            and execution.get('external_consumer_build')=='PASS'
            and execution.get('verified_runtime_observations')==[]
            and execution.get('finished_at')
            and execution.get('execution_identity')==anchor['compiled_owner']
            and execution.get('execution_control')==anchor['compiled_control']
            and execution.get('postbuild_execution',{}).get('execution_id')==POSTBUILD_OWNER
            and execution['postbuild_execution'].get('controller')==anchor['postbuild_controller'],
            'Different or unfinished actual runtime boundary')
    require(build.get('returncode')==0 and type(build.get('returncode')) is int
            and build.get('timed_out') is False and build.get('timeout_seconds')==600
            and build.get('started_at')<build.get('finished_at'),
            'Original independent consumer did not really compile')
    require(signature.get('command')==['codesign','--verify','--strict',anchor['consumer_app']]
            and signature.get('returncode')==0 and signature.get('timed_out') is False,
            'Original independent consumer signature did not pass')
    owned=execution['preflight']['selected']['ipad']['udid']
    require(boot.get('command')==['xcrun','simctl','bootstatus',owned,'-b']
            and boot.get('returncode')==-15 and boot.get('timed_out') is True
            and boot.get('timeout_seconds')==600
            and execution.get('error')==str(subprocess.TimeoutExpired(boot['command'],600)),
            'Only the exact actual 600-second owned boot failure may resume')

def verify_original(anchor,*,qualification=None):
    require(anchor==read(ANCHOR)
            and anchor.get('schema')=='otzaria.original-editor.fresh05-runtime-inputs/1'
            and anchor.get('source_sha')==SOURCE
            and anchor.get('compiled_owner',{}).get('run_id')==COMPILED_OWNER
            and anchor.get('compiled_control',{}).get('controller',{}).get('sha')==COMPILE_CONTROL
            and anchor.get('postbuild_execution_id')==POSTBUILD_OWNER
            and anchor.get('postbuild_controller',{}).get('sha')==POSTBUILD_CONTROL
            and anchor.get('framework_builds')==anchor.get('consumer_builds')==0
            and anchor.get('qualification_transferred') is False,
            'Unreviewed runtime input anchor')
    for name,row in anchor['original_files'].items():
        path=Path(name)
        require(path.is_file() and not path.is_symlink() and path.resolve(strict=True)==path
                and path.stat().st_size==row['bytes'] and sha256(path)==row['sha256'],
                'Immutable original runtime input changed: '+name)
    origin=Path(anchor['original_evidence']);work=Path(anchor['original_work'])
    old,before,after,build,signature,boot=[read(origin/n) for n in (
        'execution.json','source-before.json','source-after.json','external-consumer-build.command.json',
        'external-consumer-signature.command.json','boot-status.command.json')]
    validate_failed_runtime(old,before,after,build,signature,boot,anchor)
    require(sha256(origin/'execution.json')==anchor['original_failed_execution_sha256']
            and sha256(origin/'postbuild-execution.json')==anchor['postbuild_descriptor_sha256'],
            'Failed original runtime receipt changed')
    require(read(origin/'postbuild-execution.json')==old['postbuild_execution'],
            'Actual original postbuild execution differs')
    verify_original_postbuild(SimpleNamespace(
        control_root=Path(anchor['postbuild_controller']['root']),
        compiled_control_root=Path(anchor['compiled_control']['controller']['root'])),
        old['postbuild_execution'])
    app=Path(anchor['consumer_app'])
    require(app==work/'consumer-derived/Build/Products/Debug-iphonesimulator/OriginalEditorConsumer.app'
            and app.resolve(strict=True)==app and not app.is_symlink()
            and inventory(app)==anchor['consumer_files'],
            'Real signed independent consumer changed')
    actual=inventory(work/'distribution')
    if qualification is not None:
        require(read(work/'distribution/QUALIFICATION.json')==qualification,
                'Actual qualified runtime distribution differs')
        actual.pop('QUALIFICATION.json',None)
    require(actual==anchor['distribution_files']
            and read(Path(anchor['distribution_manifest_path']))['files']==actual,
            'Original exact framework export changed during runtime continuation')
    require(not os.path.lexists(work/'producer-derived')
            and (work/'producer-derived-preserved').is_dir(),
            'Original producer resource fallback reappeared')
    return old,before

def user_session():
    value={'uid':os.getuid(),'manager_name':subprocess.check_output(['launchctl','managername'],text=True).strip(),
           'manager_uid':subprocess.check_output(['launchctl','manageruid'],text=True).strip()}
    require(value['uid']==501 and value['manager_uid']=='501'
            and value['manager_name'] in {'Background','Aqua'},
            'Runtime must use the actual m1 login bootstrap context')
    return value

def admission(args):
    root,evidence,work=map(Path,(args.root,args.evidence,args.work))
    anchor=read(ANCHOR);old,before=verify_original(anchor)
    require(str(args.build_evidence)==anchor['original_evidence']
            and str(work)==anchor['original_work']
            and evidence.parent==root/'build' and not list(evidence.iterdir())
            and root.resolve(strict=True)==root,
            'Runtime evidence/work differs from the exact physical producer')
    require(source_observation(root)==before
            and current_identity()==before['execution_identity'],
            'Current producer source or actual compiler identity changed')
    require(platform.system()=='Darwin' and platform.machine()=='arm64'
            and machine_identity()==before['execution_identity']['local_execution']['host'],
            'Runtime host differs from original actual compiler host')
    require(os.environ.get('DEVELOPER_DIR')=='/Applications/Xcode_27.2.app/Contents/Developer'
            and subprocess.check_output(['xcodebuild','-version'],text=True).strip()
                =='Xcode 27.2\nBuild version 27B52',
            'Original runtime toolchain changed')
    require(not any(os.environ.get(k) for k in ('GITHUB_SHA','GITHUB_RUN_ID','GITHUB_RUN_ATTEMPT')),
            'Local runtime cannot borrow hosted identity')
    require(observe_control(args.compiled_control_root)==anchor['compiled_control']
            and controller_observation(args.postbuild_control_root)==anchor['postbuild_controller'],
            'Compiled or postbuild controller ownership changed')
    controller=controller_observation(args.control_root)
    require(controller['sha'] not in {COMPILE_CONTROL,POSTBUILD_CONTROL},
            'Runtime recovery requires its own published control source')
    origin=Path(anchor['original_evidence'])
    for name in ['local-execution.json','source-before.json','original-native-adoption.json',
                 'postbuild-execution.json','framework-distribution.json',
                 'original-hanlin-snapshot.json','consumer-source-inputs.json']:
        raw=(origin/name).read_bytes()
        with (evidence/name).open('xb') as stream:stream.write(raw)
        require((evidence/name).read_bytes()==raw,'Original evidence bytes changed in transport')
    proof={'schema':SCHEMA,'execution_id':'local-'+str(uuid.uuid4()),'source_sha':SOURCE,
        'compiled_owner':anchor['compiled_owner'],'compiled_control':anchor['compiled_control'],
        'postbuild_execution_id':POSTBUILD_OWNER,'postbuild_controller':anchor['postbuild_controller'],
        'postbuild_descriptor_sha256':anchor['postbuild_descriptor_sha256'],
        'controller':controller,'input_anchor_sha256':sha256(ANCHOR),'original_inputs':anchor,
        'root':str(root),'evidence_root':str(evidence),'work_root':str(work),
        'host':machine_identity(),'user_session':user_session(),'argv':list(sys.orig_argv),
        'started_at':stamp(),'acceptance':'PROVENANCE_ONLY_NOT_ACCEPTANCE',
        'new_framework_builds':0,'new_consumer_builds':0,'original_failed_execution_preserved':True}
    write_new(evidence/'runtime-execution.json',proof)
    return {'original':old,'before':before,'runtime_execution':proof,
            'app':Path(anchor['consumer_app']),'exported':work/'distribution',
            'exported_proof':read(origin/'framework-distribution.json')}

def prepare_runtime(root,evidence,owner):
    value=prepare_original_runtime(root,evidence,owner)
    write_new(Path(evidence)/'runtime-preflight-binding.json',{
        'runtime_execution_sha256':sha256(Path(evidence)/'runtime-execution.json'),
        'original_preflight_sha256':sha256(Path(evidence)/'preflight/preflight.json'),
        'owned_devices':{name:row['udid'] for name,row in value['selected'].items()},
        'automatic_retry':False})
    return value

def verify_end(args,proof):
    verify_original(proof['original_inputs'])
    require(controller_observation(args.control_root)==proof['controller']
            and user_session()==proof['user_session'],
            'Runtime controller or actual login context changed')
    require(source_observation(Path(proof['root']))==read(Path(proof['evidence_root'])/'source-before.json'),
            'Source changed during actual runtime continuation')
    binding=read(Path(proof['evidence_root'])/'runtime-preflight-binding.json')
    require(binding['runtime_execution_sha256']==sha256(Path(proof['evidence_root'])/'runtime-execution.json')
            and binding['original_preflight_sha256']==sha256(Path(proof['evidence_root'])/'preflight/preflight.json'),
            'Owned runtime/preflight observation changed')

def qualified_runtime_proof(qualification):
    proof=qualification.get('runtime_execution')
    require(isinstance(proof,dict) and proof.get('schema')==SCHEMA
            and qualification.get('status')=='ACTUAL_ORIGINAL_FRAMEWORK_EXTERNAL_IMPORT_LINK_RESOURCES_PASS'
            and qualification.get('phase')=='COMPLETE'
            and proof.get('source_sha')==qualification.get('source_sha')==SOURCE
            and proof.get('compiled_owner')==qualification.get('execution_identity')
            and proof.get('compiled_control')==qualification.get('execution_control')
            and proof.get('postbuild_execution_id')==qualification.get('postbuild_execution',{}).get('execution_id')==POSTBUILD_OWNER
            and proof.get('new_framework_builds')==proof.get('new_consumer_builds')==0
            and proof.get('original_failed_execution_preserved') is True
            and proof.get('acceptance')=='PROVENANCE_ONLY_NOT_ACCEPTANCE'
            and proof.get('input_anchor_sha256')==sha256(ANCHOR),
            'Actual local runtime continuation qualification differs')
    require(proof['execution_id'].startswith('local-')
            and str(uuid.UUID(proof['execution_id'][6:]))==proof['execution_id'][6:]
            and proof['execution_id'] not in {COMPILED_OWNER,POSTBUILD_OWNER},
            'Runtime continuation must keep its separate actual identity')
    evidence=Path(proof['evidence_root']);execution=read(evidence/'execution.json')
    require(read(evidence/'runtime-execution.json')==proof
            and execution.get('status')==qualification['status'] and execution.get('phase')=='COMPLETE'
            and execution.get('runtime_execution')==proof
            and execution.get('verified_runtime_observations')==qualification.get('verified_runtime_observations')
            and len(execution.get('verified_runtime_observations',[]))==2
            and {v.get('language') for v in execution['verified_runtime_observations']}=={'en','he'}
            and all(v.get('status')=='ACTUAL_IMPORT_LINK_RESOURCE_RUNTIME_PASS' for v in execution['verified_runtime_observations'])
            and read(evidence/'source-before.json')==read(evidence/'source-after.json'),
            'Runtime receipt lacks the actual complete English/Hebrew execution')
    verify_original(proof['original_inputs'],qualification=qualification)
    require(controller_observation(Path(proof['controller']['root']))==proof['controller'],
            'Published runtime controller changed after qualification')
    return proof
