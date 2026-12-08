import os,json,hashlib,base64,stat,signal,datetime,socket,fcntl,ctypes,tarfile,time,resource
from pathlib import Path
signal.alarm(480)
DEADLINE=time.monotonic()+450
MIB=1024**2
def remaining():assert time.monotonic()<DEADLINE
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04" and os.getuid()==os.geteuid()==501
OUT=Path("/Users/m1/builds/pinkha-next-atomic-storage-controls-r6-controller-identity-255b921a-f4487ab8/native-candidate-r6-controller-identity/evidence/candidate-r6-controller-identity-20261208-f4487ab8")
OLD=Path("/Users/m1/builds/pinkha-next-atomic-storage-controls-r6-controller-identity-255b921a-f4487ab8/native-candidate-r6-controller-identity")
WORK=Path("/Users/m1/builds/pinkha-next-atomic-storage-candidate-r6-controller-identity-255b921a-f4487ab8")
LEDGER=Path("/Users/m1/.local/state/mac-storage")
ATTEMPT="candidate-r6-controller-identity-20261208-f4487ab8"
AGENT="agent-8af61d3d52e94198b2d2a0e250635bbb"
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

CFG=json.loads('{"actualCasesSHA256":"dc691ab31e111cd36e5fe6a1a44ded5aecd42fb763bcf5abe809b18489d8aeba","additionalExpectedBodies":[{"basis":"Exact executed original candidate controller payload and sealed manifest; no prior raw capture","bytes":85609,"path":"/Users/m1/builds/pinkha-next-atomic-storage-controls-r6-controller-identity-255b921a-f4487ab8/native-candidate-r6-controller-identity/evidence/candidate-r6-controller-identity-20261208-f4487ab8/executed-controller.py","previousPhysicalBodyCaptured":false,"sha256":"c360d78d3b958bda9d36c5257fd76d6606b236959380b3c460ecfabbcb2a029f"},{"basis":"Expected body evaluated from the exact original terminal print expression and complete actual 7e683e5d native receipt; not a prior physical log observation","bytes":442,"path":"/Users/m1/builds/pinkha-next-atomic-storage-controls-r6-controller-identity-255b921a-f4487ab8/native-candidate-r6-controller-identity/candidate-r6-controller-identity-20261208-f4487ab8-supervisor.stdout","previousPhysicalBodyCaptured":false,"sha256":"357a9886cad669898b779a8c9a8f217407d24b86926089e9a696616438163c60"},{"basis":"Expected empty original controller stderr from its complete successful terminal path and actual receipt; not a prior physical observation","bytes":0,"path":"/Users/m1/builds/pinkha-next-atomic-storage-controls-r6-controller-identity-255b921a-f4487ab8/native-candidate-r6-controller-identity/candidate-r6-controller-identity-20261208-f4487ab8-supervisor.stderr","previousPhysicalBodyCaptured":false,"sha256":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"}],"additionalPhysicalPaths":["/Users/m1/builds/pinkha-next-atomic-storage-controls-r6-controller-identity-255b921a-f4487ab8/native-candidate-r6-controller-identity/evidence/candidate-r6-controller-identity-20261208-f4487ab8/executed-controller.py","/Users/m1/builds/pinkha-next-atomic-storage-controls-r6-controller-identity-255b921a-f4487ab8/native-candidate-r6-controller-identity/candidate-r6-controller-identity-20261208-f4487ab8-supervisor.stdout","/Users/m1/builds/pinkha-next-atomic-storage-controls-r6-controller-identity-255b921a-f4487ab8/native-candidate-r6-controller-identity/candidate-r6-controller-identity-20261208-f4487ab8-supervisor.stderr"],"allocation":"6d61a009b85ab3e74246c867753e080084e4ad1d8856f19e8347d9df11a2c335","archive":{"allMembersReadBack":true,"allOwnedCommandGroupsClosed":true,"archive":"/Users/m1/builds/pinkha-next-atomic-storage-controls-r6-controller-identity-255b921a-f4487ab8/native-candidate-r6-controller-identity/evidence/candidate-r6-controller-identity-20261208-f4487ab8/complete-phase.tar.gz","bytes":423025682,"fileBytes":815819302,"liveTreesStable":true,"manifest":"/Users/m1/builds/pinkha-next-atomic-storage-controls-r6-controller-identity-255b921a-f4487ab8/native-candidate-r6-controller-identity/evidence/candidate-r6-controller-identity-20261208-f4487ab8/complete-manifest.json","manifestSHA256":"406731dd049068e54cc827a02249619f8a0758b34c1482cbc86901c4e91d06b3","members":9949,"sha256":"790ec510e77cf1dcdddeb11b86b0a72ecc30bfa56bfec15e54e2084ecbe2fcb1"},"bindings":[[3,"pinkha-next-atomic-storage-255b921a-candidate-r6-controller-identity-20261208-f4487ab8-supervisor.json",1400,"b20090bb6b9aeff81553cf1a5dc9d05e59f150ad6e3e28d49b2ac3dcbd5c31e7",[420,501,20,1796719012902286656],"retainedRaw"],[3,"pinkha-next-atomic-storage-255b921a-candidate-r6-controller-identity-20261208-f4487ab8.json",59269,"d13f58eb53f0db150faa44e01f923e2dae8e306ef3b2aec5a45048a462588629",[420,501,20,1796719012771002219],"retainedRaw"],[2,".atomic-storage-owner.json",1454,"bb80be690fa3dd326f82bd9c43e32426d2464cb22adc192619890b802b8f6f60",[420,501,20,1796719012771620342],"retainedRaw"],[1,"candidate-r6-controller-identity-20261208-f4487ab8-supervisor.json",21759,"3c0f51cefa6f01e10af463ca29eb50a1bc8f6785c47b845b305ed4bb217fc07a",[420,501,20,1796719012903286612],"retainedRaw"],[0,"actual-cases.json",16071,"2d6ac66612c7b9aed043a66107f8e72e73e6981bd9dee0608a5f9bcda27f05cf",[420,501,20,1796718973264154752],"retainedRaw"],[0,"after-native-dependencies.json",551764,"1fb8842102dee232dd25405a8d5568348ad0e0785bb02fccd8e10be1d6270f84",[420,501,20,1796718992624424150],"retainedRaw"],[0,"after-native-pulse-git-tree.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718979241403336],"retainedRaw"],[0,"after-native-pulse-git-tree.stdout",27691,"3a6e107c1ecb87aae627042c30ffba55c78ca11a68149ac23d7281122ee93219",[420,501,20,1796718979269983925],"retainedRaw"],[0,"after-native-swift-log-git-tree.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718985691676102],"retainedRaw"],[0,"after-native-swift-log-git-tree.stdout",2988,"abf97c3bce8cfd7878f4f839819c422134e5206c5641d3efd6ba79134194fc13",[420,501,20,1796718985720744315],"retainedRaw"],[0,"after-native-swift-protobuf-git-tree.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718992054246063],"retainedRaw"],[0,"after-native-swift-protobuf-git-tree.stdout",82315,"65074fbdbb80f48458ecda17d6ebd1187e7e795f27e939042b92c337b851209f",[420,501,20,1796718992085000272],"retainedRaw"],[0,"before-native-dependencies.json",551764,"1fb8842102dee232dd25405a8d5568348ad0e0785bb02fccd8e10be1d6270f84",[420,501,20,1796718905197915827],"retainedRaw"],[0,"before-native-pulse-git-tree.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718900207512289],"retainedRaw"],[0,"before-native-pulse-git-tree.stdout",27691,"3a6e107c1ecb87aae627042c30ffba55c78ca11a68149ac23d7281122ee93219",[420,501,20,1796718900235814254],"retainedRaw"],[0,"before-native-swift-log-git-tree.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718902495573866],"retainedRaw"],[0,"before-native-swift-log-git-tree.stdout",2988,"abf97c3bce8cfd7878f4f839819c422134e5206c5641d3efd6ba79134194fc13",[420,501,20,1796718902522924417],"retainedRaw"],[0,"before-native-swift-protobuf-git-tree.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718904864492684],"retainedRaw"],[0,"before-native-swift-protobuf-git-tree.stdout",82315,"65074fbdbb80f48458ecda17d6ebd1187e7e795f27e939042b92c337b851209f",[420,501,20,1796718904892766691],"retainedRaw"],[0,"complete-manifest.json",3281763,"406731dd049068e54cc827a02249619f8a0758b34c1482cbc86901c4e91d06b3",[420,501,20,1796718993858387571],"retainedRaw"],[0,"executed-spec.json",10614,"3cb14a66c63708eafbd926c83e2199684772a9a143867ee290dc9bf8b55b6e0e",[420,501,20,1796718879822064655],"retainedRaw"],[0,"execution-receipt-before-seal.json",4483143,"cedceacf4e5e7eac3046a59c346db7c833f4bbbcafa39cb29ddaa0c10ec9d319",[420,501,20,1796718992889660517],"retainedRaw"],[0,"native-lease-before-seal.json",8046,"18b898ab785b9ad9fd7cfd3e02b6fc5b366d62dd6ade1f4163645098430743e0",[420,501,20,1796718992895584543],"retainedRaw"],[0,"original-destinations.stderr",146,"3f3fa77d83ea24e08dd50d67f148935edb55032e21699baa342de417a2bb2853",[420,501,20,1796718907965864692],"retainedRaw"],[0,"original-destinations.stdout",6621,"3cb31536ef35808374cea10d6285d6d8ca317ba4daf675754280a7505f48d7ce",[420,501,20,1796718908063720263],"retainedRaw"],[0,"original-native10.stderr",1204,"49e0d6544f87badf5e1b722876510b531b0009b7dc03a136d7006bbc7ae64f36",[420,501,20,1796718971056237666],"retainedRaw"],[0,"original-native10.stdout",681695,"b92a8679d1b15094b4a5331c00f6e86ff3f3ef5ef092ebcbd2d7728c254a17ef",[420,501,20,1796718971261807570],"retainedRaw"],[0,"original-resolve.stderr",146,"c9c2ca638591f4b35749733a5c62c3927ee8849c83f4c2b34d8f4a7fdafbe887",[420,501,20,1796718897796125418],"retainedRaw"],[0,"original-resolve.stdout",1794,"ad0a8010b6af938d0d623a9720fc709022eb1d53b88cbafdd0f884db906240ce",[420,501,20,1796718897871329007],"retainedRaw"],[0,"original-schemes.stderr",146,"437f04183fa30244df112b960bf9f7d55b4c49dbba6597ffa49f7757284cd48e",[420,501,20,1796718906509898662],"retainedRaw"],[0,"original-schemes.stdout",98,"37ccb5d450b2de9c85818847eed65ba9633e4a9f8131ff812c4a37632d9c538f",[420,501,20,1796718906593041146],"retainedRaw"],[0,"original-xcode-help.stderr",24847,"4c0f1d25c362f0cdd828783321605d0d2ced90629fc66560286284b82182dc4b",[420,501,20,1796718881693092316],"retainedRaw"],[0,"original-xcode-help.stdout",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718881222557628],"retainedRaw"],[0,"read-1.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718879852837072],"retainedRaw"],[0,"read-1.stdout",110,"4585ab9bab68bf96d33159b6d82d395cf0020b52dbb61845630e37c79928015f",[420,501,20,1796718879870906357],"retainedRaw"],[0,"read-10.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718898718346472],"retainedRaw"],[0,"read-10.stdout",145,"3db639ca9141c8ed37426963f2e28dece7f4d1d16552e1abf3d16e2cc4605443",[420,501,20,1796718898744388527],"retainedRaw"],[0,"read-11.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718898921417216],"retainedRaw"],[0,"read-11.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796718898947617020],"retainedRaw"],[0,"read-12.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718899097277784],"retainedRaw"],[0,"read-12.stdout",30,"46da89bff03615b6242c9a30442535bfc64579044e4ca58a2943d455d95affbd",[420,501,20,1796718899123800046],"retainedRaw"],[0,"read-13.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718899266625619],"retainedRaw"],[0,"read-13.stdout",41,"b20b037f96468abd37127adae11558d1c5e137d3ae845af0710cdd22ccce6c4b",[420,501,20,1796718899295869498],"retainedRaw"],[0,"read-14.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718899476781426],"retainedRaw"],[0,"read-14.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796718899503618729],"retainedRaw"],[0,"read-15.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718899651610621],"retainedRaw"],[0,"read-15.stdout",30,"46da89bff03615b6242c9a30442535bfc64579044e4ca58a2943d455d95affbd",[420,501,20,1796718899678173466],"retainedRaw"],[0,"read-16.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718899826968690],"retainedRaw"],[0,"read-16.stdout",41,"b20b037f96468abd37127adae11558d1c5e137d3ae845af0710cdd22ccce6c4b",[420,501,20,1796718899853869325],"retainedRaw"],[0,"read-17.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718900035080545],"retainedRaw"],[0,"read-17.stdout",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718900035031837],"retainedRaw"],[0,"read-18.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718900414128815],"retainedRaw"],[0,"read-18.stdout",41,"b7ca60a25aead2844ac66ea25189f3ccbf01c89f102e635015c6a3de3b1237b6",[420,501,20,1796718900441237991],"retainedRaw"],[0,"read-19.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718900618336264],"retainedRaw"],[0,"read-19.stdout",41,"741e06cd6eb839f1b44b5d5dd352bb2c743b1c869a89d7e553e9f01afa77909e",[420,501,20,1796718900646154897],"retainedRaw"],[0,"read-2.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718879960568448],"retainedRaw"],[0,"read-2.stdout",12,"c42316e609a7bc837c19fd213e9c8bb81b92613a194f5dab1f8cbc0efabb8f9b",[420,501,20,1796718879978201651],"retainedRaw"],[0,"read-20.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718900798156570],"retainedRaw"],[0,"read-20.stdout",6,"2ed27c1421e6928dbe13dbfdb5c59e1045b30341fe7ebe05700006bc5ac572c0",[420,501,20,1796718900824521290],"retainedRaw"],[0,"read-21.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718900978674458],"retainedRaw"],[0,"read-21.stdout",149,"5d3a1a0b0e4b7fa4edbfdde2c8937b4c2a99a85ac5830a4c1afe9bc5426a1d64",[420,501,20,1796718901006930881],"retainedRaw"],[0,"read-22.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718901199284155],"retainedRaw"],[0,"read-22.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796718901226574748],"retainedRaw"],[0,"read-23.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718901383484241],"retainedRaw"],[0,"read-23.stdout",35,"65d64e0eb42aa6bb704baa26b6dc4d18744ef844ab7fff77ff03c104f012042f",[420,501,20,1796718901410070253],"retainedRaw"],[0,"read-24.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718901564801169],"retainedRaw"],[0,"read-24.stdout",41,"741e06cd6eb839f1b44b5d5dd352bb2c743b1c869a89d7e553e9f01afa77909e",[420,501,20,1796718901593200550],"retainedRaw"],[0,"read-25.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718901773242106],"retainedRaw"],[0,"read-25.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796718901800211950],"retainedRaw"],[0,"read-26.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718901943896229],"retainedRaw"],[0,"read-26.stdout",35,"65d64e0eb42aa6bb704baa26b6dc4d18744ef844ab7fff77ff03c104f012042f",[420,501,20,1796718901969783451],"retainedRaw"],[0,"read-27.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718902116089140],"retainedRaw"],[0,"read-27.stdout",41,"741e06cd6eb839f1b44b5d5dd352bb2c743b1c869a89d7e553e9f01afa77909e",[420,501,20,1796718902143168400],"retainedRaw"],[0,"read-28.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718902321804960],"retainedRaw"],[0,"read-28.stdout",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718902321761877],"retainedRaw"],[0,"read-29.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718902671999223],"retainedRaw"],[0,"read-29.stdout",41,"fe7f84c60c3c716739a959417c2d3aa184241caa640264790c0cb79a042e38d7",[420,501,20,1796718902698196486],"retainedRaw"],[0,"read-3.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718880270822737],"retainedRaw"],[0,"read-3.stdout",33,"694b44731d0b415c5b11d844151e466d7f5e200a95627efda377f232f1a6ab77",[420,501,20,1796718880341723296],"retainedRaw"],[0,"read-30.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718902875459341],"retainedRaw"],[0,"read-30.stdout",41,"b543506577c8639549addb4b7101dc78e51e71a3e8a29c536f668ad58714cade",[420,501,20,1796718902902828226],"retainedRaw"],[0,"read-31.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718903050562036],"retainedRaw"],[0,"read-31.stdout",6,"2ed27c1421e6928dbe13dbfdb5c59e1045b30341fe7ebe05700006bc5ac572c0",[420,501,20,1796718903076723299],"retainedRaw"],[0,"read-32.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718903239139860],"retainedRaw"],[0,"read-32.stdout",154,"f41267ca23812e35906b65e8e0b21c8b9fee2f248b5b88fe0514a2a477cf92c7",[420,501,20,1796718903265247249],"retainedRaw"],[0,"read-33.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718903448033172],"retainedRaw"],[0,"read-33.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796718903474359976],"retainedRaw"],[0,"read-34.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718903620781372],"retainedRaw"],[0,"read-34.stdout",40,"bfa038a4f7986e14baf16700e3973f56b9f3a5b0262f93ffc58cf44c39065214",[420,501,20,1796718903647492425],"retainedRaw"],[0,"read-35.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718903797676520],"retainedRaw"],[0,"read-35.stdout",41,"b543506577c8639549addb4b7101dc78e51e71a3e8a29c536f668ad58714cade",[420,501,20,1796718903824391156],"retainedRaw"],[0,"read-36.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718904006523248],"retainedRaw"],[0,"read-36.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796718904033252676],"retainedRaw"],[0,"read-37.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718904176748956],"retainedRaw"],[0,"read-37.stdout",40,"bfa038a4f7986e14baf16700e3973f56b9f3a5b0262f93ffc58cf44c39065214",[420,501,20,1796718904203201843],"retainedRaw"],[0,"read-38.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718904349428824],"retainedRaw"],[0,"read-38.stdout",41,"b543506577c8639549addb4b7101dc78e51e71a3e8a29c536f668ad58714cade",[420,501,20,1796718904376307543],"retainedRaw"],[0,"read-39.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718904553917105],"retainedRaw"],[0,"read-39.stdout",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718904553876272],"retainedRaw"],[0,"read-4.stderr",30,"bbc8b176d3c74d4c5a7fd00b40280f98168e116d5272273bfe8e71407625540e",[420,501,20,1796718880677078224],"retainedRaw"],[0,"read-4.stdout",98,"04630ab8fa201f57c63c59730e638135e32584a97e16e004a417eb8ed283dc83",[420,501,20,1796718880709366262],"retainedRaw"],[0,"read-40.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718908378642954],"retainedRaw"],[0,"read-40.stdout",110,"4585ab9bab68bf96d33159b6d82d395cf0020b52dbb61845630e37c79928015f",[420,501,20,1796718908398212360],"retainedRaw"],[0,"read-41.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718908678663436],"retainedRaw"],[0,"read-41.stdout",12,"c42316e609a7bc837c19fd213e9c8bb81b92613a194f5dab1f8cbc0efabb8f9b",[420,501,20,1796718908697336136],"retainedRaw"],[0,"read-42.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718973462062343],"retainedRaw"],[0,"read-42.stdout",41,"dbff78486effba1dbfef4f5d83b764285cf9f7e2853e860c3a1892a22b7831e5",[420,501,20,1796718973490307725],"retainedRaw"],[0,"read-43.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718973993963699],"retainedRaw"],[0,"read-43.stdout",41,"b20b037f96468abd37127adae11558d1c5e137d3ae845af0710cdd22ccce6c4b",[420,501,20,1796718974022955371],"retainedRaw"],[0,"read-44.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718974518694992],"retainedRaw"],[0,"read-44.stdout",6,"2ed27c1421e6928dbe13dbfdb5c59e1045b30341fe7ebe05700006bc5ac572c0",[420,501,20,1796718974546600834],"retainedRaw"],[0,"read-45.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718975043423785],"retainedRaw"],[0,"read-45.stdout",145,"3db639ca9141c8ed37426963f2e28dece7f4d1d16552e1abf3d16e2cc4605443",[420,501,20,1796718975071019169],"retainedRaw"],[0,"read-46.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718975566837998],"retainedRaw"],[0,"read-46.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796718975594528715],"retainedRaw"],[0,"read-47.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718976091110209],"retainedRaw"],[0,"read-47.stdout",30,"46da89bff03615b6242c9a30442535bfc64579044e4ca58a2943d455d95affbd",[420,501,20,1796718976119060925],"retainedRaw"],[0,"read-48.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718976618502744],"retainedRaw"],[0,"read-48.stdout",41,"b20b037f96468abd37127adae11558d1c5e137d3ae845af0710cdd22ccce6c4b",[420,501,20,1796718976646969376],"retainedRaw"],[0,"read-49.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718977143283829],"retainedRaw"],[0,"read-49.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796718977170789296],"retainedRaw"],[0,"read-5.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718880871794323],"retainedRaw"],[0,"read-5.stdout",64,"98ec1edfdd0153a7f67baccc3fc2481b06de7a75d245263efaab2412ee753e57",[420,501,20,1796718880896920131],"retainedRaw"],[0,"read-50.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718977667956538],"retainedRaw"],[0,"read-50.stdout",30,"46da89bff03615b6242c9a30442535bfc64579044e4ca58a2943d455d95affbd",[420,501,20,1796718977695966379],"retainedRaw"],[0,"read-51.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718978191510751],"retainedRaw"],[0,"read-51.stdout",41,"b20b037f96468abd37127adae11558d1c5e137d3ae845af0710cdd22ccce6c4b",[420,501,20,1796718978219831342],"retainedRaw"],[0,"read-52.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718978716964750],"retainedRaw"],[0,"read-52.stdout",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718978716922875],"retainedRaw"],[0,"read-53.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718979800303202],"retainedRaw"],[0,"read-53.stdout",41,"b7ca60a25aead2844ac66ea25189f3ccbf01c89f102e635015c6a3de3b1237b6",[420,501,20,1796718979828295085],"retainedRaw"],[0,"read-54.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718980329163818],"retainedRaw"],[0,"read-54.stdout",41,"741e06cd6eb839f1b44b5d5dd352bb2c743b1c869a89d7e553e9f01afa77909e",[420,501,20,1796718980358832821],"retainedRaw"],[0,"read-55.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718980882973532],"retainedRaw"],[0,"read-55.stdout",6,"2ed27c1421e6928dbe13dbfdb5c59e1045b30341fe7ebe05700006bc5ac572c0",[420,501,20,1796718980911343164],"retainedRaw"],[0,"read-56.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718981434800502],"retainedRaw"],[0,"read-56.stdout",149,"5d3a1a0b0e4b7fa4edbfdde2c8937b4c2a99a85ac5830a4c1afe9bc5426a1d64",[420,501,20,1796718981463746090],"retainedRaw"],[0,"read-57.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718981992450372],"retainedRaw"],[0,"read-57.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796718982022098959],"retainedRaw"],[0,"read-58.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718982534705243],"retainedRaw"],[0,"read-58.stdout",35,"65d64e0eb42aa6bb704baa26b6dc4d18744ef844ab7fff77ff03c104f012042f",[420,501,20,1796718982562973000],"retainedRaw"],[0,"read-59.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718983059981410],"retainedRaw"],[0,"read-59.stdout",41,"741e06cd6eb839f1b44b5d5dd352bb2c743b1c869a89d7e553e9f01afa77909e",[420,501,20,1796718983088467291],"retainedRaw"],[0,"read-6.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718881050158177],"retainedRaw"],[0,"read-6.stdout",99,"7da0fd6d11521838939c36a6c45bfaeb893ecd0f8db281f9093f2c93af465ed1",[420,501,20,1796718881072571908],"retainedRaw"],[0,"read-60.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718983586501239],"retainedRaw"],[0,"read-60.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796718983614923912],"retainedRaw"],[0,"read-61.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718984112032780],"retainedRaw"],[0,"read-61.stdout",35,"65d64e0eb42aa6bb704baa26b6dc4d18744ef844ab7fff77ff03c104f012042f",[420,501,20,1796718984139766455],"retainedRaw"],[0,"read-62.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718984638473401],"retainedRaw"],[0,"read-62.stdout",41,"741e06cd6eb839f1b44b5d5dd352bb2c743b1c869a89d7e553e9f01afa77909e",[420,501,20,1796718984667051616],"retainedRaw"],[0,"read-63.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718985164323566],"retainedRaw"],[0,"read-63.stdout",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718985164277566],"retainedRaw"],[0,"read-64.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718986222806586],"retainedRaw"],[0,"read-64.stdout",41,"fe7f84c60c3c716739a959417c2d3aa184241caa640264790c0cb79a042e38d7",[420,501,20,1796718986250644386],"retainedRaw"],[0,"read-65.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718986747788628],"retainedRaw"],[0,"read-65.stdout",41,"b543506577c8639549addb4b7101dc78e51e71a3e8a29c536f668ad58714cade",[420,501,20,1796718986776687383],"retainedRaw"],[0,"read-66.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718987279899318],"retainedRaw"],[0,"read-66.stdout",6,"2ed27c1421e6928dbe13dbfdb5c59e1045b30341fe7ebe05700006bc5ac572c0",[420,501,20,1796718987308015492],"retainedRaw"],[0,"read-67.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718987816168954],"retainedRaw"],[0,"read-67.stdout",154,"f41267ca23812e35906b65e8e0b21c8b9fee2f248b5b88fe0514a2a477cf92c7",[420,501,20,1796718987844267211],"retainedRaw"],[0,"read-68.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718988344440612],"retainedRaw"],[0,"read-68.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796718988372488037],"retainedRaw"],[0,"read-69.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718988869397738],"retainedRaw"],[0,"read-69.stdout",40,"bfa038a4f7986e14baf16700e3973f56b9f3a5b0262f93ffc58cf44c39065214",[420,501,20,1796718988897115413],"retainedRaw"],[0,"read-7.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718898170943116],"retainedRaw"],[0,"read-7.stdout",41,"dbff78486effba1dbfef4f5d83b764285cf9f7e2853e860c3a1892a22b7831e5",[420,501,20,1796718898199038749],"retainedRaw"],[0,"read-70.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718989394922404],"retainedRaw"],[0,"read-70.stdout",41,"b543506577c8639549addb4b7101dc78e51e71a3e8a29c536f668ad58714cade",[420,501,20,1796718989423661409],"retainedRaw"],[0,"read-71.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718989921960106],"retainedRaw"],[0,"read-71.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796718989950083239],"retainedRaw"],[0,"read-72.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718990447760397],"retainedRaw"],[0,"read-72.stdout",40,"bfa038a4f7986e14baf16700e3973f56b9f3a5b0262f93ffc58cf44c39065214",[420,501,20,1796718990475144531],"retainedRaw"],[0,"read-73.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718990986848358],"retainedRaw"],[0,"read-73.stdout",41,"b543506577c8639549addb4b7101dc78e51e71a3e8a29c536f668ad58714cade",[420,501,20,1796718991016019613],"retainedRaw"],[0,"read-74.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718991514133020],"retainedRaw"],[0,"read-74.stdout",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718991514084687],"retainedRaw"],[0,"read-8.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718898373553986],"retainedRaw"],[0,"read-8.stdout",41,"b20b037f96468abd37127adae11558d1c5e137d3ae845af0710cdd22ccce6c4b",[420,501,20,1796718898400753996],"retainedRaw"],[0,"read-9.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718898546450311],"retainedRaw"],[0,"read-9.stdout",6,"2ed27c1421e6928dbe13dbfdb5c59e1045b30341fe7ebe05700006bc5ac572c0",[420,501,20,1796718898572519907],"retainedRaw"],[0,"receipt.json",4484503,"7e683e5dc9bb070f77d5d249f955e9d7e47d813940f46d4b7cde77dc1721d196",[420,501,20,1796719012867030834],"retainedRaw"],[0,"resolved-pin-after.json",1289,"56487df2a1f5826279f92950cd706e092f698ca26640f47c803702ebcb0135b6",[420,501,20,1796718992673793475],"retainedRaw"],[0,"resolved-pin-before.json",1289,"56487df2a1f5826279f92950cd706e092f698ca26640f47c803702ebcb0135b6",[420,501,20,1796718898122835037],"retainedRaw"],[0,"resolver-outputs-after.json",42592,"aa6231f8af698bb4aeacd20b7690078f90558bd0e4ac4d33ca688cec2c4a709e",[420,501,20,1796718992673506017],"retainedRaw"],[0,"resolver-outputs-before.json",42592,"aa6231f8af698bb4aeacd20b7690078f90558bd0e4ac4d33ca688cec2c4a709e",[420,501,20,1796718905355587234],"retainedRaw"],[0,"root-allocation.json",1301,"6d61a009b85ab3e74246c867753e080084e4ad1d8856f19e8347d9df11a2c335",[420,501,20,1796718879822168072],"retainedRaw"],[0,"seal-readback.json",800,"45fa5c8c410b4b0fa4fe28fef8bfe5f03e28c84904320da73e4a297bc474a5e7",[420,501,20,1796719012662874260],"retainedRaw"],[0,"source-after-final.json",19073,"b16fe4d291fc819986c8437cad97e687528a219590b7941352e90393d074e236",[420,501,20,1796718992794562649],"retainedRaw"],[0,"source-after.json",19073,"b16fe4d291fc819986c8437cad97e687528a219590b7941352e90393d074e236",[420,501,20,1796718992684109489],"retainedRaw"],[0,"source-before.json",19073,"b16fe4d291fc819986c8437cad97e687528a219590b7941352e90393d074e236",[420,501,20,1796718880181397062],"retainedRaw"],[0,"workspace-owner-before-seal.json",371,"912e090a23cf0904801ca12bf27d08214d01fb7b48eda98ff1871471f83edb62",[420,501,20,1796718992895432960],"retainedRaw"],[0,"xcresult-attachments.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718972834506952],"retainedRaw"],[0,"xcresult-attachments.stdout",4155,"addd3287bd542f9ac1aad158ec89ba187ed4a598b188aa826b488ae9c5b69ddc",[420,501,20,1796718972888861638],"retainedRaw"],[0,"xcresult-summary.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718971785973697],"retainedRaw"],[0,"xcresult-summary.stdout",975,"9c8b2414d7fe8cc01e81be7e340afa29ce70c7f5b84d9615cd1ec1c638a9e3ae",[420,501,20,1796718971887651631],"retainedRaw"],[0,"xcresult-tests.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796718972312451569],"retainedRaw"],[0,"xcresult-tests.stdout",7465,"25ae827b5e9af3ff16c9970177b463f524a169ab3acaaee75a60fc7ad2ff91d3",[420,501,20,1796718972360239815],"retainedRaw"],[1,"candidate-r6-controller-identity-20261208-f4487ab8-supervisor.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",null,"wireControl"],[1,"candidate-r6-controller-identity-20261208-f4487ab8-supervisor.stdout",442,"357a9886cad669898b779a8c9a8f217407d24b86926089e9a696616438163c60",null,"wireControl"],[0,"executed-controller.py",85609,"c360d78d3b958bda9d36c5257fd76d6606b236959380b3c460ecfabbcb2a029f",null,"wireControl"],[0,"native-attachments/05227016-1DE4-4E49-A332-BF4DA8F1E287.txt",533,"f4959b2e6c81412665a6c232fcd273f336ba9331af37ea3183d48965d5fba38a",null,"wireWitness"],[0,"native-attachments/0D2E0B46-1E3E-4FE7-AFDA-4537277773B2.txt",484,"6ebb9631ab38ceae39ef7fb03c0266619a862d061e21174d8c9d6c6418bf83ee",null,"wireWitness"],[0,"native-attachments/0EBFD654-54E4-409D-9AF6-A15F53EF97CE.txt",303,"d33a30b5c44ac192102ed8f3a7e9daaded1157c9ca2e440da0656739462ed391",null,"wireWitness"],[0,"native-attachments/38196206-EA17-4A03-929C-2614F791B60D.txt",452,"366dbd595cc07ab1ab64226bf2f376fc920cd1851287f491bfe10caffa1b891f",null,"wireWitness"],[0,"native-attachments/3E2A71CF-7DE4-4F02-9AE8-3E404A0F8B43.txt",452,"4a7a372291d4637422a0aa15c5fab88bc50f87d780a5b0939416871ca60466e5",null,"wireWitness"],[0,"native-attachments/553E5C74-7736-4177-8366-DE67E12B07A2.txt",490,"464aacea444f1edd8925fac641b4793e84647854d4778b539da23300f19d215e",null,"wireWitness"],[0,"native-attachments/5B167BC6-AD46-4F4F-BE57-015EDC3BE13C.txt",279,"92c3cddfe15e558a2b82d5afff95dfc291121c975015cfe15394b451b562ccb9",null,"wireWitness"],[0,"native-attachments/63557D6D-26CE-4879-BE8B-6B3ACF280A72.txt",574,"9c72af52957c2c0542194bad119978a6a23c2c01a4888e2eb2f4611fc7d23b17",null,"wireWitness"],[0,"native-attachments/6CAFA21A-89C2-4576-B7D3-9B058588209E.txt",488,"9a01a3baf328dba22cfb73ddeb2081fe518b4f62262a8d2811df5569d2309696",null,"wireWitness"],[0,"native-attachments/780242D8-4050-477C-A337-A4119F235853.txt",593,"a542f7d965d27e9c4f4a12db00a254e92d36214f9ce818648fd18a15601258ea",null,"wireWitness"],[0,"native-attachments/7848B451-AE3E-4E2C-BB3F-64605AD6C6D3.txt",446,"0f12a472d8d5d8e30da86d56a6da25f3a5314e568a1d6940b101b2430c0e9893",null,"wireWitness"],[0,"native-attachments/7A15F29C-99D7-4C4F-B4BC-1FCB74BA4E1B.txt",553,"5a5fc06e9f19599205c388c56cfecac16eb81bd4cf5429a6330852ba2fa31334",null,"wireWitness"],[0,"native-attachments/8A6F4239-4B7F-479C-BD92-205310B917ED.txt",490,"fa131db8e1569196c032a77ae9a417ff3dadd0cbe666487161f6ccee827cab01",null,"wireWitness"],[0,"native-attachments/BD8A3A07-4FB2-40B6-8016-F232D6018358.txt",448,"a1dcbc8975fcd001cfdee2a499e1e320e7863da1ab823dac693e4724ca904515",null,"wireWitness"],[0,"native-attachments/CE12779A-6808-4B27-A125-8B510881D986.txt",730,"20e4620a53e12b7f6f85ba79f78ff9bb0ee37f3724154377e21970dffbba255e",null,"wireWitness"],[0,"native-attachments/CFC64908-E460-467C-8222-1C0DD8D118FE.txt",750,"362b901b1c8ebc2a35393a6f24395384517456a12302247d094fe6b31f6a24c3",null,"wireWitness"],[0,"native-attachments/D6D2B5BD-50FA-43FA-BC32-8ABEF902568C.txt",487,"1e7480f5692dea644153632eea04685389474f0a28f8a5756ff3f7142fbd38bf",null,"wireWitness"],[0,"native-attachments/E03206D4-16B7-41DB-9C3C-971A74E92E07.txt",916,"de2eb392ba90fb5a0032b09b26eeb8fc0d02a33e2123d16e78040687f8cb1a91",null,"wireWitness"],[0,"native-attachments/E6429D26-3506-4024-ACB5-91F372470D2C.txt",352,"091b0b931976edd1671ac671b9f3b49f437a8e60f563aa80621c5e6856b34bbf",null,"wireWitness"],[0,"native-attachments/F4744563-2360-4973-8DC6-5AFA27D03AA6.txt",894,"c7c878ee861ad3ea1d4ae91e5051ccf33f9a3862cd40b50470370bf3957d2ce1",null,"wireWitness"],[0,"native-attachments/FA314D63-53AD-458C-B437-DB312BFCA932.txt",494,"0ffc5af5ab7aab27d4036ee0532ea4b42c42392fda746e5fd5366d18d1261d0d",null,"wireWitness"],[0,"native-attachments/manifest.json",11808,"1bae897a5ed356a51cab58da8e45fb6026724c7eda86ad2a1ff73208a3768e4e",null,"wireWitness"],[1,"inputs/accepted-baseline-disposition.json",12850,"0397f5efc93336faeeccd2662d4c5401a7045a3f5ced52fdd09b07acc94af549",null,"wireControl"],[1,"inputs/canonical-phase-accounting-r2.py",6408,"77ffe2813a58313da5620b0a7681f3547275751c8256cd0a97235bc240a3c5d6",null,"wireControl"],[1,"inputs/canonical-phase-proof-inputs/legacy-native03-current-closure.json",7494,"736b12c745016f95dfab3ec91c0d23b5861fd6a53a745a2a668fbf5db3e7ed02",null,"wireControl"],[1,"inputs/canonical-phase-proof-inputs/legacy-primary.json",29808,"e7bf5b30044e114eae4efb441f86daa0adecd12a3ee721030c661b9f405e4448",null,"wireControl"],[1,"inputs/canonical-phase-proof-inputs/root-cold-r4-receipt.json",11508,"5e74175d5a92828b1b988b3cc2b7d06807564d0d457ab43d10fc930c434a6415",null,"wireControl"],[1,"inputs/original-App-Package.resolved",21317,"3c30632004f2af9072f76d4cd8b4344a811027e8670cd2b6c500fc2c52d80cc9",null,"wireControl"],[1,"inputs/original-dependency-git-map.json",216553,"f63e585e4308c82276910f8a1a9ea6d1fca0e715e3a64a40341519d78b5bd82c",null,"wireControl"],[1,"inputs/original-package-inputs.json",204187,"86f43397c34d506540dbe14cabe2e3ba8e692c91307ef4586a799e4b5bac0c30",null,"wireControl"],[1,"inputs/original-target-membership.json",6522,"c692b0761c86bcd97d75284ff1f952eb0d5ed70f800aba1a79a4151f3975bcc7",null,"wireControl"],[1,"inputs/root-native-preparation-source-allocation.json",1965,"c4b59f273f5c3c8f6dace25bd2b0811a51b0d3cd3a672a80ff346948d1aab0a3",null,"wireControl"],[1,"inputs/root-product-source-allocation.json",1649,"65ec2f5408df6680816029f7ac52bbc096c74ddbf495b19bacb1330e86761cdc",null,"wireControl"],[1,"native-spec.json",10614,"3cb14a66c63708eafbd926c83e2199684772a9a143867ee290dc9bf8b55b6e0e",null,"wireControl"],[1,"remote_supervisor.py",19823,"60244c3cb451d324d2947d3cb288b15f735eca38be3c93ce869bfee2250c876e",null,"wireControl"],[1,"root-allocation.json",1301,"6d61a009b85ab3e74246c867753e080084e4ad1d8856f19e8347d9df11a2c335",null,"wireControl"],[1,"run_original_anytypecore_baseline.py",85609,"c360d78d3b958bda9d36c5257fd76d6606b236959380b3c460ecfabbcb2a029f",null,"wireControl"]],"bootstrapPayloadSHA256":"c03704c92ded52232c736e82d0b415e1cccb7b2ee594584b55e2893804f184c3","bootstrapProducerSHA256":"6010d4f1e7f47a8896e08a849b3cc9dbb2afc39eefedd1d80fe0c78c67052960","bootstrapRootAuthorizationReference":"a95745a1bb2258119be70cff7e2e39a4bf8816b0a21c2632893d78544d2338d2","controller":"c360d78d3b958bda9d36c5257fd76d6606b236959380b3c460ecfabbcb2a029f","expectedCases":["AtomicStorageReleaseTests/testAssigningTheSameInstanceDoesNotReleaseItBeforeLaterRemoval()","AtomicStorageReleaseTests/testConcurrentOriginalSetGetAndAccessKeepWholeValuesAndReleaseEveryReference()","AtomicStorageReleaseTests/testDeinitCanCompleteAnotherOriginalSetterBeforeTheFirstSetterReturns()","AtomicStorageReleaseTests/testEveryReferenceInAReplacedArrayCanObserveTheNewOrderedValue()","AtomicStorageReleaseTests/testGetterSnapshotKeepsTheOldReferenceAliveUntilItsOwnerReleasesIt()","AtomicStorageReleaseTests/testNilSetterReleasesTheLastOptionalReferenceAfterUnlock()","AtomicStorageReleaseTests/testNonoptionalReferenceSetterPermitsReentryDuringDeinit()","AtomicStorageReleaseTests/testOriginalAccessKeepsItsMutationAndReturnValueSerializedWithTheSetter()","AtomicStorageReleaseTests/testReferenceInsideAValueIsReleasedAfterUnlock()","AtomicStorageReleaseTests/testSequentialSettersReleaseEachReplacedReferenceAfterUnlock()"],"labels":["read-1","read-2","read-3","read-4","read-5","read-6","original-xcode-help","original-resolve","read-7","read-8","read-9","read-10","read-11","read-12","read-13","read-14","read-15","read-16","read-17","before-native-pulse-git-tree","read-18","read-19","read-20","read-21","read-22","read-23","read-24","read-25","read-26","read-27","read-28","before-native-swift-log-git-tree","read-29","read-30","read-31","read-32","read-33","read-34","read-35","read-36","read-37","read-38","read-39","before-native-swift-protobuf-git-tree","original-schemes","original-destinations","read-40","read-41","original-native10","xcresult-summary","xcresult-tests","xcresult-attachments","read-42","read-43","read-44","read-45","read-46","read-47","read-48","read-49","read-50","read-51","read-52","after-native-pulse-git-tree","read-53","read-54","read-55","read-56","read-57","read-58","read-59","read-60","read-61","read-62","read-63","after-native-swift-log-git-tree","read-64","read-65","read-66","read-67","read-68","read-69","read-70","read-71","read-72","read-73","read-74","after-native-swift-protobuf-git-tree"],"originalPayloadPaths":["inputs/accepted-baseline-disposition.json","inputs/canonical-phase-accounting-r2.py","inputs/canonical-phase-proof-inputs/legacy-native03-current-closure.json","inputs/canonical-phase-proof-inputs/legacy-primary.json","inputs/canonical-phase-proof-inputs/root-cold-r4-receipt.json","inputs/original-App-Package.resolved","inputs/original-dependency-git-map.json","inputs/original-package-inputs.json","inputs/original-target-membership.json","inputs/root-native-preparation-source-allocation.json","inputs/root-product-source-allocation.json","native-spec.json","remote_supervisor.py","root-allocation.json","run_original_anytypecore_baseline.py"],"processPIDs":[48434,48441,48442,48443,48444,48447,48448,48449,48450,48451,48606,48607,48608,48609,48610,48614,48615,48616,48620,48621,48623,48630,48634,48637,48646,48647,48670,48690,48702,48703,48704,48705,48706,48707,48708,48709,48710,48711,48712,48713,48714,48715,48720,48721,48722,48723,48724,48860,48862,48863,48864,49304,49305,49306,49307,49308,49309,49310,49312,49313,49314,49316,49318,49319,49320,49325,49326,49327,49329,49332,49333,49334,49335,49336,49337,49338,49339,49340,49341,49342,49343,49344,49345,49346,49347,49348,49350,49351,49354,49355],"readerPID":62192,"retainedRawBytes":14577247,"retainedRawCount":198,"retainedRawEnvelope":{"bytes":19572443,"gitBlobSHA":"12f4585163a6969a27a0af6173d91baefb5ddbce","path":"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/candidate-r6-actual-result-observation-r1/actual-failure-mac1-r2.stdout","sha256":"6fee19f6226e96a945ca497d3de30f4abdb26d6510360c25af5f6b652e034ea3"},"retainedRawReadback":{"bytes":172012,"gitBlobSHA":"62f2a0a36a9b46825ddcad087f2434e0147f667e","path":"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/candidate-r6-actual-result-observation-r1/complete-original-raw-readback-r6.json","sha256":"b52e3b8ffe09f831b261eacd8eb6ece3e870353d06a284cff6ef173ce8ff9907"},"roots":["/Users/m1/builds/pinkha-next-atomic-storage-controls-r6-controller-identity-255b921a-f4487ab8/native-candidate-r6-controller-identity/evidence/candidate-r6-controller-identity-20261208-f4487ab8","/Users/m1/builds/pinkha-next-atomic-storage-controls-r6-controller-identity-255b921a-f4487ab8/native-candidate-r6-controller-identity","/Users/m1/builds/pinkha-next-atomic-storage-candidate-r6-controller-identity-255b921a-f4487ab8","/Users/m1/.local/state/mac-storage/leases"],"source":"e1d56f2a1474cb486e1acd475670470fe6b7be5a","spec":"3cb14a66c63708eafbd926c83e2199684772a9a143867ee290dc9bf8b55b6e0e","wireBytes":746675,"wireCount":40,"witnessBytes":23016,"witnessCount":22,"wrapperBudgetObservation":{"originalBaselineBudgetFailurePreserved":true,"withinAuthorized48MiB":true,"wrapperAllowanceBytes":50331648,"wrapperKernelMaxRSSBytes":34947072,"wrapperMemoryBudgetExceededFieldPresent":false,"wrapperMemoryBudgetExceededValue":null},"xcresultBytes":390836,"xcresultFiles":100}')
# Compact literal bindings preserve the full original paths/lengths/hashes without
# enlarging the original 96 KiB SSH argument. No remote data supplies a new path.
bound={};retained_raw={};wire_expected={};witness_expected={}
for root_index,name,size,digest,metadata,role in CFG.pop("bindings"):
    assert type(root_index) is int and 0<=root_index<len(CFG["roots"])
    assert not Path(name).is_absolute() and ".." not in Path(name).parts
    path=str(Path(CFG["roots"][root_index])/name)
    assert path not in bound and type(size) is int and size>=0 and len(digest)==64
    assert role in ("retainedRaw","wireControl","wireWitness")
    bound[path]={"bytes":size,"sha256":digest,"role":role,"metadata":metadata}
    if role=="retainedRaw":
        assert isinstance(metadata,list) and len(metadata)==4 and all(type(x) is int for x in metadata)
        retained_raw[path]=bound[path]
    else:
        assert metadata is None
        wire_expected[path]=bound[path]
        if role=="wireWitness":witness_expected[path]=bound[path]
