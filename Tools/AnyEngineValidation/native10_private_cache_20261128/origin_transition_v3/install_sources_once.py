import os,sys
MARKER="--isolated-origin-transition-install-once"
if not (sys.flags.isolated and sys.dont_write_bytecode):
    if len(sys.argv)!=3 or not os.path.isabs(sys.executable):raise SystemExit("fixed installer isolation entry")
    os.execv(sys.executable,[sys.executable,"-I","-B",os.path.abspath(__file__),MARKER,sys.argv[1],sys.argv[2]])
if len(sys.argv)==4 and sys.argv[1]==MARKER:
    previous_raw,payload_raw=sys.argv[2:]
elif len(sys.argv)==3:
    previous_raw,payload_raw=sys.argv[1:]
else:raise SystemExit("two exact installer arguments")
import json,stat,hashlib,base64,signal,resource,time
from pathlib import Path
PREP=Path("/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1")
OUTPUT=Path("/mnt/development/projects/evidence/pinkha-w1-plain-cache-origin-v2-20261128-attempt2")
EXPECTED={"plain_cache_origin_transition.py":{"bytes":58310,"sha256":"d708b3bfadaf7e301805dc909aab93e13d8cae6025f7f69f46c9bf6a04d68294","gitBlob":"02bf55dfaac52466c5e3585c984d7ec4353862a2"},"plain_cache_origin_transition_pipe.py":{"bytes":17143,"sha256":"4e43c092049a671ec3649118fc54a5fd263259ebdc4db93a2eed49909383789f","gitBlob":"ffc3a1ff2bdb3c04cf8301b018e42a3f58968546"},"qualify_plain_cache_origin_transition.py":{"bytes":15806,"sha256":"2a8dcb8c7cb4ea1514585ac68f3233f901652a15f44414ef071c2bc5e425d2b2","gitBlob":"bbe77fe10f39172c63276a13c0b47a4b69765015"},"cache-observer-directory-transition.json":{"bytes":516,"sha256":"da1474ad8d79312b4b1a61600bfeccd65715751ab59db767cbcceb7a47483d70","gitBlob":"4ce33eec68d2f329e3a857453811faaec8dc2ae5"}}
ORIGINAL={"plain_cache_origin.py","plain_cache_origin_pipe.py","qualify_plain_cache_origin_v2.py","cache-atime-observation.json"}
started=time.monotonic()
def need(ok,message):
    if not ok:raise RuntimeError(message)
def identity(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]
def alarm(signum,frame):raise RuntimeError("fixed installer fifteen-second deadline")
signal.signal(signal.SIGALRM,alarm)
signal.alarm(15)
resource.setrlimit(resource.RLIMIT_AS,(268435456,268435456))
resource.setrlimit(resource.RLIMIT_CPU,(10,10))
resource.setrlimit(resource.RLIMIT_FSIZE,(65536,65536))
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
need(os.geteuid()==0 and os.uname().nodename=="torah-social" and not sys.flags.optimize,"fixed original Oracle host")
need(len(previous_raw.encode("utf-8"))==1855 and hashlib.sha256(previous_raw.encode("utf-8")).hexdigest()=="afcf7f65daa0fd33c6917178054c8b272a8b975342925d95b402086b2fc1ab0b","exact original installation raw body")
need(len(payload_raw.encode("utf-8"))<128000,"bounded four-source payload")
previous=json.loads(previous_raw)
need(previous["schema"]=="pinkha-native10-origin-caller-source-installation-v1" and previous["status"]=="PASS_EXACT_ORIGIN_CALLER_CONTROLS_INSTALLED_NOT_EXECUTED" and previous["root"]==str(PREP) and previous["allOriginalTenFieldsAndBytesUnchanged"] is True and previous["sourceExecuted"] is False,"actual predecessor installation")
need(PREP.resolve(strict=True)==PREP and identity(PREP.lstat())[:5]==[2064,1101866,16832,0,0],"same exact physical preparation owner")
need(not os.path.lexists(OUTPUT) and not os.path.lexists(PREP/"cache-origin-admission.json"),"new attempt and future receipt absent")
payload=json.loads(payload_raw)
need(set(payload)=={"schema","files"} and payload["schema"]=="pinkha-origin-transition-fixed-four-controls-v1" and len(payload["files"])==4,"closed input envelope")
decoded={}
for row in payload["files"]:
    need(set(row)=={"name","bytes","sha256","gitBlob","base64"} and row["name"] in EXPECTED and row["name"] not in decoded,"one exact new filename")
    expected=EXPECTED[row["name"]]
    need({key:row[key] for key in ("bytes","sha256","gitBlob")}==expected,"independent reviewed source pin")
    data=base64.b64decode(row["base64"],validate=True)
    need(len(data)==row["bytes"] and hashlib.sha256(data).hexdigest()==row["sha256"],"whole exact decoded source")
    need(hashlib.sha1(b"blob "+str(len(data)).encode("ascii")+b"\0"+data).hexdigest()==row["gitBlob"],"exact decoded Git blob")
    decoded[row["name"]]=data
