def run_action(spec, executable, inputs, kind=None):
    global _total_original_output, _live_child, _child_launch_errors
    check_time()
    require(len(_attempts) < 34 and type(spec) is dict and
            type(spec['argv']) is list and 1 <= len(spec['argv']) <= 64 and
            all(type(x) is str and 0 < len(x) <= 4096 and '\x00' not in x for x in spec['argv']),
            'finite explicit action vector')
    stdin = spec['stdinUTF8'].encode('utf-8')
    require(len(stdin) <= 65536 and len(stdin) == spec['stdin']['bytes'] and
            hashlib.sha256(stdin).hexdigest() == spec['stdin']['sha256'],
            'exact fixed action stdin')
    action_start = time.monotonic()
    action_end = min(DEADLINE,action_start+5.0)
    signal.setitimer(signal.ITIMER_REAL,max(.001,action_end-time.monotonic()))
    row = {'sequence':len(_attempts),'label':spec['label'],'kind':kind or spec['kind'],
           'argv':list(spec['argv']),'cwd':spec['cwd'],'stdin':dict(spec['stdin']),
           'stdinWrittenBytes':0,'stdout':None,'stderr':None,'exitCode':None,
           'pid':None,'processIdentity':None,'directReaped':False,'forcedCleanup':False,
           'cleanupSignals':[],'cleanupErrors':[],'pipeEOF':{'stdout':False,'stderr':False},
           'launchStarted':False,'launchReturnedHandle':False,'normalDirectCompletion':False,
           'executable':as_pin(executable)}
    _attempts.append(row)
    out, err = bytearray(), bytearray()
    process = None
    identity = None
    selector = None
    execfd = None
    original_error = None
    # This record exists before the executable can be returned by the resolver.
    # It stays owned through mask restoration; an uncertain numeric close is never retried.
    executable_custody = [None,False,None]

    def acquire_executable():
        previous = signal.pthread_sigmask(signal.SIG_BLOCK,SIGNALS)
        try:
            executable_custody[0] = inputs.open_executable(executable)
            return executable_custody[0]
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK,previous)

    def release_executable():
        fd = executable_custody[0]
        if fd is None:
            return
        if executable_custody[1]:
            failure = RuntimeError('GNU action: uncertain executable descriptor is not retried; ' +
                                   repr(executable_custody))
            failure.gnu_action_executable_custody = executable_custody
            raise failure from executable_custody[2]
        try:
            previous = signal.pthread_sigmask(signal.SIG_BLOCK,SIGNALS)
            try:
                executable_custody[1] = True
                os.close(fd)
                executable_custody[0] = None
                executable_custody[1] = False
            finally:
                signal.pthread_sigmask(signal.SIG_SETMASK,previous)
        except BaseException as error:
            if executable_custody[2] is None:
                executable_custody[2] = error
            failure = RuntimeError('GNU action: executable descriptor close failed; ' +
                                   repr(executable_custody))
            failure.gnu_action_executable_custody = executable_custody
            raise failure from error

    def cleanup_error(error):
        row['cleanupErrors'].append({'type':type(error).__name__,'message':str(error)[:512]})

    try:
        inputs.audit_preload_control()
        enter_cwd(spec['cwd'],inputs)
        temporary_empty()
        execfd = acquire_executable()
        require(not os.get_inheritable(execfd),'fresh readonly executable starts CLOEXEC')
        before_fds = self_fds()
        require(set(before_fds) <= {0,1,2,execfd},'no unrelated supervisor handles at fork')
        row['launchStarted'] = True
        previous_mask = signal.pthread_sigmask(signal.SIG_BLOCK,{signal.SIGTERM,signal.SIGINT})
        try:
            process = subprocess.Popen(spec['argv'],executable='/proc/self/fd/%d'%execfd,
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                cwd=spec['cwd'],env=_environment,close_fds=True,pass_fds=(execfd,),
                preexec_fn=lambda:child_limits(execfd),start_new_session=False)
            _live_child = process
            row['pid'] = process.pid
            row['launchReturnedHandle'] = True
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK,previous_mask)
        identity = cleanup_identity(process.pid)
        require(identity['ppid'] == os.getpid() and
                identity['pgid'] == identity['sid'] == os.getpgrp() and
                identity['startTicks'] > 0,'actual unreaped direct child in sole f9 group')
        row['processIdentity'] = identity
        _known_children.append(dict(identity))
        release_executable()
        execfd = None
        selector = selectors.DefaultSelector()
        for name,stream in (('stdout',process.stdout),('stderr',process.stderr)):
            os.set_blocking(stream.fileno(),False)
            selector.register(stream,selectors.EVENT_READ,name)
        if stdin:
            os.set_blocking(process.stdin.fileno(),False)
            selector.register(process.stdin,selectors.EVENT_WRITE,'stdin')
        else:
            process.stdin.close()
        while selector.get_map():
            resource_check()
            require(time.monotonic() < action_end,'five-second action and enclosing work deadline')
            events = selector.select(min(.05,max(0.0,action_end-time.monotonic())))
            for key,_mask in events:
                check_time()
                name, stream = key.data, key.fileobj
                if name == 'stdin':
                    at = row['stdinWrittenBytes']
                    try:
                        count = os.write(stream.fileno(),stdin[at:at+4096])
                    except BlockingIOError:
                        continue
                    require(count > 0,'bounded stdin pipe progress')
                    row['stdinWrittenBytes'] += count
                    if row['stdinWrittenBytes'] == len(stdin):
                        selector.unregister(stream)
                        stream.close()
                else:
                    destination = out if name == 'stdout' else err
                    remaining = min(MAX_ACTION_OUTPUT-len(destination),
                                    MAX_ALL_ACTION_OUTPUT-_total_original_output-_retained_output_bytes)
                    require(remaining > 0,'prospective pipe read/EOF allowance before syscall')
                    try:
                        data = os.read(stream.fileno(),min(65536,remaining))
                    except BlockingIOError:
                        continue
                    if not data:
                        row['pipeEOF'][name] = True
                        selector.unregister(stream)
                        stream.close()
                    else:
                        destination.extend(data)
                        _total_original_output += len(data)
                        require(len(destination) <= MAX_ACTION_OUTPUT and
                                _total_original_output+_retained_output_bytes <= MAX_ALL_ACTION_OUTPUT,
                                'actual original output counts within both caps')
        require(row['stdinWrittenBytes'] == len(stdin) and all(row['pipeEOF'].values()),
                'complete stdin and independent stdout/stderr EOF')
        while os.waitid(os.P_PID,process.pid,os.WEXITED | os.WNOHANG | os.WNOWAIT) is None:
            resource_check()
            require(time.monotonic() < action_end,'direct action exit before both deadlines')
            time.sleep(.01)
        require(cleanup_identity(process.pid) == identity,'same unreaped child before normal reap')
        remaining = min(action_end,DEADLINE)-time.monotonic()
        require(remaining > 0,'bounded normal direct reap')
        row['exitCode'] = process.wait(timeout=remaining)
        row['directReaped'] = True
        _live_child = None
        require(row['exitCode'] == 0,'original GNU/loader action succeeded with exit zero')
        require(time.monotonic() < action_end,'action complete inside five-second bound')
        temporary_empty()
        row['normalDirectCompletion'] = True
    except BaseException as exc:
        original_error = exc
        row['error'] = {'type':type(exc).__name__,'message':str(exc)[:2048]}
        if process is None and row['launchStarted']:
            _child_launch_errors += 1
            row['launchEffectUncertain'] = True
    finally:
        try:
            signal.setitimer(signal.ITIMER_REAL,max(.001,
                (_final_deadline if original_error is not None else DEADLINE)-time.monotonic()))
        except BaseException as exc:
            cleanup_error(exc)
        try:
            release_executable()
        except BaseException as exc:
            cleanup_error(exc)
        if selector is not None:
            try:
                selector.close()
            except BaseException as exc:
                cleanup_error(exc)
        if process is not None:
            for stream in (process.stdin,process.stdout,process.stderr):
                try:
                    if stream is not None:
                        stream.close()
                except BaseException as exc:
                    cleanup_error(exc)
            if not row['directReaped']:
                try:
                    cleanup_direct(process,row,identity)
                except BaseException as exc:
                    cleanup_error(exc)
            if row['directReaped']:
                _live_child = None
        for name,raw in (('stdout',out),('stderr',err)):
            row[name] = {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
                         'base64':base64.b64encode(raw).decode('ascii')}
        row['elapsedSeconds'] = time.monotonic()-action_start
        row['retainedOriginalOutputComplete'] = all(row['pipeEOF'].values())
    if original_error is not None:
        raise original_error
    require(executable_custody[0] is None and not executable_custody[1] and
            row['directReaped'] and row['exitCode'] == 0 and not row['forcedCleanup'] and
            not row['cleanupErrors'] and row['normalDirectCompletion'],
            'complete normally reaped action only')
    inputs.audit_preload_control()
    return bytes(out),bytes(err),row
