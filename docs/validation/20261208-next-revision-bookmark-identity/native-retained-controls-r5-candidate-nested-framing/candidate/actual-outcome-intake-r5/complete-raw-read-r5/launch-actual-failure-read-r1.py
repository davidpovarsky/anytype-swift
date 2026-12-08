import pathlib,json,hashlib,subprocess,os,time,datetime,signal,sys,resource
P=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r5-candidate-nested-framing/candidate/actual-outcome-intake-r5/complete-raw-read-r5')
SIGS={signal.SIGHUP,signal.SIGINT,signal.SIGTERM,signal.SIGALRM}
OWN=[];RETIRED=set();ROWS=[]
START=time.monotonic()
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def probe(pid,group=False):
 try:(os.killpg if group else os.kill)(pid,0);return "PRESENT"
 except ProcessLookupError:return "ESRCH"
 except PermissionError:return "EPERM"
def interrupt(signum,frame):raise InterruptedError("task-stream-completion ownership audit signal "+str(signum))
for s in SIGS:signal.signal(s,interrupt)
def close(p,row):
 if id(p) in RETIRED:return
 if p.poll() is None:
  try:os.killpg(p.pid,signal.SIGTERM)
  except ProcessLookupError:pass
  try:p.wait(timeout=3)
  except subprocess.TimeoutExpired:
   if p.poll() is None:
    try:os.killpg(p.pid,signal.SIGKILL)
    except ProcessLookupError:pass
   p.wait(timeout=3)
 row.update(reaped=p.poll() is not None,exitCode=p.returncode,pidState=probe(p.pid),groupState=probe(p.pid,True))
 row["verified"]=row["reaped"] and row["pidState"]==row["groupState"]=="ESRCH"
 if row["verified"]:RETIRED.add(id(p))
error=None
try:
 signal.alarm(60)
 for key in ("mac1",):
  source=P/("actual-failure-"+key+"-r2.py"); out=P/("actual-failure-"+key+"-r2.stdout");err=P/("actual-failure-"+key+"-r2.stderr")
  command=([sys.executable,str(source)] if key=="gcp" else ["sudo","-n","-u","ubuntu","-H","ssh","-o","BatchMode=yes","-o","StrictHostKeyChecking=yes","-o","ConnectTimeout=5","-o","ServerAliveInterval=10","-o","ServerAliveCountMax=2",("scaleway-mac" if key=="mac1" else "scaleway-mac-2"),"python3 -"])
  fi=source.open("rb") if key!="gcp" else open(os.devnull,"rb")
  fo=out.open("xb");fe=err.open("xb")
  row={"host":key,"command":command,"sourceSHA256":hashlib.sha256(source.read_bytes()).hexdigest(),"startedUTC":now()};ROWS.append(row)
  old=signal.pthread_sigmask(signal.SIG_BLOCK,SIGS)
  try:
   envelope="import os,signal,sys,json;signal.pthread_sigmask(signal.SIG_SETMASK,set(json.loads(sys.argv[1])));os.execvpe(sys.argv[2],sys.argv[2:],os.environ)"
   p=subprocess.Popen([sys.executable,"-c",envelope,json.dumps([int(x) for x in old]),*command],stdin=fi,stdout=fo,stderr=fe,start_new_session=True)
   OWN.append((p,row,fi,fo,fe));row.update(pid=p.pid,pgid=p.pid)
  finally:signal.pthread_sigmask(signal.SIG_SETMASK,old)
  fi.close();fo.close();fe.close()
 for p,row,*_ in OWN:
  p.wait(timeout=max(.1,50-(time.monotonic()-START)))
  close(p,row)
except BaseException as e:error={"type":type(e).__name__,"message":str(e)}
finally:
 signal.alarm(0)
 for p,row,*handles in OWN:
  try:close(p,row)
  except BaseException as e:row["closureError"]=str(e)
  for h in handles:
   try:h.close()
   except BaseException:pass
 summaries=[]
 for row in ROWS:
  key=row["host"];op=P/("actual-failure-"+key+"-r2.stdout");ep=P/("actual-failure-"+key+"-r2.stderr")
  if op.exists():
   raw=op.read_bytes();row["stdout"]={"path":str(op),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
   try:
    j=json.loads(raw);assert isinstance(j,dict)
    dst=P/("actual-failure-"+key+"-r2.json")
    with dst.open("xb") as f:f.write(raw)
    rows=j.get("rows",[])
    summaries.append({"host":key,"path":str(dst),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"registrations":len(j.get("registrations",[])),"rows":len(rows),"dirty":[{"path":v["path"],"status":v.get("status")} for v in rows if v.get("status",{}).get("stdout","").strip()],"unvisited":len(j.get("unvisitedRegistrations",[])),"errors":len(j.get("errors",[])),"absent":len(j.get("absent",[])),"bare":len(j.get("bare",[])),"allOwnedCommandGroupsClosed":j.get("allOwnedCommandGroupsClosed"),"peakSelfRSSBytes":j.get("peakSelfRSSBytes"),"elapsed":j.get("elapsed")})
   except BaseException as e:row["decodeError"]={"type":type(e).__name__,"message":str(e)}
  if ep.exists():
   raw=ep.read_bytes();row["stderr"]={"path":str(ep),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
 receipt={"schema":"pinkha-revision-bookmark15-actual-baseline-readonly-transport/1","startedMonotonic":START,"endedUTC":now(),"elapsed":time.monotonic()-START,"error":error,"rows":ROWS,"allOwnedGroupsClosed":all(x.get("verified") for x in ROWS),"summaries":summaries,"peakSelfRSSBytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,"nativeInvocationCount":0,"sourceWritesPerformed":False,"ownerReleaseInferred":False}
 raw=(json.dumps(receipt,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode();dest=P/"actual-failure-audit-transport-r2.json"
 with dest.open("xb") as f:f.write(raw)
 print(json.dumps({"receipt":str(dest),"sha256":hashlib.sha256(raw).hexdigest(),"error":error,"allOwnedGroupsClosed":receipt["allOwnedGroupsClosed"],"summaries":summaries},ensure_ascii=False))
