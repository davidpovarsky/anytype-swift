
import subprocess,pathlib,hashlib,json,os,datetime
root=pathlib.Path("/Users/m1/builds/pinkha-completion-export-f3d749a0/docx-preservation")
out=root/"comparison-research-evidence"
def inputs():
 rows=[]
 for dirname in ["Sources","Tests","Upstream/Sources","Upstream/ZIPFoundation"]:
  for p in sorted((root/dirname).rglob("*")):
   if p.is_file() and (p.suffix in [".swift",".json"] or p.name=="Package.swift"):
    b=p.read_bytes();rows.append({"path":str(p.relative_to(root)),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()})
 return rows
before=inputs();(out/"research-inputs-before.json").write_text(json.dumps(before,indent=2)+"\n")
env=os.environ.copy();env["DEVELOPER_DIR"]="/Applications/Xcode_27.2.app/Contents/Developer";env.pop("PINKHA_COMPARISON_CAPTURE", None)
receipt={"startUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"cwd":str(root),"developerDir":env["DEVELOPER_DIR"],"command":["xcrun","swift","test","--jobs","2","--filter","PinkhaResearchRepositoryTests/testRealSefariaEditionFixturesPreserveCaptureAcrossReopenAndComparison"],"xcode":subprocess.check_output(["xcodebuild","-version"],env=env,text=True),"swift":subprocess.check_output(["xcrun","swift","--version"],env=env,text=True)}
try:
 with (out/"research-native.log").open("w") as log:
  process=subprocess.Popen(receipt["command"],cwd=root,env=env,stdout=log,stderr=subprocess.STDOUT)
  receipt["pid"]=process.pid;(out/"research-receipt-progress.json").write_text(json.dumps(receipt,indent=2)+"\n")
  receipt["exitCode"]=process.wait(timeout=240)
except subprocess.TimeoutExpired:
 process.terminate();receipt["exitCode"]=process.wait(timeout=15);receipt["timeout"]=True
except Exception as error:receipt["error"]=repr(error)
after=inputs();receipt["endUTC"]=datetime.datetime.now(datetime.timezone.utc).isoformat();receipt["inputsStable"]=before==after;receipt["logSHA256"]=hashlib.sha256((out/"research-native.log").read_bytes()).hexdigest()
(out/"research-inputs-after.json").write_text(json.dumps(after,indent=2)+"\n")
(out/"research-receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
