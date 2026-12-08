import os,json,hashlib,base64,stat,signal,datetime,socket,fcntl,ctypes,tarfile,time,resource
from pathlib import Path
signal.alarm(480)
DEADLINE=time.monotonic()+450
MIB=1024**2
def remaining():assert time.monotonic()<DEADLINE
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04" and os.getuid()==os.geteuid()==501
OUT=Path("/Users/m1/builds/pinkha-next-atomic-storage-controls-r4-pcm-tmp-255b921a-f4487ab8/native-baseline-r4-pcm-tmp/evidence/baseline-r4-pcm-tmp-20261208-f4487ab8")
OLD=Path("/Users/m1/builds/pinkha-next-atomic-storage-controls-r4-pcm-tmp-255b921a-f4487ab8/native-baseline-r4-pcm-tmp")
WORK=Path("/Users/m1/builds/pinkha-next-atomic-storage-baseline-r4-pcm-tmp-255b921a-f4487ab8")
LEDGER=Path("/Users/m1/.local/state/mac-storage")
ATTEMPT="baseline-r4-pcm-tmp-20261208-f4487ab8"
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

CFG=json.loads('{"actualCasesSHA256":"d8a1a0da61960e37823c57c3ce33bfaf39e7302aae19ab2d5b01572dc5434305","additionalExpectedBodies":[{"basis":"Original executed controller body from exact original payload plus sealed manifest row; physical file not in the prior 198 raw body capture","bytes":78557,"path":"/Users/m1/builds/pinkha-next-atomic-storage-controls-r4-pcm-tmp-255b921a-f4487ab8/native-baseline-r4-pcm-tmp/evidence/baseline-r4-pcm-tmp-20261208-f4487ab8/executed-controller.py","previousPhysicalBodyCaptured":false,"sha256":"d9fe2ec4142b139cac6574717dc3a7c0522d5ee828f1db8e948321bc4ed6357c"},{"basis":"Expected body derived from the exact original terminal print expression and original 13a964a1 receipt; not a prior physical log observation","bytes":414,"path":"/Users/m1/builds/pinkha-next-atomic-storage-controls-r4-pcm-tmp-255b921a-f4487ab8/native-baseline-r4-pcm-tmp/baseline-r4-pcm-tmp-20261208-f4487ab8-supervisor.stdout","previousPhysicalBodyCaptured":false,"sha256":"1ba9c6bfa3a3f3b6a3f992e0bd51cc62552741d82396d383eb2c3fb59385890b"},{"basis":"Expected empty original controller stderr derived from original successful terminal control path and retained receipt; not a prior physical log observation","bytes":0,"path":"/Users/m1/builds/pinkha-next-atomic-storage-controls-r4-pcm-tmp-255b921a-f4487ab8/native-baseline-r4-pcm-tmp/baseline-r4-pcm-tmp-20261208-f4487ab8-supervisor.stderr","previousPhysicalBodyCaptured":false,"sha256":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"}],"additionalPhysicalPaths":["/Users/m1/builds/pinkha-next-atomic-storage-controls-r4-pcm-tmp-255b921a-f4487ab8/native-baseline-r4-pcm-tmp/evidence/baseline-r4-pcm-tmp-20261208-f4487ab8/executed-controller.py","/Users/m1/builds/pinkha-next-atomic-storage-controls-r4-pcm-tmp-255b921a-f4487ab8/native-baseline-r4-pcm-tmp/baseline-r4-pcm-tmp-20261208-f4487ab8-supervisor.stdout","/Users/m1/builds/pinkha-next-atomic-storage-controls-r4-pcm-tmp-255b921a-f4487ab8/native-baseline-r4-pcm-tmp/baseline-r4-pcm-tmp-20261208-f4487ab8-supervisor.stderr"],"allocation":"c99cf3d4961c315dfbed417c41766103be30d3bfec6f064172db069c1e5e6f82","archive":{"allMembersReadBack":true,"allOwnedCommandGroupsClosed":true,"archive":"/Users/m1/builds/pinkha-next-atomic-storage-controls-r4-pcm-tmp-255b921a-f4487ab8/native-baseline-r4-pcm-tmp/evidence/baseline-r4-pcm-tmp-20261208-f4487ab8/complete-phase.tar.gz","bytes":538324203,"fileBytes":929708641,"liveTreesStable":true,"manifest":"/Users/m1/builds/pinkha-next-atomic-storage-controls-r4-pcm-tmp-255b921a-f4487ab8/native-baseline-r4-pcm-tmp/evidence/baseline-r4-pcm-tmp-20261208-f4487ab8/complete-manifest.json","manifestSHA256":"1aac28717adceb8086e0be83db6dd2a7eb72e8347a42169aae71fa9a0afd7ab7","members":11888,"sha256":"682918412cb143080a1e8b74f712b4aa20ecd977f505d81eea61c541bd19219f"},"bindings":[[3,"pinkha-next-atomic-storage-255b921a-baseline-r4-pcm-tmp-20261208-f4487ab8-supervisor.json",1363,"57607d7aabbf26de0addb4bc380a00d6e26db69cc452d4a9ebb5febeccba297c",[420,501,20,1796704723537034519],"retainedRaw"],[3,"pinkha-next-atomic-storage-255b921a-baseline-r4-pcm-tmp-20261208-f4487ab8.json",59270,"ce68de9e9a72206577aa5a16345234e1941e5c8b804c4079e9ea18709183b6e1",[420,501,20,1796704723381324037],"retainedRaw"],[2,".atomic-storage-owner.json",1328,"338d4b5b5474c38b1a07f14dfef073e5ddad147999dee85643d0dd22655bbff9",[420,501,20,1796704723381893868],"retainedRaw"],[1,"baseline-r4-pcm-tmp-20261208-f4487ab8-supervisor.json",36324,"bd27ed9f1e7da2227aab1805871029c9fd8c53f46c81814dad45ad8327f59e68",[420,501,20,1796704723538154264],"retainedRaw"],[0,"actual-cases.json",29796,"bec6ca437b537af1ce997e3e69bba19052efb244be2bd3492a8511cf9a02b185",[420,501,20,1796704680465741957],"retainedRaw"],[0,"after-native-dependencies.json",549775,"f4ca5df30a4ccbc7875f129d65c6e89d6f13b353b010cae1c2798d1f85ec0bd9",[420,501,20,1796704698921805314],"retainedRaw"],[0,"after-native-pulse-git-tree.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704686232420171],"retainedRaw"],[0,"after-native-pulse-git-tree.stdout",27691,"3a6e107c1ecb87aae627042c30ffba55c78ca11a68149ac23d7281122ee93219",[420,501,20,1796704686263247143],"retainedRaw"],[0,"after-native-swift-log-git-tree.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704692329965776],"retainedRaw"],[0,"after-native-swift-log-git-tree.stdout",2988,"abf97c3bce8cfd7878f4f839819c422134e5206c5641d3efd6ba79134194fc13",[420,501,20,1796704692359556961],"retainedRaw"],[0,"after-native-swift-protobuf-git-tree.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704698355468352],"retainedRaw"],[0,"after-native-swift-protobuf-git-tree.stdout",82315,"65074fbdbb80f48458ecda17d6ebd1187e7e795f27e939042b92c337b851209f",[420,501,20,1796704698394206254],"retainedRaw"],[0,"before-native-dependencies.json",549775,"f4ca5df30a4ccbc7875f129d65c6e89d6f13b353b010cae1c2798d1f85ec0bd9",[420,501,20,1796704579545610659],"retainedRaw"],[0,"before-native-pulse-git-tree.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704574957001914],"retainedRaw"],[0,"before-native-pulse-git-tree.stdout",27691,"3a6e107c1ecb87aae627042c30ffba55c78ca11a68149ac23d7281122ee93219",[420,501,20,1796704574988424468],"retainedRaw"],[0,"before-native-swift-log-git-tree.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704577039673173],"retainedRaw"],[0,"before-native-swift-log-git-tree.stdout",2988,"abf97c3bce8cfd7878f4f839819c422134e5206c5641d3efd6ba79134194fc13",[420,501,20,1796704577070194855],"retainedRaw"],[0,"before-native-swift-protobuf-git-tree.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704579280419655],"retainedRaw"],[0,"before-native-swift-protobuf-git-tree.stdout",82315,"65074fbdbb80f48458ecda17d6ebd1187e7e795f27e939042b92c337b851209f",[420,501,20,1796704579311685543],"retainedRaw"],[0,"complete-manifest.json",4035809,"1aac28717adceb8086e0be83db6dd2a7eb72e8347a42169aae71fa9a0afd7ab7",[420,501,20,1796704700391796401],"retainedRaw"],[0,"executed-spec.json",9965,"ae65e483a970ca5fb9d0b5e4b125f4669bf591689399b4c55b4b5ca4853a62fa",[420,501,20,1796704552776646534],"retainedRaw"],[0,"execution-receipt-before-seal.json",4047747,"23cb2b67152302499ae8d2ec234ad649284e7f00708e2e1b128f8bcc42526122",[420,501,20,1796704699181652921],"retainedRaw"],[0,"native-lease-before-seal.json",8033,"8103b3b17e41ae1a561c4fd30057714308e86daab8aa23518b89d895e826c151",[420,501,20,1796704699186360071],"retainedRaw"],[0,"original-destinations.stderr",146,"f5c54659a707485f386c3306b6e74076d772dafcaaac272a5b1217ccc4126646",[420,501,20,1796704582280607030],"retainedRaw"],[0,"original-destinations.stdout",6543,"173192f44a62ce09feadeec2168988f1b3a2b55691a6296858f64446b230624f",[420,501,20,1796704582407295782],"retainedRaw"],[0,"original-native10.stderr",3033,"2d7cf32689096d46f40834db857065aeebe4a2f1f203c957e2036f2f17af690e",[420,501,20,1796704677337571293],"retainedRaw"],[0,"original-native10.stdout",655461,"9bcdee2107137accff465120bc572df8f012d64c73aa04ba26aa89e0461e09dd",[420,501,20,1796704678547774357],"retainedRaw"],[0,"original-resolve.stderr",146,"6969c080f787cc7a2273f404d6839f858ed0e4edb9c93e37549a312332092e98",[420,501,20,1796704572763625929],"retainedRaw"],[0,"original-resolve.stdout",1716,"9ccaaaa6bfc105ba0d30dfa293ba0d11609b9400a4aa538060a97e8c36839941",[420,501,20,1796704572854328144],"retainedRaw"],[0,"original-schemes.stderr",146,"7f101820a8be57ef322cd52fa37f8b76d3b91b249bbe08e51c1563006d317af4",[420,501,20,1796704580763525653],"retainedRaw"],[0,"original-schemes.stdout",98,"37ccb5d450b2de9c85818847eed65ba9633e4a9f8131ff812c4a37632d9c538f",[420,501,20,1796704580846510938],"retainedRaw"],[0,"original-xcode-help.stderr",24847,"4c0f1d25c362f0cdd828783321605d0d2ced90629fc66560286284b82182dc4b",[420,501,20,1796704555201683519],"retainedRaw"],[0,"original-xcode-help.stdout",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704554244267422],"retainedRaw"],[0,"read-1.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704552806485177],"retainedRaw"],[0,"read-1.stdout",110,"fef3a60849679a2aa5db941d5b3e3292d34671736ee9f7ba7cfcdfe4cdc073d0",[420,501,20,1796704552826813437],"retainedRaw"],[0,"read-10.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704573571340441],"retainedRaw"],[0,"read-10.stdout",132,"f985216176a57b18189341861f84140979e6d6e2aa7822fd7eb15f6103af6f36",[420,501,20,1796704573602491370],"retainedRaw"],[0,"read-11.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704573735659141],"retainedRaw"],[0,"read-11.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796704573765641117],"retainedRaw"],[0,"read-12.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704573938451245],"retainedRaw"],[0,"read-12.stdout",30,"46da89bff03615b6242c9a30442535bfc64579044e4ca58a2943d455d95affbd",[420,501,20,1796704573967700806],"retainedRaw"],[0,"read-13.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704574100624870],"retainedRaw"],[0,"read-13.stdout",41,"b20b037f96468abd37127adae11558d1c5e137d3ae845af0710cdd22ccce6c4b",[420,501,20,1796704574132877920],"retainedRaw"],[0,"read-14.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704574263682116],"retainedRaw"],[0,"read-14.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796704574293361176],"retainedRaw"],[0,"read-15.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704574457975668],"retainedRaw"],[0,"read-15.stdout",30,"46da89bff03615b6242c9a30442535bfc64579044e4ca58a2943d455d95affbd",[420,501,20,1796704574487049021],"retainedRaw"],[0,"read-16.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704574611883281],"retainedRaw"],[0,"read-16.stdout",41,"b20b037f96468abd37127adae11558d1c5e137d3ae845af0710cdd22ccce6c4b",[420,501,20,1796704574642527420],"retainedRaw"],[0,"read-17.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704574766989097],"retainedRaw"],[0,"read-17.stdout",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704574766933473],"retainedRaw"],[0,"read-18.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704575146621857],"retainedRaw"],[0,"read-18.stdout",41,"b7ca60a25aead2844ac66ea25189f3ccbf01c89f102e635015c6a3de3b1237b6",[420,501,20,1796704575177139872],"retainedRaw"],[0,"read-19.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704575299369058],"retainedRaw"],[0,"read-19.stdout",41,"741e06cd6eb839f1b44b5d5dd352bb2c743b1c869a89d7e553e9f01afa77909e",[420,501,20,1796704575330231655],"retainedRaw"],[0,"read-2.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704552918320066],"retainedRaw"],[0,"read-2.stdout",12,"c42316e609a7bc837c19fd213e9c8bb81b92613a194f5dab1f8cbc0efabb8f9b",[420,501,20,1796704552938535952],"retainedRaw"],[0,"read-20.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704575489880373],"retainedRaw"],[0,"read-20.stdout",6,"2ed27c1421e6928dbe13dbfdb5c59e1045b30341fe7ebe05700006bc5ac572c0",[420,501,20,1796704575519843681],"retainedRaw"],[0,"read-21.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704575644795315],"retainedRaw"],[0,"read-21.stdout",136,"31bd597c07647e9fee58547e988473a1dc55f89fa5f1a7217ff73f245af7b7bc",[420,501,20,1796704575674231084],"retainedRaw"],[0,"read-22.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704575809356265],"retainedRaw"],[0,"read-22.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796704575839114491],"retainedRaw"],[0,"read-23.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704576001553282],"retainedRaw"],[0,"read-23.stdout",35,"65d64e0eb42aa6bb704baa26b6dc4d18744ef844ab7fff77ff03c104f012042f",[420,501,20,1796704576031408258],"retainedRaw"],[0,"read-24.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704576157028973],"retainedRaw"],[0,"read-24.stdout",41,"741e06cd6eb839f1b44b5d5dd352bb2c743b1c869a89d7e553e9f01afa77909e",[420,501,20,1796704576187034031],"retainedRaw"],[0,"read-25.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704576311335918],"retainedRaw"],[0,"read-25.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796704576340117356],"retainedRaw"],[0,"read-26.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704576509568664],"retainedRaw"],[0,"read-26.stdout",35,"65d64e0eb42aa6bb704baa26b6dc4d18744ef844ab7fff77ff03c104f012042f",[420,501,20,1796704576540076554],"retainedRaw"],[0,"read-27.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704576673329741],"retainedRaw"],[0,"read-27.stdout",41,"741e06cd6eb839f1b44b5d5dd352bb2c743b1c869a89d7e553e9f01afa77909e",[420,501,20,1796704576704852044],"retainedRaw"],[0,"read-28.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704576838258689],"retainedRaw"],[0,"read-28.stdout",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704576838205356],"retainedRaw"],[0,"read-29.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704577210193518],"retainedRaw"],[0,"read-29.stdout",41,"fe7f84c60c3c716739a959417c2d3aa184241caa640264790c0cb79a042e38d7",[420,501,20,1796704577240209285],"retainedRaw"],[0,"read-3.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704553194574447],"retainedRaw"],[0,"read-3.stdout",33,"694b44731d0b415c5b11d844151e466d7f5e200a95627efda377f232f1a6ab77",[420,501,20,1796704553455367302],"retainedRaw"],[0,"read-30.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704577375519881],"retainedRaw"],[0,"read-30.stdout",41,"b543506577c8639549addb4b7101dc78e51e71a3e8a29c536f668ad58714cade",[420,501,20,1796704577407539308],"retainedRaw"],[0,"read-31.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704577577024448],"retainedRaw"],[0,"read-31.stdout",6,"2ed27c1421e6928dbe13dbfdb5c59e1045b30341fe7ebe05700006bc5ac572c0",[420,501,20,1796704577606399009],"retainedRaw"],[0,"read-32.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704577743650432],"retainedRaw"],[0,"read-32.stdout",141,"382fcaea5b911275017e8286ed0c27ccef6155f8894974c7be618be64231c1a7",[420,501,20,1796704577772481745],"retainedRaw"],[0,"read-33.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704577908463589],"retainedRaw"],[0,"read-33.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796704577937906566],"retainedRaw"],[0,"read-34.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704578115270178],"retainedRaw"],[0,"read-34.stdout",40,"bfa038a4f7986e14baf16700e3973f56b9f3a5b0262f93ffc58cf44c39065214",[420,501,20,1796704578145414778],"retainedRaw"],[0,"read-35.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704578279585421],"retainedRaw"],[0,"read-35.stdout",41,"b543506577c8639549addb4b7101dc78e51e71a3e8a29c536f668ad58714cade",[420,501,20,1796704578310654810],"retainedRaw"],[0,"read-36.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704578443868205],"retainedRaw"],[0,"read-36.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796704578473719473],"retainedRaw"],[0,"read-37.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704578652116290],"retainedRaw"],[0,"read-37.stdout",40,"bfa038a4f7986e14baf16700e3973f56b9f3a5b0262f93ffc58cf44c39065214",[420,501,20,1796704578681117685],"retainedRaw"],[0,"read-38.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704578816780614],"retainedRaw"],[0,"read-38.stdout",41,"b543506577c8639549addb4b7101dc78e51e71a3e8a29c536f668ad58714cade",[420,501,20,1796704578847465462],"retainedRaw"],[0,"read-39.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704578976625289],"retainedRaw"],[0,"read-39.stdout",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704578976574789],"retainedRaw"],[0,"read-4.stderr",30,"bbc8b176d3c74d4c5a7fd00b40280f98168e116d5272273bfe8e71407625540e",[420,501,20,1796704553776090731],"retainedRaw"],[0,"read-4.stdout",98,"04630ab8fa201f57c63c59730e638135e32584a97e16e004a417eb8ed283dc83",[420,501,20,1796704553813419389],"retainedRaw"],[0,"read-40.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704582748264222],"retainedRaw"],[0,"read-40.stdout",110,"fef3a60849679a2aa5db941d5b3e3292d34671736ee9f7ba7cfcdfe4cdc073d0",[420,501,20,1796704582773204966],"retainedRaw"],[0,"read-41.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704582998157073],"retainedRaw"],[0,"read-41.stdout",12,"c42316e609a7bc837c19fd213e9c8bb81b92613a194f5dab1f8cbc0efabb8f9b",[420,501,20,1796704583022698485],"retainedRaw"],[0,"read-42.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704680661754502],"retainedRaw"],[0,"read-42.stdout",41,"dbff78486effba1dbfef4f5d83b764285cf9f7e2853e860c3a1892a22b7831e5",[420,501,20,1796704680694994383],"retainedRaw"],[0,"read-43.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704681185185952],"retainedRaw"],[0,"read-43.stdout",41,"b20b037f96468abd37127adae11558d1c5e137d3ae845af0710cdd22ccce6c4b",[420,501,20,1796704681215663051],"retainedRaw"],[0,"read-44.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704681700922305],"retainedRaw"],[0,"read-44.stdout",6,"2ed27c1421e6928dbe13dbfdb5c59e1045b30341fe7ebe05700006bc5ac572c0",[420,501,20,1796704681729167537],"retainedRaw"],[0,"read-45.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704682206299112],"retainedRaw"],[0,"read-45.stdout",132,"f985216176a57b18189341861f84140979e6d6e2aa7822fd7eb15f6103af6f36",[420,501,20,1796704682236380588],"retainedRaw"],[0,"read-46.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704682718336437],"retainedRaw"],[0,"read-46.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796704682747020126],"retainedRaw"],[0,"read-47.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704683220468631],"retainedRaw"],[0,"read-47.stdout",30,"46da89bff03615b6242c9a30442535bfc64579044e4ca58a2943d455d95affbd",[420,501,20,1796704683248892820],"retainedRaw"],[0,"read-48.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704683720915914],"retainedRaw"],[0,"read-48.stdout",41,"b20b037f96468abd37127adae11558d1c5e137d3ae845af0710cdd22ccce6c4b",[420,501,20,1796704683749961934],"retainedRaw"],[0,"read-49.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704684221888028],"retainedRaw"],[0,"read-49.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796704684250590800],"retainedRaw"],[0,"read-5.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704553938567938],"retainedRaw"],[0,"read-5.stdout",64,"98ec1edfdd0153a7f67baccc3fc2481b06de7a75d245263efaab2412ee753e57",[420,501,20,1796704553965787590],"retainedRaw"],[0,"read-50.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704684727221668],"retainedRaw"],[0,"read-50.stdout",30,"46da89bff03615b6242c9a30442535bfc64579044e4ca58a2943d455d95affbd",[420,501,20,1796704684754867986],"retainedRaw"],[0,"read-51.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704685226157207],"retainedRaw"],[0,"read-51.stdout",41,"b20b037f96468abd37127adae11558d1c5e137d3ae845af0710cdd22ccce6c4b",[420,501,20,1796704685255863017],"retainedRaw"],[0,"read-52.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704685728014235],"retainedRaw"],[0,"read-52.stdout",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704685727952777],"retainedRaw"],[0,"read-53.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704686767241663],"retainedRaw"],[0,"read-53.stdout",41,"b7ca60a25aead2844ac66ea25189f3ccbf01c89f102e635015c6a3de3b1237b6",[420,501,20,1796704686795582811],"retainedRaw"],[0,"read-54.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704687270304103],"retainedRaw"],[0,"read-54.stdout",41,"741e06cd6eb839f1b44b5d5dd352bb2c743b1c869a89d7e553e9f01afa77909e",[420,501,20,1796704687299976413],"retainedRaw"],[0,"read-55.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704687782372261],"retainedRaw"],[0,"read-55.stdout",6,"2ed27c1421e6928dbe13dbfdb5c59e1045b30341fe7ebe05700006bc5ac572c0",[420,501,20,1796704687811170658],"retainedRaw"],[0,"read-56.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704688291092723],"retainedRaw"],[0,"read-56.stdout",136,"31bd597c07647e9fee58547e988473a1dc55f89fa5f1a7217ff73f245af7b7bc",[420,501,20,1796704688320707533],"retainedRaw"],[0,"read-57.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704688794717702],"retainedRaw"],[0,"read-57.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796704688823319808],"retainedRaw"],[0,"read-58.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704689296591063],"retainedRaw"],[0,"read-58.stdout",35,"65d64e0eb42aa6bb704baa26b6dc4d18744ef844ab7fff77ff03c104f012042f",[420,501,20,1796704689324278339],"retainedRaw"],[0,"read-59.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704689807467850],"retainedRaw"],[0,"read-59.stdout",41,"741e06cd6eb839f1b44b5d5dd352bb2c743b1c869a89d7e553e9f01afa77909e",[420,501,20,1796704689837124160],"retainedRaw"],[0,"read-6.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704554087814776],"retainedRaw"],[0,"read-6.stdout",99,"7da0fd6d11521838939c36a6c45bfaeb893ecd0f8db281f9093f2c93af465ed1",[420,501,20,1796704554111971814],"retainedRaw"],[0,"read-60.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704690309054338],"retainedRaw"],[0,"read-60.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796704690339121814],"retainedRaw"],[0,"read-61.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704690819183920],"retainedRaw"],[0,"read-61.stdout",35,"65d64e0eb42aa6bb704baa26b6dc4d18744ef844ab7fff77ff03c104f012042f",[420,501,20,1796704690848447898],"retainedRaw"],[0,"read-62.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704691324970308],"retainedRaw"],[0,"read-62.stdout",41,"741e06cd6eb839f1b44b5d5dd352bb2c743b1c869a89d7e553e9f01afa77909e",[420,501,20,1796704691356621695],"retainedRaw"],[0,"read-63.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704691828332539],"retainedRaw"],[0,"read-63.stdout",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704691828289039],"retainedRaw"],[0,"read-64.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704692840348023],"retainedRaw"],[0,"read-64.stdout",41,"fe7f84c60c3c716739a959417c2d3aa184241caa640264790c0cb79a042e38d7",[420,501,20,1796704692868529838],"retainedRaw"],[0,"read-65.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704693340888473],"retainedRaw"],[0,"read-65.stdout",41,"b543506577c8639549addb4b7101dc78e51e71a3e8a29c536f668ad58714cade",[420,501,20,1796704693372302069],"retainedRaw"],[0,"read-66.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704693853683170],"retainedRaw"],[0,"read-66.stdout",6,"2ed27c1421e6928dbe13dbfdb5c59e1045b30341fe7ebe05700006bc5ac572c0",[420,501,20,1796704693882588525],"retainedRaw"],[0,"read-67.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704694357392026],"retainedRaw"],[0,"read-67.stdout",141,"382fcaea5b911275017e8286ed0c27ccef6155f8894974c7be618be64231c1a7",[420,501,20,1796704694385748465],"retainedRaw"],[0,"read-68.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704694860448924],"retainedRaw"],[0,"read-68.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796704694892785391],"retainedRaw"],[0,"read-69.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704695358363508],"retainedRaw"],[0,"read-69.stdout",40,"bfa038a4f7986e14baf16700e3973f56b9f3a5b0262f93ffc58cf44c39065214",[420,501,20,1796704695385790076],"retainedRaw"],[0,"read-7.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704573046026288],"retainedRaw"],[0,"read-7.stdout",41,"dbff78486effba1dbfef4f5d83b764285cf9f7e2853e860c3a1892a22b7831e5",[420,501,20,1796704573077269426],"retainedRaw"],[0,"read-70.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704695697625037],"retainedRaw"],[0,"read-70.stdout",41,"b543506577c8639549addb4b7101dc78e51e71a3e8a29c536f668ad58714cade",[420,501,20,1796704695730360919],"retainedRaw"],[0,"read-71.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704696209267113],"retainedRaw"],[0,"read-71.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796704696237624678],"retainedRaw"],[0,"read-72.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704696740221161],"retainedRaw"],[0,"read-72.stdout",40,"bfa038a4f7986e14baf16700e3973f56b9f3a5b0262f93ffc58cf44c39065214",[420,501,20,1796704696768554726],"retainedRaw"],[0,"read-73.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704697264900650],"retainedRaw"],[0,"read-73.stdout",41,"b543506577c8639549addb4b7101dc78e51e71a3e8a29c536f668ad58714cade",[420,501,20,1796704697308850117],"retainedRaw"],[0,"read-74.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704697819863611],"retainedRaw"],[0,"read-74.stdout",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704697819807070],"retainedRaw"],[0,"read-8.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704573208752869],"retainedRaw"],[0,"read-8.stdout",41,"b20b037f96468abd37127adae11558d1c5e137d3ae845af0710cdd22ccce6c4b",[420,501,20,1796704573241495794],"retainedRaw"],[0,"read-9.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704573410875560],"retainedRaw"],[0,"read-9.stdout",6,"2ed27c1421e6928dbe13dbfdb5c59e1045b30341fe7ebe05700006bc5ac572c0",[420,501,20,1796704573440607869],"retainedRaw"],[0,"receipt.json",4049040,"13a964a1b437e9aaa61d382f07dee77b850eff6bd0b6bf84ea228b48de9e9294",[420,501,20,1796704723470662424],"retainedRaw"],[0,"resolved-pin-after.json",1276,"d896006729148d6be844b5f029f0f8da3bd606392606076698b1ddb38d8926ce",[420,501,20,1796704698989500988],"retainedRaw"],[0,"resolved-pin-before.json",1276,"d896006729148d6be844b5f029f0f8da3bd606392606076698b1ddb38d8926ce",[420,501,20,1796704572999373123],"retainedRaw"],[0,"resolver-outputs-after.json",42501,"42b6c2e7dbc07168e9ae482cab92307ab875a6a39798fa6fd778d3e7e74bfe6a",[420,501,20,1796704698989213739],"retainedRaw"],[0,"resolver-outputs-before.json",42501,"42b6c2e7dbc07168e9ae482cab92307ab875a6a39798fa6fd778d3e7e74bfe6a",[420,501,20,1796704579610377510],"retainedRaw"],[0,"root-allocation.json",1094,"c99cf3d4961c315dfbed417c41766103be30d3bfec6f064172db069c1e5e6f82",[420,501,20,1796704552776904575],"retainedRaw"],[0,"seal-readback.json",725,"3bca6b4f15d96a47798801acf6262618f9a450f5e2985b262d0ce6cdd4c035c2",[420,501,20,1796704723286436212],"retainedRaw"],[0,"source-after-final.json",19073,"4c36743664657bc25e87f13d07ee54b0512d35db2773fdb95d48d53371f31547",[420,501,20,1796704699097043226],"retainedRaw"],[0,"source-after.json",19073,"4c36743664657bc25e87f13d07ee54b0512d35db2773fdb95d48d53371f31547",[420,501,20,1796704698999765284],"retainedRaw"],[0,"source-before.json",19073,"4c36743664657bc25e87f13d07ee54b0512d35db2773fdb95d48d53371f31547",[420,501,20,1796704553119911924],"retainedRaw"],[0,"workspace-owner-before-seal.json",358,"2b0525716354e8e7161330ecee44ddf54a153a9b6bfc05387e3e061bafea52dd",[420,501,20,1796704699186236446],"retainedRaw"],[0,"xcresult-attachments.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704680027258534],"retainedRaw"],[0,"xcresult-attachments.stdout",4117,"570f23752599d0b5dcd3920d50027f812404952781551dff78e24a8c27efc8c5",[420,501,20,1796704680083722664],"retainedRaw"],[0,"xcresult-summary.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704678946025632],"retainedRaw"],[0,"xcresult-summary.stdout",6071,"dc345a5bea9f8ebd141e3ee8c114a4c2b04c5162f15f600427735766d0a0f0b0",[420,501,20,1796704679151569476],"retainedRaw"],[0,"xcresult-tests.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796704679477616553],"retainedRaw"],[0,"xcresult-tests.stdout",18720,"2277fa3806c598201f6d4283c839f2976a32ac44327d434270e44f4c81a0f15e",[420,501,20,1796704679526522169],"retainedRaw"],[1,"inputs/canonical-phase-accounting-r2.py",6408,"77ffe2813a58313da5620b0a7681f3547275751c8256cd0a97235bc240a3c5d6",null,"wireControl"],[1,"inputs/canonical-phase-proof-inputs/legacy-native03-current-closure.json",7494,"736b12c745016f95dfab3ec91c0d23b5861fd6a53a745a2a668fbf5db3e7ed02",null,"wireControl"],[1,"inputs/canonical-phase-proof-inputs/legacy-primary.json",29808,"e7bf5b30044e114eae4efb441f86daa0adecd12a3ee721030c661b9f405e4448",null,"wireControl"],[1,"inputs/canonical-phase-proof-inputs/root-cold-r4-receipt.json",11508,"5e74175d5a92828b1b988b3cc2b7d06807564d0d457ab43d10fc930c434a6415",null,"wireControl"],[1,"inputs/original-App-Package.resolved",21317,"3c30632004f2af9072f76d4cd8b4344a811027e8670cd2b6c500fc2c52d80cc9",null,"wireControl"],[1,"inputs/original-dependency-git-map.json",216553,"f63e585e4308c82276910f8a1a9ea6d1fca0e715e3a64a40341519d78b5bd82c",null,"wireControl"],[1,"inputs/original-package-inputs.json",204187,"86f43397c34d506540dbe14cabe2e3ba8e692c91307ef4586a799e4b5bac0c30",null,"wireControl"],[1,"inputs/original-target-membership.json",6522,"c692b0761c86bcd97d75284ff1f952eb0d5ed70f800aba1a79a4151f3975bcc7",null,"wireControl"],[1,"inputs/root-native-preparation-source-allocation.json",1965,"c4b59f273f5c3c8f6dace25bd2b0811a51b0d3cd3a672a80ff346948d1aab0a3",null,"wireControl"],[1,"inputs/root-product-source-allocation.json",1649,"65ec2f5408df6680816029f7ac52bbc096c74ddbf495b19bacb1330e86761cdc",null,"wireControl"],[1,"native-spec.json",9965,"ae65e483a970ca5fb9d0b5e4b125f4669bf591689399b4c55b4b5ca4853a62fa",null,"wireControl"],[1,"remote_supervisor.py",19769,"df7b39d4287f5ca202ae499583cb6b00c40fb7e5adbb70df752533216943fdaa",null,"wireControl"],[1,"root-allocation.json",1094,"c99cf3d4961c315dfbed417c41766103be30d3bfec6f064172db069c1e5e6f82",null,"wireControl"],[1,"run_original_anytypecore_baseline.py",78557,"d9fe2ec4142b139cac6574717dc3a7c0522d5ee828f1db8e948321bc4ed6357c",null,"wireControl"],[0,"native-attachments/02E230DA-0071-44FB-9525-D1171137F70C.txt",534,"9b04ca2b33d6744e7f698c9164045fd4125b1c30de90388ed1ec6732eb3c8041",null,"wireWitness"],[0,"native-attachments/0ACEB7F5-CDC4-446D-B2D5-5B515B188937.txt",897,"d07323da383d5b3378a4cd457ef7047a6c8727137d29a78abdeb484e35a9c45e",null,"wireWitness"],[0,"native-attachments/20589F8A-D848-4C8F-A637-538D69005717.txt",485,"94c66f2a9b00f25d0505693509994f74cd0e2266d2ac6181b782769cba422bd5",null,"wireWitness"],[0,"native-attachments/27CC079E-14A8-4042-9CEC-CCCA205188DA.txt",352,"091b0b931976edd1671ac671b9f3b49f437a8e60f563aa80621c5e6856b34bbf",null,"wireWitness"],[0,"native-attachments/3B04E885-50B2-4958-9B8C-3235C95F7EFD.txt",593,"839e5a0f2b49e68774b459a3321d9491dd53c9fbe4f136b5c217d4d23523460d",null,"wireWitness"],[0,"native-attachments/56A73A7B-9885-4864-A3C0-412F00E5317F.txt",489,"479f3211b28915e0521d211fa8ae06c3f1621c8cae1b05db77591b91cc519e44",null,"wireWitness"],[0,"native-attachments/5B9BA6CB-50E8-441A-A779-E0EAB05E393E.txt",453,"6febec2035eef919602a8a5c74da7653f4b7c09f22da311ef3137e4e5115f34f",null,"wireWitness"],[0,"native-attachments/65EAB262-EAEC-4D4E-92FA-801799B909F7.txt",491,"f6fa3ef39c83b81955022001624f8b1e88fd67243cf3b43bc50c9587f2aed25a",null,"wireWitness"],[0,"native-attachments/67F81916-592A-4152-9960-AAAED21B3C2E.txt",752,"527a598b5e8aa90c4d55e2adf182443fe2973397a71b8918e564fa8d7e345f22",null,"wireWitness"],[0,"native-attachments/6DF51741-A224-48D7-89E3-7C8F0D327F83.txt",553,"1c5ff36135c50fb7856663ad10fa646168ac968f06188392be237bf1155dad3a",null,"wireWitness"],[0,"native-attachments/8413B8D4-5B8E-46B0-9C23-59AA8217A95F.txt",303,"9d1eda3262d48d4c05db6017b6c2a91791c0cfb27bb2c4eb5e1d1727f864bf1d",null,"wireWitness"],[0,"native-attachments/899871A0-B36B-44AC-A826-9E8B689F7F04.txt",494,"ec04fd23f8dded6fef7ea95271d9668c128bcadc8abf8979bc986c624437eea2",null,"wireWitness"],[0,"native-attachments/929C43DF-5324-4746-8170-BED310573093.txt",488,"3e2ea5b17400899a4a386e21a905bad84a3808c42b1da0798a8808cfc423afb1",null,"wireWitness"],[0,"native-attachments/9FF1A2A6-B0FB-40AD-BD91-E781155A5325.txt",919,"2225802d6e361d8d8dab1a75475328103ced225c4268c91f0627314154ac58df",null,"wireWitness"],[0,"native-attachments/A39F57A5-3DC4-48DF-ADC5-500F064079E8.txt",575,"5589158375747fc5ef99e1ea3280fcea927c4ba4d31b4dd80e3c3a1a5563277a",null,"wireWitness"],[0,"native-attachments/A7C432C3-7E25-4D2D-AB31-D11591C33952.txt",447,"f12b7d31e3472292376b9e8cc90496c30414732eee1e32b933b31dfbc6df632c",null,"wireWitness"],[0,"native-attachments/B739C08C-B0FE-4A8C-BCE2-567171FB3282.txt",449,"c89c1f9651449de6534920bd912f200b14f7e05cf50854a879750cf7928b7267",null,"wireWitness"],[0,"native-attachments/CB536182-58EB-4B55-8E7E-8F71C305850F.txt",453,"f7ca61270e8ed433fe30e5fa792d6889c7092de81205c242bb44e8f4ddb60d77",null,"wireWitness"],[0,"native-attachments/CCFFA06D-745A-4AAE-9D42-0D02D5AE66DE.txt",732,"619a549456182ed6f38b6adf2c22cfe6e9b94e89f979e4238fc43ab979dbff5d",null,"wireWitness"],[0,"native-attachments/E7C55E5F-ADCE-455B-AE1C-4FC127FBA353.txt",491,"b4df91c0f5efe3c1b96cef4abad101c1b46f2e4a8661f6f564eff4e17b72878f",null,"wireWitness"],[0,"native-attachments/EC1D9C5A-125F-46B1-873F-7CE3E4615F1B.txt",279,"d3c8b79f506612958964fe75842e79d5643ff343c4078f4f093a60281b4b1ed9",null,"wireWitness"],[0,"native-attachments/manifest.json",11803,"c8be9daeb10abbf148761ada24bef9c3bba2250ed40179d83a070dcd186c088e",null,"wireWitness"],[0,"executed-controller.py",78557,"d9fe2ec4142b139cac6574717dc3a7c0522d5ee828f1db8e948321bc4ed6357c",null,"wireControl"],[1,"baseline-r4-pcm-tmp-20261208-f4487ab8-supervisor.stdout",414,"1ba9c6bfa3a3f3b6a3f992e0bd51cc62552741d82396d383eb2c3fb59385890b",null,"wireControl"],[1,"baseline-r4-pcm-tmp-20261208-f4487ab8-supervisor.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",null,"wireControl"]],"bootstrapPayloadSHA256":"5964f8d6b95555985b778894c58413c6e5ab10a9a7a3ff40c81dae8f0601e0cf","bootstrapProducerSHA256":"2af89afe4452788bdb3f3434c3dc05f156d7eb91fa7e454488d1a532cbae3417","bootstrapRootAuthorizationReference":"26f71a5f22ad07c4c48ae89cdc0b313aca3209e9e6fe3a513e167cf17d3b8aab","controller":"d9fe2ec4142b139cac6574717dc3a7c0522d5ee828f1db8e948321bc4ed6357c","expectedCases":["AtomicStorageReleaseTests/testAssigningTheSameInstanceDoesNotReleaseItBeforeLaterRemoval()","AtomicStorageReleaseTests/testConcurrentOriginalSetGetAndAccessKeepWholeValuesAndReleaseEveryReference()","AtomicStorageReleaseTests/testDeinitCanCompleteAnotherOriginalSetterBeforeTheFirstSetterReturns()","AtomicStorageReleaseTests/testEveryReferenceInAReplacedArrayCanObserveTheNewOrderedValue()","AtomicStorageReleaseTests/testGetterSnapshotKeepsTheOldReferenceAliveUntilItsOwnerReleasesIt()","AtomicStorageReleaseTests/testNilSetterReleasesTheLastOptionalReferenceAfterUnlock()","AtomicStorageReleaseTests/testNonoptionalReferenceSetterPermitsReentryDuringDeinit()","AtomicStorageReleaseTests/testOriginalAccessKeepsItsMutationAndReturnValueSerializedWithTheSetter()","AtomicStorageReleaseTests/testReferenceInsideAValueIsReleasedAfterUnlock()","AtomicStorageReleaseTests/testSequentialSettersReleaseEachReplacedReferenceAfterUnlock()"],"labels":["read-1","read-2","read-3","read-4","read-5","read-6","original-xcode-help","original-resolve","read-7","read-8","read-9","read-10","read-11","read-12","read-13","read-14","read-15","read-16","read-17","before-native-pulse-git-tree","read-18","read-19","read-20","read-21","read-22","read-23","read-24","read-25","read-26","read-27","read-28","before-native-swift-log-git-tree","read-29","read-30","read-31","read-32","read-33","read-34","read-35","read-36","read-37","read-38","read-39","before-native-swift-protobuf-git-tree","original-schemes","original-destinations","read-40","read-41","original-native10","xcresult-summary","xcresult-tests","xcresult-attachments","read-42","read-43","read-44","read-45","read-46","read-47","read-48","read-49","read-50","read-51","read-52","after-native-pulse-git-tree","read-53","read-54","read-55","read-56","read-57","read-58","read-59","read-60","read-61","read-62","read-63","after-native-swift-log-git-tree","read-64","read-65","read-66","read-67","read-68","read-69","read-70","read-71","read-72","read-73","read-74","after-native-swift-protobuf-git-tree"],"originalPayloadPaths":["inputs/canonical-phase-accounting-r2.py","inputs/canonical-phase-proof-inputs/legacy-native03-current-closure.json","inputs/canonical-phase-proof-inputs/legacy-primary.json","inputs/canonical-phase-proof-inputs/root-cold-r4-receipt.json","inputs/original-App-Package.resolved","inputs/original-dependency-git-map.json","inputs/original-package-inputs.json","inputs/original-target-membership.json","inputs/root-native-preparation-source-allocation.json","inputs/root-product-source-allocation.json","native-spec.json","remote_supervisor.py","root-allocation.json","run_original_anytypecore_baseline.py"],"processPIDs":[90585,90598,90599,90600,90602,90604,90605,90607,90611,90618,90893,90895,90898,90903,90905,90906,90907,90909,90912,90922,90925,90926,90927,90928,90929,90932,90936,90937,90939,90942,90945,90947,90950,90952,90953,90954,90961,90968,90973,90975,90976,90979,90981,90983,90987,90988,90990,91000,91008,91009,91010,91734,91737,91739,91740,91742,91743,91746,91751,91752,91754,91756,91758,91759,91761,91762,91763,91765,91769,91771,91772,91776,91777,91778,91781,91782,91784,91785,91787,91788,91790,91791,91793,91796,91797,91799,91800,91802,91809,91811],"readerPID":34939,"retainedRawBytes":14475093,"retainedRawCount":198,"retainedRawEnvelope":{"bytes":19421264,"gitBlobSHA":"0d5a6294f004f2513228fb703ad002c9c46bbc5a","path":"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/baseline-r4-actual-result-observation-r1/actual-failure-mac1-r2.stdout","sha256":"ad9c659274ce6c7a84ca5ce830ac4257ecee80a279c5fe79af3159e84b879deb"},"retainedRawReadback":{"bytes":164327,"gitBlobSHA":"893f3867af990a2f8f2d696fa2ee5c3af932d6f3","path":"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/baseline-r4-actual-result-observation-r1/complete-original-raw-readback-r4.json","sha256":"dcb5efdd101bfb66de6ef655edb21a7f859bf5fe6807ee556f32c2dbb62c6caa"},"roots":["/Users/m1/builds/pinkha-next-atomic-storage-controls-r4-pcm-tmp-255b921a-f4487ab8/native-baseline-r4-pcm-tmp/evidence/baseline-r4-pcm-tmp-20261208-f4487ab8","/Users/m1/builds/pinkha-next-atomic-storage-controls-r4-pcm-tmp-255b921a-f4487ab8/native-baseline-r4-pcm-tmp","/Users/m1/builds/pinkha-next-atomic-storage-baseline-r4-pcm-tmp-255b921a-f4487ab8","/Users/m1/.local/state/mac-storage/leases"],"source":"523cfc1622fa9b7ea749fb4b95b0f8f6d614e771","spec":"ae65e483a970ca5fb9d0b5e4b125f4669bf591689399b4c55b4b5ca4853a62fa","wireBytes":718799,"wireCount":39,"witnessBytes":23032,"witnessCount":22,"wrapperBudgetFailure":{"erasedByCustody":false,"wrapperAllowanceBytes":25165824,"wrapperKernelMaxRSSBytes":33161216,"wrapperMemoryBudgetExceeded":true},"xcresultBytes":116258573,"xcresultFiles":2040}')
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
assert len(bound)==237 and len(retained_raw)==198 and sum(x["bytes"] for x in retained_raw.values())==14475093
assert len(wire_expected)==39 and sum(x["bytes"] for x in wire_expected.values())==718799
assert len(witness_expected)==22 and sum(x["bytes"] for x in witness_expected.values())==23032


