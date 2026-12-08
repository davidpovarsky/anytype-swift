import os,json,hashlib,base64,stat,signal,datetime,socket,fcntl,ctypes,tarfile,time,resource
from pathlib import Path
signal.alarm(480)
DEADLINE=time.monotonic()+450
MIB=1024**2
def remaining():assert time.monotonic()<DEADLINE
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04" and os.getuid()==os.geteuid()==501
OUT=Path("/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208")
OLD=Path("/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3")
WORK=Path("/Users/m1/builds/pinkha-next-anytypecore-cohort40-baseline-r3-255b921a")
LEDGER=Path("/Users/m1/.local/state/mac-storage")
ATTEMPT="core40-baseline-r3-20261208"
AGENT="agent-e5f3e53795564c35a8d9e0db3f7368b4"
CONV="conv-255b921ab603498188a57fe1ea49dfdb"
def stable(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns,getattr(s,"st_birthtime",None),getattr(s,"st_flags",None))
def read(p,expected=None):
 p=Path(p);a=p.lstat()
 assert stat.S_ISREG(a.st_mode) and a.st_uid==501 and not p.is_symlink() and p.resolve()==p and a.st_size<=8*1024**2
 b=p.read_bytes();assert stable(a)==stable(p.lstat())
 h=hashlib.sha256(b).hexdigest()
 if expected is not None:assert h==expected,str(p)
 return b,{"path":str(p),"bytes":len(b),"sha256":h,"mode":stat.S_IMODE(a.st_mode)}

libc=ctypes.CDLL("/usr/lib/libSystem.B.dylib",use_errno=True)
libc.listxattr.argtypes=[ctypes.c_char_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_int];libc.listxattr.restype=ctypes.c_ssize_t
libc.getxattr.argtypes=[ctypes.c_char_p,ctypes.c_char_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_uint32,ctypes.c_int];libc.getxattr.restype=ctypes.c_ssize_t
def native_xattrs(path):
    """Original Darwin getter contract, retaining complete raw values."""
    remaining()
    pb=os.fsencode(path);flags=0x0001|0x0020
    count=libc.listxattr(pb,None,0,flags)
    if count<0:
        error=ctypes.get_errno();raise OSError(error,os.strerror(error),str(path))
    if count>MIB:raise RuntimeError("xattr names exceed finite bound")
    if count==0:return {}
    buffer=ctypes.create_string_buffer(count)
    actual=libc.listxattr(pb,buffer,count,flags)
    if actual<0:
        error=ctypes.get_errno();raise OSError(error,os.strerror(error),str(path))
    if actual!=count:raise RuntimeError("xattr name set changed "+str(path))
    names=buffer.raw[:actual].split(b"\0")
    assert names[-1]==b"" and all(names[:-1]) and len(names[:-1])==len(set(names[:-1]))
    result={}
    for name in sorted(names[:-1]):
        remaining()
        n=libc.getxattr(pb,name,None,0,0,flags)
        if n<0:
            error=ctypes.get_errno();raise OSError(error,os.strerror(error),str(path))
        if n>MIB:raise RuntimeError("xattr payload exceeds unchanged finite bound")
        value=ctypes.create_string_buffer(max(n,1))
        got=libc.getxattr(pb,name,value,n,0,flags)
        if got<0:
            error=ctypes.get_errno();raise OSError(error,os.strerror(error),str(path))
        if got!=n:raise RuntimeError("xattr changed "+str(path))
        result[os.fsdecode(name)]=base64.b64encode(value.raw[:n]).decode()
    return result

def stream_hash(p):
 a=p.lstat();assert stat.S_ISREG(a.st_mode) and a.st_uid==501 and not p.is_symlink()
 h=hashlib.sha256();count=0
 with p.open("rb") as f:
  for block in iter(lambda:f.read(MIB),b""):remaining();h.update(block);count+=len(block)
 assert stable(a)==stable(p.lstat()) and count==a.st_size
 return h.hexdigest()

