import os,sys,json,pathlib,hashlib,stat,base64,zlib,signal,time,resource,datetime,traceback,ast,gc
B=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
D=B/"heading-destination-preclaim/cold-native-preflight-refusal-r1/independent-read-r2-envelope"
OLD=D.parent/"independent-read-r1"
COPIES=D/"actual-phase-originals"
OUT=B/"pdf-heading-cold-refusal-actual-review-r1.json"
SRC=B/"pdf-heading-cold-refusal-actual-review-checker-r1.py"
FAIL=B/"pdf-heading-cold-refusal-actual-review-diagnostic-r1.json"
START=time.monotonic();CHUNK=65536;LIMIT=256*1024**2
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def stop(s,f):raise TimeoutError("Finite GCP-only actual-byte review")
signal.signal(signal.SIGALRM,stop);signal.alarm(40)
resource.setrlimit(resource.RLIMIT_AS,(LIMIT,LIMIT))
def guard():
 assert time.monotonic()-START<38
 assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024<=LIMIT
def unique(pairs):
 d={}
 for k,v in pairs:
  assert k not in d,("duplicate JSON key",k)
  d[k]=v
 return d
def loads(b):return json.loads(b,object_pairs_hook=unique)
def ident(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns)
def create(p,b):
 assert not os.path.lexists(p),str(p)
 fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o644)
 with os.fdopen(fd,"wb") as f:f.write(b);f.flush();os.fsync(f.fileno())
def file_read(p,cap=16*1024**2):
 guard();s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and s.st_size<=cap
 with p.open("rb") as f:b=f.read(cap+1)
 assert ident(s)==ident(p.lstat()) and len(b)==s.st_size
 return b,s