# This original reader is bound to the actual ended Atomic baseline10 result.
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
assert r["status"]=="ACTUAL_BASELINE_RESULT_RETAINED_ALL_CUSTODY_CLOSED" and r["exit"]==65
assert r["resolveDispatched"] is True and r["resolveExit"]==0
assert r["nativeDispatched"] is True and r.get("nativeExit")==65
assert r["tests_run"]==10 and r["fixtureMethods"]==10 and r["nativeAcceptance"] is False
cases=r["actualCases"]
assert hashlib.sha256(json.dumps(cases,sort_keys=True,separators=(",",":")).encode()).hexdigest()==CFG["actualCasesSHA256"]
assert cases["expected"]==CFG["expectedCases"] and len(cases["cases"])==cases["actualNativeCaseNodes"]==10
assert cases["complete10"] is True and not cases["unexpectedCases"]
assert cases["counts"]=={"failedTests":7,"passedTests":3,"skippedTests":0,"totalTestCount":10}
assert cases["rawNativeExit"]==65 and cases["baselineFailureAssumed"] is False and cases["nativeAcceptance"] is False
assert cases["exportedWitnessContentQualified"] is False and cases["attachmentExportExit"]==0
assert r["sourceStable"] is True and r["sourceBefore"]==r["sourceAfter"]
assert r["dependenciesStable"] is True and r["originalPinStable"] is True and r["resolverOutputsStable"] is True
assert r["sourceAndDependencyProofComplete"] is True and r["originalPackageManifestUnchanged"] is True
assert r["custodyComplete"] is True and r["completeCustody"]==CFG["archive"]
# This is the retained producer observation, not permission to reuse its cache.
assert r["cacheReuseSafe"] is True and r["pendingCandidateAuthorized"] is False and r["futureCandidateAuthorized"] is False
assert r["innerChildrenClosed"] is True and r["allActualChildrenClosed"] is True and r["closure_pending"] is False
assert not any(r.get(k) for k in ("cleanupErrors","custodyError","terminalWriteError","finalEvidenceError","error","traceback"))
assert s["allOriginalProcessesClosed"] is True and s["exitCode"]==65
assert s["status"]=="ORIGINAL_RESULT_RETAINED_ALL_OWNED_CLOSED" and s["launchIdentityUnknown"] is False
assert s["controllerForceKilled"] is False and s["nonzeroGroupSignals"] is False and not s["outputCloseErrors"]
assert s["controllerPID"]==s["controllerPGID"]==r["controller_pid"]==r["controller_pgid"]==90598
assert s["wrapperPID"]==s["wrapperPGID"]==90585
assert s["wrapperMemoryBudgetExceeded"] is True and s["wrapperKernelMaxRSSBytes"]==33161216
for lease in (l,sl):
    assert lease["state"]=="finished" and lease["closure_pending"] is False and lease["closure_state"]=="verified"
