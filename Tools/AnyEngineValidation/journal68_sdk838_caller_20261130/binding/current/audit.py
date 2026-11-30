#!/usr/bin/env python3
"""Finite observed journal build/test audit; normal admitted cache hits allowed.

No import-time work or filesystem access. The owner supplies bounded, owned-only
read/retention callbacks. Full prior source/cache/GNU metadata and one original
f9 command remain independent mandatory gates.
"""
import ast
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shlex
import stat

MODEL=None
CONTEXT=None
BUILD=Path("/dev/shm/pinkha-c-journal68-sdk838-component-20261129-attempt1")
SOURCE=Path("/var/lib/pinkha-w1-structural-sdk838-20261129-metadata1/candidate")
PACKAGE="github.com/anyproto/any-sync-sdk/internal/migrationintent"
MODEL_PACKAGES={}
CHILD_ENV={}
IMPORTCFG_EMITTED=None
IMPORTCFG_VARIANTS=None
LOG_CAP=8388608
OBSERVED_TEST_COUNTS={'run':0,'pass':0,'packagePass':0}
GO_TOOLS='/mnt/development/toolchains/go1.27.4/go/pkg/tool/linux_arm64/'

def need(value,message):
    if not value:
        raise RuntimeError('journal build audit: '+message)

def now():
    need(CONTEXT['checkpoint']() is None,'owner checkpoint')

def parse(raw):
    def unique(pairs):
        value={}
        for key,item in pairs:
            need(key not in value,'duplicate actual generated JSON field')
            value[key]=item
        return value
    return json.loads(raw.decode('utf-8'),object_pairs_hook=unique,
        parse_constant=lambda value: (_ for _ in ()).throw(RuntimeError('nonfinite JSON')))

def base_package(value):
    need(type(value) is str,'literal package name')
    return value.split(' [',1)[0]

def generated_path(value,work,allow_cache=True):
    need(type(value) is str and len(value)<=4096 and '\\' not in value and
         '\0' not in value and '..' not in PurePosixPath(value).parts and
         str(PurePosixPath(value))==value,'canonical bounded actual generated path')
    if value.startswith(work+'/'):
        return value
    prefix=str(BUILD/'cache-view')+'/'
    need(allow_cache and value.startswith(prefix) and
         re.fullmatch('[0-9a-f]{2}/[0-9a-f]{64}-d',value[len(prefix):]),
         'only actual owned WORK or fixed Go data-cache relative name')
    return value

def artifact(value,work):
    value=generated_path(value,work)
    row=CONTEXT['artifact'](value,work)
    need(type(row) is dict and row['logicalPath']==value and
         row['origin'] in ('owned','qualified-lower') and
         type(row['metadata11']) is list and len(row['metadata11'])==11 and
         stat.S_ISREG(int(row['metadata11'][2])) and int(row['metadata11'][5])==1,
         'current ordinary actual artifact through exact overlay precedence')
    return row

def keep_generated(path,work,proofs):
    path=generated_path(path,work,False)
    raw,pin=CONTEXT['read'](path,2097152)
    need(type(raw) is bytes and len(raw)<=2097152 and pin['path']==path and
         pin['bytes']==len(raw) and pin['sha256']==hashlib.sha256(raw).hexdigest(),
         'bounded whole actual generated proof')
    if not any(x['original']['path']==path for x in proofs):
        need(len(proofs)<1024,'finite distinct small build proofs')
        retained=CONTEXT['keep'](path,raw,pin)
        proofs.append({'original':pin,'retained':retained})
    return raw

def admit_global_build_prelude(event, record_number, completed, work, work_parent):
    """Return immutable next state for the two observed background records.

    The caller binds work_parent to its admitted owned GOTMPDIR, increments
    record_number for every actual JSON Action event, and requires completed==2
    before every nonempty-package event and at end of the complete original log.
    Nonempty package identities remain an independent exact-variant gate.
    """
    need(type(record_number) is int and type(completed) is int and
         completed in (0, 1) and record_number == completed + 1,
         'global build prelude occurs only as the first two JSON events')
    need(type(work_parent) is str and work_parent.startswith('/') and
         len(work_parent) <= 4096 and '\\' not in work_parent and
         '\0' not in work_parent and
         all(p not in ('', '.', '..') for p in work_parent.split('/')[1:]),
         'caller supplies its exact canonical owned work parent')
    need(type(event) is dict and
         set(event) == {'ImportPath', 'Action', 'Output'} and
         event['ImportPath'] == '' and event['Action'] == 'build-output' and
         type(event['Output']) is str,
         'closed genuine background build-output record')
    pattern = re.escape(work_parent) + r'/go-build[0-9]+'
    if completed == 0:
        need(work is None and
             re.fullmatch('WORK=' + pattern + '\n', event['Output']) is not None,
             'one exact fresh owned WORK declaration')
        return 1, event['Output'][5:-1]
    need(type(work) is str and re.fullmatch(pattern, work) is not None and
         event['Output'] == 'mkdir -p $WORK/b001/\n',
         'one exact generated test-directory prelude after WORK')
    return 2, work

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
             re.fullmatch(r'/dev/shm/pinkha-c-journal68-sdk838-component-20261129-attempt1/temporary/go-build[0-9]+', work),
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


