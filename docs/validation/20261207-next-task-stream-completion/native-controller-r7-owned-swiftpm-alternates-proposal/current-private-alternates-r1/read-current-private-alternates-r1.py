import os,sys,stat,socket,signal,time,resource,hashlib,json,datetime,fcntl,traceback,base64,configparser
from pathlib import Path
signal.alarm(20)
START=time.monotonic(); LIMIT=256*1024**2
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04" and os.getuid()==os.geteuid()==501
CFG={'work': '/Users/m1/builds/pinkha-next-task-stream-completion-r3-255b921a', 'dependencies': {'swift-async-algorithms': {'cache': 'swift-async-algorithms-c3a8d752', 'origin': 'https://github.com/apple/swift-async-algorithms', 'head': '4c3ea81f81f0a25d0470188459c6d4bf20cf2f97'}, 'swift-collections': {'cache': 'swift-collections-9a58d5cf', 'origin': 'https://github.com/apple/swift-collections.git', 'head': '1fafba0208bc3daf47ecd707fc41d2f40c4337e7'}}, 'expected': {'original-scratch/checkouts/swift-async-algorithms/.git/objects/info/alternates': {'gid': 20, 'mode': 292, 'mtime_ns': 1796637238572024746, 'sha256': '7f2fcd4efe5795f9d187f469d9d6b1942b92e4bc0f6c2f870ea0be685ba931f8', 'size': 131, 'type': 'file', 'uid': 501}, 'original-scratch/checkouts/swift-async-algorithms/.git/config': {'gid': 20, 'mode': 292, 'mtime_ns': 1796637238578375977, 'sha256': '62d7dd95f377941568055893d098428f426b61f33558f25b381a5d202c74037b', 'size': 442, 'type': 'file', 'uid': 501}, 'original-scratch/checkouts/swift-async-algorithms/.git/HEAD': {'gid': 20, 'mode': 292, 'mtime_ns': 1796637238629652827, 'sha256': 'c320b12f7579627ea1cb1b952086544373defd90c00dba6cd63e95842cb5774f', 'size': 41, 'type': 'file', 'uid': 501}, 'original-scratch/repositories/swift-async-algorithms-c3a8d752/config': {'gid': 20, 'mode': 420, 'mtime_ns': 1796637237174160137, 'sha256': '4e56a4413d1b7e992106ff4959626fcbc23edb0347edc846f626a707fb471c4a', 'size': 297, 'type': 'file', 'uid': 501}, 'original-repository-cache/repositories/swift-async-algorithms-c3a8d752/config': {'gid': 20, 'mode': 420, 'mtime_ns': 1796637237174160137, 'sha256': '4e56a4413d1b7e992106ff4959626fcbc23edb0347edc846f626a707fb471c4a', 'size': 297, 'type': 'file', 'uid': 501}, 'original-scratch/checkouts/swift-collections/.git/objects/info/alternates': {'gid': 20, 'mode': 292, 'mtime_ns': 1796637238578348519, 'sha256': '1c19f63453aeb3c6f0568fec132cf517c150e2d534ece298e9e6b3ecea66019c', 'size': 126, 'type': 'file', 'uid': 501}, 'original-scratch/checkouts/swift-collections/.git/config': {'gid': 20, 'mode': 292, 'mtime_ns': 1796637238584022919, 'sha256': 'a35223df046a4149fdde879315f36d42c9929a9e5ba92d37a5936db29b080efb', 'size': 437, 'type': 'file', 'uid': 501}, 'original-scratch/checkouts/swift-collections/.git/HEAD': {'gid': 20, 'mode': 292, 'mtime_ns': 1796637238783558208, 'sha256': '70acd0339aa52a386be1a4a61047686531977e5cbd743e11f22035ace23fcead', 'size': 41, 'type': 'file', 'uid': 501}, 'original-scratch/repositories/swift-collections-9a58d5cf/config': {'gid': 20, 'mode': 420, 'mtime_ns': 1796637237211715943, 'sha256': 'e69bc3b4bd5f5b1865c5997ba1d866c9b4e2c92e8ca32076756e446a23914da1', 'size': 296, 'type': 'file', 'uid': 501}, 'original-repository-cache/repositories/swift-collections-9a58d5cf/config': {'gid': 20, 'mode': 420, 'mtime_ns': 1796637237211715943, 'sha256': 'e69bc3b4bd5f5b1865c5997ba1d866c9b4e2c92e8ca32076756e446a23914da1', 'size': 296, 'type': 'file', 'uid': 501}, 'original-scratch/workspace-state.json': {'gid': 20, 'mode': 420, 'mtime_ns': 1796637238878000390, 'sha256': '8b15026f313af6007c99e1de550d65ab0cad908d0c76123f4ff9425f123fb58c', 'size': 1208, 'type': 'file', 'uid': 501}}}
WORK=Path(CFG["work"]); PHASE=Path("/Users/m1/builds/pinkha-next-task-stream-controls-255b921a/native-r3/evidence/baseline-r3-20261207-0810")
proof={"schema":"pinkha.task-stream-current-private-alternates-read/1","readerPID":os.getpid(),"readerPGID":os.getpgrp(),"started":datetime.datetime.now(datetime.timezone.utc).isoformat(),"nativeInvocations":0,"gitInvocations":0,"sourceMutation":False,"cacheMutation":False,"signalsSent":False}
locks=[]; originals={}; code=1
def stable(s):
 return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns,getattr(s,"st_birthtime",None),getattr(s,"st_flags",None))