CFG["expected"]={p:r["sha256"] for p,r in bound.items()}
assert len(bound)==238 and len(retained_raw)==198 and sum(x["bytes"] for x in retained_raw.values())==14577247
assert len(wire_expected)==40 and sum(x["bytes"] for x in wire_expected.values())==746675
assert len(witness_expected)==22 and sum(x["bytes"] for x in witness_expected.values())==23016


# This original reader is bound to the actual ended Atomic candidate10 result.
# It changes no remote source, cache, receipt, lease, archive, or owner record.
additional_metadata_before={p:stable(Path(p).lstat()) for p in CFG["additionalPhysicalPaths"]}
assert len(additional_metadata_before)==3
originals=[]
for path,h in CFG["expected"].items():
    b,row=read(path,h);assert len(b)==bound[path]["bytes"]; originals.append(row)
    if path in retained_raw:
        st=Path(path).lstat();assert [stat.S_IMODE(st.st_mode),st.st_uid,st.st_gid,st.st_mtime_ns]==retained_raw[path]["metadata"]
r=json.loads(read(OUT/"receipt.json",CFG["expected"][str(OUT/"receipt.json")])[0])
s=json.loads(read(OLD/(ATTEMPT+"-supervisor.json"),CFG["expected"][str(OLD/(ATTEMPT+"-supervisor.json"))])[0])
lp=LEDGER/"leases"/("pinkha-next-atomic-storage-255b921a-"+ATTEMPT+".json")
sp=LEDGER/"leases"/("pinkha-next-atomic-storage-255b921a-"+ATTEMPT+"-supervisor.json")
l=json.loads(read(lp,CFG["expected"][str(lp)])[0])
sl=json.loads(read(sp,CFG["expected"][str(sp)])[0])
assert r["agent_id"]==s["agent_id"]==l["agent_id"]==sl["agent_id"]==AGENT
assert r["conversation_id"]==s["conversation_id"]==l["conversation_id"]==sl["conversation_id"]==CONV
assert r["attempt"]==s["attempt"]==sl["attempt"]==ATTEMPT
assert r["source"]==l["source"]==s["source_sha"]==sl["source_head"]==CFG["source"]
assert r["controllerSHA256"]==l["controllerSHA256"]==s["controller_sha256"]==sl["controller_sha256"]==CFG["controller"]
assert r["specSHA256"]==l["specSHA256"]==s["source_spec_sha256"]==sl["source_spec_sha256"]==CFG["spec"]
assert r["allocationSHA256"]==s["allocation_plan_sha256"]==sl["allocation_plan_sha256"]==CFG["allocation"]
assert r["status"]=="ACTUAL_CANDIDATE10_PASS_ALL_CUSTODY_CLOSED" and r["exit"]==0
assert r["resolveDispatched"] is True and r["resolveExit"]==0
assert r["nativeDispatched"] is True and r.get("nativeExit")==0
assert r["tests_run"]==10 and r["fixtureMethods"]==10 and r["nativeAcceptance"] is True
cases=r["actualCases"]
assert hashlib.sha256(json.dumps(cases,sort_keys=True,separators=(",",":")).encode()).hexdigest()==CFG["actualCasesSHA256"]
assert cases["expected"]==CFG["expectedCases"] and len(cases["cases"])==cases["actualNativeCaseNodes"]==10
assert cases["complete10"] is True and not cases["unexpectedCases"]
assert cases["counts"]=={"failedTests":0,"passedTests":10,"skippedTests":0,"totalTestCount":10}
assert cases["rawNativeExit"]==0 and cases["baselineFailureAssumed"] is False and cases["nativeAcceptance"] is True
assert cases["exportedWitnessContentQualified"] is False and cases["attachmentExportExit"]==0
assert r["sourceStable"] is True and r["sourceBefore"]==r["sourceAfter"]
assert r["dependenciesStable"] is True and r["originalPinStable"] is True and r["resolverOutputsStable"] is True
assert r["sourceAndDependencyProofComplete"] is True and r["originalPackageManifestUnchanged"] is True
assert r["custodyComplete"] is True and r["completeCustody"]==CFG["archive"]
# This is the retained producer observation, not permission to reuse its cache.
assert r["cacheReuseSafe"] is True and r["pendingCandidateAuthorized"] is False and r["futureCandidateAuthorized"] is False
assert r["innerChildrenClosed"] is True and r["allActualChildrenClosed"] is True and r["closure_pending"] is False
assert not any(r.get(k) for k in ("cleanupErrors","custodyError","terminalWriteError","finalEvidenceError","error","traceback"))
assert s["allOriginalProcessesClosed"] is True and s["exitCode"]==0
assert s["status"]=="ORIGINAL_RESULT_RETAINED_ALL_OWNED_CLOSED" and s["launchIdentityUnknown"] is False
assert s["controllerForceKilled"] is False and s["nonzeroGroupSignals"] is False and not s["outputCloseErrors"]
assert s["controllerPID"]==s["controllerPGID"]==r["controller_pid"]==r["controller_pgid"]==48441
assert s["wrapperPID"]==s["wrapperPGID"]==48434
assert "wrapperMemoryBudgetExceeded" not in s and s["wrapperKernelMaxRSSBytes"]==34947072 and s["wrapperKernelMaxRSSBytes"]<=s["resourceBudget"]["memoryBytes"]==48*MIB
for lease in (l,sl):
    assert lease["state"]=="finished" and lease["closure_pending"] is False and lease["closure_state"]=="verified"
