import pathlib,json,hashlib,stat,os,datetime,signal,time,socket,ctypes,fcntl,base64,gzip
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04"
START=time.monotonic()
def interrupted(sig,frame):raise TimeoutError("Bounded cold preflight refusal read")
signal.signal(signal.SIGALRM,interrupted);signal.alarm(90)
ROOT=pathlib.Path("/Users/m1/builds/pinkha-next-255b921a")
N=ROOT/"heading-destination-native";P=N/"mac1-heading-destination-cold-r4-unique-profile"
def regular(p,limit=32*1024**2):
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and s.st_size<=limit,str(p)
 b=p.read_bytes();a=p.lstat()
 assert (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns)==(a.st_dev,a.st_ino,a.st_mode,a.st_uid,a.st_gid,a.st_size,a.st_mtime_ns)
 assert len(b)==s.st_size
 return b,s
def bind(p):
 b,s=regular(p);return {"path":str(p),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"mode":stat.S_IMODE(s.st_mode),"uid":s.st_uid,"gid":s.st_gid,"device":s.st_dev,"inode":s.st_ino,"mtimeNs":s.st_mtime_ns}
assert os.getuid()==os.geteuid()==501
# Exact previously emitted R4 controller identity only; no signal authority and no inference about the unknown old sealer.
lib=ctypes.CDLL("/usr/lib/libproc.dylib",use_errno=True);lib.proc_listpids.argtypes=[ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_int];lib.proc_listpids.restype=ctypes.c_int
buf=(ctypes.c_int*1000000)();observations=[]
for pid in [1240]:
 assert time.monotonic()-START<85
 observation={"pid":pid,"pgid":pid,"notSignalAuthority":True}
 for label,fn in (("pidState",os.kill),("groupState",os.killpg)):
  try:fn(pid,0);observation[label]="PRESENT"
  except ProcessLookupError:observation[label]="ESRCH"
  except PermissionError:observation[label]="EPERM"
 n=lib.proc_listpids(2,pid,buf,ctypes.sizeof(buf));assert 0<=n<ctypes.sizeof(buf) and n%4==0
 observation["groupMembers"]=[x for x in list(buf)[:n//4] if x>0]
 assert observation["pidState"]==observation["groupState"]=="ESRCH" and not observation["groupMembers"]
 observations.append(observation)
wk="e23e412db3acf3f819a12ca1.workspace.lock"
priorKey="013801835c76e3ef8fff6b25.workspace.lock"
locks=[]
for p in [ROOT/".research-native.lock",pathlib.Path("/Users/m1/.local/state/mac-storage/locks")/wk,pathlib.Path("/Users/m1/.local/state/mac-storage/locks")/priorKey]:
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and not p.is_symlink()
 with p.open("rb") as f:fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB);fcntl.flock(f.fileno(),fcntl.LOCK_UN)
 locks.append({"path":str(p),"free":True})
assert len(observations)==1 and observations[0]["pid"]==observations[0]["pgid"]==1240
assert len(locks)==3 and all(x["free"] for x in locks)
document={"schema":"pinkha-heading-r4-controller1240-current-closure/1",
 "atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "boundPriorMetadataProof":{"bytes":3757,"sha256":"e164c6e9bbaf6b06ab16bb78d5e4c4161c5e934db6c00a59718187f758682baa"},
 "boundPriorMetadataTransportSHA256":"599986db8d086ac0bd05f1126a1eebf87ae490f149b1590292e387c4e7e4d7ec",
 "priorControllerPID":1240,"priorControllerPGID":1240,"currentNumericObservations":observations,
 "allCurrentNumericObservationsAbsent":True,"allThreeLocksFree":True,"locks":locks,
 "thisReaderPID":os.getpid(),"thisReaderPGID":os.getpgrp(),"thisReaderFreshAbsenceClaimed":False,
 "originalCustodyPID":None,"originalCustodyPIDReason":"Not emitted before the original prewrite assertion",
 "originalCustodyCurrentNumericClosureClaimed":False,
 "historicalPhysicalIdentityContinuity":"FAILED","metadataChangeCause":"UNATTRIBUTED",
 "nativeInvocations":0,"MacSourceOrMetadataWrites":False,"nonzeroSignalsSent":False,
 "fullPrivateCacheCustodyComplete":False,"resourceRelease":False,
 "qualificationBoundary":"Only current absence of exact admission-refused R4 controller1240 PID/PGID/libproc group and three recorded free locks; no payload, archive, sparse restore, unknown sealer or current observer numeric-closure acceptance."}
raw=(json.dumps(document,sort_keys=True,separators=(",",":"))+"\n").encode()
assert len(raw)<=64*1024
signal.alarm(0)
print(raw.decode(),end="")
