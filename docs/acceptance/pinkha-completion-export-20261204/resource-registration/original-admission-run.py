import pathlib,subprocess,json,os,time,hashlib,datetime,copy
root=pathlib.Path("/Users/m1/builds/pinkha-completion-export-f3d749a0/package-resource-admission");pkg=root/"source/Modules/PinkhaKit"
dev="/Applications/Xcode_27.2.app/Contents/Developer"
tool=dev+"/Toolchains/XcodeDefault.xctoolchain/usr/bin/swift-package"
env=os.environ.copy();env["DEVELOPER_DIR"]=dev
records=[]
def run(phase,command):
 argv=[tool,"--package-path",str(pkg),"--scratch-path",str(root/"scratch"),*command]
 started=time.monotonic();r=subprocess.run(argv,env=env,capture_output=True,text=True,timeout=35)
 stem=phase+"-"+command[0];out=root/(stem+".json");err=root/(stem+".stderr.txt")
 out.write_text(r.stdout);err.write_text(r.stderr)
 rec={"phase":phase,"argv":argv,"returncode":r.returncode,"elapsedSeconds":time.monotonic()-started,"stdoutSHA256":hashlib.sha256(out.read_bytes()).hexdigest(),"stderrSHA256":hashlib.sha256(err.read_bytes()).hexdigest()}
 records.append(rec);(root/"commands.json").write_text(json.dumps(records,indent=2)+"\n")
 assert r.returncode==0,(stem,r.returncode,r.stderr)
 return json.loads(r.stdout)
before=(pkg/"Package.swift").read_bytes();assert hashlib.sha256(before).hexdigest()=="01e6c644312899b424102ec26cc6f8efb0eeb24a51f102928dc105c179641b6d"
(root/"Package.before.swift").write_bytes(before)
bd=run("before",["dump-package"]);bs=run("before",["describe","--type","json"])
needle=b'.process("Torah/Fixtures")\n';assert before.count(needle)==1
after=before.replace(needle,b'.process("Torah/Fixtures"),\n                .process("Authoring/Fixtures")\n')
assert hashlib.sha256(after).hexdigest()=="66ec6f52a4b31f7666807fb5ecf6c69ab7d12ef5be7d678371377c88ac30d123"
(pkg/"Package.swift").write_bytes(after);(root/"Package.after.swift").write_bytes(after)
ad=run("after",["dump-package"]);ass=run("after",["describe","--type","json"])
def test(d):return next(t for t in d["targets"] if t["name"]=="PinkhaKitTests")
br=test(bd)["resources"];ar=test(ad)["resources"]
bdesc=test(bs).get("resources",[]);adesc=test(ass).get("resources",[])
bpaths=[r["path"] for r in bdesc];apaths=[r["path"] for r in adesc]
fixtures=sorted((pkg/"Tests/PinkhaKitTests/Authoring/Fixtures").iterdir());assert len(fixtures)==7
assert all(str(p) not in bpaths and str(p) in apaths for p in fixtures)
comparable=copy.deepcopy(ad);test(comparable)["resources"]=br;assert comparable==bd
baseline=json.loads((root/"source-manifest-before.json").read_text());changed=[]
for f in baseline["files"]:
 p=root/"source"/f["path"];h=hashlib.sha256(p.read_bytes()).hexdigest()
 if h!=f["sha256"]:changed.append({"path":f["path"],"before":f["sha256"],"after":h})
assert [x["path"] for x in changed]==["Modules/PinkhaKit/Package.swift"]
receipt={"checkedAtUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"sourceCommit":"97f96e6a774b4e1714d954f83a29c3045c0dc564","DEVELOPER_DIR":dev,"testTarget":"PinkhaKitTests","beforeDeclaredResources":br,"afterDeclaredResources":ar,"beforeAuthoringResources":0,"afterAuthoringResources":len(fixtures),"fixtures":[{"path":str(p.relative_to(pkg)),"sha256":hashlib.sha256(p.read_bytes()).hexdigest()} for p in fixtures],"unchangedSourceFiles":len(baseline["files"])-1,"changedFiles":changed,"onlyResourceDeclarationChanged":True,"commands":records,"scope":"Actual original-package manifest/resource discovery; no product compilation or test execution"}
(root/"resource-admission-receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
print(json.dumps(receipt,ensure_ascii=False))
