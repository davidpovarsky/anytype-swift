import pathlib,json,hashlib,stat,os,datetime,signal,time,socket,ctypes,fcntl,base64,gzip
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04"
START=time.monotonic()
def interrupted(sig,frame):raise TimeoutError("Bounded cold preflight refusal read")
signal.signal(signal.SIGALRM,interrupted);signal.alarm(90)
ROOT=pathlib.Path("/Users/m1/builds/pinkha-next-255b921a")
N=ROOT/"heading-destination-native";P=N/"mac1-heading-destination-cold-r3-native-backend"
def regular(p,limit=32*1024**2):
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and s.st_size<=limit,str(p)
 b=p.read_bytes();a=p.lstat()
 assert (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns)==(a.st_dev,a.st_ino,a.st_mode,a.st_uid,a.st_gid,a.st_size,a.st_mtime_ns)
 assert len(b)==s.st_size
 return b,s
def bind(p):
 b,s=regular(p);return {"path":str(p),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"mode":stat.S_IMODE(s.st_mode),"uid":s.st_uid,"gid":s.st_gid,"device":s.st_dev,"inode":s.st_ino,"mtimeNs":s.st_mtime_ns}
assert os.getuid()==os.geteuid()==501
# Bind only the actual failed R3 dispatch, its pre-lease error and the exact retained old lease identity.
dispatchRaw,dispatchStat=regular(N/"controller-cold-r3-native-backend-dispatch.json",65536)
assert len(dispatchRaw)==582 and hashlib.sha256(dispatchRaw).hexdigest()=="f6dc9e164b85557fadd9284b94ba4953c91011b52bba0d48c77206a678645149"
dispatchValue=json.loads(dispatchRaw)
assert dispatchValue["pid"]==dispatchValue["pgid"]==6843
assert dispatchValue["runnerSHA256"]=="2ddd3d11742ff65acfc7746e40bc898cea0d406fc01dc5426bef79925574ce0f"
assert dispatchValue["specSHA256"]=="f860620d0eefd99d30d4ac5a8dbc74d0f198ec3dd490e6293bdbacef701261f0"
phaseStat=P.lstat();assert stat.S_ISDIR(phaseStat.st_mode) and not P.is_symlink() and phaseStat.st_uid==501
errorRaw,errorStat=regular(P/"controller-error.json")
errorValue=json.loads(errorRaw)
assert errorValue["source"]=="d4712b7042d0928f902e1b06a5cf114c685291bd"
assert errorValue["attempt"]=="mac1-heading-destination-cold-r3-native-backend"
assert errorValue["nativeDispatched"] is False and errorValue["sourceCount"]==301 and errorValue["dependencyCount"]==0
assert errorValue["controllerError"]["type"]=="AssertionError"
assert "line 734" in errorValue["controllerError"]["traceback"] and "assert not storageLeasePath.exists()" in errorValue["controllerError"]["traceback"]
assert len(errorValue["controllerError"]["traceback"].encode())<=8192
assert errorValue["storagePlan"]["profile"]=="PinkhaKit-macOS27.0-heading-destination10-cold-Mac1-R1"
assert errorValue["storagePlan"]["job_key"]=="f69cf7336cbd8537f0da6502"
assert not errorValue.get("ownedLaunches") and not errorValue.get("managedLeaseClosure")
retainedLeasePath=pathlib.Path("/Users/m1/.local/state/mac-storage/leases/f69cf7336cbd8537f0da6502.direct-swiftpm.json")
retainedLease=bind(retainedLeasePath)
assert retainedLease["uid"]==501
uncreated=[]
for name in ["private-cache","original-package","swift-test.log","app-grammar.json","managed-lease-closure.json","receipt.json"]:
 p=P/name;assert not os.path.lexists(p),str(p);uncreated.append(str(p))
actualFailure={"dispatch":bind(N/"controller-cold-r3-native-backend-dispatch.json"),
 "controllerError":bind(P/"controller-error.json"),"error":errorValue["controllerError"],
 "source":errorValue["source"],"attempt":errorValue["attempt"],"sourceCount":errorValue["sourceCount"],
 "dependencyCount":errorValue["dependencyCount"],"nativeDispatched":errorValue["nativeDispatched"],
 "actualStoragePlan":errorValue["storagePlan"],"retainedOldLeaseCurrentIdentity":retainedLease,
 "phase":{"path":str(P),"device":phaseStat.st_dev,"inode":phaseStat.st_ino,"mode":stat.S_IMODE(phaseStat.st_mode),"uid":phaseStat.st_uid,"gid":phaseStat.st_gid,"mtimeNs":phaseStat.st_mtime_ns},
 "uncreatedOwnedPaths":uncreated,"fullPhaseArchiveAcceptance":False,"testMethodCounts":None}
# Exact previously emitted controller identity only; no signal authority and no inference about the unknown old sealer.
lib=ctypes.CDLL("/usr/lib/libproc.dylib",use_errno=True);lib.proc_listpids.argtypes=[ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_int];lib.proc_listpids.restype=ctypes.c_int
buf=(ctypes.c_int*1000000)();observations=[]
for pid in [6843]:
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
assert len(observations)==1 and observations[0]["pid"]==observations[0]["pgid"]==6843
assert len(locks)==3 and all(x["free"] for x in locks)
document={"schema":"pinkha-heading-r3-controller6843-current-closure/1",
 "atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "boundPriorMetadataProof":{"bytes":563,"sha256":"66fb878969a205dfa6421873ccf07ae28d1c6bde5c219f74cc22a06d74007a79"},
 "boundPriorMetadataTransportSHA256":"70ca08a18b2e8f86a7976dd1f19c39d965ffe3e4588363ae82e6357f3d836bed",
 "priorControllerPID":6843,"priorControllerPGID":6843,"currentNumericObservations":observations,
 "actualFailedR3":actualFailure,
 "allCurrentNumericObservationsAbsent":True,"allThreeLocksFree":True,"locks":locks,
 "thisReaderPID":os.getpid(),"thisReaderPGID":os.getpgrp(),"thisReaderFreshAbsenceClaimed":False,
 "originalCustodyPID":None,"originalCustodyPIDReason":"Not emitted before the original prewrite assertion",
 "originalCustodyCurrentNumericClosureClaimed":False,
 "historicalPhysicalIdentityContinuity":"FAILED","metadataChangeCause":"UNATTRIBUTED",
 "nativeInvocations":0,"MacSourceOrMetadataWrites":False,"nonzeroSignalsSent":False,
 "fullPrivateCacheCustodyComplete":False,"resourceRelease":False,
 "qualificationBoundary":"Exact actual R3 controller6843 absence and three original locks plus bounded immutable dispatch/error/old-lease identity. No archive, sparse restore, unknown historical sealer or observer-self closure qualification; original historical failure retained."}
raw=(json.dumps(document,sort_keys=True,separators=(",",":"))+"\n").encode()
assert len(raw)<=64*1024
signal.alarm(0)
print(raw.decode(),end="")
