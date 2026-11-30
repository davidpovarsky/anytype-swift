import hashlib,json,os,signal,stat,time,zipfile,zlib
from pathlib import Path,PurePosixPath
ROOT=Path("/workspace/scratch/ae335eba85e3/root/hanlin-provisional-46374792700")
ZIP=ROOT/"hanlin-provisional-observer-46374792700.zip"
EXPECTED="44cb98477230f271628a7fec769042f17f1490b714aba652336c54d28f8e097f"
MIB=1024*1024
started=time.time()
def require(value,message):
    if not value: raise ValueError(message)
def mem():
    return int(next(x.split()[1] for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:")))*1024
def free():
    x=os.statvfs(ROOT);return x.f_bavail*x.f_frsize
def same(p):
    s=p.lstat();return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
signal.signal(signal.SIGALRM,lambda *_: (_ for _ in ()).throw(TimeoutError("120-second evidence read deadline")))
signal.alarm(120)
initial={"free":free(),"memoryAvailable":mem()}
require(initial["free"]>=688*MIB and initial["memoryAvailable"]>=1536*MIB,"fresh evidence admission refused")
before=same(ZIP)
require(stat.S_ISREG(before[2]) and before[6]==218680,"original ZIP size/type mismatch")
raw=ZIP.read_bytes()
require(same(ZIP)==before and hashlib.sha256(raw).hexdigest()==EXPECTED,"original ZIP changed/hash mismatch")
import io
with zipfile.ZipFile(io.BytesIO(raw)) as bundle:
    members=bundle.infolist()
    require(len(members)<=128 and sum(x.file_size for x in members)<=8*MIB,"evidence member/expanded bound exceeded")
    names=[x.filename for x in members]
    require(len(names)==len(set(names)) and len({x.casefold() for x in names})==len(names),"ambiguous original ZIP membership")
    for m in members:
        p=PurePosixPath(m.filename)
        require(not p.is_absolute() and "\\" not in m.filename and all(x not in ("",".","..") for x in m.filename.rstrip("/").split("/")),"unsafe ZIP path")
        require(not (m.flag_bits&1) and m.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED),"unsupported original ZIP member")
        require(m.file_size<=2*MIB and not stat.S_ISLNK(m.external_attr>>16),"member bound/type")
    destination=ROOT/"originals"
    destination.mkdir(exist_ok=False)
    rows=[]
    for m in members:
        require(free()>=640*MIB and mem()>=512*MIB,"live evidence floor")
        body=bundle.read(m)
        require(len(body)==m.file_size and (zlib.crc32(body)&0xffffffff)==m.CRC,"member CRC mismatch")
        target=destination.joinpath(*PurePosixPath(m.filename).parts)
        if m.is_dir():target.mkdir(parents=True,exist_ok=True)
        else:
            target.parent.mkdir(parents=True,exist_ok=True)
            with target.open("xb") as out:out.write(body)
        rows.append({"name":m.filename,"bytes":len(body),"sha256":hashlib.sha256(body).hexdigest(),"crc32":m.CRC,
                     "compressedBytes":m.compress_size,"compression":m.compress_type,"headerOffset":m.header_offset,
                     "externalAttr":m.external_attr,"createSystem":m.create_system,"flagBits":m.flag_bits,
                     "mode":(m.external_attr>>16),"extraHex":m.extra.hex(),"commentHex":m.comment.hex()})
receipt={"schema":"hanlin-diagnostic-original-evidence-local-v1","status":"PASS","run":46374792700,"job":141699687811,
"artifact":{"id":15356351224,"bytes":len(raw),"sha256":EXPECTED},"members":rows,"expandedBytes":sum(x["bytes"] for x in rows),
"allMembersCRCAndSHA256Verified":True,"zipBefore":before,"zipAfter":same(ZIP),"initial":initial,
"final":{"free":free(),"memoryAvailable":mem()},"elapsedSeconds":time.time()-started,"children":0,
"sourceImportsOrTests":0,"host":"existing local workspace"}
require(receipt["zipAfter"]==before,"original ZIP metadata changed")
with (ROOT/"intake.receipt.json").open("x") as out:json.dump(receipt,out,indent=2);out.write("\n")
signal.alarm(0)
print(json.dumps({"status":"PASS","members":len(rows),"expandedBytes":receipt["expandedBytes"],"elapsedSeconds":receipt["elapsedSeconds"],
"rows":[{"name":x["name"],"bytes":x["bytes"],"sha256":x["sha256"]} for x in rows]},indent=2))
