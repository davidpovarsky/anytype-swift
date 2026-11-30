"""Immutable private draft transport; no artifact is published by this module."""
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import tarfile

REPOSITORY = 'davidpovarsky/anytype-swift'
RELEASE = 462283820
TAG = 'otzaria-hosted-abi-inputs-20261129-70cc7fe2'
BASE = '52a62b04817d279ed560396fa5f57a1662372ace'


def require(value, reason):
    if not value:
        raise RuntimeError(reason)


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')


def api(endpoint):
    result = subprocess.run(['gh', 'api', endpoint], capture_output=True, timeout=60)
    require(result.returncode == 0, 'Authenticated GitHub metadata request failed: ' + endpoint)
    return json.loads(result.stdout)


def private_release():
    value = api('repos/' + REPOSITORY + '/releases/' + str(RELEASE))
    require(value['id'] == RELEASE and value['draft'] is True and value['tag_name'] == TAG
            and value['target_commitish'] == BASE, 'Input/output release must remain its exact private draft')
    return value


def asset_present(expected):
    matches = [x for x in private_release()['assets'] if x['id'] == expected['id']]
    require(len(matches) == 1 and all(matches[0][k] == expected[k] for k in ('name', 'size', 'digest'))
            and matches[0]['state'] == 'uploaded'
            and re.fullmatch(r'sha256:[a-f0-9]{64}', expected['digest']),
            'Pinned private asset identity, bytes or digest differs')
    return matches[0]


def download(expected, path):
    asset_present(expected)
    require(not path.exists(), 'Private transport destination must be fresh')
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as output:
        result = subprocess.run(['gh', 'api', 'repos/' + REPOSITORY + '/releases/assets/' + str(expected['id']),
            '-H', 'Accept: application/octet-stream'], stdout=output, stderr=subprocess.PIPE, timeout=1200)
    require(result.returncode == 0 and path.stat().st_size == expected['size']
            and sha(path) == expected['digest'].removeprefix('sha256:'), 'Downloaded private asset differs')
    return path


def upload_error_metadata(result):
    """Retain bounded error enums/status, never raw API output or credentials."""
    detail = {'returncode': result.returncode}
    match = re.search(rb'\(HTTP ([1-5][0-9]{2})\)', result.stderr[:16384])
    if match:
        detail['http_status'] = int(match.group(1))
    if len(result.stdout) <= 16384:
        try:
            body = json.loads(result.stdout)
        except (ValueError, UnicodeError, RecursionError):
            body = {}
        if isinstance(body, dict) and isinstance(body.get('errors'), list):
            errors = []
            for item in body['errors'][:8]:
                if isinstance(item, dict):
                    allowed = {'resource': {'ReleaseAsset'}, 'code': {'already_exists'}, 'field': {'name'}}
                    safe = {key: item[key] for key, values in allowed.items()
                            if isinstance(item.get(key), str) and item[key] in values}
                    if safe:
                        errors.append(safe)
            if errors:
                detail['errors'] = errors
    else:
        detail['body_omitted_over_bytes'] = 16384
    return detail


def upload(path, name):
    release = private_release()
    require(re.fullmatch(r'[A-Za-z0-9._-]+', name)
            and not any(x['name'].casefold() == name.casefold() for x in release['assets']),
            'Private artifact name is unsafe or already exists; no replacement allowed')
    digest = sha(path)
    result = subprocess.run(['gh', 'api', '--method', 'POST',
        'https://uploads.github.com/repos/' + REPOSITORY + '/releases/' + str(RELEASE) + '/assets?name=' + name,
        '-H', 'Content-Type: application/octet-stream', '--input', str(path)],
        capture_output=True, timeout=1800)
    require(result.returncode == 0, 'Private draft artifact upload failed: '
            + json.dumps(upload_error_metadata(result), sort_keys=True))
    value = json.loads(result.stdout)
    require(value['state'] == 'uploaded' and value['size'] == path.stat().st_size
            and value['digest'] == 'sha256:' + digest, 'Private uploaded digest or byte count differs')
    expected = {key: value[key] for key in ('id', 'name', 'size', 'digest', 'state')}
    asset_present(expected)
    return expected


