OWNERSHIP_SIGNALS = {signal.SIGALRM, signal.SIGTERM, signal.SIGINT}
OWNED_HANDLE_LIMIT = 24


def fd_token(fd):
    observed = os.fstat(fd)
    return (observed.st_dev, observed.st_ino, stat.S_IFMT(observed.st_mode))


def open_owned(path, flags, mode=0o777, *, dir_fd=None):
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNERSHIP_SIGNALS)
    fd = None
    try:
        need(len(live_fds) + len(live_scanners) < OWNED_HANDLE_LIMIT,
             "prospective owned descriptor/iterator bound")
        fd = os.open(path, flags, mode, dir_fd=dir_fd)
        try:
            live_fds[fd] = {"identity": None, "uncertainClose": False}
        except BaseException:
            # Registration itself must not strand a successful acquisition.
            os.close(fd)
            raise
        try:
            live_fds[fd]["identity"] = fd_token(fd)
        except BaseException:
            try:
                os.close(fd)
            except BaseException:
                live_fds[fd]["uncertainClose"] = True
            else:
                del live_fds[fd]
            raise
        return fd
    finally:
        # A pending handler can raise here, before the caller assigns its local
        # variable. The global registry already owns the acquired descriptor.
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)


def close_owned(fd):
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNERSHIP_SIGNALS)
    try:
        need(fd in live_fds, "only a registered owned descriptor may be closed")
        entry = live_fds[fd]
        need(not entry["uncertainClose"] and entry["identity"] is not None,
             "never repeat an uncertain descriptor close")
        try:
            need(fd_token(fd) == entry["identity"], "same owned descriptor inode/type")
        except BaseException:
            entry["uncertainClose"] = True
            raise
        try:
            os.close(fd)
        except BaseException:
            entry["uncertainClose"] = True
            raise
        del live_fds[fd]
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)


def close_scanner(key):
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNERSHIP_SIGNALS)
    try:
        need(key in live_scanners, "registered directory iterator")
        entry = live_scanners[key]
        need(not entry["uncertainClose"], "never repeat an uncertain iterator close")
        try:
            entry["iterator"].close()
        except BaseException:
            entry["uncertainClose"] = True
            raise
        del live_scanners[key]
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)


@contextlib.contextmanager
def owned_entries(fd):
    scanner = None
    key = None
    try:
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNERSHIP_SIGNALS)
        try:
            need(len(live_fds) + len(live_scanners) < OWNED_HANDLE_LIMIT,
                 "prospective directory iterator bound")
            scanner = os.scandir(fd)
            key = id(scanner)
            live_scanners[key] = {"iterator": scanner, "uncertainClose": False}
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
        yield scanner
    finally:
        if key is not None and key in live_scanners:
            close_scanner(key)


def close_all_owned(keep=None):
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNERSHIP_SIGNALS)
    errors = []
    try:
        for key in list(live_scanners):
            try:
                close_scanner(key)
            except BaseException as error:
                errors.append(type(error).__name__ + ": " + str(error))
        for fd in reversed(list(live_fds)):
            if fd == keep:
                continue
            try:
                close_owned(fd)
            except BaseException as error:
                errors.append(type(error).__name__ + ": " + str(error))
        return errors
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)
