import os,json,hashlib,base64,stat,signal,datetime,socket,fcntl,ctypes,tarfile,time,resource
from pathlib import Path
signal.alarm(480)
DEADLINE=time.monotonic()+450
MIB=1024**2
def remaining():assert time.monotonic()<DEADLINE
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04" and os.getuid()==os.geteuid()==501
OUT=Path("/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/candidate-r5/evidence/core40-candidate-r5-20261208")
OLD=Path("/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/candidate-r5")
WORK=Path("/Users/m1/builds/pinkha-next-anytypecore-cohort40-candidate-r5-255b921a")
LEDGER=Path("/Users/m1/.local/state/mac-storage")
ATTEMPT="core40-candidate-r5-20261208"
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

CFG=json.loads('{"actualCasesSHA256":"149c29de64bd7284c3d3b0792b7aed9e8ca712bee76c847ef24cd52cdf6e8590","additionalExpectedBodies":[{"basis":"Exact original executed controller payload plus sealed manifest row; not in the prior 198 body capture","bytes":88334,"path":"/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/candidate-r5/evidence/core40-candidate-r5-20261208/executed-controller.py","previousPhysicalBodyCaptured":false,"sha256":"bf0eedac2c50d5d75503c46a0ad8836dd8d1df27fd1a1222f9d9d5166cd55db8"},{"basis":"Expected complete body derived from the exact original terminal JSON print expression and actual native receipt; not a prior physical log observation","bytes":372,"path":"/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/candidate-r5/core40-candidate-r5-20261208-supervisor.stdout","previousPhysicalBodyCaptured":false,"sha256":"7e6d36fbdf8907b395f66e5b9085908af1ecf2407b486440d6da385c58b43828"},{"basis":"Expected empty controller stderr from the actual successful terminal path; actual physical nonempty bytes cause refusal","bytes":0,"path":"/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/candidate-r5/core40-candidate-r5-20261208-supervisor.stderr","previousPhysicalBodyCaptured":false,"sha256":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"}],"additionalPhysicalPaths":["/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/candidate-r5/evidence/core40-candidate-r5-20261208/executed-controller.py","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/candidate-r5/core40-candidate-r5-20261208-supervisor.stdout","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/candidate-r5/core40-candidate-r5-20261208-supervisor.stderr"],"allocation":"fb778455b30863c3cb066bfa6ce35aa39b3fabbf56cdfc6e3d80283e0690c681","archive":{"allMembersReadBack":true,"allOwnedCommandGroupsClosed":true,"archive":"/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/candidate-r5/evidence/core40-candidate-r5-20261208/complete-phase.tar.gz","bytes":423655280,"fileBytes":816420091,"liveTreesStable":true,"manifest":"/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/candidate-r5/evidence/core40-candidate-r5-20261208/complete-manifest.json","manifestSHA256":"19f2fe49c59343d952a87c5554584fc0dd544c7dee71af0e61fd13e492d47227","members":10091,"sha256":"eb98113c71c9cd1940c23d722a9daef399c734e0ff5432725eede318c6fc195c"},"bindings":[[3,"pinkha-next-anytypecore-cohort40-255b921a-core40-candidate-r5-20261208-supervisor.json",1330,"079ff6a1348366009201ca2a6e33000e7efa842460840c81873ac6fd282ce88a",[420,501,20,1796712802224246328],"retainedRaw"],[3,"pinkha-next-anytypecore-cohort40-255b921a-core40-candidate-r5-20261208.json",59256,"69c38dfec31cdd37c84527a08bf07e4c1b8f78d764af6e401d8fff7909fb012a",[420,501,20,1796712802096920009],"retainedRaw"],[2,".anytypecore-cohort40-owner.json",1214,"6a819408e3f2aa8448cf444383a9e369afb5fa7a68950abd29efbe20e40c1491",[420,501,20,1796712802097482340],"retainedRaw"],[1,"core40-candidate-r5-20261208-supervisor.json",108091,"f6697d7e1d16fbf4fe1c1181bcec0afc8f4d0835ded733d04e9eea1061ef3bd8",[420,501,20,1796712802226501112],"retainedRaw"],[1,"core40-candidate-r5-20261208-supervisor.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",null,"wireControl"],[1,"core40-candidate-r5-20261208-supervisor.stdout",372,"7e6d36fbdf8907b395f66e5b9085908af1ecf2407b486440d6da385c58b43828",null,"wireControl"],[0,"actual-cases.json",96748,"d6263b6627956ab8e77cdb3f606a0527c1bb4329ba05db7322c8a14035950f03",[420,501,20,1796712761288304222],"retainedRaw"],[0,"after-native-dependencies.json",548245,"2f3c8d0521afc8d27f3567facae8725124cd47ca1393e90f3970f0bdd3e52af0",[420,501,20,1796712781308070520],"retainedRaw"],[0,"after-native-pulse-git-tree.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712767357078491],"retainedRaw"],[0,"after-native-pulse-git-tree.stdout",27691,"3a6e107c1ecb87aae627042c30ffba55c78ca11a68149ac23d7281122ee93219",[420,501,20,1796712767385193187],"retainedRaw"],[0,"after-native-swift-log-git-tree.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712774004392511],"retainedRaw"],[0,"after-native-swift-log-git-tree.stdout",2988,"abf97c3bce8cfd7878f4f839819c422134e5206c5641d3efd6ba79134194fc13",[420,501,20,1796712774032810207],"retainedRaw"],[0,"after-native-swift-protobuf-git-tree.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712780720379507],"retainedRaw"],[0,"after-native-swift-protobuf-git-tree.stdout",82315,"65074fbdbb80f48458ecda17d6ebd1187e7e795f27e939042b92c337b851209f",[420,501,20,1796712780750114324],"retainedRaw"],[0,"before-native-dependencies.json",548245,"2f3c8d0521afc8d27f3567facae8725124cd47ca1393e90f3970f0bdd3e52af0",[420,501,20,1796712693739007075],"retainedRaw"],[0,"before-native-pulse-git-tree.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712688621972837],"retainedRaw"],[0,"before-native-pulse-git-tree.stdout",27691,"3a6e107c1ecb87aae627042c30ffba55c78ca11a68149ac23d7281122ee93219",[420,501,20,1796712688651254321],"retainedRaw"],[0,"before-native-swift-log-git-tree.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712691212053912],"retainedRaw"],[0,"before-native-swift-log-git-tree.stdout",2988,"abf97c3bce8cfd7878f4f839819c422134e5206c5641d3efd6ba79134194fc13",[420,501,20,1796712691239696735],"retainedRaw"],[0,"before-native-swift-protobuf-git-tree.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712693464119546],"retainedRaw"],[0,"before-native-swift-protobuf-git-tree.stdout",82315,"65074fbdbb80f48458ecda17d6ebd1187e7e795f27e939042b92c337b851209f",[420,501,20,1796712693492865115],"retainedRaw"],[0,"complete-manifest.json",3415754,"19f2fe49c59343d952a87c5554584fc0dd544c7dee71af0e61fd13e492d47227",[420,501,20,1796712782552556520],"retainedRaw"],[0,"executed-controller.py",88334,"bf0eedac2c50d5d75503c46a0ad8836dd8d1df27fd1a1222f9d9d5166cd55db8",null,"wireControl"],[0,"executed-spec.json",14167,"261fb15736593db29289111f759d1ec908fd508102f273cb248e8c8acc557763",[420,501,20,1796712667997196128],"retainedRaw"],[0,"execution-receipt-before-seal.json",4402735,"4bbdbe5eecac019c9a53d7d48fe989a538cfa0d94f3ada244c34f1f45885690e",[420,501,20,1796712781571347296],"retainedRaw"],[0,"native-attachments/00882366-1883-4097-83B6-9232840FAB51.txt",310,"2344eba84a6203c9159bb18f34641569a1d89fde438fd5c2f5b508db8d5dd47b",null,"wireWitness"],[0,"native-attachments/06A26F56-C7B6-4309-AACC-9A67A02EDBB1.txt",59,"34c7e5f8a59c8b6156a9387ec094a685d1427cfa0656fdcfd09ee204d3a2837b",null,"wireWitness"],[0,"native-attachments/0AD34C37-20CC-4300-B190-19AF209AC4D2.txt",68,"d0db5a339a9fef42d606cffdcab0bfadd2c44f1ffcaba564374db108ae517d9e",null,"wireWitness"],[0,"native-attachments/0CABF49A-84ED-4624-9999-817DB37735F8.txt",161,"cc802c9267f088ac043067f2ff82b24778314d374366260bb0cf0506e32eb88d",null,"wireWitness"],[0,"native-attachments/0E00E5BA-7EE8-4A76-8703-36CD07FA55F9.txt",67,"d54777ad84f0d22d3672edf41379e470cf15a81cff809e6fe631b379815042b2",null,"wireWitness"],[0,"native-attachments/16640797-4F98-47BF-A221-B23DA6A90B78.txt",59,"34c7e5f8a59c8b6156a9387ec094a685d1427cfa0656fdcfd09ee204d3a2837b",null,"wireWitness"],[0,"native-attachments/1ACE1CCC-EAB7-4005-A008-DE5CA0213DC7.txt",59,"34c7e5f8a59c8b6156a9387ec094a685d1427cfa0656fdcfd09ee204d3a2837b",null,"wireWitness"],[0,"native-attachments/1E36908D-E2B7-40E3-91D0-F3E082E94186.txt",59,"34c7e5f8a59c8b6156a9387ec094a685d1427cfa0656fdcfd09ee204d3a2837b",null,"wireWitness"],[0,"native-attachments/1EB02895-7824-4DD2-BA60-CFC87EA0FC16.txt",421,"89b1298ee3ed4da982b0c7314061b2201e3e4ccf4cbeadbc4ebe37f4aad630da",null,"wireWitness"],[0,"native-attachments/1F94AE2C-DC02-47ED-8C77-AE6067D3FA49.txt",67,"d54777ad84f0d22d3672edf41379e470cf15a81cff809e6fe631b379815042b2",null,"wireWitness"],[0,"native-attachments/20B5A3F9-FE31-45FE-ADA3-0811185B9DF1.txt",290,"1d84dfa225c8433e91dd47aaceda14cec3ec39167274c3ce00b99e81eaac6ae2",null,"wireWitness"],[0,"native-attachments/21CB6C12-C3C0-4BB2-866D-0D50F57E483D.txt",68,"d0db5a339a9fef42d606cffdcab0bfadd2c44f1ffcaba564374db108ae517d9e",null,"wireWitness"],[0,"native-attachments/2B7A0FF7-1B46-4A54-BE31-B6A8B2B09369.txt",289,"eeb5e0c1bca160bbe33f485b20b62e3cb6dff370106085c7a84a06d81791a4ad",null,"wireWitness"],[0,"native-attachments/2EA7EF8C-F7E9-4463-8A83-68A71A00DA9B.txt",67,"d54777ad84f0d22d3672edf41379e470cf15a81cff809e6fe631b379815042b2",null,"wireWitness"],[0,"native-attachments/3706102D-132C-49A9-80CD-112174343BB5.txt",538,"85e0d9ee6465f773f1e35475685792aa057ea28ecddf91ba1ee0b66ccff17134",null,"wireWitness"],[0,"native-attachments/3F2FB2E9-9627-4EF3-9C6B-BAF857A22453.txt",59,"34c7e5f8a59c8b6156a9387ec094a685d1427cfa0656fdcfd09ee204d3a2837b",null,"wireWitness"],[0,"native-attachments/3F3DE533-7930-4952-BEA0-71A493311C99.txt",290,"1d84dfa225c8433e91dd47aaceda14cec3ec39167274c3ce00b99e81eaac6ae2",null,"wireWitness"],[0,"native-attachments/40AF9BDD-A705-4A1F-BF5F-6232D4F35725.txt",34,"44677df4ad9c71bc8d87be7df0815b843f745f6b3c2177df1e656c320160507a",null,"wireWitness"],[0,"native-attachments/450A4F8C-A2B4-4CB6-AE98-F59687175643.txt",310,"2344eba84a6203c9159bb18f34641569a1d89fde438fd5c2f5b508db8d5dd47b",null,"wireWitness"],[0,"native-attachments/47304EF8-073D-44CC-973B-3285A1E98467.txt",67,"d54777ad84f0d22d3672edf41379e470cf15a81cff809e6fe631b379815042b2",null,"wireWitness"],[0,"native-attachments/4913F6E6-171C-4F13-8D7C-773B64E10EA2.txt",59,"34c7e5f8a59c8b6156a9387ec094a685d1427cfa0656fdcfd09ee204d3a2837b",null,"wireWitness"],[0,"native-attachments/499B9AF5-B4E2-407E-BE05-6325EE946161.txt",319,"43f76fee65cd61c194017c7b8788e5d3eb7dbdb7fc4add895f8a501b996cda6d",null,"wireWitness"],[0,"native-attachments/4B9B663B-B4DE-4D7D-8387-5ED7C21613CB.txt",310,"aaa4d851072a58b63c80afd3749d983f75144ffdeef90da11b1522d8c0ed96ba",null,"wireWitness"],[0,"native-attachments/4E191C50-CDC1-46D6-898C-A67FF40DA8B0.txt",59,"34c7e5f8a59c8b6156a9387ec094a685d1427cfa0656fdcfd09ee204d3a2837b",null,"wireWitness"],[0,"native-attachments/4FB95409-BB4F-4278-A253-A7A966896CB7.txt",59,"34c7e5f8a59c8b6156a9387ec094a685d1427cfa0656fdcfd09ee204d3a2837b",null,"wireWitness"],[0,"native-attachments/571FC7F7-4B15-481B-993B-7ED844FAA2B5.txt",99,"4c0e316c0ce16e9db51a24528930ec97c055a47f158a35f1939390287ec58160",null,"wireWitness"],[0,"native-attachments/57E2333B-D271-41CE-A8DF-0C17F970EA85.txt",67,"d54777ad84f0d22d3672edf41379e470cf15a81cff809e6fe631b379815042b2",null,"wireWitness"],[0,"native-attachments/5B6DE9EF-7E75-45A4-A2E9-A144BD56D9CD.txt",331,"f6c0c386a78f91591928704e611d868f1471b68b41672c14c6d317ad7335d5ea",null,"wireWitness"],[0,"native-attachments/5DA0E9D5-0CA0-475F-8216-C8529E6E62ED.txt",59,"34c7e5f8a59c8b6156a9387ec094a685d1427cfa0656fdcfd09ee204d3a2837b",null,"wireWitness"],[0,"native-attachments/6B2799A2-24DF-4FAA-A50A-901398097AA6.txt",59,"34c7e5f8a59c8b6156a9387ec094a685d1427cfa0656fdcfd09ee204d3a2837b",null,"wireWitness"],[0,"native-attachments/721FEAD4-2D09-4BEB-8152-C4A255EAE183.txt",67,"d54777ad84f0d22d3672edf41379e470cf15a81cff809e6fe631b379815042b2",null,"wireWitness"],[0,"native-attachments/726C77DD-E634-4804-BC7A-377DCD5CD3D7.txt",99,"135ae1d867fa4063b3e7f6d3a2b5faff5306745979fbc25837c7da9e1a296111",null,"wireWitness"],[0,"native-attachments/74C73EC8-8BD7-4620-B955-E5EAE22F32E8.txt",290,"1d84dfa225c8433e91dd47aaceda14cec3ec39167274c3ce00b99e81eaac6ae2",null,"wireWitness"],[0,"native-attachments/7507CF52-611D-4E82-B735-301774B3DB80.txt",59,"34c7e5f8a59c8b6156a9387ec094a685d1427cfa0656fdcfd09ee204d3a2837b",null,"wireWitness"],[0,"native-attachments/76641503-6599-458B-A298-74F08AD77D33.txt",67,"d54777ad84f0d22d3672edf41379e470cf15a81cff809e6fe631b379815042b2",null,"wireWitness"],[0,"native-attachments/775CE58A-2550-4E9F-A4F9-8486C661B338.txt",55,"3e2a9e77c993c4d0b531742189b6a3ea21086cc4ae14977c2d24bb9bf8e9beaf",null,"wireWitness"],[0,"native-attachments/8927CF2C-03C0-4E5C-BFC9-400DC7F6EE05.txt",67,"d54777ad84f0d22d3672edf41379e470cf15a81cff809e6fe631b379815042b2",null,"wireWitness"],[0,"native-attachments/8DFB1D0C-A568-4B43-8652-881B58D8010D.txt",673,"c742d508df498d0e80ba8eb85ef2bd89bc7515768d17c6d6221083fe9ef1e72f",null,"wireWitness"],[0,"native-attachments/948A7D01-2211-4470-B6D6-6925A5FCC247.txt",59,"34c7e5f8a59c8b6156a9387ec094a685d1427cfa0656fdcfd09ee204d3a2837b",null,"wireWitness"],[0,"native-attachments/950878C2-5F9B-4A21-AD2F-88DDBFE516DB.txt",99,"a4f43a03a609b4e3a73083bf0eb6a25a2f5cabb8c54d4550aa4dc9fe2587d7d3",null,"wireWitness"],[0,"native-attachments/9EC4654E-5BFB-4D47-9B5F-7DEB72770BB3.txt",38,"ec36ec2c629434957b27afe947b34be510e1c679b36d7dee001ca984b5c173ad",null,"wireWitness"],[0,"native-attachments/A58E7EAD-4B4C-4B45-8152-5E0CD6ABB741.txt",67,"d54777ad84f0d22d3672edf41379e470cf15a81cff809e6fe631b379815042b2",null,"wireWitness"],[0,"native-attachments/A849FFCB-4000-425D-BCC4-21FD4E937CC4.txt",319,"43f76fee65cd61c194017c7b8788e5d3eb7dbdb7fc4add895f8a501b996cda6d",null,"wireWitness"],[0,"native-attachments/A97B86FF-CBB6-4E96-AC77-FA8232FEE4F0.txt",59,"34c7e5f8a59c8b6156a9387ec094a685d1427cfa0656fdcfd09ee204d3a2837b",null,"wireWitness"],[0,"native-attachments/AF3B7C71-1DC0-4076-84F8-289F0FEAE519.txt",556,"50a16abe9b2950a24deb5be418814c39ba8472173ccd46f4e20e83f374f1e2d4",null,"wireWitness"],[0,"native-attachments/B76275C1-D879-4275-B004-66D56623201E.txt",67,"d54777ad84f0d22d3672edf41379e470cf15a81cff809e6fe631b379815042b2",null,"wireWitness"],[0,"native-attachments/B9D0EEC1-0905-42F9-A25C-FCAE1742A2AF.txt",59,"34c7e5f8a59c8b6156a9387ec094a685d1427cfa0656fdcfd09ee204d3a2837b",null,"wireWitness"],[0,"native-attachments/BB000DE9-563B-4F78-992E-C80883AA70F2.txt",68,"d0db5a339a9fef42d606cffdcab0bfadd2c44f1ffcaba564374db108ae517d9e",null,"wireWitness"],[0,"native-attachments/C233CB50-0752-4D5B-9601-669B2F84B05E.txt",59,"34c7e5f8a59c8b6156a9387ec094a685d1427cfa0656fdcfd09ee204d3a2837b",null,"wireWitness"],[0,"native-attachments/C2A6ACE2-B1DA-4129-8CAA-A27C35DC9D83.txt",59,"34c7e5f8a59c8b6156a9387ec094a685d1427cfa0656fdcfd09ee204d3a2837b",null,"wireWitness"],[0,"native-attachments/CD805C0D-D7FC-4844-B501-9BC06AAB11A3.txt",273,"2c1743c1a048ceb034debe03828eaa5b7eb1fe41e8ce6717b9f376026368f3d4",null,"wireWitness"],[0,"native-attachments/D0EDD0E5-6D25-4053-B2F7-976FC4A05BEA.txt",67,"d54777ad84f0d22d3672edf41379e470cf15a81cff809e6fe631b379815042b2",null,"wireWitness"],[0,"native-attachments/DBB95B6B-9903-4301-8DD3-8B95D82E3071.txt",68,"d0db5a339a9fef42d606cffdcab0bfadd2c44f1ffcaba564374db108ae517d9e",null,"wireWitness"],[0,"native-attachments/DD17BF9A-1EEC-4028-87C0-656336EB033C.txt",67,"d54777ad84f0d22d3672edf41379e470cf15a81cff809e6fe631b379815042b2",null,"wireWitness"],[0,"native-attachments/DF7240A4-403C-4C91-9E42-7A56EB1CCEBB.txt",59,"34c7e5f8a59c8b6156a9387ec094a685d1427cfa0656fdcfd09ee204d3a2837b",null,"wireWitness"],[0,"native-attachments/EC744F85-9E2A-4A3D-8CA8-59C7D072F401.txt",167,"32c0365516f7a809e7bbfd4ce8c08057df17d2c4e1a503b88e2f1e3d0c3e081a",null,"wireWitness"],[0,"native-attachments/EEC06E8E-49E7-44BA-8EDF-147370E8F820.txt",67,"d54777ad84f0d22d3672edf41379e470cf15a81cff809e6fe631b379815042b2",null,"wireWitness"],[0,"native-attachments/EF77842F-5706-4BC9-ABF9-992C3FE2A0CB.txt",99,"5fcbaee3b0f8e18c3367bac16fd3690810b8f64b0a112f0734a533ece3f2f1be",null,"wireWitness"],[0,"native-attachments/F177B9A4-71B5-4F1F-91C3-13B24A80FAAB.txt",319,"9b369c335a3c779322235f19402be6749ef80dc03ce8074e93c5758aa2c330a7",null,"wireWitness"],[0,"native-attachments/F266DDCA-6E1E-4E87-9F7D-197821C288D1.txt",556,"50a16abe9b2950a24deb5be418814c39ba8472173ccd46f4e20e83f374f1e2d4",null,"wireWitness"],[0,"native-attachments/F4B0564F-97FE-4D15-BA67-A770B1402C8F.txt",59,"34c7e5f8a59c8b6156a9387ec094a685d1427cfa0656fdcfd09ee204d3a2837b",null,"wireWitness"],[0,"native-attachments/FC98CFC5-E01A-463D-8585-1ABE98F23AB2.txt",399,"cca40393102e803044009607f8007096705a651fb4d775bfd5bebabc6a7bb59e",null,"wireWitness"],[0,"native-attachments/FF4034EF-E657-455A-8D7B-9822142BC6A9.txt",67,"d54777ad84f0d22d3672edf41379e470cf15a81cff809e6fe631b379815042b2",null,"wireWitness"],[0,"native-attachments/manifest.json",37323,"2222a0c328674e65609c47f1c1bc3d48b53b6703bdb1653186aa0a5b0d155754",null,"wireWitness"],[0,"native-lease-before-seal.json",8028,"f77c71a9b24b6b0ed7fc3399e2ff8349006f757fc6f83a8813d36a4dea805259",[420,501,20,1796712781579165603],"retainedRaw"],[0,"original-destinations.stderr",146,"fb70671f75e88cfc8833cb1e1ca2600a0dabee9a88275cbcd3f0fe1ae4ea55cc",[420,501,20,1796712696192497944],"retainedRaw"],[0,"original-destinations.stdout",6483,"07775c86466a07b5dc6876bf0c3625963e62fde089d92dede9df44bd3089792c",[420,501,20,1796712696289128492],"retainedRaw"],[0,"original-native40.stderr",1205,"940e68abfb42e4ceb5d44b7bb06bb44b71d49049e3cb4a98a34d8bdfb1311aab",[420,501,20,1796712759159683796],"retainedRaw"],[0,"original-native40.stdout",638910,"4f9f968645b38a5345f5c2cefa6f8651e96a48979f43378d186f9d06479712e6",[420,501,20,1796712759355702383],"retainedRaw"],[0,"original-resolve.stderr",146,"75ccbdc28010daf9a602eafe3a1f199e685a9160edca3c17bd9fa9b2c9c1974e",[420,501,20,1796712686259749493],"retainedRaw"],[0,"original-resolve.stdout",1656,"44161364aba5f3a908f802e233e4435787bb8d42e0edc35b172e22e205c3b34d",[420,501,20,1796712686342687379],"retainedRaw"],[0,"original-schemes.stderr",146,"69f9f8a29c298a375217afb93300ada9b6e6386ce7b583583326b31d453cfb40",[420,501,20,1796712694893834628],"retainedRaw"],[0,"original-schemes.stdout",98,"37ccb5d450b2de9c85818847eed65ba9633e4a9f8131ff812c4a37632d9c538f",[420,501,20,1796712694969119707],"retainedRaw"],[0,"original-xcode-help.stderr",24847,"4c0f1d25c362f0cdd828783321605d0d2ced90629fc66560286284b82182dc4b",[420,501,20,1796712669961788025],"retainedRaw"],[0,"original-xcode-help.stdout",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712669430763154],"retainedRaw"],[0,"read-1.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712668029359936],"retainedRaw"],[0,"read-1.stdout",110,"4585ab9bab68bf96d33159b6d82d395cf0020b52dbb61845630e37c79928015f",[420,501,20,1796712668048928994],"retainedRaw"],[0,"read-10.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712687175372313],"retainedRaw"],[0,"read-10.stdout",122,"4f7e828544841cb8835e74d163778cffd64866639d49b4bac1979ae12d71c492",[420,501,20,1796712687201838182],"retainedRaw"],[0,"read-11.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712687338976301],"retainedRaw"],[0,"read-11.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796712687365391545],"retainedRaw"],[0,"read-12.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712687536283092],"retainedRaw"],[0,"read-12.stdout",30,"46da89bff03615b6242c9a30442535bfc64579044e4ca58a2943d455d95affbd",[420,501,20,1796712687564954662],"retainedRaw"],[0,"read-13.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712687708381802],"retainedRaw"],[0,"read-13.stdout",41,"b20b037f96468abd37127adae11558d1c5e137d3ae845af0710cdd22ccce6c4b",[420,501,20,1796712687736413749],"retainedRaw"],[0,"read-14.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712687875043489],"retainedRaw"],[0,"read-14.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796712687902352480],"retainedRaw"],[0,"read-15.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712688073367860],"retainedRaw"],[0,"read-15.stdout",30,"46da89bff03615b6242c9a30442535bfc64579044e4ca58a2943d455d95affbd",[420,501,20,1796712688100866058],"retainedRaw"],[0,"read-16.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712688240703918],"retainedRaw"],[0,"read-16.stdout",41,"b20b037f96468abd37127adae11558d1c5e137d3ae845af0710cdd22ccce6c4b",[420,501,20,1796712688268322617],"retainedRaw"],[0,"read-17.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712688402949786],"retainedRaw"],[0,"read-17.stdout",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712688402905203],"retainedRaw"],[0,"read-18.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712688867637132],"retainedRaw"],[0,"read-18.stdout",41,"b7ca60a25aead2844ac66ea25189f3ccbf01c89f102e635015c6a3de3b1237b6",[420,501,20,1796712688894945665],"retainedRaw"],[0,"read-19.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712689069307158],"retainedRaw"],[0,"read-19.stdout",41,"741e06cd6eb839f1b44b5d5dd352bb2c743b1c869a89d7e553e9f01afa77909e",[420,501,20,1796712689096470900],"retainedRaw"],[0,"read-2.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712668143424300],"retainedRaw"],[0,"read-2.stdout",12,"c42316e609a7bc837c19fd213e9c8bb81b92613a194f5dab1f8cbc0efabb8f9b",[420,501,20,1796712668161774779],"retainedRaw"],[0,"read-20.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712689279305115],"retainedRaw"],[0,"read-20.stdout",6,"2ed27c1421e6928dbe13dbfdb5c59e1045b30341fe7ebe05700006bc5ac572c0",[420,501,20,1796712689306415981],"retainedRaw"],[0,"read-21.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712689468031393],"retainedRaw"],[0,"read-21.stdout",126,"eaead6c6fc13930539cf9296beebafb40b981829ddd36446c7c7b2b031a2ba34",[420,501,20,1796712689494939093],"retainedRaw"],[0,"read-22.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712689708608037],"retainedRaw"],[0,"read-22.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796712689736505777],"retainedRaw"],[0,"read-23.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712689951528758],"retainedRaw"],[0,"read-23.stdout",35,"65d64e0eb42aa6bb704baa26b6dc4d18744ef844ab7fff77ff03c104f012042f",[420,501,20,1796712689978470125],"retainedRaw"],[0,"read-24.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712690134624931],"retainedRaw"],[0,"read-24.stdout",41,"741e06cd6eb839f1b44b5d5dd352bb2c743b1c869a89d7e553e9f01afa77909e",[420,501,20,1796712690161930880],"retainedRaw"],[0,"read-25.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712690377229693],"retainedRaw"],[0,"read-25.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796712690403398105],"retainedRaw"],[0,"read-26.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712690623535568],"retainedRaw"],[0,"read-26.stdout",35,"65d64e0eb42aa6bb704baa26b6dc4d18744ef844ab7fff77ff03c104f012042f",[420,501,20,1796712690650363061],"retainedRaw"],[0,"read-27.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712690839729880],"retainedRaw"],[0,"read-27.stdout",41,"741e06cd6eb839f1b44b5d5dd352bb2c743b1c869a89d7e553e9f01afa77909e",[420,501,20,1796712690867229745],"retainedRaw"],[0,"read-28.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712691010700510],"retainedRaw"],[0,"read-28.stdout",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712691010658260],"retainedRaw"],[0,"read-29.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712691385548158],"retainedRaw"],[0,"read-29.stdout",41,"fe7f84c60c3c716739a959417c2d3aa184241caa640264790c0cb79a042e38d7",[420,501,20,1796712691411839944],"retainedRaw"],[0,"read-3.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712668445737402],"retainedRaw"],[0,"read-3.stdout",33,"694b44731d0b415c5b11d844151e466d7f5e200a95627efda377f232f1a6ab77",[420,501,20,1796712668610452011],"retainedRaw"],[0,"read-30.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712691550484767],"retainedRaw"],[0,"read-30.stdout",41,"b543506577c8639549addb4b7101dc78e51e71a3e8a29c536f668ad58714cade",[420,501,20,1796712691578141798],"retainedRaw"],[0,"read-31.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712691748753889],"retainedRaw"],[0,"read-31.stdout",6,"2ed27c1421e6928dbe13dbfdb5c59e1045b30341fe7ebe05700006bc5ac572c0",[420,501,20,1796712691775348382],"retainedRaw"],[0,"read-32.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712691914588495],"retainedRaw"],[0,"read-32.stdout",131,"2cdc4d2060448c962fb8e936bf4504c3503d00effb54ce80a5fe25b6a4012c02",[420,501,20,1796712691940896531],"retainedRaw"],[0,"read-33.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712692081480597],"retainedRaw"],[0,"read-33.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796712692107562134],"retainedRaw"],[0,"read-34.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712692277356768],"retainedRaw"],[0,"read-34.stdout",40,"bfa038a4f7986e14baf16700e3973f56b9f3a5b0262f93ffc58cf44c39065214",[420,501,20,1796712692304073385],"retainedRaw"],[0,"read-35.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712692445758365],"retainedRaw"],[0,"read-35.stdout",41,"b543506577c8639549addb4b7101dc78e51e71a3e8a29c536f668ad58714cade",[420,501,20,1796712692472834190],"retainedRaw"],[0,"read-36.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712692613051507],"retainedRaw"],[0,"read-36.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796712692639299668],"retainedRaw"],[0,"read-37.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712692812465000],"retainedRaw"],[0,"read-37.stdout",40,"bfa038a4f7986e14baf16700e3973f56b9f3a5b0262f93ffc58cf44c39065214",[420,501,20,1796712692839329451],"retainedRaw"],[0,"read-38.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712692979492352],"retainedRaw"],[0,"read-38.stdout",41,"b543506577c8639549addb4b7101dc78e51e71a3e8a29c536f668ad58714cade",[420,501,20,1796712693006716843],"retainedRaw"],[0,"read-39.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712693146853244],"retainedRaw"],[0,"read-39.stdout",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712693146807619],"retainedRaw"],[0,"read-4.stderr",30,"bbc8b176d3c74d4c5a7fd00b40280f98168e116d5272273bfe8e71407625540e",[420,501,20,1796712668936496701],"retainedRaw"],[0,"read-4.stdout",98,"04630ab8fa201f57c63c59730e638135e32584a97e16e004a417eb8ed283dc83",[420,501,20,1796712668970588169],"retainedRaw"],[0,"read-40.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712696602370808],"retainedRaw"],[0,"read-40.stdout",110,"4585ab9bab68bf96d33159b6d82d395cf0020b52dbb61845630e37c79928015f",[420,501,20,1796712696622237824],"retainedRaw"],[0,"read-41.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712696850504386],"retainedRaw"],[0,"read-41.stdout",12,"c42316e609a7bc837c19fd213e9c8bb81b92613a194f5dab1f8cbc0efabb8f9b",[420,501,20,1796712696869161490],"retainedRaw"],[0,"read-42.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712761479971157],"retainedRaw"],[0,"read-42.stdout",41,"dbff78486effba1dbfef4f5d83b764285cf9f7e2853e860c3a1892a22b7831e5",[420,501,20,1796712761508608644],"retainedRaw"],[0,"read-43.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712762001486352],"retainedRaw"],[0,"read-43.stdout",41,"b20b037f96468abd37127adae11558d1c5e137d3ae845af0710cdd22ccce6c4b",[420,501,20,1796712762031004211],"retainedRaw"],[0,"read-44.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712762518949352],"retainedRaw"],[0,"read-44.stdout",6,"2ed27c1421e6928dbe13dbfdb5c59e1045b30341fe7ebe05700006bc5ac572c0",[420,501,20,1796712762546612133],"retainedRaw"],[0,"read-45.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712763046984858],"retainedRaw"],[0,"read-45.stdout",122,"4f7e828544841cb8835e74d163778cffd64866639d49b4bac1979ae12d71c492",[420,501,20,1796712763074717973],"retainedRaw"],[0,"read-46.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712763572363415],"retainedRaw"],[0,"read-46.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796712763600365861],"retainedRaw"],[0,"read-47.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712764111039968],"retainedRaw"],[0,"read-47.stdout",30,"46da89bff03615b6242c9a30442535bfc64579044e4ca58a2943d455d95affbd",[420,501,20,1796712764140560660],"retainedRaw"],[0,"read-48.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712764653468800],"retainedRaw"],[0,"read-48.stdout",41,"b20b037f96468abd37127adae11558d1c5e137d3ae845af0710cdd22ccce6c4b",[420,501,20,1796712764682219078],"retainedRaw"],[0,"read-49.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712765204411521],"retainedRaw"],[0,"read-49.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796712765232493426],"retainedRaw"],[0,"read-5.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712669107135041],"retainedRaw"],[0,"read-5.stdout",64,"98ec1edfdd0153a7f67baccc3fc2481b06de7a75d245263efaab2412ee753e57",[420,501,20,1796712669132169331],"retainedRaw"],[0,"read-50.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712765739260921],"retainedRaw"],[0,"read-50.stdout",30,"46da89bff03615b6242c9a30442535bfc64579044e4ca58a2943d455d95affbd",[420,501,20,1796712765766996494],"retainedRaw"],[0,"read-51.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712766275661398],"retainedRaw"],[0,"read-51.stdout",41,"b20b037f96468abd37127adae11558d1c5e137d3ae845af0710cdd22ccce6c4b",[420,501,20,1796712766304353259],"retainedRaw"],[0,"read-52.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712766809995591],"retainedRaw"],[0,"read-52.stdout",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712766809952800],"retainedRaw"],[0,"read-53.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712767938064610],"retainedRaw"],[0,"read-53.stdout",41,"b7ca60a25aead2844ac66ea25189f3ccbf01c89f102e635015c6a3de3b1237b6",[420,501,20,1796712767964639728],"retainedRaw"],[0,"read-54.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712768494105979],"retainedRaw"],[0,"read-54.stdout",41,"741e06cd6eb839f1b44b5d5dd352bb2c743b1c869a89d7e553e9f01afa77909e",[420,501,20,1796712768522686549],"retainedRaw"],[0,"read-55.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712769037849599],"retainedRaw"],[0,"read-55.stdout",6,"2ed27c1421e6928dbe13dbfdb5c59e1045b30341fe7ebe05700006bc5ac572c0",[420,501,20,1796712769065764463],"retainedRaw"],[0,"read-56.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712769580130139],"retainedRaw"],[0,"read-56.stdout",126,"eaead6c6fc13930539cf9296beebafb40b981829ddd36446c7c7b2b031a2ba34",[420,501,20,1796712769607862962],"retainedRaw"],[0,"read-57.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712770114981414],"retainedRaw"],[0,"read-57.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796712770142899903],"retainedRaw"],[0,"read-58.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712770678419008],"retainedRaw"],[0,"read-58.stdout",35,"65d64e0eb42aa6bb704baa26b6dc4d18744ef844ab7fff77ff03c104f012042f",[420,501,20,1796712770708525948],"retainedRaw"],[0,"read-59.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712771259588293],"retainedRaw"],[0,"read-59.stdout",41,"741e06cd6eb839f1b44b5d5dd352bb2c743b1c869a89d7e553e9f01afa77909e",[420,501,20,1796712771291472019],"retainedRaw"],[0,"read-6.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712669269261034],"retainedRaw"],[0,"read-6.stdout",99,"7da0fd6d11521838939c36a6c45bfaeb893ecd0f8db281f9093f2c93af465ed1",[420,501,20,1796712669290688628],"retainedRaw"],[0,"read-60.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712771856033652],"retainedRaw"],[0,"read-60.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796712771890171244],"retainedRaw"],[0,"read-61.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712772410292652],"retainedRaw"],[0,"read-61.stdout",35,"65d64e0eb42aa6bb704baa26b6dc4d18744ef844ab7fff77ff03c104f012042f",[420,501,20,1796712772440947798],"retainedRaw"],[0,"read-62.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712772955303726],"retainedRaw"],[0,"read-62.stdout",41,"741e06cd6eb839f1b44b5d5dd352bb2c743b1c869a89d7e553e9f01afa77909e",[420,501,20,1796712772985001959],"retainedRaw"],[0,"read-63.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712773483823646],"retainedRaw"],[0,"read-63.stdout",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712773483779147],"retainedRaw"],[0,"read-64.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712774559402842],"retainedRaw"],[0,"read-64.stdout",41,"fe7f84c60c3c716739a959417c2d3aa184241caa640264790c0cb79a042e38d7",[420,501,20,1796712774590309363],"retainedRaw"],[0,"read-65.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712775088853927],"retainedRaw"],[0,"read-65.stdout",41,"b543506577c8639549addb4b7101dc78e51e71a3e8a29c536f668ad58714cade",[420,501,20,1796712775118431952],"retainedRaw"],[0,"read-66.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712775608960334],"retainedRaw"],[0,"read-66.stdout",6,"2ed27c1421e6928dbe13dbfdb5c59e1045b30341fe7ebe05700006bc5ac572c0",[420,501,20,1796712775636747532],"retainedRaw"],[0,"read-67.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712776177685787],"retainedRaw"],[0,"read-67.stdout",131,"2cdc4d2060448c962fb8e936bf4504c3503d00effb54ce80a5fe25b6a4012c02",[420,501,20,1796712776204877486],"retainedRaw"],[0,"read-68.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712776717904834],"retainedRaw"],[0,"read-68.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796712776745519242],"retainedRaw"],[0,"read-69.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712777249527870],"retainedRaw"],[0,"read-69.stdout",40,"bfa038a4f7986e14baf16700e3973f56b9f3a5b0262f93ffc58cf44c39065214",[420,501,20,1796712777277316235],"retainedRaw"],[0,"read-7.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712686632962855],"retainedRaw"],[0,"read-7.stdout",41,"dbff78486effba1dbfef4f5d83b764285cf9f7e2853e860c3a1892a22b7831e5",[420,501,20,1796712686663330127],"retainedRaw"],[0,"read-70.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712777768066950],"retainedRaw"],[0,"read-70.stdout",41,"b543506577c8639549addb4b7101dc78e51e71a3e8a29c536f668ad58714cade",[420,501,20,1796712777796208730],"retainedRaw"],[0,"read-71.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712778309243411],"retainedRaw"],[0,"read-71.stdout",5,"a17fcf0a2f50e2d495e4f90ce263410edc183add6c62699a2facbccf60410f74",[420,501,20,1796712778337064276],"retainedRaw"],[0,"read-72.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712778839033204],"retainedRaw"],[0,"read-72.stdout",40,"bfa038a4f7986e14baf16700e3973f56b9f3a5b0262f93ffc58cf44c39065214",[420,501,20,1796712778867187525],"retainedRaw"],[0,"read-73.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712779474523429],"retainedRaw"],[0,"read-73.stdout",41,"b543506577c8639549addb4b7101dc78e51e71a3e8a29c536f668ad58714cade",[420,501,20,1796712779503244582],"retainedRaw"],[0,"read-74.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712780107750996],"retainedRaw"],[0,"read-74.stdout",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712780107692871],"retainedRaw"],[0,"read-8.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712686805057232],"retainedRaw"],[0,"read-8.stdout",41,"b20b037f96468abd37127adae11558d1c5e137d3ae845af0710cdd22ccce6c4b",[420,501,20,1796712686833849968],"retainedRaw"],[0,"read-9.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712687013000154],"retainedRaw"],[0,"read-9.stdout",6,"2ed27c1421e6928dbe13dbfdb5c59e1045b30341fe7ebe05700006bc5ac572c0",[420,501,20,1796712687040264353],"retainedRaw"],[0,"receipt.json",4403951,"4e425e6f55d44ee30c85a518f17d0c8dfcee41d1d175adf4d0cefdcba88742ef",[420,501,20,1796712802191461273],"retainedRaw"],[0,"resolved-pin-after.json",1266,"f167bb421a6fe8dbf84cba76427511374156329f80bdef4ab8fe00a9867ac086",[420,501,20,1796712781358911931],"retainedRaw"],[0,"resolved-pin-before.json",1266,"f167bb421a6fe8dbf84cba76427511374156329f80bdef4ab8fe00a9867ac086",[420,501,20,1796712686580765115],"retainedRaw"],[0,"resolver-outputs-after.json",42431,"a76bcdaab4afb3bb176c9cf68259abaddd0e7f3115778e6f41f7bd78b6eb1866",[420,501,20,1796712781358603016],"retainedRaw"],[0,"resolver-outputs-before.json",42431,"a76bcdaab4afb3bb176c9cf68259abaddd0e7f3115778e6f41f7bd78b6eb1866",[420,501,20,1796712693787397912],"retainedRaw"],[0,"root-allocation.json",1231,"fb778455b30863c3cb066bfa6ce35aa39b3fabbf56cdfc6e3d80283e0690c681",[420,501,20,1796712667997283252],"retainedRaw"],[0,"seal-readback.json",651,"ee9b9018dd56d1c18439d1a17b026779ced55a5028a7469eb186bdebd09a7b0c",[420,501,20,1796712801980939443],"retainedRaw"],[0,"source-after-final.json",19961,"a791f9aa2545b2a5ff786bb7d1b444ec6c0fd13de5033b4b5de1c9505a0b7ae0",[420,501,20,1796712781478790818],"retainedRaw"],[0,"source-after.json",19961,"a791f9aa2545b2a5ff786bb7d1b444ec6c0fd13de5033b4b5de1c9505a0b7ae0",[420,501,20,1796712781369875019],"retainedRaw"],[0,"source-before.json",19961,"a791f9aa2545b2a5ff786bb7d1b444ec6c0fd13de5033b4b5de1c9505a0b7ae0",[420,501,20,1796712668362310643],"retainedRaw"],[0,"workspace-owner-before-seal.json",355,"3860edc31eee7b012782bb2b824f948c344be443a727005cb845dbefdf039cf2",[420,501,20,1796712781579036520],"retainedRaw"],[0,"xcresult-attachments.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712760859836796],"retainedRaw"],[0,"xcresult-attachments.stdout",14282,"ba58a193559d07150a47f84f59d5047ac9701329ba55b852f94a62cb4de7b193",[420,501,20,1796712760924494161],"retainedRaw"],[0,"xcresult-summary.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712759808087437],"retainedRaw"],[0,"xcresult-summary.stdout",1164,"c857c844d470b8309ee9be1488fb55e3f3e679020871b4271f74cfca6b586f90",[420,501,20,1796712759925565289],"retainedRaw"],[0,"xcresult-tests.stderr",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",[420,501,20,1796712760337258230],"retainedRaw"],[0,"xcresult-tests.stdout",27716,"e6680258483f965c96feada086ed564d7c7559615b5c3025892c1a89f0a5ae98",[420,501,20,1796712760387348561],"retainedRaw"],[1,"inputs/canonical-phase-accounting-r2.py",6408,"77ffe2813a58313da5620b0a7681f3547275751c8256cd0a97235bc240a3c5d6",null,"wireControl"],[1,"inputs/canonical-phase-proof-inputs/legacy-native03-current-closure.json",7494,"736b12c745016f95dfab3ec91c0d23b5861fd6a53a745a2a668fbf5db3e7ed02",null,"wireControl"],[1,"inputs/canonical-phase-proof-inputs/legacy-primary.json",29808,"e7bf5b30044e114eae4efb441f86daa0adecd12a3ee721030c661b9f405e4448",null,"wireControl"],[1,"inputs/canonical-phase-proof-inputs/root-cold-r4-receipt.json",11508,"5e74175d5a92828b1b988b3cc2b7d06807564d0d457ab43d10fc930c434a6415",null,"wireControl"],[1,"inputs/cohort-compatibility-r1.json",25826,"ebbf972b3a22a6bb0cd4592355dcf2fb48bf5ae5b732b9f1c7b74e3032ba2aee",null,"wireControl"],[1,"inputs/cohort-pdf-array-source-review-r1.json",25383,"ab0f3b5fe5e0deee4befad3811a0de09e4974d0f704109ae826d9faa5971a1d5",null,"wireControl"],[1,"inputs/cohort-public-source-readback-r1.json",61078,"fc6171a0071cecf51c8a5ebb213838bea4ba0de35b7c9b1663aae91e6b244893",null,"wireControl"],[1,"inputs/cohort-source-materialization-r1.json",19411,"407238ebd9372797cc0dcbfe42d13e6c1250204f49441db281c13f6830b13991",null,"wireControl"],[1,"inputs/historical-dictionary-target-membership.json",6459,"3058d44604d146350c733377c8e4c1a4cfba70c1fc0a89e322c0494ce2538112",null,"wireControl"],[1,"inputs/original-App-Package.resolved",21317,"3c30632004f2af9072f76d4cd8b4344a811027e8670cd2b6c500fc2c52d80cc9",null,"wireControl"],[1,"inputs/original-dependency-git-map.json",216553,"f63e585e4308c82276910f8a1a9ea6d1fca0e715e3a64a40341519d78b5bd82c",null,"wireControl"],[1,"inputs/original-package-inputs.json",265863,"2e97c6a08e0972403c8235dddea36965a05573b8d55125c1f6ad09665917a397",null,"wireControl"],[1,"inputs/original-target-membership.json",14861,"7f5c2075fe565577c89631e482f7a1c50f1e1154267aa167c1c1dc8b623cbe23",null,"wireControl"],[1,"inputs/qualified-baseline-disposition.json",5100,"ccc44b2a01ba4c4767e367b80946edbfd396b161ac623510a18be387c94c5448",null,"wireControl"],[1,"inputs/research-fixture-source-review.json",6079,"b483ae36291b282650def540876b0a05bf2e5b22431e68c38dbf29834b7fe7f9",null,"wireControl"],[1,"inputs/root-product-fixture-source-review.json",4718,"c1aebcd86e2597a89b96ed47b31cc57d8ee815960ebf5636766613002624c4ac",null,"wireControl"],[1,"native-spec.json",14167,"261fb15736593db29289111f759d1ec908fd508102f273cb248e8c8acc557763",null,"wireControl"],[1,"remote_supervisor.py",19782,"935c5898dd70b6e272e9dfb24c132c2b5996320ea4c20fbf5710721369275125",null,"wireControl"],[1,"root-allocation.json",1231,"fb778455b30863c3cb066bfa6ce35aa39b3fabbf56cdfc6e3d80283e0690c681",null,"wireControl"],[1,"run_original_anytypecore_cohort.py",88334,"bf0eedac2c50d5d75503c46a0ad8836dd8d1df27fd1a1222f9d9d5166cd55db8",null,"wireControl"]],"bootstrapPayloadSHA256":"25f08323431db8f2161611b815edebeedc9d6a88dd3dcb76e7a277297581143e","bootstrapProducerSHA256":"37927748d624311482e0f9e28b89b1179486d56388b92c2776cbe5c8f79c1203","bootstrapRootAuthorizationReference":"6b8376c98d5d6563b27000e33397627696ceb951452b68d298257eb51e5c2d66","controller":"bf0eedac2c50d5d75503c46a0ad8836dd8d1df27fd1a1222f9d9d5166cd55db8","expectedCases":["HandlerKeyStorageRegistrationTests/testConcurrentFirstRegistrationsRetainEverySharedAndDistinctKeyHandler()","HandlerKeyStorageRegistrationTests/testEqualKeysShareRegistrationsWhileHashCollisionsStaySeparate()","HandlerKeyStorageRegistrationTests/testExplicitCancellationRemovesOnlyItsNativeRegistration()","HandlerKeyStorageRegistrationTests/testInterleavedKeysKeepTheirOwnRegistrationOrder()","HandlerKeyStorageRegistrationTests/testNewRegistrationAfterCancellationUsesTheOriginalPerKeyStore()","HandlerKeyStorageRegistrationTests/testRetainedNativeTokenMakesTheRegisteredHandlerRetrievable()","HandlerKeyStorageRegistrationTests/testReturnedKeyedSnapshotRetainsTheOriginalHandlerAfterCancellation()","HandlerKeyStorageRegistrationTests/testSequentialRegistrationsPreserveOrderAndDuplicateOccurrences()","HandlerKeyStorageRegistrationTests/testTokenDeinitializationCancelsOnlyItsOwnKeyedRegistration()","HandlerKeyStorageRegistrationTests/testUnknownKeysHaveNoHandlers()","SynchronizedArrayReleaseTests/testAssigningTheSameReferenceDoesNotReleaseItEarly()","SynchronizedArrayReleaseTests/testConcurrentOriginalAppendsRemovalsAndSnapshotsDrainEveryOperation()","SynchronizedArrayReleaseTests/testEmptyAndAllMatchingPredicateRemovalPreserveNativeVisits()","SynchronizedArrayReleaseTests/testNoMatchingPredicateKeepsEveryValueUntilActualRemoval()","SynchronizedArrayReleaseTests/testPredicateKeepsItsOriginalAtomicBoundaryAgainstARealReader()","SynchronizedArrayReleaseTests/testPredicateRemovalReleasesOnlySelectedValuesAfterFinalOrderedState()","SynchronizedArrayReleaseTests/testRemoveAllValuesCanReadTheEmptyOriginalArrayDuringDeinit()","SynchronizedArrayReleaseTests/testReplacementRetainsReferenceInsideOriginalValueType()","SynchronizedArrayReleaseTests/testReplacementValueCanReadTheReplacementDuringDeinit()","SynchronizedArrayReleaseTests/testReturnedOriginalSnapshotKeepsRemovedValuesUntilExternalRelease()","SynchronizedArrayThrowingIterationTests/testBoundedParallelAppendsDrainAfterThrowReleaseWitness()","SynchronizedArrayThrowingIterationTests/testCallbackStillRunsUnderOriginalNonrecursiveLock()","SynchronizedArrayThrowingIterationTests/testEmptyIterationDoesNotCallThrowingBodyAndReleasesLock()","SynchronizedArrayThrowingIterationTests/testErrorCaughtInsideCallbackDoesNotEscapeOrStopIteration()","SynchronizedArrayThrowingIterationTests/testNonthrowingIterationPreservesOrderDuplicatesAndStorage()","SynchronizedArrayThrowingIterationTests/testOriginalReadsAndMutationsWorkAfterThrowingIteration()","SynchronizedArrayThrowingIterationTests/testRepeatedThrowsOnSameInstanceRetainIndependentErrorAndRelease()","SynchronizedArrayThrowingIterationTests/testThrowAtFirstElementPreservesExactErrorAndStopsVisiting()","SynchronizedArrayThrowingIterationTests/testThrowAtLastElementStillReleasesLock()","SynchronizedArrayThrowingIterationTests/testThrowInMiddleStopsAtExactOccurrenceAmongDuplicates()","SynchronizedDictionaryReleaseTests/testConcurrentOriginalMutationsAndSnapshotsDrainEveryIntroducedOperation()","SynchronizedDictionaryReleaseTests/testEqualKeyOverwritePreservesTheNativeStoredKeyIdentity()","SynchronizedDictionaryReleaseTests/testNilSetterRetainsTheStoredKeyRatherThanOnlyTheEqualLookupKey()","SynchronizedDictionaryReleaseTests/testNilSetterValueCanReadTheMissingEntryDuringDeinit()","SynchronizedDictionaryReleaseTests/testRemoveAllRetainsBothStoredKeysAndValuesThroughUnlock()","SynchronizedDictionaryReleaseTests/testRemoveAllValuesCanReadTheEmptyOriginalDictionaryDuringDeinit()","SynchronizedDictionaryReleaseTests/testRemoveValueCanReadTheMissingEntryDuringDeinit()","SynchronizedDictionaryReleaseTests/testRemoveValueRetainsTheStoredKeyRatherThanOnlyTheEqualLookupKey()","SynchronizedDictionaryReleaseTests/testReplacementValueCanReadTheReplacementDuringDeinit()","SynchronizedDictionaryReleaseTests/testReturnedOriginalSnapshotKeepsRemovedValueUntilExternalRelease()"],"labels":["read-1","read-2","read-3","read-4","read-5","read-6","original-xcode-help","original-resolve","read-7","read-8","read-9","read-10","read-11","read-12","read-13","read-14","read-15","read-16","read-17","before-native-pulse-git-tree","read-18","read-19","read-20","read-21","read-22","read-23","read-24","read-25","read-26","read-27","read-28","before-native-swift-log-git-tree","read-29","read-30","read-31","read-32","read-33","read-34","read-35","read-36","read-37","read-38","read-39","before-native-swift-protobuf-git-tree","original-schemes","original-destinations","read-40","read-41","original-native40","xcresult-summary","xcresult-tests","xcresult-attachments","read-42","read-43","read-44","read-45","read-46","read-47","read-48","read-49","read-50","read-51","read-52","after-native-pulse-git-tree","read-53","read-54","read-55","read-56","read-57","read-58","read-59","read-60","read-61","read-62","read-63","after-native-swift-log-git-tree","read-64","read-65","read-66","read-67","read-68","read-69","read-70","read-71","read-72","read-73","read-74","after-native-swift-protobuf-git-tree"],"originalPayloadPaths":["inputs/canonical-phase-accounting-r2.py","inputs/canonical-phase-proof-inputs/legacy-native03-current-closure.json","inputs/canonical-phase-proof-inputs/legacy-primary.json","inputs/canonical-phase-proof-inputs/root-cold-r4-receipt.json","inputs/cohort-compatibility-r1.json","inputs/cohort-pdf-array-source-review-r1.json","inputs/cohort-public-source-readback-r1.json","inputs/cohort-source-materialization-r1.json","inputs/historical-dictionary-target-membership.json","inputs/original-App-Package.resolved","inputs/original-dependency-git-map.json","inputs/original-package-inputs.json","inputs/original-target-membership.json","inputs/qualified-baseline-disposition.json","inputs/research-fixture-source-review.json","inputs/root-product-fixture-source-review.json","native-spec.json","remote_supervisor.py","root-allocation.json","run_original_anytypecore_cohort.py"],"processPIDs":[83333,83340,83341,83342,83343,83344,83345,83346,83347,83348,83546,83547,83548,83549,83550,83551,83552,83553,83554,83555,83556,83557,83558,83559,83560,83561,83562,83563,83564,83565,83566,83567,83568,83569,83570,83571,83572,83573,83574,83575,83576,83577,83578,83579,83580,83587,83588,83591,83593,83594,83595,84001,84002,84003,84004,84005,84006,84007,84008,84011,84012,84013,84014,84018,84022,84034,84050,84099,84100,84101,84103,84110,84111,84113,84118,84119,84120,84126,84128,84129,84130,84131,84133,84134,84135,84136,84137,84138,84139,84140],"readerPID":74191,"retainedRawBytes":14702891,"retainedRawCount":198,"retainedRawEnvelope":{"bytes":19710458,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/candidate-r5-actual-outcome-intake-r1/actual-failure-mac1-r2.stdout","sha256":"c47bff315fccd5c7f63fdda83c66c1f25ef6b5e7c372c70bdd7215653b6fd971"},"retainedRawReadback":{"bytes":251265,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/candidate-r5-actual-outcome-intake-r1/actual-complete-raw-readback-r5.json","sha256":"25d4f77283c790e73516f4657596ab3b3b125cf643fb3502cc598d8eadc27a26"},"roots":["/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/candidate-r5/evidence/core40-candidate-r5-20261208","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/candidate-r5","/Users/m1/builds/pinkha-next-anytypecore-cohort40-candidate-r5-255b921a","/Users/m1/.local/state/mac-storage/leases"],"source":"0af837576d9632f208adab56ce87892be64113cc","spec":"261fb15736593db29289111f759d1ec908fd508102f273cb248e8c8acc557763","wireBytes":987325,"wireCount":87,"witnessBytes":47239,"witnessCount":64,"wrapperBudgetFailure":{"erasedByCustody":false,"wrapperAllowanceBytes":25165824,"wrapperKernelMaxRSSBytes":34275328,"wrapperMemoryBudgetExceeded":true},"xcresultBytes":493445,"xcresultFiles":168}')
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
assert len(bound)==285 and len(retained_raw)==198 and sum(x["bytes"] for x in retained_raw.values())==14702891
assert len(wire_expected)==87 and sum(x["bytes"] for x in wire_expected.values())==987325
assert len(witness_expected)==64 and sum(x["bytes"] for x in witness_expected.values())==47239