def displayed_source_path(value, cwd):
    need(type(value) is str and type(cwd) is str and len(value) <= 4096 and
         '\\' not in value and '\0' not in value and
         '..' not in PurePosixPath(value).parts and
         cwd.startswith('/') and str(PurePosixPath(cwd)) == cwd and
         '..' not in PurePosixPath(cwd).parts,
         'bounded canonical displayed source path and actual admitted cwd')
    if value.startswith('/'):
        need(str(PurePosixPath(value)) == value, 'canonical absolute displayed source')
        return value
    if value.startswith('./'):
        need(value == './' + str(PurePosixPath(value)),
             'only the actual ShowCmd current-directory abbreviation')
    else:
        need(value not in ('', '.', '..') and '/' not in value and
             value == PurePosixPath(value).name,
             'only the actual ccompile basename, never an arbitrary relative path')
    return str(Path(cwd) / value)

def option(args,name,required=False):
    values=[args[i+1] for i,x in enumerate(args[:-1]) if x==name]
    values += [x[len(name)+1:] for x in args if x.startswith(name+'=')]
    need(len(values)<=1,'unique reported option '+name)
    if required:
        need(len(values)==1,'required reported option '+name)
    return values[0] if values else None


def parse_events_and_trace(raw):
    need(type(raw) is bytes and len(raw)<=LOG_CAP and b'\0' not in raw,'bounded complete original log')
    allowed=set(MODEL['selected']['events'])
    variants={x['id'] for x in MODEL['packages']}|{PACKAGE}
    runs=[];passes=[];package_pass=0;package_start=0;trace=[];records=0
    prelude_completed=0;prelude_work=None
    cgo_shape=journal_cgo_context('journal68',CHILD_ENV)
    cgo_state=journal_cgo_state();cgo_indexes=[]
    for line in raw.decode('utf-8').splitlines():
        now()
        need(len(line.encode('utf-8'))<=1048576,'bounded actual log line')
        obj=None
        if line.startswith('{"'):
            try:
                value=parse(line.encode('utf-8'))
                if type(value) is dict and 'Action' in value:
                    obj=value
            except (ValueError,UnicodeError):
                pass
        if obj is None:
            need(not cgo_state['pendingWorkCD'],
                 'no raw trace between the locked background WORK change and probe')
            trace.append(line)
            continue
        records+=1
        need(records<=40000,'finite original journal JSON records')
        package=obj.get('Package',obj.get('ImportPath'))
        need(not ('Package' in obj and 'ImportPath' in obj),'one exact actual package field')
        action=obj['Action']
        if package=='':
            if prelude_completed<2:
                prelude_completed,prelude_work=admit_global_build_prelude(
                    obj,records,prelude_completed,prelude_work,str(BUILD/'temporary'))
            else:
                cgo_state=admit_journal_cgo_background(obj,records,prelude_completed,
                    prelude_work,cgo_shape,cgo_state,package_start)
                cgo_indexes.append(len(trace))
            trace.append(obj['Output'][:-1])
            continue
        need(prelude_completed==2 and type(package) is str and package in variants,
             'exact model variant after complete global prelude')
        journal_cgo_nonempty_boundary(cgo_state,action)
        need(action not in ('fail','skip','pause','cont','build-fail') and
             not obj.get('FailedBuild'),'no failure/skip/concurrency escape')
        test=obj.get('Test')
        if test is not None:
            need(package==PACKAGE and test in allowed,'only exact eight parents/sixty child names')
            if action=='run':
                need(test not in runs,'one exact run event')
                runs.append(test)
                OBSERVED_TEST_COUNTS['run']=len(runs)
            elif action=='pass':
                need(test in runs and test not in passes,'one exact pass after run')
                passes.append(test)
                OBSERVED_TEST_COUNTS['pass']=len(passes)
            else:
                need(action=='output','closed selected test action')
        elif action=='pass':
            need(package==PACKAGE,'one selected package result')
            package_pass+=1
            OBSERVED_TEST_COUNTS['packagePass']=package_pass
        elif action=='start':
            need(package==PACKAGE,'one selected package start')
            package_start+=1
        elif action=='build-output':
            need(type(obj.get('Output')) is str,'literal build output')
            trace.extend(obj['Output'].splitlines())
        else:
            need(action in ('output','build-start','build-end'),'closed known non-test action')
    need(prelude_completed==2 and len(runs)==len(passes)==68 and
         set(runs)==set(passes)==allowed and package_start==package_pass==1,
         'all68 exact run/pass events and one actual package PASS')
    parents=set(MODEL['selected']['parents'])
    for child in allowed-parents:
        parent=child.split('/',1)[0]
        need(runs.index(parent)<runs.index(child) and passes.index(child)<passes.index(parent),
             'ordinary serial parent/child lifecycle order')
    cgo_evidence=journal_cgo_finish(cgo_state)
    need(len(cgo_indexes)==len(cgo_evidence['records']),
         'one exact trace coordinate per source-defined background record')
    cgo_evidence['traceLineIndexes']=list(cgo_indexes)
    return trace,{'run':runs,'pass':passes,'selectedParents':8,'selectedChildren':60,
        'oldParentsExecuted':0,'failures':0,'skips':0,'packagePasses':1,
        'originalJSONRecords':records,'globalBuildPrelude':{'records':2,'work':prelude_work},
        'journalCgoBackground':cgo_evidence}

