#!/usr/bin/env python3
"""Owned compile-only custody; never execute the resulting SDK test binary."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
from datetime import datetime, timezone

SOURCE = Path('/mnt/development/projects/pro02-managed-live-network-acceptance-20261202')
SERVICES = Path('/mnt/development/projects/pro02-managed-network-services-20261202')
EVIDENCE = Path('/mnt/development/projects/evidence/pro02-managed-live-network-acceptance-20261202/compile-r2')
PRIOR = EVIDENCE.parent / 'compile-r1'
SOURCE_COMMIT = '63a438a60e0d7eabd0e003532d1fa98b4a5b3ebd'
BASE = '2d52239d1e6fce1a76c3eaee5cfd4ec283f8bffb'
PINS = {'native': SOURCE_COMMIT, 'node': 'c5611f06d1df51473a1bf578c286485a09c0065b',
        'coordinator': '7948962800b7662dcf4ba0e224bf38fcc5e83877',
        'consensus': '9f3486a3e2ba0a50855db4b50c5ef71a3f362ba5'}
GO = Path('/home/ubuntu/go/pkg/mod/golang.org/toolchain@v0.0.1-go1.27.4.linux-amd64/bin/go')
GO_SHA = 'de0ae3e082ce7599eae4fb69fa2ef1e43b8f31ffd3fce62cdf81930aa9005050'
WORK = EVIDENCE / 'live-acceptance.go.work'
BINARY = EVIDENCE / 'server-live.test'
MODULES = [SOURCE / p for p in ('sync', 'heart', 'any', 'any/.runtime-artifacts/sdk-source')]
MODULES += [SERVICES / 'sources' / n for n in ('node', 'coordinator', 'consensus')]
CHANGED_PATHS = {'any/internal/server/unified_managed_account_acl_peer_test.go',
                 'Tools/ManagedDocuments/Native/ManagedNetworkAuthorization/LIVE-ACL.md'}
SELECTOR = 'TestUnifiedManagedAccountACLRevocationAcrossPeers'
TAGS = 'mobile,pinkha_managed_live_acl_acceptance'
REFERENCE_FILES = {
    SERVICES / 'evidence/result-build-online.json': '12e0c0c9805ea9ea53e1ffc0cdc626ef23a31b04844edb1872091a2ec4fb90a7',
    SERVICES / 'evidence/module-graph-online-for-build.log': 'd800d277b2b8225c8954d1f1788d381b0fb81e3104704bd6b71ec6097459ae57',
    SERVICES / 'live-original.go.work': 'c7384735e21528de36bc22583192aadf9b9cddeafa2152d1cf838f3323b7d1d5',
    SERVICES / 'live-original.go.work.sum': '85f7dd94c4a27705af3ef7540cc374d0d4abbbb355ef9f6013b45ad09a663bc2',
    EVIDENCE.parent / 'source-intake.json': 'aaf3544c00fdf6633eba26573e4e1df270f700ef58bf0dbb0a16f49ce80f4164',
    PRIOR / 'prepare-result.json': 'e3fbf47123be3b352888cdd49c36a73ed52c47c21c7409c2fb43dda7f87eb894',
}

def utc():
    return datetime.now(timezone.utc).isoformat()

def digest_bytes(body):
    return hashlib.sha256(body).hexdigest()

def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for part in iter(lambda: f.read(1024 * 1024), b''):
            h.update(part)
    return h.hexdigest()

def write_json(path, value):
    with Path(path).open('x') as f:
        json.dump(value, f, indent=2, ensure_ascii=True)
        f.write('\n')

def git(path, *args, binary=False):
    return subprocess.check_output(['git', '-C', str(path), *args], text=not binary, timeout=60)

def resource_state():
    v = os.statvfs(EVIDENCE.parent)
    mem = dict(line.split(':', 1) for line in Path('/proc/meminfo').read_text().splitlines())
    return {'at': utc(), 'uid': os.getuid(), 'freeDiskBytes': v.f_bavail * v.f_frsize,
            'memoryAvailable': mem['MemAvailable'].strip(), 'load': os.getloadavg()}

def pinned_inventory(path, name):
    entries = []
    for raw in git(path, 'ls-tree', '-rz', 'HEAD', binary=True).split(b'\0'):
        if not raw:
            continue
        meta, raw_name = raw.split(b'\t', 1)
        mode, kind, oid = meta.split(b' ')
        rel = os.fsdecode(raw_name)
        if name == 'native' and rel.split('/', 1)[0] not in {'any', 'heart', 'sync'}:
            continue
        p = path / rel
        if mode == b'120000' and kind == b'blob':
            if not p.is_symlink():
                raise RuntimeError('Missing original symlink: ' + str(p))
            body = os.fsencode(os.readlink(p))
        elif mode in {b'100644', b'100755'} and kind == b'blob':
            if not p.is_file() or p.is_symlink():
                raise RuntimeError('Missing exact original source: ' + str(p))
            if bool(p.stat().st_mode & 0o111) != (mode == b'100755'):
                raise RuntimeError('Original executable mode mismatch: ' + str(p))
            body = p.read_bytes()
        else:
            raise RuntimeError('Unhandled original Git mode: ' + str(p))
        if hashlib.sha1(b'blob ' + str(len(body)).encode() + b'\0' + body).hexdigest() != oid.decode():
            raise RuntimeError('Original source body changed: ' + str(p))
        entries.append({'path': rel, 'mode': mode.decode(), 'gitBlob': oid.decode(),
                        'bytes': len(body), 'sha256': digest_bytes(body)})
    return entries

def source_state():
    result = {'repositories': {}, 'originalLocks': {}}
    for name, pin in PINS.items():
        path = SOURCE if name == 'native' else SERVICES / 'sources' / name
        head = git(path, 'rev-parse', 'HEAD').strip()
        status = git(path, 'status', '--porcelain=v1', '-uno')
        if head != pin or status:
            raise RuntimeError('Source pin/status changed for ' + name)
        entries = pinned_inventory(path, name)
        if name == 'native' and len(entries) != 5259:
            raise RuntimeError('Native module inventory must have exactly 5259 original files')
        result['repositories'][name] = {'path': str(path), 'commit': head,
            'tree': git(path, 'rev-parse', 'HEAD^{tree}').strip(), 'trackedStatus': status,
            'entries': entries, 'fileCount': len(entries), 'totalBytes': sum(x['bytes'] for x in entries)}
    delta = {os.fsdecode(p) for p in git(SOURCE, 'diff', '--name-only', '-z', BASE, SOURCE_COMMIT, binary=True).split(b'\0') if p}
    if delta != CHANGED_PATHS:
        raise RuntimeError('Native production delta differs from the two reviewed fixture/guide paths')
    for module in MODULES:
        for name in ('go.mod', 'go.sum'):
            p = module / name
            result['originalLocks'][str(p)] = {'bytes': p.stat().st_size, 'sha256': sha(p)}
    for name in ('go.work', 'go.work.sum'):
        p = SOURCE / name
        result['originalLocks'][str(p)] = {'bytes': p.stat().st_size, 'sha256': sha(p)}
    if len(result['originalLocks']) != 16:
        raise RuntimeError('Missing one of 16 original module/workspace locks')
    for p, expected in REFERENCE_FILES.items():
        if sha(p) != expected:
            raise RuntimeError('Original source/build custody changed: ' + str(p))
    if sha(GO) != GO_SHA:
        raise RuntimeError('Original Go toolchain bytes changed')
    result['nativeProductionUnchangedFrom'] = BASE
    result['nativeDelta'] = sorted(delta)
    return result

def env():
    values = os.environ.copy()
    values.update({'GOTOOLCHAIN': 'local', 'GOPATH': '/home/ubuntu/go',
        'GOMODCACHE': '/home/ubuntu/go/pkg/mod', 'GOCACHE': '/home/ubuntu/.cache/go-build',
        'GOMAXPROCS': '2', 'GOMEMLIMIT': '2GiB', 'GOOS': 'linux', 'GOARCH': 'amd64',
        'CGO_ENABLED': '1', 'GOFLAGS': '-mod=readonly', 'GOWORK': str(WORK),
        'GOPROXY': 'off', 'GOSUMDB': 'sum.golang.org'})
    return values

def command(name, args, timeout):
    log = EVIDENCE / (name + '.log')
    started = utc()
    before = resource_state()
    start = time.monotonic()
    with log.open('xb') as output:
        p = subprocess.Popen(args, cwd=SOURCE / 'any', env=env(), stdout=output, stderr=subprocess.STDOUT,
                             start_new_session=True)
        write_json(EVIDENCE / (name + '.process.json'), {'pid': p.pid, 'command': args,
            'startedAt': started, 'startTicks': Path('/proc/' + str(p.pid) + '/stat').read_text().split()[21]})
        try:
            code = p.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            import signal
            os.killpg(p.pid, signal.SIGTERM)
            try:
                code = p.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid, signal.SIGKILL)
                code = p.wait(timeout=10)
            write_json(EVIDENCE / (name + '.timeout.json'), {'timeoutSeconds': timeout, 'exitCode': code})
    result = {'command': args, 'cwd': str(SOURCE / 'any'), 'startedAt': started, 'endedAt': utc(),
              'exitCode': code, 'wallSeconds': time.monotonic() - start,
              'logSHA256': sha(log), 'logBytes': log.stat().st_size,
              'resourcesBefore': before, 'resourcesAfter': resource_state()}
    write_json(EVIDENCE / (name + '.json'), result)
    return result

def json_stream(path):
    text = path.read_text()
    decoder = json.JSONDecoder()
    off, result = 0, []
    while off < len(text):
        while off < len(text) and text[off].isspace():
            off += 1
        if off == len(text):
            break
        item, off = decoder.raw_decode(text, off)
        if not isinstance(item, dict) or item.get('Error'):
            raise RuntimeError('Invalid/error module graph entry')
        result.append(item)
    return result

def canonical_graph(modules):
    """Retain all emitted non-filesystem fields; normalize only original path relocation."""
    old = str(SERVICES / 'sources/native')
    new = str(SOURCE)
    def walk(value):
        if isinstance(value, dict):
            return {k: walk(v) for k, v in value.items() if k not in {'Dir', 'GoMod'}}
        if isinstance(value, list):
            return [walk(v) for v in value]
        if isinstance(value, str):
            for prefix in (old, new):
                if value == prefix or value.startswith(prefix + '/'):
                    return '@native' + value[len(prefix):]
        return value
    return sorted([walk(x) for x in modules], key=lambda x: x['Path'])

def complete_original_gomod_sums(original, current):
    """Complete ONLY missing original metadata from the exact retained source sum."""
    sums = {}
    original_sum = SERVICES / 'live-original.go.work.sum'
    if sha(original_sum) != REFERENCE_FILES[original_sum]:
        raise RuntimeError('Retained original service sum changed')
    for line in original_sum.read_text().splitlines():
        path, version, checksum = line.split()
        key = (path, version)
        if key in sums and sums[key] != checksum:
            raise RuntimeError('Contradictory original checksum')
        sums[key] = checksum
    if len(original) != len(current) or [x['Path'] for x in original] != [x['Path'] for x in current]:
        raise RuntimeError('Selected module identities changed')
    if len({x['Path'] for x in original}) != len(original):
        raise RuntimeError('Duplicate selected module identity')
    additions = []
    def fill(before, after, owner, nested):
        expected = dict(before)
        for key in set(after) - set(before):
            if key != 'GoModSum':
                raise RuntimeError('Unexpected module metadata addition: ' + owner + '/' + key)
            exact = sums.get((before['Path'], before['Version'] + '/go.mod'))
            if exact is None or exact != after[key]:
                raise RuntimeError('New GoModSum lacks exact original locked checksum: ' + owner)
            expected[key] = exact
            additions.append({'selectedModule': owner, 'replacement': nested,
                'path': before['Path'], 'version': before['Version'], 'originalGoModSum': exact})
        if 'Replace' in before:
            if not isinstance(after.get('Replace'), dict):
                raise RuntimeError('Original module replacement changed')
            expected['Replace'] = fill(before['Replace'], after['Replace'], owner, True)
        if expected != after:
            raise RuntimeError('Existing checksum, identity, version or other metadata changed: ' + owner)
        return expected
    completed = [fill(a, b, a['Path'], False) for a, b in zip(original, current)]
    if len(additions) != 227 or sum(x['replacement'] for x in additions) != 1:
        raise RuntimeError('Observed metadata completion differs from reviewed 227 original sums')
    return completed, additions

def prepare():
    if (EVIDENCE / 'input.json').exists():
        raise RuntimeError('Refuse to overwrite original compile input')
    before = source_state()
    write_json(EVIDENCE / 'source-before.json', before)
    WORK.write_text('go 1.27.4\n\nuse (\n' + ''.join(' ' + str(p) + '\n' for p in MODULES) + ')\n')
    shutil.copyfile(SERVICES / 'live-original.go.work.sum', str(WORK) + '.sum')
    version = command('go-version', [str(GO), 'version'], 20)
    if version['exitCode']:
        raise RuntimeError('Original Go version command failed')
    graph = command('module-graph-offline', [str(GO), 'list', '-m', '-json', 'all'], 90)
    after = source_state()
    write_json(EVIDENCE / 'source-after-prepare.json', after)
    if after != before:
        raise RuntimeError('Source changed during compile preparation')
    if graph['exitCode']:
        write_json(EVIDENCE / 'prepare-result.json', {'status': 'OFFLINE_GRAPH_FAILED_NO_COMPILE', 'graph': graph})
        return 2
    original = json_stream(SERVICES / 'evidence/module-graph-online-for-build.log')
    current = json_stream(EVIDENCE / 'module-graph-offline.log')
    old_canonical, new_canonical = canonical_graph(original), canonical_graph(current)
    write_json(EVIDENCE / 'service-selected-graph.json', old_canonical)
    write_json(EVIDENCE / 'compile-selected-graph.json', new_canonical)
    completed_original, additions = complete_original_gomod_sums(old_canonical, new_canonical)
    write_json(EVIDENCE / 'service-completed-selected-graph.json', completed_original)
    write_json(EVIDENCE / 'metadata-completion.json', {
        'scope': 'Only absent GoModSum metadata completed from exact retained original sum; no module selection change',
        'originalGraphSHA256': REFERENCE_FILES[SERVICES / 'evidence/module-graph-online-for-build.log'],
        'originalSumSHA256': REFERENCE_FILES[SERVICES / 'live-original.go.work.sum'],
        'originalCanonicalGraphSHA256': sha(EVIDENCE / 'service-selected-graph.json'),
        'completedCanonicalGraphSHA256': sha(EVIDENCE / 'service-completed-selected-graph.json'),
        'compileCanonicalGraphSHA256': sha(EVIDENCE / 'compile-selected-graph.json'),
        'retainedR1ReceiptSHA256': REFERENCE_FILES[PRIOR / 'prepare-result.json'],
        'additions': additions})
    if len(current) != 775 or sum(bool(x.get('Main')) for x in current) != 7 or completed_original != new_canonical:
        write_json(EVIDENCE / 'graph-mismatch.json', {'status': 'REFUSED_BEFORE_COMPILE',
            'expectedCount': len(original), 'actualCount': len(current),
            'differences': [{'path': a.get('Path'), 'expected': a, 'actual': b}
                            for a, b in zip(old_canonical, new_canonical) if a != b]})
        return 3
    if sha(str(WORK) + '.sum') != REFERENCE_FILES[SERVICES / 'live-original.go.work.sum']:
        raise RuntimeError('New external workspace sum changed during offline graph selection')
    args = [str(GO), 'test', '-c', '-mod=readonly', '-race', '-p', '2', '-tags=' + TAGS,
            '-o', str(BINARY), './internal/server']
    recorded_env = {k: env()[k] for k in ('GOTOOLCHAIN', 'GOPATH', 'GOMODCACHE', 'GOCACHE', 'GOMAXPROCS',
        'GOMEMLIMIT', 'GOOS', 'GOARCH', 'CGO_ENABLED', 'GOFLAGS', 'GOWORK', 'GOPROXY', 'GOSUMDB')}
    data = {'schema': 'pro02-live-acl-compile-input-v1', 'sourceCommit': SOURCE_COMMIT,
        'nativeProductionBase': BASE, 'nativeModuleFileCount': 5259, 'sourceBeforeSHA256': sha(EVIDENCE / 'source-before.json'),
        'runnerSHA256': sha(__file__), 'toolchain': {'path': str(GO), 'sha256': GO_SHA},
        'command': args, 'cwd': str(SOURCE / 'any'), 'environment': recorded_env,
        'workspaceSHA256': sha(WORK), 'workspaceSumSHA256': sha(str(WORK) + '.sum'),
        'serviceGraphSHA256': REFERENCE_FILES[SERVICES / 'evidence/module-graph-online-for-build.log'],
        'canonicalGraphSHA256': sha(EVIDENCE / 'compile-selected-graph.json'), 'moduleCount': 775, 'mainModuleCount': 7,
        'originalMetadataCompletionSHA256': sha(EVIDENCE / 'metadata-completion.json'),
        'sourceIntakeSHA256': REFERENCE_FILES[EVIDENCE.parent / 'source-intake.json'],
        'fixtureSelectorForLaterExecutionOnly': SELECTOR, 'testsExecuted': 0, 'sdkStarts': 0, 'serviceStarts': 0,
        'preparedAt': utc(), 'resources': resource_state()}
    write_json(EVIDENCE / 'input.json', data)
    write_json(EVIDENCE / 'prepare-result.json', {'status': 'PREPARED_COMPILE_ONLY',
        'inputSHA256': sha(EVIDENCE / 'input.json'), 'runnerSHA256': sha(__file__), 'sourceUnchanged': True,
        'moduleCount': 775, 'mainModuleCount': 7, 'graphMatch': True})
    print(json.dumps(json.loads((EVIDENCE / 'prepare-result.json').read_text())))
    return 0

def compile_only():
    if (EVIDENCE / 'compile.json').exists() or BINARY.exists() or (EVIDENCE / 'compile.process.json').exists():
        raise RuntimeError('Refuse duplicate compile dispatch')
    data = json.loads((EVIDENCE / 'input.json').read_text())
    before = json.loads((EVIDENCE / 'source-before.json').read_text())
    if sha(__file__) != data['runnerSHA256'] or source_state() != before:
        raise RuntimeError('Frozen compile inputs changed')
    if sha(WORK) != data['workspaceSHA256'] or sha(str(WORK) + '.sum') != data['workspaceSumSHA256']:
        raise RuntimeError('Frozen external workspace changed')
    compiled = command('compile', data['command'], 1200)
    after = source_state()
    write_json(EVIDENCE / 'source-after-compile.json', after)
    unchanged = before == after and sha(WORK) == data['workspaceSHA256'] and sha(str(WORK) + '.sum') == data['workspaceSumSHA256']
    result = {'schema': 'pro02-live-acl-compile-result-v1', 'status': 'COMPILE_FAILED',
        'sourceCommit': SOURCE_COMMIT, 'inputSHA256': sha(EVIDENCE / 'input.json'), 'runnerSHA256': sha(__file__),
        'compile': compiled, 'sourceAndOriginalLocksUnchanged': unchanged, 'testsExecuted': 0, 'sdkStarts': 0,
        'serviceStarts': 0, 'liveAcceptance': False}
    if compiled['exitCode'] == 0 and unchanged:
        header = BINARY.read_bytes()[:64]
        if header[:6] != b'\x7fELF\x02\x01' or int.from_bytes(header[18:20], 'little') != 62:
            raise RuntimeError('Compiled file is not original Linux ELF64 amd64')
        version_m = command('version-m', [str(GO), 'version', '-m', str(BINARY)], 30)
        if version_m['exitCode']:
            raise RuntimeError('Unable to retain Go build provenance')
        result.update(status='PASS_COMPILE_ONLY_NOT_EXECUTED', binary={'path': str(BINARY), 'bytes': BINARY.stat().st_size,
            'sha256': sha(BINARY), 'format': 'ELF64 little-endian AMD64'}, versionM=version_m)
    write_json(EVIDENCE / 'result.json', result)
    print(json.dumps(result))
    return 0 if result['status'] == 'PASS_COMPILE_ONLY_NOT_EXECUTED' else 1

def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument('phase', choices=['prepare', 'compile'])
    phase = parser.parse_args().phase
    try:
        return prepare() if phase == 'prepare' else compile_only()
    except Exception as error:
        p = EVIDENCE / (phase + '-controller-failure.json')
        if not p.exists():
            write_json(p, {'status': 'CONTROLLER_STOPPED', 'at': utc(), 'type': type(error).__name__,
                           'message': str(error), 'testsExecuted': 0, 'sdkStarts': 0, 'serviceStarts': 0})
        raise

if __name__ == '__main__':
    raise SystemExit(main())
