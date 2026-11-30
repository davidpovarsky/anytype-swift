"""Finite journal68 Cgo background log grammar; no I/O or runtime authority.

The exact installed gc/work driver may print gccSupportsFlag probes on its
BackgroundShell. Its gccToolID implementation runs directly without ShowCmd;
this grammar therefore does not invent a compiler-ID/version output record.
The original two-record global setup prelude remains separate and unchanged.
"""
import hashlib
import re
import shlex

JOURNAL_CGO_CC = '/usr/bin/aarch64-linux-gnu-gcc-13'
JOURNAL_CGO_GOROOT = '/mnt/development/toolchains/go1.27.4/go'
JOURNAL_CGO_FLAGS = (
    '-fno-caret-diagnostics', '-Qunused-arguments', '-Wl,--no-gc-sections',
    '-fdebug-prefix-map=a=b', '-ffile-prefix-map=a=b',
    '-gno-record-gcc-switches', '-frandom-seed=1')
JOURNAL_CGO_COMMANDS = frozenset(('journal68',))


def cgo_need(value, message):
    if not value:
        raise RuntimeError('journal68 Cgo background: ' + message)


def journal_cgo_context(command_id, environment):
    cgo_need(command_id in JOURNAL_CGO_COMMANDS and type(environment) is dict and
             0 < len(environment) <= 256 and
             all(type(k) is str and type(v) is str for k, v in environment.items()) and
             sum(len(k) + len(v) for k, v in environment.items()) <= 65536,
             'one fixed command and bounded actual owner environment')
    exact = {'CC': JOURNAL_CGO_CC, 'GOROOT': JOURNAL_CGO_GOROOT,
             'GOENV': 'off', 'CGO_ENABLED': '1', 'GOFLAGS': '-mod=readonly',
             'GOOS': 'linux', 'GOARCH': 'arm64', 'GOTOOLCHAIN': 'local'}
    cgo_need(all(environment.get(k) == v for k, v in exact.items()) and
             not any(k.startswith('CGO_') and k != 'CGO_ENABLED' for k in environment),
             'original current metadata compiler and unchanged Go DefaultCFlags without overrides')
    packages = ['net', 'runtime/cgo']
    return {'command': command_id, 'CC': JOURNAL_CGO_CC, 'GOROOT': JOURNAL_CGO_GOROOT,
            'packageDirectories': tuple(JOURNAL_CGO_GOROOT + '/src/' + p for p in packages),
            'sourceDerivedRepresentationOnly': True}


def journal_cgo_state():
    return {'seenFlags': (), 'pendingWorkCD': False, 'records': ()}


def journal_cgo_compiler_prefix(prefix, shape, work):
    cgo_need(type(prefix) is list and 6 <= len(prefix) <= 12 and
             prefix[0] == shape['CC'] and prefix[1] == '-I' and
             prefix[2] in shape['packageDirectories'] and
             prefix[3:5] == ['-fPIC', '-pthread'],
             'exact Linux/arm64 C-only compilerCmd prefix and original Cgo include directory')
    at = 5
    for flag in ('-fno-caret-diagnostics', '-Qunused-arguments', '-Wl,--no-gc-sections'):
        if at < len(prefix) and prefix[at] == flag:
            at += 1
    cgo_need(at < len(prefix) and prefix[at] == '-fmessage-length=0',
             'original mandatory compiler diagnostic-width flag')
    at += 1
    if at < len(prefix) and prefix[at].startswith(('-ffile-prefix-map=', '-fdebug-prefix-map=')):
        value = prefix[at]
        cgo_need(re.fullmatch(r'-(?:ffile|fdebug)-prefix-map=\$WORK/b[0-9]{3}=/tmp/go-build', value),
                 'only the actual owned action-directory debug-prefix rewrite')
        at += 1
    if at < len(prefix) and prefix[at] == '-gno-record-gcc-switches':
        at += 1
    cgo_need(at == len(prefix), 'no extra compiler-prefix, response file, specs or wrapper')
    return [value.replace('$WORK', work) for value in prefix]