class Parts(io.RawIOBase):
    def __init__(self, directory, prefix):
        self.directory, self.prefix, self.parts = directory, prefix, []
        self.position, self.size, self.stream, self.path = 0, 0, None, None

    def writable(self):
        return True

    def tell(self):
        return self.position

    def write(self, data):
        view = memoryview(data)
        while view:
            if self.stream is None:
                require(shutil.disk_usage(self.directory).free > 2 * 1024**3,
                        'Private transport cannot fit its next bounded 1800MiB part')
                self.path = self.directory / (self.prefix + '.tar.gz.part%04d' % (len(self.parts) + 1))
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
        if self.stream:
            self.stream.close()
            self.stream = None
            self.parts.append(upload(self.path, self.path.name))
            self.path.unlink()  # Only this producer's closed, server-digest-verified part.


def archive_current(directory, files, prefix, scope):
    rows = []
    for path in sorted(set(Path(p) for p in files)):
        require(path.is_absolute() and path.resolve() == path and path.is_file() and not path.is_symlink()
                and '.git' not in path.parts and '.ssh' not in path.parts,
                'Only actual noncredential regular artifacts may enter private retention')
        rows.append({'original_path': str(path), 'member': 'files/' + str(path).lstrip('/'),
                     'bytes': path.stat().st_size, 'sha256': sha(path)})
    index = directory / (prefix + '-INDEX.json')
    write(index, {'schema': 'otzaria.private-original-sdk-file-closure/1', 'scope': scope,
                  'source_sha': os.environ['GITHUB_SHA'], 'run_id': os.environ['GITHUB_RUN_ID'],
                  'files': rows, 'acceptance_inferred': False})
    parts = Parts(directory, prefix)
    with tarfile.open(fileobj=parts, mode='w|gz', compresslevel=3) as archive:
        for row in rows:
            path = Path(row['original_path'])
            require(path.stat().st_size == row['bytes'] and sha(path) == row['sha256'],
                    'An actual artifact changed before private retention')
            archive.add(path, arcname=row['member'], recursive=False)
        archive.add(index, arcname='FILE_INDEX.json', recursive=False)
    parts.finish_part()
    return {'schema': 'otzaria.private-original-sdk-transport/1', 'scope': scope,
        'source_sha': os.environ['GITHUB_SHA'], 'run_id': os.environ['GITHUB_RUN_ID'],
        'release_id': RELEASE, 'draft': True, 'parts': parts.parts, 'compressed_bytes': parts.position,
        'index_sha256': sha(index), 'file_count': len(rows),
        'uncompressed_bytes': sum(x['bytes'] for x in rows), 'acceptance_inferred': False}