assert l["pid"]==l["pgid"]==48441 and sl["pid"]==sl["pgid"]==48434
assert l["workspace"]==str(WORK) and sl["workspace"]==str(OLD)
assert l["exit"]==sl["exit_code"]==0 and l["cache_reuse_safe"] is True
assert sl["estimate_memory_bytes"]==CFG["wrapperBudgetObservation"]["wrapperAllowanceBytes"]==48*MIB
assert r["finishedLeaseSHA256"]==CFG["expected"][str(lp)]
owner_path=WORK/".atomic-storage-owner.json"
owner=json.loads(read(owner_path,CFG["expected"][str(owner_path)])[0])
assert owner["agent_id"]==AGENT and owner["conversation_id"]==CONV and owner["attempt"]==ATTEMPT
assert owner["source"]==CFG["source"] and owner["cacheReuseSafe"] is True and owner["phaseFinished"] is True
assert r["terminalWorkspaceOwnerSHA256"]==CFG["expected"][str(owner_path)]
labels=CFG["labels"]
assert [x["label"] for x in r["commands"]]==labels and len(r["actualChildClosure"])==88
pairs=[("actual-supervisor",48434,48434),("actual-controller",48441,48441)]
for x in r["commands"]:
    assert x["parentReaped"] and x["signalAuthorityRetired"] and x["closureVerified"]
    assert x["pidAbsent"] and x["groupAbsent"] and not x.get("launchIdentityUnknown")
    assert not x["outputCloseErrors"]
    pairs.append((x["label"],x["pid"],x["pgid"]))