def trace_commands(lines, background):
    need(type(background) is dict and set(background) == {
             'records', 'probeFlags', 'sourceDerivedRepresentationOnly',
             'standaloneRuntimeAcceptance', 'traceLineIndexes'} and
         background['sourceDerivedRepresentationOnly'] is True and
         background['standaloneRuntimeAcceptance'] is False,
         'the exact current ledger retains source-only Cgo background evidence')
    records, indexes = background['records'], background['traceLineIndexes']
    need(type(records) is list and type(indexes) is list and
         len(records) == len(indexes) <= 14 and
         all(type(i) is int and 0 <= i < len(lines) for i in indexes) and
         indexes == sorted(set(indexes)) and
         all(type(row) is dict and row['output'] == lines[i] + '\n'
             for i, row in zip(indexes, records)),
         'every admitted original background record has its exact unique trace coordinate')
    expected_background = dict(zip(indexes, records))
    consumed_background = []
    work = None
    commands, diagnostics = [], []
    diagnostic_actors = set()
    heredoc = False
    cwd = str(SOURCE)
    allowed = {str(SOURCE)} | {x['dir'] for x in MODEL['packages'] if not x['generatedTestMain']}
    for line_index, original in enumerate(lines):
        now()
        background_row = expected_background.get(line_index)
        need(background_row is None or not heredoc,
             'background commands cannot be hidden within an original configuration body')
        line = original.strip()
        if not line:
            need(background_row is None, 'no empty admitted background record')
            continue
        if heredoc:
            if line == 'EOF':
                heredoc = False
            continue
        if line.startswith('WORK='):
            need(background_row is None, 'original WORK setup remains a separate closed prelude')
            work_value = line[5:]
            need(work is None and re.fullmatch(re.escape(str(BUILD/'temporary')) +
                 r'/go-build[0-9]+', work_value), 'one actual owned work root')
            work = work_value
            continue
        if '<<' in line and line.startswith('cat '):
            need(background_row is None and 'EOF' in line and work is not None,
                 'known retained config/source emission')
            heredoc = True
            continue
        if line.startswith('#') or line[0] in '{[}"':
            need(background_row is None, 'no disguised admitted background record')
            continue
        if not line.startswith(('/', '$', 'go tool ', 'cd ', 'mkdir ', 'cp ', 'rm ',
                                'GOROOT=', 'TERM=', 'CGO_LDFLAGS=')):
            need(background_row is None, 'no dropped admitted background record')
            continue
        need(work is not None, 'work precedes actual reported commands')
        args = shlex.split(line.replace('$WORK', work).replace('$GOROOT', CHILD_ENV['GOROOT']), posix=True)
        assignments = []
        while args and re.fullmatch('[A-Z][A-Z0-9_]*=.*', args[0]):
            assignments.append(args.pop(0))
        need(len(assignments) <= 8 and all(x.startswith(('GOROOT=', 'TERM=', 'CGO_LDFLAGS='))
             for x in assignments), 'closed genuine Go/Cgo printed environment keys')
        if not args:
            need(background_row is None, 'admitted background has an actual command')
            continue
        if args[0] == 'cd':
            need(len(args) == 2 and not assignments, 'one printed directory')
            cwd = str(SOURCE) if args[1] == '.' else args[1]
            need(str(PurePosixPath(cwd)) == cwd and (cwd in allowed or cwd == work or
                 cwd.startswith(work + '/')), 'closed actual source/owned generated cwd')
            if background_row is not None:
                need(background_row['kind'] == 'work-directory' and cwd == work and
                     background_row['cwd'] == work and original == 'cd $WORK',
                     'exact source-derived BackgroundShell directory change')
                consumed_background.append(line_index)
            continue
        if args[0] in ('mkdir', 'cp', 'rm'):
            need(background_row is None, 'no extra global file operation from the Cgo exception')
            continue
        if args[:3] in (['go', 'tool', 'pack'], ['go', 'tool', 'buildid']):
            need(background_row is None and args[-2:] == ['#', 'internal'],
                 'Go reports its own internal archive/build-ID action')
            for value in args[3:-2]:
                if value.startswith('/'):
                    generated_path(value, work)
            continue
        need(args[-2:] != ['#', 'internal'], 'no unknown reported internal action')
        if background_row is not None:
            need(background_row['kind'] == 'compiler-flag-probe' and not assignments and
                 args[-2:] == ['||', 'true'] and args[:-2] == background_row['argv'] and
                 cwd == background_row['cwd'] == work,
                 'one exact retained probe at its original coordinate and actual WORK cwd')
            args = args[:-2]
            consumed_background.append(line_index)
        else:
            need(not any(value in ('||', '&&', ';') for value in args),
                 'no general shell suffix or background command exception')
        if len(args) >= 9 and args[-7:-1] == ['#', 'test', 'for', 'internal', 'linking', 'errors']:
            need(background_row is None and not assignments and
                 args[-1] in ('(succeeded)', '(failed)') and
                 args[0] == CHILD_ENV['CC'] and '-c' not in args[:-7],
                 'only the actual gccld completion diagnostic, never another executable invocation')
            actual = args[:-7]
            previous = [(i, row) for i, row in enumerate(commands)
                        if row['argv'] == actual and row['environment'] == ['TERM=dumb'] and
                        row['cwd'] == str(SOURCE) and 'backgroundProbe' not in row]
            need(len(previous) == 1 and previous[0][0] not in diagnostic_actors and
                 len(diagnostics) < sum(bool(row['cgoFiles']) for row in MODEL['packages']),
                 'one source-defined link diagnostic for one prior actual Cgo probe')
            actor = previous[0][0]
            diagnostic_actors.add(actor)
            diagnostics.append({'traceLineIndex': line_index, 'output': original,
                                'reportedCommandIndex': actor,
                                'status': args[-1][1:-1], 'diagnosticOnly': True})
            continue
        need('#' not in args, 'no unsupported literal command annotation')
        need(len(commands) < 4096, 'bounded finite current Cgo build trace before append')
        row = {'argv': args, 'environment': assignments, 'cwd': cwd}
        if background_row is not None:
            row['backgroundProbe'] = json.loads(json.dumps(background_row))
        commands.append(row)
    need(work is not None and not heredoc and consumed_background == indexes,
         'complete actual trace and every exact background coordinate consumed once')
    need([row['backgroundProbe']['flag'] for row in commands if 'backgroundProbe' in row] ==
         background['probeFlags'], 'exact once-per-key original background probe order')
    return work, commands, diagnostics

