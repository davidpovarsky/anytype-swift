"""Run the original pinned gogo producer on exact native/merged input closures.

No generated Go is edited. This Linux source generation does not qualify a
gomobile library, Apple ABI, compiler, runtime, signing, or release.
"""
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

BARE = '/mnt/development/projects/pinkha-noga-native-lan-49d39a71.git'
NATIVE = '16c5d90bd3393dd19eac8e6f1a69875ea12e45d1'
FORK = '6e325cf0ac38961052ccb19ed44d3917621eaf99'
ROOT = pathlib.Path('/mnt/development/projects/pinkha-noga-native-lan-49d39a71/evidence/upstream-composition')
SOURCE = ROOT / 'feature-source04/source/heart'
TOOLS = ROOT / 'protobuf-tools-source01/bin'
PINS = {'protoc': '855eca120edab40ed611f2b3a5da25a654d22fa4c757de128c7e1dfb70c4d4e7',
        'protoc-gen-gogofaster': 'b629afe949cf1c66786c7a268329760c2f50f7b7eb582570e038f9c828c6becb'}
INPUTS = ['pb/protos/commands.proto', 'pb/protos/events.proto', 'pb/protos/service/service.proto',
          'pb/protos/pinkha_authorized_operation_read.proto', 'pb/protos/pinkha_torah_cutover.proto',
          'pkg/lib/pb/model/protos/models.proto', 'pkg/lib/pb/model/protos/localstore.proto',
          'pkg/lib/pb/model/protos/export_report.proto']
OUTPUTS = {'messages': ['pb/protos/commands.pb.go', 'pb/protos/events.pb.go'],
           'server': ['pb/protos/service/service.pb.go'],
           'mobile': ['pb/protos/service/service.pb.go']}
TARGETS = {'messages': ['pb/commands.pb.go', 'pb/events.pb.go'],
           'server': ['pb/service/service.pb.go'],
           'mobile': ['clientlibrary/service/service.pb.go']}
COMMON = ['Mgoogle/protobuf/timestamp.proto=github.com/gogo/protobuf/types',
          'Mgoogle/protobuf/struct.proto=github.com/gogo/protobuf/types',
          'Mpkg/lib/pb/model/protos/models.proto=github.com/anyproto/anytype-heart/pkg/lib/pb/model',
          'Mpkg/lib/pb/model/protos/export_report.proto=github.com/anyproto/anytype-heart/pkg/lib/pb/model']
LOCAL = 'Mpkg/lib/pb/model/protos/localstore.proto=github.com/anyproto/anytype-heart/pkg/lib/pb/model'
DESCRIPTOR = 'Mgoogle/protobuf/descriptor.proto=github.com/gogo/protobuf/protoc-gen-gogo/descriptor'
RPC = ['Mpb/protos/commands.proto=github.com/anyproto/anytype-heart/pb',
       'Mpb/protos/events.proto=github.com/anyproto/anytype-heart/pb']
PINKHA = ['Mpb/protos/pinkha_authorized_operation_read.proto=github.com/anyproto/anytype-heart/pb',
          'Mpb/protos/pinkha_torah_cutover.proto=github.com/anyproto/anytype-heart/pb/cutoverpb']


def git(*args):
    return subprocess.check_output(['git', '--git-dir=' + BARE, *args])


