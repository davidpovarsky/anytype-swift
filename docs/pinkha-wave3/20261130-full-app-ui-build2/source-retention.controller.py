import os,sys,time,json,subprocess,signal,hashlib,shutil,stat
from pathlib import Path
sys.dont_write_bytecode=True
WT=Path("/mnt/development/projects/worktrees/anytype-final-integration-20261125")
OUT=Path("/mnt/development/projects/anytype-wave3-evidence/20261130-retention-ff1f16d0-1")
EXPECTED="ff1f16d0e980db7eeeb73f403f52e56879765fe5"
GATE_SHA="f69d6a465db0517c5b41143c9b54aa275ecc6cbc63de6e9d20bc074d98feabf0"
START=time.monotonic()
R={"schema":"pinkha-root-original-source-retention-gate-v1","status":"RUNNING","source":EXPECTED,"failure":None,"commands":[]}
P=None
def need(x,m):
 if not x:raise ValueError(m)
def absent(pid):
 try:os.killpg(pid,0)
 except ProcessLookupError:return True
 except PermissionError:return False
 return False
def ref(path):
 b=path.read_bytes();return {"path":str(path),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
def run(label,argv,limit):
 global P
 row={"label":label,"argv":argv};R["commands"].append(row)
 P=subprocess.Popen(argv,cwd=WT,env=ENV,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True)
 row["pid"]=row["pgid"]=P.pid;sent=[]
 try:b,_=P.communicate(timeout=min(limit,max(1,110-(time.monotonic()-START))))
 except BaseException:
  for sig in (signal.SIGTERM,signal.SIGKILL):
   if absent(P.pid):break
   try:os.killpg(P.pid,sig);sent.append(int(sig))
   except ProcessLookupError:pass
   try:P.wait(timeout=3)
   except subprocess.TimeoutExpired:pass
  raise
 finally:row.update(allKnownGroupsClosed=absent(P.pid),signals=sent,returncode=P.returncode)
 need(len(b)<=262144,"bounded original output")
 row.update(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
 (OUT/(label+".original.log")).write_bytes(b)
 row["original"]=ref(OUT/(label+".original.log"))
 need(P.returncode==0,label+" nonzero")
 need(row["allKnownGroupsClosed"],"owned group present")
 return b
try:
 need(shutil.disk_usage(WT).free>=67108864,"64MiB source-only admission")
 gate=WT/"Tools/AnyEnginePort/verify_source_retention.py"
 need(hashlib.sha256(gate.read_bytes()).hexdigest()==GATE_SHA,"original gate changed")
 need(not OUT.exists(),"fresh owned evidence directory")
 OUT.mkdir(parents=True,exist_ok=False)
 ENV=os.environ.copy();ENV["PYTHONDONTWRITEBYTECODE"]="1";ENV["GIT_OPTIONAL_LOCKS"]="0"
 n=int(ENV.get("GIT_CONFIG_COUNT","0"));ENV["GIT_CONFIG_COUNT"]=str(n+1);ENV["GIT_CONFIG_KEY_"+str(n)]="safe.directory";ENV["GIT_CONFIG_VALUE_"+str(n)]=str(WT)
 need(run("head-before",["git","rev-parse","HEAD"],15).decode().strip()==EXPECTED,"exact current source")
 status=run("status-before",["git","status","--porcelain=v1","--untracked-files=all","-z"],15)
 output=OUT/"source-retention.original.json"
 original=run("original-source-retention",["python3","-B",str(gate),"--base","586c98bcc17dee425664224e508fc0e8df277678","--ref",EXPECTED,"--output",str(output)],80)
 body=output.read_bytes();need(body==original,"complete original stdout equals receipt")
 data=json.loads(body);need(data["sourceRetentionPassed"] and len(data["reviewedRefactors"])==153,"original preservation verdict")
 need(run("head-after",["git","rev-parse","HEAD"],15).decode().strip()==EXPECTED,"source remained current")
 need(run("status-after",["git","status","--porcelain=v1","--untracked-files=all","-z"],15)==status,"all tracked/untracked status preserved")
 R["originalReceipt"]=ref(output)
 R["receiptOriginalText"]=body.decode()
 R["status"]="PASS_ORIGINAL_SOURCE_RETENTION_153_ROWS"
 R["summary"]={k:data[k] for k in ("sourceRetentionPassed","baseIsAncestor","checkedTree","baselineFileCount","currentFileCount","unchangedBaselineFileCount","inventoryCapabilityCount","inventorySourceCount","unreviewedChangedExistingFiles","inventoryErrors")}
except BaseException as e:R["status"]="FAIL";R["failure"]={"type":type(e).__name__,"message":str(e)}
finally:
 R["elapsedSeconds"]=time.monotonic()-START;R["finishedUnix"]=time.time();R["gateSHA256"]=GATE_SHA;R["allKnownGroupsClosed"]=all(x.get("allKnownGroupsClosed",False) for x in R["commands"])
 print(json.dumps(R,sort_keys=True,separators=(",",":")))
sys.exit(0 if R["failure"] is None and R["allKnownGroupsClosed"] else 1)
