#!/usr/bin/env python3
"""Real Git controls for the exact source successor; no SDK/runtime credit."""
import argparse
import copy
import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'Tools/OriginalEditor'))
import wave1_source
import wave3_pasteboard_source as successor
import native_files_source

CAP = 64 * 1024 * 1024
WORK_CAP = CAP - 2 * 1024 * 1024
LIVE_FLOOR = 2415919104
started = time.monotonic()
output = None
commands = []
results = []


def usage():
    if output is None or not output.exists(): return 0
    seen = set(); total = 0
    for p in [output, *output.rglob('*')]:
        s = p.lstat(); identity = (s.st_dev, s.st_ino)
        if identity not in seen: total += s.st_blocks * 512; seen.add(identity)
    return total


def guard(terminal=False):
    assert time.monotonic()-started < 240, 'source controls deadline'
    stat = os.statvfs('/System/Volumes/Data')
    assert stat.f_bavail*stat.f_frsize >= LIVE_FLOOR, 'original component live floor'
    assert usage() < (CAP if terminal else WORK_CAP), 'separate64MiB source-control output cap with terminal reserve'


def run(*args, cwd=None, input=None):
    guard()
    p = subprocess.run(list(args), cwd=cwd, input=input, capture_output=True,
                       text=True, timeout=min(60,max(0.1,240-(time.monotonic()-started))))
    assert len(p.stdout.encode())+len(p.stderr.encode()) < 1024*1024
    commands.append({'argv':list(args),'cwd':str(cwd) if cwd else None,'exit':p.returncode,
                     'stdout':p.stdout,'stderr':p.stderr})
    p.check_returncode()
    guard()
    return p.stdout.strip()


def rejects(name, operation, message):
    guard()
    try:
        initial_head = run('git','-C',str(ROOT),'rev-parse','HEAD')
        assert not run('git','-C',str(ROOT),'status','--porcelain','--untracked-files=all')
        pinned_paths = ['Tools/OriginalEditor/wave1_source.py',wave1_source.RELATIVE,
                        'Tools/OriginalEditor/wave3_pasteboard_source.py',successor.SUCCESSOR_RELATIVE,
                        'Tools/OriginalEditor/native_files_source.py','Tools/OriginalEditor/framework_profile.json',
                        'Tools/OriginalEditor/Wave3/run_source_integrity_controls.py']
        source_hashes = {name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in pinned_paths}
        operation()
    except ValueError as error:
        assert message in str(error), (name,str(error))
        results.append({'control':name,'status':'PASS_REJECTED','actualError':str(error)})
    else:
        raise AssertionError('Unreviewed source was admitted: '+name)


