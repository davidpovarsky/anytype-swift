"""Two explicit closed failures retained by the native-seal continuation."""
import importlib.util,json,stat
from pathlib import Path
from application_framework_profile import sha256
from application_framework_products import inventory
from release_contract import controller_observation
from pbx_source import require
PIN=Path(__file__).with_name('postbuild02-closed-inputs.json')
SOURCE='f34d0ffecf613c1219ac5bab00ae2bde2ca03507'
CONTROL='f457074bee12f15ea805306ba04a7a4909ca7f1b'
EXECUTION='local-87cbfb06-d6fc-4157-9d8d-197f74a6874c'
def validate_failure(record,execution,postbuild):
    require(record.get('schema')=='otzaria.original-editor.closed-postbuild-predecessor/1'
            and record.get('source_sha')==SOURCE and record.get('execution_id')==EXECUTION
            and record.get('controller',{}).get('sha')==CONTROL
            and record.get('status')=='FAIL'
            and record.get('error')=='Actual command failed: framework-signature-34'
            and execution.get('status')=='FAIL' and execution.get('finished_at')
            and execution.get('phase')=='CONTINUATION_ORIGINAL_COMPILED_OUTPUTS'
            and execution.get('error_type')=='ValueError'
            and execution.get('error')==record['error']
            and execution.get('source_sha')==SOURCE
            and execution.get('current_framework_builds')==0
            and execution.get('original_framework_build')=='PASS'
            and execution.get('external_consumer_build')=='NOT_RUN'
            and execution.get('verified_runtime_observations')==[]
            and execution.get('execution_identity')==record['compiled_owner']
            and execution.get('execution_control')==record['compiled_control']
            and postbuild==execution.get('postbuild_execution')
            and postbuild.get('execution_id')==EXECUTION
            and postbuild.get('controller')==record['controller']
            and postbuild.get('anchor_sha256')==record['original_inputs_sha256']
            and postbuild.get('compiled_owner')==record['compiled_owner']
            and postbuild.get('compiled_control')==record['compiled_control']
            and postbuild.get('predecessor')==record.get('previous_predecessor')
            and record.get('previous_predecessor',{}).get('execution_id')=='local-412f612d-feca-49f3-9c06-018317a6efb9'
            and record['previous_predecessor']['controller']['sha']=='45c2f50e10775ba89a76c0c04a4e9505f78509ce',
            'Different or unclosed original signing-preflight failure')
def verify_predecessor(root,work,*,preserved_export=False):
    root,work=Path(root),Path(work)
    record=json.loads(PIN.read_bytes())
    require(record['root']==str(root) and record['work_root']==str(work)
            and work.resolve(strict=True)==work,'Predecessor physical ownership differs')
    for name,row in record['original_files'].items():
        p=Path(name)
        require(p.is_file() and not p.is_symlink() and p.resolve(strict=True)==p,
                'Missing or aliased closed predecessor evidence')
        st=p.stat()
        require({'bytes':st.st_size,'sha256':sha256(p),'mtime_ns':st.st_mtime_ns,
                 'inode':st.st_ino,'mode':stat.S_IMODE(st.st_mode)}==row,
                'Original closed predecessor bytes or metadata changed')
    e=Path(record['evidence_root']);execution=json.loads((e/'execution.json').read_bytes())
    postbuild=json.loads((e/'postbuild-execution.json').read_bytes())
    validate_failure(record,execution,postbuild)
    require(record['source_before_sha256']==record['source_after_sha256']
            and sha256(e/'source-before.json')==record['source_before_sha256']
            and sha256(e/'execution.json')==record['execution_sha256']
            and sha256(e/'postbuild-execution.json')==record['postbuild_execution_sha256']
            and controller_observation(Path(record['controller']['root']))==record['controller'],
            'Closed predecessor source or actual controller changed')
    # Execute the unchanged, hash-bound N2 verifier for the earlier E3 failure.
    old_root=Path(record['controller']['root'])
    old_module=old_root/'Tools/OriginalEditor/ApplicationRelease/application_postbuild_predecessor.py'
    spec=importlib.util.spec_from_file_location('original_f457_predecessor',old_module)
    require(spec is not None and spec.loader is not None,'Missing original predecessor verifier')
    previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous)
    require(previous.verify_predecessor(root,work,preserved_export=True)==record['previous_predecessor'],
            'Earlier closed E3 failure or preserved export changed')
    name='distribution-postbuild02-partial-preserved' if preserved_export else 'distribution'
    partial=work/name
    require(partial.is_dir() and not partial.is_symlink() and partial.resolve(strict=True)==partial
            and inventory(partial)==record['partial_export_files'],
            'Actual failed signing export differs from its immutable observation')
    return record