P=Path
sha=stream_hash
def stable_identity(st):
    # A read may update access time; identity/content metadata remains mandatory.
    return (st.st_dev,st.st_ino,st.st_mode,st.st_nlink,st.st_uid,st.st_gid,st.st_size,
            st.st_mtime_ns,st.st_ctime_ns,getattr(st,"st_birthtime",None),getattr(st,"st_flags",None))

def tree(root, include_hash=True, exclude_git=False):
    root=P(root)
    if not os.path.lexists(root):
        return {}
    assert root.is_dir() and not root.is_symlink() and root.resolve()==root
    rows={}
    for directory,dirs,files in os.walk(root,followlinks=False):
        dirs.sort(); files.sort()
        if exclude_git and P(directory)==root:
            dirs[:]=[x for x in dirs if x!=".git"]
            files=[x for x in files if x!=".git"]
        for p in [P(directory),*[P(directory)/x for x in files],
                  *[P(directory)/x for x in dirs if (P(directory)/x).is_symlink()]]:
            remaining()
            assert len(rows)<100000, "Bounded complete node inventory"
            name=p.relative_to(root).as_posix(); st=p.lstat()
            row={"mode":stat.S_IMODE(st.st_mode),"uid":st.st_uid,"gid":st.st_gid,
                 "size":st.st_size,"mtime_ns":st.st_mtime_ns}
            assert st.st_uid==501, "Unexpected owner in private phase"
            if stat.S_ISREG(st.st_mode):
                row["type"]="file"
                if include_hash: row["sha256"]=sha(p)
            elif stat.S_ISDIR(st.st_mode):
                row["type"]="directory"; row["size"]=0
            elif stat.S_ISLNK(st.st_mode):
                row["type"]="symlink"; row["target"]=os.readlink(p)
            else:
                raise AssertionError("Unsupported private tree node: "+str(p))
            assert stable_identity(p.lstat())==stable_identity(st), "Stable tree identity changed while reading: "+str(p)
            rows[name]=row
    return rows

def absent(n,group=False):
 assert type(n) is int and n>1
 try:(os.killpg if group else os.kill)(n,0);return False
 except ProcessLookupError:return True
 except PermissionError:return False

