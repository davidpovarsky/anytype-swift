import sys
sys.dont_write_bytecode = True
import json, os, signal, time
started = time.monotonic()
def timed_out(signum, frame):
    raise TimeoutError("finite capacity metadata observation")
signal.signal(signal.SIGALRM, timed_out)
signal.alarm(5)
def available(path):
    value = os.statvfs(path)
    return value.f_bavail * value.f_frsize
fd = os.open("/proc/meminfo", os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
try:
    data = os.read(fd, 65537)
    if len(data) > 65536:
        raise ValueError("bounded memory metadata")
finally:
    os.close(fd)
rows = [line.split() for line in data.splitlines() if line.startswith(b"MemAvailable:")]
if len(rows) != 1 or len(rows[0]) != 3 or rows[0][2] != b"kB":
    raise ValueError("exact MemAvailable row")
out = {"schema":"pinkha-root-runtime-capacity-observation-v1",
       "timeNS":str(time.time_ns()),"ROOTAvailableBytes":available("/"),
       "DEVAvailableBytes":available("/mnt/development"),
       "MemAvailableBytes":int(rows[0][1])*1024,
       "seconds":time.monotonic()-started,"targetWrites":0,"childrenRequested":0,
       "memoryMetadataDescriptorClosed":True}
if out["seconds"] >= 5:
    raise TimeoutError("finite capacity observation exceeded deadline")
print(json.dumps(out, sort_keys=True), flush=True)
