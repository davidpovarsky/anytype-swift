#!/usr/bin/env python3
"""Causal source controls for the separately named fresh ABI builder.

Uses real isolated Git index, objects and commits. No compiler or native test.
"""
from pathlib import Path
from types import SimpleNamespace
import ast
import copy
import hashlib
import importlib.util
import json
import os
import shutil
import signal
import subprocess
import sys
import time
sys.dont_write_bytecode=True

BASE=Path('/Users/m1/builds/otzaria-fresh-abi-source-controls-20261128')
ROOT=Path('/Users/m1/builds/otzaria-wave1-sdk-20261127/source')
HEART=Path('/Users/m1/builds/otzaria-shared-agent1-20261126/anytype-formal-original-swift-abi-e973cc74/heart')
HEAD='92d5ce7b295465f1f2670e94f9f764a589586e7e'
NATIVE_HEAD='b18e6733605deb4086ee95aa4cf755404746cf51'
NATIVE_TREE='94805c1b5ac644d3ef4e12f554b9326d54286aeb'
OLD_SHA='45f0c5dcb7296319b20fecf23f7a070344a795cf4e1749660f493ab17fd958bc'
NEW_SHA='06576a83237fd41d2d1333b4baa0573b2f9dd6fa32dc8ad740faeef0a14ba691'
NEW_PATH=BASE/'build_current_import_abi.py'
MANIFEST=BASE/'FRESH_ABI_CANDIDATE_MANIFEST.json'
OUT=BASE/'attempt-1'
CAP=64*1024**2
FLOOR=2415919104
START=time.monotonic()
RESULT={'schema':'otzaria.fresh-abi-builder-source-controls/1','status':'FAIL',
        'compiler_invocations':0,'native_tests':0,'new_abi_accepted':False,
        'full_sdk_accepted':False,'editor_ui_accepted':False,'controls':[],'commands':[]}


def require(ok,message):
    if not ok:raise RuntimeError(message)


def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def allocated():
    return BASE.stat().st_blocks*512+sum(p.lstat().st_blocks*512 for p in BASE.rglob('*'))+Path(__file__).stat().st_blocks*512


def guard(extra=0,terminal=False):
    require(time.monotonic()-START<240,'Source control deadline exceeded')
    require(shutil.disk_usage('/System/Volumes/Data').free>=FLOOR,'Original live disk floor crossed')
    require(allocated()+extra<=CAP-(0 if terminal else 2*1024**2),'Source control cap exceeded')


