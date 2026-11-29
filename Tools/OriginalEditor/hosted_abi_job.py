#!/usr/bin/env python3
"""One hosted native build with immutable private input and complete retention.

This is a new, explicit producer contract. It neither changes the original
drivers nor upgrades native evidence into SDK, app, UI, or release acceptance.
"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import signal
import subprocess
import sys
import tarfile
import time

REPO = 'davidpovarsky/anytype-swift'
BASE = '52a62b04817d279ed560396fa5f57a1662372ace'
PRODUCER_PARENT = 'c8ebfb37bf153e15f02d1d8f6e399e2cb5d8496a'
NATIVE = 'b18e6733605deb4086ee95aa4cf755404746cf51'
NATIVE_TREE = '94805c1b5ac644d3ef4e12f554b9326d54286aeb'
BRANCH = 'codex/otzaria-wave1-hosted-abi-retention-20261129'
WORKFLOW = '.github/workflows/otzaria-current-native-abi.yml'
RELEASE = 462283820
TAG = 'otzaria-hosted-abi-inputs-20261129-70cc7fe2'
ASSET = 808085577
ASSET_SHA = 'ce49e123dc09c2078248886457db65d4bbc2ce07915180fe9ba462582f0891b6'
ASSET_BYTES = 77641554
MANIFEST_SHA = 'be1f15e8a7ab45f2773797e2c4634c4ec01175a679ca3a834497c5e315c841c3'
NATIVE_RESULT_SHA = '076148b108ffff7dcb5d6d13341a4b1c7e3bf63b2c23b0943b92806c3ab5f68d'
NATIVE_COMMANDS_SHA = '7d323b71ea804548aaad5349cecd79a079b6c282dc7b40d765aa2697e29954bf'
NEW_FILES = sorted([WORKFLOW, *('Tools/OriginalEditor/' + name for name in (
    'build_hosted_import_abi.py', 'hosted_import_abi_input.py',
    'hosted_abi_job.py', 'HOSTED_SOURCE_ADAPTATION.json'))])


def require(value, reason):
    if not value:
        raise RuntimeError(reason)


def sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')


def git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args], text=True).strip()


def api(endpoint):
    result = subprocess.run(['gh', 'api', endpoint], capture_output=True, check=False)
    require(result.returncode == 0, 'GitHub metadata request failed: ' + endpoint)
    return json.loads(result.stdout)


def private_release():
    result = api('repos/' + REPO + '/releases/' + str(RELEASE))
    require(result['id'] == RELEASE and result['draft'] is True
            and result['tag_name'] == TAG and result['target_commitish'] == BASE,
            'Exact private draft release must remain unpublished')
    return result


def upload(path, name):
    release = private_release()
    require(not any(item['name'] == name for item in release['assets']),
            'Refusing to replace an existing immutable private asset')
    require(re.fullmatch(r'[A-Za-z0-9._-]+', name), 'Unsafe private asset name')
    expected = sha(path)
    result = subprocess.run(['gh', 'api', '--method', 'POST',
        'https://uploads.github.com/repos/' + REPO + '/releases/' + str(RELEASE)
        + '/assets?name=' + name, '-H', 'Content-Type: application/octet-stream',
        '--input', str(path)], capture_output=True, check=False, timeout=1800)
    require(result.returncode == 0, 'Private draft evidence upload failed')
    value = json.loads(result.stdout)
    require(value['state'] == 'uploaded' and value['size'] == path.stat().st_size
            and value.get('digest') == 'sha256:' + expected,
            'Private asset server digest or size differs')
    confirmed = next((x for x in private_release()['assets'] if x['id'] == value['id']), None)
    require(confirmed and confirmed['digest'] == value['digest'] and confirmed['name'] == name,
            'Private evidence asset readback differs')
    return {key: value[key] for key in ('id', 'name', 'size', 'digest', 'state')}


def safe_extract(archive, destination, manifest_sha):
    require(not destination.exists(), 'Input destination must be fresh')
    with tarfile.open(archive, 'r:gz') as source:
        members = source.getmembers()
        names = [m.name for m in members]
        require(len(names) == len(set(names)) and len(names) == 97,
                'Private input has duplicate or unexpected members')
        for member in members:
            name = PurePosixPath(member.name)
            require(member.isfile() and not name.is_absolute() and '..' not in name.parts
                    and str(name) == member.name and '\\' not in member.name,
                    'Private input contains an unsafe archive member')
        raw = source.extractfile('INPUT_MANIFEST.json').read()
        require(hashlib.sha256(raw).hexdigest() == manifest_sha, 'Input manifest differs')
        manifest = json.loads(raw)
        require(manifest['schema'] == 'otzaria.hosted-private-original-inputs/1'
                and manifest['native_source'] == NATIVE and manifest['native_tree'] == NATIVE_TREE
                and manifest['sdk_base'] == BASE and manifest['runtime_acceptance'] is False
                and manifest['visibility'] == 'PRIVATE_DRAFT_RELEASE_ONLY'
                and manifest['native_git_object_count'] == 3158, 'Private input identity differs')
        rows = manifest['files']
        require(len(rows) == 96 and len({x['path'] for x in rows}) == 96
                and set(names) == {x['path'] for x in rows} | {'INPUT_MANIFEST.json'}
                and sum(x['bytes'] for x in rows) == 92652018, 'Input closure differs')
        by_name = {x['path']: x for x in rows}
        destination.mkdir(parents=True)
        for member in members:
            target = destination / member.name
            target.parent.mkdir(parents=True, exist_ok=True)
            if member.name != 'INPUT_MANIFEST.json':
                require(member.size == by_name[member.name]['bytes'], 'Input member size differs')
            with source.extractfile(member) as src, target.open('xb') as dst:
                shutil.copyfileobj(src, dst)
            if member.name in by_name:
                require(sha(target) == by_name[member.name]['sha256'], 'Input member hash differs')
    return manifest


def verify_source_adaptation(root):
    require(git(root, 'rev-parse', 'HEAD^') == PRODUCER_PARENT
            and sorted(git(root, 'diff', '--name-only', BASE, 'HEAD').splitlines()) == NEW_FILES
            and not git(root, 'status', '--porcelain', '--untracked-files=no'),
            'Hosted source must add only its five explicit producer files')
    changes = json.loads((root / 'Tools/OriginalEditor/HOSTED_SOURCE_ADAPTATION.json').read_bytes())
    require(changes['base'] == BASE, 'Hosted source adaptation base differs')
    for key, original, adapted in (
        ('builder', 'build_current_import_abi.py', 'build_hosted_import_abi.py'),
        ('verifier', 'import_abi_input.py', 'hosted_import_abi_input.py')):
        baseline = git(root, 'show', BASE + ':Tools/OriginalEditor/' + original)
        value = (root / 'Tools/OriginalEditor' / adapted).read_text().rstrip()
        for edit in reversed(changes[key]):
            require(value.count(edit['after']) == 1, 'Ambiguous hosted source adaptation')
            value = value.replace(edit['after'], edit['before'], 1)
        require(value == baseline, 'A native or Swift validation changed outside the declared producer adaptation')


def verify_native_raw(folder):
    require(sha(folder / 'RESULT.json') == NATIVE_RESULT_SHA
            and sha(folder / 'COMMANDS.json') == NATIVE_COMMANDS_SHA,
            'Actual original native execution identity differs')
    result = json.loads((folder / 'RESULT.json').read_bytes())
    require(result['status'] == 'PASS_ACTUAL_ORIGINAL_NATIVE_PLAN_CASES'
            and result['source'] == NATIVE and result['tree'] == NATIVE_TREE
            and result['owned_command_groups_drained'] is True
            and result['archive_gate_accepted'] is False
            and all(not x['missing_or_failed'] for x in result['outcomes']),
            'Original native qualification scope or result differs')
    commands = json.loads((folder / 'COMMANDS.json').read_bytes())
    require(len(commands) == 18 and len({x['label'] for x in commands}) == 18,
            'Original native command closure differs')
    for command in commands:
        require(command['returncode'] == 0 and command['timed_out'] is False
                and command['owned_group_drained'] is True, 'Original native command failed')
        for kind in ('stdout', 'stderr'):
            row = command[kind + '_row']
            path = folder / row['path']
            require(path.parent == folder and path.stat().st_size == row['bytes']
                    and sha(path) == row['sha256'], 'Original native command stream differs')
    return {'native_cases_reused': 66, 'native_cases_replayed': 0,
            'command_records': 18, 'authenticated_streams': 36,
            'result_sha256': NATIVE_RESULT_SHA, 'commands_sha256': NATIVE_COMMANDS_SHA}


def prepare(root, control):
    require(os.environ.get('GITHUB_ACTIONS') == 'true'
            and os.environ.get('GITHUB_REPOSITORY') == REPO
            and os.environ.get('GITHUB_REF') == 'refs/heads/' + BRANCH
            and os.environ.get('GITHUB_WORKFLOW_REF') == REPO + '/' + WORKFLOW + '@refs/heads/' + BRANCH
            and os.environ.get('GITHUB_JOB') == 'native-abi'
            and os.environ.get('GITHUB_RUN_ATTEMPT') == '1'
            and os.environ.get('RUNNER_ENVIRONMENT') == 'github-hosted'
            and not os.environ.get('OTZARIA_LOCAL_EXECUTION'), 'Actual first-attempt hosted execution required')
    head = git(root, 'rev-parse', 'HEAD')
    require(os.environ['GITHUB_SHA'] == head, 'Actual hosted source differs')
    verify_source_adaptation(root)
    run = api('repos/' + REPO + '/actions/runs/' + os.environ['GITHUB_RUN_ID'])
    require(run['head_sha'] == head and run['event'] == 'push' and run['head_branch'] == BRANCH
            and run['path'] == WORKFLOW and run['run_attempt'] == 1, 'GitHub run metadata differs')
    jobs = api('repos/' + REPO + '/actions/runs/' + os.environ['GITHUB_RUN_ID'] + '/jobs')['jobs']
    selected = [j for j in jobs if j['name'] == 'Original native ABI']
    require(len(selected) == 1 and selected[0]['runner_id'] > 0
            and 'xcode-27' in selected[0]['labels']
            and selected[0]['runner_group_name'] == 'GitHub Actions', 'Hosted runner identity differs')
    write(control / 'GITHUB_RUN.json', run)
    write(control / 'GITHUB_JOB.json', selected[0])
    free = shutil.disk_usage(root).free
    require(free > 22 * 1024**3, 'Measured space cannot fit the observed native build and OS margin')
    write(control / 'ADMISSION.json', {'free_bytes': free, 'incremental_build_cap_bytes': 20 * 1024**3,
        'os_margin_bytes': 2 * 1024**3, 'local_mac_capacity_refusal': True,
        'github_execution': selected[0]['id'], 'source_sha': head, 'base_source_sha': BASE})
    release = private_release()
    selected_asset = [a for a in release['assets'] if a['id'] == ASSET]
    require(len(selected_asset) == 1 and selected_asset[0]['size'] == ASSET_BYTES
            and selected_asset[0]['digest'] == 'sha256:' + ASSET_SHA, 'Private input asset differs')
    archive = control / 'original-inputs.tar.gz'
    with archive.open('xb') as dst:
        result = subprocess.run(['gh', 'api', 'repos/' + REPO + '/releases/assets/' + str(ASSET),
            '-H', 'Accept: application/octet-stream'], stdout=dst, stderr=subprocess.PIPE, timeout=300)
    require(result.returncode == 0 and archive.stat().st_size == ASSET_BYTES and sha(archive) == ASSET_SHA,
            'Private input download differs')
    inputs = control / 'inputs'
    manifest = safe_extract(archive, inputs, MANIFEST_SHA)
    native = verify_native_raw(inputs / 'native-raw')
    heart = root / 'build/hosted-heart'
    require(not heart.exists(), 'Native source destination must be fresh')
    subprocess.run(['git', 'init', '-q', str(heart)], check=True)
    with (inputs / 'native-objects.pack').open('rb') as stream:
        subprocess.run(['git', '-C', str(heart), 'index-pack', '--stdin'], stdin=stream,
                       stdout=subprocess.DEVNULL, check=True)
    (heart / '.git/shallow').write_text(NATIVE + '\n')
    subprocess.run(['git', '-C', str(heart), 'checkout', '-q', '--detach', NATIVE], check=True)
    require(git(heart, 'rev-parse', 'HEAD') == NATIVE and git(heart, 'rev-parse', 'HEAD^{tree}') == NATIVE_TREE
            and git(heart, 'write-tree') == NATIVE_TREE and not git(heart, 'status', '--porcelain'),
            'Exact shallow native source transport differs')
    original_index = inputs / 'proofs/INPUT_INDEX.json'
    original = json.loads(original_index.read_bytes())
    require(original['sdk_source_sha'] == BASE and original['schema'] == 'otzaria.local-abi-input-qualifications/2',
            'Original frozen qualification index differs')
    consumer = {**original, 'sdk_source_sha': head}
    index = original_index.with_name('HOSTED_CONSUMER_INDEX.json')
    write(index, consumer)
    write(control / 'INPUT_BINDING.json', {'schema': 'otzaria.hosted-original-input-binding/1',
        'sdk_source_sha': head, 'sdk_base': BASE, 'native_source': NATIVE, 'native_tree': NATIVE_TREE,
        'release_id': RELEASE, 'asset_id': ASSET, 'archive_sha256': ASSET_SHA,
        'manifest_sha256': MANIFEST_SHA, 'original_index_sha256': sha(original_index),
        'consumer_index_sha256': sha(index), 'historical_receipts_modified': False,
        'only_consumer_identity_rebound': True, 'raw_native_reuse': native})
    return heart, index


class Parts(io.RawIOBase):
    """Upload closed, digest-verified private parts without a second huge copy."""
    def __init__(self, folder, prefix):
        self.folder, self.prefix, self.parts = folder, prefix, []
        self.position, self.size, self.stream, self.path = 0, 0, None, None

    def writable(self):
        return True

    def tell(self):
        return self.position

    def write(self, data):
        view = memoryview(data)
        while view:
            if self.stream is None:
                require(shutil.disk_usage(self.folder).free > 4 * 1024**3,
                        'Private retention part cannot fit the measured free space')
                self.path = self.folder / (self.prefix + '.tar.gz.part%04d' % (len(self.parts) + 1))
                self.stream = self.path.open('xb')
                self.size = 0
            count = min(len(view), 1800 * 1024**2 - self.size)
            self.stream.write(view[:count])
            self.position += count
            self.size += count
            view = view[count:]
            if self.size == 1800 * 1024**2:
                self.finish_part()
        return len(data)

    def finish_part(self):
        if self.stream is not None:
            self.stream.close()
            self.stream = None
            self.parts.append(upload(self.path, self.path.name))
            self.path.unlink()  # Only our closed, independently verified uploaded part.


def reference_rows(value):
    """Enumerate references without assigning current-state meaning to history.

    PREPARED.json deliberately contains the generated go.mod preimage and the
    unadmitted tidy state as well as the final pinned compiler inputs. The
    original wrapper verifier knows which state is authoritative. A transport
    collector must not reinterpret every historical row as a current invariant.
    """
    if isinstance(value, dict):
        if set(('path', 'bytes', 'sha256')) <= value.keys() and str(value['path']).startswith('/'):
            yield value
        for item in value.values():
            yield from reference_rows(item)
    elif isinstance(value, list):
        for item in value:
            yield from reference_rows(item)


def regular_files(folders):
    selected = {}
    for folder in folders:
        for path in folder.rglob('*'):
            if path.is_file() and not path.is_symlink():
                path = path.resolve()
                require('.git' not in path.parts and '.ssh' not in path.parts,
                        'Credential or Git configuration directories cannot enter retention')
                selected[str(path)] = path
    return selected


def archive_files(control, selected, suffix, scope):
    """Archive actual current bytes; interpret no source qualification JSON."""
    inventory = [{'original_path': name, 'member': 'files/' + name.lstrip('/'),
                  'bytes': path.stat().st_size, 'sha256': sha(path)}
                 for name, path in sorted(selected.items())]
    index = control / (suffix + '-FILE_INDEX.json')
    write(index, {'schema': 'otzaria.actual-hosted-file-transport/1',
        'producer_source_sha': os.environ['GITHUB_SHA'], 'scope': scope,
        'files': inventory, 'acceptance_inferred': False})
    prefix = 'native-abi-' + os.environ['GITHUB_RUN_ID'] + '-' + os.environ['GITHUB_SHA'][:12] + '-' + suffix
    parts = Parts(control, prefix)
    with tarfile.open(fileobj=parts, mode='w|gz', compresslevel=3) as archive:
        for item in inventory:
            path = Path(item['original_path'])
            require(path.stat().st_size == item['bytes'] and sha(path) == item['sha256'],
                    'Retained actual input changed while archiving: ' + str(path))
            archive.add(path, arcname=item['member'], recursive=False)
        archive.add(index, arcname=suffix + '-FILE_INDEX.json', recursive=False)
    parts.finish_part()
    return {'schema': 'otzaria.private-hosted-native-retention/2', 'release_id': RELEASE,
            'draft': True, 'run_id': os.environ['GITHUB_RUN_ID'], 'source_sha': os.environ['GITHUB_SHA'],
            'scope': scope, 'parts': parts.parts, 'compressed_bytes': parts.position,
            'index_sha256': sha(index), 'file_count': len(inventory),
            'uncompressed_bytes': sum(x['bytes'] for x in inventory),
            'acceptance_inferred': False, 'full_sdk_accepted': False, 'editor_ui_accepted': False}


def retain_terminal(root, control):
    """Persist authentic terminal bytes independently of any JSON interpretation."""
    prefix = 'native-abi-' + os.environ['GITHUB_RUN_ID'] + '-raw-'
    assets, errors = [], []
    for name, path in (
        ('builder-RESULT.json', root / 'build/hosted-native-evidence/RESULT.json'),
        ('ABI_INPUT.json', root / 'build/hosted-native-evidence/ABI_INPUT.json'),
        ('COMMANDS.json', root / 'build/hosted-native-evidence/COMMANDS.json'),
        ('controller-RESULT.json', control / 'RESULT.json'),
        ('builder.stdout.log', control / 'builder.stdout.log'),
        ('builder.stderr.log', control / 'builder.stderr.log')):
        if path.is_file() and not path.is_symlink():
            try:
                assets.append(upload(path, prefix + name))
            except Exception as error:
                errors.append({'name': name, 'error_type': type(error).__name__, 'error': str(error)})
    return {'assets': assets, 'errors': errors, 'qualification_json_parsed': False}


def retain_raw(root, control):
    """Protect logs and binaries even if the semantic collector later raises."""
    selected = regular_files((root / 'build/hosted-native-evidence',
        root / 'Dependencies/Middleware/Lib.xcframework',
        root / 'build/hosted-heart/dist/ios/Lib.xcframework',
        root / 'build/hosted-native-work/DerivedData/Build/Products'))
    return archive_files(control, selected, 'RAW', 'ACTUAL_RAW_EVIDENCE_AND_BINARIES_NO_QUALIFICATION_PARSE')


def verify_current_native(root):
    from hosted_import_abi_input import verify
    receipt = root / 'build/hosted-native-evidence/ABI_INPUT.json'
    value = json.loads(receipt.read_bytes())
    identity = value['github_execution']
    require(identity['source_sha'] == git(root, 'rev-parse', 'HEAD') == os.environ['GITHUB_SHA']
            and identity['run_id'] == os.environ['GITHUB_RUN_ID']
            and identity['run_attempt'] == os.environ['GITHUB_RUN_ATTEMPT']
            and identity['workflow_ref'] == os.environ['GITHUB_WORKFLOW_REF'],
            'Current native receipt belongs to another actual execution')
    return verify(root, receipt, sha(receipt),
                  {'head_sha': identity['source_sha'], 'execution_identity': identity})


def retain(root, control, success):
    selected, missing, errors, historical_differences = {}, [], [], []

    def add(path, expected=None):
        path = Path(path)
        if not path.is_file() or path.is_symlink():
            if expected:
                missing.append(str(path))
            return
        path = path.resolve()
        require('.git' not in path.parts and '.ssh' not in path.parts,
                'Credential or Git configuration directories cannot enter retention')
        if expected:
            if path.stat().st_size != expected['bytes'] or sha(path) != expected['sha256']:
                errors.append({'path': str(path), 'reason': 'Required current inventory differs',
                               'expected': expected, 'actual_bytes': path.stat().st_size,
                               'actual_sha256': sha(path)})
        selected[str(path)] = path

    def references(path):
        try:
            for item in reference_rows(json.loads(path.read_bytes())):
                candidate = Path(item['path'])
                add(candidate)
                if candidate.is_file() and not candidate.is_symlink() and (
                        candidate.stat().st_size != item['bytes'] or sha(candidate) != item['sha256']):
                    historical_differences.append({'receipt': str(path), 'referenced': item,
                        'current_bytes': candidate.stat().st_size, 'current_sha256': sha(candidate),
                        'classification': 'HISTORICAL_REFERENCE_NOT_A_CURRENT_INVARIANT'})
        except Exception as error:
            errors.append({'path': str(path), 'error_type': type(error).__name__, 'error': str(error)})

    # Full raw controller/input and builder evidence is private, including failures.
    evidence, work = root / 'build/hosted-native-evidence', root / 'build/hosted-native-work'
    for folder in (control, evidence):
        for path in folder.rglob('*'):
            if path.is_file():
                add(path)
    for path in evidence.rglob('*.json'):
        rel = path.relative_to(evidence)
        if rel.parts[0] in ('historical', 'fresh-swift') or path.name in (
            'generation_qualification.json', 'changed_swift_qualification.json', 'final_native_rpc_union.json'):
            continue
        if path.name in ('RESULT.json', 'ABI_INPUT.json') and path.parent == evidence:
            continue  # Their embedded historical rows are not current producer paths.
        references(path)
    for path in (work / 'pinned-go-launcher').glob('*'):
        add(path)
        if path.suffix == '.json':
            references(path)
    for path in (evidence / 'pinned-wrapper').glob('*/PREPARED.json'):
        prepared = json.loads(path.read_bytes())
        for member in Path(prepared['source']).rglob('*'):
            add(member)
    for name, base in (
        ('NATIVE_LINK_INPUTS.json', root / 'build/hosted-heart'),
        ('SWIFT_ABI_COMPILER_INPUTS.json', root),
        ('SWIFTPROTOBUF_COMPILER_INPUTS.json', work / 'SourcePackages/checkouts/swift-protobuf')):
        path = evidence / name
        if path.exists():
            for item in json.loads(path.read_bytes())['files']:
                add(base / item['path'], item)
    for folder in (root / 'Dependencies/Middleware/Lib.xcframework',
                   root / 'build/hosted-heart/dist/ios/Lib.xcframework',
                   work / 'DerivedData/Build/Products'):
        for path in folder.rglob('*'):
            add(path)
    qualification = {'status': 'NOT_RUN_BUILDER_DID_NOT_PASS'}
    if success:
        try:
            qualification = verify_current_native(root)
        except Exception as error:
            qualification = {'status': 'FAIL', 'error_type': type(error).__name__, 'error': str(error)}
            errors.append(qualification)
    write(control / 'RETENTION_QUALIFICATION.json', {'original_verifier': qualification,
        'historical_reference_differences': historical_differences,
        'missing_required_current_files': sorted(set(missing)), 'collector_errors': errors,
        'historical_receipts_modified': False})
    add(control / 'RETENTION_QUALIFICATION.json')
    # Retain authentic Git objects without configuration, remotes or credentials.
    objects = [git(root, 'rev-parse', 'HEAD'), *git(root, 'rev-list', '--objects',
               '--no-object-names', 'HEAD^{tree}').splitlines()]
    pack = control / 'SDK_SOURCE.pack'
    with pack.open('xb') as output:
        subprocess.run(['git', '-C', str(root), 'pack-objects', '--stdout'],
            input=('\n'.join(dict.fromkeys(objects)) + '\n').encode(), stdout=output, check=True)
    add(pack)
    write(control / 'RETAINED_SOURCE.json', {'source': git(root, 'rev-parse', 'HEAD'),
        'tree': git(root, 'rev-parse', 'HEAD^{tree}'), 'pack_sha256': sha(pack),
        'shallow_source_transport': True, 'parent_not_rewritten': True})
    add(control / 'RETAINED_SOURCE.json')
    retained = archive_files(control, selected, 'CLOSURE', 'ACTUAL_ORIGINAL_NATIVE_COMPLETE_CLOSURE')
    return {**retained, 'native_producer_success': success,
            'qualification_status': 'PASS' if success and not missing and not errors else 'FAIL',
            'missing_required_current_files': sorted(set(missing)), 'collector_errors': errors,
            'historical_reference_difference_count': len(historical_differences),
            'original_verifier_status': qualification['status']}


def main():
    root = Path(os.environ['GITHUB_WORKSPACE']).resolve()
    control = root / 'build/hosted-controller'
    require(not control.exists(), 'A hosted execution cannot reuse prior mutable work')
    control.mkdir(parents=True)
    result = {'schema': 'otzaria.hosted-native-controller/1', 'status': 'FAIL',
              'source_sha': os.environ.get('GITHUB_SHA'), 'run_id': os.environ.get('GITHUB_RUN_ID'),
              'started_unix': time.time(), 'full_sdk_accepted': False, 'editor_ui_accepted': False}
    try:
        heart, index = prepare(root, control)
        clean_environment = {k: v for k, v in os.environ.items()
                             if k not in ('GH_TOKEN', 'GITHUB_TOKEN', 'ACTIONS_RUNTIME_TOKEN', 'ACTIONS_ID_TOKEN_REQUEST_TOKEN')}
        go_root = Path(subprocess.check_output(['go', 'env', 'GOROOT'], text=True).strip()).resolve()
        command = [sys.executable, str(root / 'Tools/OriginalEditor/build_hosted_import_abi.py'),
            '--root', str(root), '--native-heart', str(heart),
            '--work', str(root / 'build/hosted-native-work'),
            '--evidence', str(root / 'build/hosted-native-evidence'),
            '--proof-index', str(index), '--proof-index-sha256', sha(index),
            '--go-root', str(go_root), '--go-mod-cache', str(root / 'build/hosted-go-mod'),
            '--go-build-cache', str(root / 'build/hosted-go-cache'), '--timeout', '10800']
        write(control / 'BUILD_COMMAND.json', {'argv': command, 'scope': 'ORIGINAL_NATIVE_ABI_ONLY',
            'source': os.environ['GITHUB_SHA'], 'secret_environment_removed': True})
        print('Private inputs and hosted identity verified; starting original native ABI.', flush=True)
        with (control / 'builder.stdout.log').open('xb') as out, (control / 'builder.stderr.log').open('xb') as err:
            process = subprocess.Popen(command, stdout=out, stderr=err, env=clean_environment)
            try:
                process.wait(timeout=10920)
            except subprocess.TimeoutExpired:
                # Its original signal handler drains the actual command group.
                process.send_signal(signal.SIGTERM)
                process.wait(timeout=60)
                raise RuntimeError('Original native ABI exceeded its controller deadline')
        result['builder_exit_code'] = process.returncode
        produced = json.loads((root / 'build/hosted-native-evidence/RESULT.json').read_bytes())
        require(process.returncode == 0 and produced['status'] == 'PASS', 'Original native ABI builder did not pass')
        result.update(status='PASS_NATIVE_ABI', native_result_sha256=sha(root / 'build/hosted-native-evidence/RESULT.json'))
    except BaseException as error:
        result.update(error_type=type(error).__name__, error=str(error))
    finally:
        result['finished_unix'] = time.time()
        write(control / 'RESULT.json', result)
        print('Native producer status: ' + result['status'] + '; retaining private actual evidence.', flush=True)
        result['terminal_retention'] = retain_terminal(root, control)
        try:
            raw = retain_raw(root, control)
            write(control / 'RAW_RETENTION.json', raw)
            result['raw_retention_asset'] = upload(control / 'RAW_RETENTION.json',
                'native-abi-' + os.environ['GITHUB_RUN_ID'] + '-RAW_RETENTION.json')
            print('Actual raw receipts and binaries retained privately before qualification parsing.', flush=True)
        except BaseException as error:
            result['raw_retention_error'] = {'type': type(error).__name__, 'error': str(error)}
        try:
            retention = retain(root, control, result['status'] == 'PASS_NATIVE_ABI')
            write(control / 'RETENTION.json', retention)
            retained = upload(control / 'RETENTION.json', 'native-abi-' + os.environ['GITHUB_RUN_ID'] + '-RETENTION.json')
            result['private_retention_asset'] = retained
            require(retention['qualification_status'] == 'PASS',
                    'Retained native closure failed original verification; raw bytes remain private')
        except BaseException as error:
            result.update(status='FAIL_RETENTION', retention_error_type=type(error).__name__, retention_error=str(error))
        write(control / 'FINAL.json', result)
        try:
            upload(control / 'FINAL.json', 'native-abi-' + os.environ['GITHUB_RUN_ID'] + '-FINAL.json')
        except BaseException:
            result['status'] = 'FAIL_FINAL_RECEIPT_UPLOAD'
        print(json.dumps({k: result[k] for k in ('status', 'source_sha', 'run_id', 'full_sdk_accepted', 'editor_ui_accepted')}), flush=True)
    return 0 if result['status'] == 'PASS_NATIVE_ABI' else 1


if __name__ == '__main__':
    raise SystemExit(main())