need(set(decoded)==set(EXPECTED) and sum(map(len,decoded.values()))==91775,"exact complete four-source scope")
parsed=[]
for name,data in decoded.items():
    if name.endswith(".py"):
        compile(data,str(PREP/name),"exec",dont_inherit=True)
        parsed.append(name)
need(len(parsed)==3,"three sources parsed without execution")
held=os.open(PREP,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC)
def read_exact(name,wanted):
    fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC,dir_fd=held)
    try:
        before=os.fstat(fd)
        need(stat.S_ISREG(before.st_mode) and before.st_uid==0 and before.st_gid==0 and stat.S_IMODE(before.st_mode)==0o600 and before.st_nlink==1,"root-owned regular private source")
        if "identity" in wanted:need(identity(before)==wanted["identity"],"all original ten fields exact")
        need(before.st_size==wanted["bytes"] and 0<before.st_size<=65536,"exact bounded source size")
        chunks=[];count=0
        while count<=wanted["bytes"]:
            need(time.monotonic()-started<15,"bounded source read")
            part=os.read(fd,min(65536,wanted["bytes"]+1-count))
            if not part:break
            chunks.append(part);count+=len(part)
        raw=b"".join(chunks)
        need(count==wanted["bytes"] and hashlib.sha256(raw).hexdigest()==wanted["sha256"],"whole source hash unchanged")
        need(identity(os.fstat(fd))==identity(before)==identity(os.stat(name,dir_fd=held,follow_symlinks=False)),"all ten source fields stable")
        return {"path":str(PREP/name),"bytes":count,"sha256":wanted["sha256"],"identity":identity(before)}
    finally:os.close(fd)
try:
    need(identity(os.fstat(held))[:5]==[2064,1101866,16832,0,0],"held preparation owner")
    need(set(os.listdir(held))==ORIGINAL,"only original four controls exist")
    previous_rows=previous["newFiles"]+previous["preservedFiles"]
    need(len(previous_rows)==4 and {r["path"] for r in previous_rows}=={str(PREP/n) for n in ORIGINAL},"complete exact predecessor set")
    preserved=[read_exact(Path(r["path"]).name,r) for r in previous_rows]
    for name,data in decoded.items():
        fd=os.open(name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=held)
        try:
            os.fchmod(fd,0o600)
            offset=0
            while offset<len(data):
                amount=os.write(fd,data[offset:])
                need(amount>0,"complete exclusive source write")
                offset+=amount
            os.fsync(fd)
        finally:os.close(fd)
    os.fsync(held)
    new_rows=[read_exact(name,EXPECTED[name]) for name in EXPECTED]
    after_preserved=[read_exact(Path(r["path"]).name,r) for r in preserved]
    need(after_preserved==preserved,"original four controls unchanged after all writes")
    need(set(os.listdir(held))==ORIGINAL|set(EXPECTED),"exact final eight-control set")
    need(identity(os.fstat(held))[:5]==identity(PREP.lstat())[:5]==[2064,1101866,16832,0,0],"same final preparation owner")
    need(not os.path.lexists(OUTPUT) and not os.path.lexists(PREP/"cache-origin-admission.json"),"targets remain uncreated")
    result={"schema":"pinkha-native10-origin-transition-source-installation-v1","status":"PASS_EXACT_ORIGIN_TRANSITION_CONTROLS_INSTALLED_NOT_EXECUTED","root":str(PREP),"directoryIdentity":identity(os.fstat(held)),"newFiles":new_rows,"preservedFiles":preserved,"allOriginalTenFieldsAndBytesUnchanged":True,"targetSourceExecuted":False,"targetSourcesParsed":parsed,"cachePayloadBytesRead":0,"seconds":time.monotonic()-started,"utc":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime())}
    print(json.dumps(result,sort_keys=True,separators=(",",":")),flush=True)
finally:os.close(held)