assert l["pid"]==l["pgid"]==90598 and sl["pid"]==sl["pgid"]==90585
assert l["workspace"]==str(WORK) and sl["workspace"]==str(OLD)
assert l["exit"]==sl["exit_code"]==65 and l["cache_reuse_safe"] is True
assert sl["estimate_memory_bytes"]==CFG["wrapperBudgetFailure"]["wrapperAllowanceBytes"]==24*MIB
assert r["finishedLeaseSHA256"]==CFG["expected"][str(lp)]
owner_path=WORK/".atomic-storage-owner.json"
owner=json.loads(read(owner_path,CFG["expected"][str(owner_path)])[0])
assert owner["agent_id"]==AGENT and owner["conversation_id"]==CONV and owner["attempt"]==ATTEMPT
assert owner["source"]==CFG["source"] and owner["cacheReuseSafe"] is True and owner["phaseFinished"] is True
assert r["terminalWorkspaceOwnerSHA256"]==CFG["expected"][str(owner_path)]
labels=CFG["labels"]
assert [x["label"] for x in r["commands"]]==labels and len(r["actualChildClosure"])==88
pairs=[("actual-supervisor",90585,90585),("actual-controller",90598,90598)]
for x in r["commands"]:
    assert x["parentReaped"] and x["signalAuthorityRetired"] and x["closureVerified"]
    assert x["pidAbsent"] and x["groupAbsent"] and not x.get("launchIdentityUnknown")
    assert not x["outputCloseErrors"]
    pairs.append((x["label"],x["pid"],x["pgid"]))
