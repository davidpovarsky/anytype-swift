"""Compose the original GlobalP2P feature without replacing Pinkha's native fork.

This writes reviewable source postimages in an owned, isolated evidence directory.
It does not commit, update a ref, build a library, or modify installed artifacts.
"""
import hashlib
import json
import os
import pathlib
import re
import subprocess

BARE = pathlib.Path('/mnt/development/projects/pinkha-noga-native-lan-49d39a71.git')
NATIVE = '16c5d90bd3393dd19eac8e6f1a69875ea12e45d1'
BASE = '5ffd2854e89ccd723fee0106d8d2b6719f019481'
FEATURE = '5e5c5ab0c93df687d2781c7c4de0af2016ca8a36'
SYNC_BASE = '5d71ccad5db77997df2d2426011ebae4e7600d98'
SYNC_TARGET = 'cac06e198520da81c8c7c17a4a0cb4c4f1a74626'
ROOT = pathlib.Path('/mnt/development/projects/pinkha-noga-native-lan-49d39a71/evidence/upstream-composition')
PROPOSAL = ROOT / 'heart-globalp2p-proposal03'
OUT = ROOT / 'feature-source04'
GENERATED = {'clientlibrary/service/service.pb.go', 'pb/commands.pb.go',
             'pb/events.pb.go', 'pb/service/service.pb.go', 'docs/proto.md'}


def git(*args, input=None):
    return subprocess.check_output(['git', '--git-dir=' + str(BARE), *args], input=input)


def record(raw, mode):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest(), 'mode': mode}


def write(rel, raw, mode, origin, records):
    assert mode in ('100644', '100755')
    path = OUT / 'source' / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as f:
        f.write(raw)
    path.chmod(0o755 if mode == '100755' else 0o644)
    records[rel] = {**record(raw, mode), 'origin': origin}


def module_lines(raw):
    result = {}
    for line in raw.decode().splitlines():
        m = re.fullmatch(r'\s+([^\s]+)\s+(v[^\s]+)(\s*(?://.*)?)', line)
        if m:
            assert m[1] not in result
            result[m[1]] = line
    return result


def merged_module():
    native = git('show', NATIVE + ':heart/go.mod')
    old = module_lines(git('show', BASE + ':go.mod'))
    new = module_lines(git('show', FEATURE + ':go.mod'))
    current = module_lines(native)
    changed = {k: v for k, v in new.items() if old.get(k) != v}
    lines = native.decode().splitlines()
    additions = []
    for name, line in changed.items():
        if name in current:
            assert lines.count(current[name]) == 1
            lines[lines.index(current[name])] = line
        else:
            additions.append(line)
    # Only additions from the original feature are added; all other native
    # dependency requirements and replacements remain byte-identical.
    if additions:
        lines += ['', 'require (', *sorted(additions), ')']
    result = ('\n'.join(lines) + '\n').encode()
    after = module_lines(result)
    for name in current.keys() - changed.keys():
        assert after[name] == current[name]
    for name in ('github.com/anyproto/any-block', 'github.com/anyproto/any-store',
                 'github.com/anyproto/any-store/v2', 'github.com/anyproto/tantivy-go'):
        assert after[name] == current[name]
    assert after['github.com/anyproto/any-sync'].split()[1] == 'v0.13.11'
    return result, sorted(changed)


def union_sums(*raws):
    seen = {}
    for raw in raws:
        for line in raw.decode().splitlines():
            module, version, value = line.split()
            key = (module, version)
            assert key not in seen or seen[key] == value, ('checksum conflict', key)
            seen[key] = value
    return (''.join(' '.join((*key, value)) + '\n' for key, value in sorted(seen.items()))).encode()


def resolve_tree_imports(raw):
    text = raw.decode()
    blocks = re.findall(r'^<<<<<<< native16c5\n(.*?)^\|\|\|\|\|\|\| comparison-pre-GlobalP2P5ffd\n(.*?)^=======\n(.*?)^>>>>>>> official-feature5e5c\n', text, re.M | re.S)
    assert len(blocks) == 2
    assert blocks[0] == ('\t"errors"\n', '', '\t"fmt"\n')
    assert blocks[1] == ('\t"github.com/anyproto/anytype-heart/space/spacecore/typeprovider"\n', '', '\t"github.com/anyproto/anytype-heart/space/clientspace"\n')
    text = re.sub(r'^<<<<<<< native16c5\n(.*?)^\|\|\|\|\|\|\| comparison-pre-GlobalP2P5ffd\n(.*?)^=======\n(.*?)^>>>>>>> official-feature5e5c\n', lambda m: m[1] + m[3], text, flags=re.M | re.S)
    assert not re.search(r'^(<<<<<<<|=======|>>>>>>>)', text, re.M)
    return text.encode()


