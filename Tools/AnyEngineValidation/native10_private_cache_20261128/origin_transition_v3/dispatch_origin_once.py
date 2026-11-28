import os,sys
MARKER="--isolated-origin-v3-once"
if not (sys.flags.isolated and sys.dont_write_bytecode):
    if len(sys.argv)!=2 or not os.path.isabs(sys.executable):raise SystemExit("fixed origin isolation entry")
    os.execv(sys.executable,[sys.executable,"-I","-B",os.path.abspath(__file__),MARKER,sys.argv[1]])
if len(sys.argv)==3 and sys.argv[1]==MARKER:
    installation_raw=sys.argv[2]
elif len(sys.argv)==2:
    installation_raw=sys.argv[1]
else:raise SystemExit("fixed origin installation argument")
import json,stat,hashlib,time
from pathlib import Path
PREP=Path("/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1")
TARGET=PREP/"qualify_plain_cache_origin_transition.py"
OUTPUT=Path("/mnt/development/projects/evidence/pinkha-w1-plain-cache-origin-v2-20261128-attempt2")
began=time.monotonic()
def need(ok,message):
    if not ok:raise RuntimeError(message)
def identity(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]
need(os.geteuid()==0 and os.uname().nodename=="torah-social" and not sys.flags.optimize,"fixed original authorized Oracle entry")
need(len(installation_raw)<8192,"bounded original installation record")
installed=json.loads(installation_raw)
need(installed["schema"]=="pinkha-native10-origin-transition-source-installation-v1" and installed["status"]=="PASS_EXACT_ORIGIN_TRANSITION_CONTROLS_INSTALLED_NOT_EXECUTED" and installed["root"]==str(PREP) and installed["allOriginalTenFieldsAndBytesUnchanged"] is True,"complete actual installation")
need(PREP.resolve(strict=True)==PREP and identity(PREP.lstat())[:5]==installed["directoryIdentity"][:5],"same private preparation owner")
need(not os.path.lexists(OUTPUT) and not os.path.lexists(PREP/"cache-origin-admission.json"),"one fresh output and origin receipt; prior partial artifacts may not be reused")
expected={r["path"]:r for r in installed["newFiles"]+installed["preservedFiles"]}
need(set(expected)=={str(PREP/n) for n in ("qualify_plain_cache_origin_transition.py","plain_cache_origin_transition_pipe.py","plain_cache_origin_transition.py","cache-observer-directory-transition.json","qualify_plain_cache_origin_v2.py","plain_cache_origin_pipe.py","plain_cache_origin.py","cache-atime-observation.json")},"only eight reviewed installed controls")
target_raw=None
for path,wanted in expected.items():
    need(Path(path).resolve(strict=True)==Path(path) and 0<wanted["bytes"]<=65536,"bounded physical source")
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC)
    try:
        before=os.fstat(fd)
        need(identity(before)==wanted["identity"],"all ten installation fields exact")
        chunks=[];count=0
        while count<=wanted["bytes"]:
            need(time.monotonic()-began<5,"finite source admission")
            part=os.read(fd,min(65536,wanted["bytes"]+1-count))
            if not part:break
            chunks.append(part);count+=len(part)
        raw=b"".join(chunks)
        need(count==wanted["bytes"] and hashlib.sha256(raw).hexdigest()==wanted["sha256"] and identity(os.fstat(fd))==identity(before)==identity(os.stat(path,follow_symlinks=False)),"whole exact unchanged source")
        if path==str(TARGET):target_raw=raw
    finally:os.close(fd)
need(target_raw is not None and len(target_raw)==15806 and hashlib.sha256(target_raw).hexdigest()=="2a8dcb8c7cb4ea1514585ac68f3233f901652a15f44414ef071c2bc5e425d2b2","exact reviewed caller")
need(time.monotonic()-began<5,"final bounded no-wait entry")
sys.argv=[str(TARGET)]
scope={"__name__":"__main__","__file__":str(TARGET),"__package__":None}
exec(compile(target_raw,str(TARGET),"exec",dont_inherit=True),scope,scope)