assert [x[1] for x in pairs]==CFG["processPIDs"]
native_commands=[x for x in r["commands"] if x["label"]=="original-native10"]
assert len(native_commands)==1
native=native_commands[0]
assert native["exit"]==0 and not native.get("interruption") and not native.get("cleanup")
assert l["owned_children"]==[{"phase":x["label"],"pid":x["pid"],"pgid":x["pgid"]} for x in r["commands"][-len(l["owned_children"]):]]
assert l["phase"]==l["owned_children"][-1]["phase"]=="after-native-swift-protobuf-git-tree"
pairs.append(("prior-raw-reader",CFG["readerPID"],CFG["readerPID"]))
observations=[{"label":label,"pid":pid,"pgid":pgid,"pidAbsent":absent(pid),"groupAbsent":absent(pgid,True),"signalsSent":False} for label,pid,pgid in pairs]
assert len(observations)==91 and all(x["pidAbsent"] and x["groupAbsent"] for x in observations)
locks=[]
for name in ("pinkha-atomic-storage-255b921a-workspace.lock","pinkha-atomic-storage-255b921a-private-cache.lock","pinkha-atomic-storage-255b921a-native.lock"):
    path=LEDGER/"locks"/name;fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    try:
        st=os.fstat(fd);assert stat.S_ISREG(st.st_mode) and st.st_uid==501
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        locks.append({"path":str(path),"free":True,"noCreateOrWrite":True})
    finally:os.close(fd)
