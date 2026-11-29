"""Private transport safety controls. No remote assets or native acceptance."""
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tarfile
import tempfile

import argparse
parser = argparse.ArgumentParser(__doc__)
parser.add_argument('--evidence', type=Path, required=True)
args = parser.parse_args()
base = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('transport_under_review', base / 'hosted_private_transport.py')
transport = importlib.util.module_from_spec(spec)
spec.loader.exec_module(transport)
results = []


def exercise(kind):
    with tempfile.TemporaryDirectory(prefix='otzaria-private-transport-') as temporary:
        # Darwin exposes temporary directories through /var -> /private/var.
        # Positive fixtures must supply the same canonical paths as production.
        native = Path(temporary).resolve() / 'native'
        sdk = native / 'candidate'
        evidence = sdk / 'build/control'
        evidence.mkdir(parents=True)
        existing = native / 'existing.txt'
        existing.write_bytes(b'original exact bytes\n')
        protected = sdk / 'protected.swift'
        protected.write_bytes(b'original SDK source\n')
        target = native / 'build/restored.bin'
        values = [(existing, existing.read_bytes()), (target, b'PRIVATE_TRANSPORT_FIXTURE_NOT_A_NATIVE_BINARY\x00\xff')]
        if kind == 'existing_mismatch':
            values[0] = (existing, b'changed bytes\n')
        if kind == 'current_sdk':
            values.append((protected, b'forbidden replacement\n'))
        if kind == 'git_configuration':
            values.append((native / '.git/config', b'forbidden Git configuration\n'))
        if kind == 'noncanonical_parent':
            alias = native.parent / 'native-alias'
            alias.symlink_to(native, target_is_directory=True)
            values.append((alias / 'build/aliased.bin', b'forbidden aliased target\n'))
        index_rows = [{'original_path': str(path), 'member': 'files/' + str(path).lstrip('/'),
                       'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()} for path, data in values]
        index = {'schema': 'otzaria.actual-hosted-file-transport/1', 'producer_source_sha': 'a' * 40,
                 'files': sorted(index_rows, key=lambda row: row['original_path']),
                 'scope': 'ACTUAL_ORIGINAL_NATIVE_COMPLETE_CLOSURE', 'acceptance_inferred': False}
        encoded = (json.dumps(index, indent=2, sort_keys=True) + '\n').encode()
        output = io.BytesIO()
        with tarfile.open(fileobj=output, mode='w:gz') as archive:
            for path, data in values:
                member = tarfile.TarInfo('files/' + str(path).lstrip('/'))
                member.size, member.mode = len(data), 0o755
                archive.addfile(member, io.BytesIO(data))
            if kind == 'traversal':
                member = tarfile.TarInfo('files/' + str(native).lstrip('/') + '/../outside')
                member.size = 4
                archive.addfile(member, io.BytesIO(b'nope'))
            if kind == 'symlink':
                member = tarfile.TarInfo('files/' + str(native).lstrip('/') + '/alias')
                member.type, member.linkname = tarfile.SYMTYPE, str(existing)
                archive.addfile(member)
            if kind == 'duplicate':
                member = tarfile.TarInfo(index_rows[0]['member'])
                member.size = len(values[0][1])
                archive.addfile(member, io.BytesIO(values[0][1]))
            member = tarfile.TarInfo('CLOSURE-FILE_INDEX.json')
            member.size = len(encoded)
            archive.addfile(member, io.BytesIO(encoded))

        class FixtureInput(io.BytesIO):
            def __init__(self, expected):
                super().__init__(output.getvalue())
                self.completed = expected

            def drain(self):
                self.read()

        transport.InputParts = FixtureInput
        transport.private_release = lambda: {'draft': True}
        receipt = {'scope': 'ACTUAL_ORIGINAL_NATIVE_COMPLETE_CLOSURE', 'qualification_status': 'PASS',
                   'source_sha': 'a' * 40, 'parts': [], 'file_count': len(values),
                   'uncompressed_bytes': sum(len(data) for _, data in values),
                   'index_sha256': hashlib.sha256(encoded).hexdigest()}
        if kind == 'index_digest':
            receipt['index_sha256'] = '0' * 64
        try:
            result = transport.restore_native(receipt, native, sdk, evidence)
        except RuntimeError as error:
            assert kind != 'exact', str(error)
            assert existing.read_bytes() == b'original exact bytes\n'
            assert protected.read_bytes() == b'original SDK source\n'
            results.append({'case': kind, 'status': 'PASS_REJECTED', 'reason': str(error)})
        else:
            assert kind == 'exact'
            assert result['files'] == 2 and target.read_bytes() == values[1][1]
            assert target.stat().st_mode & 0o777 == 0o755
            results.append({'case': kind, 'status': 'PASS_EXACT_BYTES_AND_MODE'})


for case in ('exact', 'existing_mismatch', 'current_sdk', 'git_configuration', 'noncanonical_parent', 'traversal', 'symlink', 'duplicate', 'index_digest'):
    exercise(case)
result = {'schema': 'otzaria.private-sdk-transport-controls/1', 'status': 'PASS', 'cases': results,
          'remote_downloads': 0, 'native_tests': 0, 'sdk_acceptance': False,
          'source_sha256': hashlib.sha256((base / 'hosted_private_transport.py').read_bytes()).hexdigest()}
args.evidence.parent.mkdir(parents=True, exist_ok=True)
args.evidence.write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result))