CFG=json.loads('{"allocation":"80ae13a41336a9ae5fa6961c681695da447c34a56e6907329fa941108e704557","archive":{"allMembersReadBack":true,"allOwnedCommandGroupsClosed":true,"archive":"/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/complete-phase.tar.gz","bytes":527172372,"fileBytes":40363097723,"liveTreesStable":true,"manifest":"/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/complete-manifest.json","manifestSHA256":"67e83e61db7c3a74bab08009a00a2a17ca05fe860202e9a9c575689bddf75602","members":8688,"sha256":"e8677fe5822f0619ad06b05118d6bb635c1a4cd7ba8acaa303286152d1fa8c68"},"controller":"6d13c006e56ed30406a62f119f9916a436e6874450d021d6e4a31260204d70b5","expected":{"/Users/m1/.local/state/mac-storage/leases/pinkha-next-anytypecore-cohort40-255b921a-core40-baseline-r3-20261208-supervisor.json":"e72fdf2b19f28354ea57c64cb66e1dc551af751e842edc73d70320d183c91b6e","/Users/m1/.local/state/mac-storage/leases/pinkha-next-anytypecore-cohort40-255b921a-core40-baseline-r3-20261208.json":"a553ab086b03367a1a773e9f89440ea9bb604971cd0b683acb4ff1ed298d65a7","/Users/m1/builds/pinkha-next-anytypecore-cohort40-baseline-r3-255b921a/.anytypecore-cohort40-owner.json":"1438bb2e49ad2892899d526682a7bf76fe44f345bb77d8aaf098dc6c1c771228","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/core40-baseline-r3-20261208-supervisor.json":"65a4d46952fa24639224d1caf401469a5375b42eaae29bb7169a2ec10df0c638","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/before-native-dependencies.json":"3e69b3168ca04f1d81cb2627b0df08eff13096e6c9bd08126b51d5b863525564","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/before-native-pulse-git-tree.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/before-native-pulse-git-tree.stdout":"3a6e107c1ecb87aae627042c30ffba55c78ca11a68149ac23d7281122ee93219","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/before-native-swift-log-git-tree.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/before-native-swift-log-git-tree.stdout":"abf97c3bce8cfd7878f4f839819c422134e5206c5641d3efd6ba79134194fc13","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/before-native-swift-protobuf-git-tree.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/before-native-swift-protobuf-git-tree.stdout":"65074fbdbb80f48458ecda17d6ebd1187e7e795f27e939042b92c337b851209f","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/complete-manifest.json":"67e83e61db7c3a74bab08009a00a2a17ca05fe860202e9a9c575689bddf75602","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/executed-spec.json":"57aabb2479f7d3746c6ac2a216826da12fc6b4c3dc8c293840bbf1535c858dad","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/execution-receipt-before-seal.json":"38ad9a48ae505fc727c7f1106030c54e1b72793175451f2b196126d5c018ebd4","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/native-lease-before-seal.json":"14daf93e2cdb56221260d2bd1f21b9b2ef58ac51305854ba7e7673f2994064d2","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/original-destinations.stderr":"4d11dde6321f6b4c1bede0a9b95ff055728a474872b98ed73ef3647c93312100","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/original-destinations.stdout":"2de05a282f698c54ebc4fb5e7dd832563f9889b25f3defcd7e5d3a77ae8cdc9b","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/original-native40.stderr":"1a35b96248dca7ffa9ac182baded767d9d3525849f3f67415c7f7b2762e7869b","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/original-native40.stdout":"9489ea47efbae39a18dfef0840285b1e9cc67b5ae865368388e9a012cec92d3e","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/original-resolve.stderr":"ea8b7de42aae68585f8164dd077c70ae4f877b3e6a82805753df97a13d40fb0d","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/original-resolve.stdout":"4e37325b6abd004cc814fa608bd8d797b7a66a8dc6fbe19965a05366f17bbe10","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/original-schemes.stderr":"f3db5526afa755b6dda38569ad96e55ff26e27172b5b101ccba5139744cb429f","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/original-schemes.stdout":"37ccb5d450b2de9c85818847eed65ba9633e4a9f8131ff812c4a37632d9c538f","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/original-xcode-help.stderr":"4c0f1d25c362f0cdd828783321605d0d2ced90629fc66560286284b82182dc4b","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/original-xcode-help.stdout":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-1.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-1.stdout":"8b186c203c71d009a2625a32ea0f8b02e94e1146935b7c7cd4db5c81d23a20f2","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-10.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-10.stdout":"4103170411b362ffd4e8e7ca3a7494f8611e4e56e1e09875e8a8a89b681d9985","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-11.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-11.stdout":"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-12.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-12.stdout":"46da89bff03615b6242c9a30442535bfc64579044e4ca58a2943d455d95affbd","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-13.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-13.stdout":"b20b037f96468abd37127adae11558d1c5e137d3ae845af0710cdd22ccce6c4b","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-14.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-14.stdout":"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-15.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-15.stdout":"46da89bff03615b6242c9a30442535bfc64579044e4ca58a2943d455d95affbd","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-16.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-16.stdout":"b20b037f96468abd37127adae11558d1c5e137d3ae845af0710cdd22ccce6c4b","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-17.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-17.stdout":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-18.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-18.stdout":"b7ca60a25aead2844ac66ea25189f3ccbf01c89f102e635015c6a3de3b1237b6","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-19.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-19.stdout":"741e06cd6eb839f1b44b5d5dd352bb2c743b1c869a89d7e553e9f01afa77909e","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-2.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-2.stdout":"c42316e609a7bc837c19fd213e9c8bb81b92613a194f5dab1f8cbc0efabb8f9b","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-20.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-20.stdout":"2ed27c1421e6928dbe13dbfdb5c59e1045b30341fe7ebe05700006bc5ac572c0","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-21.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-21.stdout":"d992c77035a9e0b172a6684e4ed126dc8b18b49eb1d141bfd3a7367d7029b752","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-22.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-22.stdout":"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-23.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-23.stdout":"65d64e0eb42aa6bb704baa26b6dc4d18744ef844ab7fff77ff03c104f012042f","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-24.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-24.stdout":"741e06cd6eb839f1b44b5d5dd352bb2c743b1c869a89d7e553e9f01afa77909e","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-25.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-25.stdout":"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-26.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-26.stdout":"65d64e0eb42aa6bb704baa26b6dc4d18744ef844ab7fff77ff03c104f012042f","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-27.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-27.stdout":"741e06cd6eb839f1b44b5d5dd352bb2c743b1c869a89d7e553e9f01afa77909e","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-28.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-28.stdout":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-29.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-29.stdout":"fe7f84c60c3c716739a959417c2d3aa184241caa640264790c0cb79a042e38d7","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-3.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-3.stdout":"694b44731d0b415c5b11d844151e466d7f5e200a95627efda377f232f1a6ab77","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-30.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-30.stdout":"b543506577c8639549addb4b7101dc78e51e71a3e8a29c536f668ad58714cade","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-31.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-31.stdout":"2ed27c1421e6928dbe13dbfdb5c59e1045b30341fe7ebe05700006bc5ac572c0","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-32.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-32.stdout":"851f2176607445e713035b1b855768f5e577fc53eb5f55d30dec30fef56b7daa","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-33.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-33.stdout":"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-34.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-34.stdout":"bfa038a4f7986e14baf16700e3973f56b9f3a5b0262f93ffc58cf44c39065214","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-35.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-35.stdout":"b543506577c8639549addb4b7101dc78e51e71a3e8a29c536f668ad58714cade","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-36.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-36.stdout":"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-37.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-37.stdout":"bfa038a4f7986e14baf16700e3973f56b9f3a5b0262f93ffc58cf44c39065214","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-38.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-38.stdout":"b543506577c8639549addb4b7101dc78e51e71a3e8a29c536f668ad58714cade","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-39.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-39.stdout":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-4.stderr":"bbc8b176d3c74d4c5a7fd00b40280f98168e116d5272273bfe8e71407625540e","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-4.stdout":"04630ab8fa201f57c63c59730e638135e32584a97e16e004a417eb8ed283dc83","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-40.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-40.stdout":"8b186c203c71d009a2625a32ea0f8b02e94e1146935b7c7cd4db5c81d23a20f2","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-41.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-41.stdout":"c42316e609a7bc837c19fd213e9c8bb81b92613a194f5dab1f8cbc0efabb8f9b","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-5.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-5.stdout":"98ec1edfdd0153a7f67baccc3fc2481b06de7a75d245263efaab2412ee753e57","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-6.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-6.stdout":"7da0fd6d11521838939c36a6c45bfaeb893ecd0f8db281f9093f2c93af465ed1","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-7.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-7.stdout":"dbff78486effba1dbfef4f5d83b764285cf9f7e2853e860c3a1892a22b7831e5","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-8.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-8.stdout":"b20b037f96468abd37127adae11558d1c5e137d3ae845af0710cdd22ccce6c4b","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-9.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/read-9.stdout":"2ed27c1421e6928dbe13dbfdb5c59e1045b30341fe7ebe05700006bc5ac572c0","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/receipt.json":"206085bc4e8fdabd9b278c9eac3d3b58488fd93ac0d2e4c66ae8bf7efc141dc8","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/resolved-pin-before.json":"3ba05b12393f99cb016e4c801af27d62acf47466d977caf3e8417d43ec54ad28","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/resolver-outputs-before.json":"dfe406bb5a237902671f1c6246cd55c4fae3bcc56d67de186c1d0493d06dc456","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/root-allocation.json":"80ae13a41336a9ae5fa6961c681695da447c34a56e6907329fa941108e704557","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/seal-readback.json":"355cc311ce66f78e3c3d70da80eedc7bf69a187626e06b1407605f28fa41f69d","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/source-after-final.json":"d03c84e3c44e1b17e8c00f95e81cf15b9f89888e34347e07ed3efec56d739a34","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/source-before.json":"d03c84e3c44e1b17e8c00f95e81cf15b9f89888e34347e07ed3efec56d739a34","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/evidence/core40-baseline-r3-20261208/workspace-owner-before-seal.json":"7356b963b04bb2e0dc771f72a5debf88d5113ac6aade9a8d3f0bb8b8066de21b","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/native-spec.json":"57aabb2479f7d3746c6ac2a216826da12fc6b4c3dc8c293840bbf1535c858dad","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/remote_supervisor.py":"7205c1a073db9792fdd8276da0a792b714a09b1024add10d4b6021647690b792","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/root-allocation.json":"80ae13a41336a9ae5fa6961c681695da447c34a56e6907329fa941108e704557","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3/run_original_anytypecore_cohort.py":"6d13c006e56ed30406a62f119f9916a436e6874450d021d6e4a31260204d70b5"},"labels":["read-1","read-2","read-3","read-4","read-5","read-6","original-xcode-help","original-resolve","read-7","read-8","read-9","read-10","read-11","read-12","read-13","read-14","read-15","read-16","read-17","before-native-pulse-git-tree","read-18","read-19","read-20","read-21","read-22","read-23","read-24","read-25","read-26","read-27","read-28","before-native-swift-log-git-tree","read-29","read-30","read-31","read-32","read-33","read-34","read-35","read-36","read-37","read-38","read-39","before-native-swift-protobuf-git-tree","original-schemes","original-destinations","read-40","read-41","original-native40"],"processPIDs":[75068,75075,75076,75077,75078,75079,75080,75081,75083,75086,75242,75243,75244,75245,75246,75247,75248,75249,75250,75251,75252,75253,75254,75255,75256,75257,75258,75259,75260,75261,75262,75263,75264,75265,75266,75268,75269,75270,75271,75272,75274,75275,75276,75277,75278,75279,75281,75283,75287,75288,75293],"readerPID":95090,"source":"b766e38a3f84b359d59e992eb513fbce54ee0e54","spec":"57aabb2479f7d3746c6ac2a216826da12fc6b4c3dc8c293840bbf1535c858dad"}')

