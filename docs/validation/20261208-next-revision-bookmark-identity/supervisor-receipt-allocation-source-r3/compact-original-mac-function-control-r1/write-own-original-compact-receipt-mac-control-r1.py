import pathlib as pathlib,json,hashlib,os,socket,stat,signal,time
P=pathlib.Path
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04" and os.getuid()==os.geteuid()==501
signal.alarm(18)
D=P('/Users/m1/builds/pinkha-next-255b921a/root-original-compact-receipt-function-control-r1')
parent=D.parent;st=parent.lstat()
assert stat.S_ISDIR(st.st_mode) and st.st_uid==501 and parent.resolve()==parent and not parent.is_symlink()
assert not os.path.lexists(D)
assert hashlib.sha256(P("/Users/m1/AGENTS.md").read_bytes()).hexdigest()=="5732d515f02686712a71ddbfaa35e619817971a40abb2a84f861bd41c6293cdc"
assert hashlib.sha256(P("/Users/m1/builds/AGENTS.md").read_bytes()).hexdigest()=="a77f838d3190af534973dfa965364396a69201f73ac415b1579b0269fa360c76"
source=P("/Users/m1/builds/pinkha-next-revision-bookmark-controls-255b921a/baseline-r1/evidence/bookmark-baseline-r1-20261208/receipt.json")
before=source.lstat()
assert stat.S_ISREG(before.st_mode) and before.st_uid==501 and not source.is_symlink() and source.resolve()==source and before.st_size==3883719
raw=source.read_bytes()
assert hashlib.sha256(raw).hexdigest()=="ab442b8639eb8d0484dd6269b7f91a44f606c31c5530cdde8e2eb7181808d7bf"
value=json.loads(raw)
def put(path, value, *, compact=False):
    path = P(path)
    temporary = path.with_name(path.name + ".next-" + str(os.getpid()))
    with temporary.open("x") as f:
        if compact:
            json.dump(value, f, separators=(",", ":"), sort_keys=True)
        else:
            json.dump(value, f, indent=2, sort_keys=True)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(temporary, path)
D.mkdir(mode=0o700,exist_ok=False)
owner={"schema":"pinkha-root-original-compact-receipt-function-control/1","agent_id":"agent-47d24eb4e77347f6a89ad79ed46edd17","conversation_id":"conv-255b921ab603498188a57fe1ea49dfdb","sourceOnly":True,"Native":0,"historicalInputOnly":True,"originalProducerSHA256":"408fd37dbf8e386e66a2bf0e73c67c94684d7b2d75164c293eca963b70ff3781","candidateProducerSHA256":"576616651edccdabb93a1ef46a4b9aa22195e40d9932bed9f21221675127b23d","originalInputPath":str(source)}
put(D/"owner.json",owner)
put(D/"receipt.json",value,compact=True)
cb=(D/"receipt.json").read_bytes()
assert len(cb)==2461327 and hashlib.sha256(cb).hexdigest()=="f0a1f343085250065581f863b1b3f126a93eff0630ecfdb19808f981c3992ea4"
assert json.loads(cb)==value
after=source.lstat()
identity=lambda x:(x.st_dev,x.st_ino,x.st_size,x.st_mtime_ns,x.st_ctime_ns,x.st_mode,x.st_uid)
assert identity(before)==identity(after) and source.read_bytes()==raw
print(json.dumps({"schema":"pinkha-root-original-receipt-only-format-mac-control/1","host":socket.gethostname(),"uid":os.getuid(),"pid":os.getpid(),"pgid":os.getpgrp(),"producerSourceSHA256":"576616651edccdabb93a1ef46a4b9aa22195e40d9932bed9f21221675127b23d","inputOriginalBytes":len(raw),"inputOriginalSHA256":hashlib.sha256(raw).hexdigest(),"outputPath":str(D/"receipt.json"),"outputBytes":len(cb),"outputSHA256":hashlib.sha256(cb).hexdigest(),"completeOriginalValuesEqual":True,"originalFileBytesAndIdentityUnchanged":True,"actualMacOwnFilesWritten":2,"Native":0,"childrenSpawned":0,"signalsToOthers":0,"existingCanonicalLeasesWritten":0,"scope":"Extracted exact original producer put; own create-only source-control copy, no original controller/module run."}),flush=True)