def main():
    global output
    parser = argparse.ArgumentParser()
    parser.add_argument('--output',required=True)
    args = parser.parse_args()
    output = Path(args.output)
    assert output.is_absolute() and not output.exists() and not output.is_symlink()
    assert output.parent.resolve() == output.parent
    stat = os.statvfs('/System/Volumes/Data')
    assert stat.f_bavail*stat.f_frsize >= 3221225472+CAP
    output.mkdir(mode=0o750)
    result = {'schema':'anytype.wave3-pasteboard-source-integrity-controls/1',
              'status':'RUNNING','started':datetime.datetime.now(datetime.timezone.utc).isoformat(),
              'compilerRuns':0,'nativeRuns':0,'sdkAcceptanceGranted':False}
    try:
        profile = json.loads((ROOT/'Tools/OriginalEditor/framework_profile.json').read_text())
        wave1_binding = profile['wave1_product_source_adoption']
        binding = profile['wave3_pasteboard_source_adoption']
        document = json.loads((ROOT/successor.SUCCESSOR_RELATIVE).read_text())
        baseline, current = successor.observe(ROOT,wave1_binding,binding)
        assert baseline['reviewed_source'] == wave1_source.REVIEWED
        assert current['reviewed_source'] == successor.SUCCESSOR_SOURCE
        assert current['native_acceptance_reused_by_this_document'] is False
        results.append({'control':'exact_real_committed_d609_successor','status':'PASS'})
        historical = {p:run('git','-C',str(ROOT),'rev-parse',native_files_source.BASE+':'+p) for p in wave1_source.PRODUCTS}
        combined = native_files_source.observe(ROOT,profile,historical)
        assert combined['reviewed_product_trees'] == current['reviewed_product_trees']
        assert combined['wave1_product']['reviewed_source'] == wave1_source.REVIEWED
        assert combined['wave3_pasteboard_product'] == current
        assert successor.EXACT_FILE['path'] in combined['all_changed_paths']
        results.append({'control':'real_native_file_source_chain_carries_exact_successor','status':'PASS'})
        rejects('historical_wave1_validator_still_refuses_new_product',
                lambda:wave1_source.observe(ROOT,wave1_binding),
                'Current product tree differs from the exact Wave 1 continuation')
        no_binding = copy.deepcopy(profile); no_binding.pop('wave3_pasteboard_source_adoption')
        rejects('absent_successor_binding_keeps_original_gate',
                lambda:native_files_source.observe(ROOT,no_binding,historical),
                'Current product tree differs from the exact Wave 1 continuation')
        for key,value in [('schema','unreviewed/9'),('base_source','0'*40),
                          ('immediate_parent','0'*40),('reviewed_source','0'*40),
                          ('scope','RUNTIME_ACCEPTED'),('native_acceptance_reused_by_this_document',True)]:
            changed = copy.deepcopy(document); changed[key] = value
            rejects('wrong_document_'+key,lambda changed=changed:successor.validate_successor_document(changed,binding),
                    'source identity or acceptance scope differs')
        for key in ('before_blob','after_blob','before_sha256','after_sha256'):
            changed = copy.deepcopy(document); changed['files'][0][key] = '0'*len(changed['files'][0][key])
            rejects('wrong_exact_'+key,lambda changed=changed:successor.validate_successor_document(changed,binding),
                    'exact tree or file closure differs')
        changed = copy.deepcopy(document); changed['base_product_trees'].pop('Modules')
        rejects('omitted_base_product_tree',lambda:successor.validate_successor_document(changed,binding),
                'exact tree or file closure differs')
        changed = copy.deepcopy(document); changed['files'].append(copy.deepcopy(changed['files'][0]))
        rejects('additional_product_delta',lambda:successor.validate_successor_document(changed,binding),
                'exact tree or file closure differs')
        changed_binding = dict(binding,sha256='0'*64)
        rejects('wrong_registered_document_digest',lambda:successor.observe(ROOT,wave1_binding,changed_binding),
                'Unreviewed exact Wave 3 successor binding')
        fixture = output/'fixture'
        # A transport clone can repack this shallow source. A private repository
        # with read-only alternates uses its exact existing objects without fetch.
        run('git','init','--initial-branch=source-integrity-controls',str(fixture))
        objects = Path(run('git','-C',str(ROOT),'rev-parse','--git-path','objects'))
        if not objects.is_absolute(): objects = ROOT/objects
        objects = objects.resolve(strict=True)
        assert objects.is_dir() and '\n' not in str(objects)
        (fixture/'.git/objects/info/alternates').write_text(str(objects)+'\n')
        shallow = Path(run('git','-C',str(ROOT),'rev-parse','--git-path','shallow'))
        if not shallow.is_absolute(): shallow = ROOT/shallow
        if shallow.exists(): (fixture/'.git/shallow').write_bytes(shallow.read_bytes())
        run('git','-C',str(fixture),'update-ref','refs/heads/source-integrity-controls',initial_head,'0'*40)
        run('git','-C',str(fixture),'sparse-checkout','init','--no-cone')
        paths = ['/Tools/OriginalEditor/','/OriginalEditorFramework/'] + ['/'+name for name in wave1_source.FILES]
        paths.append('/'+successor.EXACT_FILE['path'])
        run('git','-C',str(fixture),'sparse-checkout','set','--no-cone','--stdin',input='\n'.join(paths)+'\n')
        run('git','-C',str(fixture),'read-tree','-mu','HEAD')
        assert not run('git','-C',str(fixture),'status','--porcelain','--untracked-files=all')
        successor.observe(fixture,wave1_binding,binding)
        results.append({'control':'real_sparse_git_fixture_preserves_exact_product_objects','status':'PASS'})
        source = fixture/successor.EXACT_FILE['path']; original = source.read_bytes()
        source.write_bytes(original+b'\n// unreviewed working change\n')
        rejects('uncommitted_pasteboard_bytes',lambda:successor.observe(fixture,wave1_binding,binding),
                'Uncommitted or additional Wave 3 product source')
        source.write_bytes(original)
        additional = fixture/'OriginalEditorFramework/Unreviewed.swift'
        additional.write_text('struct Unreviewed {}\n')
        rejects('additional_untracked_product_file',lambda:successor.observe(fixture,wave1_binding,binding),
                'Uncommitted or additional Wave 3 product source')
        additional.unlink()
        path = fixture/successor.SUCCESSOR_RELATIVE; original_doc = path.read_bytes()
        path.write_bytes(original_doc+b' ')
        rejects('rewritten_successor_document',lambda:successor.observe(fixture,wave1_binding,binding),
                'Committed Wave 3 source adoption differs')
        path.write_bytes(original_doc)
        historical_validator = fixture/'Tools/OriginalEditor/wave1_source.py'
        validator_bytes = historical_validator.read_bytes()
        historical_validator.write_bytes(validator_bytes+b'\n# changed historical validator\n')
        rejects('modified_historical_validator',lambda:successor.observe(fixture,wave1_binding,binding),
                'Historical Wave 1 validator or document changed')
        historical_validator.write_bytes(validator_bytes)
        historical_doc = fixture/wave1_source.RELATIVE; old_doc = historical_doc.read_bytes()
        historical_doc.write_bytes(old_doc+b' ')
        rejects('modified_historical_document',lambda:successor.observe(fixture,wave1_binding,binding),
                'Historical Wave 1 validator or document changed')
        historical_doc.write_bytes(old_doc)
        successor.observe(fixture,wave1_binding,binding)
        source.write_bytes(original+b'\n// unreviewed committed change\n')
        run('git','-C',str(fixture),'add','--',successor.EXACT_FILE['path'])
        run('git','-C',str(fixture),'-c','user.name=Source Integrity Test',
            '-c','user.email=source-control@example.invalid','-c','gc.auto=0',
            'commit','-m','Preserved negative source-integrity fixture')
        wrong_head = run('git','-C',str(fixture),'rev-parse','HEAD')
        rejects('different_committed_product_tree',lambda:successor.observe(fixture,wave1_binding,binding),
                'Current product tree differs from the exact Wave 3 successor')
        run('git','-C',str(fixture),'branch','negative-wrong-product-tree',wrong_head)
        good_tree = run('git','-C',str(ROOT),'rev-parse',initial_head+'^{tree}')
        unrelated_head = run('git','-C',str(fixture),'-c','user.name=Source Integrity Test',
                             '-c','user.email=source-control@example.invalid','commit-tree',good_tree,
                             '-p',wave1_source.REVIEWED,input='Preserved wrong ancestry source-integrity fixture\n')
        run('git','-C',str(fixture),'branch','negative-wrong-source-ancestry',unrelated_head)
        run('git','-C',str(fixture),'switch','negative-wrong-source-ancestry')
        try:
            successor.observe(fixture,wave1_binding,binding)
        except subprocess.CalledProcessError as error:
            assert error.returncode == 1 and error.cmd == ['git','-C',str(fixture),'merge-base',
                                                          '--is-ancestor',successor.SUCCESSOR_SOURCE,'HEAD']
            results.append({'control':'correct_product_tree_wrong_actual_source_ancestry',
                            'status':'PASS_REJECTED','actualExit':error.returncode,'actualCommand':error.cmd})
        else:
            raise AssertionError('Unrelated source with identical product tree was admitted')
        assert run('git','-C',str(ROOT),'rev-parse','HEAD') == initial_head
        assert not run('git','-C',str(ROOT),'status','--porcelain','--untracked-files=all')
        assert {name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in pinned_paths} == source_hashes
        guard()
        result.update(status='PASS_SOURCE_INTEGRITY_ONLY',source=initial_head,sourceHashes=source_hashes,
                      productSource=successor.SUCCESSOR_SOURCE,negativeFixtureCommit=wrong_head,
                      negativeAncestryFixtureCommit=unrelated_head,
                      currentProductTrees=current['reviewed_product_trees'],
                      historicalValidatorPreserved=True,historicalDocumentPreserved=True)
    except BaseException as error:
        result.update(status='FAIL',error=type(error).__name__+': '+str(error))
    result.update(finished=datetime.datetime.now(datetime.timezone.utc).isoformat(),controls=results,
                  commands=commands,allocatedBytes=usage(),elapsedSeconds=time.monotonic()-started)
    data=(json.dumps(result,indent=2,sort_keys=True)+'\n').encode()
    assert len(data)<1024*1024
    with (output/'RESULT.json').open('xb') as f:f.write(data);f.flush();os.fsync(f.fileno())
    terminal = {'schema':'anytype.wave3-pasteboard-source-integrity-finalization/1',
                'resultSHA256':hashlib.sha256(data).hexdigest(), 'status':result['status']}
    try:
        guard(terminal=True)
    except BaseException as error:
        terminal.update(status='FAIL',error=type(error).__name__+': '+str(error))
    terminal_data=(json.dumps(terminal,indent=2,sort_keys=True)+'\n').encode()
    assert len(terminal_data)<1024*1024
    with (output/'FINAL_STATUS.json').open('xb') as f:f.write(terminal_data);f.flush();os.fsync(f.fileno())
    # A PASS requires both receipts and this successful post-write process exit.
    guard(terminal=True)
    print(json.dumps({'status':result['status'],'controls':len(results),'result':str(output/'RESULT.json'),
                      'sha256':hashlib.sha256(data).hexdigest(),'error':result.get('error'),'allocatedBytes':usage(),
                      'finalStatus':terminal['status'],'finalStatusSHA256':hashlib.sha256(terminal_data).hexdigest()}))
    return 0 if result['status']==terminal['status']=='PASS_SOURCE_INTEGRITY_ONLY' else 1


if __name__ == '__main__':
    raise SystemExit(main())
