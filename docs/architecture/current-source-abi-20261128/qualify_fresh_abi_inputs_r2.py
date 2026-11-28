#!/usr/bin/env python3
"""Read-only closure of the retained R1 intake, with actual Xcode link identity.

All R1 bytes and its failure remain unchanged. New writes are limited to R2
receipts. No compiler, generator or native test is dispatched.
"""
from pathlib import Path, PurePosixPath
import ast
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tarfile
import time
sys.dont_write_bytecode = True

BASE = Path('/Users/m1/builds/otzaria-fresh-abi-proof-intake-20261128')
OUT = BASE / 'qualification-r2'
OLD_RUNNER = Path('/Users/m1/builds/otzaria-fresh-abi-proof-intake-runner-20261128.py')
OLD_RUNNER_SHA = 'e12e33ce725ab1b263b0a4b8d4442deafe3babf343bb3576a0712cc928b96e74'
OLD_RESULT_SHA = '534bfb4ab7c2b36ac658eef0569f7789ea6a60dc7a1bf5f2063787076139dffe'
HEAD = '92d5ce7b295465f1f2670e94f9f764a589586e7e'
ROOT = Path('/Users/m1/builds/otzaria-wave1-sdk-20261127/source')
OLD = Path('/Users/m1/builds/otzaria-shared-agent1-20261126')
B10 = OLD / 'anytype-formal-original-swift-abi-b10eee28'
NATIVE = B10 / 'native-regression-3ed-exact-evidence'
HEART = OLD / 'anytype-formal-original-swift-abi-e973cc74/heart'
COMMIT = 'b18e6733605deb4086ee95aa4cf755404746cf51'
TREE = '94805c1b5ac644d3ef4e12f554b9326d54286aeb'
CAP = 96 * 1024**2
RESERVE = 2 * 1024**2
FLOOR = 2415919104
START = time.monotonic()
RESULT = {'schema': 'otzaria.fresh-abi-retained-input-readback/2', 'status': 'FAIL',
          'compiler_invocations': 0, 'generator_invocations': 0, 'native_tests': 0,
          'new_abi_accepted': False, 'full_sdk_accepted': False, 'editor_ui_accepted': False,
          'historical_missing_receipts_replaced': False, 'budget_bytes': CAP,
          'terminal_reserve_bytes': RESERVE, 'original_live_floor_bytes': FLOOR,
          'deadline_seconds': 240}


def require(ok, message):
    if not ok: raise RuntimeError(message)


def sha(p):
    with Path(p).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()


def row(p, name=None):
    require(p.is_file() and not p.is_symlink() and p.resolve() == p, 'Noncanonical file: ' + str(p))
    before = p.stat()
    result = {'path': str(p) if name is None else name, 'bytes': before.st_size, 'sha256': sha(p)}
    after = p.stat()
    require((before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns),
            'File changed during read')
    return result


def git(root,*args):
    return subprocess.check_output(['git','-C',str(root),*args],text=True,timeout=15).strip()


def allocated():
    total = BASE.stat().st_blocks*512 + OLD_RUNNER.stat().st_blocks*512 + Path(__file__).stat().st_blocks*512
    for p in BASE.rglob('*'):
        require(not p.is_symlink(), 'Aliased intake path')
        total += p.stat().st_blocks*512
    return total


def guard(extra=0, terminal=False):
    require(time.monotonic()-START < 240, 'Readback deadline exceeded')
    require(shutil.disk_usage('/System/Volumes/Data').free >= FLOOR, 'Original disk floor crossed')
    require(allocated()+extra <= (CAP if terminal else CAP-RESERVE), 'Combined96MiB cap exceeded')


