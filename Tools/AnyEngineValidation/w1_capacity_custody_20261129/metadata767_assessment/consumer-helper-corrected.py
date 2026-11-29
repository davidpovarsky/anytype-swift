def scan_consumers(cache_root, inode_pairs, checkpoint):
    """Read one bounded current reference snapshot for the fixed old767 cache.

    This is a refusal/admission observation, not a lock or future-inactivity
    guarantee. The caller owns physical cache admission, resource floors,
    exclusive coordination and every archive/retirement decision.
    No command line, environment, signal, payload or historical PID is used.
    """
    import hashlib
    import json
    import os
    import stat
    import time
    import signal

    fixed_root = "/var/lib/pinkha-w1-structural-integrations22-20261128-metadata1/cache"
    expected_owner = [2049, 2892447, 16832, 0, 0]
    limits = {"seconds": 10, "pids": 8192, "procNames": 16384,
              "fdObservations": 100000, "mapsBytesPerRead": 1048576,
              "mapsBytesTotal": 33554432, "statBytesPerRead": 16384,
              "linkBytes": 8192, "openFileDescriptorsUsed": 4}
    started = time.monotonic()
    deadline = started + limits["seconds"]
    started_utc_ns = str(time.time_ns())
    self_pid = os.getpid()
    counts = {"processes": 0, "emptyKernelOrZombieProcesses": 0,
              "fdObservations": 0, "mapRows": 0, "mapsBytes": 0,
              "statBytes": 0, "referenceChecks": 0}
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    file_flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC
    path_prefix = os.fsencode(fixed_root)
    digest = hashlib.sha256()
    proc_device = None
    admitted_inodes = set()

    def need(value, message):
        if not value:
            raise RuntimeError("old767 consumer admission: " + message)

    def tick():
        need(time.monotonic() < deadline, "ten-second deadline")
        need(checkpoint() is None, "checkpoint must return None")
        need(time.monotonic() < deadline, "deadline after checkpoint")

    def first5(s):
        return [s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid]

    def decimal_name(value):
        return bool(value) and all(48 <= c <= 57 for c in value) and (
            len(value) == 1 or value[0] != 48)

    def names(fd, purpose):
        found = []
        with os.scandir(fd) as iterator:
            for entry in iterator:
                tick()
                name = os.fsencode(entry.name)
                need(len(found) < limits["procNames" if purpose == "proc" else "fdObservations"],
                     "bounded " + purpose + " name discovery")
                need(0 < len(name) <= 255 and b"/" not in name and b"\x00" not in name
                     and name not in (b".", b".."), "ordinary single proc name")
                if purpose == "proc":
                    if not decimal_name(name):
                        found.append((False, name))
                        continue
                    need(int(name) > 0, "positive PID")
                    found.append((True, name))
                else:
                    need(decimal_name(name), "decimal FD entry")
                    counts["fdObservations"] += 1
                    need(counts["fdObservations"] <= limits["fdObservations"],
                         "total FD observation bound")
                    found.append(name)
        if purpose == "proc":
            result = sorted(name for is_pid, name in found if is_pid)
            need(len(result) <= limits["pids"], "PID count bound")
        else:
            result = sorted(found)
        need(len(set(result)) == len(result), "unique proc names")
        return result

    def open_dir(parent_fd, name):
        tick()
        before = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
        need(stat.S_ISDIR(before.st_mode) and before.st_dev > 0 and before.st_ino > 0,
             "positive physical proc directory identity")
        fd = os.open(name, flags, dir_fd=parent_fd)
        try:
            need(first5(os.fstat(fd)) == first5(before), "proc directory discovery/open identity")
            need(os.fstat(fd).st_dev == proc_device, "same proc filesystem")
            return fd, first5(before)
        except BaseException:
            os.close(fd)
            raise

    def read_proc_file(parent_fd, name, cap, maps=False):
        tick()
        fd = os.open(name, file_flags, dir_fd=parent_fd)
        try:
            before = os.fstat(fd)
            need(stat.S_ISREG(before.st_mode) and before.st_dev == proc_device,
                 "ordinary proc metadata pseudo-file")
            chunks = bytearray()
            while True:
                tick()
                data = os.read(fd, min(65536, cap - len(chunks) + 1))
                if not data:
                    break
                need(len(chunks) + len(data) <= cap, "proc metadata read bound")
                if maps:
                    counts["mapsBytes"] += len(data)
                    need(counts["mapsBytes"] <= limits["mapsBytesTotal"],
                         "total maps byte bound")
                else:
                    counts["statBytes"] += len(data)
                    need(counts["statBytes"] <= limits["pids"] * 2 * limits["statBytesPerRead"],
                         "total stat byte bound")
                chunks.extend(data)
            after = os.fstat(fd)
            need(first5(after) == first5(before), "proc pseudo-file identity unchanged")
            return bytes(chunks)
        finally:
            os.close(fd)

    def process_identity(pid_fd, pid):
        data = read_proc_file(pid_fd, b"stat", limits["statBytesPerRead"])
        need(data.startswith(str(pid).encode("ascii") + b" ("), "stat PID match")
        close = data.rfind(b")")
        need(close >= 0, "complete stat comm delimiter")
        fields = data[close + 1:].split()
        need(len(fields) >= 20 and len(fields[0]) == 1, "complete proc stat fields")
        need(fields[6].isdigit() and fields[19].isdigit(), "decimal flags/start ticks")
        flags_value, start_ticks = int(fields[6]), int(fields[19])
        need(0 <= start_ticks <= 18446744073709551615,
             "unsigned 64-bit current process start ticks")
        return {"pid": pid, "startTicks": start_ticks,
                "kernelThread": bool(flags_value & 0x00200000),
                "state": fields[0].decode("ascii")}

    def exact_cache_path(target):
        return (target == path_prefix or target == path_prefix + b" (deleted)"
                or target.startswith(path_prefix + b"/"))

    def reference(parent_fd, name, pid, kind, allow_absent=False):
        tick()
        try:
            target = os.readlink(name, dir_fd=parent_fd)
        except FileNotFoundError:
            need(allow_absent, "missing ordinary " + kind + " reference")
            try:
                os.stat(name, dir_fd=parent_fd, follow_symlinks=True)
            except FileNotFoundError:
                return None
            raise RuntimeError("old767 consumer admission: inconsistent absent " + kind)
        need(isinstance(target, bytes) and len(target) <= limits["linkBytes"],
             "bounded raw proc reference")
        s = os.stat(name, dir_fd=parent_fd, follow_symlinks=True)
        counts["referenceChecks"] += 1
        need(not exact_cache_path(target) and (s.st_dev, s.st_ino) not in admitted_inodes,
             "live cache reference pid=" + str(pid) + " kind=" + kind)
        if kind in ("cwd", "root"):
            need(stat.S_ISDIR(s.st_mode), "directory " + kind + " reference")
        return [s.st_dev, s.st_ino, stat.S_IFMT(s.st_mode),
                hashlib.sha256(target).hexdigest()]

    def inspect_maps(data, pid):
        for line in data.splitlines():
            tick()
            fields = line.split(None, 5)
            need(len(fields) in (5, 6), "complete maps metadata row")
            bounds = fields[0].split(b"-")
            device = fields[3].split(b":")
            need(len(bounds) == 2 and len(device) == 2 and fields[4].isdigit(),
                 "maps address/device/inode grammar")
            need(all(0 < len(value) <= 16 and all(c in b"0123456789abcdefABCDEF" for c in value)
                     for value in bounds + device + [fields[2]]), "bounded maps hexadecimal fields")
            need(len(fields[4]) <= 20 and len(fields[1]) == 4
                 and fields[1][0:1] in (b"r", b"-")
                 and fields[1][1:2] in (b"w", b"-")
                 and fields[1][2:3] in (b"x", b"-")
                 and fields[1][3:4] in (b"p", b"s"), "maps permission grammar")
            inode = int(fields[4])
            dev = os.makedev(int(device[0], 16), int(device[1], 16))
            target = fields[5] if len(fields) == 6 else b""
            need(not exact_cache_path(target) and (dev, inode) not in admitted_inodes,
                 "live cache reference pid=" + str(pid) + " kind=maps")
            counts["mapRows"] += 1

    def observe():
        nonlocal proc_device, admitted_inodes
        need(type(cache_root) is str and cache_root == fixed_root, "one fixed cache root only")
        need(type(inode_pairs) in (list, tuple, set, frozenset) and len(inode_pairs) == 1016,
             "complete 1016-row inode set required")
        admitted_inodes = set()
        for pair in inode_pairs:
            need(type(pair) in (list, tuple) and len(pair) == 2
                 and all(type(value) is int and value > 0 for value in pair),
                 "exact positive device/inode pair")
            need(pair[0] == expected_owner[0], "cache inode device")
            admitted_inodes.add(tuple(pair))
        need(len(admitted_inodes) == 1016 and tuple(expected_owner[:2]) in admitted_inodes,
             "unique cache inodes including root")
        need(callable(checkpoint) and os.geteuid() == 0, "Root identity and finite checkpoint")
        tick()
        need(first5(os.lstat(cache_root)) == expected_owner, "current fixed cache root owner")

        proc_fd = os.open("/proc", flags)
        try:
            proc_stat = os.fstat(proc_fd)
            need(stat.S_ISDIR(proc_stat.st_mode), "physical proc root")
            proc_device = proc_stat.st_dev
            proc_owner = first5(proc_stat)
            initial = names(proc_fd, "proc")
            need(str(self_pid).encode("ascii") in initial, "current self PID present")
            for name in initial:
                pid = int(name)
                if pid == self_pid:
                    continue
                tick()
                pid_fd, pid_owner = open_dir(proc_fd, name)
                try:
                    before = process_identity(pid_fd, pid)
                    empty_allowed = before["kernelThread"] or before["state"] in ("Z", "X")
                    cwd = reference(pid_fd, b"cwd", pid, "cwd", empty_allowed)
                    root = reference(pid_fd, b"root", pid, "root", empty_allowed)
                    fd_dir, fd_owner = open_dir(pid_fd, b"fd")
                    try:
                        initial_fds = names(fd_dir, "fd")
                        fd_refs = [(n, reference(fd_dir, n, pid, "fd")) for n in initial_fds]
                        maps = read_proc_file(pid_fd, b"maps", limits["mapsBytesPerRead"], maps=True)
                        inspect_maps(maps, pid)
                        # Compare references again without retaining paths or map contents.
                        need(names(fd_dir, "fd") == initial_fds, "FD names stable during process observation")
                        for n, old in fd_refs:
                            need(reference(fd_dir, n, pid, "fd") == old,
                                 "FD target identity stable during process observation")
                        need(first5(os.fstat(fd_dir)) == fd_owner
                             and first5(os.stat(b"fd", dir_fd=pid_fd, follow_symlinks=False)) == fd_owner,
                             "FD directory binding unchanged")
                    finally:
                        os.close(fd_dir)
                    need(reference(pid_fd, b"cwd", pid, "cwd", empty_allowed) == cwd
                         and reference(pid_fd, b"root", pid, "root", empty_allowed) == root,
                         "cwd/root references stable during process observation")
                    after = process_identity(pid_fd, pid)
                    need(before["pid"] == after["pid"] and before["startTicks"] == after["startTicks"]
                         and before["kernelThread"] == after["kernelThread"],
                         "same current process, no PID reuse")
                    if cwd is None or root is None:
                        need(empty_allowed and (after["kernelThread"] or after["state"] in ("Z", "X"))
                             and not initial_fds and not maps,
                             "only witnessed empty kernel/zombie references may be absent")
                        counts["emptyKernelOrZombieProcesses"] += 1
                    need(first5(os.fstat(pid_fd)) == pid_owner
                         and first5(os.stat(name, dir_fd=proc_fd, follow_symlinks=False)) == pid_owner,
                         "current PID directory binding unchanged")
                    row = {"pid": pid, "startTicks": before["startTicks"],
                           "kernelThread": before["kernelThread"], "procOwner": pid_owner,
                           "fdCount": len(initial_fds), "mapsBytes": len(maps),
                           "mapsSHA256": hashlib.sha256(maps).hexdigest()}
                    digest.update(json.dumps(row, sort_keys=True, separators=(",", ":"),
                                             ensure_ascii=True, allow_nan=False).encode("ascii") + b"\n")
                    counts["processes"] += 1
                finally:
                    os.close(pid_fd)
            need(names(proc_fd, "proc") == initial, "complete PID names stable across bounded snapshot")
            need(first5(os.fstat(proc_fd)) == proc_owner
                 and first5(os.lstat("/proc")) == proc_owner, "proc root binding unchanged")
            need(first5(os.lstat(cache_root)) == expected_owner, "fixed cache root owner unchanged")
            tick()
            return {"schema": "pinkha-old767-cache-consumer-snapshot-v1",
                    "status": "NO_OBSERVED_CURRENT_CACHE_REFERENCES_SNAPSHOT_ONLY",
                    "root": fixed_root, "rootOwner": expected_owner,
                    "inodePairs": len(admitted_inodes), "excludedSelfPID": self_pid,
                    "excludedOtherPIDs": 0, "pidNamesBeforeAfterEqual": True,
                    "samePIDStartTicksAndReferenceBindings": True,
                    "noObservedMatches": True, "processIdentityDigestSHA256": digest.hexdigest(),
                    "observations": counts, "limits": limits,
                    "startedUTCNanoseconds": started_utc_ns, "endedUTCNanoseconds": str(time.time_ns()),
                    "elapsedSeconds": time.monotonic() - started,
                    "scope": "Bounded current cwd/root/fd/maps observation only; no future inactivity or atomic global snapshot guarantee.",
                    "commandLinesRead": False, "environmentsRead": False,
                    "signalsSent": 0, "historicalPIDsProbed": 0}
        finally:
            os.close(proc_fd)

    def own_timeout(signum, frame):
        raise TimeoutError("old767 consumer admission: nested ten-second hard deadline")

    previous_handler = signal.getsignal(signal.SIGALRM)
    previous_alarm = signal.getitimer(signal.ITIMER_REAL)
    need(previous_alarm[1] == 0.0, "one-shot caller alarm required")
    alarm_started = time.monotonic()
    if previous_alarm[0] > 0:
        deadline = min(deadline, alarm_started + previous_alarm[0])
    signal.signal(signal.SIGALRM, own_timeout)
    signal.setitimer(signal.ITIMER_REAL, max(0.000001, deadline - time.monotonic()))
    try:
        return observe()
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous_handler)
        if previous_alarm[0] > 0:
            left = previous_alarm[0] - (time.monotonic() - alarm_started)
            signal.setitimer(signal.ITIMER_REAL, max(0.000001, left))
