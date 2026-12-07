import os,json,hashlib,base64,stat,signal,datetime,socket,fcntl,ctypes,tarfile,time,resource
from pathlib import Path
signal.alarm(480)
DEADLINE=time.monotonic()+450
MIB=1024**2
def remaining():assert time.monotonic()<DEADLINE
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04" and os.getuid()==os.geteuid()==501
OUT=Path("/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1/evidence/core40-baseline-r1-20261207")
OLD=Path("/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1")
WORK=Path("/Users/m1/builds/pinkha-next-anytypecore-cohort40-baseline-r1-255b921a")
LEDGER=Path("/Users/m1/.local/state/mac-storage")
ATTEMPT="core40-baseline-r1-20261207"
AGENT="agent-3f0aa566e5f5467cb3a39b8f30884658"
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

CFG=json.loads('{"allocation":"0be0f2f5ffe23c1f8481df88f385999003f9e68734e75ca50547ab5165d8cb07","archive":{"allMembersReadBack":true,"allOwnedCommandGroupsClosed":true,"archive":"/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1/evidence/core40-baseline-r1-20261207/complete-phase.tar.gz","bytes":199590132,"fileBytes":250726354,"liveTreesStable":true,"manifest":"/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1/evidence/core40-baseline-r1-20261207/complete-manifest.json","manifestSHA256":"b2f5386b1abefab566cd757555881bdb8abfa9c5aa618130d971aca17dc2a38c","members":365,"sha256":"385e43580355b29fe7bb41f10cb509b00a51db322edb0dd9c750d28606c98b02"},"controller":"d250f092242db8d669dd39bee86371eb6acb712b1774f8857f882e9b1ee87cd5","expected":{"/Users/m1/.local/state/mac-storage/leases/pinkha-next-anytypecore-cohort40-255b921a-core40-baseline-r1-20261207-supervisor.json":"1ee7977cc7b76b8bb9e88a17e914ac25997cebeffe3ee79d0a3425c314c6c5c0","/Users/m1/.local/state/mac-storage/leases/pinkha-next-anytypecore-cohort40-255b921a-core40-baseline-r1-20261207.json":"dba96b5fd373e8c944dda998d919c7ce8e6682265a1dd7456484fa189ddbd9c9","/Users/m1/builds/pinkha-next-anytypecore-cohort40-baseline-r1-255b921a/.anytypecore-cohort40-owner.json":"c46ff4d2e433b21fd4c74b411eaa0521e8a9a475a5042df0cbfbcf6d9e8a95be","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1/core40-baseline-r1-20261207-supervisor.json":"af3ac0f22f64eebdaaabd00a66abdbe5c90538144545c77bc6f7507b8f19f558","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1/evidence/core40-baseline-r1-20261207/complete-manifest.json":"b2f5386b1abefab566cd757555881bdb8abfa9c5aa618130d971aca17dc2a38c","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1/evidence/core40-baseline-r1-20261207/executed-spec.json":"4e0faec469c9e3b19f2fa70d8119a7dcde9faf57819b0a316cb576d4763544eb","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1/evidence/core40-baseline-r1-20261207/execution-receipt-before-seal.json":"a396c77f03528725bfe9e62220c698327c7bdc50708387fa5be5a8fffc8ae9b5","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1/evidence/core40-baseline-r1-20261207/native-lease-before-seal.json":"e03e9519776e70af088f2aa09c24115149d8d7294840ab858040956e187220ab","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1/evidence/core40-baseline-r1-20261207/original-resolve.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1/evidence/core40-baseline-r1-20261207/original-resolve.stdout":"d99e11a47dd2a8bf57ed2949954992bd3d7558159c97f94cb10bda93dfd08083","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1/evidence/core40-baseline-r1-20261207/original-xcode-help.stderr":"4c0f1d25c362f0cdd828783321605d0d2ced90629fc66560286284b82182dc4b","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1/evidence/core40-baseline-r1-20261207/original-xcode-help.stdout":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1/evidence/core40-baseline-r1-20261207/read-1.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1/evidence/core40-baseline-r1-20261207/read-1.stdout":"8623764da734de211423c1eb56eadac3d384f9c2685c685a642c3090fbb65acd","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1/evidence/core40-baseline-r1-20261207/read-2.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1/evidence/core40-baseline-r1-20261207/read-2.stdout":"c42316e609a7bc837c19fd213e9c8bb81b92613a194f5dab1f8cbc0efabb8f9b","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1/evidence/core40-baseline-r1-20261207/read-3.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1/evidence/core40-baseline-r1-20261207/read-3.stdout":"694b44731d0b415c5b11d844151e466d7f5e200a95627efda377f232f1a6ab77","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1/evidence/core40-baseline-r1-20261207/read-4.stderr":"bbc8b176d3c74d4c5a7fd00b40280f98168e116d5272273bfe8e71407625540e","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1/evidence/core40-baseline-r1-20261207/read-4.stdout":"04630ab8fa201f57c63c59730e638135e32584a97e16e004a417eb8ed283dc83","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1/evidence/core40-baseline-r1-20261207/read-5.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1/evidence/core40-baseline-r1-20261207/read-5.stdout":"98ec1edfdd0153a7f67baccc3fc2481b06de7a75d245263efaab2412ee753e57","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1/evidence/core40-baseline-r1-20261207/read-6.stderr":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1/evidence/core40-baseline-r1-20261207/read-6.stdout":"7da0fd6d11521838939c36a6c45bfaeb893ecd0f8db281f9093f2c93af465ed1","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1/evidence/core40-baseline-r1-20261207/receipt.json":"7ee0b5daff22305198f1f051a34d05ad2abe23c2b1d1ead39662a3fe8782ac71","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1/evidence/core40-baseline-r1-20261207/root-allocation.json":"0be0f2f5ffe23c1f8481df88f385999003f9e68734e75ca50547ab5165d8cb07","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1/evidence/core40-baseline-r1-20261207/seal-readback.json":"8f26b2ec9242f72294fbfe503dee6dd90d59ce6aabea89af579e248e808d0808","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1/evidence/core40-baseline-r1-20261207/source-after-final.json":"d03c84e3c44e1b17e8c00f95e81cf15b9f89888e34347e07ed3efec56d739a34","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1/evidence/core40-baseline-r1-20261207/source-before.json":"d03c84e3c44e1b17e8c00f95e81cf15b9f89888e34347e07ed3efec56d739a34","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1/evidence/core40-baseline-r1-20261207/workspace-owner-before-seal.json":"9aff1fb37b00ab2f74c3b7c735cf83686596ca33c35ce2648dcc60a937e4ccfe","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1/native-spec.json":"4e0faec469c9e3b19f2fa70d8119a7dcde9faf57819b0a316cb576d4763544eb","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1/remote_supervisor.py":"88c2265243356960bd61fe9fdbe30620b92e8fbc3ddba86e6564bc2e47c59499","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1/root-allocation.json":"0be0f2f5ffe23c1f8481df88f385999003f9e68734e75ca50547ab5165d8cb07","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1/run_original_anytypecore_cohort.py":"d250f092242db8d669dd39bee86371eb6acb712b1774f8857f882e9b1ee87cd5"},"readerPID":18796,"source":"b766e38a3f84b359d59e992eb513fbce54ee0e54","spec":"4e0faec469c9e3b19f2fa70d8119a7dcde9faf57819b0a316cb576d4763544eb"}')