class InputParts(io.RawIOBase):
    """Read exact authenticated private parts without a second expanded copy."""
    def __init__(self, expected):
        self.expected, self.completed, self.process = expected, [], None
        self.hasher, self.size = None, 0

    def readable(self):
        return True

    def read(self, length=-1):
        require(length >= 0, 'Unbounded private input stream read refused')
        result = bytearray()
        while len(result) < length:
            if self.process is None:
                if len(self.completed) == len(self.expected):
                    break
                item = self.expected[len(self.completed)]
                asset_present(item)
                self.process = subprocess.Popen(['gh', 'api', 'repos/' + REPOSITORY + '/releases/assets/' + str(item['id']),
                    '-H', 'Accept: application/octet-stream'], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
                self.hasher, self.size = hashlib.sha256(), 0
            data = self.process.stdout.read(min(length - len(result), 1024 * 1024))
            if data:
                self.hasher.update(data)
                self.size += len(data)
                require(self.size <= self.expected[len(self.completed)]['size'], 'Private input part exceeds its pinned size')
                result.extend(data)
            else:
                item = self.expected[len(self.completed)]
                require(self.process.wait(timeout=30) == 0 and self.size == item['size']
                        and 'sha256:' + self.hasher.hexdigest() == item['digest'],
                        'Private streamed input part differs from its pinned digest')
                self.process.stdout.close()
                self.completed.append(item)
                self.process = None
        return bytes(result)

    def drain(self):
        while self.read(1024 * 1024):
            pass


def restore_native(retention, native_root, sdk_root, evidence, *, physical_reads=None):
    require(retention['scope'] == 'ACTUAL_ORIGINAL_NATIVE_COMPLETE_CLOSURE'
            and retention['qualification_status'] == 'PASS', 'Only the complete qualified native closure may be restored')
    stream = InputParts(retention['parts'])
    observed, index = {}, None
    owned = native_root.resolve()
    external = (Path('/Applications/Xcode_27.app'), Path('/Users/runner/hostedtoolcache'))
    # The actual retained producer resolves setup-python to this framework
    # executable. It is compared only; absent external files are never restored.
    external_files = {Path('/Library/Frameworks/Python.framework/Versions/3.12/bin/python3.12')}
    with tarfile.open(fileobj=stream, mode='r|gz') as archive:
        for member in archive:
            require(member.isfile() and member.name not in observed and not member.name.startswith('/'),
                    'Private native transport contains nonregular or duplicate members')
            if member.name == 'CLOSURE-FILE_INDEX.json':
                require(index is None and member.size <= 64 * 1024**2, 'Native transport index is repeated or unbounded')
                raw = archive.extractfile(member).read()
                require(hashlib.sha256(raw).hexdigest() == retention['index_sha256'], 'Native transport index digest differs')
                index = json.loads(raw)
                write(evidence / 'NATIVE_RETAINED_FILE_INDEX.json', index)
                continue
            pure = PurePosixPath(member.name)
            require(pure.parts[0] == 'files' and '..' not in pure.parts and '\\' not in member.name
                    and str(pure) == member.name, 'Unsafe native transport member path')
            path = Path('/' + str(pure.relative_to('files')))
            require(path.resolve() == path and '.git' not in path.parts and '.ssh' not in path.parts
                    and not path.is_relative_to(sdk_root), 'Native transport cannot alter source-control/credential/current SDK paths')
            local = path.is_relative_to(owned)
            require(local or path in external_files or any(path.is_relative_to(p) for p in external),
                    'Native transport references an unreviewed external path')
            require(not member.mode & ~0o777, 'Native transport contains privileged filesystem mode bits')
            read_path = physical_reads.read_path(path, member.size) if physical_reads is not None else path
            exists = read_path.exists()
            if exists:
                require(read_path.is_file() and not read_path.is_symlink(), 'Native restore target is not a regular existing file')
            else:
                require(local, 'A pinned installed toolchain file is absent; it cannot be synthesized from retention')
                path.parent.mkdir(parents=True, exist_ok=True)
            digest, count = hashlib.sha256(), 0
            source = archive.extractfile(member)
            with (read_path.open('rb') if exists else path.open('xb')) as target:
                while data := source.read(1024 * 1024):
                    count += len(data)
                    digest.update(data)
                    if exists:
                        require(target.read(len(data)) == data, 'Existing source/toolchain bytes differ from the real producer: ' + str(path))
                    else:
                        target.write(data)
                if exists:
                    require(target.read(1) == b'', 'Existing source/toolchain has additional bytes')
                if physical_reads is not None:
                    physical_reads.observe_stream(path, target, count, digest.hexdigest())
            require(count == member.size, 'Native archive member stream was truncated')
            if not exists:
                path.chmod(member.mode)
            observed[member.name] = {'original_path': str(path), 'member': member.name,
                                     'bytes': count, 'sha256': digest.hexdigest()}
    stream.drain()
    require(index is not None and index['schema'] == 'otzaria.actual-hosted-file-transport/1'
            and index['producer_source_sha'] == retention['source_sha']
            and index['files'] == sorted(observed.values(), key=lambda row: row['original_path'])
            and len(observed) == retention['file_count']
            and sum(row['bytes'] for row in observed.values()) == retention['uncompressed_bytes'],
            'Native restored member closure differs from the actual immutable transport index')
    result = {'status': 'EXACT_PRIVATE_NATIVE_CLOSURE_RESTORED', 'files': len(observed),
            'bytes': retention['uncompressed_bytes'], 'parts': stream.completed,
            'installed_toolchains_verified_without_overwriting': True, 'private_release_still_draft': private_release()['draft']}
    if physical_reads is not None:
        result['installed_toolchain_physical_reads'] = physical_reads.finish(retention, observed)
    return result
