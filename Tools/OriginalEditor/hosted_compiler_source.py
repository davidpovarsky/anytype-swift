"""Admit one reviewed Foundation ReadOptions literal without relabeling native ABI."""
import hashlib
import json
from pathlib import Path
import subprocess

from local_execution import require

BASE = 'c8ebfb37bf153e15f02d1d8f6e399e2cb5d8496a'
NATIVE = '04e0ab2c916542597a40f3a84669cee7fc44d529'
PATH = 'Anytype/Sources/ServiceLayer/Block/Pastboard/PasteboardHelper.swift'
MANIFEST = 'Tools/OriginalEditor/HostedSDK/pasteboard-read-options-source.json'
BEFORE = b'PropertyListSerialization.propertyList(from: data, options: [], format: nil)'
AFTER = b'PropertyListSerialization.propertyList(from: data, options: 0, format: nil)'


def git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args], timeout=60)


def record(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def exact_file(root, path):
    target = Path(root) / path
    require(target.is_file() and not target.is_symlink() and target.resolve() == target,
            'Compiler compatibility input is missing or aliased: ' + path)
    raw = target.read_bytes()
    require(raw == git(root, 'show', 'HEAD:' + path),
            'Compiler compatibility input differs from committed bytes: ' + path)
    return raw


def validate_change(before, after, manifest):
    require(manifest.get('schema') == 'otzaria.original-sdk-pasteboard-read-options-adoption/1'
            and manifest.get('baseline_source') == BASE and manifest.get('native_source') == NATIVE
            and manifest.get('path') == PATH
            and manifest.get('before_sources_tree') == '7916d6987efd2e877b547f965c77d6351dba7f5a'
            and manifest.get('replacement') == {'before': BEFORE.decode(), 'after': AFTER.decode()}
            and manifest.get('generated_source_changes') == 0
            and manifest.get('native_abi_input_changes') == 0 and manifest.get('public_facade_changes') == 0
            and manifest.get('native_builds_replayed') == 0
            and manifest.get('sdk_acceptance') is False and manifest.get('host_acceptance') is False,
            'Compiler compatibility source review differs or overstates acceptance')
    require(before.count(BEFORE) == 1 and after == before.replace(BEFORE, AFTER, 1)
            and record(before) == manifest['before'] and record(after) == manifest['after'],
            'Pasteboard correction differs from its exact one-literal original-source inverse')


def source_entries(root):
    entries = {}
    for entry in git(root, 'ls-tree', '-r', '-z', 'HEAD:Anytype/Sources').split(b'\0'):
        if not entry:
            continue
        identity, name = entry.split(b'\t', 1)
        require(name not in entries, 'Duplicate original source-tree entry')
        entries[name] = identity
    return entries


def validate_source_entries(before, after, manifest):
    relative = PATH.removeprefix('Anytype/Sources/').encode()
    require(set(before) == set(after) and {path for path in before if before[path] != after[path]} == {relative},
            'Another original Anytype source changed outside the reviewed compiler correction')
    require(before[relative] == ('100644 blob ' + manifest['before']['git_blob']).encode()
            and after[relative] == ('100644 blob ' + manifest['after']['git_blob']).encode(),
            'Reviewed pasteboard source kind, permissions or blob differs')


def verify(root, original):
    root, original = Path(root).resolve(), Path(original).resolve()
    original_sha = git(original, 'rev-parse', 'HEAD').decode().strip()
    require(root != original and original_sha in (BASE, NATIVE),
            'Compiler correction requires its actual original source checkout')
    raw = exact_file(root, MANIFEST)
    manifest = json.loads(raw)
    before, after = exact_file(original, PATH), exact_file(root, PATH)
    validate_change(before, after, manifest)
    require(hashlib.sha256(exact_file(root, 'Tools/OriginalEditor/public_host_contract.json')).hexdigest()
            == manifest['public_host_contract_sha256'], 'Public original SDK contract changed with a private compiler fix')
    require(git(original, 'rev-parse', 'HEAD:Anytype/Sources').decode().strip() == manifest['before_sources_tree'],
            'Actual original source tree differs from the reviewed correction baseline')
    validate_source_entries(source_entries(original), source_entries(root), manifest)
    require(not git(root, 'diff', '--name-only', 'HEAD', '--', 'Anytype/Sources').strip(),
            'Current original source changed outside its committed compiler correction')
    return {'schema': manifest['schema'], 'status': 'EXACT_PRIVATE_COMPILER_SOURCE_CORRECTION_ONLY',
            'manifest_path': MANIFEST, 'manifest_sha256': hashlib.sha256(raw).hexdigest(),
            'original_source': original_sha, 'current_source': git(root, 'rev-parse', 'HEAD').decode().strip(),
            'path': PATH, 'before': manifest['before'], 'after': manifest['after'],
            'original_sources_tree': manifest['before_sources_tree'],
            'current_sources_tree': git(root, 'rev-parse', 'HEAD:Anytype/Sources').decode().strip(),
            'verified_source_files': len(source_entries(root)),
            'public_host_contract_sha256': manifest['public_host_contract_sha256'],
            'generated_source_changes': 0, 'native_abi_input_changes': 0, 'public_facade_changes': 0,
            'native_builds_replayed': 0, 'sdk_acceptance': False, 'host_acceptance': False}
