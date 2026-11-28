#!/usr/bin/env python3
"""Create a bounded proof intake from intact, exact historical originals.

No compiler, generator, native test, old ABI reconstruction, or source mutation.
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
ROOT = Path('/Users/m1/builds/otzaria-wave1-sdk-20261127/source')
HEAD = '92d5ce7b295465f1f2670e94f9f764a589586e7e'
BASE = Path('/Users/m1/builds/otzaria-shared-agent1-20261126')
B10 = BASE / 'anytype-formal-original-swift-abi-b10eee28'
NATIVE = B10 / 'native-regression-3ed-exact-evidence'
HEART = BASE / 'anytype-formal-original-swift-abi-e973cc74/heart'
OUT = Path('/Users/m1/builds/otzaria-fresh-abi-proof-intake-20261128')
ARCHIVE8 = BASE / 'anytype-sdk-8ae-fresh/abi-8ae-same-owner-qualified-evidence.tar.gz'
ARCHIVEB = B10 / 'anytype-b10-b18-abi-v3-exact-binary-evidence.tar.gz'
CAP = 96 * 1024 * 1024
RESERVE = 2 * 1024 * 1024
FLOOR = 2415919104
DEADLINE_SECONDS = 240
NATIVE_COMMIT = 'b18e6733605deb4086ee95aa4cf755404746cf51'
NATIVE_TREE = '94805c1b5ac644d3ef4e12f554b9326d54286aeb'
B10_COMMIT = 'b10eee2845859c03c534eed41e8682ad8cd5bff6'
ASSEMBLER_SHA = 'a76c0fdd8404fe8c0451b767e1619737607ffd88e27ff9300fe7d3c6d58c8744'
B10_ARCHIVE_SHA = '75e6ee6f84194932d04113d6d723d76a1d11bcb5faddf8fd28c849e10ff1b812'
ABI_SHA = 'adea3284ea2a80d868fc8ffd7c4edb106dd541b42bcdc922c7a930e5a9ea08b3'
NATIVE_RESULT_SHA = '076148b108ffff7dcb5d6d13341a4b1c7e3bf63b2c23b0943b92806c3ab5f68d'
NATIVE_COMMANDS_SHA = '7d323b71ea804548aaad5349cecd79a079b6c282dc7b40d765aa2697e29954bf'
NATIVE_PLAN_SHA = '7476119ba42ea287046ee976eb6a85b1e8d59b10e707dd99ea0805afcf24586b'
QUALIFIER_PINS = {
    'fresh_swift_input.py': 'edd9146acfb35f3b190eab88412c30b695f3befeeae5098bf8db421d8e9a1a28',
    'import_abi_input.py': 'b5d7dd5be1bc23de1b43cb82770d45cb260501c07c777d7e460e4174c5281aef',
    'build_local_import_abi.py': '45f0c5dcb7296319b20fecf23f7a070344a795cf4e1749660f493ab17fd958bc',
}
START = time.monotonic()
RESULT = {'schema': 'otzaria.fresh-abi-retained-input-intake/1', 'status': 'FAIL',
          'compiler_invocations': 0, 'generator_invocations': 0, 'native_tests': 0,
          'new_abi_accepted': False, 'full_sdk_accepted': False, 'editor_ui_accepted': False,
          'historical_missing_receipts_replaced': False, 'budget_bytes': CAP,
          'terminal_reserve_bytes': RESERVE, 'original_live_floor_bytes': FLOOR,
          'deadline_seconds': DEADLINE_SECONDS}


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def sha(p):
    with Path(p).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args], timeout=15, text=True).strip()


def regular(p):
    require(p.is_file() and not p.is_symlink() and p.resolve() == p, 'Noncanonical regular file: ' + str(p))


def row(p, relative=None):
    regular(p)
    st = p.stat()
    value = {'path': relative if relative is not None else str(p), 'bytes': st.st_size, 'sha256': sha(p)}
    end = p.stat()
    require((st.st_size, st.st_mtime_ns, st.st_ino) == (end.st_size, end.st_mtime_ns, end.st_ino),
            'File changed during read: ' + str(p))
    return value


def allocated():
    runner_bytes = Path(__file__).stat().st_blocks * 512
    if not OUT.exists():
        return runner_bytes
    total = OUT.stat().st_blocks * 512 + runner_bytes
    for p in OUT.rglob('*'):
        require(not p.is_symlink(), 'Aliased owned output')
        total += p.stat().st_blocks * 512
    return total


def guard(extra=0, terminal=False):
    require(time.monotonic() - START < DEADLINE_SECONDS, 'Proof intake deadline exceeded')
    require(shutil.disk_usage('/System/Volumes/Data').free >= FLOOR, 'Original live disk floor crossed')
    limit = CAP if terminal else CAP - RESERVE
    require(allocated() + extra <= limit, 'Proof intake allocated byte cap exceeded')


def save(p, value, terminal=False):
    data = (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()
    if terminal:
        require(len(data) <= RESERVE // 2, 'Terminal receipt reserve exceeded')
    guard(((len(data) + 4095) // 4096) * 4096 + 16384, terminal)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('xb') as f:
        f.write(data)
    guard(terminal=terminal)


def copy_bytes(target, data):
    guard(((len(data) + 4095) // 4096) * 4096 + 16384)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open('xb') as f:
        f.write(data)
    guard()


def canonical(name):
    p = PurePosixPath(name)
    require(not p.is_absolute() and '..' not in p.parts and str(p) == name and '\\' not in name,
            'Noncanonical archive member')
    return p


def extract_selected(archive, prefixes, dest):
    copied = []
    seen = set()
    with tarfile.open(archive, 'r:gz') as t:
        for m in t:
            match = next((prefix for prefix in prefixes if m.name.startswith(prefix)), None)
            if match is None:
                continue
            canonical(m.name)
            if m.isdir():
                continue
            require(m.isfile(), 'Selected archive member is not regular')
            rel = m.name[len(match):]
            canonical(rel)
            require(rel and rel not in seen, 'Repeated selected archive member')
            seen.add(rel)
            target = dest / rel
            guard(((m.size + 4095) // 4096) * 4096 + 16384)
            target.parent.mkdir(parents=True, exist_ok=True)
            digest = hashlib.sha256()
            count = 0
            with t.extractfile(m) as source, target.open('xb') as output:
                while block := source.read(1024 * 1024):
                    output.write(block)
                    digest.update(block)
                    count += len(block)
                    guard()
            require(count == m.size, 'Truncated archive member')
            copied.append({'archive_member': m.name, 'path': target.relative_to(OUT).as_posix(),
                           'bytes': count, 'sha256': digest.hexdigest()})
    guard()
    return copied


def main():
    require(not OUT.exists(), 'Preserve prior proof intake')
    require(shutil.disk_usage('/System/Volumes/Data').free >= 3 * 1024**3 + CAP,
            'Insufficient actual proof intake admission')
    require(git(ROOT, 'rev-parse', 'HEAD') == HEAD and not git(ROOT, 'diff', '--name-only', 'HEAD'),
            'Canonical SDK source changed')
    require(git(HEART, 'rev-parse', 'HEAD') == NATIVE_COMMIT and git(HEART, 'write-tree') == NATIVE_TREE
            and not git(HEART, 'diff', '--name-only', 'HEAD'), 'Native source changed')
    for p in (ARCHIVE8, ARCHIVEB):
        regular(p)
    archive_rows = [row(ARCHIVE8), row(ARCHIVEB)]
    require(archive_rows[1]['sha256'] == B10_ARCHIVE_SHA, 'Original b10 archive changed')
    RESULT['archives'] = archive_rows
    OUT.mkdir()
    guard()
    original_tools = {}
    for name in (*QUALIFIER_PINS, 'reused_abi_history.py', 'local_execution.py'):
        p = ROOT / 'Tools/OriginalEditor' / name
        data = p.read_bytes()
        require(data == subprocess.check_output(['git', '-C', str(ROOT), 'show', 'HEAD:Tools/OriginalEditor/' + name],
                                               timeout=15), 'Qualifier differs from committed source')
        digest = hashlib.sha256(data).hexdigest()
        if name in QUALIFIER_PINS:
            require(digest == QUALIFIER_PINS[name], 'Pinned original qualifier changed')
        original_tools[name] = row(p)
        copy_bytes(OUT / 'original-qualifiers' / name, data)
    assembler = B10 / 'assemble-formal-page-lifetime-abi-input.py'
    require(sha(assembler) == ASSEMBLER_SHA, 'Original native normalization writer changed')
    assembler_bytes = assembler.read_bytes()
    copy_bytes(OUT / 'original-qualifiers/assemble-formal-page-lifetime-abi-input.py', assembler_bytes)
    proof = OUT / 'proofs'
    selected = extract_selected(ARCHIVE8, ['source/build/ABI-Evidence/historical/',
        'source/build/ABI-Evidence/fresh-swift/'], OUT / 'archive8-temporary')
    # Prefix stripping above intentionally retains only basenames below each selected role.
    # Restore the original role directories by their exact archive path, without copying bytes twice.
    for item in selected:
        original = OUT / item['path']
        relative = item['archive_member'][len('source/build/ABI-Evidence/'):]
        target = proof / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        require(not target.exists(), 'Duplicate original proof role')
        original.rename(target)
        item['path'] = target.relative_to(OUT).as_posix()
    require(len(selected) == 35 and sum(x['bytes'] for x in selected) == 59222155,
            'Complete original generation/Swift closure differs')
    # Only the three normalized input receipts and the actual historical native raw directory.
    copied_b10 = []
    abi = None
    with tarfile.open(ARCHIVEB, 'r:gz') as t:
        for m in t:
            if m.name == 'source/build/ABI-Candidate-Evidence/ABI_INPUT.json':
                require(m.isfile(), 'Original b10 ABI evidence is not regular')
                data = t.extractfile(m).read()
                require(hashlib.sha256(data).hexdigest() == ABI_SHA, 'Original b10 ABI identity changed')
                abi = json.loads(data)
                copy_bytes(OUT / 'original-b10-ABI_INPUT.json', data)
            elif m.name in {'source/build/ABI-Candidate-Evidence/' + x + '.json' for x in
                           ('generation_qualification', 'changed_swift_qualification', 'final_native_rpc_union')}:
                require(m.isfile(), 'Original qualification is not regular')
                data = t.extractfile(m).read()
                target = proof / PurePosixPath(m.name).name
                copy_bytes(target, data)
                copied_b10.append(row(target, target.relative_to(OUT).as_posix()))
    require(abi is not None and len(copied_b10) == 3, 'Incomplete original b10 proof roles')
    native_copies = extract_selected(ARCHIVEB, ['native-regression-3ed-exact-evidence/'], OUT / 'native-raw')
    require(len(native_copies) == 56, 'Incomplete original native raw directory')
    for item in native_copies:
        rel = item['path'][len('native-raw/'):]
        original = row(NATIVE / rel, item['path'])
        require(original == {k:item[k] for k in ('path','bytes','sha256')}, 'Archived/native retained bytes differ')
    sys.path.insert(0, str(ROOT / 'Tools/OriginalEditor'))
    from fresh_swift_input import qualify
    from import_abi_input import exact_file
    qualified = qualify(proof, abi['historical_receipts'], abi['fresh_changed_swift'], exact_file)
    for name, value in qualified.items():
        require(json.loads(exact_file(proof, abi['qualification_receipts'][name]).read_bytes()) == value,
                'Normalized original generation/Swift proof differs')
    native_proof = json.loads(exact_file(proof, abi['qualification_receipts']['final_native_rpc_union']).read_bytes())
    require(native_proof == abi['native_qualification'], 'Native normalized body differs from original ABI')
    require(sha(NATIVE / 'RESULT.json') == NATIVE_RESULT_SHA and sha(NATIVE / 'COMMANDS.json') == NATIVE_COMMANDS_SHA,
            'Native original raw identity changed')
    # Execute the byte-exact native-only admission segment of the original b10 assembler.
    # Every statement outside this bounded read/count segment is excluded.
    tree = ast.parse(assembler_bytes)
    segment = []
    collecting = False
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(x, ast.Name) and x.id == 'raw' for x in node.targets):
            collecting = True
        if collecting and isinstance(node, ast.Assign) and any(isinstance(x, ast.Name) and x.id == 'wrapper' for x in node.targets):
            break
        if collecting:
            segment.append(node)
    require(len(segment) > 10, 'Original native admission segment missing')
    namespace = {'raw_native': NATIVE, 'native_source': NATIVE_COMMIT, 'native_tree': NATIVE_TREE,
                 'read': lambda p: json.loads(p.read_bytes()), 'exact_file': exact_file}
    exec(compile(ast.Module(body=segment, type_ignores=[]), str(assembler), 'exec'), namespace)
    require(namespace['counts'] == native_proof['counts'], 'Original native 66 normalization changed')
    commands = namespace['native_commands']
    require(len({x['label'] for x in commands}) == 18, 'Repeated native command label')
    outcomes = {x['label']: x for x in namespace['raw']['outcomes']}
    actual_cases = {}
    for command in commands:
        label = command['label']
        original_command = json.loads((OUT / 'native-raw' / (label + '.command.json')).read_bytes())
        expected_command = dict(command, command=command['argv'],
                                stdout=command['stdout_row'], stderr=command['stderr_row'])
        require(original_command == expected_command, 'Original per-command receipt differs')
        if label not in outcomes:
            continue
        terminals = {}
        with (OUT / 'native-raw' / command['stdout']).open() as stream:
            for line in stream:
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                if event.get('Test') and event.get('Action') in ('pass', 'fail', 'skip'):
                    terminals.setdefault(event['Test'], []).append(event['Action'])
        require(terminals and all(x == ['pass'] for x in terminals.values()),
                'Original native raw stream has a missing, repeated or unsuccessful terminal')
        require(sorted(terminals) == outcomes[label]['matches'] and len(terminals) == outcomes[label]['passing'],
                'Actual native raw case names differ from original outcome record')
        actual_cases[label] = sorted(terminals)
    require(len(actual_cases) == 11 and sum(x['passes'] for x in namespace['counts'].values()) == 66,
            'Incomplete original native 66-case closure')
    native_plan = OUT / 'native-plan-current.exact-reconstruction.json'
    namespace.update({'native_plan': native_plan, 'qualification_source': B10_COMMIT, 'sha': sha,
                      'write': lambda p,v: save(p,v), 'proofs': {}})
    plan_node = next(x for x in tree.body if isinstance(x, ast.Expr) and isinstance(x.value, ast.Call)
                     and isinstance(x.value.func, ast.Name) and x.value.func.id == 'write'
                     and x.value.args and isinstance(x.value.args[0], ast.Name) and x.value.args[0].id == 'native_plan')
    exec(compile(ast.Module(body=[plan_node], type_ignores=[]), str(assembler), 'exec'), namespace)
    require(sha(native_plan) == NATIVE_PLAN_SHA == native_proof['execution_manifest_sha256'],
            'Original native plan exact reconstruction does not match frozen identity')
    proof_node = next(x for x in tree.body if isinstance(x, ast.Assign) and any(
        isinstance(y, ast.Subscript) and isinstance(y.value, ast.Name) and y.value.id == 'proofs'
        for y in x.targets))
    exec(compile(ast.Module(body=[proof_node], type_ignores=[]), str(assembler), 'exec'), namespace)
    require(namespace['proofs']['final_native_rpc_union'] == native_proof,
            'Original native qualification rederivation differs')
    save(OUT / 'ORIGINAL_NATIVE_CASE_READBACK.json', {'counts': namespace['counts'], 'actual_cases': actual_cases,
         'original_native_admission_ast_sha256': hashlib.sha256(ast.dump(ast.Module(body=segment,type_ignores=[])).encode()).hexdigest(),
         'original_assembler': row(assembler), 'native_plan': row(native_plan, native_plan.name),
         'native_plan_provenance': 'Exact original writer and original inputs reproduced frozen bytes in a new intake only; not recovered old path.'})
    save(OUT / 'CONSUMER_INDEX_TEMPLATE.json', {'schema': 'otzaria.local-abi-input-qualifications/2',
         'sdk_source_sha': None, 'not_executable_until_actual_new_source_bound': True,
         'historical_receipts': abi['historical_receipts'], 'fresh_changed_swift': abi['fresh_changed_swift'],
         'proofs': abi['qualification_receipts']})
    # Bind the currently available actual toolchain, without executing it.
    go = Path('/Users/m1/toolchains/go1.26.5/bin/go')
    swift_link = Path('/Applications/Xcode.app/Contents/Developer/Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc')
    require(swift_link.is_symlink() and os.readlink(swift_link) == 'swift-driver',
            'Original compiler driver link changed')
    swift = swift_link.resolve()
    toolcheck = {'go_path': str(go), 'go_actual': row(go),
                 'go_expected': qualified['generation_qualification']['go_compiler_driver']}
    require(toolcheck['go_actual']['bytes'] == toolcheck['go_expected']['bytes']
            and toolcheck['go_actual']['sha256'] == toolcheck['go_expected']['sha256'], 'Original Go executable changed')
    toolcheck['swift_context'] = qualified['changed_swift_qualification']['actual_compiler_context']
    toolcheck['swift_actual'] = row(swift)
    toolcheck['swift_link'] = {'path': str(swift_link), 'target': os.readlink(swift_link)}
    expected_swift = toolcheck['swift_context']['compiler_driver']
    require(toolcheck['swift_actual']['bytes'] == expected_swift['bytes']
            and toolcheck['swift_actual']['sha256'] == expected_swift['sha256'],
            'Original Swift executable changed')
    save(OUT / 'QUALIFIED_INPUT_TOOL_CONTEXT.json', toolcheck)
    for name, original in original_tools.items():
        require(row(ROOT / 'Tools/OriginalEditor' / name) == original, 'Original qualifier changed during intake')
    for p, before in zip((ARCHIVE8, ARCHIVEB), archive_rows):
        require(row(p) == before, 'Original archive changed during intake')
    require(git(ROOT, 'rev-parse', 'HEAD') == HEAD and not git(ROOT, 'diff', '--name-only', 'HEAD'),
            'SDK source changed during intake')
    require(git(HEART, 'rev-parse', 'HEAD') == NATIVE_COMMIT and git(HEART, 'write-tree') == NATIVE_TREE
            and not git(HEART, 'diff', '--name-only', 'HEAD'), 'Native source changed during intake')
    inventory = [row(p, p.relative_to(OUT).as_posix()) for p in sorted(OUT.rglob('*')) if p.is_file()]
    save(OUT / 'RAW_MANIFEST.json', {'schema': 'otzaria.retained-input-intake-raw/1', 'files': inventory}, terminal=True)
    RESULT.update(status='PASS_EXACT_RETAINED_INPUT_CLOSURE_ONLY', original_generation_swift_files=35,
                  original_native_files=56, original_native_streams=36, original_native_commands=18,
                  original_native_cases=66, current_sdk_source=HEAD, native_source=NATIVE_COMMIT,
                  native_tree=NATIVE_TREE, original_qualifiers=original_tools,
                  elapsed_seconds=time.monotonic()-START, allocated_before_terminal=allocated(),
                  raw_manifest=row(OUT/'RAW_MANIFEST.json', 'RAW_MANIFEST.json'))
    save(OUT / 'RESULT.json', RESULT, terminal=True)
    guard(terminal=True)
    print(json.dumps({'status': RESULT['status'], 'RESULT': row(OUT/'RESULT.json'),
                      'RAW_MANIFEST': row(OUT/'RAW_MANIFEST.json'), 'allocated_bytes': allocated(),
                      'actual_free_bytes': shutil.disk_usage('/System/Volumes/Data').free}))


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        RESULT.update(status='FAIL', error_type=type(exc).__name__, error=str(exc), elapsed_seconds=time.monotonic()-START)
        if OUT.exists() and not (OUT/'RESULT.json').exists():
            try:
                save(OUT/'RESULT.json', RESULT, terminal=True)
            except Exception as terminal_error:
                print(json.dumps({'terminal_receipt_error': str(terminal_error)}))
        print(json.dumps(RESULT))
        raise