def binding(p,b=None,s=None):
 if b is None:b,s=file_read(p)
 return {"path":str(p),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"gitBlob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest(),"mode":stat.S_IMODE(s.st_mode)}
EXPECTED={
"cold-preflight-refusal-read-r2-stdout.bin":(8020419,"4b4604fa8327c7dfb8f49998dda7bb2311ef69e734ddef0d31eca4df22ad0683"),
"complete-phase-read-r2.json.gz":(6014951,"69fcdc4c831416170568806db151307976730000cdb377272a086b72e844f376"),
"actual-preflight-refusal-independent-read-r2.json":(34231,"16c9e15b5a4b49ed4ccff99f427ba98d5a8052ec72a0f6e77a1e5a7c2ab16d67"),
"cold-preflight-refusal-read-r2-transport.json":(3178,"eab20727bde1c71a5674cc10abcab14694617266fcf56467cde89858323be007"),
"complete-phase-and-closure-readback-r2.json":(64743,"a6f803a71964c7d182a4ff95a0853f0712434fee694bd5a59838cf22601c784b"),
"actual-read-job-r2.json":(6063,"78ed26626ed4e06766e203b813c906b4c17aef7c6ed736af4670d435d58cb29a"),
"controller-cold-r1-dispatch.json":(569,"2454bb7727b16420f51068c33d06ee8a489f0e6a0474c169cbaaa7a54770c4dc"),
"corrected-refusal-read-invocation-intent-r1.json":(497,"7654defe29ae08602e9e4f8cd7e8927f6846b46af296ca2dd37b7d792299f1ff"),
"cold-preflight-refusal-read-r2-stderr.bin":(0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"),
"read-cold-preflight-refusal-r2.py":(8245,"5ee3fc720b00b933a1a3e76d90c7d81d482fe1d8e482fe1a3610382a11c306775fd98753d"),
"launch-cold-preflight-refusal-r2.py":(10772,"e6ec9bb0d435ebf78dd17b79ffb0253fde4276718fe2b14a4c97a9b5ca005c0d"),
"root-one-corrected-refusal-read-grant-r1.json":(2915,"a9db245815afbed75f363f95c06889179ef65f1ef60ee607629a4c99c4d7fe50")
}
# Literal exact source digest; no runtime source is modified.
EXPECTED["read-cold-preflight-refusal-r2.py"]=(8245,"5ee3fc720b00b933a1a3e76d90c7d81d482fe1a3610382a11c306775fd98753d")
OLD_EXPECTED={
"read-cold-preflight-refusal-r1.py":(8244,"192fefeb4458ff7535405c7966c0798a50811ee779bcb9e654b25dd4216dcce9"),
"launch-cold-preflight-refusal-r1.py":(8192,"fd4fa265d1ee256499274f1a7f693bc7d03307161f5397450afeacf51e923f43"),
"cold-preflight-refusal-read-r1-transport.json":(2645,"dc2258e293fc2a01c205a3e8b1d3a14c277591d7ee3fc7010b7889ec2213ec13"),
"cold-preflight-refusal-read-r1-stdout.bin":(0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"),
"cold-preflight-refusal-read-r1-stderr.bin":(89,"bb1baff8d04e3f237081b05e7d66f8345e56784211fed513f2c5371f28565f34"),
"refusal-read-invocation-intent-r1.json":(336,"a9ad63e33601148f408a6b88eb6564a1aa0d5004a3a2c985c7985f51b399b1b8"),
"actual-envelope-failure-r1.json":(17431,"7edab6d3346d7a54b058e80715bb6771ec5e223ace2c003695b0bf47c53a632e"),
"actual-refusal-read-submission-r1.json":(2243,"85ddd965a2a56d88d1a717b2e55044192058a08ea3bfe1546526e451ce41f399"),
"full-bound-public-readback-r1.json":(4565,"d36e1990d270af3b49c052f364e110d514279b4cf5826b6944f090c44107759e")
}
INPUTS={};PARSED={}
def pinned(root,name,pair):
 b,s=file_read(root/name);r=binding(root/name,b,s)
 assert (r["bytes"],r["sha256"])==pair,(name,r,pair)
 INPUTS[str(root/name)]=r
 if name.endswith(".json"):PARSED[str(root/name)]=loads(b)
 return b
class RawStream:
 def __init__(self,p):
  self.p=p;self.compressedCount=0;self.rawCount=0;self.compressedHash=hashlib.sha256();self.rawHash=hashlib.sha256();self.complete=False;self.crcValidated=False
 def chunks(self):
  before=self.p.lstat();dec=zlib.decompressobj(31)
  with self.p.open("rb") as f:
   while True:
    data=f.read(CHUNK)
    if not data:break
    guard();self.compressedCount+=len(data);self.compressedHash.update(data)
    assert not dec.eof,"trailing gzip data"
    while data:
     out=dec.decompress(data,CHUNK);data=dec.unconsumed_tail
     assert not dec.unused_data,"trailing gzip member/data"
     if out:
      self.rawCount+=len(out);assert self.rawCount<=32245228
      self.rawHash.update(out);yield out
     guard()
   tail=dec.flush(CHUNK)
   if tail:
    assert len(tail)<=CHUNK
    self.rawCount+=len(tail);self.rawHash.update(tail);yield tail
  assert dec.eof and not dec.unused_data and not dec.unconsumed_tail
  assert ident(before)==ident(self.p.lstat())
  assert self.compressedCount==6014951 and self.compressedHash.hexdigest()==EXPECTED[self.p.name][1]
  assert self.rawCount==32245228 and self.rawHash.hexdigest()=="99797c31c0e6125aa39d6c21395b6be6ce9b813c210f69b1c6a67f3b1c48a2ca"
  self.complete=True;self.crcValidated=True
class JSONStream:
 def __init__(self,it):
  self.it=iter(it);self.buf="";self.pos=0;self.eof=False;self.maxBuffered=0;self.decoder=json.JSONDecoder(object_pairs_hook=unique)
 def more(self):
  if self.eof:return False
  self.buf=self.buf[self.pos:];self.pos=0
  try:self.buf+=next(self.it).decode("ascii")
  except StopIteration:self.eof=True;return False
  self.maxBuffered=max(self.maxBuffered,len(self.buf));assert len(self.buf)<=4*1024**2
  return True
 def ws(self):
  while True:
   while self.pos<len(self.buf) and self.buf[self.pos] in " \r\n\t":self.pos+=1
   if self.pos<len(self.buf) or not self.more():return
 def char(self):
  self.ws();assert self.pos<len(self.buf),"unexpected JSON EOF";return self.buf[self.pos]
 def take(self,c):
  assert self.char()==c,(c,self.buf[self.pos:self.pos+80]);self.pos+=1
 def value(self):
  self.ws()
  while True:
   try:
    v,end=self.decoder.raw_decode(self.buf,self.pos);self.pos=end;return v
   except json.JSONDecodeError:
    assert self.more(),"invalid/incomplete JSON"
 def end(self):
  self.ws();assert self.eof and self.pos==len(self.buf),"trailing JSON data"
NODES=[];COPY_ROWS=[];SEEN=set()
def node_checked(row):
 assert isinstance(row,dict)
 rel=row["relative"];assert rel not in SEEN;SEEN.add(rel)
 parts=pathlib.PurePosixPath(rel);assert not parts.is_absolute() and ".." not in parts.parts
 required={"relative","mode","uid","gid","device","inode","mtimeNs","type"}
 assert required<=set(row)
 for k in ("mode","uid","gid","device","inode","mtimeNs"):assert type(row[k]) is int
 assert row["uid"]==501 and row["gid"]==20 and row["device"]==16777232
 p=COPIES/parts;s=p.lstat();assert not p.is_symlink()
 if row["type"]=="directory":
  assert rel=="." and set(row)==required|{"children"} and stat.S_ISDIR(s.st_mode)
  assert row["mode"]==493 and stat.S_IMODE(s.st_mode)==493
  assert sorted(x.name for x in p.iterdir())==row["children"]
 else:
  assert row["type"]=="file" and set(row)==required|{"bytes","sha256","contentBase64"}
  assert len(parts.parts)==1 and stat.S_ISREG(s.st_mode)
  assert row["mode"]==420 and stat.S_IMODE(s.st_mode)==420 and s.st_size==row["bytes"]
  data=base64.b64decode(row["contentBase64"],validate=True)
  assert len(data)==row["bytes"] and hashlib.sha256(data).hexdigest()==row["sha256"]
  sha=hashlib.sha256();blob=hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0");offset=0
  with p.open("rb") as f:
   while True:
    b=f.read(CHUNK)
    if not b:break
    guard();assert b==data[offset:offset+len(b)];sha.update(b);blob.update(b);offset+=len(b)
  assert offset==len(data) and sha.hexdigest()==row["sha256"] and ident(s)==ident(p.lstat())
  COPY_ROWS.append({"relative":rel,"path":str(p),"bytes":offset,"sha256":sha.hexdigest(),"gitBlob":blob.hexdigest(),"mode":stat.S_IMODE(s.st_mode),"originalRecordedDevice":row["device"],"originalRecordedGID":row["gid"],"originalRecordedInode":row["inode"],"originalRecordedMtimeNs":row["mtimeNs"],"originalRecordedUID":row["uid"],"fullDecodedOriginalAndCopyEqual":True})
 NODES.append({k:v for k,v in row.items() if k!="contentBase64"})
def read_document(parser):
 d={};parser.take("{")
 while parser.char()!="}":
  k=parser.value();assert isinstance(k,str) and k not in d;parser.take(":")
  if k=="phaseNodes":
   parser.take("[")
   while parser.char()!="]":
    node_checked(parser.value())
    if parser.char()=="]":break
    parser.take(",")
   parser.take("]");d[k]=NODES
  else:d[k]=parser.value()
  if parser.char()=="}":break
  parser.take(",")
 parser.take("}");parser.end();return d
def fresh_absence(pairs):
 rows=[]
 for label,pid,pgid in pairs:
  r={"label":label,"pid":pid,"pgid":pgid,"notSignalAuthority":True}
  for key,fn,arg in (("pidState",os.kill,pid),("groupState",os.killpg,pgid)):
   try:fn(arg,0);r[key]="PRESENT"
   except ProcessLookupError:r[key]="ESRCH"
   except PermissionError:r[key]="EPERM"
  rows.append(r)
 groups={pgid:[] for _,_,pgid in pairs}
 for ent in pathlib.Path("/proc").iterdir():
  if not ent.name.isdecimal():continue
  try:
   text=(ent/"stat").read_text();fields=text.rsplit(")",1)[1].split();g=int(fields[2])
   if g in groups:groups[g].append(int(ent.name))
  except (FileNotFoundError,ProcessLookupError):pass
 for r in rows:
  r["groupMembers"]=sorted(groups[r["pgid"]]);assert r["pidState"]==r["groupState"]=="ESRCH" and not r["groupMembers"]
 return rows
def main():
 assert not OUT.exists() and not FAIL.exists()
 own=pathlib.Path(__file__).read_bytes();create(SRC,own)
 for name,pair in EXPECTED.items():pinned(D,name,pair)
 proof=PARSED[str(D/"actual-preflight-refusal-independent-read-r2.json")]
 readback=PARSED[str(D/"complete-phase-and-closure-readback-r2.json")]
 transport=PARSED[str(D/"cold-preflight-refusal-read-r2-transport.json")]
 job=PARSED[str(D/"actual-read-job-r2.json")]
 intent=PARSED[str(D/"corrected-refusal-read-invocation-intent-r1.json")]
 dispatch=PARSED[str(D/"controller-cold-r1-dispatch.json")]
 rawstdout,_=file_read(D/"cold-preflight-refusal-read-r2-stdout.bin");outer=loads(rawstdout);del rawstdout
 assert set(outer)=={"schema","rawBytes","rawSHA256","gzipBytes","gzipSHA256","gzipBase64","phaseNodes","phaseFiles","phaseLogicalBytes","controllerPID","allCurrentControllerGroupAbsent","allThreeLocksFree","nativeDispatched"}
 assert outer["schema"]=="pinkha-heading-cold-preflight-full-phase-read-transport/1"
 gz=base64.b64decode(outer.pop("gzipBase64"),validate=True)
 assert (len(gz),hashlib.sha256(gz).hexdigest())==EXPECTED["complete-phase-read-r2.json.gz"]
 with (D/"complete-phase-read-r2.json.gz").open("rb") as f:
  for offset in range(0,len(gz),CHUNK):assert f.read(CHUNK)==gz[offset:offset+CHUNK]
  assert f.read(1)==b""
 del gz;gc.collect()
 stream=RawStream(D/"complete-phase-read-r2.json.gz");parser=JSONStream(stream.chunks());document=read_document(parser)
 assert stream.complete and stream.crcValidated and len(NODES)==79 and len(COPY_ROWS)==78
 assert sum(r["bytes"] for r in COPY_ROWS)==24163031
 assert NODES[0]["children"]==sorted(x["relative"] for x in COPY_ROWS)
 assert {str(p.relative_to(COPIES)) for p in COPIES.rglob("*")}=={r["relative"] for r in COPY_ROWS}
 assert document["phaseNodeCount"]==79 and document["phaseFileCount"]==78 and document["phaseLogicalBytes"]==24163031
 for key,expected in (("rawBytes",32245228),("rawSHA256",stream.rawHash.hexdigest()),("gzipBytes",6014951),("gzipSHA256",stream.compressedHash.hexdigest()),("phaseNodes",79),("phaseFiles",78),("phaseLogicalBytes",24163031),("controllerPID",14387),("allCurrentControllerGroupAbsent",True),("allThreeLocksFree",True),("nativeDispatched",False)):assert outer[key]==expected,key
 dispatchraw=base64.b64decode(document.pop("dispatchRawBase64"),validate=True)
 physicaldispatch,_=file_read(D/"controller-cold-r1-dispatch.json")
 assert dispatchraw==physicaldispatch and loads(dispatchraw)==dispatch==document["dispatch"]
 assert document["dispatchBinding"]["bytes"]==569 and document["dispatchBinding"]["sha256"]==EXPECTED["controller-cold-r1-dispatch.json"][1]
 reconstructed=dict(document)
 reconstructed["compressedCompleteOriginals"]={"path":str(D/"complete-phase-read-r2.json.gz"),"bytes":6014951,"sha256":stream.compressedHash.hexdigest()}
 reconstructed["notFullArchiveCustody"]=True
 reconstructed["qualificationBoundary"]="Complete actual phase regular bytes and recorded POSIX metadata, controller group/three locks and301 original source hashes; no full xattr/archive or native acceptance claim."
 assert reconstructed==proof,"entire raw-to-proof metadata mismatch"
 assert COPY_ROWS==readback["copies"],"entire copy/recorded metadata mismatch"
 assert proof["phaseAndOriginalsReadOnly"] is True and proof["foreignOwnersAndReservationsUnchanged"] is True
 assert proof["nativeDispatched"] is False and proof["grammarDispatched"] is False and proof["actualTestCounts"] is None
 assert proof["source"]=="d4712b7042d0928f902e1b06a5cf114c685291bd" and proof["sourceInputsRehashed"]==301
 assert proof["allCurrentControllerGroupAbsent"] is True and proof["currentControllerNumericObservation"]=={"pid":14387,"pgid":14387,"notSignalAuthority":True,"pidState":"ESRCH","groupState":"ESRCH","groupMembers":[]}
 expectedlocks=["/Users/m1/builds/pinkha-next-255b921a/.research-native.lock","/Users/m1/.local/state/mac-storage/locks/e23e412db3acf3f819a12ca1.workspace.lock","/Users/m1/.local/state/mac-storage/locks/013801835c76e3ef8fff6b25.workspace.lock"]
 assert proof["locks"]==[{"path":p,"free":True} for p in expectedlocks]
 assert proof["managedLeaseAbsent"] is True and proof["managedLeasePath"]=="/Users/m1/.local/state/mac-storage/leases/f69cf7336cbd8537f0da6502.direct-swiftpm.json"
 absent=["private-cache","original-package",".heading-cold-owner.json","receipt-started.json","receipt.json","swift-test.log"]
 assert proof["absentPhaseMembers"]==absent and not set(absent)&SEEN
 error=loads(file_read(COPIES/"controller-error.json")[0]);source=loads(file_read(COPIES/"source-before.json")[0]);freeze=loads(file_read(COPIES/"prior-source-freeze.json")[0]);contracts=loads(file_read(COPIES/"source-contracts-before.json")[0])
 assert len(source)==len(freeze["sourceManifest"])==301 and source==freeze["sourceManifest"]
 assert freeze["source"]==proof["source"] and freeze["sourceCount"]==301
 assert all(set(v)=={"size","sha256"} for v in source.values())
 assert set(contracts)==set(freeze["originalContracts"]) and len(contracts)==13
 contractbindings=[]
 for path in sorted(contracts):
  a=freeze["originalContracts"][path];b=contracts[path]
  assert set(a)=={"bytes","gitBlob","path","ref","sha256"} and set(b)=={"bytes","mode","path","sha256"},path
  assert a["path"]==b["path"] and a["bytes"]==b["bytes"] and a["sha256"]==b["sha256"],path
  assert b["mode"]==420 and len(a["gitBlob"])==40 and len(a["ref"])==40
  contractbindings.append({"relative":path,"frozenOriginalContract":a,"actualBefore":b,"requiredEqualFields":["path","bytes","sha256"],"recordedMode":420,"annotationFieldsPreserved":True})
 assert error["source"]==proof["source"] and error["sourceCount"]==301
 assert error["attempt"]=="mac1-heading-destination-cold-r1" and error["nativeDispatched"] is False and error["dependencyCount"]==0 and "admissionPassed" not in error
 assert error["controllerError"]["type"]=="AssertionError"
 assert "line 922" in error["controllerError"]["traceback"] and "line 909" in error["controllerError"]["traceback"]
 foreign=ast.literal_eval(error["controllerError"]["message"])["unquantifiedManagedBuildReservation"]
 assert foreign["schema"]=="vreader-native-resource-ownership/1" and foreign["state"]=="root_owned_active"
 assert foreign["owner"]=="conv-2c29b841b0974da0a8d3f05412071897" and foreign["run"]=="chat-a259687fe17d448caf119b65de6928c5"
 assert error["controllerError"]==readback["actualControllerError"]
 progress=[loads(x) for x in file_read(COPIES/"progress.jsonl")[0].splitlines() if x]
 assert len(progress)==24
 for i in range(0,24,2):
  a,b=progress[i:i+2];assert a["stage"]=="query-start" and b["stage"]=="query-end"
  assert a["data"]["command"]==b["data"]["command"] and b["data"]["code"]==0
  assert "test" not in a["data"]["command"] and "resolve" not in a["data"]["command"]
 assert error["command"][0:3]==["/usr/bin/xcrun","swift","test"]
 assert transport["state"]=="closed" and transport["exitCode"]==0 and transport["nativeDispatched"] is False and transport["registeredBeforeUnmask"] is True
 assert transport["pid"]==transport["pgid"]==2247413
 assert transport["transportClosure"]=={"pid":2247413,"pgid":2247413,"reaped":True,"exitCode":0,"pidState":"ESRCH","groupState":"ESRCH","verified":True}
 assert transport["fileBackedStdin"] is True and transport["outerWaitSeconds"]==120 and transport["remoteReadDeadlineSeconds"]==90
 assert transport["remoteSourceSHA256"]==EXPECTED["read-cold-preflight-refusal-r2.py"][1]
 assert transport["command"]==["sudo","-n","-u","ubuntu","-H","ssh","-o","BatchMode=yes","-o","StrictHostKeyChecking=yes","-o","ConnectTimeout=5","scaleway-mac","python3 -"]
 for k in ("stdout","stderr"):
  r=INPUTS[str(D/("cold-preflight-refusal-read-r2-"+k+".bin"))]
  assert transport[k]=={x:r[x] for x in ("path","bytes","sha256")}
 assert intent["pid"]==2247401 and intent["pgid"]==2247400 and intent["count"]==1
 assert intent["grantSHA256"]==EXPECTED["root-one-corrected-refusal-read-grant-r1.json"][1]
 assert intent["nativeReplay"] is False and intent["resourceRelease"] is False
 actualjob=job["terminal"]["structuredContent"]["job"]
 assert actualjob["id"]=="job_f9cec8581882" and actualjob["status"]=="succeeded" and actualjob["exit_code"]==0 and actualjob["output_truncated"] is False
 jobresult=loads(actualjob["output"])
 assert jobresult["receiptPath"]==str(D/"cold-preflight-refusal-read-r2-transport.json") and jobresult["receiptSHA256"]==EXPECTED["cold-preflight-refusal-read-r2-transport.json"][1] and jobresult["receiptBytes"]==3178
 assert jobresult["remoteSummary"]==transport["remoteSummary"] and jobresult["transportClosure"]==transport["transportClosure"] and jobresult["error"] is None
 assert readback["actualJob"]==actualjob["id"] and readback["nativeJobConsumed"]=="job_56dc3637f12a"
 assert readback["originalController"]==proof["currentControllerNumericObservation"] and readback["originalLocks"]==proof["locks"]
 assert readback["originalSourceInputsRehashed"]==301 and readback["actualTests"] is None and readback["originalNativeDispatched"] is False
 assert readback["phaseNodeCount"]==79 and readback["phaseFileCount"]==78 and readback["phaseLogicalBytes"]==24163031
 for name,key in [("cold-preflight-refusal-read-r2-stdout.bin","stdout"),("cold-preflight-refusal-read-r2-stderr.bin","stderr"),("complete-phase-read-r2.json.gz","completePhaseGzip"),("actual-preflight-refusal-independent-read-r2.json","fullProof"),("cold-preflight-refusal-read-r2-transport.json","transport"),("controller-cold-r1-dispatch.json","dispatch"),("actual-read-job-r2.json","actualJobRecord"),("corrected-refusal-read-invocation-intent-r1.json","invocationIntent")]:
  r=INPUTS[str(D/name)]
  for key2,v in readback[key].items():assert r[key2]==v,(key,key2)
 assert readback["decompressedRaw"]=={"bytes":32245228,"sha256":stream.rawHash.hexdigest()}
 assert readback["all78OriginalCopiesAndRecordedModesEqual"] is True and readback["allFullMetadataMatchesRawDocument"] is True
 assert readback["originalReadUnknownPIDPreserved"] is True and readback["resourceRelease"] is False and readback["xattrsOrFullArchiveCustodyAccepted"] is False
 for name,pair in OLD_EXPECTED.items():pinned(OLD,name,pair)
 oldtransport=PARSED[str(OLD/"cold-preflight-refusal-read-r1-transport.json")]
 oldfailure=PARSED[str(OLD/"actual-envelope-failure-r1.json")]
 assert transport["priorReadFailure"]["job"]=="job_b62240074f84" and transport["priorReadFailure"]["proofSHA256"]==OLD_EXPECTED["actual-envelope-failure-r1.json"][1]
 assert transport["priorReadFailure"]["remoteReaderPID"]=="UNKNOWN_NOT_EMITTED" and transport["priorReadFailure"]["noPriorRemoteNumericClosureClaim"] is True
 assert oldtransport["pid"]==oldtransport["pgid"]==2236876
 assert "AssertionError" in file_read(OLD/"cold-preflight-refusal-read-r1-stderr.bin")[0].decode()
 assert readback["failedReadPreserved"]=="job_b62240074f84"
 probes=fresh_absence([("actualR2GCPInvoker",2247401,2247400),("actualR2GCPSSH",2247413,2247413),("retainedR1GCPInvoker",2236875,2236874),("retainedR1GCPSSH",2236876,2236876)])
 guard()
 report={"schema":"pinkha-pdf-independent-heading-cold-refusal-actual-review/1","atUTC":utc(),"reviewer":"/root/pdf_export","status":"COMPLETE_REGULAR_PHASE_BYTES_AND_ACTUAL_REFUSAL_CLOSURE_VERIFIED","source":proof["source"],"actualReadJob":actualjob["id"],"actualNativeAttempt":"job_56dc3637f12a","actualOutcome":{"nativeDispatched":False,"grammarDispatched":False,"actualTestCounts":None,"preflightRefused":True,"cause":error["controllerError"],"foreignReservationExact":foreign},"inputs":INPUTS,"fullStream":{"stdoutBytes":8020419,"stdoutSHA256":EXPECTED["cold-preflight-refusal-read-r2-stdout.bin"][1],"compressedBytes":stream.compressedCount,"compressedSHA256":stream.compressedHash.hexdigest(),"rawBytes":stream.rawCount,"rawSHA256":stream.rawHash.hexdigest(),"gzipCRCAndSingleMemberEOFValidated":stream.crcValidated,"completeJSONConsumed":True,"duplicateJSONKeysRejected":True,"decodedRawFileCreated":False,"chunkBytes":CHUNK,"maximumJSONValueBufferBytes":parser.maxBuffered},"fullOriginalMetadata":NODES,"completePhysicalCopyComparisons":COPY_ROWS,"entireRawToProofMetadataEqual":True,"entireReadbackCopyMapEqual":True,"phaseNodeCount":79,"phaseFileCount":78,"phaseLogicalBytes":24163031,"originalSourceBinding":{"count":301,"allRequiredSizeSHAEqualToFrozenManifest":True,"completeSourceBefore":source,"scope":"301 original physical source rehashes are evidenced by the exact retained Mac reader; this GCP review compares every recorded row to its immutable source freeze, without a new Mac read."},"originalContractBindings":{"count":13,"requiredFields":["path","bytes","sha256"],"exactFrozenKeys":["bytes","gitBlob","path","ref","sha256"],"exactActualKeys":["bytes","mode","path","sha256"],"rows":contractbindings},"nativePreflightBoundary":{"managedLeasePath":proof["managedLeasePath"],"managedLeaseAbsent":True,"absentPhaseMembers":absent,"dependencyCount":0,"admissionPassedKey":"ABSENT","plannedTestCommand":error["command"],"plannedCommandIsNotDispatch":True,"all12QueryStartEndPairs":progress,"actualControllerObservation":proof["currentControllerNumericObservation"],"actualMacThreeLocks":proof["locks"]},"actualR2TransportClosure":transport["transportClosure"],"actualReadJobTerminal":{"id":actualjob["id"],"status":actualjob["status"],"exit_code":actualjob["exit_code"],"started_at":actualjob["started_at"],"finished_at":actualjob["finished_at"],"duration_s":actualjob["duration_s"],"output_truncated":actualjob["output_truncated"]},"freshGCPNumericObservations":probes,"priorR1Failure":{"job":"job_b62240074f84","allNinePhysicalInputsExact":True,"transport":oldtransport,"failureProof":oldfailure,"remoteReaderPID":"UNKNOWN_NOT_EMITTED","unknownRemotePIDRemainsUnknown":True,"sameNumberHistoricalProbeNotReinterpretedAsRecordedPGID":True},"boundaries":{"resourceRelease":False,"nativeAcceptance":False,"xattrsOrACLsVerified":False,"fullArchiveCustodyClaim":False,"physicalBytesFreed":0,"newMacInvocation":False,"newSSHInvocation":False,"sourceCacheLeaseForeignOwnershipMutation":False,"originalMacUidGidDeviceInodeMtimeComparedAsRecordedMetadataOnly":True,"actualGCPCopiesComparedForAllBytesAndPOSIXModes":True,"R2RemoteSelfNumericPIDNotEmitted":True,"R2RemoteReadClosedByExactStrictSSHZeroExitAndNoSpawnedSubprocesses":True,"processIDsNotSignalAuthority":True},"execution":{"elapsedSeconds":time.monotonic()-START,"peakRSSBytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,"memoryLimitBytes":LIMIT,"deadlineSeconds":40},"checker":binding(SRC)}
 data=(json.dumps(report,ensure_ascii=True,sort_keys=True,indent=2)+"\n").encode();assert len(data)<1024**2;create(OUT,data)
 signal.alarm(0)
 print(json.dumps({"status":report["status"],"proof":binding(OUT),"checker":binding(SRC),"counts":{"nodes":79,"files":78,"bytes":24163031,"source":301,"contracts":13},"stream":report["fullStream"],"freshGCP":probes,"peakRSSBytes":report["execution"]["peakRSSBytes"],"elapsedSeconds":report["execution"]["elapsedSeconds"],"resourceRelease":False},sort_keys=True))
try:main()
except BaseException as e:
 signal.alarm(0)
 failure={"schema":"pinkha-pdf-gcp-only-review-checker-diagnostic/1","atUTC":utc(),"type":type(e).__name__,"message":str(e),"traceback":traceback.format_exc(),"MacInvocation":False,"nativeInvocation":False,"resourceRelease":False,"source":str(SRC)}
 if not os.path.lexists(FAIL):create(FAIL,(json.dumps(failure,sort_keys=True,indent=2)+"\n").encode())
 print(json.dumps({"status":"CHECKER_FAILED","diagnostic":str(FAIL),"error":failure["message"],"traceback":failure["traceback"]}))
 raise
