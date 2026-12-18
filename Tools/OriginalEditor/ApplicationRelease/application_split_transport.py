"""Exact local-Mac handoff for the original SDK's independent consumer.

Transport carries bytes, permissions and literal contained aliases.  It never
transfers a compiler's physical identity, and does not confer SDK acceptance.
The historical hosted and single-Mac contracts remain separate.
"""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import shutil
import stat
import subprocess
import uuid
import zipfile

SCHEMA = 'otzaria.original-editor.local-split-host/1'
MAX_BYTES = 16 * 1024**3
MAX_NODES = 250000
REPOSITORY = 'davidpovarsky/anytype-swift'


def require(value, message):
    if not value:
        raise ValueError(message)


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(path):
    path = Path(path)
    require(path.is_file() and not path.is_symlink(), 'Missing or aliased file: ' + str(path))
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def canonical(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def write_new(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x') as stream:
        json.dump(value, stream, sort_keys=True, indent=2)
        stream.write('\n')


def read_exact(path, expected, limit=64 * 1024**2):
    path = Path(path)
    require(path.is_file() and not path.is_symlink() and 0 < path.stat().st_size <= limit
            and re.fullmatch(r'[a-f0-9]{64}', expected or '') and digest(path) == expected,
            'Exact receipt bytes are required: ' + str(path))
    return json.loads(path.read_bytes())


def safe_name(name):
    require(isinstance(name, str) and bool(name) and '\\' not in name and '\x00' not in name,
            'Invalid transport member name')
    path = PurePosixPath(name)
    require(not path.is_absolute() and str(path) == name
            and all(part not in {'', '.', '..'} for part in path.parts),
            'Transport member escapes its root')
    return path


def physical_file(path):
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path
            and path.is_file() and not path.is_symlink(), 'Aliased original physical input')
    first = path.stat()
    require(stat.S_ISREG(first.st_mode), 'Special original physical input')
    value = {'path': str(path), 'device': first.st_dev, 'inode': first.st_ino,
             'mtime_ns': first.st_mtime_ns, 'ctime_ns': first.st_ctime_ns,
             'mode': stat.S_IMODE(first.st_mode), 'links': first.st_nlink,
             'bytes': first.st_size, 'sha256': digest(path)}
    last = path.stat()
    require((first.st_dev, first.st_ino, first.st_size, first.st_mtime_ns, first.st_ctime_ns)
            == (last.st_dev, last.st_ino, last.st_size, last.st_mtime_ns, last.st_ctime_ns),
            'Original physical input changed while observed')
    return value


def tree_inventory(root):
    root = Path(root)
    require(root.is_absolute() and root.is_dir() and not root.is_symlink()
            and root.resolve(strict=True) == root, 'Transport root must be a real owned directory')
    rows = {}

    def visit(directory):
        for entry in sorted(directory.iterdir()):
            name = entry.relative_to(root).as_posix()
            safe_name(name)
            item = entry.lstat()
            mode = stat.S_IMODE(item.st_mode)
            require(not mode & ~0o777, 'Special permission bits in transport')
            if stat.S_ISLNK(item.st_mode):
                target = os.readlink(entry)
                require(target and not Path(target).is_absolute(), 'Absolute or empty transported alias')
                resolved = entry.resolve(strict=True)
                require(resolved.is_relative_to(root) and resolved != root,
                        'Transported alias escapes its payload')
                rows[name] = {'kind': 'symlink', 'mode': mode, 'target': target,
                              'resolved': resolved.relative_to(root).as_posix()}
            elif stat.S_ISDIR(item.st_mode):
                rows[name] = {'kind': 'directory', 'mode': mode}
                visit(entry)
            else:
                require(stat.S_ISREG(item.st_mode), 'Special file in transport')
                rows[name] = {'kind': 'file', 'mode': mode,
                              'bytes': item.st_size, 'sha256': digest(entry)}
            require(len(rows) <= MAX_NODES, 'Transport member bound exceeded')

    visit(root)
    validate_inventory(rows)
    return rows


def validate_inventory(rows):
    require(isinstance(rows, dict) and 0 < len(rows) <= MAX_NODES, 'Empty or oversized transport')
    total = 0
    folded = set()
    for name, row in rows.items():
        path = safe_name(name)
        require(name.casefold() not in folded, 'Case-colliding transport members')
        folded.add(name.casefold())
        require(isinstance(row, dict) and row.get('kind') in {'file', 'directory', 'symlink'}
                and type(row.get('mode')) is int and 0 <= row['mode'] <= 0o777,
                'Malformed transport inventory')
        for parent in path.parents:
            if parent != PurePosixPath('.'):
                require(str(parent) in rows and rows[str(parent)]['kind'] == 'directory',
                        'Missing directory or member nested below an alias')
        if row['kind'] == 'file':
            require(set(row) == {'kind', 'mode', 'bytes', 'sha256'}
                    and type(row['bytes']) is int and 0 <= row['bytes'] <= MAX_BYTES
                    and re.fullmatch(r'[a-f0-9]{64}', row['sha256']), 'Malformed transported file')
            total += row['bytes']
        elif row['kind'] == 'directory':
            require(set(row) == {'kind', 'mode'}, 'Malformed transported directory')
        else:
            require(set(row) == {'kind', 'mode', 'target', 'resolved'}
                    and isinstance(row['target'], str) and row['target']
                    and '\x00' not in row['target'] and not PurePosixPath(row['target']).is_absolute(),
                    'Malformed transported alias')
            safe_name(row['resolved'])
            require(row['resolved'] in rows and rows[row['resolved']]['kind'] != 'symlink',
                    'Transported alias has no contained final target')
            # Resolve the literal path against the inventory, not the receiver's
            # filesystem; reject traversal even before any destination exists.
            parts = list(path.parent.parts) if path.parent != PurePosixPath('.') else []
            for part in PurePosixPath(row['target']).parts:
                if part == '..':
                    require(parts, 'Transported alias traverses outside payload')
                    parts.pop()
                elif part != '.':
                    parts.append(part)
            current, seen = '/'.join(parts), {name}
            while current in rows and rows[current]['kind'] == 'symlink':
                require(current not in seen, 'Cyclic transported alias')
                seen.add(current)
                current = rows[current]['resolved']
            require(current == row['resolved'], 'Literal alias and resolved identity disagree')
    require(total <= MAX_BYTES, 'Transport byte bound exceeded')
    return total


def pack(root, destination):
    root, destination = Path(root), Path(destination)
    require(not destination.exists() and not destination.is_symlink()
            and not destination.is_relative_to(root), 'Archive must be new and outside payload')
    rows = tree_inventory(root)
    with zipfile.ZipFile(destination, 'x', zipfile.ZIP_DEFLATED, compresslevel=1) as archive:
        for name, row in rows.items():
            kind = row['kind']
            info = zipfile.ZipInfo(name + ('/' if kind == 'directory' else ''))
            info.create_system = 3
            info.external_attr = ({'file': stat.S_IFREG, 'directory': stat.S_IFDIR,
                                   'symlink': stat.S_IFLNK}[kind] | row['mode']) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            if kind == 'file':
                with (root / name).open('rb') as source, archive.open(info, 'w', force_zip64=True) as target:
                    shutil.copyfileobj(source, target, length=1024**2)
            else:
                archive.writestr(info, row['target'].encode() if kind == 'symlink' else b'')
    require(tree_inventory(root) == rows, 'Payload changed during transport creation')
    result = {'schema': SCHEMA, 'status': 'EXACT_BYTES_ONLY_NOT_ACCEPTANCE',
              'archive_sha256': digest(destination), 'archive_bytes': destination.stat().st_size,
              'root_mode': stat.S_IMODE(root.stat().st_mode),
              'inventory_sha256': canonical(rows), 'inventory': rows,
              'compiler_physical_identity_transferred': False}
    inspect_archive(destination, result)
    return result


def inspect_archive(path, receipt):
    require(receipt.get('schema') == SCHEMA
            and receipt.get('status') == 'EXACT_BYTES_ONLY_NOT_ACCEPTANCE'
            and receipt.get('compiler_physical_identity_transferred') is False,
            'Transport receipt cannot grant acceptance or physical identity')
    require(type(receipt.get('root_mode')) is int and 0 <= receipt['root_mode'] <= 0o777,
            'Malformed transport root permissions')
    rows = receipt.get('inventory')
    validate_inventory(rows)
    require(canonical(rows) == receipt.get('inventory_sha256')
            and Path(path).stat().st_size == receipt.get('archive_bytes')
            and digest(path) == receipt.get('archive_sha256'), 'Transport archive or inventory changed')
    with zipfile.ZipFile(path) as archive:
        infos = archive.infolist()
        expected = {name + ('/' if row['kind'] == 'directory' else '') for name, row in rows.items()}
        require(len(infos) == len(expected) and {x.filename for x in infos} == expected,
                'Unexpected, duplicate or missing archive member')
        for item in infos:
            name = item.filename.rstrip('/')
            row = rows[name]
            kind = {'file': stat.S_IFREG, 'directory': stat.S_IFDIR, 'symlink': stat.S_IFLNK}[row['kind']]
            require(item.create_system == 3 and not item.flag_bits & 1
                    and stat.S_IFMT(item.external_attr >> 16) == kind
                    and stat.S_IMODE(item.external_attr >> 16) == row['mode'],
                    'Transport member kind, encryption or mode differs')
            if row['kind'] == 'file':
                require(item.file_size == row['bytes'], 'Transport member length differs')
                with archive.open(item) as stream:
                    require(hashlib.file_digest(stream, 'sha256').hexdigest() == row['sha256'],
                            'Transport member bytes differ')
            elif row['kind'] == 'directory':
                require(item.file_size == 0 and item.is_dir(), 'Malformed archive directory')
            else:
                require(item.file_size <= 4096 and archive.read(item).decode() == row['target'],
                        'Literal transported alias differs')
    return rows


def unpack(path, receipt, destination):
    destination = Path(destination)
    require(destination.is_absolute() and destination.parent.resolve(strict=True) == destination.parent
            and not destination.exists() and not destination.is_symlink(), 'Refusing existing or aliased receive root')
    rows = inspect_archive(path, receipt)
    destination.mkdir()
    with zipfile.ZipFile(path) as archive:
        for name, row in sorted(rows.items(), key=lambda item: (len(PurePosixPath(item[0]).parts), item[0])):
            target = destination / name
            if row['kind'] == 'directory':
                target.mkdir()
            elif row['kind'] == 'file':
                with archive.open(name) as source, target.open('xb') as output:
                    shutil.copyfileobj(source, output, length=1024**2)
                target.chmod(row['mode'])
        for name, row in rows.items():
            if row['kind'] == 'symlink':
                (destination / name).symlink_to(row['target'])
                if stat.S_IMODE((destination / name).lstat().st_mode) != row['mode']:
                    os.chmod(destination / name, row['mode'], follow_symlinks=False)
        for name, row in sorted(rows.items(), reverse=True):
            if row['kind'] == 'directory':
                (destination / name).chmod(row['mode'])
    require(tree_inventory(destination) == rows, 'Received payload is not an exact independent copy')
    destination.chmod(receipt['root_mode'])
    require(stat.S_IMODE(destination.stat().st_mode) == receipt['root_mode'], 'Received root mode differs')
    return {'schema': SCHEMA, 'status': 'EXACT_TRANSPORT_RESTORED_NOT_ACCEPTANCE',
            'destination': str(destination), 'host': machine_identity(),
            'archive_sha256': receipt['archive_sha256'], 'inventory_sha256': receipt['inventory_sha256']}


def machine_identity():
    return {'system': platform.system(), 'architecture': platform.machine(), 'hostname': platform.node()}


def validate_contract(value):
    require(value.get('schema') == SCHEMA and value.get('repository') == REPOSITORY
            and value.get('acceptance') == 'PROVENANCE_ONLY_NOT_ACCEPTANCE'
            and value.get('configuration') in {'Debug-Anytype', 'Release-Anytype'}
            and value.get('platform') == 'iphonesimulator', 'Unknown split-host provenance contract')
    source = value.get('source', {})
    require(re.fullmatch(r'[a-f0-9]{40}', source.get('sha', ''))
            and re.fullmatch(r'[a-f0-9]{40}', source.get('tree', ''))
            and source.get('branch') and value.get('controller', {}).get('files'),
            'Unbound source or controller')
    controller = value['controller']
    require(set(controller) == {'sha', 'tree', 'files'}
            and re.fullmatch(r'[a-f0-9]{40}', controller['sha'])
            and re.fullmatch(r'[a-f0-9]{40}', controller['tree']), 'Malformed controller identity')
    for name, row in controller['files'].items():
        safe_name(name)
        require(name.startswith('Tools/OriginalEditor/ApplicationRelease/')
                and set(row) == {'bytes', 'sha256'} and type(row['bytes']) is int
                and (row['bytes'] > 0 or (row['bytes'] == 0 and name.endswith('.log')
                     and row['sha256'] == hashlib.sha256(b'').hexdigest()))
                and re.fullmatch(r'[a-f0-9]{64}', row['sha256']), 'Malformed exact controller file closure')
    owners = []
    for role in ('compiler', 'consumer'):
        owner = value.get(role, {})
        run = owner.get('execution_id', '')
        require(run.startswith('local-') and str(uuid.UUID(run[6:])) == run[6:],
                'Each local phase requires its actual independent UUID')
        host = owner.get('host', {})
        require(set(host) == {'system', 'architecture', 'hostname'}
                and host.get('system') == 'Darwin' and host.get('architecture') == 'arm64'
                and bool(host.get('hostname')), 'Each phase requires an actual Apple silicon host')
        root, work, evidence = (Path(owner.get(key, '')) for key in ('root', 'work', 'evidence'))
        require(all('..' not in p.parts for p in (root, work, evidence))
                and root.is_absolute() and work.is_relative_to(root / 'build')
                and evidence.is_relative_to(root / 'build') and work != evidence
                and not work.is_relative_to(evidence) and not evidence.is_relative_to(work),
                'Split-host phase paths overlap or escape their owned root')
        owners.append(owner)
    require(owners[0]['execution_id'] != owners[1]['execution_id']
            and owners[0]['host'] == owners[1]['host'] == machine_identity()
            and value.get('execution_mode') == 'isolated-single-mac-v1'
            and value.get('physical_host_independence') is False
            and owners[0]['root'] != owners[1]['root'],
            'Distinct isolated roots and one real machine are required')
    roots = [Path(o['root']) for o in owners]
    # APFS can treat different Unicode or case spellings as the same path.
    import unicodedata
    def disjoint(a,b):
        f=lambda p: Path(unicodedata.normalize('NFD',str(p)).casefold())
        require(not f(a).is_relative_to(f(b)) and not f(b).is_relative_to(f(a))
                and not (a.exists() and b.exists() and a.samefile(b)),
                'Overlapping or aliased phase directories')
    disjoint(*roots)
    for owner in owners:
        disjoint(Path(owner['work']),Path(owner['evidence']))

    require(all(not a.is_relative_to(b) for a,b in (roots, roots[::-1]))
            and all(a == a.resolve(strict=True) and a.is_dir() for a in roots)
            and not roots[0].samefile(roots[1]), 'Missing, nested or aliased roots')
    for owner,root in zip(owners,roots):
        require(all(Path(owner[k]).resolve() == Path(owner[k]) for k in ('work','evidence')),
                'Aliased work or evidence path')
        require(owner['execution_id'] != value.get('historical_execution_id'), 'Historical identity forbidden')
    require(not (roots[0]/'.git').samefile(roots[1]/'.git'), 'Same Git checkout')
    return value


def observe_checkout(root, contract, role):
    validate_contract(contract)
    require(role in {'compiler', 'consumer'}, 'Unknown phase')
    require(not any(os.environ.get(k) for k in ('GITHUB_SHA', 'GITHUB_RUN_ID', 'GITHUB_RUN_ATTEMPT')),
            'Local execution cannot borrow a hosted identity')
    owner = contract[role]
    root = Path(root)
    require(str(root) == owner['root'] and root.resolve(strict=True) == root
            and machine_identity() == owner['host'], 'Wrong real split-host owner or source path')
    def git(*args):
        return subprocess.check_output(['git', '--no-replace-objects', '-C', str(root), *args], text=True).strip()
    require(git('rev-parse', 'HEAD') == contract['source']['sha']
            and git('rev-parse', 'HEAD^{tree}') == contract['source']['tree']
            and git('branch', '--show-current') == contract['source']['branch']
            and not git('diff', '--name-only', 'HEAD'), 'Actual source checkout differs')
    controls = ('Tools/OriginalEditor', 'Tools/PinkhaSimulatorGate', 'Tools/Hanlin')
    require(not git('status', '--porcelain', '--untracked-files=all', '--', *controls),
            'Uncommitted or untracked original execution controls')
    entries = subprocess.check_output(['git', '--no-replace-objects', '-C', str(root),
                                      'ls-tree', '-rz', 'HEAD', '--', *controls]).split(b'\0')
    closure = {}
    for raw in entries:
        if not raw:
            continue
        meta, encoded = raw.split(b'\t', 1)
        mode, kind, blob = meta.decode().split()
        name = encoded.decode()
        safe_name(name)
        path = root / name
        require(kind == 'blob' and mode in {'100644', '100755'} and path.is_file()
                and not path.is_symlink() and path.resolve(strict=True) == path,
                'Missing or aliased original execution control')
        data = path.read_bytes()
        require(hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() == blob,
                'An original execution control differs from its committed source')
        closure[name] = {'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)}
    require(closure, 'Original execution control closure is empty')
    return {'schema': SCHEMA, 'role': role, 'source': contract['source'], 'owner': owner,
            'contract_sha256': canonical(contract), 'execution_controls': closure,
            'acceptance': 'PROVENANCE_ONLY_NOT_ACCEPTANCE'}


def reject_fallbacks(contract, *, consumer=False):
    compiler = Path(contract['compiler']['work'])
    require(not (compiler / 'producer-derived').exists()
            and not (compiler / 'producer-derived').is_symlink(), 'Original compiler fallback is present')
    if consumer:
        # Compiler storage is kept for finalization. Require an actual OS denial
        # for the consumer, including child processes, even on the same Mac.
        from single_mac import assert_isolation
        assert_isolation(contract)


def validate_phase_pair(handoff, result, contract):
    validate_contract(contract)
    require(handoff.get('schema') == SCHEMA and handoff.get('status') == 'COMPILER_EXPORT_READY_RUNTIME_NOT_RUN'
            and handoff.get('contract_sha256') == canonical(contract)
            and handoff.get('compiler') == contract['compiler']
            and handoff.get('intended_consumer') == contract['consumer']
            and handoff.get('native_stageb_qualified') is False,
            'Wrong or already-qualified compiler handoff')
    require(result.get('schema') == SCHEMA
            and result.get('status') == 'CONSUMER_RUNTIME_PASS_COMPILER_FINALIZATION_REQUIRED'
            and result.get('contract_sha256') == canonical(contract)
            and result.get('compiler') == contract['compiler']
            and result.get('consumer') == contract['consumer']
            and result.get('handoff_sha256') == canonical(handoff)
            and result.get('native_stageb_qualified') is False,
            'Consumer replay, source/host substitution or premature qualification')
    observations = result.get('verified_runtime_observations', [])
    require(len(observations) == 2 and {v.get('language') for v in observations} == {'en', 'he'}
            and all(v.get('status') == 'ACTUAL_IMPORT_LINK_RESOURCE_RUNTIME_PASS' for v in observations),
            'Both original EN/HE resource observations are mandatory')
    require(result.get('external_consumer_build') == 'PASS'
            and result.get('signature_verified') is True and result.get('cleanup_complete') is True,
            'Original consumer build/signature/cleanup are incomplete')
    return True
