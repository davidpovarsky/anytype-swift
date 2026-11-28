import hashlib,json,os,resource,signal,stat,time
from pathlib import Path
resource.setrlimit(resource.RLIMIT_AS,(201326592,201326592))
resource.setrlimit(resource.RLIMIT_CPU,(20,25))
signal.alarm(30)
root=Path("/var/lib/pinkha-w1-files-queue-component-20261128-attempt1")
expected_root=[2049,2885671,16832,0,0]
def ns(s):return[s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid]
def ident(s):return[s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]
assert root.resolve()==root and ns(root.lstat())==expected_root
def read(p,expected=None,body=False):
 assert p.resolve()==p and p.is_relative_to(root)
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC)
 try:
  a=os.fstat(fd);assert stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_uid==0 and a.st_size<=67108864
  h=hashlib.sha256();parts=[];n=0
  while True:
   b=os.read(fd,1048576)
   if not b:break
   n+=len(b);assert n<=a.st_size;h.update(b)
   if body:parts.append(b)
  assert n==a.st_size and ident(a)==ident(os.fstat(fd))==ident(p.lstat())
  if expected:assert n==expected["bytes"] and h.hexdigest()==expected["sha256"]
  return {"path":str(p),"relativePath":str(p.relative_to(root)),"bytes":n,"sha256":h.hexdigest(),"identity":ident(a)},b"".join(parts) if body else None
 finally:os.close(fd)
primary_item,primary_raw=read(root/"result.json",{"bytes":15175,"sha256":"70dbb6b9987aff064b5acd29505d50cee910ad5f2dead14afc04e31947c35f7d"},True)
primary=json.loads(primary_raw)
assert primary["computedOutcome"]=="PASS_QUEUE_RETRY_TEN_AND_ORIGINAL_NEGATIVE_CONTROL" and primary["status"]=="PROVISIONAL_NO_ACCEPTANCE"
expected={}
for b in primary["builds"]:
 for x in [b["mount"]["receipt"],b["compilation"]["proof"],b["compilation"]["binary"]]:expected[x["path"]]=x
for command in primary["commands"]:
 label="build-"+command["argv"][-1] if command["argv"][0]=="/usr/bin/python3" else ("original-negative-control" if command["exitCode"]==1 else "candidate-ten-controls")
 expected[str(root/"commands"/label/"original.log")]={"sha256":command["logSHA256"]}
wanted_raw={"build-mount-baseline.json","build-mount-candidate.json","compiled-inputs/baseline-compilation.json","compiled-inputs/candidate-compilation.json","commands/original-negative-control/original.log","commands/candidate-ten-controls/original.log","compiled-inputs/baseline-testmain.go","compiled-inputs/candidate-testmain.go"}
items=[];raws={};directories=[];stack=[(root,0)];entries=0
while stack:
 d,depth=stack.pop();assert depth<=8 and ns(d.lstat())[0]==2049
 directories.append({"path":str(d),"identity":ns(d.lstat())})
 with os.scandir(d) as es:
  for e in es:
   entries+=1;assert entries<=128
   p=Path(e.path);s=e.stat(follow_symlinks=False)
   assert s.st_dev==2049 and s.st_uid==0
   if stat.S_ISDIR(s.st_mode):stack.append((p,depth+1))
   else:
    assert stat.S_ISREG(s.st_mode)
    relative=str(p.relative_to(root))
    item,raw=read(p,body=relative in wanted_raw)
    if str(p) in expected:
     x=expected[str(p)];assert item["sha256"]==x["sha256"]
     if "bytes" in x:assert item["bytes"]==x["bytes"]
     if "identity" in x:
      a=list(item["identity"]);b=list(x["identity"]);a[7]=b[7]
      assert a==b
    items.append(item)
    if raw is not None:
     assert len(raw)<=32768;raws[relative]=raw.decode("utf-8")
assert len(raws)==8
for phase in ("baseline","candidate"):
 proof=json.loads(raws["compiled-inputs/"+phase+"-compilation.json"])
 assert len(proof["importConfigurations"])==2 and {x["role"] for x in proof["importConfigurations"]}=={"queue","test-main"}
 for cfg in proof["importConfigurations"]:
  p=Path(cfg["retainedCopy"]);item,_=read(p,cfg["original"])
 for target in [proof["generatedTestCompiler"]["retainedCopy"]]:
  item,_=read(Path(target),proof["generatedTestCompiler"]["source"])
assert ns(root.lstat())==expected_root
out={"status":"PASS_RETAINED_QUEUE_OUTPUTS_READ_ONLY","root":str(root),"rootIdentity":expected_root,"files":sorted(items,key=lambda x:x["relativePath"]),"directories":directories,"fileCount":len(items),"directoryCount":len(directories),"totalFileBytes":sum(x["bytes"] for x in items),"exactPrimaryAndTerminalUnmodified":True,"compiledInputsAndLogsJoined":True,"rawText":raws,"compilerInvocations":0,"testInvocations":0,"nativeInvocations":0,"children":0}
encoded=json.dumps(out,sort_keys=True)
assert len(encoded.encode())<=110000
print(encoded)