def source_variant(package,files,work):
    public=[x for x in files if not x.startswith(work+'/')]
    generated=[x for x in files if x.startswith(work+'/')]
    candidates=[]
    for row in MODEL['packages']:
        if row['generatedTestMain'] or row['compilerBuiltin'] or package not in (row['id'],row['baseImportPath']):
            continue
        if sorted(public)!=sorted(row['goFiles']):
            continue
        if not row['cgoFiles']:
            if generated:
                continue
        else:
            allowed={'_cgo_gotypes.go','_cgo_import.go'}|{
                Path(x).stem+'.cgo1.go' for x in row['cgoFiles']}
            required={'_cgo_gotypes.go'}|{Path(x).stem+'.cgo1.go' for x in row['cgoFiles']}
            basenames={Path(x).name for x in generated}
            if not required<=basenames<=allowed or len(basenames)!=len(generated):
                continue
            if len({str(Path(x).parent) for x in generated})!=1:
                continue
        candidates.append(row)
    need(len(candidates)==1,'actual compiler sources match one exact public/generated Cgo variant')
    return candidates[0]

def embed_config(path,variant,output,work,proofs):
    if variant is None or not variant['embedFiles']:
        need(path is None,'no embed configuration for a package without declared assets')
        return None
    package='google.golang.org/protobuf/internal/editiondefaults'
    relative='editions_defaults.binpb'
    asset='/root/go/pkg/mod/google.golang.org/protobuf@v1.36.12/internal/editiondefaults/'+relative
    need(variant['id']==package and
         variant['metadataSHA256']=='fa3166fb53abb95659825aea4f4afc3eea4bc66efb28e84cd25a18eae9854f03' and
         variant['embedFiles']==[asset] and
         any(row['path']==asset and row['metadataFields']==['EmbedFiles'] and
             row['packages']==[package] for row in MODEL['sourceFiles']),
         'one exact actual metadata embed pattern/file and admitted source asset')
    need(type(path) is str and path==str(Path(output).parent/'embedcfg'),
         'original compiler action owns its exact embedcfg')
    raw=keep_generated(path,work,proofs)
    cfg=parse(raw)
    need(type(cfg) is dict and set(cfg)=={'Patterns','Files'} and
         cfg['Patterns']=={relative:[relative]} and cfg['Files']=={relative:asset},
         'whole generated embed map equals exact original pattern and admitted bytes path')
    return {'id':package,'path':path,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'patterns':cfg['Patterns'],'files':cfg['Files'],
            'metadataDescriptionSHA256':variant['metadataSHA256'],
            'assetByteWitnessAndBeforeAfterMetadataRequired':True,
            'assetPayloadReread':False}

def original_importcfg_emissions(log_raw,work,expected_paths):
    need(type(log_raw) is bytes and len(log_raw)<=LOG_CAP and b'\0' not in log_raw,
         'bounded exact original importcfg trace')
    need(type(work) is str and re.fullmatch(
         re.escape(str(BUILD/'temporary'))+r'/go-build[0-9]+',work),
         'original importcfg work belongs to the fixed owned build')
    pattern=re.escape(work)+r'/b[0-9]{3}/importcfg(?:\.link)?'
    need(type(expected_paths) is list and 0<=len(expected_paths)<=len(MODEL['packages'])+1 and
         all(type(p) is str and re.fullmatch(pattern,p) for p in expected_paths) and
         len(set(expected_paths))==len(expected_paths),
         'closed finite importcfg paths from actual compiler and linker arguments')
    expected=set(expected_paths);emitted={};records=0;body_bytes=0
    variants={r['id'] for r in MODEL['packages']}|{PACKAGE}
    for line in log_raw.decode('utf-8').splitlines():
        now()
        need(len(line.encode())<=1048576,'bounded original importcfg event line')
        if not line.startswith('{"'):
            continue
        obj=parse(line.encode())
        if type(obj) is not dict or 'Action' not in obj:
            continue
        records+=1
        need(records<=40000,'bounded original importcfg event records')
        if obj['Action']!='build-output':
            continue
        output=obj.get('Output')
        need(type(output) is str,'original importcfg build output text')
        cat=re.fullmatch(r"cat >("+pattern+r") << 'EOF' # internal\n([\s\S]*)EOF\n",output)
        echo=re.fullmatch(r"echo '# import config' > \$WORK/(b[0-9]{3}/importcfg) # internal\n",
                          output)
        if cat is None and echo is None:
            continue
        need(set(obj)=={'ImportPath','Action','Output'} and
             type(obj['ImportPath']) is str and obj['ImportPath'] in variants,
             'exact admitted variant of original importcfg emission')
        path=cat.group(1) if cat is not None else work+'/'+echo.group(1)
        body=cat.group(2).encode() if cat is not None else b'# import config\n'
        need(path in expected and path not in emitted,
             'one exact original emission per declared importcfg')
        need(0<len(body)<=2097152 and b'\0' not in body,
             'finite complete original importcfg body')
        body_bytes+=len(body)
        need(body_bytes<=2097152,'bounded complete importcfg emission bodies')
        emitted[path]={'body':body,'bytes':len(body),
            'sha256':hashlib.sha256(body).hexdigest(),'jsonRecord':records,
            'variant':obj['ImportPath'],'kind':'cat' if cat is not None else 'echo'}
    need(set(emitted)==expected,'all declared importcfg bodies emitted exactly once')
    return emitted