def save(name,value):
    data=(json.dumps(value,indent=2,sort_keys=True)+'\n').encode()
    require(len(data)<=1024**2,'Terminal receipt exceeds reserve')
    guard(((len(data)+4095)//4096)*4096+16384,terminal=True)
    with (OUT/name).open('xb') as f:f.write(data)
    guard(terminal=True)


def group_absent(pgid):
    try:os.killpg(pgid,0)
    except ProcessLookupError:return True
    except PermissionError:return False
    return False


def command(argv,cwd=None,input_text=None):
    guard()
    process=subprocess.Popen(list(map(str,argv)),cwd=cwd,stdin=subprocess.PIPE if input_text is not None else subprocess.DEVNULL,
        stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,start_new_session=True)
    interrupted=False
    try:
        out,err=process.communicate(input_text,timeout=min(15,240-(time.monotonic()-START)))
    except subprocess.TimeoutExpired:
        interrupted=True
        os.killpg(process.pid,signal.SIGTERM)
        try:out,err=process.communicate(timeout=3)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid,signal.SIGKILL);out,err=process.communicate(timeout=3)
    absent=group_absent(process.pid)
    receipt={'argv':list(map(str,argv)),'cwd':str(cwd) if cwd else None,'exit':process.returncode,
             'interrupted':interrupted,'owned_group_absent':absent,'stdout':out,'stderr':err}
    RESULT['commands'].append(receipt)
    require(len(out.encode())+len(err.encode())<=1024**2,'Unexpected command output volume')
    require(not interrupted and absent and process.returncode==0,'Git control command failed or not closed')
    guard();return out.strip()


def git(root,*args):return command(['git','-C',str(root),*args])


def node_named(nodes,name):
    return next(x for x in nodes if isinstance(x,ast.Assign) and any(isinstance(y,ast.Name) and y.id==name for y in x.targets))


def gate_named(nodes,message):
    return next(x for x in nodes if isinstance(x,ast.Expr) and isinstance(x.value,ast.Call)
                and isinstance(x.value.func,ast.Name) and x.value.func.id=='require'
                and len(x.value.args)==2 and isinstance(x.value.args[1],ast.Constant) and x.value.args[1].value==message)


def compile_nodes(nodes):return compile(ast.Module(body=nodes,type_ignores=[]),str(NEW_PATH),'exec')


def expect(label,fn,reject=None):
    try:fn()
    except RuntimeError as e:
        require(reject is not None and str(e)==reject,'Unexpected source control rejection: '+label+': '+str(e))
        RESULT['controls'].append({'name':label,'status':'EXPECTED_CAUSAL_REJECTION','error':str(e)})
    else:
        require(reject is None,'Source control incorrectly admitted: '+label)
        RESULT['controls'].append({'name':label,'status':'PASS'})
    guard()


def main():
    require(not OUT.exists(),'Preserve original controls attempt')
    require(shutil.disk_usage('/System/Volumes/Data').free>=3*1024**3+CAP,'Insufficient source-control admission')
    OUT.mkdir()
    require(git(ROOT,'rev-parse','HEAD')==HEAD and not git(ROOT,'diff','--name-only','HEAD'),'SDK source differs')
    require(git(HEART,'rev-parse','HEAD')==NATIVE_HEAD and git(HEART,'write-tree')==NATIVE_TREE
            and not git(HEART,'diff','--name-only','HEAD'),'Native source differs')
    original_path=ROOT/'Tools/OriginalEditor/build_local_import_abi.py'
    require(sha(original_path)==OLD_SHA and sha(NEW_PATH)==NEW_SHA,'Original/new builder pins differ')
    manifest=json.loads(MANIFEST.read_bytes());manifest_sha=sha(MANIFEST)
    original=original_path.read_bytes();new=NEW_PATH.read_bytes()
    reversed_text=new.decode()
    for edit in reversed(manifest['edits']):
        require(reversed_text.count(edit['after'])==1,'Ambiguous new exact inverse')
        reversed_text=reversed_text.replace(edit['after'],edit['before'],1)
    expect('complete new driver inverse equals exact original',lambda:require(reversed_text.encode()==original,'inverse differs'))
    old_body=next(x for x in ast.parse(original).body if isinstance(x,ast.FunctionDef) and x.name=='execute').body
    new_body=next(x for x in ast.parse(new).body if isinstance(x,ast.FunctionDef) and x.name=='execute').body
    admission_text='Materialized original Heart source differs from qualified union'
    final_text='Original ABI source/link inputs changed'
    old_admit=compile_nodes([node_named(old_body,'native_tree'),gate_named(old_body,admission_text)])
    new_admit=compile_nodes([node_named(new_body,'native_tree'),node_named(new_body,'native_commit'),gate_named(new_body,admission_text)])
    old_stamp=compile_nodes([node_named(old_body,'marker'),node_named(old_body,'ldflags')])
    new_stamp=compile_nodes([node_named(new_body,'marker'),node_named(new_body,'ldflags')])
    final=compile_nodes([gate_named(new_body,final_text)])
    fixture=OUT/'native-git-fixture';fixture.mkdir()
    command(['git','init','-q',str(fixture)])
    common=Path(git(HEART,'rev-parse','--git-common-dir'))
    if not common.is_absolute():common=(HEART/common).resolve()
    objects=common/'objects';require(objects.is_dir(),'Actual borrowed object store absent')
    (fixture/'.git/objects/info/alternates').write_text(str(objects)+'\n')
    git(fixture,'sparse-checkout','init','--no-cone')
    git(fixture,'sparse-checkout','set','--no-cone','/go.mod')
    git(fixture,'checkout','-q','--detach',NATIVE_HEAD)
    require(git(fixture,'write-tree')==NATIVE_TREE and not git(fixture,'diff','--name-only'),'Fixture is not exact native source')
    tracked=fixture/'go.mod';tracked_original=tracked.read_bytes()
    link_dir=fixture/'deps/libs';link_dir.mkdir(parents=True)
    link=link_dir/'source-control-link-input.txt';link.write_text('isolated control fixture; no compiler input claim\n')
    helper_path=ROOT/'Tools/OriginalEditor/ImportRPC/build_original_import_abi.py'
    helper_bytes=helper_path.read_bytes();helper_sha=sha(helper_path)
    require(helper_bytes==subprocess.check_output(['git','-C',str(ROOT),'show',
        'HEAD:Tools/OriginalEditor/ImportRPC/build_original_import_abi.py'],timeout=15),'Original inventory helper differs')
    spec=importlib.util.spec_from_file_location('original_source_inventory_for_controls',helper_path)
    helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    native={'native_source_tree':NATIVE_TREE,'native_source_commit':NATIVE_HEAD}
    namespace={'native':native,'heart':fixture,'git':git,'require':require,'original':helper,
               'link_inputs':helper.source_inventory(fixture,['deps/libs'])}
    expect('actual b18 commit/tree and clean Git index admitted',lambda:exec(new_admit,namespace))
    expect('old driver embeds wrong native commit on exact b18 source',
        lambda:(exec(old_stamp,namespace),require('GitCommit='+NATIVE_HEAD in namespace['ldflags'],'stale embedded native commit')),
        'stale embedded native commit')
    expect('new driver embeds observed exact native commit',
        lambda:(exec(new_stamp,namespace),require(namespace['ldflags'].endswith('GitCommit='+NATIVE_HEAD),'actual native commit missing')))
    expected='-X github.com/anyproto/anytype-heart/util/vcs.GitSummary=otzaria-original-import-rpc-'+NATIVE_TREE+' -X github.com/anyproto/anytype-heart/util/vcs.GitCommit='+NATIVE_HEAD
    require(namespace['ldflags']==expected,'Other link flags changed')
    expect('unchanged actual native source and links close',lambda:exec(final,namespace))
    wrong=copy.deepcopy(native);wrong['native_source_commit']='0'*40
    expect('wrong qualified native commit refused',lambda:exec(new_admit,dict(namespace,native=wrong)),admission_text)
    wrong=copy.deepcopy(native);wrong['native_source_tree']='0'*40
    expect('wrong qualified native tree refused',lambda:exec(new_admit,dict(namespace,native=wrong)),admission_text)
    tracked.write_bytes(tracked_original+b'\n// owned source integrity negative\n')
    expect('actual unstaged native source change refused',lambda:exec(new_admit,namespace),admission_text)
    git(fixture,'add','go.mod')
    wrong_tree=git(fixture,'write-tree');require(wrong_tree!=NATIVE_TREE,'Negative index tree did not change')
    expect('actual changed Git index tree refused',lambda:exec(new_admit,namespace),admission_text)
    git(fixture,'reset','-q',NATIVE_HEAD,'--','go.mod');tracked.write_bytes(tracked_original)
    commit=command(['git','-C',str(fixture),'-c','user.name=Otzaria source control',
        '-c','user.email=otzaria-source-control@invalid','commit-tree',NATIVE_TREE,'-p',NATIVE_HEAD],
        input_text='Owned same-tree changed-HEAD control; never product source\n')
    require(len(commit)==40 and commit!=NATIVE_HEAD,'Failed to create actual same-tree Git commit')
    git(fixture,'update-ref','HEAD',commit)
    expect('old tree-only admission accepts actual wrong commit',lambda:exec(old_admit,namespace))
    expect('new admission rejects actual same-tree wrong commit',lambda:exec(new_admit,namespace),admission_text)
    # Restore the captured value from successful admission; a later HEAD change
    # cannot become a newly captured acceptable producer at the final gate.
    namespace['native_commit']=NATIVE_HEAD
    expect('final gate rejects actual changed HEAD with unchanged tree',lambda:exec(final,namespace),final_text)
    git(fixture,'update-ref','HEAD',NATIVE_HEAD)
    exec(new_admit,namespace)
    old_link=link.read_bytes();link.write_bytes(old_link+b'changed link bytes\n')
    expect('unchanged final link-input guard remains effective',lambda:exec(final,namespace),final_text)
    link.write_bytes(old_link)
    expect('restored exact source and links close successfully',lambda:exec(final,namespace))
    require(sha(original_path)==OLD_SHA and sha(NEW_PATH)==NEW_SHA and sha(MANIFEST)==manifest_sha
            and sha(helper_path)==helper_sha,'Source inputs changed during controls')
    require(git(ROOT,'rev-parse','HEAD')==HEAD and not git(ROOT,'diff','--name-only','HEAD'),'Canonical SDK source changed')
    require(git(HEART,'rev-parse','HEAD')==NATIVE_HEAD and git(HEART,'write-tree')==NATIVE_TREE
            and not git(HEART,'diff','--name-only','HEAD'),'Original native source changed')
    require(git(fixture,'rev-parse','HEAD')==NATIVE_HEAD and git(fixture,'write-tree')==NATIVE_TREE
            and not git(fixture,'diff','--name-only'),'Owned fixture not restored')
    require(len(RESULT['controls'])==14,'Unexpected control membership')
    RESULT.update(status='PASS_FRESH_ABI_SOURCE_CONTROLS_ONLY',controls_count=len(RESULT['controls']),
        original_driver_sha256=OLD_SHA,new_driver_sha256=NEW_SHA,current_sdk_source=HEAD,
        actual_native_commit=NATIVE_HEAD,actual_native_tree=NATIVE_TREE,
        original_inventory_helper_sha256=helper_sha,real_wrong_commit=commit,real_wrong_index_tree=wrong_tree,
        fixture_link_scope='Owned tiny link inventory fixture only; no original/native binary qualification.',
        source_manifest_sha256=manifest_sha,elapsed_seconds=time.monotonic()-START,
        allocated_before_terminal=allocated())
    save('RESULT.json',RESULT)
    save('FINAL_STATUS.json',{'status':RESULT['status'],'result_sha256':sha(OUT/'RESULT.json'),
        'all_commands_closed':all(x['owned_group_absent'] and not x['interrupted'] and x['exit']==0 for x in RESULT['commands']),
        'budget_bytes':CAP,'allocated_bytes':allocated(),'actual_free_bytes':shutil.disk_usage('/System/Volumes/Data').free})
    guard(terminal=True)
    print(json.dumps({'status':RESULT['status'],'controls':len(RESULT['controls']),
        'RESULT':str(OUT/'RESULT.json'),'result_sha256':sha(OUT/'RESULT.json'),
        'FINAL_STATUS':str(OUT/'FINAL_STATUS.json'),'final_sha256':sha(OUT/'FINAL_STATUS.json'),
        'allocated_bytes':allocated()}))


if __name__=='__main__':
    try:main()
    except Exception as error:
        RESULT.update(status='FAIL',error_type=type(error).__name__,error=str(error),elapsed_seconds=time.monotonic()-START)
        if OUT.exists() and not (OUT/'RESULT.json').exists():
            try:save('RESULT.json',RESULT)
            except Exception as terminal_error:print(json.dumps({'terminal_receipt_error':str(terminal_error)}))
        print(json.dumps({'status':'FAIL','error':str(error),'controls_completed':len(RESULT['controls'])}));raise