b,mrow=read(OUT/"complete-manifest.json",CFG["archive"]["manifestSHA256"])
manifest=json.loads(b)
assert manifest["schema"]=="pinkha.atomic-storage-complete-native-custody/1"
assert manifest["attempt"]==ATTEMPT and manifest["source"]==CFG["source"]
assert manifest["controllerSHA256"]==CFG["controller"] and manifest["specSHA256"]==CFG["spec"]
assert manifest["members"]==9949 and manifest["actualCases"]==cases
assert manifest["nativeDispatched"] is True and manifest["nativeExit"]==0
assert manifest["sourceDirectoryPresent"] and manifest["cacheDirectoryPresent"] and manifest["originalSource69Materialized"]
assert manifest["metadataRestoreQualification"] is False
ROOTS={"original-source":WORK/"source","original-private-cache":WORK/"cache","frozen-controls":OLD/"inputs","raw-evidence":OUT}
assert set(manifest["trees"])==set(ROOTS) and manifest["retainedRoots"]==sorted(ROOTS)
assert {k:len(v) for k,v in manifest["trees"].items()}=={"original-source":107,"original-private-cache":9511,"frozen-controls":13,"raw-evidence":318}
rows={}
for prefix,entries in manifest["trees"].items():
    for name,row in entries.items():
        assert name=="." or (not Path(name).is_absolute() and ".." not in Path(name).parts)
        key=prefix if name=="." else prefix+"/"+name
        assert key not in rows;rows[key]=row
