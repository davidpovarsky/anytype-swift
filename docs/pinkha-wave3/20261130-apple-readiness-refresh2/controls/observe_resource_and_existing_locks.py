import os, sys, ctypes, fcntl, stat, time, json, signal

def require(ok, message):
    if not ok: raise RuntimeError(message)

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


def metadata(st):
    keys=('st_dev','st_ino','st_mode','st_nlink','st_uid','st_gid','st_size','st_mtime_ns','st_ctime_ns')
    return {k: str(getattr(st,k)) if k.endswith('_ns') else getattr(st,k) for k in keys}

signal.alarm(20)
started=time.time()
locks=('/Users/m1/caches/hanlin-two-wave-native-app.lock','/Users/m1/caches/.scaleway-cache-maintenance.lock')
result={'schema':'pinkha-scaleway-resource-and-existing-lock-observation-v1','startedAt':started,'identity':{'uid':os.geteuid(),'gid':os.getegid(),'machine':os.uname().machine,'host':os.uname().nodename},'children':0,'targetFileWrites':0,'traversal':False,'locks':[],'noWholeHostIdleClaim':True}
held=[]
try:
    require(sys.platform=='darwin' and (os.geteuid(),os.getegid())==(501,20), 'Original Mac identity')
    v=os.statvfs('/System/Volumes/Data')
    result['dataFreeBytesBefore']=v.f_bavail*v.f_frsize
    result['dataDevice']=os.stat('/System/Volumes/Data').st_dev
    result['memoryBefore']=mac_memory()
    for path in locks:
        st=os.lstat(path); old=metadata(st)
        require(stat.S_ISREG(st.st_mode) and st.st_uid==501 and st.st_gid==20 and st.st_size==0, 'Exact existing lock metadata')
        fd=os.open(path,os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            require(metadata(os.fstat(fd))==old, 'Opened exact lock')
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            os.close(fd);result['locks'].append({'path':path,'before':old,'status':'HELD_BY_ANOTHER_OWNER'});break
        except BaseException:
            os.close(fd);raise
        row={'path':path,'before':old,'status':'ACQUIRED_EXISTING_EX_NB_FOR_OBSERVATION','released':False}
        result['locks'].append(row);held.append((path,fd,old,row))
    result['bothExistingLocksAvailableAtObservation']=len(held)==2
    result['status']='PASS_READ_ONLY_RESOURCE_OBSERVATION'
except BaseException as exc:
    result['status']='FAIL_RESOURCE_OBSERVATION';result['failure']={'type':type(exc).__name__,'message':str(exc)}
finally:
    for path,fd,old,row in reversed(held):
        try:
            row['after']=metadata(os.lstat(path));row['descriptorAfter']=metadata(os.fstat(fd))
            require(row['after']==old and row['descriptorAfter']==old, 'Lock metadata changed')
        except BaseException as exc:
            result['status']='FAIL_LOCK_CUSTODY';row['failure']={'type':type(exc).__name__,'message':str(exc)}
        finally:
            fcntl.flock(fd,fcntl.LOCK_UN);os.close(fd);row['released']=True
    v=os.statvfs('/System/Volumes/Data');result['dataFreeBytesAfter']=v.f_bavail*v.f_frsize
    result['memoryAfter']=mac_memory();result['finishedAt']=time.time();result['elapsedSeconds']=result['finishedAt']-started
    print(json.dumps(result,sort_keys=True),flush=True)
    signal.alarm(0)
raise SystemExit(0 if result['status']=='PASS_READ_ONLY_RESOURCE_OBSERVATION' else 1)