# This original reader is bound to the actual ended Core40 candidate result, including its separate supervisor budget failure.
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
assert r["status"]=="ACTUAL_CORE40_CANDIDATE_PASS_ALL_CUSTODY_CLOSED" and r["exit"]==0
assert r["resolveDispatched"] is True and r["resolveExit"]==0
assert r["nativeDispatched"] is True and r.get("nativeExit")==0
assert r["tests_run"]==40 and r["fixtureMethods"]==40 and r["nativeAcceptance"] is True
cases=r["actualCases"]
assert hashlib.sha256(json.dumps(cases,sort_keys=True,separators=(",",":")).encode()).hexdigest()==CFG["actualCasesSHA256"]
assert cases["expected"]==CFG["expectedCases"] and len(cases["cases"])==cases["actualNativeCaseNodes"]==40
assert cases["complete40"] is True and not cases["unexpectedCases"]
assert cases["counts"]=={"failedTests":0,"passedTests":40,"skippedTests":0,"totalTestCount":40}
assert cases["rawNativeExit"]==0 and cases["baselineFailureAssumed"] is False and cases["nativeAcceptance"] is True
assert cases["exportedWitnessContentQualified"] is False and cases["attachmentExportExit"]==0
assert r["sourceStable"] is True and r["sourceBefore"]==r["sourceAfter"]
assert r["dependenciesStable"] is True and r["originalPinStable"] is True and r["resolverOutputsStable"] is True
assert r["sourceAndDependencyProofComplete"] is True and r["originalPackageManifestUnchanged"] is True
assert r["custodyComplete"] is True and r["completeCustody"]==CFG["archive"]
# This is the retained producer observation, not permission to reuse its cache.
assert r["cacheReuseSafe"] is True and r["pendingCandidateAuthorized"] is False and r["otherCohortAuthorized"] is False
assert r["innerChildrenClosed"] is True and r["allActualChildrenClosed"] is True and r["closure_pending"] is False
assert not any(r.get(k) for k in ("cleanupErrors","custodyError","terminalWriteError","finalEvidenceError","error","traceback"))
assert s["allOriginalProcessesClosed"] is True and s["exitCode"]==1
assert s["status"]=="ORIGINAL_RESULT_RETAINED_ALL_OWNED_CLOSED" and s["launchIdentityUnknown"] is False
assert s["controllerForceKilled"] is False and s["nonzeroGroupSignals"] is False and not s["outputCloseErrors"]
assert s["controllerPID"]==s["controllerPGID"]==r["controller_pid"]==r["controller_pgid"]==83340
assert s["wrapperPID"]==s["wrapperPGID"]==83333
assert s["wrapperMemoryBudgetExceeded"] is True and s["wrapperKernelMaxRSSBytes"]==34275328
for lease in (l,sl):
    assert lease["state"]=="finished" and lease["closure_pending"] is False and lease["closure_state"]=="verified"
