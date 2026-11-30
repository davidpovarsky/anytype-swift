import sys
sys.dont_write_bytecode=True
import os,stat,struct,hashlib,json,base64,resource,signal,time
PATH="/usr/libexec/gcc/aarch64-linux-gnu/13/cc1"
resource.setrlimit(resource.RLIMIT_AS,(134217728,134217728))
resource.setrlimit(resource.RLIMIT_CPU,(3,4))
resource.setrlimit(resource.RLIMIT_NOFILE,(32,32))
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
START=time.monotonic()
def need(v,m):
 if not v: raise RuntimeError(m)
def alarm(_a,_b): raise TimeoutError("ten-second fixed ELF diagnostic")
signal.signal(signal.SIGALRM,alarm)
signal.setitimer(signal.ITIMER_REAL,10)
def tick(): need(time.monotonic()-START<10,"original fixed read interval")
def full(s): return [str(x) for x in (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns)]
R={"schema":"pinkha-root-cc1-dynamic-header-diagnostic-v1","status":"FAIL","path":PATH,"sourceBytesRead":0,"ranges":[],"children":0,"targetWrites":0,"wholePayloadRead":False,"ELFAdmission":False}
fds=[]; ok=False
try:
 need(os.uname().nodename=="torah-social" and os.uname().machine=="aarch64" and os.getuid()==os.geteuid()==0,"exact existing Oracle")
 d=os.open("/",os.O_PATH|os.O_DIRECTORY|os.O_CLOEXEC);fds.append(d)
 R["ancestors"]=[["/",full(os.fstat(d))]]
 built=""
 for name in PATH.split("/")[1:-1]:
  tick(); before=full(os.stat(name,dir_fd=d,follow_symlinks=False))
  need(stat.S_ISDIR(int(before[2])) and before[3:5]==["0","0"],"physical root-owned public ancestor")
  n=os.open(name,os.O_PATH|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=d);fds.append(n)
  need(full(os.fstat(n))==before,"same ancestor before/open")
  built+="/"+name; R["ancestors"].append([built,before])
  os.close(d);fds.remove(d);d=n
 name=PATH.rsplit("/",1)[1]
 before=full(os.stat(name,dir_fd=d,follow_symlinks=False));R["before"]=before
 need(stat.S_ISREG(int(before[2])) and before[0]=="2049" and before[3:6]==["0","0","1"] and not int(before[2])&0o6022,"ordinary root-owned non-writable non-setid cc1")
 fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC,dir_fd=d);fds.append(fd)
 need(full(os.fstat(fd))==before,"same file before/open")
 size=int(before[6])
 def read_at(label,offset,count):
  tick()
  need(type(offset) is int and type(count) is int and 0<=offset<=size and 0<count<=65536 and count<=size-offset,"bounded exact header/table range")
  need(R["sourceBytesRead"]+count<=65536,"aggregate64KiB diagnostic read bound")
  b=bytearray()
  while len(b)<count:
   tick(); p=os.pread(fd,count-len(b),offset+len(b))
   need(bool(p),"complete declared header range");b.extend(p)
  raw=bytes(b);R["sourceBytesRead"]+=len(raw)
  R["ranges"].append({"label":label,"offset":offset,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"base64":base64.b64encode(raw).decode("ascii")})
  need(full(os.fstat(fd))==before,"same full11 after each exact range")
  return raw
 raw=read_at("ELF64 header",0,64)
 h=struct.unpack("<16sHHIQQQIHHHHHH",raw)
 need(h[0][:6]==b"\x7fELF\x02\x01" and h[2]==183 and h[8]==64 and h[9]==56 and 0<h[10]<=128,"bounded original ELF64 little AArch64 header")
 ph=read_at("ELF64 program headers",h[5],h[9]*h[10])
 rows=[struct.unpack("<IIQQQQQQ",ph[i:i+56]) for i in range(0,len(ph),56)]
 need(all(r[2]<=size and r[5]<=size-r[2] for r in rows),"all segment extents file-backed")
 dynamics=[r for r in rows if r[0]==2]
 loads=[r for r in rows if r[0]==1]
 need(len(dynamics)==1,"one actual PT_DYNAMIC")
 dynamic=dynamics[0]
 need(dynamic[5]%16==0 and 0<dynamic[5]//16<=4096,"bounded complete dynamic tag table")
 raw=read_at("PT_DYNAMIC",dynamic[2],dynamic[5])
 tags={}; needed=[];ended=False
 for i in range(0,len(raw),16):
  tag,val=struct.unpack("<qQ",raw[i:i+16])
  if tag==0: ended=True;break
  if tag==1: needed.append(val)
  elif tag in (5,10,14,15,29): tags.setdefault(str(tag),[]).append(val)
 need(ended,"actual complete dynamic terminator")
 R["ELFHeader"]={"type":h[1],"machine":h[2],"programHeaderOffset":h[5],"programHeaderCount":h[10]}
 R["dynamicSegment"]={"offset":dynamic[2],"bytes":dynamic[5]}
 R["dynamicSelectors"]=tags;R["neededStringOffsets"]=needed
 five=tags.get("5",[]);ten=tags.get("10",[])
 R["originalPredicateConjuncts"]={"oneDT_STRTAB":len(five)==1,"oneDT_STRSZ":len(ten)==1,"positiveDT_STRSZ":len(ten)==1 and ten[0]>0,"DT_STRSZAtMost1048576":len(ten)==1 and ten[0]<=1048576}
 R["completeStringTableExtentCandidates"]=[]
 if len(five)==len(ten)==1:
  for r in loads:
   if r[3]<=five[0] and five[0]-r[3]<=r[5] and ten[0]<=r[5]-(five[0]-r[3]):
    R["completeStringTableExtentCandidates"].append({"fileOffset":r[2]+five[0]-r[3],"tableBytes":ten[0],"loadFileOffset":r[2],"loadVirtualAddress":r[3],"loadFileBytes":r[5]})
 R["after"]=full(os.fstat(fd));R["final"]=full(os.stat(name,dir_fd=d,follow_symlinks=False))
 need(R["after"]==R["final"]==before,"unchanged full11 before/open/after/final")
 R["status"]="CAPTURED_ELF_HEADER_FACTS_ONLY";ok=True
except BaseException as exc:
 R["error"]=type(exc).__name__+": "+str(exc)[:600]
finally:
 R["closeErrors"]=[]
 for fd in reversed(fds):
  try: os.close(fd)
  except BaseException as exc: R["closeErrors"].append(str(exc)[:100])
 R["allFDsClosed"]=not R["closeErrors"]
 if R["closeErrors"]:ok=False;R["status"]="FAIL"
R["seconds"]=time.monotonic()-START
raw=json.dumps(R,sort_keys=True,separators=(",",":")).encode("ascii")
need(len(raw)<=98304,"bounded original stdout")
tick();sys.stdout.buffer.write(raw+b"\n");sys.stdout.buffer.flush();tick()
signal.setitimer(signal.ITIMER_REAL,0)
raise SystemExit(0 if ok else 1)