def admit_journal_cgo_background(event, record_number, prelude_completed, work,
                               shape, state, package_started):
    cgo_need(prelude_completed == 2 and type(record_number) is int and record_number > 2 and
             type(package_started) is int and package_started == 0 and type(work) is str and
             re.fullmatch(r'/dev/shm/pinkha-c-journal68-sdk827-component-20261129-attempt1/temporary/go-build[0-9]+', work),
             'journal Cgo background occurs after setup and before the selected package test run')
    cgo_need(type(shape) is dict and set(shape) == {
                 'command', 'CC', 'GOROOT', 'packageDirectories', 'sourceDerivedRepresentationOnly'} and
             shape['command'] in JOURNAL_CGO_COMMANDS and shape['CC'] == JOURNAL_CGO_CC and
             shape['GOROOT'] == JOURNAL_CGO_GOROOT and
             shape['sourceDerivedRepresentationOnly'] is True and
             shape['packageDirectories'] == tuple(JOURNAL_CGO_GOROOT + '/src/' + p for p in
                 ('net', 'runtime/cgo')),
             'closed source-derived journal Cgo context')
    cgo_need(type(state) is dict and set(state) == {'seenFlags', 'pendingWorkCD', 'records'} and
             type(state['seenFlags']) is tuple and type(state['pendingWorkCD']) is bool and
             type(state['records']) is tuple and len(state['seenFlags']) <= 7 and
             len(state['records']) < 14 and
             len(set(state['seenFlags'])) == len(state['seenFlags']) and
             set(state['seenFlags']) <= set(JOURNAL_CGO_FLAGS),
             'bounded owned background state')
    cgo_need(type(event) is dict and set(event) == {'ImportPath', 'Action', 'Output'} and
             event['ImportPath'] == '' and event['Action'] == 'build-output' and
             type(event['Output']) is str and 0 < len(event['Output']) <= 8192 and
             event['Output'].endswith('\n') and event['Output'].count('\n') == 1 and
             '\r' not in event['Output'] and '\0' not in event['Output'],
             'one exact closed genuine background output record')
    output = event['Output']
    cgo_need(len(output.encode('utf-8')) <= 8192, 'bounded actual UTF8 background record')
    pin = {'jsonRecord': record_number, 'output': output, 'bytes': len(output.encode('utf-8')),
           'sha256': hashlib.sha256(output.encode('utf-8')).hexdigest()}
    if output == 'cd $WORK\n':
        cgo_need(not state['pendingWorkCD'] and len(state['seenFlags']) < 7,
                 'one pending actual BackgroundShell WORK change before a new probe')
        row = {**pin, 'kind': 'work-directory', 'cwd': work}
        return {'seenFlags': tuple(state['seenFlags']), 'pendingWorkCD': True,
                'records': state['records'] + (row,)}
    args = shlex.split(output[:-1], posix=True)
    cgo_need(len(args) <= 24 and output == ' '.join(args) + '\n' and args[-2:] == ['||', 'true'],
             'exact unambiguous ShowCmd spelling, with only its literal diagnostic suffix')
    attempted = args[:-2]
    cgo_need(attempted[-5:] == ['-x', 'c', '-', '-o', '/dev/null'],
             'exact probe language/input/output suffix')
    compile_suffix = ['-O2', '-g', '-c', '-x', 'c', '-', '-o', '/dev/null']
    link_suffix = ['-O2', '-g', '-x', 'c', '-', '-o', '/dev/null']
    if len(attempted) >= len(compile_suffix) + 2 and attempted[-len(compile_suffix):] == compile_suffix:
        flag_at = len(attempted) - len(compile_suffix) - 1
        flag = attempted[flag_at]
        cgo_need(flag in JOURNAL_CGO_FLAGS and flag != '-Wl,--no-gc-sections',
                 'one exact compiler-flag probe')
    else:
        cgo_need(len(attempted) >= len(link_suffix) + 2 and
                 attempted[-len(link_suffix):] == link_suffix,
                 'one exact linker-flag probe suffix')
        flag_at = len(attempted) - len(link_suffix) - 1
        flag = attempted[flag_at]
        cgo_need(flag == '-Wl,--no-gc-sections', 'only the original one linker-flag probe')
    cgo_need(flag not in state['seenFlags'], 'one observed probe per compiler/flag cache key')
    prefix = attempted[:flag_at]
    if flag == '-frandom-seed=1':
        journal_cgo_compiler_prefix(prefix, shape, work)
    else:
        cgo_need(prefix == [shape['CC']], 'compilerCmd probes use the original single compiler')
    row = {**pin, 'kind': 'compiler-flag-probe', 'flag': flag, 'cwd': work,
           'argv': tuple(value.replace('$WORK', work) for value in attempted),
           'displaySuffix': '|| true', 'individualProbeExitStatusKnown': False,
           'sourceDerivedRepresentationOnly': True}
    return {'seenFlags': state['seenFlags'] + (flag,), 'pendingWorkCD': False,
            'records': state['records'] + (row,)}


def journal_cgo_nonempty_boundary(state, action):
    cgo_need(not state['pendingWorkCD'] or action != 'build-output',
             'shared ShowCmd lock keeps the pending background cd/probe output adjacent')


def journal_cgo_finish(state):
    cgo_need(not state['pendingWorkCD'] and len(state['seenFlags']) <= 7 and
             len(state['records']) <= 14, 'complete finite source-derived Cgo background records')
    return {'records': [dict(row, **({'argv': list(row['argv'])} if 'argv' in row else {}))
                        for row in state['records']],
            'probeFlags': list(state['seenFlags']),
            'sourceDerivedRepresentationOnly': True, 'standaloneRuntimeAcceptance': False}
