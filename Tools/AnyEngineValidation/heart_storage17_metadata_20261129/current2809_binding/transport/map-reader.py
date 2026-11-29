import os,sys,stat,json,hashlib,base64,gzip
PATH="/var/lib/pinkha-heart-current-storage17-source-20261129-1/oracle-source-map.json"
N=1192919
SHA="83272294f47a7f491ab6e4062c8019c52e559d3486471db1e6f09f1f0b9a3f63"
CHUNK=40000
index=int(sys.argv[1]);assert 0<=index<16
fds=[]
def full(s):return [str(x) for x in [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]]
result={"schema":"pinkha-w1-heart17-original-map-read-chunk-v1","index":index,"targetWrites":0,"children":0}
try:
 fd=os.open("/",os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NOATIME);fds.append(fd)
 parts=PATH.split("/")[1:]
 for i,name in enumerate(parts):
  flags=os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NOATIME
  if i<len(parts)-1:flags|=os.O_DIRECTORY
  fd=os.open(name,flags,dir_fd=fd);fds.append(fd)
 st=os.fstat(fd);before=full(st)
 assert stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size==N
 raw=bytearray()
 while len(raw)<=N:
  part=os.read(fd,min(65536,N+1-len(raw)))
  if not part:break
  raw.extend(part)
 assert len(raw)==N and hashlib.sha256(raw).hexdigest()==SHA
 assert full(os.fstat(fd))==before==full(os.stat(PATH,follow_symlinks=False))
 raw=bytes(raw);gz=gzip.compress(raw,compresslevel=6,mtime=0)
 assert len(gz)<=16*CHUNK and index*CHUNK<len(gz)
 chunk=gz[index*CHUNK:(index+1)*CHUNK]
 result.update({"status":"PASS_EXACT_MAP_CHUNK_ONLY","source":{"path":PATH,"bytes":N,"sha256":SHA,"gitBlob":hashlib.sha1(b"blob "+str(N).encode()+b"\0"+raw).hexdigest(),"metadata11":before},"gzipBytes":len(gz),"gzipSHA256":hashlib.sha256(gz).hexdigest(),"gzipChunks":(len(gz)+CHUNK-1)//CHUNK,"offset":index*CHUNK,"chunkBytes":len(chunk),"chunkSHA256":hashlib.sha256(chunk).hexdigest(),"base64":base64.b64encode(chunk).decode(),"sourcePayloadBytesRead":N,"completeRawMapReturned":False})
finally:
 errors=[]
 for fd in reversed(fds):
  try:os.close(fd)
  except OSError as e:errors.append(str(e))
 result["allOwnedFDsClosed"]=not errors;result["closeErrors"]=errors
 print(json.dumps(result,separators=(",",":")),flush=True)