# This reader is bound to the actual ended native-command sampler failure.
# It changes no remote source, cache, receipt, lease, archive, or owner record.
originals=[]
for path,h in CFG["expected"].items():
    b,row=read(path,h); originals.append(row)
r=json.loads(read(OUT/"receipt.json",CFG["expected"][str(OUT/"receipt.json")])[0])
s=json.loads(read(OLD/(ATTEMPT+"-supervisor.json"),CFG["expected"][str(OLD/(ATTEMPT+"-supervisor.json"))])[0])
lp=LEDGER/"leases"/("pinkha-next-anytypecore-cohort40-255b921a-"+ATTEMPT+".json")
sp=LEDGER/"leases"/("pinkha-next-anytypecore-cohort40-255b921a-"+ATTEMPT+"-supervisor.json")
l=json.loads(read(lp,CFG["expected"][str(lp)])[0])
sl=json.loads(read(sp,CFG["expected"][str(sp)])[0])
assert r["agent_id"]==s["agent_id"]==l["agent_id"]==sl["agent_id"]==AGENT
assert r["conversation_id"]==s["conversation_id"]==l["conversation_id"]==sl["conversation_id"]==CONV
assert r["attempt"]==s["attempt"]==sl["attempt"]==ATTEMPT
assert r["source"]==l["source"]==s["source_sha"]==sl["source_head"]==CFG["source"]
assert r["controllerSHA256"]==l["controllerSHA256"]==s["controller_sha256"]==sl["controller_sha256"]==CFG["controller"]
assert r["specSHA256"]==l["specSHA256"]==s["source_spec_sha256"]==sl["source_spec_sha256"]==CFG["spec"]
assert r["allocationSHA256"]==s["allocation_plan_sha256"]==sl["allocation_plan_sha256"]==CFG["allocation"]
assert r["status"]=="ACTUAL_PHASE_FAILURE_RETAINED" and r["exit"]==1
assert r["resolveDispatched"] is True and r["resolveExit"]==0
assert r["nativeDispatched"] is True and r.get("nativeExit")==-15
assert r["tests_run"] is None and r.get("actualCases") is None and r["nativeAcceptance"] is False
assert r["sourceStable"] is True and r["sourceBefore"]==r["sourceAfter"]
assert r["custodyComplete"] is True and r["completeCustody"]==CFG["archive"]
assert r["cacheReuseSafe"] is False and r["pendingCandidateAuthorized"] is False
assert r["innerChildrenClosed"] is True and r["allActualChildrenClosed"] is True and r["closure_pending"] is False
assert not any(r.get(k) for k in ("cleanupErrors","custodyError","terminalWriteError","finalEvidenceError"))
assert r["error"]["type"]=="FileNotFoundError" and "allocated_owned_bytes" in r["traceback"]
assert str(WORK/"cache/derived-data/ModuleCache.noindex/RG1VYQVYZSI/ObjectiveC-1G8H182PQX3QE-035daf0a.pcm.tmp") in r["traceback"]
assert s["allOriginalProcessesClosed"] is True and s["exitCode"]==1
assert s["status"]=="ORIGINAL_RESULT_RETAINED_ALL_OWNED_CLOSED" and s["launchIdentityUnknown"] is False
assert s["controllerForceKilled"] is False and s["nonzeroGroupSignals"] is False and not s["outputCloseErrors"]
assert s["controllerPID"]==s["controllerPGID"]==r["controller_pid"]==r["controller_pgid"]==75075
assert s["wrapperPID"]==s["wrapperPGID"]==75068
for lease in (l,sl):
    assert lease["state"]=="finished" and lease["closure_pending"] is False and lease["closure_state"]=="verified"