def import_config(path,work,proofs,linked=False):
    raw=keep_generated(path,work,proofs)
    emission=IMPORTCFG_EMITTED.get(str(path))
    binding=IMPORTCFG_VARIANTS.get(str(path))
    need(type(emission) is dict and set(emission)=={
         'body','bytes','sha256','jsonRecord','variant','kind'} and
         type(binding) is dict and set(binding)=={'id','linked'} and
         binding['linked'] is linked and emission['variant']==binding['id'] and
         raw==emission['body'] and len(raw)==emission['bytes'] and
         hashlib.sha256(raw).hexdigest()==emission['sha256'],
         'current whole importcfg equals its exact original trace and observed command variant')
    variants=[row for row in MODEL['packages'] if row['id']==binding['id']]
    need(len(variants)==1,'one current model variant for this observed importcfg')
    variant=variants[0]
    counts={}
    for key in variant['imports']:
        counts[key]=counts.get(key,0)+1
    repeated_policy={key:count-1 for key,count in counts.items() if count>1}
    if not linked and variant['forTest']==PACKAGE:
        need(variant['metadataSHA256']=='5e32b7188e14fe607d62feb8b7021332c832d0f4e170d096b150eaa14d629710'
             and repeated_policy=={'bytes':1,'context':1,'encoding/json':1,'errors':1,'fmt':1,
                'github.com/anyproto/any-store/v2':1,
                'github.com/anyproto/any-store/v2/anyenc':1,'strings':1},
             'exact current journal ForTest imports retain only their eight duplicated keys')
    else:
        need(not repeated_policy,'no repeated-import policy for other compiled or linked variants')
    seen={};repeated=[];repeated_counts={};modules=[];module_record=False;artifacts=[]
    for body_line,line in enumerate(raw.decode('utf-8').splitlines(),1):
        now()
        if not line or line.startswith('#'):
            continue
        if line.startswith('packagefile '):
            key,value=line[len('packagefile '):].split('=',1)
            need(base_package(key) in MODEL_PACKAGES,'known metadata-qualified packagefile')
            if key in seen:
                need(not linked and variant['forTest']==PACKAGE and seen[key]==value and
                     repeated_counts.get(key,0)<repeated_policy.get(key,0),
                     'only exact current ForTest multiplicity with identical archive target')
                repeated_counts[key]=repeated_counts.get(key,0)+1
                repeated.append({'key':key,'archive':value,'bodyLine':body_line})
            else:
                seen[key]=value
            artifacts.append(artifact(value,work))
        elif line.startswith('importmap '):
            key,value=line[len('importmap '):].split('=',1)
            need(base_package(key) in MODEL_PACKAGES and base_package(value) in MODEL_PACKAGES,
                 'closed actual import remapping')
        elif line.startswith('modinfo '):
            need(linked and not module_record,'single genuine link module info')
            module_record=True
            quoted=line[len('modinfo '):]
            need(len(quoted)<=524288 and quoted.startswith('"') and quoted.endswith('"'),
                 'bounded literal Go-quoted build metadata')
            decoded=ast.literal_eval(quoted)
            need(type(decoded) is str,'literal module info only')
            known={x['path']:x for x in MODEL['modules']}
            for row in decoded.splitlines():
                if row.startswith('dep\t'):
                    fields=row.split('\t')
                    need(len(fields)==4 and fields[1] in known and
                         fields[2]==known[fields[1]]['version'] and fields[3]==known[fields[1]]['sum'],
                         'exact metadata-qualified module version/sum')
                    modules.append(fields[1])
                elif row.startswith('mod\t'):
                    fields=row.split('\t')
                    need(len(fields)>=3 and fields[1]=='github.com/anyproto/any-sync-sdk' and
                         fields[2]=='(devel)','same main SDK module')
                elif row.startswith('=>\t'):
                    raise RuntimeError('unexpected module replacement')
        else:
            raise RuntimeError('unknown actual importcfg record')
    if linked:
        need(module_record and len(modules)==len(set(modules)) and
             set(modules)=={x['path'] for x in MODEL['modules'] if not x['main']},
             'whole exact current journal link module identity set')
    need(repeated_counts==repeated_policy,
         'every allowed repeated key has exactly its current model multiplicity, no extras')
    return {'path':path,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'packageFiles':sorted(seen),'modules':sorted(modules),'artifacts':artifacts,
            'identicalRepeatedPackageFiles':repeated,
            'originalEmission':{key:emission[key] for key in
                ('bytes','sha256','jsonRecord','variant','kind')}}