def read(p,expected=None):
 p=Path(p);s=p.lstat()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and p.resolve()==p and s.st_uid==501 and s.st_size<=2*1024**2
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
 with os.fdopen(fd,"rb") as f:
  assert stable(os.fstat(f.fileno()))==stable(s)
  b=f.read(2*1024**2+1)
  assert stable(os.fstat(f.fileno()))==stable(s)
 assert len(b)==s.st_size and stable(p.lstat())==stable(s)
 row={"path":str(p),"canonical":str(p.resolve()),"type":"file","mode":stat.S_IMODE(s.st_mode),"uid":s.st_uid,"gid":s.st_gid,"size":len(b),"mtime_ns":s.st_mtime_ns,"sha256":hashlib.sha256(b).hexdigest(),"rawBase64":base64.b64encode(b).decode()}
 if expected:
  for k in ("type","mode","uid","gid","size","mtime_ns","sha256"):assert row[k]==expected[k],(str(p),k)
 originals[str(p)]=(stable(s),row["sha256"])
 return b,row
def directory(p):
 p=Path(p);s=p.lstat()
 assert stat.S_ISDIR(s.st_mode) and not p.is_symlink() and p.resolve()==p and s.st_uid==501
 return {"path":str(p),"canonical":str(p.resolve()),"mode":stat.S_IMODE(s.st_mode),"uid":s.st_uid,"gid":s.st_gid,"type":"directory"}
def parsed(b):
 c=configparser.RawConfigParser(strict=True);c.read_string(b.decode());return c