assert l["pid"]==l["pgid"]==83340 and sl["pid"]==sl["pgid"]==83333
assert l["workspace"]==str(WORK) and sl["workspace"]==str(OLD)
assert l["exit"]==0 and sl["exit_code"]==1 and l["cache_reuse_safe"] is True
assert sl["estimate_memory_bytes"]==CFG["wrapperBudgetFailure"]["wrapperAllowanceBytes"]==24*MIB
assert r["finishedLeaseSHA256"]==CFG["expected"][str(lp)]
owner_path=WORK/".anytypecore-cohort40-owner.json"
owner=json.loads(read(owner_path,CFG["expected"][str(owner_path)])[0])
assert owner["agent_id"]==AGENT and owner["conversation_id"]==CONV and owner["attempt"]==ATTEMPT
assert owner["source"]==CFG["source"] and owner["cacheReuseSafe"] is True and owner["phaseFinished"] is True
assert r["terminalWorkspaceOwnerSHA256"]==CFG["expected"][str(owner_path)]
labels=CFG["labels"]
assert [x["label"] for x in r["commands"]]==labels and len(r["actualChildClosure"])==88
pairs=[("actual-supervisor",83333,83333),("actual-controller",83340,83340)]
for x in r["commands"]:
    assert x["parentReaped"] and x["signalAuthorityRetired"] and x["closureVerified"]
    assert x["pidAbsent"] and x["groupAbsent"] and not x.get("launchIdentityUnknown")
    assert not x["outputCloseErrors"]
    pairs.append((x["label"],x["pid"],x["pgid"]))
