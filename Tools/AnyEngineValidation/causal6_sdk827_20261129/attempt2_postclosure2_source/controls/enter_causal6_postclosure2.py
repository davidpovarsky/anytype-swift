"""Exact installed separate postclosure entry; same PID, mandatory original installation bytes."""
import os
import sys

# The direct provider entry is ordinary Python. Replace this same process once.
if sys.flags.isolated != 1 or not sys.dont_write_bytecode:
    if len(sys.argv) != 9 or sys.argv[1::2] != [
            "--installation-bytes","--installation-sha256",
            "--installation-git-blob","--installation-base64"]:
        raise RuntimeError("postclosure entry: closed mandatory installation arguments")
    source_path=os.path.abspath(__file__)
    if os.path.basename(source_path)!="enter_causal6_postclosure2.py":
        raise RuntimeError("causal6 entry: fixed entry basename")
    os.execv(sys.executable,[sys.executable,"-I","-B",source_path]+
             sys.argv[1:]+["--same-pid",str(os.getpid())])
    raise RuntimeError("causal6 entry: same-PID exec unexpectedly returned")

import base64
import hashlib
import json
from pathlib import PurePosixPath
import resource
import re
import signal
import stat
import time

INSTALLATION_RAW_B64 = None
INSTALLATION_PIN = None
EXPECTED_FILES = {"qualify_postclosure.py":{"gitBlob":"12492babdd7da600b9bb10e139904bcc57108b92","bytes":413908,"sha256":"93a38009eb653e1e24ff650c4451c1ddf4d1d24b7afba29783297bb51394a27e"}}
PREP = "/var/lib/pinkha-w1-causal6-component-20261129-postclosure-preparation2"
OUTPUT = "/var/lib/pinkha-w1-causal6-component-20261129-attempt2-postclosure2"
BUILD = "/dev/shm/pinkha-w1-causal6-component-20261129-attempt2"
PARENT_SOURCE = PREP+"/qualify_postclosure.py"
PROTECTED = {
 "/var/lib/pinkha-w1-causal6-component-20261129-shm-preparation2":[2049,2900832,16832,0,0],
 "/var/lib/pinkha-w1-causal6-component-20261129-shm-attempt2":[2049,2902028,16832,0,0],
 "/var/lib/pinkha-w1-causal6-component-20261129-postclosure-preparation1":[2049,2904637,16832,0,0],
 "/var/lib/pinkha-w1-causal6-component-20261129-attempt2-postclosure1":[2049,2904592,16832,0,0],
 BUILD:[31,412429,16832,0,0]}
INSTALLER_SOURCE_PIN = {"gitBlob":"5b16c25f202828ab9bece3211c819c0f8438121f","bytes":569514,"sha256":"8cb5c1dc32f70062c64d9aad0a7aba741204d25dac923541707a2f01f23aa3ca"}
START = time.monotonic()
HANDLES = []
LINKS = []
FLAGS = os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC
OLD_HANDLER = signal.getsignal(signal.SIGALRM)
OLD_TIMER = signal.getitimer(signal.ITIMER_REAL)
DEADLINE = START+min(10.0,OLD_TIMER[0] if OLD_TIMER[0]>0 else 10.0)

def need(ok,message):
    if not ok:
        raise RuntimeError("causal6 exact entry: "+message)

def check_time():
    need(time.monotonic()<DEADLINE,"ten-second pre-entry deadline")

def alarm(_number,_frame):
    raise TimeoutError("causal6 exact entry deadline")

def full(st):
    return [st.st_dev,st.st_ino,st.st_mode,st.st_uid,st.st_gid,st.st_nlink,
            st.st_size,st.st_blocks,st.st_atime_ns,st.st_mtime_ns,st.st_ctime_ns]

def unique(pairs):
    result={}
    for key,value in pairs:
        need(key not in result,"duplicate JSON key")
        result[key]=value
    return result

def bad_constant(value):
    raise RuntimeError("nonfinite installation JSON "+value)

def opened(parent,name,owner):
    check_time()
    before=os.stat(name,dir_fd=parent,follow_symlinks=False)
    need(stat.S_ISDIR(before.st_mode) and full(before)[:5]==owner,
         "physical ancestor owner")
    fd=os.open(name,FLAGS,dir_fd=parent)
    HANDLES.append(fd)
    need(full(os.fstat(fd))[:5]==owner and
         full(os.stat(name,dir_fd=parent,follow_symlinks=False))[:5]==owner,
         "physical ancestor descriptor binding")
    LINKS.append((parent,name,fd,owner))
    return fd

def names(fd):
    result=[]
    with os.scandir(fd) as entries:
        for entry in entries:
            check_time()
            need(len(result)<1,"one-name bound before append")
            result.append(entry.name)
    need(sorted(result)==sorted(EXPECTED_FILES),"exact installed one name")

