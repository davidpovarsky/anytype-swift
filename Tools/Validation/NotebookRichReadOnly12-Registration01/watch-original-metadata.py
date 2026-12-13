"""Ilan's bounded metadata-only watch, bound to one reviewed Anytype CI run."""
import json,pathlib,datetime,subprocess,os,time,sys
r=json.loads(pathlib.Path(sys.argv[1]).read_text())
base=pathlib.Path(r["base"]);base.mkdir()
branch=r["branch"];sha=r["control"];source=r["source"]
assert r["repository"]=="davidpovarsky/anytype-swift"
assert branch=="validate/notebook-rich-readonly12-daniel-20261213"
assert source=="74af11991e595e39188e835d03ab8c62fec77bf7"
assert len(sha)==40 and all(x in "0123456789abcdef" for x in sha)
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def save(n,d):
 temp=base/(n+".tmp");temp.write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n");temp.replace(base/n)
def api(p):
 x=subprocess.run(["/usr/bin/gh","api","repos/"+r["repository"]+"/"+p],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30);assert x.returncode==0,x.stderr.decode();return json.loads(x.stdout)
birth=int(pathlib.Path("/proc/self/stat").read_text().rpartition(") ")[2].split()[19])
entry={"at":now(),"pid":os.getpid(),"pgid":os.getpgrp(),"birthTicks":birth,**r,"durationSeconds":2400,"intervalSeconds":20,"forecastRAMBytes":134217728,"forecastNewDiskBytes":16777216,"metadataOnly":True,"nativeActions":False}
save("ENTRY.json",entry);start=time.monotonic();old=None;runid=None;result={"status":"TIME_BOUNDED_WATCH_EXPIRED"}
while time.monotonic()-start<2400:
 try:
  if runid is None:
   runs=api("actions/runs?branch="+branch+"&per_page=100");save("RUNS-DISCOVERY.json",runs)
   found=[x for x in runs["workflow_runs"] if x["head_sha"]==sha and x["path"]==".github/workflows/notebook-rich-readonly12.yml"];assert len(found)<=1,("DUPLICATE_MATCHING_RUNS",len(found))
   if not found:time.sleep(20);continue
   runid=found[0]["id"]
  run=api("actions/runs/"+str(runid));assert run["head_sha"]==sha and run["run_attempt"]==1 and run["path"]==".github/workflows/notebook-rich-readonly12.yml" and run["event"]=="push"
  jobs=api("actions/runs/"+str(runid)+"/jobs?per_page=100");save("RUN.json",run);save("JOBS.json",jobs)
  state={"at":now(),"name":r["name"],"runID":runid,"attempt":1,"controlSHA":sha,"sourceSHA":source,"status":run["status"],"conclusion":run["conclusion"],"jobs":[{"id":x["id"],"status":x["status"],"conclusion":x["conclusion"],"runnerID":x.get("runner_id"),"steps":[{"name":s["name"],"status":s["status"],"conclusion":s["conclusion"]} for s in x.get("steps",[])]} for x in jobs["jobs"]]}
  save("LATEST.json",state)
  key=json.dumps({k:v for k,v in state.items() if k!="at"},sort_keys=True)
  if key!=old:
   with (base/"EVENTS.jsonl").open("a") as f:f.write(json.dumps(state,ensure_ascii=False)+"\n")
   old=key
  if run["status"]=="completed":result={"status":"TERMINAL_METADATA_OBSERVED","observed":state};break
 except Exception as error:
  with (base/"ERRORS.jsonl").open("a") as f:f.write(json.dumps({"at":now(),"error":repr(error)})+"\n")
 time.sleep(20)
result.update(at=now(),elapsedSeconds=time.monotonic()-start,entry=entry);save("RESULT.json",result);print(json.dumps(result,ensure_ascii=False))