def testmain_proof(path,work,proofs):
    raw=keep_generated(path,work,proofs)
    text=raw.decode('utf-8')
    need(text.startswith("\n// Code generated by 'go test'. DO NOT EDIT.\n") or
         text.startswith("// Code generated by 'go test'. DO NOT EDIT.\n"),
         'genuine Go test-main header')
    names=MODEL['allDeclaredParents']
    found=re.findall(r'\{"(Test[A-Za-z0-9_]+)",\s*_test\.([A-Za-z0-9_]+)\}',text)
    need(len(found)==28 and {a for a,b in found}==set(names) and
         all(a==b for a,b in found),'all original28 declarations remain, only8 selected by argv')
    # This is the exact no-TestMain/no-benchmark/no-fuzz/no-example template
    # structure from the captured load/test.go; whitespace is nonsemantic here.
    expected="""package main
import ("os" "testing" "testing/internal/testdeps"
_test "github.com/anyproto/any-sync-sdk/internal/migrationintent")
var tests = []testing.InternalTest{"""+''.join(
        '{"'+a+'",_test.'+b+'},' for a,b in found)+"""}
var benchmarks = []testing.InternalBenchmark{}
var fuzzTargets = []testing.InternalFuzzTarget{}
var examples = []testing.InternalExample{}
func init() {
testdeps.ModulePath = "github.com/anyproto/any-sync-sdk"
testdeps.ImportPath = "github.com/anyproto/any-sync-sdk/internal/migrationintent"
}
func main() {
m := testing.MainStart(testdeps.TestDeps{}, tests, benchmarks, fuzzTargets, examples)
os.Exit(m.Run())
}"""
    stripped=re.sub(r'^//[^\n]*\n','',text.lstrip(),count=1)
    need(re.sub(r'\s+','',stripped)==re.sub(r'\s+','',expected),
         'complete generated testmain template; no added init/TestMain/selection rewrite')
    return {'path':str(path),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'declaredParents':28,'selectedParents':8,'oldParentsCompileOnly':20,
            'templateSource':MODEL['basis']['goActionSources']['goLoadTest']}


def vet_config(path,args,work,proofs):
    raw=keep_generated(path,work,proofs)
    cfg=parse(raw)
    need(type(cfg) is dict and cfg.get('Compiler')=='gc' and
         cfg.get('SucceedOnTypecheckFailure') is False and not cfg.get('FixArchive'),
         'actual vet retains gc typechecking')
    candidates=[r for r in MODEL['packages'] if not r['generatedTestMain'] and
                cfg.get('ID') in (r['id'],r['baseImportPath']) and cfg.get('Dir')==r['dir']]
    need(len(candidates)==1,'one current vet metadata variant')
    model=candidates[0]
    files=cfg.get('GoFiles') or []
    if model['cgoFiles']:
        allowed=set(model['goFiles']+model['cgoFiles'])
        need(set(model['goFiles'])<=set(files),'all ordinary Cgo-package Go files in vet')
        for value in files:
            if value not in allowed:
                generated_path(value,work,False)
                need(Path(value).name in {'_cgo_gotypes.go','_cgo_import.go'}|{
                     Path(x).stem+'.cgo1.go' for x in model['cgoFiles']},
                     'only corresponding actual Cgo-generated vet Go files')
    else:
        need(sorted(files)==sorted(model['goFiles']),'exact current vet Go files')
    need(cfg['ImportPath'] in (model['id'],model['baseImportPath']),'same actual vet import identity')
    known=set(model['sFiles']+model['hFiles']+model['cFiles'])
    need(set(cfg.get('NonGoFiles') or [])<=known,'only declared active vet non-Go names')
    need(sorted(cfg.get('IgnoredFiles') or [])==model['ignoredFiles'],
         'exact ignored metadata names; no byte/hermetic analyzer claim')
    flags=MODEL['standardVetFlags'] if model['standard'] else MODEL['defaultVetFlags']
    need(args[1:-1]==flags,'unchanged actual default/standard vet flags')
    for field in ('PackageFile','PackageVetx'):
        for key,value in (cfg.get(field) or {}).items():
            need(base_package(key) in MODEL_PACKAGES,'known vet dependency')
            artifact(value,work)
    for key,value in (cfg.get('ImportMap') or {}).items():
        need(base_package(key) in MODEL_PACKAGES and base_package(value) in MODEL_PACKAGES,
             'known actual vet import remapping')
    for field in ('VetxOutput','Stdout'):
        generated_path(cfg[field],work,False)
    if model['module'] is not None:
        module=cfg.get('Module')
        need(type(module) is dict and module.get('Path')==model['module']['path'] and
             (module.get('Version') or None)==model['module']['version'] and
             not module.get('Replace') and not module.get('Error'),'exact current vet module')
    return {'id':model['id'],'standard':model['standard'],'vetxOnly':cfg['VetxOnly'],
            'ignoredAnalyzerInputs':len(model['ignoredFiles']),'ignoredBytesQualified':False,
            'defaultFlagsPreserved':True}

