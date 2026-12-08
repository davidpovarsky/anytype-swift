import pathlib as pathlib,json,hashlib,os,socket,stat,signal,time
P=pathlib.Path
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04" and os.getuid()==os.geteuid()==501
signal.alarm(18)
D=P('/Users/m1/builds/pinkha-next-255b921a/root-original-nested-framed-receipt-function-control-r5')
parent=D.parent;st=parent.lstat()
assert stat.S_ISDIR(st.st_mode) and st.st_uid==501 and parent.resolve()==parent and not parent.is_symlink()
assert not os.path.lexists(D)
assert hashlib.sha256(P("/Users/m1/AGENTS.md").read_bytes()).hexdigest()=="5732d515f02686712a71ddbfaa35e619817971a40abb2a84f861bd41c6293cdc"
assert hashlib.sha256(P("/Users/m1/builds/AGENTS.md").read_bytes()).hexdigest()=="a77f838d3190af534973dfa965364396a69201f73ac415b1579b0269fa360c76"
source=P("/Users/m1/builds/pinkha-next-revision-bookmark-controls-255b921a/baseline-r3/evidence/bookmark-baseline-r3-20261208/receipt.json")
before=source.lstat()
assert stat.S_ISREG(before.st_mode) and before.st_uid==501 and not source.is_symlink() and source.resolve()==source and before.st_size==2623473
raw=source.read_bytes()
assert hashlib.sha256(raw).hexdigest()=="987b059c15b805304871695ec6d196c67dc8a046abf0513985f6e11bd5dec375"
value=json.loads(raw)
def put(path, value, *, compact=False):
    path = P(path)
    temporary = path.with_name(path.name + ".next-" + str(os.getpid()))
    with temporary.open("x") as f:
        if compact and isinstance(value, dict) and all(isinstance(key, str) for key in value):
            # JSON whitespace only: nested entries occupy separate ASCII lines
            # so the original supervisor releases each input before the next.
            f.write("{  \n")
            keys = sorted(value)
            for index, key in enumerate(keys):
                json.dump(key, f)
                f.write(":")
                json.dump(value[key], f, separators=(",", ":"), sort_keys=True, indent=0)
                f.write(",\n" if index + 1 < len(keys) else "\n")
            f.write("}")
        elif compact:
            json.dump(value, f, separators=(",", ":"), sort_keys=True)
        else:
            json.dump(value, f, indent=2, sort_keys=True)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(temporary, path)
D.mkdir(mode=0o700,exist_ok=False)
owner={"schema":"pinkha-root-original-compact-receipt-function-control/1","agent_id":"agent-47d24eb4e77347f6a89ad79ed46edd17","conversation_id":"conv-255b921ab603498188a57fe1ea49dfdb","sourceOnly":True,"Native":0,"historicalInputOnly":True,"originalProducerSHA256":"45e0917f969ab724f6e49ada4e8750360be8557001cf64947d46dcf781f73d9d","candidateProducerSHA256":"f470e41c124a15e8a4df6d5ee010b4034ad665615b9d6e13d3196048948a107f","originalInputPath":str(source)}
put(D/"owner.json",owner)
put(D/"receipt.json",value,compact=True)
cb=(D/"receipt.json").read_bytes()
assert len(cb)==2732244 and hashlib.sha256(cb).hexdigest()=="4bc2ecc939470c7bac1ac644cbf9feb20c8c176d36eb2db70a8d249d7394d580"
assert json.loads(cb)==value
after=source.lstat()
identity=lambda x:(x.st_dev,x.st_ino,x.st_size,x.st_mtime_ns,x.st_ctime_ns,x.st_mode,x.st_uid)
assert identity(before)==identity(after) and source.read_bytes()==raw
print(json.dumps({"schema":"pinkha-root-original-receipt-only-format-mac-control/1","host":socket.gethostname(),"uid":os.getuid(),"pid":os.getpid(),"pgid":os.getpgrp(),"producerSourceSHA256":"f470e41c124a15e8a4df6d5ee010b4034ad665615b9d6e13d3196048948a107f","inputOriginalBytes":len(raw),"inputOriginalSHA256":hashlib.sha256(raw).hexdigest(),"outputPath":str(D/"receipt.json"),"outputBytes":len(cb),"outputSHA256":hashlib.sha256(cb).hexdigest(),"completeOriginalValuesEqual":True,"originalFileBytesAndIdentityUnchanged":True,"actualMacOwnFilesWritten":2,"Native":0,"childrenSpawned":0,"signalsToOthers":0,"existingCanonicalLeasesWritten":0,"scope":"Extracted exact original producer put; own create-only source-control copy, no original controller/module run."}),flush=True)