assert [x[1] for x in pairs]==CFG["processPIDs"]
native_commands=[x for x in r["commands"] if x["label"]=="original-native10"]
assert len(native_commands)==1
native=native_commands[0]
assert native["exit"]==65 and not native.get("interruption") and not native.get("cleanup")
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
assert manifest["members"]==11888 and manifest["actualCases"]==cases
assert manifest["nativeDispatched"] is True and manifest["nativeExit"]==65
assert manifest["sourceDirectoryPresent"] and manifest["cacheDirectoryPresent"] and manifest["originalSource69Materialized"]
assert manifest["metadataRestoreQualification"] is False
ROOTS={"original-source":WORK/"source","original-private-cache":WORK/"cache","frozen-controls":OLD/"inputs","raw-evidence":OUT}
assert set(manifest["trees"])==set(ROOTS) and manifest["retainedRoots"]==sorted(ROOTS)
assert {k:len(v) for k,v in manifest["trees"].items()}=={"original-source":107,"original-private-cache":9511,"frozen-controls":12,"raw-evidence":2258}
rows={}
for prefix,entries in manifest["trees"].items():
    for name,row in entries.items():
        assert name=="." or (not Path(name).is_absolute() and ".." not in Path(name).parts)
        key=prefix if name=="." else prefix+"/"+name
        assert key not in rows;rows[key]=row