assert len(rows)==9949
archive=OUT/"complete-phase.tar.gz"
assert str(archive)==CFG["archive"]["archive"] and archive.resolve()==archive
assert archive.stat().st_size==423025682 and stream_hash(archive)==CFG["archive"]["sha256"]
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
assert seen==set(rows) and total==815819302==CFG["archive"]["fileBytes"]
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
assert spec["attempt"]==ATTEMPT and spec["source"]==CFG["source"] and spec["cohort"]=="candidate"
inputs=[]
for row in spec["inputs"]:
    name=row["path"];assert not Path(name).is_absolute() and ".." not in Path(name).parts
    b,item=read(OLD/"inputs"/name,row["sha256"]);assert len(b)==row["bytes"] and row["mode"]=="100644"
    inputs.append(item)
assert len(inputs)==11 and sum(x["bytes"] for x in inputs)==520261
pm=json.loads(read(OLD/"inputs/original-package-inputs.json","86f43397c34d506540dbe14cabe2e3ba8e692c91307ef4586a799e4b5bac0c30")[0])
assert pm["candidate"]==CFG["source"] and pm["originalFileCount"]==68 and pm["phaseFileCount"]==69
assert len(pm["candidateFiles"])==69 and len(spec["expectedCases"])==10 and spec["expectedCases"]==CFG["expectedCases"]
package=[]
for name,row in sorted(pm["candidateFiles"].items()):
    assert name.startswith(("Modules/AnytypeCore/","Modules/Logger/","Modules/AppTarget/"))
    assert row["gitMode"]=="100644"
    b,item=read(WORK/"source"/name,row["sha256"])
    assert len(b)==row["bytes"] and hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()==row["gitBlob"]
    package.append(item)
