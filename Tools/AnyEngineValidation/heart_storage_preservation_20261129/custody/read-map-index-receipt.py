import os,sys,stat,json,hashlib,base64,gzip,time,signal,resource
P=json.loads(base64.b64decode("eyJzY2hlbWEiOiJwaW5raGEtdDItY3VycmVudC1oZWFydC10aHJlZS1zb3VyY2UtbG9jYXRvci1yZWFkLXYxIiwiZmlsZXMiOlt7InBhdGgiOiIvdmFyL2xpYi9waW5raGEtcm9vdC1uYXRpdmUtc291cmNlLWNvbnRyb2xzLTIwMjYxMTI5LTEvaGVhcnQtZmluYWwtc291cmNlLW1hcC5qc29uIiwiYnl0ZXMiOjEzNDkzNDIsInNoYTI1NiI6ImQ0M2M5MmE2MTgwYzA5YjdlNzkyOGEwMWE2YTVlY2Y1MDE1MTBjMzNjNmRjZmQxZjljZThkZDg2MzJhZDYyMWEifSx7InBhdGgiOiIvdmFyL2xpYi9waW5raGEtbmF0aXZlLWN1cnJlbnQtaGVhcnQtc291cmNlLWNhcnJpZXItMjAyNjExMjktMS9zb3VyY2UtYm9kaWVzLWluZGV4Lmpzb24iLCJieXRlcyI6MTM1MDkzLCJzaGEyNTYiOiJkYjU4M2ZiMjA5YzE4MjMxMTA1NWQyNjkzNjg0ZTdiYjExOGMzOWNlODNiYWIzMjIzNmY5NjgzYjllYjgyMThhIn0seyJwYXRoIjoiL3Zhci9saWIvcGlua2hhLW5hdGl2ZS1jdXJyZW50LWhlYXJ0LXNvdXJjZS1jYXJyaWVyLTIwMjYxMTI5LTEvcmVjZWlwdC5qc29uIiwiYnl0ZXMiOjQzNTUsInNoYTI1NiI6IjI4NTg1OTJhNDcwNDRlN2E1ODA3YzMwM2UzMWI1ZThmOGFjM2E3ODYwNmJlMjY4N2I4OTdkZjAxN2M0MmJiZGQifV0sInRvdGFsQnl0ZXMiOjE0ODg3OTAsIm1heGltdW1SYXdCeXRlcyI6MjA5NzE1MiwibWF4aW11bUd6aXBCeXRlcyI6NTI0Mjg4LCJjaHVua0J5dGVzIjo0OTE1MiwiZGVhZGxpbmVTZWNvbmRzIjoxNX0=",validate=True))
resource.setrlimit(resource.RLIMIT_AS,(268435456,268435456))
resource.setrlimit(resource.RLIMIT_CPU,(5,6))
resource.setrlimit(resource.RLIMIT_NOFILE,(32,32))
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
started=time.monotonic()
def need(value,message):
    if not value: raise RuntimeError(message)
def check():
    need(time.monotonic()-started<P["deadlineSeconds"],"fixed source read deadline")
def alarm_handler(signum,frame):
    raise RuntimeError("fixed source read alarm")
signal.signal(signal.SIGALRM,alarm_handler)
signal.setitimer(signal.ITIMER_REAL,P["deadlineSeconds"])
def meta(s):
    return [str(s.st_dev),str(s.st_ino),str(s.st_mode),str(s.st_uid),str(s.st_gid),str(s.st_nlink),str(s.st_size),str(s.st_blocks),str(s.st_atime_ns),str(s.st_mtime_ns),str(s.st_ctime_ns)]
directories={}
fds=[]
def directory(path):
    check()
    if path in directories: return directories[path][0]
    if path=="/":
        before=meta(os.lstat(path))
        fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC)
    else:
        parent,name=os.path.split(path)
        parentfd=directory(parent)
        before=meta(os.stat(name,dir_fd=parentfd,follow_symlinks=False))
        fd=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC,dir_fd=parentfd)
    fds.append(fd)
    need(len(fds)<=16,"fixed ancestor descriptor bound")
    opened=meta(os.fstat(fd))
    need(before==opened and stat.S_ISDIR(int(opened[2])),"physical ancestor identity")
    directories[path]=(fd,before)
    return fd