assert len(rows)==11888
archive=OUT/"complete-phase.tar.gz"
assert str(archive)==CFG["archive"]["archive"] and archive.resolve()==archive
assert archive.stat().st_size==538324203 and stream_hash(archive)==CFG["archive"]["sha256"]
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
assert seen==set(rows) and total==929708641==CFG["archive"]["fileBytes"]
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
assert len(inputs)==10 and sum(x["bytes"] for x in inputs)==507411
pm=json.loads(read(OLD/"inputs/original-package-inputs.json","86f43397c34d506540dbe14cabe2e3ba8e692c91307ef4586a799e4b5bac0c30")[0])
assert pm["baseline"]==CFG["source"] and pm["originalFileCount"]==68 and pm["phaseFileCount"]==69
assert len(pm["baselineFiles"])==69 and len(spec["expectedCases"])==10 and spec["expectedCases"]==CFG["expectedCases"]
package=[]
for name,row in sorted(pm["baselineFiles"].items()):
    assert name.startswith(("Modules/AnytypeCore/","Modules/Logger/","Modules/AppTarget/"))
    assert row["gitMode"]=="100644"
    b,item=read(WORK/"source"/name,row["sha256"])
    assert len(b)==row["bytes"] and hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()==row["gitBlob"]
    package.append(item)