assert [x[1] for x in pairs]==CFG["processPIDs"]
native_commands=[x for x in r["commands"] if x["label"]=="original-native40"]
assert len(native_commands)==1
native=native_commands[0]
assert native["exit"]==0 and not native.get("interruption") and not native.get("cleanup")
assert l["owned_children"]==[{"phase":x["label"],"pid":x["pid"],"pgid":x["pgid"]} for x in r["commands"][-len(l["owned_children"]):]]
assert l["phase"]==l["owned_children"][-1]["phase"]=="after-native-swift-protobuf-git-tree"
pairs.append(("prior-raw-reader",CFG["readerPID"],CFG["readerPID"]))
observations=[{"label":label,"pid":pid,"pgid":pgid,"pidAbsent":absent(pid),"groupAbsent":absent(pgid,True),"signalsSent":False} for label,pid,pgid in pairs]
assert len(observations)==91 and all(x["pidAbsent"] and x["groupAbsent"] for x in observations)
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
assert manifest["members"]==10091 and manifest["actualCases"]==cases
assert manifest["nativeDispatched"] is True and manifest["nativeExit"]==0
assert manifest["sourceDirectoryPresent"] and manifest["cacheDirectoryPresent"] and manifest["originalSource72Materialized"]
assert manifest["metadataRestoreQualification"] is False
ROOTS={"original-source":WORK/"source","original-private-cache":WORK/"cache","frozen-controls":OLD/"inputs","raw-evidence":OUT}
assert set(manifest["trees"])==set(ROOTS) and manifest["retainedRoots"]==sorted(ROOTS)
assert {k:len(v) for k,v in manifest["trees"].items()}=={"original-source":110,"original-private-cache":9535,"frozen-controls":18,"raw-evidence":428}
rows={}
for prefix,entries in manifest["trees"].items():
    for name,row in entries.items():
        assert name=="." or (not Path(name).is_absolute() and ".." not in Path(name).parts)
        key=prefix if name=="." else prefix+"/"+name
        assert key not in rows;rows[key]=row