# This reader is bound to the actual ended resolve-only failure.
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
assert r["resolveDispatched"] is True and r["resolveExit"]==-15
assert r["nativeDispatched"] is False and r.get("nativeExit") is None
assert r["tests_run"]==0 and r.get("actualCases") is None and r["nativeAcceptance"] is False
assert r["sourceStable"] is True and r["sourceBefore"]==r["sourceAfter"]
assert r["custodyComplete"] is True and r["completeCustody"]==CFG["archive"]
assert r["cacheReuseSafe"] is False and r["pendingCandidateAuthorized"] is False
assert r["innerChildrenClosed"] is True and r["allActualChildrenClosed"] is True and r["closure_pending"] is False
assert not any(r.get(k) for k in ("cleanupErrors","custodyError","terminalWriteError","finalEvidenceError"))
assert r["error"]["type"]=="FileNotFoundError" and "allocated_owned_bytes" in r["traceback"]
assert str(WORK/"cache/swift-modules/N48ZP3I2LNUD/Foundation-24LYWIP48SHNP.pcm.lock") in r["traceback"]
assert s["allOriginalProcessesClosed"] is True and s["exitCode"]==1
assert s["status"]=="ORIGINAL_RESULT_RETAINED_ALL_OWNED_CLOSED" and s["launchIdentityUnknown"] is False
assert s["controllerForceKilled"] is False and s["nonzeroGroupSignals"] is False and not s["outputCloseErrors"]
assert s["controllerPID"]==s["controllerPGID"]==r["controller_pid"]==r["controller_pgid"]==15993
assert s["wrapperPID"]==s["wrapperPGID"]==15981
for lease in (l,sl):
    assert lease["state"]=="finished" and lease["closure_pending"] is False and lease["closure_state"]=="verified"