assert len(package)==69 and sum(x["bytes"] for x in package)==150745
# Every archive member and live file above is still read in full. Suppress
# duplicate wire bodies only: all 198 prior raw bodies are bound/re-read, and
# the whole XCResult subtree remains streamed/hashed against the sealed rows.
# Capture exactly the 22 exported witnesses, 15 staged controls, and three
# missing original files. The two log bodies are source-derived expectations;
# full physical bytes and stable current metadata must match or the read fails.
# First physical observation of the one receipt explicitly emitted by the
# original bootstrap. No historical body, digest, or metadata is invented.
bootstrap_path=OLD/"bootstrap-receipt.json"
bootstrap_metadata_before=stable(bootstrap_path.lstat())
bootstrap_body,bootstrap_item=read(bootstrap_path)
assert len(bootstrap_body)+746675<=12*MIB
bootstrap=json.loads(bootstrap_body)
bootstrap_expected={"schema":"pinkha.atomic-storage-native-bootstrap/1",
 "agent_id":AGENT,"conversation_id":CONV,"run":"chat-f4487ab8e6b34c8dabbdda5d676e76ed",
 "host":"109bcd84-6a7a-475f-9c53-0cf427912d04","source":CFG["source"],
 "attempt":ATTEMPT,"control":str(OLD),"controllerSHA256":CFG["controller"],
 "nativeSpecSHA256":CFG["spec"],"supervisorSHA256":wire_expected[str(OLD/"remote_supervisor.py")]["sha256"],
 "allocationSHA256":CFG["allocation"],"payloadSHA256":CFG["bootstrapPayloadSHA256"],
 "rootAuthorizationReference":CFG["bootstrapRootAuthorizationReference"],
 "status":"SAME_PID_SUPERVISOR_EXEC_INTENT","pid":48434,"pgid":48434,
 "nativeTestsByBootstrap":0,"generatorInvocations":0,"compilerCommands":0,"deviceActions":0,"childrenSpawned":0,
 "handoffStarted":True,"allOwnedChildrenClosed":True,"metadataOnly":True,"sourceWorkspaceCreated":False}
