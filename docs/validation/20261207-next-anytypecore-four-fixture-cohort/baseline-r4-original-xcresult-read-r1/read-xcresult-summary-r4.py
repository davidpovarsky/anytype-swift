import os,socket,stat,json,hashlib,pathlib,signal,datetime,sys
signal.alarm(60)
assert os.getuid()==501 and os.geteuid()==501 and os.uname().machine=='arm64'
assert socket.gethostname()=='109bcd84-6a7a-475f-9c53-0cf427912d04'
o={"schema":"pinkha-core40-r4-original-xcresult-same-pid-read/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"readerPID":os.getpid(),"readerPGID":os.getpgrp(),"host":socket.gethostname(),"uid":os.getuid(),"NativeInvocations":0,"readerSubprocessesSpawned":0,"MacWritesRequested":False,"policies":[],"bindings":[],"originalControllerResultUnchanged":True}
for path,want in [('/Users/m1/AGENTS.md','5732d515f02686712a71ddbfaa35e619817971a40abb2a84f861bd41c6293cdc'),('/Users/m1/builds/AGENTS.md','a77f838d3190af534973dfa965364396a69201f73ac415b1579b0269fa360c76'),('/Users/m1/.local/share/mac-storage/mac_storage.py','612cb6b337fb1d7dca01f2d9bf361cc7d6462c6297431c2717528918a20bc2b9')]:
 p=pathlib.Path(path);s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and s.st_uid==501 and s.st_size<262144
 b=p.read_bytes();digest=hashlib.sha256(b).hexdigest();assert digest==want,(path,digest,want)
 o['policies'].append({'path':path,'bytes':len(b),'sha256':digest})
EXPECTED_BINDINGS={'control-native-spec.json': {'bytes': 16194, 'path': '/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r4/native-spec.json', 'sha256': '75e094278e5ac21a3467dcec6d1e8d09e87c9f003d4a6672b413ba24b5af0558'}, 'control-remote_supervisor.py': {'bytes': 19775, 'path': '/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r4/remote_supervisor.py', 'sha256': 'fc815ff8d59dac677de504c4b1cf179f608c0feb76ea6218e35720919b77a103'}, 'control-root-allocation.json': {'bytes': 1197, 'path': '/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r4/root-allocation.json', 'sha256': '8ba2cf7883fcff70fbbd0eff9b36b7dbc48b937f393836ee811ab15bf5b825e6'}, 'control-run_original_anytypecore_cohort.py': {'bytes': 82774, 'path': '/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r4/run_original_anytypecore_cohort.py', 'sha256': '2dd117b3a758d2c6f9117e9f17265e356a36f9caf24c880365bf77061c5b1c0d'}, 'nativeLease': {'bytes': 33431, 'path': '/Users/m1/.local/state/mac-storage/leases/pinkha-next-anytypecore-cohort40-255b921a-core40-baseline-r4-20261208.json', 'sha256': '208460f9e7451e7422355e9cf3b62b7baae698bfe083bb81dde6dd2ad8fb98c9'}, 'nativeReceipt': {'bytes': 3841456, 'path': '/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r4/evidence/core40-baseline-r4-20261208/receipt.json', 'sha256': 'bdc17c83448ffa7f5235d2f7448947a1e54fd7421533c7f221a9ba33ac1e1796'}, 'supervisorLease': {'bytes': 1328, 'path': '/Users/m1/.local/state/mac-storage/leases/pinkha-next-anytypecore-cohort40-255b921a-core40-baseline-r4-20261208-supervisor.json', 'sha256': '6858aa85837ee0661d21d75f92195ec9a5eb27218e71cb255e97d6c366750558'}, 'supervisorReceipt': {'bytes': 4008, 'path': '/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r4/core40-baseline-r4-20261208-supervisor.json', 'sha256': 'a3f47c829483c2ddb89bace07c26da0250615f466d899025836109c16ccb9d0a'}}
values={}
for label,row in EXPECTED_BINDINGS.items():
 p=pathlib.Path(row["path"]);s=p.lstat()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and p.resolve()==p and s.st_uid==501 and s.st_size<=12*1024**2
 b=p.read_bytes();a=p.lstat()
 assert (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(a.st_dev,a.st_ino,a.st_mode,a.st_uid,a.st_gid,a.st_size,a.st_mtime_ns,a.st_ctime_ns)
 assert len(b)==row["bytes"] and hashlib.sha256(b).hexdigest()==row["sha256"]
 o["bindings"].append(dict(label=label,**row))
 if p.suffix==".json":values[label]=json.loads(b)
receipt=values["nativeReceipt"]
assert receipt["agent_id"]=="agent-e5f3e53795564c35a8d9e0db3f7368b4" and receipt["run"]=="chat-3c33b21eeb3f4aae90058dc1f3074308"
assert receipt["conversation_id"]=="conv-255b921ab603498188a57fe1ea49dfdb" and receipt["source"]=="b766e38a3f84b359d59e992eb513fbce54ee0e54"
assert receipt["attempt"]=="core40-baseline-r4-20261208" and receipt["cohort"]=="baseline"
assert receipt["nativeExit"]==-15 and receipt["resolveExit"]==0 and receipt["tests_run"] is None and receipt["nativeAcceptance"] is False
assert receipt["allActualChildrenClosed"] and receipt["innerChildrenClosed"] and not receipt["closure_pending"]
assert values["nativeLease"]["state"]==values["supervisorLease"]["state"]=="finished"
control=pathlib.Path("/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r4")
phase=control/"evidence/core40-baseline-r4-20261208";result_path=phase/"AnytypeCoreCohort40.xcresult"
st=result_path.lstat()
assert stat.S_ISDIR(st.st_mode) and not result_path.is_symlink() and result_path.resolve()==result_path and st.st_uid==501
o["resultBundle"]={"path":str(result_path),"device":st.st_dev,"inode":st.st_ino,"mode":stat.S_IMODE(st.st_mode),"uid":st.st_uid,"gid":st.st_gid,"mtimeNs":st.st_mtime_ns}
argv=["/usr/bin/xcrun","xcresulttool","get","test-results",'summary',"--path",str(result_path)]
o["argv"]=argv
o["deadlineSeconds"]=60
o["closureBoundary"]="Reader records its current identity and then execs the original read command in the same PID. The GCP parent owns, waits and closes its SSH group. This is not a separate post-exit remote numeric-absence observation or a claim about future xcresulttool helper processes."
print("PINKHA_ORIGINAL_XCRESULT_EXEC "+json.dumps(o,sort_keys=True),file=sys.stderr,flush=True)
env=dict(os.environ,DEVELOPER_DIR="/Applications/Xcode.app/Contents/Developer",LC_ALL="C")
os.execve(argv[0],argv,env)
