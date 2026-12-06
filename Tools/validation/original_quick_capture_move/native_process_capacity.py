"""Read exact native process capacity through installed Darwin libproc; never release ownership."""
import ctypes, datetime, hashlib, json, os, pathlib, re, resource

def read_process_capacity(developer_dir, required_increment, destination):
    assert os.getuid() == os.geteuid() == 501
    assert ctypes.sizeof(ctypes.c_int) == 4 and required_increment == 220
    header = pathlib.Path(developer_dir) / "Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk/usr/include/sys/proc_info.h"
    text = header.read_text()
    for name, value in [("PROC_ALL_PIDS", 1), ("PROC_UID_ONLY", 4), ("PROC_RUID_ONLY", 5)]:
        match = re.search(r"#define\s+" + name + r"\s+(\d+)", text)
        assert match is not None and int(match.group(1)) == value
    lib = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True)
    lib.proc_listpids.argtypes = [ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_int]
    lib.proc_listpids.restype = ctypes.c_int
    system = ctypes.CDLL("/usr/lib/libSystem.B.dylib", use_errno=True)
    system.sysctlbyname.argtypes = [ctypes.c_char_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t), ctypes.c_void_p, ctypes.c_size_t]
    system.sysctlbyname.restype = ctypes.c_int

    def kernel(name):
        value = ctypes.c_int()
        size = ctypes.c_size_t(ctypes.sizeof(value))
        assert system.sysctlbyname(name.encode(), ctypes.byref(value), ctypes.byref(size), None, 0) == 0, (name, ctypes.get_errno())
        assert size.value == ctypes.sizeof(value)
        return value.value

    maximum, peruid = kernel("kern.maxproc"), kernel("kern.maxprocperuid")
    assert 0 < peruid <= maximum < 1000000

    def sample(kind, identity):
        needed = lib.proc_listpids(kind, identity, None, 0)
        assert needed > 0, (kind, ctypes.get_errno())
        size = max(needed + 4096, maximum * 4 + 4096)
        assert size % 4 == 0
        array = (ctypes.c_int * (size // 4))()
        returned = lib.proc_listpids(kind, identity, array, size)
        assert 0 < returned < size and returned % 4 == 0, (kind, returned, size)
        pids = list(array)[:returned // 4]
        assert len(pids) == len(set(pids)) and all(pid >= 0 for pid in pids)
        assert os.getpid() in pids
        return {"kind": kind, "identity": identity, "sizing_bytes": needed,
                "allocated_bytes": size, "returned_bytes": returned, "complete_buffer": True, "pids": pids}

    samples = [{"all": sample(1, 0), "uid": sample(4, os.geteuid()), "ruid": sample(5, os.getuid())} for _ in range(2)]
    all_pids = set().union(*(set(value["all"]["pids"]) for value in samples))
    uid_pids = set().union(*(set(value[key]["pids"]) for value in samples for key in ["uid", "ruid"]))
    limits = resource.getrlimit(resource.RLIMIT_NPROC)
    finite_limits = [limit for limit in limits if limit != resource.RLIM_INFINITY and limit > 0]
    effective_uid_limit = min([peruid] + finite_limits)
    result = {"at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
              "API": "installed Darwin libproc.proc_listpids; two complete ALL/UID/RUID samples",
              "source_header": str(header), "source_header_sha256": hashlib.sha256(header.read_bytes()).hexdigest(),
              "reader_sha256": hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest(),
              "uid_count": len(uid_pids), "uid_limit": effective_uid_limit, "kernel_uid_limit": peruid,
              "global_count": len(all_pids), "global_limit": maximum, "rlimit_nproc": list(limits),
              "own_increment_estimate": required_increment, "samples": samples,
              "limitations": "Count equivalence only. No foreign compiler absence or ownership release inferred; original live leases, future producer reserve, cache locks, SDK and source guards remain required."}
    pathlib.Path(destination).write_text(json.dumps(result, indent=2) + "\n")
    assert effective_uid_limit - len(uid_pids) > required_increment and maximum - len(all_pids) > required_increment, "NO_DISPATCH: exact process need"
    return {key: value for key, value in result.items() if key != "samples"}