def rec(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def put(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as f:
        f.write(raw)


def main():
    phase = sys.argv[1]
    assert phase in ('baseline', 'candidate')
    out = ROOT / ('proto-original-' + phase + ('-attempt02' if phase == 'baseline' else '-attempt01'))
    out.mkdir()
    (out / '.storage-pin').write_text('Noga original protobuf generation evidence; preserve.\n')
    result = {'phase': phase, 'native': NATIVE, 'fork': FORK, 'commands': [], 'outputs': {},
              'generated_pass': False, 'apple_compile_runtime': 'NOT_RUN',
              'inputSelectorScope': 'Only changed commands/events plus service, with the original gogo flags and complete transitive input closure.'}
    try:
        assert shutil.disk_usage(ROOT).free > 500 * 1024 ** 2
        bins = out / 'bin'
        bins.mkdir()
        result['tools'] = {}
        for name, pin in PINS.items():
            raw = (TOOLS / name).read_bytes()
            assert hashlib.sha256(raw).hexdigest() == pin
            put(bins / name, raw)
            (bins / name).chmod(0o700)
            result['tools'][name] = {**rec(raw), 'original': str(TOOLS / name)}
        include = out / 'include'
        result['includes'] = {}
        for name in ('struct.proto', 'descriptor.proto', 'timestamp.proto'):
            raw = git('show', FORK + ':protobuf/google/protobuf/' + name)
            put(include / 'google/protobuf' / name, raw)
            result['includes'][name] = rec(raw)
        inputs = {}
        for rel in INPUTS:
            p = SOURCE / rel
            raw = p.read_bytes() if phase == 'candidate' and p.is_file() else git('show', NATIVE + ':heart/' + rel)
            inputs[rel] = raw
        result['inputs'] = {rel: rec(raw) for rel, raw in inputs.items()}
        env = {k: v for k, v in os.environ.items() if not k.startswith(('GOGO_', 'PACKAGE_PATH'))}
        env.update(PATH=str(bins) + os.pathsep + '/usr/bin:/bin',
                   GOGO_NO_UNDERSCORE='1', GOGO_EXPORT_ONEOF_INTERFACE='1')
        for label in ('messages', 'server', 'mobile'):
            work = out / label
            work.mkdir()
            for rel, raw in inputs.items():
                put(work / rel, raw)
            if label == 'messages':
                mapping = COMMON + [LOCAL, DESCRIPTOR]
                selected = ['pb/protos/commands.proto', 'pb/protos/events.proto']
                local_env = dict(env)
            elif label == 'server':
                mapping = COMMON + RPC + [DESCRIPTOR] + PINKHA + ['plugins=grpc']
                selected = ['pb/protos/service/service.proto']
                local_env = dict(env, GOGO_GRPC_SERVER_METHOD_NO_ERROR='1', PACKAGE_PATH='github.com/anyproto/anytype-heart/pb')
            else:
                mapping = COMMON + [LOCAL] + RPC + [DESCRIPTOR] + PINKHA + ['plugins=gomobile']
                selected = ['pb/protos/service/service.proto']
                local_env = dict(env, GOGO_GOMOBILE_WITH_CONTEXT='1', PACKAGE_PATH='github.com/anyproto/anytype-heart/pb')
            command = [str(bins / 'protoc'), '-I=.', '-I=' + str(include),
                       '--gogofaster_out=' + ','.join(mapping) + ':.', *selected]
            start = time.monotonic()
            run = subprocess.run(command, cwd=work, env=local_env, capture_output=True, timeout=60)
            put(out / (label + '.stdout.log'), run.stdout)
            put(out / (label + '.stderr.log'), run.stderr)
            result['commands'].append({'label': label, 'argv': command,
                'environment': {k: v for k, v in local_env.items() if k.startswith('GOGO_') or k in ('PACKAGE_PATH', 'PATH')},
                'exitCode': run.returncode, 'seconds': time.monotonic() - start,
                'stdout': rec(run.stdout), 'stderr': rec(run.stderr)})
            assert run.returncode == 0, (label, run.stderr.decode(errors='replace')[-4000:])
            for generated, target in zip(OUTPUTS[label], TARGETS[label]):
                raw = (work / generated).read_bytes()
                original = git('show', NATIVE + ':heart/' + target)
                put(out / 'postimages' / target, raw)
                result['outputs'][target] = {**rec(raw), 'native': rec(original), 'nativeByteExact': raw == original}
            assert all((work / rel).read_bytes() == raw for rel, raw in inputs.items())
        assert all(hashlib.sha256((TOOLS / name).read_bytes()).hexdigest() == pin for name, pin in PINS.items())
        result['generated_pass'] = True
        result['baselineByteExact'] = all(x['nativeByteExact'] for x in result['outputs'].values()) if phase == 'baseline' else None
    except BaseException as exc:
        result['error'] = type(exc).__name__ + ': ' + str(exc)
    result['producer'] = rec(pathlib.Path(__file__).read_bytes())
    raw = (json.dumps(result, sort_keys=True, indent=2) + '\n').encode()
    put(out / 'RESULT.json', raw)
    print(json.dumps({'out': str(out), 'generatedPass': result['generated_pass'],
                      'baselineByteExact': result.get('baselineByteExact'), 'outputs': result['outputs'],
                      'error': result.get('error'), 'result': rec(raw)}))
    return 0 if result['generated_pass'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
