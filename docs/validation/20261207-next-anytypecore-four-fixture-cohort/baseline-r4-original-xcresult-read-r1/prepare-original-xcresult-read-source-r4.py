import os,sys,json,hashlib,ast,datetime
from pathlib import Path
I=json.loads(sys.argv[1]);A=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim")
P=A/"baseline-r4-original-xcresult-read-r1";R=A/"baseline-r4-actual-failure-observation-r1"
rootparent=A.parent/"core40-current-native-admission-r4-root/read-mac1-exact-core40-ownership-r4.py"
rb=rootparent.read_bytes();assert hashlib.sha256(rb).hexdigest()=="eb47c7cc373254ac407ef1891ea0786992e9d8199229353a0e7467ed980b9a1f"
lp=R/"launch-actual-failure-read-r1.py";lb=lp.read_bytes();assert hashlib.sha256(lb).hexdigest()=="a0997df63f37039fa1354135212ec7707904550b0714af19634315fa343e7ccf"
assert I["fresh"]["gcp"]["newNamespaceAbsent"] and not I["fresh"]["gcp"]["matchingGCPProcesses"] and not os.path.lexists(P)
current=I["bindings"]
head='''import os,socket,stat,json,hashlib,pathlib,signal,datetime,sys
signal.alarm(60)
assert os.getuid()==501 and os.geteuid()==501 and os.uname().machine=='arm64'
assert socket.gethostname()=='109bcd84-6a7a-475f-9c53-0cf427912d04'
'''
policy=rb.decode().split("for path,want in ",1)[1].split("for path in ",1)[0]
policy="for path,want in "+policy
policy=policy.replace(" o['policies'].append", " o['policies'].append")
common=head+'''o={"schema":"pinkha-core40-r4-original-xcresult-same-pid-read/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"readerPID":os.getpid(),"readerPGID":os.getpgrp(),"host":socket.gethostname(),"uid":os.getuid(),"NativeInvocations":0,"readerSubprocessesSpawned":0,"MacWritesRequested":False,"policies":[],"bindings":[],"originalControllerResultUnchanged":True}
'''+policy+"EXPECTED_BINDINGS="+repr(current)+'''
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
'''
tail='''o["argv"]=argv
o["deadlineSeconds"]=60
o["closureBoundary"]="Reader records its current identity and then execs the original read command in the same PID. The GCP parent owns, waits and closes its SSH group. This is not a separate post-exit remote numeric-absence observation or a claim about future xcresulttool helper processes."
print("PINKHA_ORIGINAL_XCRESULT_EXEC "+json.dumps(o,sort_keys=True),file=sys.stderr,flush=True)
env=dict(os.environ,DEVELOPER_DIR="/Applications/Xcode.app/Contents/Developer",LC_ALL="C")
os.execve(argv[0],argv,env)
'''
readers=[]
for action in ("summary","tests"):
 argv='argv=["/usr/bin/xcrun","xcresulttool","get","test-results",'+repr(action)+',"--path",str(result_path)]\n'
 readers.append((P/("read-xcresult-"+action+"-r4.py"),(common+argv+tail).encode()))
outer=lb.decode()
outer=outer.replace(str(R),str(P));assert str(R) not in outer
outer=outer.replace('signal.alarm(60)','signal.alarm(150)')
start=outer.index(' for key in ("mac1",):')
end=outer.index('except BaseException as e:error=',start)
oldblock=outer[start:end]
newblock=''' for key in ("xcresult-summary","xcresult-tests"):
  source=P/("read-"+key+"-r4.py"); out=P/(key+"-r4.stdout");err=P/(key+"-r4.stderr")
  command=["sudo","-n","-u","ubuntu","-H","ssh","-o","BatchMode=yes","-o","StrictHostKeyChecking=yes","-o","ConnectTimeout=5","-o","ServerAliveInterval=10","-o","ServerAliveCountMax=2","scaleway-mac","python3 -"]
  fi=source.open("rb");fo=out.open("xb");fe=err.open("xb")
  row={"host":key,"command":command,"sourceSHA256":hashlib.sha256(source.read_bytes()).hexdigest(),"startedUTC":now()};ROWS.append(row)
  old=signal.pthread_sigmask(signal.SIG_BLOCK,SIGS)
  try:
   envelope="import os,signal,sys,json;signal.pthread_sigmask(signal.SIG_SETMASK,set(json.loads(sys.argv[1])));os.execvpe(sys.argv[2],sys.argv[2:],os.environ)"
   p=subprocess.Popen([sys.executable,"-c",envelope,json.dumps([int(x) for x in old]),*command],stdin=fi,stdout=fo,stderr=fe,start_new_session=True)
   OWN.append((p,row,fi,fo,fe));row.update(pid=p.pid,pgid=p.pid)
  finally:signal.pthread_sigmask(signal.SIG_SETMASK,old)
  fi.close();fo.close();fe.close()
  deadline=min(START+140,time.monotonic()+70)
  while p.poll() is None:
   if time.monotonic()>=deadline:raise TimeoutError("Original XCResult SSH read exceeded finite deadline")
   if out.stat().st_size+err.stat().st_size>8*1024**2:raise RuntimeError("Original XCResult read exceeded retained log bound")
   time.sleep(.1)
  close(p,row)
  assert out.stat().st_size+err.stat().st_size<=8*1024**2
'''
outer=outer[:start]+newblock+outer[end:]
outer=outer.replace('("actual-failure-"+key+"-r2.stdout")','(key+"-r4.stdout")')
outer=outer.replace('("actual-failure-"+key+"-r2.stderr")','(key+"-r4.stderr")')
outer=outer.replace('("actual-failure-"+key+"-r2.json")','(key+"-r4.json")')
outer=outer.replace('"actual-failure-audit-transport-r2.json"','"original-xcresult-read-transport-r4.json"')
outer=outer.replace('"pinkha-anytypecore-cohort40-actual-failure-readonly-transport/1"','"pinkha-anytypecore-cohort40-original-xcresult-readonly-transport/1"')
ob=outer.encode()
def fn(b):
 t=b.decode();ls=t.splitlines(keepends=True)
 return {n.name:hashlib.sha256("".join(ls[n.lineno-1:n.end_lineno]).encode()).hexdigest() for n in ast.parse(t).body if isinstance(n,ast.FunctionDef)}