assert l["pid"]==l["pgid"]==75075 and sl["pid"]==sl["pgid"]==75068
assert l["workspace"]==str(WORK) and sl["workspace"]==str(OLD)
assert l["exit"]==sl["exit_code"]==1 and l["cache_reuse_safe"] is False
assert r["finishedLeaseSHA256"]==CFG["expected"][str(lp)]
owner_path=WORK/".anytypecore-cohort40-owner.json"
owner=json.loads(read(owner_path,CFG["expected"][str(owner_path)])[0])
assert owner["agent_id"]==AGENT and owner["conversation_id"]==CONV and owner["attempt"]==ATTEMPT
assert owner["source"]==CFG["source"] and owner["cacheReuseSafe"] is False and owner["phaseFinished"] is True
assert r["terminalWorkspaceOwnerSHA256"]==CFG["expected"][str(owner_path)]
labels=CFG["labels"]
assert [x["label"] for x in r["commands"]]==labels and len(r["actualChildClosure"])==49
pairs=[("actual-supervisor",75068,75068),("actual-controller",75075,75075)]
for x in r["commands"]:
    assert x["parentReaped"] and x["signalAuthorityRetired"] and x["closureVerified"]
    assert x["pidAbsent"] and x["groupAbsent"] and not x.get("launchIdentityUnknown")
    assert not x["outputCloseErrors"]
    pairs.append((x["label"],x["pid"],x["pgid"]))