try:
 receipt_raw,_=read(PHASE/"receipt.json");assert hashlib.sha256(receipt_raw).hexdigest()=="b751e092e448996fe8a0e9c276a54f80c502c726c9d17e899c18c26b9b0bafa5"
 receipt=json.loads(receipt_raw);assert receipt["resolveExit"]==0 and receipt["tests_run"]==0 and receipt["nativeDispatched"] is False and receipt["custodyComplete"] is True
 m,_=read(PHASE/"complete-manifest.json");assert hashlib.sha256(m).hexdigest()=="4ca788cc39197b6a0b6bb75f84015b76a0800dc3f23529731ae8ea054f58194e"
 owner_raw,owner=read(WORK/".task-stream-owner.json");owner_obj=json.loads(owner_raw)
 assert owner_obj["agent_id"]=="agent-3f0aa566e5f5467cb3a39b8f30884658" and owner_obj["conversation_id"]=="conv-255b921ab603498188a57fe1ea49dfdb" and owner_obj["source"]==receipt["source"] and owner_obj["attempt"]==receipt["attempt"] and owner_obj["cacheReuseSafe"] is False
 leases=[]
 for path,digest in [
 ("/Users/m1/.local/state/mac-storage/leases/pinkha-next-task-stream-255b921a-baseline-r3-20261207-0810.json","7390a50fce285a583d27cbff75e7e2370ca9c87eccba1578f767ccc5239ccf9d"),
 ("/Users/m1/.local/state/mac-storage/leases/pinkha-next-task-stream-255b921a-baseline-r3-20261207-0810-supervisor.json","cc2aad0ad491367466daf0ac54905e106d4d6580d2a9f3682227a3ab9d347f60"),
 ("/Users/m1/.local/state/mac-storage/leases/pinkha-next-task-stream-255b921a-baseline-r1-20261207-0400-supervisor.json","67fe599b92b09e7259857705b9709aa8dd90983d1f1388c51b41c04c05489002")]:
  b,row=read(path);assert row["sha256"]==digest;leases.append({k:v for k,v in row.items() if k!="rawBase64"})
  if "baseline-r3-" in path:assert json.loads(b)["state"]=="finished"
 observations=[]
 for pid in (48282,48289,48290,48291,48292,48293,48294,48295,48296,48297,48298,50990,52709):
  row={"pid":pid,"pgid":pid}
  for key,fn in (("pidAbsent",os.kill),("groupAbsent",os.killpg)):
   try:fn(pid,0);row[key]=False
   except ProcessLookupError:row[key]=True
  assert row["pidAbsent"] and row["groupAbsent"];observations.append(row)
 for name in ("pinkha-task-stream-255b921a-workspace.lock","pinkha-task-stream-255b921a-private-cache.lock","pinkha-task-stream-255b921a-native.lock"):
  p=Path("/Users/m1/.local/state/mac-storage/locks")/name;fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW);locks.append(fd)
  s=os.fstat(fd);assert stat.S_ISREG(s.st_mode) and s.st_uid==501;fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
 roots={"original-scratch":WORK/"cache/scratch","original-repository-cache":WORK/"cache/repositories"}
 rows={}
 for name,expected in CFG["expected"].items():
  prefix,relative=name.split("/",1);b,row=read(roots[prefix]/relative,expected);rows[name]=row
 directories={}
 for p in [WORK,WORK/"cache",WORK/"cache/scratch",WORK/"cache/scratch/checkouts",WORK/"cache/scratch/repositories",WORK/"cache/repositories",WORK/"cache/repositories/repositories"]:
  directories[str(p)]=directory(p)
 provenance={}
 for name,item in CFG["dependencies"].items():
  root=WORK/"cache/scratch/checkouts"/name;repo=WORK/"cache/scratch/repositories"/item["cache"];target=repo/"objects"
  for p in [root,root/".git",root/".git/objects",root/".git/objects/info",repo,repo/"objects",repo/"objects/info",repo/"objects/pack",WORK/"cache/repositories/repositories"/item["cache"],WORK/"cache/repositories/repositories"/item["cache"]/"objects"]:
   directories[str(p)]=directory(p)
  a=base64.b64decode(rows["original-scratch/checkouts/"+name+"/.git/objects/info/alternates"]["rawBase64"]);assert a==(str(target)+"\n").encode()
  checkout=parsed(base64.b64decode(rows["original-scratch/checkouts/"+name+"/.git/config"]["rawBase64"]))
  bare=parsed(base64.b64decode(rows["original-scratch/repositories/"+item["cache"]+"/config"]["rawBase64"]))
  cache=parsed(base64.b64decode(rows["original-repository-cache/repositories/"+item["cache"]+"/config"]["rawBase64"]))
  assert checkout.getboolean("core","bare") is False and checkout.get('remote "origin"',"url")==str(repo)
  assert bare.getboolean("core","bare") and bare.get('remote "origin"',"url")==item["origin"]
  assert cache.getboolean("core","bare") and cache.get('remote "origin"',"url")==item["origin"]
  assert base64.b64decode(rows["original-scratch/checkouts/"+name+"/.git/HEAD"]["rawBase64"])==(item["head"]+"\n").encode()
  for q in (target/"info/alternates",WORK/"cache/repositories/repositories"/item["cache"]/"objects/info/alternates"):
   assert not os.path.lexists(q),"Nested alternate: "+str(q)
  provenance[name]={"checkout":str(root),"checkoutOrigin":checkout.get('remote "origin"',"url"),"alternateLiteral":a.decode(),"canonicalObjectsTarget":str(target.resolve()),"bareOrigin":bare.get('remote "origin"',"url"),"privateCacheOrigin":cache.get('remote "origin"',"url"),"head":item["head"],"nestedAlternatesAbsent":True}
 for p,(before,h) in originals.items():
  b,row=read(p);assert stable(Path(p).lstat())==before and row["sha256"]==h
 assert time.monotonic()-START<20 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<=LIMIT
 proof.update(status="PASS_CURRENT_OWNED_SWIFTPM_ALTERNATES",files=rows,directories=directories,owner=owner,leases=leases,provenance=provenance,processes=observations,locksFree=3,allOriginalInputsStable=True)
 code=0
except BaseException as error:proof.update(status="CURRENT_PROVENANCE_READ_FAILED",error=repr(error),traceback=traceback.format_exc())
finally:
 for fd in reversed(locks):os.close(fd)
 signal.alarm(0);proof.update(finished=datetime.datetime.now(datetime.timezone.utc).isoformat(),kernelSelfMaxRSSBytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,exit=code)
 print(json.dumps(proof,sort_keys=True),flush=True)
sys.exit(code)
