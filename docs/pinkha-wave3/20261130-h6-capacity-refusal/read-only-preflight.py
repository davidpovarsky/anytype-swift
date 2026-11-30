#!/usr/bin/env python3
"""Read-only admission before the Root-owned H6 control transport."""
import ctypes, json, os, signal, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
PREPARED = Path("/Users/m1/builds/pinkha-h6-original-generator-6481307-20261130-prepared1")
OUTPUT = Path("/Users/m1/builds/pinkha-h6-original-generator-6481307-20261130-1")
DATA = Path("/System/Volumes/Data")
BASE_FRESH = 5033164800
TRANSPORT_ALLOWANCE = 8 * 1024**2
REQUIRED = BASE_FRESH + TRANSPORT_ALLOWANCE
MEMORY = 1610612736
START = time.monotonic()
def require(value, reason):
    if not value:
        raise ValueError(reason)
def mac_memory():
 require(sys.platform=="darwin" and os.uname().machine=="arm64" and (os.geteuid(),os.getegid())==(501,20),"exact existing Mac identity")
 lib=ctypes.CDLL("/usr/lib/libSystem.B.dylib")
 lib.mach_host_self.restype=ctypes.c_uint32
 lib.host_page_size.argtypes=[ctypes.c_uint32,ctypes.POINTER(ctypes.c_uint32)]
 lib.host_page_size.restype=ctypes.c_int
 lib.host_statistics.argtypes=[ctypes.c_uint32,ctypes.c_int,ctypes.POINTER(ctypes.c_uint32),ctypes.POINTER(ctypes.c_uint32)]
 lib.host_statistics.restype=ctypes.c_int
 host=lib.mach_host_self(); page=ctypes.c_uint32(); data=(ctypes.c_uint32*15)(); count=ctypes.c_uint32(15)
 require(lib.host_page_size(host,ctypes.byref(page))==0 and page.value in (4096,16384),"original Mach page size")
 require(lib.host_statistics(host,2,data,ctypes.byref(count))==0 and count.value>=12,"original Mach VM counters")
 free=int(data[0])*page.value; inactive=int(data[2])*page.value
 return {"availableBytes":free+inactive,"freeBytes":free,"inactiveBytes":inactive,"pageBytes":page.value,"flavor":2,"counterCount":count.value,"method":"Mach HOST_VM_INFO free_count plus inactive_count; no purgeable double count"}

def free():
    value = os.statvfs(DATA)
    return value.f_bavail * value.f_frsize
def expire(*_):
    raise TimeoutError("H6 read-only transport admission exceeded10s")
signal.signal(signal.SIGALRM, expire)
signal.alarm(10)
record = {"schema":"root-h6-original-generator-transport-admission-v1", "status":"FAIL",
          "preparedRoot":str(PREPARED), "outputRoot":str(OUTPUT),
          "originalRequiredFreshBytes":BASE_FRESH, "transportAllowanceBytes":TRANSPORT_ALLOWANCE,
          "requiredFreshBytes":REQUIRED, "requiredMemoryBytes":MEMORY,
          "programWrites":0, "children":0, "networkRequests":0,
          "generatorInvocations":0, "locksAcquired":False}
try:
    require(os.getuid()==501 and os.getgid()==20 and sys.platform=="darwin" and os.uname().machine=="arm64", "Original Mac owner and architecture")
    require(PREPARED.parent==OUTPUT.parent and PREPARED.parent.resolve(strict=True)==PREPARED.parent, "Exact physical builds parent")
    require(not os.path.lexists(PREPARED) and not os.path.lexists(OUTPUT), "Both exact namespaces must remain fresh")
    record["freeBytes"]=free()
    record["memory"]=mac_memory()
    require(record["freeBytes"]>=REQUIRED and record["memory"]["availableBytes"]>=MEMORY, "Fresh original resource basis plus transport allowance refused")
    require(time.monotonic()-START<10, "Read-only admission deadline")
    record["status"]="PASS_READ_ONLY_TRANSPORT_ADMISSION"
except BaseException as error:
    record["failure"]={"type":type(error).__name__,"message":str(error)}
finally:
    record["elapsedSeconds"]=time.monotonic()-START
    record["finishedUnix"]=time.time()
    signal.alarm(0)
    print(json.dumps(record,sort_keys=True))
sys.exit(0 if record["status"]=="PASS_READ_ONLY_TRANSPORT_ADMISSION" else 1)
