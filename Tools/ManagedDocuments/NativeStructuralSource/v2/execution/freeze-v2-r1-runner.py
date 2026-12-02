import pathlib,subprocess,json,hashlib,datetime,time,os
e=pathlib.Path("/mnt/development/projects/evidence/pro02-structural-style-peer-freeze-20261202/freeze-v2-r1")
e.mkdir(exist_ok=False)
c=pathlib.Path("/mnt/development/projects/pro02-managed-structural-freeze-v2-20261202")
cmd=["python3",str(c/"Tools/ManagedDocuments/ProductNative/freeze_managed_structural_v2.py"),"--native-root","/mnt/development/projects/pro02-structural-style-peer-freeze-20261202","--baseline-qualification","/mnt/development/projects/evidence/pro02-native-editor-20261201/managed-structural-native-freeze/baseline-061-qualified-native-source-v2.json","--original-structural-qualification","/mnt/development/projects/evidence/pro02-native-editor-20261201/managed-structural-native-freeze/qualified-native-structural-source-v1.json","--evidence","/mnt/development/projects/evidence/pro02-native-editor-20261201/managed-structural-native-freeze-v2","--controller-commit","91b2fb55382748115ca090c39123120d14973531"]
start=time.monotonic()
data={"sourceCommit":"5807ad5d23e7c842bb4c92e58dbee44f4823f2d7","controllerCommit":"91b2fb55382748115ca090c39123120d14973531","controllerSHA256":hashlib.sha256((c/"Tools/ManagedDocuments/ProductNative/freeze_managed_structural_v2.py").read_bytes()).hexdigest(),"command":cmd,"startedAtUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"runnerSHA256":hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest(),"buildOrTest":False}
(e/"input.json").write_text(json.dumps(data,sort_keys=True,indent=2)+"\n")
code=None;error=None
try:
 with (e/"freeze.log").open("xb") as log:
  p=subprocess.run(cmd,cwd=c,stdout=log,stderr=subprocess.STDOUT,timeout=600);code=p.returncode
except BaseException as ex:error=type(ex).__name__+": "+str(ex)
log=(e/"freeze.log").read_bytes()
result={"exitCode":code,"error":error,"elapsedSeconds":round(time.monotonic()-start,3),"finishedAtUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"inputSHA256":hashlib.sha256((e/"input.json").read_bytes()).hexdigest(),"logSHA256":hashlib.sha256(log).hexdigest(),"sourceCommit":data["sourceCommit"],"controllerCommit":data["controllerCommit"],"buildOrTest":False}
(e/"result.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
print(json.dumps(result))