def path_metadata(path):
    need(path.startswith("/") and str(PurePosixPath(path))==path and
         ".." not in path.split("/") and "\\" not in path,"closed physical check path")
    fd=os.open("/",os.O_PATH|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        parts=path.split("/")[1:]
        for part in parts[:-1]:
            check_time()
            nxt=os.open(part,os.O_PATH|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd)
            os.close(fd)
            fd=nxt
        leaf=os.open(parts[-1],os.O_PATH|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd)
        try:
            return full(os.fstat(leaf))
        finally:
            os.close(leaf)
    finally:
        os.close(fd)

def fresh_runtime():
    try:
        path_metadata(OUTPUT)
    except FileNotFoundError:
        pass
    else:
        raise RuntimeError("postclosure entry: separate output already exists")
    need(path_metadata("/dev/shm")[:5]==[31,1,17407,0,0],
         "same physical original tmpfs parent; runtime checks remain owner-bound")
    need(type(installed["protectedOriginalRoots"]) is dict and
         set(installed["protectedOriginalRoots"])==set(PROTECTED),
         "all five protected original and prior failed-audit roots exactly identified")
    for path,owner in PROTECTED.items():
        wanted=installed["protectedOriginalRoots"][path]
        need(type(wanted) is list and len(wanted)==11 and
             all(type(x) is int and x>=0 for x in wanted) and wanted[:5]==owner and
             path_metadata(path)==wanted,"original root all eleven fields unchanged")


need(sys.platform=="linux" and os.uname().machine=="aarch64" and
     os.getuid()==os.geteuid()==os.getgid()==os.getegid()==0,
     "existing root Oracle Linux/aarch64")
need(sys.flags.isolated==1 and sys.dont_write_bytecode and
     (len(sys.argv)==9 or (len(sys.argv)==11 and sys.argv[9]=="--same-pid" and
      sys.argv[10]==str(os.getpid()))) and sys.argv[1:9:2]==[
          "--installation-bytes","--installation-sha256",
          "--installation-git-blob","--installation-base64"] and
     re.fullmatch(r"[1-9][0-9]{0,4}",sys.argv[2]) and int(sys.argv[2])<=32768 and
     re.fullmatch(r"[0-9a-f]{64}",sys.argv[4]) and
     re.fullmatch(r"[0-9a-f]{40}",sys.argv[6]) and len(sys.argv[8])<=43692,
     "isolated same-PID entry with mandatory actual original installation pin")
INSTALLATION_RAW_B64=sys.argv[8]
INSTALLATION_PIN={"bytes":int(sys.argv[2]),"sha256":sys.argv[4],"gitBlob":sys.argv[6]}
need(os.path.basename(os.path.abspath(__file__))=="enter_causal6_postclosure2.py",
     "fixed entry basename in both entry modes")
# The separate readonly owner starts no child; keep its exact hard limits.
resource.setrlimit(resource.RLIMIT_AS,(268435456,268435456))
resource.setrlimit(resource.RLIMIT_NOFILE,(32,32))
resource.setrlimit(resource.RLIMIT_FSIZE,(33554432,33554432))
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
signal.signal(signal.SIGALRM,alarm)
signal.setitimer(signal.ITIMER_REAL,max(.001,DEADLINE-time.monotonic()))
controller=None
installed=None
try:
    check_time()
    raw=base64.b64decode(INSTALLATION_RAW_B64,validate=True)
    need(base64.b64encode(raw).decode("ascii")==INSTALLATION_RAW_B64 and
         len(raw)==INSTALLATION_PIN["bytes"]<=32768 and
         hashlib.sha256(raw).hexdigest()==INSTALLATION_PIN["sha256"] and
         hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()
            ==INSTALLATION_PIN["gitBlob"],"exact original qualified installation stdout bytes")
    installed=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=bad_constant)
    need(installed["schema"]=="pinkha-causal6-postclosure-one-control-installation-v2" and
         installed["status"]=="PASS_EXCLUSIVE_POSTCLOSURE_CONTROL_SYNTAX_ONLY" and
         installed["preparation"]==PREP and installed["payloadBytes"]==413908 and
         installed["compileOnlyPythonCount"]==1 and installed["parsedJSONCount"]==0 and
         installed["childrenStarted"]==installed["compilerInvocations"]==installed["testEvents"]==0 and
         installed["runtimeGrant"] is False and
         all(installed["source"][k]==INSTALLER_SOURCE_PIN[k] for k in ("bytes","sha256","gitBlob")) and
         installed["originalOutputMutations"]==0 and installed["oldPIDProbes"]==0,
         "actual source-only installer outcome and exact controller tuple")
    for key in ("postclosureOutputRemainsAbsent","protectedOriginalRootsFull11Unchanged",
                "allWholeBytesAndFull11Exact","allFDsClosed"):
        need(installed[key] is True,"original installer complete "+key)
    need(len(installed["files"])==1 and len(EXPECTED_FILES)==1 and
         installed["names"]==sorted(EXPECTED_FILES),"closed exact installed membership")
    rows={row["path"].rsplit("/",1)[1]:row for row in installed["files"]}
    need(len(rows)==1 and set(rows)==set(EXPECTED_FILES),"unique exact installed paths")
    need(type(installed["preparationIdentity"]) is list and
         len(installed["preparationIdentity"])==11 and
         all(type(x) is int and x>=0 for x in installed["preparationIdentity"]) and
         installed["preparationIdentity"][:5]==installed["preparationOwner"] and
         installed["preparationOwner"][0]==2049 and
         installed["preparationOwner"][2:]==[16832,0,0],"actual precise installed root identity")
    root=os.open("/",FLAGS)
    HANDLES.append(root)
    need(full(os.fstat(root))[:5]==[2049,2,16877,0,0],"ROOT owner")
    var=opened(root,"var",[2049,83656,16877,0,0])
    lib=opened(var,"lib",[2049,83657,16877,0,0])
    prep_name=PREP.rsplit("/",1)[1]
    prep=opened(lib,prep_name,installed["preparationOwner"])
    need(full(os.fstat(prep))==installed["preparationIdentity"],
         "exact original installation full eleven directory fields")
    names(prep)
    fresh_runtime()
    for name,wanted in EXPECTED_FILES.items():
        check_time()
        row=rows[name]
        need(row["path"]==PREP+"/"+name and
             all(row[key]==wanted[key] for key in ("bytes","sha256","gitBlob")) and
             type(row["identity"]) is list and len(row["identity"])==11 and
             all(type(x) is int and x>=0 for x in row["identity"]) and
             row["identity"][2:7]==[33152,0,0,1,row["bytes"]],
             "exact control source pin and precise original metadata")
        before=os.stat(name,dir_fd=prep,follow_symlinks=False)
        need(full(before)==row["identity"],"control pathname before open")
        fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC|os.O_NONBLOCK,
                   dir_fd=prep)
        try:
            need(full(os.fstat(fd))==row["identity"],"opened control identity")
            data=bytearray()
            while len(data)<=row["bytes"]:
                check_time()
                part=os.read(fd,min(65536,row["bytes"]+1-len(data)))
                if not part:
                    break
                data.extend(part)
                need(len(data)<=row["bytes"]<=2097152,"fixed control read ceiling")
            body=bytes(data)
            need(len(body)==row["bytes"] and hashlib.sha256(body).hexdigest()==row["sha256"] and
                 hashlib.sha1(b"blob "+str(len(body)).encode("ascii")+b"\0"+body).hexdigest()
                    ==row["gitBlob"],"complete current control SHA/Git bytes")
            need(full(os.fstat(fd))==row["identity"] and
                 full(os.stat(name,dir_fd=prep,follow_symlinks=False))==row["identity"],
                 "control full eleven fields unchanged after whole read")
            if name=="qualify_postclosure.py":
                controller=compile(body,PARENT_SOURCE,"exec",dont_inherit=True)
        finally:
            os.close(fd)
    names(prep)
    for name,row in rows.items():
        check_time()
        need(full(os.stat(name,dir_fd=prep,follow_symlinks=False))==row["identity"],
             "installed owner full identity still exact at final handoff")
    need(full(os.fstat(prep))==installed["preparationIdentity"] and
         full(os.stat(prep_name,dir_fd=lib,follow_symlinks=False))==installed["preparationIdentity"],
         "preparation final eleven fields")
    for parent,name,fd,owner in LINKS:
        need(full(os.fstat(fd))[:5]==owner and
             full(os.stat(name,dir_fd=parent,follow_symlinks=False))[:5]==owner,
             "every physical ancestor binding unchanged")
    need(full(os.fstat(root))[:5]==[2049,2,16877,0,0] and
         full(os.lstat("/"))[:5]==[2049,2,16877,0,0],"ROOT final binding")
    fresh_runtime()
    need(controller is not None,"only exact parent source compiled for one handoff")
    os.fchdir(lib)
    check_time()
finally:
    for fd in reversed(HANDLES):
        os.close(fd)
    HANDLES.clear()
check_time()
signal.setitimer(signal.ITIMER_REAL,0)
signal.signal(signal.SIGALRM,OLD_HANDLER)
if OLD_TIMER[0]>0:
    remaining=OLD_TIMER[0]-(time.monotonic()-START)
    need(remaining>0,"original alarm has not expired during entry")
    signal.setitimer(signal.ITIMER_REAL,remaining,OLD_TIMER[1])
wanted=EXPECTED_FILES["qualify_postclosure.py"]
sys.argv=[PARENT_SOURCE,"--source-bytes",str(wanted["bytes"]),
          "--source-sha256",wanted["sha256"],"--source-git-blob",wanted["gitBlob"],
          "--preparation-inode",str(installed["preparationOwner"][1])]
exec(controller,{"__name__":"__main__","__file__":PARENT_SOURCE,"__builtins__":__builtins__})