result={"schema":"pinkha-t2-current-heart-source-locator-frame-v1","status":"FAIL_READ_ONLY","filesystemWrites":0,"children":0,"payloadBytesRead":0,"ancestors":[]}
exitcode=1
try:
    need(len(sys.argv)==3,"offset and prior gzip identity arguments")
    need(sys.argv[1].isascii() and sys.argv[1].isdigit(),"decimal offset")
    offset=int(sys.argv[1])
    expected_gzip=sys.argv[2]
    need(offset%P["chunkBytes"]==0 and 0<=offset<P["maximumGzipBytes"],"bounded chunk offset")
    need((offset==0 and expected_gzip=="-") or (offset>0 and len(expected_gzip)==64 and all(c in "0123456789abcdef" for c in expected_gzip)),"closed prior gzip identity")
    root_free=os.statvfs("/")
    need(root_free.f_bavail*root_free.f_frsize>=1073741824,"unchanged one-GiB ROOT live floor")
    need(len(P["files"])==3 and sum(row["bytes"] for row in P["files"])==P["totalBytes"],"closed three-file declaration")
    rows=[]
    for item in P["files"]:
        check()
        path=item["path"]
        need(path.startswith("/var/lib/") and all(x not in ("",".","..") for x in path.split("/")[1:]),"fixed absolute source path")
        parent,name=os.path.split(path)
        parentfd=directory(parent)
        before=meta(os.stat(name,dir_fd=parentfd,follow_symlinks=False))
        need(stat.S_ISREG(int(before[2])) and int(before[6])==item["bytes"],"exact regular file size")
        fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC,dir_fd=parentfd)
        try:
            opened=meta(os.fstat(fd))
            need(opened==before,"whole source open identity")
            pieces=[];remaining=item["bytes"]+1
            while remaining:
                check()
                chunk=os.read(fd,min(65536,remaining))
                if not chunk: break
                pieces.append(chunk);remaining-=len(chunk)
            body=b"".join(pieces)
            result["payloadBytesRead"]+=len(body)
            after=meta(os.fstat(fd))
        finally:
            os.close(fd)
        final=meta(os.stat(name,dir_fd=parentfd,follow_symlinks=False))
        need(before==opened==after==final,"whole source complete eleven-field identity")
        need(len(body)==item["bytes"] and hashlib.sha256(body).hexdigest()==item["sha256"],"whole pinned source bytes")
        body.decode("utf-8","strict")
        rows.append({"path":path,"bytes":len(body),"sha256":item["sha256"],"gitBlob":hashlib.sha1(b"blob "+str(len(body)).encode("ascii")+b"\0"+body).hexdigest(),"base64":base64.b64encode(body).decode("ascii"),"before":before,"opened":opened,"after":after,"final":final,"fdClosed":True})
    need(result["payloadBytesRead"]==P["totalBytes"],"exact total source bytes")
    raw=json.dumps({"schema":"pinkha-t2-current-heart-three-locator-bodies-v1","rows":rows},separators=(",",":"),ensure_ascii=True).encode("ascii")
    need(len(raw)<=P["maximumRawBytes"],"decoded body cap")
    compressed=gzip.compress(raw,compresslevel=6,mtime=0)
    need(0<len(compressed)<=P["maximumGzipBytes"] and offset<len(compressed),"compressed transport bound")
    compressed_sha=hashlib.sha256(compressed).hexdigest()
    need(expected_gzip=="-" or expected_gzip==compressed_sha,"prior complete gzip identity")
    chunk=compressed[offset:offset+P["chunkBytes"]]
    for path,(fd,before) in directories.items():
        check()
        after=meta(os.fstat(fd));final=meta(os.lstat(path))
        need(before==after==final,"final physical ancestor complete identity")
        result["ancestors"].append({"path":path,"before":before,"after":after,"final":final})
    result.update({"status":"PASS_FIXED_SOURCE_LOCATOR_FRAME_ONLY","fileCount":3,"rawBytes":len(raw),"rawSHA256":hashlib.sha256(raw).hexdigest(),"rawGitBlob":hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest(),"gzipBytes":len(compressed),"gzipSHA256":compressed_sha,"offset":offset,"chunkBytes":len(chunk),"chunkSHA256":hashlib.sha256(chunk).hexdigest(),"chunkBase64":base64.b64encode(chunk).decode("ascii"),"more":offset+len(chunk)<len(compressed),"filePins":[{k:row[k] for k in ("path","bytes","sha256","gitBlob","before")} for row in rows],"rootFreeBytesObserved":root_free.f_bavail*root_free.f_frsize})
    exitcode=0
except Exception as exc:
    result["errorType"]=type(exc).__name__;result["error"]=str(exc)
finally:
    closed=True
    for fd in reversed(fds):
        try: os.close(fd)
        except OSError: closed=False
    result["allDirectoryFDsClosed"]=closed
    result["durationSeconds"]=time.monotonic()-started
    if not closed: exitcode=1;result["status"]="FAIL_READ_ONLY"
    encoded=json.dumps(result,separators=(",",":"),ensure_ascii=True)+"\n"
    need(len(encoded.encode("ascii"))<=73728,"bounded transport stdout")
    check()
    sys.stdout.write(encoded);sys.stdout.flush()
    check()
    signal.setitimer(signal.ITIMER_REAL,0)
sys.exit(exitcode)