assert len(package)==69 and sum(x["bytes"] for x in package)==150664
# Every archive member and live file above is still read in full. Suppress
# duplicate wire bodies only: all 198 prior raw bodies are bound/re-read, and
# the whole XCResult subtree remains streamed/hashed against the sealed rows.
# Capture exactly the 22 exported witnesses, 14 staged controls, and three
# missing original files. The two log bodies are source-derived expectations;
# full physical bytes and stable current metadata must match or the read fails.
# First physical observation of the one receipt explicitly emitted by the
# original bootstrap. No historical body, digest, or metadata is invented.
bootstrap_path=OLD/"bootstrap-receipt.json"
bootstrap_metadata_before=stable(bootstrap_path.lstat())
bootstrap_body,bootstrap_item=read(bootstrap_path)
assert len(bootstrap_body)+718799<=12*MIB
bootstrap=json.loads(bootstrap_body)
bootstrap_expected={"schema":"pinkha.atomic-storage-native-bootstrap/1",
 "agent_id":AGENT,"conversation_id":CONV,"run":"chat-f4487ab8e6b34c8dabbdda5d676e76ed",
 "host":"109bcd84-6a7a-475f-9c53-0cf427912d04","source":CFG["source"],
 "attempt":ATTEMPT,"control":str(OLD),"controllerSHA256":CFG["controller"],
 "nativeSpecSHA256":CFG["spec"],"supervisorSHA256":wire_expected[str(OLD/"remote_supervisor.py")]["sha256"],
 "allocationSHA256":CFG["allocation"],"payloadSHA256":CFG["bootstrapPayloadSHA256"],
 "rootAuthorizationReference":CFG["bootstrapRootAuthorizationReference"],
 "status":"SAME_PID_SUPERVISOR_EXEC_INTENT","pid":90585,"pgid":90585,
 "nativeTestsByBootstrap":0,"generatorInvocations":0,"compilerCommands":0,"deviceActions":0,"childrenSpawned":0,
 "handoffStarted":True,"allOwnedChildrenClosed":True,"metadataOnly":True,"sourceWorkspaceCreated":False}