assert [x[1] for x in pairs]==CFG["processPIDs"]
native=r["commands"][-1]
assert native["interruption"]==r["error"] and native["cleanup"]["signals"]==[15]
assert native["cleanup"]["exit"]==native["exit"]==-15
assert l["owned_children"]==[{"phase":x["label"],"pid":x["pid"],"pgid":x["pgid"]} for x in r["commands"][-len(l["owned_children"]):]]
assert l["phase"]==l["owned_children"][-1]["phase"]=="original-native40"
pairs.append(("prior-raw-reader",CFG["readerPID"],CFG["readerPID"]))
observations=[{"label":label,"pid":pid,"pgid":pgid,"pidAbsent":absent(pid),"groupAbsent":absent(pgid,True),"signalsSent":False} for label,pid,pgid in pairs]
assert len(observations)==52 and all(x["pidAbsent"] and x["groupAbsent"] for x in observations)
locks=[]
for name in ("pinkha-anytypecore-cohort40-255b921a-workspace.lock","pinkha-anytypecore-cohort40-255b921a-private-cache.lock","pinkha-anytypecore-cohort40-255b921a-native.lock"):
    path=LEDGER/"locks"/name;fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    try:
        st=os.fstat(fd);assert stat.S_ISREG(st.st_mode) and st.st_uid==501
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        locks.append({"path":str(path),"free":True,"noCreateOrWrite":True})
    finally:os.close(fd)
