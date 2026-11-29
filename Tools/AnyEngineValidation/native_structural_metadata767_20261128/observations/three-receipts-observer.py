import sys
sys.dont_write_bytecode = True
import os, stat, hashlib, base64, json, time, signal, resource
ROOT = "/var/lib/pinkha-w1-structural-integrations22-20261128-metadata1/"
INPUTS = [
 ("result.json", 80173, "bb1e35f0d1eecf60194d0817b4bdf5cd539da6a5324fdc4486b7ece4d74ed734"),
 ("terminal-candidate.json", 1060, "69b5f6b5be1dfd845533f5827152f8f13d9737d3f1184fdb0384b1751e7c6b38"),
 ("module-cache-view-receipt.json", 4998, "e3cdb03c2c1ccb9065f162d1d44da796d942ea7c93313bcebea7b2ae3d18eb90"),
]
started = time.monotonic()
result = {"schema":"pinkha-structural-metadata767-primary-evidence-read-v1","status":"FAIL","files":[],"errors":[],"children":0,"targetImports":0,"targetExecutions":0,"sourceWrites":0,"cacheActions":0}
def metadata(st):
 return [st.st_dev, st.st_ino, st.st_mode, st.st_nlink, st.st_uid, st.st_gid, st.st_size, st.st_mtime_ns, st.st_ctime_ns, st.st_atime_ns]
def require(ok, msg):
 if not ok: raise RuntimeError(msg)
def deadline(*unused):
 raise TimeoutError("fixed three-receipt observation exceeded 20 seconds")
old_alarm = signal.signal(signal.SIGALRM, deadline)
resource.setrlimit(resource.RLIMIT_CORE, (0,0))
resource.setrlimit(resource.RLIMIT_FSIZE, (0,0))
resource.setrlimit(resource.RLIMIT_AS, (256*1024*1024,256*1024*1024))
resource.setrlimit(resource.RLIMIT_CPU, (10,10))
signal.setitimer(signal.ITIMER_REAL,20)
try:
 for relative, expected_size, expected_hash in INPUTS:
  require(time.monotonic()-started<20,"deadline")
  full = ROOT + relative
  components = full.split("/")[1:]
  owned = []
  parent_rows = []
  try:
   fd = os.open("/",os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME)
   owned.append(fd)
   root_before=metadata(os.fstat(fd))
   parent_rows.append({"path":"/","fd":fd,"before":root_before})
   path=""
   for name in components[:-1]:
    require(name not in ("",".",".."),"noncanonical fixed parent")
    path += "/" + name
    child=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME,dir_fd=fd)
    owned.append(child)
    before=metadata(os.fstat(child))
    require(stat.S_ISDIR(before[2]),"fixed parent is not a directory")
    require(metadata(os.stat(name,dir_fd=fd,follow_symlinks=False))==before,"opened parent identity")
    parent_rows.append({"path":path,"fd":child,"parentFD":fd,"name":name,"before":before})
    fd=child
   name=components[-1]
   before=metadata(os.stat(name,dir_fd=fd,follow_symlinks=False))
   require(stat.S_ISREG(before[2]) and stat.S_IMODE(before[2])==0o600 and before[3]==1,"exact regular source mode/link")
   require(before[6]==expected_size,"exact fixed source size")
   source_fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME,dir_fd=fd)
   owned.append(source_fd)
   require(metadata(os.fstat(source_fd))==before,"open source identity")
   chunks=[]; total=0
   while True:
    chunk=os.read(source_fd,min(4096,expected_size+1-total))
    if not chunk: break
    chunks.append(chunk);total+=len(chunk)
    require(total<=expected_size,"source byte ceiling")
   body=b"".join(chunks)
   require(len(body)==expected_size and hashlib.sha256(body).hexdigest()==expected_hash,"whole source bytes/SHA256")
   after=metadata(os.fstat(source_fd))
   require(after==before and metadata(os.stat(name,dir_fd=fd,follow_symlinks=False))==before,"source full metadata unchanged")
   parents=[]
   for row in parent_rows:
    current=metadata(os.fstat(row["fd"]))
    require(current==row["before"],"parent full descriptor metadata unchanged")
    if "parentFD" in row:
     require(metadata(os.stat(row["name"],dir_fd=row["parentFD"],follow_symlinks=False))==row["before"],"parent name identity unchanged")
    parents.append({"path":row["path"],"before":row["before"],"after":current})
   result["files"].append({"path":full,"relative":relative,"bytes":len(body),"sha256":expected_hash,"before":before,"after":after,"parents":parents,"base64":base64.b64encode(body).decode("ascii")})
  finally:
   for fd in reversed(owned):
    os.close(fd)
 require(len(result["files"])==3,"exact three receipt files")
 result["status"]="PASS"
except BaseException as exc:
 result["errors"].append(type(exc).__name__+": "+str(exc))
finally:
 signal.setitimer(signal.ITIMER_REAL,0)
 signal.signal(signal.SIGALRM,old_alarm)
 result["elapsedSeconds"]=time.monotonic()-started
 encoded=json.dumps(result,separators=(",",":"))
 require(len(encoded.encode("utf-8"))<=262144,"bounded original receipt transport")
 print(encoded,flush=True)
sys.exit(0 if result["status"]=="PASS" else 1)
