"""One actual Mac, separate checkouts. No claim of physical host independence."""
from pathlib import Path
import hashlib,json,os,subprocess,sys,uuid
from application_split_transport import (machine_identity, require, validate_contract,
    SCHEMA, REPOSITORY, write_new, observe_checkout, digest)
D=Path(__file__).resolve().parent
CONTROL=D.parents[2]
def checks(contract):
    root=Path(contract['compiler']['root'])
    return [root/'.git/HEAD', root/'Anytype.xcodeproj/project.pbxproj',
            Path(contract['compiler']['evidence'])/'source-before.json',
            Path(contract['compiler']['work'])/'producer-derived-preserved']
def assert_isolation(contract):
    import errno
    for path in checks(contract):
        try:
            with path.open('rb'):pass
        except PermissionError as exc:
            require(exc.errno in (errno.EPERM,errno.EACCES),'Unexpected access failure')
        else:raise ValueError('Compiler input readable during independent consumer: '+str(path))
    probe="import sys; f=open(sys.argv[1],'rb'); f.close()"
    result=subprocess.run([sys.executable,'-I','-B','-c',probe,str(checks(contract)[0])],capture_output=True)
    require(result.returncode!=0 and b'PermissionError' in result.stderr,'Consumer child lacks isolation')
def profile(contract):
    validate_contract(contract)
    root=Path(contract['compiler']['root'])
    # Metadata is needed to reject root aliases. The inherited process sandbox
    # denies access to source, build and evidence bytes and all writes.
    require(str(root).isascii() and all(c.isalnum() or c in '/-_.' for c in str(root)), 'Unsafe profile path')
    return '(version 1)(allow default)(deny file-read-data file-write* (subpath "'+str(root)+'"))'
def prepare(root,consumer,evidence,out):
    from release_contract import controller_observation
    from application_split_admission import control_observation
    local=json.loads((evidence/'local-execution.json').read_bytes())
    before=json.loads((evidence/'source-before.json').read_bytes())
    require(local==before['execution_identity']['local_execution']
            and local['host']==machine_identity() and local['root']==str(root)
            and local['evidence_root']==str(evidence) and not Path(local['work_root']).exists(),
            'Compiler must be a fresh source-admitted execution')
    control=controller_observation(CONTROL)
    uid='local-'+str(uuid.uuid4())
    data=dict(schema=SCHEMA,repository=REPOSITORY,configuration='Debug-Anytype',platform='iphonesimulator',
        acceptance='PROVENANCE_ONLY_NOT_ACCEPTANCE',execution_mode='isolated-single-mac-v1',
        physical_host_independence=False,
        source=dict(sha=local['source_sha'],tree=local['source_tree'],branch=local['head_branch']),
        controller={k:control[k] for k in ['sha','tree','files']},
        compiler=dict(root=str(root),work=local['work_root'],evidence=str(evidence),
                      execution_id=local['execution_id'],host=local['host']),
        consumer=dict(root=str(consumer),work=str(consumer/'build'/uid/'work'),
                      evidence=str(consumer/'build'/uid/'evidence'),execution_id=uid,host=machine_identity()))
    validate_contract(data)
    control_observation(CONTROL,data)
    for role in ('compiler','consumer'):observe_checkout(Path(data[role]['root']),data,role)
    write_new(out,data)
    print(out,digest(out),uid)
def run_consumer(args):
    from application_split_admission import contract_input
    c=contract_input()
    require(all(p.exists() for p in checks(c)), 'Compiler inputs must exist before testing isolation')
    dst=Path(c['consumer']['root'])
    os.chdir(dst)
    os.execv('/usr/bin/sandbox-exec',['sandbox-exec','-p',profile(c),sys.executable,'-B',
        str(D/'run_application_split_consumer.py'),'--root',str(dst),'--control-root',str(CONTROL),
        '--evidence',c['consumer']['evidence'],'--work',c['consumer']['work'],*args])
if __name__=='__main__':
    if sys.argv[1]=='prepare':prepare(*(Path(v).resolve() for v in sys.argv[2:]))
    elif sys.argv[1]=='consumer':run_consumer(sys.argv[2:])
    else:raise ValueError('Unknown action')