b,mrow=read(OUT/"complete-manifest.json",CFG["archive"]["manifestSHA256"])
manifest=json.loads(b)
assert manifest["schema"]=="pinkha.anytypecore-cohort40-complete-native-custody/1"
assert manifest["attempt"]==ATTEMPT and manifest["source"]==CFG["source"]
assert manifest["controllerSHA256"]==CFG["controller"] and manifest["specSHA256"]==CFG["spec"]
assert manifest["members"]==8688 and manifest["actualCases"] is None
assert manifest["nativeDispatched"] is True and manifest["nativeExit"]==-15
assert manifest["sourceDirectoryPresent"] and manifest["cacheDirectoryPresent"] and manifest["originalSource72Materialized"]
assert manifest["metadataRestoreQualification"] is False
ROOTS={"original-source":WORK/"source","original-private-cache":WORK/"cache","frozen-controls":OLD/"inputs","raw-evidence":OUT}
assert set(manifest["trees"])==set(ROOTS) and manifest["retainedRoots"]==sorted(ROOTS)
assert {k:len(v) for k,v in manifest["trees"].items()}=={"original-source":110,"original-private-cache":8444,"frozen-controls":17,"raw-evidence":117}
rows={}
for prefix,entries in manifest["trees"].items():
    for name,row in entries.items():
        assert name=="." or (not Path(name).is_absolute() and ".." not in Path(name).parts)
        key=prefix if name=="." else prefix+"/"+name
        assert key not in rows;rows[key]=row