def main():
    assert git('rev-parse', 'refs/heads/codex/pinkha-v3-noga-ios-discovery-20261213').decode().strip() == NATIVE
    proposal = json.loads((PROPOSAL / 'COMPOSITION.json').read_bytes())
    assert proposal['native'] == NATIVE and proposal['comparedReleaseBase'] == BASE and proposal['officialTarget'] == FEATURE
    OUT.mkdir()
    (OUT / '.storage-pin').write_text('Noga current native source composition. Preserve until explicit handoff.\n')
    records = {}
    decisions = {}
    changed_modules = []
    for rel, row in proposal['files'].items():
        kind = row['disposition']
        if kind in ('retain-native', 'already-identical'):
            continue
        if rel in GENERATED:
            decisions[rel] = 'Regenerate from canonical merged inputs with the pinned original producer; no hand edit.'
            continue
        if rel == 'go.mod':
            raw, changed_modules = merged_module()
            origin = 'Original feature requirement delta applied by module key; other native requirements/replacements preserved.'
        elif rel == 'go.sum':
            raw = union_sums(git('show', NATIVE + ':heart/go.sum'), git('show', FEATURE + ':go.sum'))
            origin = 'Union of original native and feature checksums; no newly fabricated or contradictory digest.'
        elif rel == 'core/block/object/treemanager/treemanager.go':
            raw = resolve_tree_imports((PROPOSAL / 'merged' / rel).read_bytes())
            origin = 'Original feature body merged with retained Pinkha witness body; union of two import-only conflicts.'
        elif kind == 'text-merged':
            raw = (PROPOSAL / 'merged' / rel).read_bytes()
            origin = 'git merge-file of exact native/base/feature inputs; reviewed semantic delta.'
        elif kind == 'adopt-official' or rel == 'docs/AccountDeviceP2P.md':
            raw = git('cat-file', 'blob', row['official']['blob'])
            origin = FEATURE + ':' + rel
        else:
            raise AssertionError((rel, kind))
        mode = (row['native'] or row['official'])['mode']
        write('heart/' + rel, raw, mode, origin, records)
    # Adopt the exact declared original any-sync release dependency. Every
    # native file outside that release delta, including witness_read.go, stays.
    names = git('diff', '--name-only', '-z', SYNC_BASE, SYNC_TARGET).split(b'\0')
    sync_paths = []
    for name in names:
        if not name:
            continue
        rel = name.decode()
        native_entry = git('ls-tree', NATIVE, '--', 'sync/' + rel)
        base_entry = git('ls-tree', SYNC_BASE, '--', rel)
        assert bool(native_entry) == bool(base_entry), rel
        if base_entry:
            assert git('show', NATIVE + ':sync/' + rel) == git('show', SYNC_BASE + ':' + rel), rel
        raw = git('show', SYNC_TARGET + ':' + rel)
        meta = git('ls-tree', SYNC_TARGET, '--', rel).decode().split()
        write('sync/' + rel, raw, meta[0], SYNC_TARGET + ':' + rel, records)
        sync_paths.append(rel)
    assert git('rev-parse', 'refs/heads/codex/pinkha-v3-noga-ios-discovery-20261213').decode().strip() == NATIVE
    producer = pathlib.Path(__file__).read_bytes() if '__file__' in globals() else b''
    result = {'state': 'SOURCE_POSTIMAGES_GENERATION_PENDING_NOT_COMMITTED_OR_COMPILED',
              'native': NATIVE, 'featureComparisonBase': BASE, 'feature': FEATURE,
              'commonAncestorWithNativeAsserted': False,
              'syncBase': SYNC_BASE, 'syncTarget': SYNC_TARGET, 'syncChangedPaths': sync_paths,
              'featureRequirementChanges': changed_modules,
              'postimages': records, 'pending': decisions,
              'upstreamLateFixesPending': ['840697460588f3d2cf43ec6d5b878bdcc6fa0b5c', '0ba57a410ead5db57d3af4ed118f60392e84ea00'],
              'nativeRefsUnchanged': True, 'producerSHA256': hashlib.sha256(producer).hexdigest()}
    raw = (json.dumps(result, sort_keys=True, indent=2) + '\n').encode()
    (OUT / 'COMPOSITION.json').write_bytes(raw)
    print(json.dumps({'path': str(OUT), 'postimages': len(records), 'pending': sorted(decisions),
                      'syncChanged': len(sync_paths), 'receiptSHA256': hashlib.sha256(raw).hexdigest()}))


if __name__ == '__main__':
    main()
