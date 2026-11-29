def opened(path,flags,mode=0o600):
    path = Path(path)
    require(path.is_absolute() and '..' not in path.parts and '\\' not in str(path),
            'fixed absolute physical path')
    state = getattr(opened, '_custody', None)
    if state is None:
        state = {'failed':False, 'records':None}
        opened._custody = state
    require(not state['failed'], 'no new path walk after uncertain descriptor cleanup')
    # Two records suffice for the original incremental parent/next walk.
    # Allocate/register both records before any open; a failed close is never retried.
    records = [[None,False,False,None], [None,False,False,None]]
    state['records'] = records

    def acquire(name, open_flags, parent=None, leaf=False):
        entry = records[0] if records[0][0] is None else records[1]
        require(entry[0] is None, 'bounded two-descriptor path walk')
        entry[1] = False
        entry[2] = False
        entry[3] = None
        previous = signal.pthread_sigmask(
            signal.SIG_BLOCK, (signal.SIGALRM,signal.SIGTERM,signal.SIGINT))
        try:
            if leaf:
                entry[0] = os.open(name,open_flags,mode,dir_fd=parent)
            else:
                entry[0] = os.open(name,open_flags,dir_fd=parent)
            return entry[0]
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK,previous)

    def cleanup(keep=None):
        first_error = None
        for entry in reversed(records):
            fd = entry[0]
            if fd is None or (keep is not None and fd == keep):
                continue
            if entry[1]:
                if first_error is None:
                    first_error = entry[3] or RuntimeError('uncertain descriptor is not retried')
                continue
            try:
                previous = signal.pthread_sigmask(
                    signal.SIG_BLOCK, (signal.SIGALRM,signal.SIGTERM,signal.SIGINT))
                try:
                    entry[1] = True
                    os.close(fd)
                    entry[0] = None
                    entry[2] = False
                finally:
                    signal.pthread_sigmask(signal.SIG_SETMASK,previous)
            except BaseException as error:
                state['failed'] = True
                if entry[3] is None:
                    entry[3] = error
                if first_error is None:
                    first_error = error
        if first_error is not None:
            state['failed'] = True
            failure = RuntimeError('GNU owner: path descriptor cleanup failed; '
                                   'descriptor/uncertain/transferred/error records ' + repr(records))
            failure.gnu_parent_opened_custody = state
            raise failure from first_error

    try:
        fd = acquire('/',os.O_PATH | os.O_DIRECTORY | os.O_CLOEXEC)
        if str(path) == '/':
            result = fd
        else:
            for name in path.parts[1:-1]:
                tick()
                nxt = acquire(name,os.O_PATH | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
                              parent=fd)
                cleanup(keep=nxt)
                fd = nxt
            result = acquire(path.name,flags | os.O_NOFOLLOW | os.O_CLOEXEC,
                             parent=fd,leaf=True)
        cleanup(keep=result)
        for entry in records:
            if entry[0] == result:
                entry[2] = True
                return result
        raise RuntimeError('GNU owner: returned path descriptor has no custody record')
    except BaseException:
        # Until a successful return, the leaf remains owned even if a parent close fails.
        cleanup()
        raise