assert all(type(bootstrap.get(k)) is type(v) and bootstrap.get(k)==v for k,v in bootstrap_expected.items()),"Original bootstrap identity mismatch"
assert r["workspace"]==spec["work"]==str(WORK)==CFG["roots"][2]
bootstrap_files={name:{"bytes":wire_expected[str(OLD/name)]["bytes"],"sha256":wire_expected[str(OLD/name)]["sha256"]} for name in CFG["originalPayloadPaths"]}
assert bootstrap["files"]==bootstrap_files and len(bootstrap_files)==14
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
assert sum(t=="file" for t in expected_control_types.values())==2276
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
        assert len(b)+718799<=12*MIB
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
assert sum(x["size"] for x in suppressed_xcresult.values())==CFG["xcresultBytes"]==116258573
assert set(captured)==set(wire_expected) and len(captured)==39 and raw_bytes==718799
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
 "schema":"pinkha.atomic-storage-complete-baseline-independent-closure/1",
 "atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "readerPID":os.getpid(),"readerPGID":os.getpgrp(),
 "actualResolveExit":0,"actualNativeDispatched":True,"actualNativeExit":65,
 "actualTests":10,"actualCases":cases,"nativeAcceptance":False,"cacheReuseAuthorized":False,
 "baselineFailureAssumed":False,"actualWrapperBudgetFailure":CFG["wrapperBudgetFailure"],
 "exportedWitnessContentQualified":False,"candidateExecutionAuthorized":False,
 "custodyPass":True,"archive":CFG["archive"],"logicalFileBytes":total,
 "all11888MembersIndependentlyReadAndMatched":True,"all11888ManifestNodesCurrentlyExact":True,
 "archivedRawRootMtimeIsHistorical":True,"completeCurrentControlRows":control_before,
 "currentManifestRoots":current_roots,"rawFiles":captured,"rawCapturedBytes":raw_bytes,
 "originalBindings":originals,"original69Files":package,"declared10Inputs":inputs,
 "all198RetainedRawBodiesReverified":True,"retainedRawCount":198,"retainedRawBytes":14475093,
 "retainedRawEnvelope":CFG["retainedRawEnvelope"],"retainedRawReadback":CFG["retainedRawReadback"],
 "retainedRawMetadataBindings":retained_raw,"wireSelection":wire_expected,
 "additionalExpectedBodies":CFG["additionalExpectedBodies"],
 "additionalPhysicalMetadataBefore":additional_metadata_before,"additionalPhysicalMetadataAfter":additional_metadata_after,
 "all237OriginalBodiesReverified":True,"completeControlMembershipMatched":True,"completeControlRegularFiles":2276,
 "captured22Witnesses":{p:captured[p] for p in witness_expected},
 "firstPhysicalBootstrapReceipt":bootstrap_wire,"bootstrapPreviousPhysicalObservation":False,
 "bootstrapOriginalIdentityAndPayload14Matched":True,"bootstrapProducerSHA256":CFG["bootstrapProducerSHA256"],
 "bootstrapMetadataBefore":bootstrap_metadata_before,"bootstrapMetadataAfter":bootstrap_metadata_after,
 "totalCapturedBytesIncludingBootstrap":raw_bytes+bootstrap_wire["bytes"],"totalCapturedFilesIncludingBootstrap":40,
 "suppressedXCResultWireFiles":len(suppressed_xcresult),"suppressedXCResultWireBytes":116258573,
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