def save(name,value):
    data=(json.dumps(value,indent=2,sort_keys=True)+'\n').encode()
    require(len(data)<=RESERVE//2, 'Terminal receipt exceeds reserve')
    guard(((len(data)+4095)//4096)*4096+16384,terminal=True)
    with (OUT/name).open('xb') as f: f.write(data)
    guard(terminal=True)


def snapshot():
    return [row(p,p.relative_to(BASE).as_posix()) for p in sorted(BASE.rglob('*'))
            if p.is_file() and not p.is_relative_to(OUT)]


def actual_source():
    require(git(ROOT,'rev-parse','HEAD')==HEAD and not git(ROOT,'diff','--name-only','HEAD'), 'SDK source differs')
    require(git(HEART,'rev-parse','HEAD')==COMMIT and git(HEART,'write-tree')==TREE
            and not git(HEART,'diff','--name-only','HEAD'), 'Native source differs')


def main():
    require(not OUT.exists(), 'Preserve existing R2 receipt')
    require(sha(OLD_RUNNER)==OLD_RUNNER_SHA and sha(BASE/'RESULT.json')==OLD_RESULT_SHA,
            'Original intake failure identity differs')
    actual_source(); guard()
    original_files=snapshot()
    require(len(original_files)==105, 'Original intake membership differs')
    original_result=json.loads((BASE/'RESULT.json').read_bytes())
    require(original_result['status']=='FAIL' and original_result['error']=='Original compiler driver link changed',
            'Original failure reason differs')
    OUT.mkdir(); guard()
    selected_counts=[]
    for archive in original_result['archives']:
        p=Path(archive['path']); require(row(p)==archive,'Original archive identity differs')
        matched=[]
        with tarfile.open(p,'r:gz') as tar:
            for member in tar:
                if not member.isfile(): continue
                if p.name.startswith('abi-8ae') and any(member.name.startswith('source/build/ABI-Evidence/'+x)
                                                      for x in ('historical/','fresh-swift/')):
                    target=BASE/'proofs'/member.name[len('source/build/ABI-Evidence/'):]
                elif p.name.startswith('anytype-b10') and member.name.startswith('native-regression-3ed-exact-evidence/'):
                    target=BASE/'native-raw'/member.name[len('native-regression-3ed-exact-evidence/'):]
                elif p.name.startswith('anytype-b10') and member.name in {
                    'source/build/ABI-Candidate-Evidence/'+x+'.json' for x in
                    ('generation_qualification','changed_swift_qualification','final_native_rpc_union')}:
                    target=BASE/'proofs'/PurePosixPath(member.name).name
                elif p.name.startswith('anytype-b10') and member.name=='source/build/ABI-Candidate-Evidence/ABI_INPUT.json':
                    target=BASE/'original-b10-ABI_INPUT.json'
                else: continue
                require(target.is_relative_to(BASE) and '..' not in PurePosixPath(member.name).parts,
                        'Noncanonical selected archive member')
                require(member.name not in matched,'Repeated selected archive member')
                matched.append(member.name)
                digest=hashlib.sha256(); total=0
                with tar.extractfile(member) as stream:
                    while data:=stream.read(1024*1024):
                        digest.update(data);total+=len(data)
                observed=row(target)
                require(total==member.size==observed['bytes'] and digest.hexdigest()==observed['sha256'],
                        'Original archived proof bytes differ')
                guard()
        selected_counts.append(len(matched))
        require(row(p)==archive,'Original archive changed during readback')
    require(selected_counts==[35,60], 'Original archived closure membership differs')
    sys.path.insert(0,str(ROOT/'Tools/OriginalEditor'))
    source_pins={}
    for p in sorted((BASE/'original-qualifiers').glob('*.py')):
        actual=(B10/p.name) if p.name=='assemble-formal-page-lifetime-abi-input.py' else ROOT/'Tools/OriginalEditor'/p.name
        require(p.read_bytes()==actual.read_bytes(),'Original qualifier snapshot differs')
        if p.name!='assemble-formal-page-lifetime-abi-input.py':
            require(actual.read_bytes()==subprocess.check_output(['git','-C',str(ROOT),'show',
                    'HEAD:Tools/OriginalEditor/'+p.name],timeout=15),'Qualifier committed source differs')
        source_pins[str(actual)]=row(actual)
    from fresh_swift_input import qualify
    from import_abi_input import exact_file
    abi=json.loads((BASE/'original-b10-ABI_INPUT.json').read_bytes())
    proof=BASE/'proofs'
    qualified=qualify(proof,abi['historical_receipts'],abi['fresh_changed_swift'],exact_file)
    for name,value in qualified.items():
        require(json.loads(exact_file(proof,abi['qualification_receipts'][name]).read_bytes())==value,
                'Original Swift/generation normalized body differs')
    native=json.loads(exact_file(proof,abi['qualification_receipts']['final_native_rpc_union']).read_bytes())
    require(native==abi['native_qualification'],'Native qualification body differs')
    assembler=BASE/'original-qualifiers/assemble-formal-page-lifetime-abi-input.py'
    parsed=ast.parse(assembler.read_bytes());segment=[];collect=False
    for node in parsed.body:
        if isinstance(node,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='raw' for x in node.targets):collect=True
        if collect and isinstance(node,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='wrapper' for x in node.targets):break
        if collect:segment.append(node)
    require(len(segment)>10,'Original native admission missing')
    ns={'raw_native':NATIVE,'native_source':COMMIT,'native_tree':TREE,
        'read':lambda p:json.loads(p.read_bytes()),'exact_file':exact_file}
    exec(compile(ast.Module(body=segment,type_ignores=[]),str(assembler),'exec'),ns)
    require(ns['counts']==native['counts'] and sum(x['passes'] for x in ns['counts'].values())==66,
            'Native66 counts differ')
    commands=ns['native_commands'];require(len({x['label'] for x in commands})==18,'Native command membership differs')
    prior_cases=json.loads((BASE/'ORIGINAL_NATIVE_CASE_READBACK.json').read_bytes())
    require(prior_cases['counts']==ns['counts'],'Native case readback changed')
    require(prior_cases['actual_cases']=={x['label']:x['matches'] for x in ns['raw']['outcomes']},
            'Native case names differ from exact original raw result')
    for command in commands:
        for kind in ('stdout','stderr'):
            raw=exact_file(BASE/'native-raw',command[kind+'_row'])
            require(raw.read_bytes()==exact_file(NATIVE,command[kind+'_row']).read_bytes(),'Retained native stream differs')
        expected=dict(command,command=command['argv'],stdout=command['stdout_row'],stderr=command['stderr_row'])
        require(json.loads((BASE/'native-raw'/(command['label']+'.command.json')).read_bytes())==expected,
                'Native per-command receipt differs')
        if command['label'] not in prior_cases['actual_cases']:continue
        terminals={}
        with (BASE/'native-raw'/command['stdout']).open() as stream:
            for line in stream:
                try:event=json.loads(line)
                except ValueError:continue
                if event.get('Test') and event.get('Action') in ('pass','fail','skip'):
                    terminals.setdefault(event['Test'],[]).append(event['Action'])
        require(terminals and all(x==['pass'] for x in terminals.values()) and
                sorted(terminals)==prior_cases['actual_cases'][command['label']], 'Native actual case terminals differ')
    require(sha(NATIVE/'RESULT.json')==native['raw_result_sha256'] and sha(NATIVE/'COMMANDS.json')==native['raw_commands_sha256'],
            'Original native identity differs')
    plan=BASE/'native-plan-current.exact-reconstruction.json'
    require(sha(plan)==native['execution_manifest_sha256'],'Original native plan exact reconstruction changed')
    ns.update({'native_plan':plan,'qualification_source':native['source_sha'],'sha':sha,'proofs':{}})
    node=next(x for x in parsed.body if isinstance(x,ast.Assign) and any(isinstance(y,ast.Subscript)
              and isinstance(y.value,ast.Name) and y.value.id=='proofs' for y in x.targets))
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(assembler),'exec'),ns)
    require(ns['proofs']['final_native_rpc_union']==native,'Exact original normalization differs')
    # The actual Xcode swiftc link targets swift-frontend; hash the regular target
    # and preserve both link and inode identity across the observation.
    swift=Path('/Applications/Xcode.app/Contents/Developer/Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc')
    link_before=(swift.lstat().st_ino,swift.lstat().st_mtime_ns,os.readlink(swift))
    require(swift.is_symlink() and link_before[2]=='swift-frontend','Actual Xcode compiler link changed')
    swift_target=swift.resolve();actual=row(swift_target);expected=qualified['changed_swift_qualification']['actual_compiler_context']['compiler_driver']
    require(actual['bytes']==expected['bytes'] and actual['sha256']==expected['sha256'], 'Original Swift compiler bytes differ')
    require(link_before==(swift.lstat().st_ino,swift.lstat().st_mtime_ns,os.readlink(swift)), 'Compiler link changed during read')
    go=Path('/Users/m1/toolchains/go1.26.5/bin/go');actual_go=row(go);expected_go=qualified['generation_qualification']['go_compiler_driver']
    require(actual_go['bytes']==expected_go['bytes'] and actual_go['sha256']==expected_go['sha256'], 'Original Go compiler bytes differ')
    for p,before in source_pins.items():require(row(Path(p))==before,'Original qualifier changed during readback')
    actual_source()
    require(snapshot()==original_files,'Original R1 intake changed')
    RESULT.update(status='PASS_EXACT_RETAINED_INPUT_CLOSURE_ONLY',original_generation_swift_files=35,
        original_native_files=56,original_native_streams=36,original_native_commands=18,original_native_cases=66,
        current_sdk_source=HEAD,native_source=COMMIT,native_tree=TREE,source_pins=source_pins,
        preserved_failure=row(BASE/'RESULT.json'),original_runner=row(OLD_RUNNER),original_archives=original_result['archives'],
        compiler_link={'path':str(swift),'target':link_before[2],'inode':str(link_before[0]),'mtime_ns':str(link_before[1])},
        actual_swift_compiler=actual,actual_go_compiler=actual_go,elapsed_seconds=time.monotonic()-START,
        allocated_before_terminal=allocated())
    save('RAW_MANIFEST.json',{'schema':'otzaria.retained-proof-readback-manifest/1','files':original_files})
    RESULT['raw_manifest']=row(OUT/'RAW_MANIFEST.json')
    save('RESULT.json',RESULT);guard(terminal=True)
    require(snapshot()==original_files,'Original intake changed after terminal write')
    guard(terminal=True)
    print(json.dumps({'status':RESULT['status'],'result':row(OUT/'RESULT.json'),
        'raw_manifest':row(OUT/'RAW_MANIFEST.json'),'allocated_bytes':allocated(),
        'actual_free_bytes':shutil.disk_usage('/System/Volumes/Data').free}))


if __name__=='__main__':
    try:main()
    except Exception as error:
        RESULT.update(status='FAIL',error_type=type(error).__name__,error=str(error),elapsed_seconds=time.monotonic()-START)
        if OUT.exists() and not (OUT/'RESULT.json').exists():
            try:save('RESULT.json',RESULT)
            except Exception as terminal_error:print(json.dumps({'terminal_receipt_error':str(terminal_error)}))
        print(json.dumps(RESULT));raise