assert len(rows)==10091
archive=OUT/"complete-phase.tar.gz"
assert str(archive)==CFG["archive"]["archive"] and archive.resolve()==archive
assert archive.stat().st_size==423655280 and stream_hash(archive)==CFG["archive"]["sha256"]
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
assert seen==set(rows) and total==816420091==CFG["archive"]["fileBytes"]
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
assert len(inputs)==16 and sum(x["bytes"] for x in inputs)==727866
pm=json.loads(read(OLD/"inputs/original-package-inputs.json","2e97c6a08e0972403c8235dddea36965a05573b8d55125c1f6ad09665917a397")[0])
assert pm["candidate"]==CFG["source"] and pm["originalFileCount"]==68 and pm["phaseFileCount"]==72
assert len(pm["candidateFiles"])==72 and len(spec["expectedCases"])==40 and spec["expectedCases"]==CFG["expectedCases"]
package=[]
for name,row in sorted(pm["candidateFiles"].items()):
    assert name.startswith(("Modules/AnytypeCore/","Modules/Logger/","Modules/AppTarget/"))
    assert row["gitMode"]=="100644"
    b,item=read(WORK/"source"/name,row["sha256"])
    assert len(b)==row["bytes"] and hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()==row["gitBlob"]
    package.append(item)
assert len(package)==72 and sum(x["bytes"] for x in package)==189552
# Every archive member and live file above is still read in full. Suppress
# duplicate wire bodies only: all 198 prior raw bodies are bound/re-read, and
# the whole XCResult subtree remains streamed/hashed against the sealed rows.
# Capture exactly the 64 exported witnesses, 20 staged controls, and three
# missing original files. The two log bodies are source-derived expectations;
# full physical bytes and stable current metadata must match or the read fails.
# First physical observation of the one receipt explicitly emitted by the
# original bootstrap. No historical body, digest, or metadata is invented.
bootstrap_path=OLD/"bootstrap-receipt.json"
bootstrap_metadata_before=stable(bootstrap_path.lstat())
bootstrap_body,bootstrap_item=read(bootstrap_path)
assert len(bootstrap_body)+987325<=12*MIB
bootstrap=json.loads(bootstrap_body)
bootstrap_expected={"schema":"pinkha.anytypecore-cohort40-native-bootstrap/1",
 "agent_id":AGENT,"conversation_id":CONV,"run":"chat-3c33b21eeb3f4aae90058dc1f3074308",
 "host":"109bcd84-6a7a-475f-9c53-0cf427912d04","source":CFG["source"],
 "attempt":ATTEMPT,"control":str(OLD),"controllerSHA256":CFG["controller"],
 "nativeSpecSHA256":CFG["spec"],"supervisorSHA256":wire_expected[str(OLD/"remote_supervisor.py")]["sha256"],
 "allocationSHA256":CFG["allocation"],"payloadSHA256":CFG["bootstrapPayloadSHA256"],
 "rootAuthorizationReference":CFG["bootstrapRootAuthorizationReference"],
 "status":"SAME_PID_SUPERVISOR_EXEC_INTENT","pid":83333,"pgid":83333,
 "nativeTestsByBootstrap":0,"generatorInvocations":0,"compilerCommands":0,"deviceActions":0,"childrenSpawned":0,
 "handoffStarted":True,"allOwnedChildrenClosed":True,"metadataOnly":True,"sourceWorkspaceCreated":False}
