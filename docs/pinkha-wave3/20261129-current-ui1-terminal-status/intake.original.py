import hashlib, io, json, os, pathlib, shutil, stat, sys, time, traceback, urllib.request, zipfile
ROOT=pathlib.Path("/var/lib/pinkha-any-ui1-ad4-failure-intake-20261129-1")
EXPECTED_BYTES=1590470
EXPECTED_SHA="40f858bdc15b7b834e1854a20f8bc026d58188c5212539924e80298c861b7254"
FLOOR=640*1024**2
RESERVE=128*1024**2
CAP=2*1024**2
OWNED=4*1024**2
INFLATE=8*1024**2
def enc(x): return (json.dumps(x,sort_keys=True,separators=(",",":"))+"\n").encode()
def whole(p):
    a=p.lstat()
    assert stat.S_ISREG(a.st_mode) and not p.is_symlink()
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|getattr(os,"O_NOATIME",0))
    with os.fdopen(fd,"rb") as f: data=f.read()
    b=p.lstat()
    assert a==b
    return data
def put(name,data):
    p=ROOT/name
    fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"wb") as f: f.write(data); f.flush(); os.fsync(f.fileno())
    assert whole(p)==data
    assert sum(x.stat().st_blocks*512 for x in ROOT.iterdir() if x.is_file())<=OWNED
    return {"path":str(p),"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}
started=time.monotonic()
free=shutil.disk_usage("/var/lib").free
print(json.dumps({"phase":"ADMISSION","freeBytes":free,"requiredBytes":FLOOR+RESERVE+OWNED}),flush=True)
assert free>=FLOOR+RESERVE+OWNED
assert not ROOT.exists()
ROOT.mkdir(mode=0o700)
receipt={"schema":"pinkha-original-swift-ui1-provider-file-intake-v1","run":46321639456,"artifact":15334443300,"source":"ad4c12f70bb6305d4482732a674ce799fc7f798c","status":"FAIL","freeBytesBefore":free,"networkReceiveCap":CAP,"inflateCap":INFLATE,"phaseSeconds":45,"ownedAllocationCap":OWNED,"children":0,"downloadOrigin":"exact file returned by the single GitHub artifact download tool","githubArtifactRedownloaded":False}
data=b""
minimum=free
try:
    receipt["executedControl"]=put("intake.original.py",pathlib.Path(__file__).read_bytes())
    assert len(sys.argv)==2
    request=urllib.request.Request(sys.argv[1],headers={"Accept-Encoding":"identity"})
    with urllib.request.urlopen(request,timeout=30) as response:
        assert response.status==200
        if response.headers.get("Content-Length"): assert int(response.headers["Content-Length"])==EXPECTED_BYTES
        receipt["httpStatus"]=response.status
        chunks=[]
        total=0
        while True:
            block=response.read(min(65536,CAP-total+1))
            if not block: break
            total+=len(block)
            assert total<=CAP
            chunks.append(block)
            minimum=min(minimum,shutil.disk_usage(ROOT).free)
            assert minimum>=FLOOR
            assert time.monotonic()-started<=40
        data=b"".join(chunks)
    assert len(data)==EXPECTED_BYTES and hashlib.sha256(data).hexdigest()==EXPECTED_SHA
    receipt["archive"]=put("artifact.original.zip",data)
    rows=[]
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        infos=z.infolist()
        assert len(infos)==202
        assert len({x.filename for x in infos})==len(infos)
        assert sum(x.file_size for x in infos)<=INFLATE
        for x in infos:
            assert not x.is_dir()
            p=pathlib.PurePosixPath(x.filename)
            assert not p.is_absolute() and ".." not in p.parts and "\\" not in x.filename
            value=z.read(x)
            assert len(value)==x.file_size
            rows.append({"path":x.filename,"bytes":len(value),"sha256":hashlib.sha256(value).hexdigest(),"crc32":x.CRC,"externalAttr":x.external_attr})
            assert time.monotonic()-started<=45
        receipt["memberIndex"]=put("members.original.json",enc(rows))
        receipt["memberCount"]=len(rows)
        receipt["wholeInflatedBytes"]=sum(x["bytes"] for x in rows)
        receipt["allCRCAndWholeSHA256Verified"]=True
    receipt["status"]="PASS_ORIGINAL_PROVIDER_ARCHIVE_CUSTODY"
except BaseException as exc:
    receipt["error"]={"type":type(exc).__name__,"message":str(exc).replace(sys.argv[-1],"<provider-file-url>"),"trace":traceback.format_exc().replace(sys.argv[-1],"<provider-file-url>")}
finally:
    receipt["minimumFreeBytes"]=minimum
    receipt["durationSeconds"]=time.monotonic()-started
    receipt["receivedBytes"]=len(data)
    receipt["receivedSHA256"]=hashlib.sha256(data).hexdigest()
    receipt["ownedAllocatedBytesBeforeReceipt"]=sum(p.stat().st_blocks*512 for p in ROOT.iterdir() if p.is_file())
    ref=put("receipt.original.json",enc(receipt))
    print(json.dumps({"receipt":ref,"status":receipt["status"],"error":receipt.get("error"),"memberCount":receipt.get("memberCount"),"inflated":receipt.get("wholeInflatedBytes"),"ownedAllocated":receipt["ownedAllocatedBytesBeforeReceipt"],"minimumFreeBytes":minimum,"children":0}),flush=True)
if receipt["status"]!="PASS_ORIGINAL_PROVIDER_ARCHIVE_CUSTODY": raise SystemExit(1)