assert len(rows)==8688
archive=OUT/"complete-phase.tar.gz"
assert str(archive)==CFG["archive"]["archive"] and archive.resolve()==archive
assert archive.stat().st_size==527172372 and stream_hash(archive)==CFG["archive"]["sha256"]
seen=set();total=0
with tarfile.open(archive,"r|gz") as tf:
    for member in tf:
        remaining();assert member.name in rows and member.name not in seen
        seen.add(member.name);row=rows[member.name]
        assert (member.mode,member.uid,member.gid)==(row["mode"],row["uid"],row["gid"])
        assert member.pax_headers["mtime"]==str(row["mtime_ns"]//1000000000)+"."+str(row["mtime_ns"]%1000000000).zfill(9)
        if row["type"]=="directory":assert member.isdir()
        elif row["type"]=="symlink":assert member.issym() and member.linkname==row["target"]
        else:
            assert row["type"]=="file" and member.isfile() and member.size==row["size"]
            h=hashlib.sha256();count=0
            with tf.extractfile(member) as f:
                for block in iter(lambda:f.read(MIB),b""):
                    remaining();h.update(block);count+=len(block)
            assert count==row["size"] and h.hexdigest()==row["sha256"];total+=count
assert seen==set(rows) and total==40363097723==CFG["archive"]["fileBytes"]
# Match the actual producer's four-root manifest contract, including its four
# excluded terminal outputs. Only the archived raw root's mtime is historical.
current_roots={}
for prefix,path in ROOTS.items():
    assert path.is_dir() and not path.is_symlink() and path.resolve()==path
    current=tree(path)
    if prefix=="raw-evidence":
        current={k:v for k,v in current.items() if k not in ("receipt.json","complete-manifest.json","complete-phase.tar.gz","seal-readback.json")}
        assert set(current)==set(manifest["trees"][prefix])
        for name,row in manifest["trees"][prefix].items():
            if name==".":
                assert {k:v for k,v in current[name].items() if k!="mtime_ns"}=={k:v for k,v in row.items() if k!="mtime_ns"}
            else:assert current[name]==row
    else:assert current==manifest["trees"][prefix]
    current_roots[prefix]=current
spec=json.loads(read(OLD/"native-spec.json",CFG["spec"])[0])
assert spec["attempt"]==ATTEMPT and spec["source"]==CFG["source"] and spec["cohort"]=="baseline"
inputs=[]
for row in spec["inputs"]:
    name=row["path"];assert not Path(name).is_absolute() and ".." not in Path(name).parts
    b,item=read(OLD/"inputs"/name,row["sha256"]);assert len(b)==row["bytes"] and row["mode"]=="100644"
    inputs.append(item)
assert len(inputs)==15 and sum(x["bytes"] for x in inputs)==722766
pm=json.loads(read(OLD/"inputs/original-package-inputs.json","2e97c6a08e0972403c8235dddea36965a05573b8d55125c1f6ad09665917a397")[0])
assert pm["baseline"]==CFG["source"] and pm["originalFileCount"]==68 and pm["phaseFileCount"]==72
assert len(pm["baselineFiles"])==72 and len(pm["expectedCases"])==40
package=[]
for name,row in sorted(pm["baselineFiles"].items()):
    assert name.startswith(("Modules/AnytypeCore/","Modules/Logger/","Modules/AppTarget/"))
    assert row["gitMode"]=="100644"
    b,item=read(WORK/"source"/name,row["sha256"])
    assert len(b)==row["bytes"] and hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()==row["gitBlob"]
    package.append(item)
assert len(package)==72 and sum(x["bytes"] for x in package)==188829
# Complete current control/raw evidence and the terminal owner/two leases live
# outside parts of the original archive. Capture their full bytes separately.
control_before=tree(OLD)
captured={};raw_bytes=0
for name,row in sorted(control_before.items()):
    if row["type"]!="file" or OLD/name==archive:continue
    b,item=read(OLD/name,row["sha256"]);raw_bytes+=len(b);assert raw_bytes<=12*MIB
    item["base64"]=base64.b64encode(b).decode();captured[str(OLD/name)]=item
for path in (owner_path,lp,sp):
    b,item=read(path,CFG["expected"][str(path)])
    raw_bytes+=len(b);assert raw_bytes<=12*MIB
    item["base64"]=base64.b64encode(b).decode();captured[str(path)]=item
for path,h in CFG["expected"].items():read(path,h)
assert tree(OLD)==control_before
for prefix,path in ROOTS.items():
    current=tree(path)
    if prefix=="raw-evidence":
        current={k:v for k,v in current.items() if k not in ("receipt.json","complete-manifest.json","complete-phase.tar.gz","seal-readback.json")}
    assert current==current_roots[prefix]
assert all(absent(pid) and absent(pgid,True) for _,pid,pgid in pairs)
summary={
 "schema":"pinkha.anytypecore-cohort40-complete-failure-independent-closure/1",
 "atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "readerPID":os.getpid(),"readerPGID":os.getpgrp(),
 "actualResolveExit":0,"actualNativeDispatched":True,"actualNativeExit":-15,
 "actualTests":None,"actualCases":None,"nativeAcceptance":False,"cacheReuseAuthorized":False,
 "custodyPass":True,"archive":CFG["archive"],"logicalFileBytes":total,
 "all8688MembersIndependentlyReadAndMatched":True,"all8688ManifestNodesCurrentlyExact":True,
 "archivedRawRootMtimeIsHistorical":True,"completeCurrentControlRows":control_before,
 "currentManifestRoots":current_roots,"rawFiles":captured,"rawCapturedBytes":raw_bytes,
 "originalBindings":originals,"original72Files":package,"declared15Inputs":inputs,
 "observations":observations,"locks":locks,
 "originalRawResultAndLeasesUnchanged":True,"allCurrentOriginalIdentitiesAbsent":True,
 "noSourceOrLeaseWrites":True,"nativeInvocations":0,"nonzeroSignalsSent":False,
 "archiveCopiedToGCP":False,"metadataRestorationQualified":False,
 "resourceReleaseRequiresRootDisposition":True,
 "originalControllerSHA256":CFG["controller"],"originalSpecSHA256":CFG["spec"]}
payload=json.dumps(summary,sort_keys=True)
assert len(payload.encode())<=32*MIB
assert int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)<=232*MIB
print(payload,flush=True)