def audit(model,environment,log_raw,shim,exec_prefix,gnu_files,context):
    global MODEL,CONTEXT,MODEL_PACKAGES,CHILD_ENV,IMPORTCFG_EMITTED,IMPORTCFG_VARIANTS
    need(MODEL is None and CONTEXT is None and IMPORTCFG_EMITTED is None and
         IMPORTCFG_VARIANTS is None,'one owner/audit invocation')
    need(type(context) is dict and set(context)=={'checkpoint','read','keep','artifact'} and
         all(callable(x) for x in context.values()),'closed bounded owner callbacks')
    MODEL,CONTEXT,CHILD_ENV=model,context,dict(environment)
    need(MODEL['schema']=='pinkha-journal68-sdk838-runtime-model-v1' and
         len(MODEL['packages'])==363 and len(MODEL['sourceFiles'])==2057 and
         MODEL['selected']['eventCount']==68,'exact current journal model')
    MODEL_PACKAGES={r['baseImportPath']:r for r in MODEL['packages']}
    trace,events=parse_events_and_trace(log_raw)
    work,commands,link_diagnostics=trace_commands(trace,events['journalCgoBackground'])
    need(work==events['globalBuildPrelude']['work'],'same actual trace/prelude work')
    proofs=[];cfgs=set();cfg_variants={};compile_rows=[];asm_rows=[];vet_rows=[];link_rows=[];cgo_rows=[];gnu_rows=[];embed_rows=[]
    testmain=None
    test_invocations=[]
    cgo_models=[r for r in MODEL['packages'] if r['cgoFiles']]
    need(sorted(r['id'] for r in cgo_models)==['net','runtime/cgo'] and
         all(not row[name] for row in cgo_models for name in ('cxxFiles','mFiles','fFiles','sysoFiles')) and
         all(not row['sysoFiles'] for row in MODEL['packages']),
         'only the genuine two Cgo packages, no other language or syso inputs')
    cgo_shape=journal_cgo_context('journal68',CHILD_ENV)
    source_paths={r['path'] for r in MODEL['sourceFiles']}
    gnu_exes={x['path'] for x in gnu_files if set(x['roles'])&{'driver','cc1','as','collect2','ld'}}
    need(CHILD_ENV['CC'] in gnu_exes,'configured compiler already has whole GNU executable-role admission')
    for command in commands:
        now()
        args=command['argv'];exe=args[0]
        if args[:len(exec_prefix)]==exec_prefix:
            need(len(args)==len(exec_prefix)+7,'one exact six-flag test-only shim invocation')
            need(args[len(exec_prefix):]==shim['actualTestArgv'],
                 'original Go trace invokes exactly the witnessed generated test binary/flags')
            test_invocations.append(args)
            continue
        if exe.startswith(GO_TOOLS):
            name=exe[len(GO_TOOLS):]
            need(name in ('compile','asm','link','vet','cgo'),'only admitted Go action executables')
            if args[1:]==['-V=full']:
                continue
            need(not any(x.startswith(('-coveragecfg','-race','-msan','-asan','-pgoprofile','-linkshared'))
                 for x in args),'no instrumentation or shared-link substitution')
            if name=='compile':
                package=option(args,'-p',True)
                output=generated_path(option(args,'-o',True),work,False)
                files=[displayed_source_path(x,command['cwd']) for x in args[1:] if x.endswith('.go')]
                variant=None
                if len(files)==1 and files[0].startswith(work+'/') and files[0].endswith('/_testmain.go'):
                    need(package=='main' and testmain is None,'one observed generated testmain compilation')
                    testmain=files[0]
                else:
                    variant=source_variant(package,files,work)
                    need(set(x for x in files if not x.startswith(work+'/'))<=source_paths,
                         'every actual public compiler input belongs to fixed2057 closure')
                    compile_rows.append({'id':variant['id'],'publicFiles':[x for x in files if not x.startswith(work+'/')],
                       'generatedFiles':[x for x in files if x.startswith(work+'/')],'output':output})
                cfg=option(args,'-importcfg')
                if cfg:
                    cfg=generated_path(cfg,work,False)
                    need(cfg not in cfg_variants and len(cfg_variants)<len(MODEL['packages'])+1,
                         'one finite observed compiler actor per importcfg')
                    cfgs.add((cfg,False))
                    cfg_variants[cfg]={'id':variant['id'] if variant is not None else PACKAGE+'.test',
                                       'linked':False}
                embedded=embed_config(option(args,'-embedcfg'),variant,output,work,proofs)
                if embedded is not None:
                    embed_rows.append(embedded)
                for flag in ('-symabis','-asmhdr'):
                    value=option(args,flag)
                    if value:
                        generated_path(value,work,False)
            elif name=='asm':
                files=[displayed_source_path(x,command['cwd']) for x in args[1:] if x.endswith('.s')]
                package=option(args,'-p',True)
                candidates=[r for r in MODEL['packages'] if package in (r['id'],r['baseImportPath'])
                            and r['dir']==command['cwd'] and set(files)<=set(r['sFiles'])]
                need(files and len(candidates)==1 and set(files)<=source_paths,
                     'exact metadata assembly package/cwd/source subset')
                output=generated_path(option(args,'-o',True),work,False)
                includes=[args[i+1] for i,x in enumerate(args[:-1]) if x=='-I']
                need(len(includes)==2 and includes[0].rstrip('/')==str(Path(output).parent)
                     and includes[1]==CHILD_ENV['GOROOT']+'/pkg/include',
                     'only owned generated and captured standard assembly include roots')
                asm_rows.append({'id':candidates[0]['id'],'files':files,'output':output})
            elif name=='link':
                output=generated_path(option(args,'-o',True),work,False)
                need(output==shim['binary']['path'] and option(args,'-buildmode',True)=='exe',
                     'actual journal executable link output equals same-PID entry binary')
                cfg=generated_path(option(args,'-importcfg',True),work,False)
                need(cfg not in cfg_variants and len(cfg_variants)<len(MODEL['packages'])+1,
                     'one finite observed linker actor per distinct importcfg')
                cfgs.add((cfg,True))
                cfg_variants[cfg]={'id':PACKAGE+'.test','linked':True}
                extld=option(args,'-extld')
                need(extld is None or extld==CHILD_ENV['CC'],'only configured admitted C linker driver')
                link_rows.append({'output':output,'argv':args})
            elif name=='vet':
                need(args[-1].endswith('/vet.cfg'),'one actual vet configuration argument')
                vet_rows.append(vet_config(generated_path(args[-1],work,False),args,work,proofs))
            else:
                for value in args[1:]:
                    if value.endswith(('.go','.c','.h','.o')):
                        path=displayed_source_path(value,command['cwd'])
                        need(path.startswith(work+'/') or any(path in r['cgoFiles'] for r in cgo_models),
                             'Cgo reads only exact original Cgo Go files or its actual owned intermediates')
                objdir=option(args,'-objdir')
                if objdir:
                    generated_path(objdir.rstrip('/'),work,False)
                cgo_rows.append(command)
        elif exe in gnu_exes or exe==CHILD_ENV['CC']:
            need(exe in gnu_exes,'reported configured compiler has actual GNU whole-byte admission')
            if command['cwd']==str(SOURCE):
                output=option(args,'-o',True)
                need(exe==CHILD_ENV['CC'] and '-c' not in args and
                     command['environment']==['TERM=dumb'] and
                     re.fullmatch(re.escape(work)+r'/b[0-9]{3}/_cgo_\.o',output) and
                     'backgroundProbe' not in command,
                     'only source-defined gccld uses the unchanged SDK module-root cwd')
                at=args.index('-o')
                journal_cgo_compiler_prefix([v.replace(work,'$WORK') for v in args[:at]],cgo_shape,work)
                objdir=str(Path(output).parent)
                objects=[value for value in args[at+2:] if value.endswith('.o')]
                need(objects and objects[0]==objdir+'/_cgo_main.o' and
                     len(objects)==len(set(objects)) and
                     all(str(Path(value).parent)==objdir and
                         re.fullmatch(r'(?:_cgo_main|_x[0-9]{3})\.o',Path(value).name)
                         for value in objects),
                     'same owned Cgo main/object set, no unadmitted syso source')
            else:
                need(command['cwd'] in {r['dir'] for r in cgo_models} or
                     command['cwd']==work or command['cwd'].startswith(work+'/'),
                     'GNU work belongs to exact two Cgo source packages or actual owned directory')
            need(not any(x.startswith(('@','-fplugin','-specs=','-wrapper')) for x in args[1:]),
                 'no unadmitted plugin/spec/wrapper/response-file expansion')
            for value in args[1:]:
                if value.endswith(('.c','.S','.s','.o','.h')):
                    path=displayed_source_path(value,command['cwd'])
                    need(path.startswith(work+'/') or any(path in r['cFiles']+r['sFiles']+r['hFiles']
                         for r in cgo_models),'GNU original input belongs to exact Cgo source set')
                    if path.startswith(work+'/'):
                        artifact(path,work)
                        if value.endswith(('.c','.h','.S','.s')):
                            keep_generated(path,work,proofs)
            gnu_rows.append(command)
        else:
            raise RuntimeError('unexpected actual reported executable '+exe[:512])
    need(len(test_invocations)==1,'one original Go-dispatched selected binary via exact shim')
    need(len(link_rows)<=1,'at most one new journal link; original cache hits remain allowed')
    if testmain is None:
        # cmd/go/internal/test.test writes _testmain.go in the same compile
        # action directory as a.Target even when the compile/link is cached.
        testmain=str(Path(shim['binary']['path']).parent/'_testmain.go')
    IMPORTCFG_EMITTED=original_importcfg_emissions(log_raw,work,sorted(cfg_variants))
    IMPORTCFG_VARIANTS=cfg_variants
    need(set(cfg_variants)=={path for path,_linked in cfgs},
         'exact actual compiler/linker configurations, no assumed fresh-cache coverage')
    main_proof=testmain_proof(testmain,work,proofs)
    imports=[import_config(path,work,proofs,linked) for path,linked in sorted(cfgs)]
    need(len({r['id'] for r in compile_rows})==len(compile_rows),'no duplicate ordinary compile variant')
    return {'schema':'pinkha-journal68-observed-build-audit-v1','work':work,
       'reportedToolCommands':len(commands),'compiledPackages':compile_rows,'assembly':asm_rows,
       'vet':vet_rows,'defaultVetEnabledByOriginalCommand':True,
       'targetDefaultVetActionObserved':any(base_package(r['id'])==PACKAGE and not r['vetxOnly'] for r in vet_rows),
       'importConfigurations':imports,'embeddedConfigurations':embed_rows,
       'originalImportConfigEmissionCount':len(IMPORTCFG_EMITTED),
       'identicalRepeatedPackageFilesObserved':sum(
           len(row['identicalRepeatedPackageFiles']) for row in imports),
       'repeatedPackageFilesPolicy':'EXACT_CURRENT_FORTEST_MULTIPLICITY_AND_ORIGINAL_BODY',
       'generatedTestMain':main_proof,'link':link_rows,
       'cgo':cgo_rows,'gnu':gnu_rows,'actualTestArgv':shim['actualTestArgv'],
       'journalCgoBackground':events['journalCgoBackground'],
       'internalLinkProbeDiagnostics':link_diagnostics,
       'compilerIdentityProbeIsUnprintedTrustedDriverDependency':True,
       'actualTestExecPrefix':exec_prefix,'linkedOrCacheCopiedBinary':shim['binary'],
       'normalQualifiedBuildCacheHitsAllowed':True,'completeFreshCompileCoverageClaim':False,
       'testResultCacheDisabled':True,'testEvents':events,'retainedGeneratedProofs':proofs,
       'ignoredAnalyzerBytesQualified':False,'hermeticGNUOrAnalyzerIOClaim':False}