assert all(type(bootstrap.get(k)) is type(v) and bootstrap.get(k)==v for k,v in bootstrap_expected.items()),"Original bootstrap identity mismatch"
assert r["workspace"]==spec["work"]==str(WORK)==CFG["roots"][2]
bootstrap_files={name:{"bytes":wire_expected[str(OLD/name)]["bytes"],"sha256":wire_expected[str(OLD/name)]["sha256"]} for name in CFG["originalPayloadPaths"]}
assert bootstrap["files"]==bootstrap_files and len(bootstrap_files)==20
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
assert sum(t=="file" for t in expected_control_types.values())==452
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
        assert len(b)+987325<=12*MIB
        continue
    if path in retained_raw:
        assert row["sha256"]==retained_raw[path]["sha256"] and row["size"]==retained_raw[path]["bytes"]
        suppressed_raw.add(path);continue
    if path.startswith(str(OUT/"AnytypeCoreCohort40.xcresult")+"/"):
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
expected_xcresult={str(OUT/name):row for name,row in manifest["trees"]["raw-evidence"].items() if name.startswith("AnytypeCoreCohort40.xcresult/") and row["type"]=="file"}
assert suppressed_xcresult==expected_xcresult and len(suppressed_xcresult)==CFG["xcresultFiles"]
assert sum(x["size"] for x in suppressed_xcresult.values())==CFG["xcresultBytes"]==493445
assert set(captured)==set(wire_expected) and len(captured)==87 and raw_bytes==987325
assert set(witness_expected)<=set(captured) and len(witness_expected)==64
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
 "schema":"pinkha.anytypecore-cohort40-complete-candidate-independent-closure/1",
 "atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "readerPID":os.getpid(),"readerPGID":os.getpgrp(),
 "actualResolveExit":0,"actualNativeDispatched":True,"actualNativeExit":0,
 "actualTests":40,"actualCases":cases,"nativeAcceptance":True,"cacheReuseAuthorized":False,
 "baselineFailureAssumed":False,"actualWrapperBudgetFailure":CFG["wrapperBudgetFailure"],
 "exportedWitnessContentQualified":False,"candidateExecutionAuthorized":False,
 "custodyPass":True,"archive":CFG["archive"],"logicalFileBytes":total,
 "all10091MembersIndependentlyReadAndMatched":True,"all10091ManifestNodesCurrentlyExact":True,
 "archivedRawRootMtimeIsHistorical":True,"completeCurrentControlRows":control_before,
 "currentManifestRoots":current_roots,"rawFiles":captured,"rawCapturedBytes":raw_bytes,
 "originalBindings":originals,"original72Files":package,"declared16Inputs":inputs,
 "all198RetainedRawBodiesReverified":True,"retainedRawCount":198,"retainedRawBytes":14702891,
 "retainedRawEnvelope":CFG["retainedRawEnvelope"],"retainedRawReadback":CFG["retainedRawReadback"],
 "retainedRawMetadataBindings":retained_raw,"wireSelection":wire_expected,
 "additionalExpectedBodies":CFG["additionalExpectedBodies"],
 "additionalPhysicalMetadataBefore":additional_metadata_before,"additionalPhysicalMetadataAfter":additional_metadata_after,
 "all285OriginalBodiesReverified":True,"completeControlMembershipMatched":True,"completeControlRegularFiles":452,
 "captured64Witnesses":{p:captured[p] for p in witness_expected},
 "firstPhysicalBootstrapReceipt":bootstrap_wire,"bootstrapPreviousPhysicalObservation":False,
 "bootstrapOriginalIdentityAndPayload20Matched":True,"bootstrapProducerSHA256":CFG["bootstrapProducerSHA256"],
 "bootstrapMetadataBefore":bootstrap_metadata_before,"bootstrapMetadataAfter":bootstrap_metadata_after,
 "totalCapturedBytesIncludingBootstrap":raw_bytes+bootstrap_wire["bytes"],"totalCapturedFilesIncludingBootstrap":88,
 "suppressedXCResultWireFiles":len(suppressed_xcresult),"suppressedXCResultWireBytes":493445,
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
