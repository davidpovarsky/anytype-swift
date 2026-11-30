import hashlib,json,os,pathlib,stat
root=pathlib.Path("/Users/m1/builds/pinkha-current-app-input-boundary-five-20261129-1")
fields=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")
wanted=("receipt.original.json","syntax.original.json","source-before.json","source-after.json","commands/current-app-input-boundary-five/started.json","commands/current-app-input-boundary-five/process-exit.json","commands/current-app-input-boundary-five/result.json","commands/current-app-input-boundary-five/original.log")
whole={}
index=[]
for parent,folders,files in os.walk(root,followlinks=False):
    for name in sorted(folders+files):
        path=pathlib.Path(parent)/name
        before=path.lstat()
        assert not stat.S_ISLNK(before.st_mode)
        if stat.S_ISDIR(before.st_mode):
            continue
        assert stat.S_ISREG(before.st_mode) and before.st_uid==501 and before.st_size<4*1024**2
        raw=path.read_bytes()
        after=path.lstat()
        assert all(getattr(before,k)==getattr(after,k) for k in fields)
        relative=path.relative_to(root).as_posix()
        row={"path":relative,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"metadata":{k:getattr(after,k) for k in fields},"allocatedBytes":after.st_blocks*512}
        index.append(row)
        if relative in wanted:
            assert len(raw)<=24000
            whole[relative]=raw.decode("utf-8")
assert set(whole)==set(wanted)
receipt=json.loads(whole["receipt.original.json"])
assert receipt["status"]=="PASS_FIVE_CURRENT_APP_INPUT_SOURCE_REGRESSIONS_NOT_APP_ACCEPTANCE" and receipt["testsExecuted"]==5 and receipt["errors"]==[]
assert whole["source-before.json"]==whole["source-after.json"]
assert len(receipt["locks"])==2 and all(x["status"]=="RELEASED_UNCHANGED" and x["before"]==x["after"] for x in receipt["locks"])
result=json.loads(whole["commands/current-app-input-boundary-five/result.json"])
assert result["status"]=="PASS_COMMAND" and result["exitCode"]==0 and result["ownedGroupObservationStatus"]=="ABSENT_ESRCH"
print(json.dumps({"root":str(root),"files":sorted(index,key=lambda x:x["path"]),"whole":whole,"zeroChildren":True,"testsReplayed":0}),flush=True)