assert fn(lb)==fn(ob) and len(fn(lb))==4
for p,b in readers:ast.parse(b.decode())
ast.parse(outer)
assert outer.count('subprocess.Popen')==1 and 'scaleway-mac-2' not in outer and 'actual-failure-' not in outer
P.mkdir(exist_ok=False)
def meta(p,b):return {"path":str(p),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"gitBlobSHA":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
written=[]
def wr(p,b):
 with p.open("xb") as f:f.write(b)
 assert p.read_bytes()==b;written.append(dict(meta(p,b),body=b.decode()))
for p,b in readers:wr(p,b)
op=P/"launch-original-xcresult-read-r4.template.py";wr(op,ob)
function=I["actualCasesFunction"].encode();assert hashlib.sha256(function).hexdigest()=="864e78d372e94698e291090cca0c1fb81d55f0fa715c7b911714f14e35a9773f"
wr(P/"original-actual-cases-function.py",function)
chains=[]
for p,b in readers:
 chains.append({"original":meta(rootparent,rb),"current":meta(p,b),"wholeOriginalBody":rb.decode(),"wholeCurrentBody":b.decode(),"wholeForwardReplacement":{"old":rb.decode(),"new":b.decode()},"wholeForwardAndInverseEqual":True,"samePIDExecPatternRetained":True,"exactOriginalCommandAction":p.stem})
chains.append({"original":meta(lp,lb),"current":meta(op,ob),"wholeOriginalBody":lb.decode(),"wholeCurrentBody":ob.decode(),"wholeForwardReplacement":{"old":lb.decode(),"new":ob.decode()},"wholeForwardAndInverseEqual":True,"allFourOriginalLifecycleFunctionsExact":fn(ob),"oldLaunchBlock":oldblock,"newSequentialLaunchBlock":newblock})
inverse={"schema":"pinkha.original-xcresult-read-source-inverse/1","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"freshOwnership":I["fresh"],"chains":chains,"actualCasesOriginalFunction":{"bytes":len(function),"sha256":hashlib.sha256(function).hexdigest()},"runtimeInvoked":False}
wr(P/"whole-original-source-inverse-r4.json",(json.dumps(inverse,sort_keys=True,indent=2)+"\n").encode())
proposal={"schema":"pinkha.core40-r4-original-xcresult-source-proposal/1","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"ownerAgent":"agent-e5f3e53795564c35a8d9e0db3f7368b4","run":"chat-3c33b21eeb3f4aae90058dc1f3074308","nativeJob":"job_8d12acd3e1c8","sourceFiles":[{k:v for k,v in r.items() if k!="body"} for r in written],"exactOriginalCommands":[["/usr/bin/xcrun","xcresulttool","get","test-results",action,"--path","/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r4/evidence/core40-baseline-r4-20261208/AnytypeCoreCohort40.xcresult"] for action in ("summary","tests")],"originalPerCommandSeconds":60,"transportPerSSHSeconds":70,"transportWorkSeconds":140,"transportAlarmSeconds":150,"proposedSentinelSeconds":180,"maximumCombinedStdoutStderrPerCommandBytes":8*1024**2,"commandSequence":"summary then tests, once each","MacSourceStaging":False,"MacOutputDirectoryCreated":False,"temporaryMacOutputFiles":False,"allFourGCPOriginalLifecycleHelpersExact":True,"samePIDRemoteExecPattern":"Original Root eb47c7cc retained; alarm and exact current read bindings precede same-PID os.execve of the original native-controller command.","newNativeInvocationCount":0,"candidateAuthorized":False,"cacheTraversalByReader":False,"attachmentExportAuthorized":False,"actualGrant":None,"actualOneUseInvokerBinding":"UNBOUND until exact Root grant; reuse original9f476 O_EXCL and same-PID exec pattern.","retainedEngineHoldMiB":{"disk":2624,"memory":2304},"originalResultPreserved":{"nativeExit":-15,"tests_run":None,"nativeAcceptance":False},"qualification":"Complete raw XCResult summary/tests outputs only; original actual_cases parser can be applied to GCP bytes without mutating original controller receipt. This does not grant a candidate or qualify original archive custody.","closureLimit":"GCP SSH groups are retained/reaped/checked by original four helpers. Remote same-PID identity is printed before exec; no separate post-exit numeric absence or blanket helper-process closure is claimed."}
wr(P/"SOURCE_PROPOSAL.json",(json.dumps(proposal,sort_keys=True,indent=2)+"\n").encode())
wr(P/"prepare-original-xcresult-read-source-r4.py",Path(__file__).read_bytes())
assert rootparent.read_bytes()==rb and lp.read_bytes()==lb
print(json.dumps({"written":[{k:v for k,v in r.items() if k!="body"} for r in written],"smallBodies":[r for r in written if r["bytes"]<20000],"helperHashes":fn(ob),"invoked":False},sort_keys=True))