assert all(type(bootstrap.get(k)) is type(v) and bootstrap.get(k)==v for k,v in bootstrap_expected.items()),"Original bootstrap identity mismatch"
assert r["workspace"]==spec["work"]==str(WORK)==CFG["roots"][2]
bootstrap_files={name:{"bytes":wire_expected[str(OLD/name)]["bytes"],"sha256":wire_expected[str(OLD/name)]["sha256"]} for name in CFG["originalPayloadPaths"]}
assert bootstrap["files"]==bootstrap_files and len(bootstrap_files)==15
assert not any(bootstrap.get(k) for k in ("error","handoffExecError","cancelled","exitCode"))
assert type(bootstrap["kernelSelfMaxRSSBytes"]) is int and bootstrap["kernelSelfMaxRSSBytes"]<=24*MIB
bd=bootstrap["bootstrapDiskAdmission"]
assert bd["free"]>bd["required"] and bd["nativeFutureDisk"]==5*1024**3//2 and bd["OSFloor"]==4*1024**3
assert bootstrap_metadata_before==stable(bootstrap_path.lstat())
bootstrap_wire=None
control_before=tree(OLD)
# The complete producer-declared control node set is exact, including the
# original staged controls, terminal phase outputs, and all supervisor files.
expected_control_types={".":"directory"}
for prefix,root in (("raw-evidence",OUT),("frozen-controls",OLD/"inputs")):
    for name,row in manifest["trees"][prefix].items():
        path=root if name=="." else root/name
        relative=path.relative_to(OLD).as_posix()
        assert relative not in expected_control_types
        expected_control_types[relative]=row["type"]
for name in ["bootstrap-receipt.json",*CFG["originalPayloadPaths"],
             *(str(Path("evidence")/ATTEMPT/x) for x in ("receipt.json","complete-manifest.json","complete-phase.tar.gz","seal-readback.json")),
             *(ATTEMPT+"-supervisor"+suffix for suffix in (".json",".stdout",".stderr"))]:
    assert not Path(name).is_absolute() and ".." not in Path(name).parts
    if name in expected_control_types:assert expected_control_types[name]=="file"
    else:expected_control_types[name]="file"
for name in list(expected_control_types):
    for parent_name in Path(name).parents:
        key=parent_name.as_posix()
        if key in expected_control_types:assert expected_control_types[key]=="directory"
        else:expected_control_types[key]="directory"
assert sum(t=="file" for t in expected_control_types.values())==337
actual_control_types={name:row["type"] for name,row in control_before.items()}
membership_error=None
if actual_control_types!=expected_control_types:
    control_after=tree(OLD)
    membership_error=json.dumps({"readerPID":os.getpid(),"readerPGID":os.getpgrp(),
      "actualMinusExpected":sorted(set(actual_control_types)-set(expected_control_types)),
      "expectedMinusActual":sorted(set(expected_control_types)-set(actual_control_types)),
      "typeMismatches":{p:{"actual":actual_control_types[p],"expected":expected_control_types[p]} for p in set(actual_control_types)&set(expected_control_types) if actual_control_types[p]!=expected_control_types[p]},
      "controlMetadataBefore":control_before,"controlMetadataAfter":control_after,
      "metadataStable":control_before==control_after},sort_keys=True)
    assert len(membership_error.encode())<=32*MIB
    assert control_after==control_before,membership_error
assert {name:row["type"] for name,row in control_before.items()}==expected_control_types,membership_error
captured={};raw_bytes=0;suppressed_raw=set();suppressed_xcresult={}
for name,row in sorted(control_before.items()):
    if row["type"]!="file" or OLD/name==archive:continue
    path=str(OLD/name)
    if path==str(bootstrap_path):
        b,item=read(bootstrap_path,bootstrap_item["sha256"])
        assert b==bootstrap_body and len(b)==bootstrap_item["bytes"]
        item["base64"]=base64.b64encode(b).decode();bootstrap_wire=item
        assert len(b)+746675<=12*MIB
        continue
    if path in retained_raw:
        assert row["sha256"]==retained_raw[path]["sha256"] and row["size"]==retained_raw[path]["bytes"]
        suppressed_raw.add(path);continue
    if path.startswith(str(OUT/"AtomicStorageRelease.xcresult")+"/"):
        relative=Path(path).relative_to(OUT).as_posix()
        assert row==manifest["trees"]["raw-evidence"][relative]
        suppressed_xcresult[path]=row;continue
    assert path in wire_expected,"Unexpected unbound capture path: "+path
    b,item=read(OLD/name,row["sha256"]);raw_bytes+=len(b);assert raw_bytes<=12*MIB
    assert len(b)==wire_expected[path]["bytes"] and item["sha256"]==wire_expected[path]["sha256"]
    item["base64"]=base64.b64encode(b).decode();captured[path]=item
for path in (owner_path,lp,sp):
    b,item=read(path,CFG["expected"][str(path)])
    assert str(path) in retained_raw and len(b)==retained_raw[str(path)]["bytes"]
    suppressed_raw.add(str(path))
assert suppressed_raw==set(retained_raw) and len(suppressed_raw)==198
expected_xcresult={str(OUT/name):row for name,row in manifest["trees"]["raw-evidence"].items() if name.startswith("AtomicStorageRelease.xcresult/") and row["type"]=="file"}
assert suppressed_xcresult==expected_xcresult and len(suppressed_xcresult)==CFG["xcresultFiles"]
assert sum(x["size"] for x in suppressed_xcresult.values())==CFG["xcresultBytes"]==390836
assert set(captured)==set(wire_expected) and len(captured)==40 and raw_bytes==746675
assert set(witness_expected)<=set(captured) and len(witness_expected)==22
assert bootstrap_wire is not None and raw_bytes+bootstrap_wire["bytes"]<=12*MIB
bootstrap_final,bootstrap_final_item=read(bootstrap_path,bootstrap_item["sha256"])
assert bootstrap_final==bootstrap_body and bootstrap_final_item==bootstrap_item
bootstrap_metadata_after=stable(bootstrap_path.lstat())
assert bootstrap_metadata_after==bootstrap_metadata_before

for path,h in CFG["expected"].items():
    b,item=read(path,h);assert len(b)==bound[path]["bytes"]
    if path in retained_raw:
        st=Path(path).lstat();assert [stat.S_IMODE(st.st_mode),st.st_uid,st.st_gid,st.st_mtime_ns]==retained_raw[path]["metadata"]
additional_metadata_after={p:stable(Path(p).lstat()) for p in CFG["additionalPhysicalPaths"]}
assert additional_metadata_after==additional_metadata_before,"Additional original physical metadata changed"
assert tree(OLD)==control_before
for prefix,path in ROOTS.items():
    current=tree(path)
    if prefix=="raw-evidence":
        current={k:v for k,v in current.items() if k not in ("receipt.json","complete-manifest.json","complete-phase.tar.gz","seal-readback.json")}
    assert current==current_roots[prefix]
assert all(absent(pid) and absent(pgid,True) for _,pid,pgid in pairs)
summary={
 "schema":"pinkha.atomic-storage-complete-candidate-independent-closure/1",
 "atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "readerPID":os.getpid(),"readerPGID":os.getpgrp(),
 "actualResolveExit":0,"actualNativeDispatched":True,"actualNativeExit":0,
 "actualTests":10,"actualCases":cases,"nativeAcceptance":True,"cacheReuseAuthorized":False,
 "baselineFailureAssumed":False,"actualWrapperBudgetObservation":CFG["wrapperBudgetObservation"],
 "exportedWitnessContentQualified":False,"candidateExecutionAuthorized":False,
 "custodyPass":True,"archive":CFG["archive"],"logicalFileBytes":total,
 "all9949MembersIndependentlyReadAndMatched":True,"all9949ManifestNodesCurrentlyExact":True,
 "archivedRawRootMtimeIsHistorical":True,"completeCurrentControlRows":control_before,
 "currentManifestRoots":current_roots,"rawFiles":captured,"rawCapturedBytes":raw_bytes,
 "originalBindings":originals,"original69Files":package,"declared11Inputs":inputs,
 "all198RetainedRawBodiesReverified":True,"retainedRawCount":198,"retainedRawBytes":14577247,
 "retainedRawEnvelope":CFG["retainedRawEnvelope"],"retainedRawReadback":CFG["retainedRawReadback"],
 "retainedRawMetadataBindings":retained_raw,"wireSelection":wire_expected,
 "additionalExpectedBodies":CFG["additionalExpectedBodies"],
 "additionalPhysicalMetadataBefore":additional_metadata_before,"additionalPhysicalMetadataAfter":additional_metadata_after,
 "all238OriginalBodiesReverified":True,"completeControlMembershipMatched":True,"completeControlRegularFiles":337,
 "captured22Witnesses":{p:captured[p] for p in witness_expected},
 "firstPhysicalBootstrapReceipt":bootstrap_wire,"bootstrapPreviousPhysicalObservation":False,
 "bootstrapOriginalIdentityAndPayload15Matched":True,"bootstrapProducerSHA256":CFG["bootstrapProducerSHA256"],
 "bootstrapMetadataBefore":bootstrap_metadata_before,"bootstrapMetadataAfter":bootstrap_metadata_after,
 "totalCapturedBytesIncludingBootstrap":raw_bytes+bootstrap_wire["bytes"],"totalCapturedFilesIncludingBootstrap":41,
 "suppressedXCResultWireFiles":len(suppressed_xcresult),"suppressedXCResultWireBytes":390836,
 "fullXCResultArchiveAndLiveBytesVerified":True,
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