assert l["pid"]==l["pgid"]==15993 and sl["pid"]==sl["pgid"]==15981
assert l["workspace"]==str(WORK) and sl["workspace"]==str(OLD)
assert l["exit"]==sl["exit_code"]==1 and l["cache_reuse_safe"] is False
assert r["finishedLeaseSHA256"]==CFG["expected"][str(lp)]
owner_path=WORK/".anytypecore-cohort40-owner.json"
owner=json.loads(read(owner_path,CFG["expected"][str(owner_path)])[0])
assert owner["agent_id"]==AGENT and owner["conversation_id"]==CONV and owner["attempt"]==ATTEMPT
assert owner["source"]==CFG["source"] and owner["cacheReuseSafe"] is False and owner["phaseFinished"] is True
assert r["terminalWorkspaceOwnerSHA256"]==CFG["expected"][str(owner_path)]
labels=["read-"+str(i) for i in range(1,7)]+["original-xcode-help","original-resolve"]
assert [x["label"] for x in r["commands"]]==labels and len(r["actualChildClosure"])==8
pairs=[("actual-supervisor",15981,15981),("actual-controller",15993,15993)]
for x in r["commands"]:
    assert x["parentReaped"] and x["signalAuthorityRetired"] and x["closureVerified"]
    assert x["pidAbsent"] and x["groupAbsent"] and not x.get("launchIdentityUnknown")
    assert not x["outputCloseErrors"]
    pairs.append((x["label"],x["pid"],x["pgid"]))
assert [x[1] for x in pairs]==[15981,15993,15994,15995,15996,15997,15998,15999,16000,16001]
resolve=r["commands"][-1]
assert resolve["interruption"]==r["error"] and resolve["cleanup"]["signals"]==[15]
assert resolve["cleanup"]["exit"]==resolve["exit"]==-15
assert l["owned_children"]==[{"phase":x["label"],"pid":x["pid"],"pgid":x["pgid"]} for x in r["commands"][-len(l["owned_children"]):]]
assert l["phase"]==l["owned_children"][-1]["phase"]=="original-resolve"
pairs.append(("prior-raw-reader",CFG["readerPID"],CFG["readerPID"]))
observations=[{"label":label,"pid":pid,"pgid":pgid,"pidAbsent":absent(pid),"groupAbsent":absent(pgid,True),"signalsSent":False} for label,pid,pgid in pairs]
assert len(observations)==11 and all(x["pidAbsent"] and x["groupAbsent"] for x in observations)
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
assert manifest["members"]==365 and manifest["actualCases"] is None
assert manifest["nativeDispatched"] is False and manifest["nativeExit"] is None
assert manifest["sourceDirectoryPresent"] and manifest["cacheDirectoryPresent"] and manifest["originalSource72Materialized"]
assert manifest["metadataRestoreQualification"] is False
ROOTS={"original-source":WORK/"source","original-private-cache":WORK/"cache","frozen-controls":OLD/"inputs","raw-evidence":OUT}
assert set(manifest["trees"])==set(ROOTS) and manifest["retainedRoots"]==sorted(ROOTS)
assert {k:len(v) for k,v in manifest["trees"].items()}=={"original-source":107,"original-private-cache":216,"frozen-controls":17,"raw-evidence":25}
rows={}
for prefix,entries in manifest["trees"].items():
    for name,row in entries.items():
        assert name=="." or (not Path(name).is_absolute() and ".." not in Path(name).parts)
        key=prefix if name=="." else prefix+"/"+name
        assert key not in rows;rows[key]=row
assert len(rows)==365
archive=OUT/"complete-phase.tar.gz"
assert str(archive)==CFG["archive"]["archive"] and archive.resolve()==archive
assert archive.stat().st_size==199590132 and stream_hash(archive)==CFG["archive"]["sha256"]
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
assert seen==set(rows) and total==250726354==CFG["archive"]["fileBytes"]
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
 "actualResolveExit":-15,"actualNativeDispatched":False,"actualNativeExit":None,
 "actualTests":0,"actualCases":None,"nativeAcceptance":False,"cacheReuseAuthorized":False,
 "custodyPass":True,"archive":CFG["archive"],"logicalFileBytes":total,
 "all365MembersIndependentlyReadAndMatched":True,"all365ManifestNodesCurrentlyExact":True,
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
assert len(payload.encode())<=16*MIB
assert int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)<=232*MIB
print(payload,flush=True)
