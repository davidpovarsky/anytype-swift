import pathlib,subprocess,json,time,hashlib,os,shutil
ROOT=pathlib.Path("/Users/m1/builds/pinkha-shira-v3-49d39a71/cold-dd-archive-ayala-20261213-49d39a71")
SCRIPT=ROOT/"archive_closed_dd.py"
PY="/opt/homebrew/opt/python@3.12/libexec/bin/python3"
EXPECTED="f3e3ee128a1ecdebdf8a63584e4e6f2d10ec073920df01c63967016d1fa4a1c6"
summary={"started":time.time(),"pid":os.getpid(),"attempts":[],"status":"RUNNING"}
try:
 for number in (2,3,4):
  for phase in ("pack","offload","restore","retire"):
   assert hashlib.sha256(SCRIPT.read_bytes()).hexdigest()==EXPECTED
   assert time.time()-summary["started"]<1800
   assert shutil.disk_usage(ROOT).free>=8.5*1024**3
   prefix=f"attempt{number:02d}-{phase}"
   with (ROOT/(prefix+"-launch.log")).open("xb") as log:
    child=subprocess.Popen([PY,"-B",str(SCRIPT),"--attempt",str(number),"--phase",phase],stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
   row={"attempt":number,"phase":phase,"pid":child.pid,"pgid":child.pid,"started":time.time(),"controllerSHA256":EXPECTED}
   (ROOT/(prefix+"-launch.json")).write_text(json.dumps(row,sort_keys=True)+"\n")
   code=child.wait()
   result=json.loads((ROOT/f"attempt{number:02d}"/(phase+"-RESULT.json")).read_text())
   row.update(exit=code,status=result["status"],finished=time.time())
   summary["attempts"].append(row)
   assert code==0 and result["status"]=="PASS",json.dumps(row)
 summary["status"]="PASS_ALL_REMAINING_DD_RETIRED"
except BaseException as error:
 summary["status"]="STOPPED_RETAIN_REMAINING";summary["error"]={"type":type(error).__name__,"message":str(error)}
finally:
 summary["finished"]=time.time();summary["free"]=shutil.disk_usage(ROOT).free
 (ROOT/"remaining-driver-RESULT.json").write_text(json.dumps(summary,sort_keys=True,indent=2)+"\n")
 print(json.dumps(summary,sort_keys=True),flush=True)
